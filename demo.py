"""Demo script showing the Australian job scraper in action."""

import asyncio
import os
import sys
from loguru import logger
from dotenv import load_dotenv

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from company_loader import company_loader
from ats_detector import ats_detector
from job_scraper import JobScraper

load_dotenv()


async def demo_ats_detection():
    """Demonstrate ATS detection on real company URLs."""
    logger.info("🔍 ATS Detection Demo")
    logger.info("=" * 50)
    
    # Sample company URLs (these are real examples)
    demo_urls = [
        ("Commonwealth Bank", "https://www.commbank.com.au/careers"),
        ("Woolworths", "https://www.woolworthsgroup.com.au/page/careers/"),
        ("Telstra", "https://www.telstra.com.au/careers"),
        ("Atlassian", "https://www.atlassian.com/careers"),
        ("BHP", "https://www.bhp.com/careers"),
        ("Qantas", "https://www.qantas.com/au/en/careers.html"),
    ]
    
    for company_name, url in demo_urls:
        platform = ats_detector.identify_ats_platform(url)
        config = ats_detector.get_platform_scraper_config(platform)
        
        logger.info(f"🏢 {company_name}")
        logger.info(f"   URL: {url}")
        logger.info(f"   ATS: {platform}")
        logger.info(f"   Selectors: {len(config)} configured")
        logger.info("")


async def demo_company_loading():
    """Demonstrate company loading and statistics."""
    logger.info("📊 Company Loading Demo")
    logger.info("=" * 50)
    
    # Load companies
    companies = company_loader.load_companies_from_csv()
    stats = company_loader.get_company_statistics()
    
    logger.info(f"Total Companies: {stats['total_companies']}")
    logger.info("")
    
    # Show industry breakdown
    logger.info("Industry Breakdown:")
    for industry, count in sorted(stats['by_industry'].items()):
        logger.info(f"  {industry}: {count} companies")
    
    logger.info("")
    
    # Show size breakdown
    logger.info("Size Breakdown:")
    for size, count in sorted(stats['by_size'].items()):
        logger.info(f"  {size}: {count} companies")
    
    logger.info("")
    
    # Show sample companies
    logger.info("Sample Companies:")
    for i, company in enumerate(companies[:10]):
        logger.info(f"  {i+1:2d}. {company['company_name']:<25} | {company['industry']:<20} | {company['size']}")
    
    logger.info("")


async def demo_scraper_initialization():
    """Demonstrate scraper initialization."""
    logger.info("🚀 Scraper Initialization Demo")
    logger.info("=" * 50)
    
    try:
        scraper = JobScraper()
        await scraper.initialize()
        
        logger.info("✅ Scraper initialized successfully")
        logger.info(f"   Headless mode: {scraper.headless}")
        logger.info(f"   User agent: {scraper.user_agent[:50]}...")
        logger.info(f"   Viewport: {scraper.viewport_width}x{scraper.viewport_height}")
        logger.info(f"   Rate limit: {scraper.rate_limiter.requests_per_minute} req/min")
        
        await scraper.close()
        logger.info("✅ Scraper closed successfully")
        
    except Exception as e:
        logger.error(f"❌ Scraper initialization failed: {e}")
    
    logger.info("")


def demo_job_hash_calculation():
    """Demonstrate job hash calculation for deduplication."""
    logger.info("🔐 Job Hash Calculation Demo")
    logger.info("=" * 50)
    
    scraper = JobScraper()
    
    # Sample jobs
    sample_jobs = [
        {
            'job_title': 'Software Engineer',
            'company_name': 'Atlassian',
            'location': 'Sydney, NSW',
            'description': 'We are looking for a talented software engineer to join our team...'
        },
        {
            'job_title': 'Software Engineer',
            'company_name': 'Atlassian',
            'location': 'Sydney, NSW',
            'description': 'We are looking for a talented software engineer to join our team...'
        },
        {
            'job_title': 'Senior Software Engineer',
            'company_name': 'Atlassian',
            'location': 'Sydney, NSW',
            'description': 'We are looking for a talented software engineer to join our team...'
        },
        {
            'job_title': 'Software Engineer',
            'company_name': 'Atlassian',
            'location': 'Melbourne, VIC',
            'description': 'We are looking for a talented software engineer to join our team...'
        }
    ]
    
    logger.info("Sample jobs and their content hashes:")
    for i, job in enumerate(sample_jobs, 1):
        hash_value = scraper.compute_job_hash(job)
        logger.info(f"  {i}. {job['job_title']} at {job['company_name']} ({job['location']})")
        logger.info(f"     Hash: {hash_value}")
    
    logger.info("")
    logger.info("Note: Jobs 1 and 2 have identical hashes (duplicates)")
    logger.info("      Jobs 3 and 4 have different hashes (different content)")
    logger.info("")


async def demo_rate_limiting():
    """Demonstrate rate limiting functionality."""
    logger.info("⏱️ Rate Limiting Demo")
    logger.info("=" * 50)
    
    from rate_limiter import RateLimiter
    
    rate_limiter = RateLimiter(requests_per_minute=3)
    
    logger.info("Simulating rapid requests to demonstrate rate limiting...")
    
    start_time = asyncio.get_event_loop().time()
    
    for i in range(5):
        await rate_limiter.wait_if_needed("https://example.com")
        current_time = asyncio.get_event_loop().time()
        elapsed = current_time - start_time
        logger.info(f"  Request {i+1}: {elapsed:.1f}s elapsed")
    
    total_time = asyncio.get_event_loop().time() - start_time
    logger.info(f"Total time for 5 requests: {total_time:.1f}s")
    logger.info("")


async def main():
    """Run the complete demo."""
    # Create necessary directories
    os.makedirs("logs", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    os.makedirs("output", exist_ok=True)
    
    # Configure logging
    logger.remove()
    logger.add(
        "logs/demo.log",
        rotation="10 MB",
        retention="1 day",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
    )
    logger.add(
        lambda msg: print(msg, end=""),
        level="INFO",
        format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}"
    )
    
    logger.info("🎬 Australian Job Scraper Demo")
    logger.info("=" * 60)
    logger.info("")
    
    # Run demos
    await demo_company_loading()
    await demo_ats_detection()
    await demo_scraper_initialization()
    demo_job_hash_calculation()
    await demo_rate_limiting()
    
    logger.info("🎉 Demo completed successfully!")
    logger.info("")
    logger.info("To run the full scraper:")
    logger.info("  1. Set up PostgreSQL database")
    logger.info("  2. Configure .env file with database credentials")
    logger.info("  3. Run: python main.py")
    logger.info("")


if __name__ == "__main__":
    asyncio.run(main())
