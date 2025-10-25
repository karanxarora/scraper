"""Ethical scraping utilities including robots.txt checking and compliance."""

import asyncio
import aiohttp
from urllib.robotparser import RobotFileParser
from urllib.parse import urljoin, urlparse
from typing import Optional, Dict, Any
from loguru import logger
import time


class EthicalScraper:
    """Handles ethical scraping practices and compliance."""
    
    def __init__(self, user_agent: str = "JobScraper/1.0"):
        self.user_agent = user_agent
        self.robots_cache: Dict[str, RobotFileParser] = {}
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def initialize(self):
        """Initialize HTTP session."""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={'User-Agent': self.user_agent}
        )
    
    async def close(self):
        """Close HTTP session."""
        if self.session:
            await self.session.close()
    
    async def check_robots_txt(self, url: str) -> bool:
        """
        Check if URL is allowed by robots.txt.
        
        Args:
            url: URL to check
            
        Returns:
            True if allowed, False if blocked
        """
        try:
            parsed_url = urlparse(url)
            base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
            
            # Check cache first
            if base_url in self.robots_cache:
                rp = self.robots_cache[base_url]
            else:
                # Fetch robots.txt
                robots_url = urljoin(base_url, "/robots.txt")
                rp = RobotFileParser()
                rp.set_url(robots_url)
                
                try:
                    if self.session:
                        async with self.session.get(robots_url) as response:
                            if response.status == 200:
                                content = await response.text()
                                rp.set_url(robots_url)
                                rp.read()
                            else:
                                # If robots.txt doesn't exist, assume allowed
                                rp = None
                except Exception as e:
                    logger.debug(f"Could not fetch robots.txt for {base_url}: {e}")
                    rp = None
                
                self.robots_cache[base_url] = rp
            
            if rp is None:
                return True  # No robots.txt, assume allowed
            
            # Check if our user agent can fetch the URL
            can_fetch = rp.can_fetch(self.user_agent, url)
            
            if not can_fetch:
                logger.warning(f"🚫 Blocked by robots.txt: {url}")
            
            return can_fetch
            
        except Exception as e:
            logger.warning(f"⚠️ Error checking robots.txt for {url}: {e}")
            return True  # Assume allowed on error
    
    async def add_delay(self, delay_seconds: float = 2.0):
        """Add delay between requests for ethical scraping."""
        if delay_seconds > 0:
            logger.debug(f"⏳ Adding {delay_seconds}s delay for ethical scraping")
            await asyncio.sleep(delay_seconds)
    
    def is_off_peak_hours(self) -> bool:
        """
        Check if current time is during off-peak hours (optional).
        
        Returns:
            True if during off-peak hours (9 PM - 6 AM)
        """
        current_hour = time.localtime().tm_hour
        return current_hour >= 21 or current_hour <= 6
    
    def should_respect_noindex(self, html_content: str) -> bool:
        """
        Check if page has noindex meta tag.
        
        Args:
            html_content: HTML content to check
            
        Returns:
            True if page should not be indexed
        """
        import re
        noindex_patterns = [
            r'<meta[^>]*name=["\']robots["\'][^>]*content=["\'][^>]*noindex',
            r'<meta[^>]*content=["\'][^>]*noindex[^>]*name=["\']robots["\']',
        ]
        
        for pattern in noindex_patterns:
            if re.search(pattern, html_content, re.IGNORECASE):
                return True
        
        return False
    
    async def validate_job_url(self, url: str) -> bool:
        """
        Validate that a job URL is publicly accessible.
        
        Args:
            url: Job URL to validate
            
        Returns:
            True if URL appears to be a valid job posting
        """
        try:
            if not self.session:
                return True  # Skip validation if no session
            
            # Check if URL looks like a job posting
            job_indicators = ['job', 'career', 'position', 'opening', 'vacancy']
            url_lower = url.lower()
            
            if not any(indicator in url_lower for indicator in job_indicators):
                return False
            
            # Quick HEAD request to check if URL is accessible
            async with self.session.head(url, allow_redirects=True) as response:
                return response.status == 200
                
        except Exception as e:
            logger.debug(f"Could not validate job URL {url}: {e}")
            return True  # Assume valid on error
    
    def extract_domain_from_url(self, url: str) -> str:
        """Extract domain from URL for rate limiting."""
        return urlparse(url).netloc
    
    async def log_scraping_activity(self, company_name: str, url: str, 
                                  jobs_found: int, status: str, 
                                  error_message: str = None):
        """
        Log scraping activity for audit trail.
        
        Args:
            company_name: Name of company being scraped
            url: URL being scraped
            jobs_found: Number of jobs found
            status: Status of scraping (success, error, blocked, etc.)
            error_message: Error message if applicable
        """
        log_data = {
            'company': company_name,
            'url': url,
            'jobs_found': jobs_found,
            'status': status,
            'timestamp': time.time(),
            'user_agent': self.user_agent
        }
        
        if error_message:
            log_data['error'] = error_message
        
        logger.info(f"📊 Scraping activity: {log_data}")


# Global ethical scraper instance
ethical_scraper = EthicalScraper()
