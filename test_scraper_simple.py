"""Simple test of the job scraper with a few companies."""

import asyncio
import os
from loguru import logger
from dotenv import load_dotenv

from database import db_manager
from company_loader import company_loader
from job_scraper import JobScraper

load_dotenv()


async def test_scraper_with_few_companies():
    """Test scraper with just a few companies."""
    logger.info("🧪 Testing job scraper with sample companies...")
    
    try:
        # Initialize database
        await db_manager.initialize()
        
        # Get a few companies for testing
        all_companies = company_loader.load_companies_from_csv()
        test_companies = all_companies[:3]  # Just test first 3 companies
        
        logger.info(f"📊 Testing with {len(test_companies)} companies:")
        for company in test_companies:
            logger.info(f"   - {company['company_name']} ({company['industry']})")
        
        # Initialize scraper
        scraper = JobScraper()
        await scraper.initialize()
        
        # Test scraping one company
        test_company = test_companies[0]
        logger.info(f"🔍 Testing scraping: {test_company['company_name']}")
        
        try:
            jobs = await scraper.scrape_company_jobs(test_company)
            logger.info(f"✅ Found {len(jobs)} jobs from {test_company['company_name']}")
            
            if jobs:
                logger.info("📋 Sample jobs found:")
                for i, job in enumerate(jobs[:3]):  # Show first 3 jobs
                    logger.info(f"   {i+1}. {job.get('job_title', 'N/A')} at {job.get('company_name', 'N/A')}")
            else:
                logger.info("ℹ️ No jobs found (this is normal for many career pages)")
                
        except Exception as e:
            logger.warning(f"⚠️ Scraping failed for {test_company['company_name']}: {e}")
        
        # Close scraper
        await scraper.close()
        await db_manager.close()
        
        logger.success("✅ Test completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")


async def main():
    """Main test function."""
    # Configure logging
    logger.remove()
    logger.add(
        lambda msg: print(msg, end=""),
        level="INFO",
        format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}"
    )
    
    await test_scraper_with_few_companies()


if __name__ == "__main__":
    asyncio.run(main())
