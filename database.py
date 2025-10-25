"""Database models and connection management for the job scraper."""

import asyncio
import sqlite3
import aiosqlite
from datetime import datetime
from typing import List, Optional, Dict, Any
from loguru import logger
import os
from dotenv import load_dotenv

load_dotenv()


class DatabaseManager:
    """Manages SQLite database operations."""
    
    def __init__(self):
        self.db_path = os.getenv("DATABASE_URL", "job_scraper.db")
        # Remove sqlite:// prefix if present
        if self.db_path.startswith("sqlite://"):
            self.db_path = self.db_path[9:]
    
    async def initialize(self):
        """Initialize SQLite database and create tables."""
        try:
            # Create database file if it doesn't exist
            async with aiosqlite.connect(self.db_path) as db:
                await self._create_tables(db)
            logger.info("✅ SQLite database initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize database: {e}")
            raise
    
    async def _create_tables(self, db):
        """Create database tables if they don't exist."""
        # Companies table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                career_url TEXT NOT NULL,
                ats_platform TEXT,
                industry TEXT,
                size TEXT,
                last_scraped TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Jobs table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_title TEXT NOT NULL,
                job_url TEXT UNIQUE NOT NULL,
                location TEXT,
                job_type TEXT,
                description TEXT,
                posted_date TIMESTAMP,
                company_name TEXT NOT NULL,
                ats_platform TEXT,
                content_hash TEXT UNIQUE NOT NULL,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Scrape logs table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS scrape_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT NOT NULL,
                url TEXT NOT NULL,
                status TEXT NOT NULL,
                jobs_found INTEGER DEFAULT 0,
                error_message TEXT,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        await db.commit()
        logger.info("✅ Database tables created/verified")
    
    async def close(self):
        """Close database connection."""
        logger.info("✅ Database connection closed")
    
    async def insert_company(self, company: Dict[str, Any]) -> int:
        """Insert or update a company record."""
        async with aiosqlite.connect(self.db_path) as db:
            # Check if company exists
            cursor = await db.execute(
                "SELECT id FROM companies WHERE name = ?", 
                (company['company_name'],)
            )
            existing = await cursor.fetchone()
            
            if existing:
                # Update existing company
                await db.execute("""
                    UPDATE companies SET 
                        career_url = ?, ats_platform = ?, industry = ?, 
                        size = ?, last_scraped = ?
                    WHERE name = ?
                """, (
                    company['career_url'], company.get('ats_platform'),
                    company.get('industry'), company.get('size'), 
                    company.get('last_scraped'), company['company_name']
                ))
                await db.commit()
                return existing[0]
            else:
                # Insert new company
                cursor = await db.execute("""
                    INSERT INTO companies (name, career_url, ats_platform, industry, size, last_scraped)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    company['company_name'], company['career_url'], company.get('ats_platform'),
                    company.get('industry'), company.get('size'), company.get('last_scraped')
                ))
                await db.commit()
                return cursor.lastrowid
    
    async def insert_job(self, job: Dict[str, Any]) -> int:
        """Insert or update a job record using content-based deduplication."""
        async with aiosqlite.connect(self.db_path) as db:
            # Check if job exists by content_hash
            cursor = await db.execute(
                "SELECT id FROM jobs WHERE content_hash = ?", 
                (job['content_hash'],)
            )
            existing = await cursor.fetchone()
            
            if existing:
                # Update scraped_at timestamp
                await db.execute(
                    "UPDATE jobs SET scraped_at = CURRENT_TIMESTAMP WHERE content_hash = ?",
                    (job['content_hash'],)
                )
                await db.commit()
                return existing[0]
            else:
                # Insert new job
                cursor = await db.execute("""
                    INSERT INTO jobs (job_title, job_url, location, job_type, description, 
                                    posted_date, company_name, ats_platform, content_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    job['job_title'], job['job_url'], job.get('location'),
                    job.get('job_type'), job.get('description'), job.get('posted_date'),
                    job['company_name'], job.get('ats_platform'), job['content_hash']
                ))
                await db.commit()
                return cursor.lastrowid
    
    async def log_scrape_attempt(self, company_name: str, url: str, status: str, 
                                jobs_found: int = 0, error_message: str = None):
        """Log a scrape attempt."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO scrape_logs (company_name, url, status, jobs_found, error_message)
                VALUES (?, ?, ?, ?, ?)
            """, (company_name, url, status, jobs_found, error_message))
            await db.commit()
    
    async def get_companies(self) -> List[Dict[str, Any]]:
        """Get all companies from database."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT * FROM companies ORDER BY name")
            rows = await cursor.fetchall()
            columns = [description[0] for description in cursor.description]
            return [dict(zip(columns, row)) for row in rows]
    
    async def update_company_last_scraped(self, company_id: int):
        """Update last_scraped timestamp for a company."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE companies SET last_scraped = CURRENT_TIMESTAMP WHERE id = ?",
                (company_id,)
            )
            await db.commit()
    
    async def get_jobs_count(self) -> int:
        """Get total number of jobs in database."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT COUNT(*) FROM jobs")
            result = await cursor.fetchone()
            return result[0] if result else 0


# Global database manager instance
db_manager = DatabaseManager()
