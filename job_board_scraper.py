"""Job board scraper targeting specific ATS platforms."""

import asyncio
import re
from typing import List, Dict, Any, Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from loguru import logger
import os
from dotenv import load_dotenv
from datetime import datetime
import hashlib

from database import db_manager
from rate_limiter import RateLimiter, ProxyRotator, RetryManager
from ethical_scraper import ethical_scraper

load_dotenv()


class JobBoardScraper:
    """Scrapes jobs from major ATS job boards."""
    
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.rate_limiter = RateLimiter(int(os.getenv("REQUESTS_PER_MINUTE", "10")))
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
        logger.info("✅ Job board scraper initialized")
    
    async def close(self):
        """Close browser and cleanup."""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        await ethical_scraper.close()
        logger.info("✅ Job board scraper closed")
    
    async def create_browser_context(self) -> BrowserContext:
        """Create a new browser context with proxy if available."""
        if not self.browser:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=self.headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor',
                    '--no-sandbox',
                    '--disable-dev-shm-usage'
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
        """Compute content-based hash for job deduplication."""
        title = (job.get('job_title', '') or '').lower().strip()
        company = (job.get('company_name', '') or '').lower().strip()
        location = (job.get('location', '') or '').lower().strip()
        description = (job.get('description', '') or '')[:500]
        
        hash_content = f"{title}_{company}_{location}_{description}"
        
        return hashlib.blake2b(
            hash_content.encode('utf-8'),
            digest_size=16
        ).hexdigest()
    
    async def scrape_workday_jobs(self) -> List[Dict[str, Any]]:
        """Scrape jobs from Workday job boards."""
        logger.info("🔍 Scraping Workday job boards...")
        
        workday_urls = [
            "https://myworkdayjobs.com/",
            "https://wd1.myworkdayjobs.com/",
            "https://wd5.myworkdayjobs.com/"
        ]
        
        all_jobs = []
        
        for url in workday_urls:
            try:
                jobs = await self._scrape_workday_url(url)
                all_jobs.extend(jobs)
                logger.info(f"✅ Found {len(jobs)} jobs from {url}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to scrape {url}: {e}")
        
        return all_jobs
    
    async def _scrape_workday_url(self, base_url: str) -> List[Dict[str, Any]]:
        """Scrape jobs from a specific Workday URL."""
        jobs = []
        
        try:
            context = await self.create_browser_context()
            page = await context.new_page()
            
            # Navigate to Workday job board
            await page.goto(base_url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)
            
            # Look for job listings
            job_elements = await page.query_selector_all('[data-automation-id="jobTitle"]')
            
            for element in job_elements:
                try:
                    # Extract job title
                    title_elem = await element.query_selector('a')
                    if not title_elem:
                        continue
                    
                    job_title = await title_elem.inner_text()
                    job_url = await title_elem.get_attribute('href')
                    
                    if not job_title or not job_url:
                        continue
                    
                    # Make URL absolute
                    if job_url.startswith('/'):
                        job_url = base_url.rstrip('/') + job_url
                    
                    # Extract company name
                    company_elem = await element.query_selector('[data-automation-id="companyName"]')
                    company_name = await company_elem.inner_text() if company_elem else "Unknown Company"
                    
                    # Extract location
                    location_elem = await element.query_selector('[data-automation-id="locations"]')
                    location = await location_elem.inner_text() if location_elem else ""
                    
                    job = {
                        'job_title': job_title.strip(),
                        'job_url': job_url,
                        'company_name': company_name.strip(),
                        'location': location.strip(),
                        'job_type': 'Full-time',  # Default
                        'description': '',
                        'ats_platform': 'workday',
                        'content_hash': ''
                    }
                    
                    # Compute hash
                    job['content_hash'] = self.compute_job_hash(job)
                    jobs.append(job)
                    
                except Exception as e:
                    logger.debug(f"Error processing Workday job element: {e}")
                    continue
            
            await page.close()
            
        except Exception as e:
            logger.error(f"Error scraping Workday URL {base_url}: {e}")
        
        return jobs
    
    async def scrape_greenhouse_jobs(self) -> List[Dict[str, Any]]:
        """Scrape jobs from Greenhouse job boards."""
        logger.info("🔍 Scraping Greenhouse job boards...")
        
        # Common Greenhouse job board patterns
        greenhouse_urls = [
            "https://boards.greenhouse.io/",
            "https://boards.greenhouse.io/atlassian",
            "https://boards.greenhouse.io/canva",
            "https://boards.greenhouse.io/airwallex",
            "https://boards.greenhouse.io/safetyculture"
        ]
        
        all_jobs = []
        
        for url in greenhouse_urls:
            try:
                jobs = await self._scrape_greenhouse_url(url)
                all_jobs.extend(jobs)
                logger.info(f"✅ Found {len(jobs)} jobs from {url}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to scrape {url}: {e}")
        
        return all_jobs
    
    async def _scrape_greenhouse_url(self, url: str) -> List[Dict[str, Any]]:
        """Scrape jobs from a specific Greenhouse URL."""
        jobs = []
        
        try:
            context = await self.create_browser_context()
            page = await context.new_page()
            
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)
            
            # Look for job listings
            job_elements = await page.query_selector_all('.opening')
            
            for element in job_elements:
                try:
                    # Extract job title and URL
                    title_elem = await element.query_selector('a')
                    if not title_elem:
                        continue
                    
                    job_title = await title_elem.inner_text()
                    job_url = await title_elem.get_attribute('href')
                    
                    if not job_title or not job_url:
                        continue
                    
                    # Make URL absolute
                    if job_url.startswith('/'):
                        job_url = url.rstrip('/') + job_url
                    
                    # Extract location
                    location_elem = await element.query_selector('.location')
                    location = await location_elem.inner_text() if location_elem else ""
                    
                    # Extract company name from URL or page
                    company_name = self._extract_company_from_greenhouse_url(url)
                    
                    job = {
                        'job_title': job_title.strip(),
                        'job_url': job_url,
                        'company_name': company_name,
                        'location': location.strip(),
                        'job_type': 'Full-time',
                        'description': '',
                        'ats_platform': 'greenhouse',
                        'content_hash': ''
                    }
                    
                    job['content_hash'] = self.compute_job_hash(job)
                    jobs.append(job)
                    
                except Exception as e:
                    logger.debug(f"Error processing Greenhouse job element: {e}")
                    continue
            
            await page.close()
            
        except Exception as e:
            logger.error(f"Error scraping Greenhouse URL {url}: {e}")
        
        return jobs
    
    def _extract_company_from_greenhouse_url(self, url: str) -> str:
        """Extract company name from Greenhouse URL."""
        # Extract company from URL like https://boards.greenhouse.io/atlassian
        parts = url.split('/')
        if len(parts) > 3:
            company = parts[-1]
            return company.replace('-', ' ').title()
        return "Unknown Company"
    
    async def scrape_lever_jobs(self) -> List[Dict[str, Any]]:
        """Scrape jobs from Lever job boards."""
        logger.info("🔍 Scraping Lever job boards...")
        
        lever_urls = [
            "https://jobs.lever.co/",
            "https://jobs.lever.co/atlassian",
            "https://jobs.lever.co/canva",
            "https://jobs.lever.co/airwallex"
        ]
        
        all_jobs = []
        
        for url in lever_urls:
            try:
                jobs = await self._scrape_lever_url(url)
                all_jobs.extend(jobs)
                logger.info(f"✅ Found {len(jobs)} jobs from {url}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to scrape {url}: {e}")
        
        return all_jobs
    
    async def _scrape_lever_url(self, url: str) -> List[Dict[str, Any]]:
        """Scrape jobs from a specific Lever URL."""
        jobs = []
        
        try:
            context = await self.create_browser_context()
            page = await context.new_page()
            
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)
            
            # Look for job listings
            job_elements = await page.query_selector_all('.posting')
            
            for element in job_elements:
                try:
                    # Extract job title and URL
                    title_elem = await element.query_selector('.posting-title a')
                    if not title_elem:
                        continue
                    
                    job_title = await title_elem.inner_text()
                    job_url = await title_elem.get_attribute('href')
                    
                    if not job_title or not job_url:
                        continue
                    
                    # Make URL absolute
                    if job_url.startswith('/'):
                        job_url = url.rstrip('/') + job_url
                    
                    # Extract location
                    location_elem = await element.query_selector('.posting-categories')
                    location = await location_elem.inner_text() if location_elem else ""
                    
                    # Extract company name
                    company_name = self._extract_company_from_lever_url(url)
                    
                    job = {
                        'job_title': job_title.strip(),
                        'job_url': job_url,
                        'company_name': company_name,
                        'location': location.strip(),
                        'job_type': 'Full-time',
                        'description': '',
                        'ats_platform': 'lever',
                        'content_hash': ''
                    }
                    
                    job['content_hash'] = self.compute_job_hash(job)
                    jobs.append(job)
                    
                except Exception as e:
                    logger.debug(f"Error processing Lever job element: {e}")
                    continue
            
            await page.close()
            
        except Exception as e:
            logger.error(f"Error scraping Lever URL {url}: {e}")
        
        return jobs
    
    def _extract_company_from_lever_url(self, url: str) -> str:
        """Extract company name from Lever URL."""
        parts = url.split('/')
        if len(parts) > 3:
            company = parts[-1]
            return company.replace('-', ' ').title()
        return "Unknown Company"
    
    async def scrape_smartrecruiters_jobs(self) -> List[Dict[str, Any]]:
        """Scrape jobs from SmartRecruiters job boards."""
        logger.info("🔍 Scraping SmartRecruiters job boards...")
        
        smartrecruiters_urls = [
            "https://jobs.smartrecruiters.com/",
            "https://jobs.smartrecruiters.com/atlassian",
            "https://jobs.smartrecruiters.com/canva"
        ]
        
        all_jobs = []
        
        for url in smartrecruiters_urls:
            try:
                jobs = await self._scrape_smartrecruiters_url(url)
                all_jobs.extend(jobs)
                logger.info(f"✅ Found {len(jobs)} jobs from {url}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to scrape {url}: {e}")
        
        return all_jobs
    
    async def _scrape_smartrecruiters_url(self, url: str) -> List[Dict[str, Any]]:
        """Scrape jobs from a specific SmartRecruiters URL."""
        jobs = []
        
        try:
            context = await self.create_browser_context()
            page = await context.new_page()
            
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)
            
            # Look for job listings
            job_elements = await page.query_selector_all('.opening')
            
            for element in job_elements:
                try:
                    # Extract job title and URL
                    title_elem = await element.query_selector('a')
                    if not title_elem:
                        continue
                    
                    job_title = await title_elem.inner_text()
                    job_url = await title_elem.get_attribute('href')
                    
                    if not job_title or not job_url:
                        continue
                    
                    # Make URL absolute
                    if job_url.startswith('/'):
                        job_url = url.rstrip('/') + job_url
                    
                    # Extract location
                    location_elem = await element.query_selector('.location')
                    location = await location_elem.inner_text() if location_elem else ""
                    
                    # Extract company name
                    company_name = self._extract_company_from_smartrecruiters_url(url)
                    
                    job = {
                        'job_title': job_title.strip(),
                        'job_url': job_url,
                        'company_name': company_name,
                        'location': location.strip(),
                        'job_type': 'Full-time',
                        'description': '',
                        'ats_platform': 'smartrecruiters',
                        'content_hash': ''
                    }
                    
                    job['content_hash'] = self.compute_job_hash(job)
                    jobs.append(job)
                    
                except Exception as e:
                    logger.debug(f"Error processing SmartRecruiters job element: {e}")
                    continue
            
            await page.close()
            
        except Exception as e:
            logger.error(f"Error scraping SmartRecruiters URL {url}: {e}")
        
        return jobs
    
    def _extract_company_from_smartrecruiters_url(self, url: str) -> str:
        """Extract company name from SmartRecruiters URL."""
        parts = url.split('/')
        if len(parts) > 3:
            company = parts[-1]
            return company.replace('-', ' ').title()
        return "Unknown Company"
    
    async def scrape_icims_jobs(self) -> List[Dict[str, Any]]:
        """Scrape jobs from iCIMS job boards."""
        logger.info("🔍 Scraping iCIMS job boards...")
        
        icims_urls = [
            "https://icims.com/jobs",
            "https://careers.icims.com"
        ]
        
        all_jobs = []
        
        for url in icims_urls:
            try:
                jobs = await self._scrape_icims_url(url)
                all_jobs.extend(jobs)
                logger.info(f"✅ Found {len(jobs)} jobs from {url}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to scrape {url}: {e}")
        
        return all_jobs
    
    async def _scrape_icims_url(self, url: str) -> List[Dict[str, Any]]:
        """Scrape jobs from a specific iCIMS URL."""
        jobs = []
        
        try:
            context = await self.create_browser_context()
            page = await context.new_page()
            
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)
            
            # Look for job listings
            job_elements = await page.query_selector_all('.job')
            
            for element in job_elements:
                try:
                    # Extract job title and URL
                    title_elem = await element.query_selector('a')
                    if not title_elem:
                        continue
                    
                    job_title = await title_elem.inner_text()
                    job_url = await title_elem.get_attribute('href')
                    
                    if not job_title or not job_url:
                        continue
                    
                    # Make URL absolute
                    if job_url.startswith('/'):
                        job_url = url.rstrip('/') + job_url
                    
                    # Extract location
                    location_elem = await element.query_selector('.location')
                    location = await location_elem.inner_text() if location_elem else ""
                    
                    job = {
                        'job_title': job_title.strip(),
                        'job_url': job_url,
                        'company_name': "iCIMS Company",
                        'location': location.strip(),
                        'job_type': 'Full-time',
                        'description': '',
                        'ats_platform': 'icims',
                        'content_hash': ''
                    }
                    
                    job['content_hash'] = self.compute_job_hash(job)
                    jobs.append(job)
                    
                except Exception as e:
                    logger.debug(f"Error processing iCIMS job element: {e}")
                    continue
            
            await page.close()
            
        except Exception as e:
            logger.error(f"Error scraping iCIMS URL {url}: {e}")
        
        return jobs
    
    async def scrape_all_job_boards(self) -> List[Dict[str, Any]]:
        """Scrape jobs from all job boards."""
        logger.info("🚀 Starting comprehensive job board scraping...")
        
        all_jobs = []
        
        # Scrape from all ATS platforms
        scrapers = [
            ("Workday", self.scrape_workday_jobs),
            ("Greenhouse", self.scrape_greenhouse_jobs),
            ("Lever", self.scrape_lever_jobs),
            ("SmartRecruiters", self.scrape_smartrecruiters_jobs),
            ("iCIMS", self.scrape_icims_jobs),
        ]
        
        for platform_name, scraper_func in scrapers:
            try:
                logger.info(f"📊 Scraping {platform_name}...")
                jobs = await scraper_func()
                all_jobs.extend(jobs)
                logger.success(f"✅ Found {len(jobs)} jobs from {platform_name}")
                
                # Add delay between platforms
                await asyncio.sleep(5)
                
            except Exception as e:
                logger.error(f"❌ Failed to scrape {platform_name}: {e}")
        
        # Remove duplicates based on content hash
        unique_jobs = []
        seen_hashes = set()
        
        for job in all_jobs:
            if job['content_hash'] not in seen_hashes:
                unique_jobs.append(job)
                seen_hashes.add(job['content_hash'])
        
        logger.info(f"📊 Total unique jobs found: {len(unique_jobs)}")
        return unique_jobs
    
    async def save_jobs(self, jobs: List[Dict[str, Any]]):
        """Save jobs to database."""
        saved_count = 0
        
        for job in jobs:
            try:
                await db_manager.insert_job(job)
                saved_count += 1
            except Exception as e:
                logger.warning(f"⚠️ Failed to save job: {e}")
        
        logger.info(f"💾 Saved {saved_count}/{len(jobs)} jobs to database")


async def main():
    """Main function to run job board scraping."""
    scraper = JobBoardScraper()
    
    try:
        await scraper.initialize()
        
        # Scrape all job boards
        jobs = await scraper.scrape_all_job_boards()
        
        if jobs:
            # Save to database
            await scraper.save_jobs(jobs)
            
            # Print summary
            logger.success(f"🎉 Scraping complete! Found {len(jobs)} jobs")
            
            # Show sample jobs
            logger.info("📋 Sample jobs found:")
            for i, job in enumerate(jobs[:5]):
                logger.info(f"   {i+1}. {job['job_title']} at {job['company_name']} ({job['ats_platform']})")
        else:
            logger.warning("⚠️ No jobs found from any job boards")
        
    except Exception as e:
        logger.error(f"❌ Scraping failed: {e}")
        raise
    finally:
        await scraper.close()


if __name__ == "__main__":
    asyncio.run(main())
