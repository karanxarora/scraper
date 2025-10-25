"""View jobs found in the database."""

import asyncio
import aiosqlite
from loguru import logger


async def view_jobs():
    """View all jobs in the database."""
    db_path = "job_scraper.db"
    
    try:
        async with aiosqlite.connect(db_path) as db:
            # Get all jobs
            cursor = await db.execute("""
                SELECT job_title, company_name, location, ats_platform, scraped_at
                FROM jobs 
                ORDER BY scraped_at DESC
            """)
            jobs = await cursor.fetchall()
            
            logger.info(f"💼 Found {len(jobs)} jobs in database:")
            logger.info("=" * 80)
            
            for i, job in enumerate(jobs, 1):
                logger.info(f"{i:2d}. {job[0]}")
                logger.info(f"    Company: {job[1]}")
                logger.info(f"    Location: {job[2] or 'Not specified'}")
                logger.info(f"    Platform: {job[3]}")
                logger.info(f"    Scraped: {job[4]}")
                logger.info("-" * 80)
            
    except Exception as e:
        logger.error(f"❌ Failed to view jobs: {e}")


if __name__ == "__main__":
    asyncio.run(view_jobs())
