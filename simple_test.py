"""Simple test script to verify basic functionality without database."""

import asyncio
import os
import sys
from loguru import logger

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from company_loader import company_loader
from ats_detector import ats_detector
from rate_limiter import RateLimiter, ProxyRotator
from ethical_scraper import ethical_scraper


def test_company_loading():
    """Test company loading from CSV."""
    logger.info("🧪 Testing company loading...")
    
    try:
        companies = company_loader.load_companies_from_csv()
        logger.success(f"✅ Loaded {len(companies)} companies from CSV")
        
        # Test statistics
        stats = company_loader.get_company_statistics()
        logger.info(f"📊 Company statistics: {stats}")
        
        # Show first few companies
        logger.info("📋 First 5 companies:")
        for i, company in enumerate(companies[:5]):
            logger.info(f"  {i+1}. {company['company_name']} - {company['industry']}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Company loading test failed: {e}")
        return False


def test_ats_detection():
    """Test ATS platform detection."""
    logger.info("🧪 Testing ATS detection...")
    
    try:
        # Test URL patterns
        test_urls = [
            "https://myworkdayjobs.com/company/careers",
            "https://boards.greenhouse.io/company/jobs",
            "https://jobs.lever.co/company",
            "https://jobs.smartrecruiters.com/company",
            "https://example.com/careers"  # Should detect as custom
        ]
        
        for url in test_urls:
            platform = ats_detector.identify_ats_platform(url)
            logger.info(f"🔍 {url} -> {platform}")
        
        logger.success("✅ ATS detection test completed")
        return True
        
    except Exception as e:
        logger.error(f"❌ ATS detection test failed: {e}")
        return False


async def test_rate_limiting():
    """Test rate limiting functionality."""
    logger.info("🧪 Testing rate limiting...")
    
    try:
        rate_limiter = RateLimiter(requests_per_minute=2)
        
        # Test rate limiting
        test_url = "https://example.com"
        
        start_time = asyncio.get_event_loop().time()
        await rate_limiter.wait_if_needed(test_url)
        await rate_limiter.wait_if_needed(test_url)
        await rate_limiter.wait_if_needed(test_url)  # Should trigger rate limit
        end_time = asyncio.get_event_loop().time()
        
        duration = end_time - start_time
        logger.info(f"⏱️ Rate limiting test took {duration:.1f} seconds")
        
        logger.success("✅ Rate limiting test completed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Rate limiting test failed: {e}")
        return False


async def test_ethical_scraping():
    """Test ethical scraping utilities."""
    logger.info("🧪 Testing ethical scraping...")
    
    try:
        await ethical_scraper.initialize()
        
        # Test delay functionality
        start_time = asyncio.get_event_loop().time()
        await ethical_scraper.add_delay(0.1)  # 100ms delay
        end_time = asyncio.get_event_loop().time()
        
        duration = end_time - start_time
        logger.info(f"⏱️ Delay test took {duration:.1f} seconds")
        
        await ethical_scraper.close()
        logger.success("✅ Ethical scraping test completed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ethical scraping test failed: {e}")
        return False


def test_ats_config():
    """Test ATS configuration retrieval."""
    logger.info("🧪 Testing ATS configuration...")
    
    try:
        platforms = ['workday', 'greenhouse', 'lever', 'custom']
        
        for platform in platforms:
            config = ats_detector.get_platform_scraper_config(platform)
            logger.info(f"🔧 {platform}: {len(config)} config options")
        
        logger.success("✅ ATS configuration test completed")
        return True
        
    except Exception as e:
        logger.error(f"❌ ATS configuration test failed: {e}")
        return False


async def run_simple_tests():
    """Run simple tests without database."""
    logger.info("🚀 Starting simple test suite")
    
    tests = [
        ("Company Loading", test_company_loading),
        ("ATS Detection", test_ats_detection),
        ("Rate Limiting", test_rate_limiting),
        ("Ethical Scraping", test_ethical_scraping),
        ("ATS Configuration", test_ats_config),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        logger.info(f"\n{'='*50}")
        logger.info(f"Running: {test_name}")
        logger.info(f"{'='*50}")
        
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            
            if result:
                passed += 1
                logger.success(f"✅ {test_name} PASSED")
            else:
                failed += 1
                logger.error(f"❌ {test_name} FAILED")
                
        except Exception as e:
            failed += 1
            logger.error(f"❌ {test_name} FAILED with exception: {e}")
    
    # Final summary
    logger.info(f"\n{'='*50}")
    logger.info("TEST SUMMARY")
    logger.info(f"{'='*50}")
    logger.info(f"✅ Passed: {passed}")
    logger.info(f"❌ Failed: {failed}")
    logger.info(f"📊 Total: {passed + failed}")
    
    if failed == 0:
        logger.success("🎉 All tests passed!")
        return True
    else:
        logger.error(f"💥 {failed} test(s) failed!")
        return False


async def main():
    """Main test entry point."""
    # Create necessary directories
    os.makedirs("logs", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    os.makedirs("output", exist_ok=True)
    
    # Configure logging
    logger.remove()
    logger.add(
        "logs/simple_test.log",
        rotation="10 MB",
        retention="1 day",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
    )
    logger.add(
        lambda msg: print(msg, end=""),
        level="INFO",
        format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}"
    )
    
    # Run tests
    success = await run_simple_tests()
    
    return success


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
