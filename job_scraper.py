"""Main job scraper with Playwright integration and ATS-specific extraction."""

import asyncio
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from loguru import logger
import os
from dotenv import load_dotenv

from database import db_manager
from ats_detector import ats_detector
from rate_limiter import RateLimiter, ProxyRotator, RetryManager
from ethical_scraper import ethical_scraper

load_dotenv()


class JobScraper:
    """Main job scraper with Playwright and ATS detection."""
    
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.rate_limiter = RateLimiter(int(os.getenv("REQUESTS_PER_MINUTE", "5")))
        self.proxy_rotator = ProxyRotator(
            os.getenv("PROXY_FILE", "data/proxies.txt"),
            int(os.getenv("PROXY_COOLDOWN_MINUTES", "5"))
        )
        self.retry_manager = RetryManager()
        self.headless = os.getenv("HEADLESS", "true").lower() == "true"
        self.user_agent = os.getenv("USER_AGENT", 
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        self.viewport_width = int(os.getenv("VIEWPORT_WIDTH", "1920"))
        self.viewport_height = int(os.getenv("VIEWPORT_HEIGHT", "1080"))
    
    async def initialize(self):
        """Initialize browser and load proxies."""
        await ethical_scraper.initialize()
        await self.proxy_rotator.load_proxies()
        logger.info("✅ Job scraper initialized")
    
    async def close(self):
        """Close browser and cleanup."""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        await ethical_scraper.close()
        logger.info("✅ Job scraper closed")
    
    async def create_browser_context(self) -> BrowserContext:
        """Create a new browser context with proxy if available."""
        if not self.browser:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=self.headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor'
                ]
            )
        
        # Get proxy if available
        proxy_config = None
        proxy = await self.proxy_rotator.get_proxy()
        if proxy:
            proxy_config = self.proxy_rotator.get_playwright_proxy_config(proxy)
        
        # Create context with proxy
        context_options = {
            'user_agent': self.user_agent,
            'viewport': {'width': self.viewport_width, 'height': self.viewport_height},
            'ignore_https_errors': True
        }
        
        if proxy_config:
            context_options['proxy'] = proxy_config
        
        self.context = await self.browser.new_context(**context_options)
        return self.context
    
    def compute_job_hash(self, job: Dict[str, Any]) -> str:
        """
        Compute content-based hash for job deduplication.
        
        Args:
            job: Job dictionary with title, company, location, description
            
        Returns:
            Blake2b hash as hex string
        """
        # Normalize fields for consistent hashing
        title = (job.get('job_title', '') or '').lower().strip()
        company = (job.get('company_name', '') or '').lower().strip()
        location = (job.get('location', '') or '').lower().strip()
        description = (job.get('description', '') or '')[:500]  # First 500 chars
        
        # Create hash content
        hash_content = f"{title}_{company}_{location}_{description}"
        
        # Use Blake2b for fast, secure hashing
        return hashlib.blake2b(
            hash_content.encode('utf-8'),
            digest_size=16
        ).hexdigest()
    
    async def scrape_company_jobs(self, company: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Scrape jobs for a single company.
        
        Args:
            company: Company dictionary with name, career_url, etc.
            
        Returns:
            List of job dictionaries
        """
        company_name = company['company_name']
        career_url = company['career_url']
        
        try:
            # Check robots.txt
            if not await ethical_scraper.check_robots_txt(career_url):
                await db_manager.log_scrape_attempt(
                    company_name, career_url, "blocked", 0, "Blocked by robots.txt"
                )
                return []
            
            # Rate limiting
            await self.rate_limiter.wait_if_needed(career_url)
            
            # Detect ATS platform
            ats_platform = ats_detector.identify_ats_platform(career_url)
            logger.info(f"🔍 Detected ATS: {ats_platform} for {company_name}")
            
            # Update company ATS platform
            company['ats_platform'] = ats_platform
            await db_manager.insert_company(company)
            
            # Scrape jobs with retry logic
            jobs = await self.retry_manager.retry_with_backoff(
                self._scrape_jobs_with_playwright, company_name, career_url, ats_platform
            )
            
            # Log successful scrape
            await db_manager.log_scrape_attempt(
                company_name, career_url, "success", len(jobs)
            )
            
            logger.success(f"✅ Scraped {len(jobs)} jobs from {company_name}")
            return jobs
            
        except Exception as e:
            error_msg = f"Failed to scrape {company_name}: {str(e)}"
            logger.error(f"❌ {error_msg}")
            
            await db_manager.log_scrape_attempt(
                company_name, career_url, "error", 0, error_msg
            )
            return []
    
    async def _scrape_jobs_with_playwright(self, company_name: str, 
                                         career_url: str, ats_platform: str) -> List[Dict[str, Any]]:
        """Scrape jobs using Playwright with ATS-specific extraction."""
        page = None
        
        try:
            # Create browser context
            context = await self.create_browser_context()
            page = await context.new_page()
            
            # Navigate to career page
            logger.debug(f"🌐 Navigating to {career_url}")
            await page.goto(career_url, wait_until="networkidle", timeout=30000)
            
            # Wait for JavaScript to render
            await asyncio.sleep(2)
            
            # Get page content for ATS detection
            html_content = await page.content()
            
            # Re-detect ATS with page content if needed
            if ats_platform == "custom":
                ats_platform = ats_detector.identify_ats_platform(career_url, html_content)
                logger.debug(f"🔍 Re-detected ATS from content: {ats_platform}")
            
            # Get platform-specific selectors
            config = ats_detector.get_platform_scraper_config(ats_platform)
            
            # Wait for job elements to load
            try:
                await page.wait_for_selector(config['wait_selector'], timeout=10000)
            except:
                logger.warning(f"⚠️ Job selector not found: {config['wait_selector']}")
            
            # Extract jobs using JavaScript
            jobs = await page.evaluate(f"""
                () => {{
                    const jobElements = document.querySelectorAll('{config['job_selector']}');
                    const jobs = [];
                    
                    jobElements.forEach((element, index) => {{
                        try {{
                            const titleElement = element.querySelector('{config['title_selector']}');
                            const locationElement = element.querySelector('{config['location_selector']}');
                            
                            if (titleElement) {{
                                const job = {{
                                    job_title: titleElement.textContent?.trim() || '',
                                    job_url: titleElement.href || '',
                                    location: locationElement?.textContent?.trim() || '',
                                    job_type: '',
                                    description: '',
                                    company_name: '{company_name}',
                                    ats_platform: '{ats_platform}'
                                }};
                                
                                // Extract additional details if available
                                const typeElement = element.querySelector('.job-type, .employment-type, .type');
                                if (typeElement) {{
                                    job.job_type = typeElement.textContent?.trim() || '';
                                }}
                                
                                const descElement = element.querySelector('.description, .summary, .job-summary');
                                if (descElement) {{
                                    job.description = descElement.textContent?.trim() || '';
                                }}
                                
                                jobs.push(job);
                            }}
                        }} catch (e) {{
                            console.log('Error processing job element:', e);
                        }}
                    }});
                    
                    return jobs;
                }}
            """)
            
            # Process and validate jobs
            processed_jobs = []
            for job in jobs:
                if job.get('job_title') and job.get('job_url'):
                    # Validate job URL
                    if await ethical_scraper.validate_job_url(job['job_url']):
                        # Compute content hash
                        job['content_hash'] = self.compute_job_hash(job)
                        processed_jobs.append(job)
            
            return processed_jobs
            
        except Exception as e:
            logger.error(f"❌ Playwright error for {company_name}: {e}")
            raise
        finally:
            if page:
                await page.close()
    
    async def save_jobs(self, jobs: List[Dict[str, Any]]):
        """Save jobs to database with deduplication."""
        saved_count = 0
        
        for job in jobs:
            try:
                await db_manager.insert_job(job)
                saved_count += 1
            except Exception as e:
                logger.warning(f"⚠️ Failed to save job: {e}")
        
        logger.info(f"💾 Saved {saved_count}/{len(jobs)} jobs to database")
    
    async def scrape_batch(self, companies: List[Dict[str, Any]], 
                          max_concurrent: int = 10) -> List[Dict[str, Any]]:
        """
        Scrape a batch of companies with concurrency control.
        
        Args:
            companies: List of company dictionaries
            max_concurrent: Maximum concurrent scrapers
            
        Returns:
            List of all scraped jobs
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        all_jobs = []
        
        async def scrape_with_semaphore(company):
            async with semaphore:
                jobs = await self.scrape_company_jobs(company)
                if jobs:
                    await self.save_jobs(jobs)
                    all_jobs.extend(jobs)
                return jobs
        
        # Process companies in parallel
        tasks = [scrape_with_semaphore(company) for company in companies]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Log results
        successful = sum(1 for r in results if isinstance(r, list) and r)
        failed = len(results) - successful
        
        logger.info(f"📊 Batch complete: {successful} successful, {failed} failed")
        
        return all_jobs
