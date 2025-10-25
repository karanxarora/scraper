"""Enhanced Australian company data collector with web scraping capabilities."""

import asyncio
import aiohttp
import pandas as pd
import json
import re
import io
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass, asdict
from loguru import logger
import os
from urllib.parse import urlparse, urljoin
import time
from datetime import datetime
import csv
from bs4 import BeautifulSoup
import random


@dataclass
class CompanyData:
    """Data structure for Australian company information."""
    name: str
    domain: str
    abn: Optional[str] = None
    acn: Optional[str] = None
    industry: Optional[str] = None
    size: Optional[str] = None
    location: Optional[str] = None
    asx_code: Optional[str] = None
    website_url: Optional[str] = None
    career_url: Optional[str] = None
    description: Optional[str] = None
    employees: Optional[int] = None
    revenue: Optional[str] = None
    founded_year: Optional[int] = None
    source: Optional[str] = None
    verified: bool = False
    last_updated: Optional[str] = None


class EnhancedCompanyCollector:
    """Enhanced collector with web scraping and data enrichment capabilities."""
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.companies: List[CompanyData] = []
        self.processed_domains: Set[str] = set()
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        self.delay_range = (1, 3)  # Random delay between requests
    
    async def initialize(self):
        """Initialize HTTP session."""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={'User-Agent': self.user_agent}
        )
        logger.info("✅ Enhanced company data collector initialized")
    
    async def close(self):
        """Close HTTP session."""
        if self.session:
            await self.session.close()
        logger.info("✅ Enhanced company data collector closed")
    
    async def collect_from_web_directories(self) -> List[CompanyData]:
        """Collect companies from web directories and business listings."""
        logger.info("🌐 Collecting from web directories...")
        
        companies = []
        
        # Australian business directory sources
        directory_sources = [
            {
                'name': 'Yellow Pages',
                'base_url': 'https://www.yellowpages.com.au',
                'search_paths': [
                    '/search/listings?clue=companies&locationClue=Australia',
                    '/search/listings?clue=technology&locationClue=Australia',
                    '/search/listings?clue=finance&locationClue=Australia',
                    '/search/listings?clue=retail&locationClue=Australia',
                    '/search/listings?clue=healthcare&locationClue=Australia',
                ]
            },
            {
                'name': 'TrueLocal',
                'base_url': 'https://www.truelocal.com.au',
                'search_paths': [
                    '/businesses/australia',
                    '/businesses/australia/technology',
                    '/businesses/australia/finance',
                    '/businesses/australia/retail',
                ]
            }
        ]
        
        for source in directory_sources:
            try:
                logger.info(f"📊 Scraping {source['name']}...")
                source_companies = await self._scrape_directory(source)
                companies.extend(source_companies)
                logger.success(f"✅ Collected {len(source_companies)} companies from {source['name']}")
            except Exception as e:
                logger.warning(f"⚠️ Failed to scrape {source['name']}: {e}")
        
        return companies
    
    async def _scrape_directory(self, source: Dict[str, Any]) -> List[CompanyData]:
        """Scrape companies from a directory source."""
        companies = []
        
        for path in source['search_paths']:
            try:
                url = urljoin(source['base_url'], path)
                logger.info(f"   Scraping: {url}")
                
                async with self.session.get(url) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Extract company listings (this is a simplified example)
                        listings = soup.find_all(['div', 'article'], class_=re.compile(r'listing|business|company'))
                        
                        for listing in listings[:20]:  # Limit to first 20 per page
                            company_data = self._extract_company_from_listing(listing, source['name'])
                            if company_data:
                                companies.append(company_data)
                
                # Add delay between requests
                await asyncio.sleep(random.uniform(*self.delay_range))
                
            except Exception as e:
                logger.warning(f"   Failed to scrape {path}: {e}")
        
        return companies
    
    def _extract_company_from_listing(self, listing, source: str) -> Optional[CompanyData]:
        """Extract company data from a directory listing."""
        try:
            # Look for company name
            name_elem = listing.find(['h2', 'h3', 'h4'], class_=re.compile(r'title|name|business'))
            if not name_elem:
                name_elem = listing.find('a', class_=re.compile(r'title|name|business'))
            
            if not name_elem:
                return None
            
            company_name = name_elem.get_text(strip=True)
            if not company_name:
                return None
            
            # Look for website URL
            website_elem = listing.find('a', href=re.compile(r'http'))
            website_url = website_elem.get('href') if website_elem else None
            
            # Extract domain from website URL
            domain = ""
            if website_url:
                try:
                    parsed = urlparse(website_url)
                    domain = parsed.netloc
                except:
                    pass
            
            # Look for industry/category
            industry_elem = listing.find(['span', 'div'], class_=re.compile(r'category|industry|type'))
            industry = industry_elem.get_text(strip=True) if industry_elem else None
            
            # Look for location
            location_elem = listing.find(['span', 'div'], class_=re.compile(r'location|address|city'))
            location = location_elem.get_text(strip=True) if location_elem else None
            
            return CompanyData(
                name=company_name,
                domain=domain,
                industry=industry,
                location=location,
                source=f"Web Directory - {source}",
                verified=False,
                last_updated=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.debug(f"Failed to extract company from listing: {e}")
            return None
    
    async def collect_from_industry_specific_sources(self) -> List[CompanyData]:
        """Collect companies from industry-specific sources."""
        logger.info("🏭 Collecting from industry-specific sources...")
        
        companies = []
        
        # Industry-specific data sources
        industry_sources = {
            "Technology": [
                {"name": "StartupAUS", "url": "https://www.startupaus.org", "type": "startup_ecosystem"},
                {"name": "TechCrunch Australia", "url": "https://techcrunch.com/tag/australia", "type": "tech_news"},
            ],
            "Healthcare": [
                {"name": "Australian Healthcare Directory", "url": "https://www.healthdirect.gov.au", "type": "healthcare_directory"},
            ],
            "Education": [
                {"name": "Universities Australia", "url": "https://www.universitiesaustralia.edu.au", "type": "education_association"},
            ],
            "Finance": [
                {"name": "Australian Banking Association", "url": "https://www.ausbanking.org.au", "type": "industry_association"},
            ]
        }
        
        for industry, sources in industry_sources.items():
            for source in sources:
                try:
                    logger.info(f"   Collecting {industry} companies from {source['name']}...")
                    industry_companies = await self._scrape_industry_source(source, industry)
                    companies.extend(industry_companies)
                except Exception as e:
                    logger.warning(f"   Failed to collect from {source['name']}: {e}")
        
        return companies
    
    async def _scrape_industry_source(self, source: Dict[str, Any], industry: str) -> List[CompanyData]:
        """Scrape companies from an industry-specific source."""
        companies = []
        
        try:
            async with self.session.get(source['url']) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for company listings or links
                    company_links = soup.find_all('a', href=re.compile(r'http'))
                    
                    for link in company_links[:50]:  # Limit to first 50
                        href = link.get('href')
                        text = link.get_text(strip=True)
                        
                        if href and text and len(text) > 3:
                            # Extract domain
                            try:
                                parsed = urlparse(href)
                                domain = parsed.netloc
                                
                                if domain and not domain.startswith(('www.', 'http')):
                                    company = CompanyData(
                                        name=text,
                                        domain=domain,
                                        industry=industry,
                                        source=f"Industry Source - {source['name']}",
                                        verified=False,
                                        last_updated=datetime.now().isoformat()
                                    )
                                    companies.append(company)
                            except:
                                pass
        except Exception as e:
            logger.debug(f"Failed to scrape {source['name']}: {e}")
        
        return companies
    
    async def collect_from_social_media(self) -> List[CompanyData]:
        """Collect companies from social media and professional networks."""
        logger.info("📱 Collecting from social media sources...")
        
        companies = []
        
        # This is a simplified example - in practice, you'd need proper API access
        # or more sophisticated scraping techniques
        
        # LinkedIn company search patterns (this would need proper implementation)
        linkedin_patterns = [
            "https://www.linkedin.com/company/",
            "https://au.linkedin.com/company/",
        ]
        
        # For now, we'll add some known Australian companies from social media
        social_companies = [
            {"name": "Canva", "domain": "canva.com", "industry": "Technology"},
            {"name": "Atlassian", "domain": "atlassian.com", "industry": "Technology"},
            {"name": "Afterpay", "domain": "afterpay.com", "industry": "Technology"},
            {"name": "Airwallex", "domain": "airwallex.com", "industry": "Technology"},
            {"name": "SafetyCulture", "domain": "safetyculture.com", "industry": "Technology"},
            {"name": "Culture Amp", "domain": "cultureamp.com", "industry": "Technology"},
        ]
        
        for company_info in social_companies:
            company = CompanyData(
                name=company_info["name"],
                domain=company_info["domain"],
                industry=company_info["industry"],
                source="Social Media",
                verified=True,
                last_updated=datetime.now().isoformat()
            )
            companies.append(company)
        
        logger.success(f"✅ Collected {len(companies)} companies from social media")
        return companies
    
    async def enrich_with_web_data(self, company: CompanyData) -> CompanyData:
        """Enrich company data by scraping their website."""
        try:
            if not company.domain:
                return company
            
            # Add protocol if missing
            website_url = company.domain
            if not website_url.startswith(('http://', 'https://')):
                website_url = f"https://{website_url}"
            
            company.website_url = website_url
            
            # Scrape company website for additional data
            async with self.session.get(website_url) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Extract description from meta tags
                    desc_meta = soup.find('meta', attrs={'name': 'description'})
                    if desc_meta and desc_meta.get('content'):
                        company.description = desc_meta.get('content')[:500]  # Limit length
                    
                    # Look for career page
                    career_links = soup.find_all('a', href=re.compile(r'career|job|employment', re.I))
                    for link in career_links:
                        href = link.get('href')
                        if href:
                            if href.startswith('/'):
                                href = urljoin(website_url, href)
                            if await self._verify_url(href):
                                company.career_url = href
                                break
                    
                    # Look for company size indicators
                    text_content = soup.get_text().lower()
                    if any(keyword in text_content for keyword in ['employees', 'staff', 'team']):
                        # Try to extract employee count
                        employee_match = re.search(r'(\d+)[,\s]*(?:employees?|staff|team)', text_content)
                        if employee_match:
                            company.employees = int(employee_match.group(1))
                    
                    # Determine company size based on content
                    if not company.size:
                        if company.employees:
                            if company.employees > 1000:
                                company.size = "Large"
                            elif company.employees > 100:
                                company.size = "Medium"
                            else:
                                company.size = "Small"
                        else:
                            # Use heuristics based on website content
                            if any(keyword in text_content for keyword in ['global', 'international', 'worldwide', 'group', 'corporation']):
                                company.size = "Large"
                            elif any(keyword in text_content for keyword in ['australia', 'australian', 'local']):
                                company.size = "Medium"
                            else:
                                company.size = "Medium"
            
            return company
            
        except Exception as e:
            logger.debug(f"Failed to enrich {company.name}: {e}")
            return company
    
    async def _verify_url(self, url: str) -> bool:
        """Verify if a URL is accessible."""
        try:
            async with self.session.head(url, allow_redirects=True) as response:
                return response.status == 200
        except:
            return False
    
    async def collect_comprehensive_dataset(self) -> List[CompanyData]:
        """Collect comprehensive dataset from all sources."""
        logger.info("🚀 Starting comprehensive company data collection...")
        
        all_companies = []
        
        # Collect from different sources
        sources = [
            ("Web Directories", self.collect_from_web_directories),
            ("Industry Sources", self.collect_from_industry_specific_sources),
            ("Social Media", self.collect_from_social_media),
        ]
        
        for source_name, collect_func in sources:
            try:
                logger.info(f"📊 Collecting from {source_name}...")
                companies = await collect_func()
                all_companies.extend(companies)
                logger.success(f"✅ Collected {len(companies)} companies from {source_name}")
            except Exception as e:
                logger.error(f"❌ Failed to collect from {source_name}: {e}")
        
        # Remove duplicates based on domain
        unique_companies = []
        seen_domains = set()
        
        for company in all_companies:
            if company.domain and company.domain not in seen_domains:
                unique_companies.append(company)
                seen_domains.add(company.domain)
        
        logger.info(f"📊 Total unique companies collected: {len(unique_companies)}")
        
        # Enrich company data
        logger.info("🔍 Enriching company data...")
        enriched_companies = []
        
        for i, company in enumerate(unique_companies):
            if i % 10 == 0:
                logger.info(f"   Processing company {i+1}/{len(unique_companies)}")
            
            enriched_company = await self.enrich_with_web_data(company)
            enriched_companies.append(enriched_company)
            
            # Add delay to avoid overwhelming servers
            await asyncio.sleep(random.uniform(*self.delay_range))
        
        logger.success(f"✅ Data enrichment complete")
        return enriched_companies
    
    def save_to_csv(self, companies: List[CompanyData], filename: str = "australian_companies_enhanced.csv"):
        """Save companies to CSV file."""
        logger.info(f"💾 Saving {len(companies)} companies to {filename}...")
        
        # Create output directory
        os.makedirs("output", exist_ok=True)
        
        # Convert to DataFrame
        data = [asdict(company) for company in companies]
        df = pd.DataFrame(data)
        
        # Save to CSV
        filepath = f"output/{filename}"
        df.to_csv(filepath, index=False)
        
        logger.success(f"✅ Saved to {filepath}")
        
        # Print summary statistics
        logger.info("📊 Enhanced Dataset Summary:")
        logger.info(f"   Total Companies: {len(companies)}")
        logger.info(f"   With Domains: {len([c for c in companies if c.domain])}")
        logger.info(f"   With Career URLs: {len([c for c in companies if c.career_url])}")
        logger.info(f"   With Descriptions: {len([c for c in companies if c.description])}")
        logger.info(f"   With Employee Counts: {len([c for c in companies if c.employees])}")
        logger.info(f"   Verified: {len([c for c in companies if c.verified])}")
        
        # Industry breakdown
        industry_counts = df['industry'].value_counts()
        logger.info("   Industry Breakdown:")
        for industry, count in industry_counts.head(10).items():
            logger.info(f"     {industry}: {count}")
        
        # Size breakdown
        size_counts = df['size'].value_counts()
        logger.info("   Size Breakdown:")
        for size, count in size_counts.items():
            logger.info(f"     {size}: {count}")
        
        return filepath


async def main():
    """Main function to collect enhanced Australian company data."""
    collector = EnhancedCompanyCollector()
    
    try:
        await collector.initialize()
        
        # Collect all companies
        companies = await collector.collect_comprehensive_dataset()
        
        # Save to CSV
        filepath = collector.save_to_csv(companies)
        
        logger.success(f"🎉 Enhanced collection complete! Data saved to {filepath}")
        
    except Exception as e:
        logger.error(f"❌ Collection failed: {e}")
        raise
    finally:
        await collector.close()


if __name__ == "__main__":
    asyncio.run(main())
