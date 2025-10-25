"""Main orchestration script for the Australian job scraper."""

import asyncio
import os
import time
from datetime import datetime
from typing import List, Dict, Any
from loguru import logger
import pandas as pd
from dotenv import load_dotenv

from database import db_manager
from company_loader import company_loader
from job_scraper import JobScraper

# Load environment variables
load_dotenv()

# Configure logging
logger.remove()  # Remove default handler
logger.add(
    "logs/scraper.log",
    rotation=os.getenv("LOG_ROTATION", "500 MB"),
    retention=os.getenv("LOG_RETENTION", "10 days"),
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)
logger.add(
    lambda msg: print(msg, end=""),
    level="INFO",
    format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}"
)


class JobScrapingOrchestrator:
    """Main orchestrator for the job scraping pipeline."""
    
    def __init__(self):
        self.scraper = JobScraper()
        self.batch_size = int(os.getenv("BATCH_SIZE", "50"))
        self.max_concurrent = int(os.getenv("MAX_CONCURRENT_SCRAPERS", "10"))
        self.batch_delay = int(os.getenv("BATCH_DELAY_SECONDS", "30"))
        self.start_time = None
        self.total_jobs_found = 0
        self.companies_processed = 0
        self.companies_failed = 0
    
    async def initialize(self):
        """Initialize all components."""
        logger.info("🚀 Initializing Australian Job Scraper")
        
        # Initialize database
        await db_manager.initialize()
        
        # Initialize scraper
        await self.scraper.initialize()
        
        # Load companies into database
        companies = await company_loader.load_companies_to_database()
        
        logger.info(f"✅ Initialization complete - {len(companies)} companies loaded")
        return companies
    
    async def process_companies_in_batches(self, companies: List[Dict[str, Any]]):
        """Process companies in batches with concurrency control."""
        total_companies = len(companies)
        total_batches = (total_companies + self.batch_size - 1) // self.batch_size
        
        logger.info(f"📊 Processing {total_companies} companies in {total_batches} batches")
        
        for batch_num in range(total_batches):
            start_idx = batch_num * self.batch_size
            end_idx = min(start_idx + self.batch_size, total_companies)
            batch_companies = companies[start_idx:end_idx]
            
            logger.info(f"🔄 Processing batch {batch_num + 1}/{total_batches} ({len(batch_companies)} companies)")
            
            try:
                # Process batch
                batch_jobs = await self.scraper.scrape_batch(
                    batch_companies, 
                    max_concurrent=self.max_concurrent
                )
                
                # Update statistics
                self.total_jobs_found += len(batch_jobs)
                self.companies_processed += len(batch_companies)
                
                logger.success(f"✅ Batch {batch_num + 1} complete: {len(batch_jobs)} jobs found")
                
                # Delay between batches (except last batch)
                if batch_num < total_batches - 1:
                    logger.info(f"⏳ Waiting {self.batch_delay}s before next batch...")
                    await asyncio.sleep(self.batch_delay)
                
            except Exception as e:
                logger.error(f"❌ Batch {batch_num + 1} failed: {e}")
                self.companies_failed += len(batch_companies)
    
    async def export_jobs_to_csv(self) -> str:
        """Export all jobs from database to timestamped CSV file."""
        try:
            # Get all jobs from database
            jobs = await self._get_all_jobs_from_db()
            
            if not jobs:
                logger.warning("⚠️ No jobs found to export")
                return None
            
            # Create output directory
            os.makedirs("output", exist_ok=True)
            
            # Generate timestamped filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"output/australian_jobs_{timestamp}.csv"
            
            # Convert to DataFrame and save
            df = pd.DataFrame(jobs)
            df.to_csv(filename, index=False)
            
            logger.success(f"✅ Exported {len(jobs)} jobs to {filename}")
            return filename
            
        except Exception as e:
            logger.error(f"❌ Failed to export jobs: {e}")
            return None
    
    async def _get_all_jobs_from_db(self) -> List[Dict[str, Any]]:
        """Get all jobs from database."""
        try:
            import aiosqlite
            async with aiosqlite.connect(db_manager.db_path) as db:
                cursor = await db.execute("""
                    SELECT job_title, job_url, location, job_type, description, 
                           posted_date, company_name, ats_platform, scraped_at
                    FROM jobs 
                    ORDER BY scraped_at DESC
                """)
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            logger.error(f"❌ Failed to get jobs from database: {e}")
            return []
    
    def print_final_summary(self):
        """Print final scraping summary."""
        duration = time.time() - self.start_time
        success_rate = (self.companies_processed / (self.companies_processed + self.companies_failed)) * 100 if (self.companies_processed + self.companies_failed) > 0 else 0
        avg_jobs_per_company = self.total_jobs_found / self.companies_processed if self.companies_processed > 0 else 0
        
        logger.info("=" * 60)
        logger.info("📊 FINAL SCRAPING SUMMARY")
        logger.info("=" * 60)
        logger.info(f"⏱️  Total Duration: {duration:.1f} seconds ({duration/60:.1f} minutes)")
        logger.info(f"🏢 Companies Processed: {self.companies_processed}")
        logger.info(f"❌ Companies Failed: {self.companies_failed}")
        logger.info(f"📈 Success Rate: {success_rate:.1f}%")
        logger.info(f"💼 Total Jobs Found: {self.total_jobs_found}")
        logger.info(f"📊 Average Jobs per Company: {avg_jobs_per_company:.1f}")
        logger.info("=" * 60)
    
    async def run(self):
        """Run the complete scraping pipeline."""
        self.start_time = time.time()
        
        try:
            # Initialize
            companies = await self.initialize()
            
            if not companies:
                logger.error("❌ No companies to process")
                return
            
            # Process companies in batches
            await self.process_companies_in_batches(companies)
            
            # Export results
            csv_file = await self.export_jobs_to_csv()
            
            # Print summary
            self.print_final_summary()
            
            if csv_file:
                logger.success(f"🎉 Scraping complete! Results saved to {csv_file}")
            else:
                logger.warning("⚠️ Scraping complete but no results exported")
                
        except Exception as e:
            logger.error(f"❌ Scraping pipeline failed: {e}")
            raise
        finally:
            # Cleanup
            await self.cleanup()
    
    async def cleanup(self):
        """Cleanup resources."""
        try:
            await self.scraper.close()
            await db_manager.close()
            logger.info("✅ Cleanup complete")
        except Exception as e:
            logger.error(f"❌ Cleanup failed: {e}")


async def main():
    """Main entry point."""
    orchestrator = JobScrapingOrchestrator()
    await orchestrator.run()


if __name__ == "__main__":
    # Create logs directory
    os.makedirs("logs", exist_ok=True)
    
    # Run the scraper
    asyncio.run(main())
