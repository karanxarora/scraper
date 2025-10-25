"""Rate limiting and proxy rotation for ethical scraping."""

import asyncio
import time
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from loguru import logger
import os
from urllib.parse import urlparse


@dataclass
class ProxyConfig:
    """Proxy configuration."""
    server: str
    username: Optional[str] = None
    password: Optional[str] = None


class RateLimiter:
    """Per-domain rate limiter with configurable limits."""
    
    def __init__(self, requests_per_minute: int = 5):
        self.requests_per_minute = requests_per_minute
        self.domain_limits: Dict[str, Dict[str, Any]] = {}
        self.lock = asyncio.Lock()
    
    async def wait_if_needed(self, url: str):
        """
        Wait if rate limit would be exceeded for the domain.
        
        Args:
            url: URL to check rate limit for
        """
        domain = urlparse(url).netloc
        
        async with self.lock:
            current_time = time.time()
            
            # Initialize domain tracking if not exists
            if domain not in self.domain_limits:
                self.domain_limits[domain] = {
                    'requests': 0,
                    'window_start': current_time
                }
            
            domain_info = self.domain_limits[domain]
            
            # Reset window if 60 seconds have passed
            if current_time - domain_info['window_start'] >= 60:
                domain_info['requests'] = 0
                domain_info['window_start'] = current_time
            
            # Check if we need to wait
            if domain_info['requests'] >= self.requests_per_minute:
                wait_time = 60 - (current_time - domain_info['window_start'])
                if wait_time > 0:
                    logger.info(f"⏳ Rate limit reached for {domain}, waiting {wait_time:.1f}s")
                    await asyncio.sleep(wait_time)
                    # Reset after waiting
                    domain_info['requests'] = 0
                    domain_info['window_start'] = time.time()
            
            # Increment request count
            domain_info['requests'] += 1
            logger.debug(f"📊 Rate limit: {domain_info['requests']}/{self.requests_per_minute} for {domain}")


class ProxyRotator:
    """Manages proxy rotation and failure tracking."""
    
    def __init__(self, proxy_file: str = "data/proxies.txt", cooldown_minutes: int = 5):
        self.proxy_file = proxy_file
        self.cooldown_minutes = cooldown_minutes
        self.proxies: List[ProxyConfig] = []
        self.failed_proxies: Dict[str, float] = {}  # proxy -> failure_time
        self.current_index = 0
        self.lock = asyncio.Lock()
    
    async def load_proxies(self):
        """Load proxies from file."""
        try:
            if not os.path.exists(self.proxy_file):
                logger.warning(f"⚠️ Proxy file not found: {self.proxy_file}")
                return
            
            with open(self.proxy_file, 'r') as f:
                lines = f.readlines()
            
            self.proxies = []
            for line in lines:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                # Parse proxy format: server:port:username:password or server:port
                parts = line.split(':')
                if len(parts) >= 2:
                    server = f"{parts[0]}:{parts[1]}"
                    username = parts[2] if len(parts) > 2 else None
                    password = parts[3] if len(parts) > 3 else None
                    
                    self.proxies.append(ProxyConfig(server, username, password))
            
            logger.info(f"✅ Loaded {len(self.proxies)} proxies from {self.proxy_file}")
            
        except Exception as e:
            logger.error(f"❌ Failed to load proxies: {e}")
    
    async def get_proxy(self) -> Optional[ProxyConfig]:
        """
        Get next available proxy, skipping failed ones.
        
        Returns:
            ProxyConfig or None if no proxies available
        """
        async with self.lock:
            if not self.proxies:
                return None
            
            # Clean up expired cooldowns
            current_time = time.time()
            expired_proxies = [
                proxy for proxy, failure_time in self.failed_proxies.items()
                if current_time - failure_time > (self.cooldown_minutes * 60)
            ]
            for proxy in expired_proxies:
                del self.failed_proxies[proxy]
            
            # Find next available proxy
            attempts = 0
            while attempts < len(self.proxies):
                proxy = self.proxies[self.current_index]
                self.current_index = (self.current_index + 1) % len(self.proxies)
                
                proxy_key = f"{proxy.server}:{proxy.username or ''}:{proxy.password or ''}"
                
                if proxy_key not in self.failed_proxies:
                    logger.debug(f"🔄 Using proxy: {proxy.server}")
                    return proxy
                
                attempts += 1
            
            logger.warning("⚠️ No available proxies (all in cooldown)")
            return None
    
    async def mark_failed(self, proxy: ProxyConfig):
        """Mark a proxy as failed and add to cooldown."""
        async with self.lock:
            proxy_key = f"{proxy.server}:{proxy.username or ''}:{proxy.password or ''}"
            self.failed_proxies[proxy_key] = time.time()
            logger.warning(f"❌ Marked proxy as failed: {proxy.server}")
    
    def get_playwright_proxy_config(self, proxy: ProxyConfig) -> Dict[str, str]:
        """
        Convert ProxyConfig to Playwright proxy format.
        
        Args:
            proxy: ProxyConfig instance
            
        Returns:
            Playwright proxy configuration
        """
        config = {"server": f"http://{proxy.server}"}
        
        if proxy.username and proxy.password:
            config["username"] = proxy.username
            config["password"] = proxy.password
        
        return config


class RetryManager:
    """Manages retry logic with exponential backoff."""
    
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
    
    async def retry_with_backoff(self, func, *args, **kwargs):
        """
        Retry a function with exponential backoff.
        
        Args:
            func: Async function to retry
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result or raises last exception
        """
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                
                if attempt < self.max_retries:
                    delay = self.base_delay * (2 ** attempt)
                    logger.warning(f"⚠️ Attempt {attempt + 1} failed: {e}, retrying in {delay}s")
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"❌ All {self.max_retries + 1} attempts failed")
        
        raise last_exception
