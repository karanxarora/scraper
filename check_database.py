"""Check what's in the SQLite database."""

import asyncio
import aiosqlite
from loguru import logger


async def check_database():
    """Check database contents."""
    db_path = "job_scraper.db"
    
    try:
        async with aiosqlite.connect(db_path) as db:
            # Check companies table
            cursor = await db.execute("SELECT COUNT(*) FROM companies")
            company_count = await cursor.fetchone()
            logger.info(f"📊 Companies in database: {company_count[0]}")
            
            # Show first 5 companies
            cursor = await db.execute("SELECT name, industry, size FROM companies LIMIT 5")
            companies = await cursor.fetchall()
            logger.info("📋 First 5 companies:")
            for company in companies:
                logger.info(f"   - {company[0]} ({company[1]}, {company[2]})")
            
            # Check jobs table
            cursor = await db.execute("SELECT COUNT(*) FROM jobs")
            job_count = await cursor.fetchone()
            logger.info(f"💼 Jobs in database: {job_count[0]}")
            
            # Check scrape logs
            cursor = await db.execute("SELECT COUNT(*) FROM scrape_logs")
            log_count = await cursor.fetchone()
            logger.info(f"📝 Scrape logs: {log_count[0]}")
            
            # Show recent scrape logs
            cursor = await db.execute("""
                SELECT company_name, status, jobs_found, error_message 
                FROM scrape_logs 
                ORDER BY scraped_at DESC 
                LIMIT 5
            """)
            logs = await cursor.fetchall()
            logger.info("📋 Recent scrape logs:")
            for log in logs:
                logger.info(f"   - {log[0]}: {log[1]} (jobs: {log[2]}) - {log[3] or 'No error'}")
            
    except Exception as e:
        logger.error(f"❌ Database check failed: {e}")


if __name__ == "__main__":
    asyncio.run(check_database())
