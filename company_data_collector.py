"""Comprehensive Australian company data collector."""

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


class AustralianCompanyCollector:
    """Collects comprehensive Australian company data from multiple sources."""
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.companies: List[CompanyData] = []
        self.processed_domains: Set[str] = set()
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    
    async def initialize(self):
        """Initialize HTTP session."""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={'User-Agent': self.user_agent}
        )
        logger.info("✅ Company data collector initialized")
    
    async def close(self):
        """Close HTTP session."""
        if self.session:
            await self.session.close()
        logger.info("✅ Company data collector closed")
    
    async def collect_asx_companies(self) -> List[CompanyData]:
        """Collect ASX-listed companies."""
        logger.info("📈 Collecting ASX-listed companies...")
        
        companies = []
        
        # ASX company data sources
        asx_sources = [
            {
                'name': 'ASX Listed Companies',
                'url': 'https://www.asx.com.au/asx/research/ASXListedCompanies.csv',
                'type': 'csv'
            },
            {
                'name': 'ASX 200 Companies',
                'url': 'https://www.asx.com.au/asx/research/ASX200Companies.csv',
                'type': 'csv'
            }
        ]
        
        for source in asx_sources:
            try:
                logger.info(f"📊 Fetching {source['name']}...")
                async with self.session.get(source['url']) as response:
                    if response.status == 200:
                        content = await response.text()
                        df = pd.read_csv(io.StringIO(content))
                        
                        for _, row in df.iterrows():
                            company_name = row.get('Company name', '')
                            asx_code = row.get('ASX code', '')
                            
                            if company_name and asx_code:
                                # Try to find company website
                                domain = await self._find_company_domain(company_name, asx_code)
                                
                                company = CompanyData(
                                    name=company_name,
                                    domain=domain,
                                    asx_code=asx_code,
                                    source=f"ASX_{source['name']}",
                                    verified=True,
                                    last_updated=datetime.now().isoformat()
                                )
                                companies.append(company)
                                
                        logger.success(f"✅ Collected {len(companies)} companies from {source['name']}")
                        
            except Exception as e:
                logger.warning(f"⚠️ Failed to fetch {source['name']}: {e}")
        
        return companies
    
    async def collect_government_companies(self) -> List[CompanyData]:
        """Collect government and public sector companies."""
        logger.info("🏛️ Collecting government companies...")
        
        companies = []
        
        # Government company data
        gov_companies = [
            {"name": "Australian Broadcasting Corporation", "domain": "abc.net.au", "industry": "Media"},
            {"name": "Special Broadcasting Service", "domain": "sbs.com.au", "industry": "Media"},
            {"name": "Australia Post", "domain": "auspost.com.au", "industry": "Logistics"},
            {"name": "NBN Co", "domain": "nbnco.com.au", "industry": "Telecommunications"},
            {"name": "Australian Rail Track Corporation", "domain": "artc.com.au", "industry": "Transport"},
            {"name": "Snowy Hydro", "domain": "snowyhydro.com.au", "industry": "Energy"},
            {"name": "Australian Nuclear Science and Technology Organisation", "domain": "ansto.gov.au", "industry": "Research"},
            {"name": "Commonwealth Scientific and Industrial Research Organisation", "domain": "csiro.au", "industry": "Research"},
            {"name": "Australian Bureau of Statistics", "domain": "abs.gov.au", "industry": "Government"},
            {"name": "Australian Taxation Office", "domain": "ato.gov.au", "industry": "Government"},
            {"name": "Department of Defence", "domain": "defence.gov.au", "industry": "Government"},
            {"name": "Department of Health", "domain": "health.gov.au", "industry": "Government"},
            {"name": "Department of Education", "domain": "education.gov.au", "industry": "Government"},
            {"name": "Department of Infrastructure", "domain": "infrastructure.gov.au", "industry": "Government"},
            {"name": "Department of Foreign Affairs and Trade", "domain": "dfat.gov.au", "industry": "Government"},
        ]
        
        for gov_company in gov_companies:
            company = CompanyData(
                name=gov_company["name"],
                domain=gov_company["domain"],
                industry=gov_company["industry"],
                source="Government",
                verified=True,
                last_updated=datetime.now().isoformat()
            )
            companies.append(company)
        
        logger.success(f"✅ Collected {len(companies)} government companies")
        return companies
    
    async def collect_major_corporations(self) -> List[CompanyData]:
        """Collect major Australian corporations."""
        logger.info("🏢 Collecting major corporations...")
        
        companies = []
        
        # Major Australian corporations by industry
        major_corporations = {
            "Banking & Finance": [
                {"name": "Commonwealth Bank of Australia", "domain": "commbank.com.au"},
                {"name": "Westpac Banking Corporation", "domain": "westpac.com.au"},
                {"name": "Australia and New Zealand Banking Group", "domain": "anz.com.au"},
                {"name": "National Australia Bank", "domain": "nab.com.au"},
                {"name": "Macquarie Group", "domain": "macquarie.com"},
                {"name": "Bendigo and Adelaide Bank", "domain": "bendigoadelaide.com.au"},
                {"name": "Suncorp Group", "domain": "suncorp.com.au"},
                {"name": "Insurance Australia Group", "domain": "iag.com.au"},
                {"name": "QBE Insurance Group", "domain": "qbe.com"},
            ],
            "Retail": [
                {"name": "Woolworths Group", "domain": "woolworthsgroup.com.au"},
                {"name": "Coles Group", "domain": "colesgroup.com.au"},
                {"name": "Wesfarmers", "domain": "wesfarmers.com.au"},
                {"name": "JB Hi-Fi", "domain": "jbhifi.com.au"},
                {"name": "Harvey Norman", "domain": "harveynorman.com.au"},
                {"name": "Myer", "domain": "myer.com.au"},
                {"name": "David Jones", "domain": "davidjones.com"},
                {"name": "Kmart", "domain": "kmart.com.au"},
                {"name": "Target", "domain": "target.com.au"},
                {"name": "Big W", "domain": "bigw.com.au"},
            ],
            "Technology": [
                {"name": "Atlassian", "domain": "atlassian.com"},
                {"name": "Canva", "domain": "canva.com"},
                {"name": "Xero", "domain": "xero.com"},
                {"name": "WiseTech Global", "domain": "wisetechglobal.com"},
                {"name": "Appen", "domain": "appen.com"},
                {"name": "Seek", "domain": "seek.com.au"},
                {"name": "REA Group", "domain": "rea-group.com"},
                {"name": "Domain", "domain": "domain.com.au"},
                {"name": "Afterpay", "domain": "afterpay.com"},
                {"name": "Airwallex", "domain": "airwallex.com"},
                {"name": "SafetyCulture", "domain": "safetyculture.com"},
                {"name": "Culture Amp", "domain": "cultureamp.com"},
            ],
            "Mining & Resources": [
                {"name": "BHP Group", "domain": "bhp.com"},
                {"name": "Rio Tinto", "domain": "riotinto.com"},
                {"name": "Fortescue Metals Group", "domain": "fmgl.com.au"},
                {"name": "Woodside Energy", "domain": "woodside.com"},
                {"name": "Santos", "domain": "santos.com"},
                {"name": "Origin Energy", "domain": "originenergy.com.au"},
                {"name": "AGL Energy", "domain": "agl.com.au"},
                {"name": "EnergyAustralia", "domain": "energyaustralia.com.au"},
                {"name": "Orica", "domain": "orica.com"},
                {"name": "Incitec Pivot", "domain": "incitecpivot.com.au"},
            ],
            "Healthcare": [
                {"name": "CSL Limited", "domain": "csl.com"},
                {"name": "Cochlear", "domain": "cochlear.com"},
                {"name": "ResMed", "domain": "resmed.com"},
                {"name": "Ramsay Health Care", "domain": "ramsayhealth.com"},
                {"name": "Healius", "domain": "healius.com.au"},
                {"name": "Sonic Healthcare", "domain": "sonichealthcare.com"},
                {"name": "Primary Health Care", "domain": "primary.com.au"},
            ],
            "Construction & Engineering": [
                {"name": "Lendlease", "domain": "lendlease.com"},
                {"name": "CIMIC Group", "domain": "cimic.com.au"},
                {"name": "Downer Group", "domain": "downergroup.com"},
                {"name": "John Holland", "domain": "johnholland.com.au"},
                {"name": "CPB Contractors", "domain": "cpb.com.au"},
                {"name": "Multiplex", "domain": "multiplex.global"},
            ],
            "Aviation & Transport": [
                {"name": "Qantas Airways", "domain": "qantas.com"},
                {"name": "Virgin Australia", "domain": "virginaustralia.com"},
                {"name": "Sydney Airport", "domain": "sydneyairport.com.au"},
                {"name": "Melbourne Airport", "domain": "melbourneairport.com.au"},
                {"name": "Brisbane Airport", "domain": "bne.com.au"},
                {"name": "Perth Airport", "domain": "perthairport.com.au"},
            ],
            "Telecommunications": [
                {"name": "Telstra", "domain": "telstra.com.au"},
                {"name": "Optus", "domain": "optus.com.au"},
                {"name": "TPG Telecom", "domain": "tpg.com.au"},
                {"name": "Vocus Group", "domain": "vocus.com.au"},
                {"name": "iiNet", "domain": "iinet.net.au"},
            ],
            "Media & Entertainment": [
                {"name": "News Corp Australia", "domain": "newscorpaustralia.com"},
                {"name": "Nine Entertainment", "domain": "nine.com.au"},
                {"name": "Seven West Media", "domain": "sevenwestmedia.com.au"},
                {"name": "Foxtel", "domain": "foxtel.com.au"},
                {"name": "Southern Cross Austereo", "domain": "southerncrossaustereo.com.au"},
            ],
            "Education": [
                {"name": "University of Sydney", "domain": "sydney.edu.au"},
                {"name": "University of Melbourne", "domain": "unimelb.edu.au"},
                {"name": "University of Queensland", "domain": "uq.edu.au"},
                {"name": "Monash University", "domain": "monash.edu"},
                {"name": "University of New South Wales", "domain": "unsw.edu.au"},
                {"name": "Australian National University", "domain": "anu.edu.au"},
                {"name": "University of Western Australia", "domain": "uwa.edu.au"},
                {"name": "University of Adelaide", "domain": "adelaide.edu.au"},
                {"name": "University of Tasmania", "domain": "utas.edu.au"},
                {"name": "Griffith University", "domain": "griffith.edu.au"},
            ],
            "Food & Beverage": [
                {"name": "Coca-Cola Amatil", "domain": "ccamatil.com"},
                {"name": "Lion", "domain": "lionco.com"},
                {"name": "Treasury Wine Estates", "domain": "tweglobal.com"},
                {"name": "Fonterra", "domain": "fonterra.com"},
                {"name": "Nestle Australia", "domain": "nestle.com.au"},
                {"name": "Unilever Australia", "domain": "unilever.com.au"},
            ],
            "Real Estate": [
                {"name": "Stockland", "domain": "stockland.com.au"},
                {"name": "Mirvac", "domain": "mirvac.com"},
                {"name": "GPT Group", "domain": "gpt.com.au"},
                {"name": "Scentre Group", "domain": "scentregroup.com.au"},
                {"name": "Vicinity Centres", "domain": "vicinity.com.au"},
            ],
            "Logistics & Transport": [
                {"name": "Toll Group", "domain": "tollgroup.com"},
                {"name": "Linfox", "domain": "linfox.com"},
                {"name": "Aurizon", "domain": "aurizon.com.au"},
                {"name": "Qube Holdings", "domain": "qube.com.au"},
                {"name": "Asciano", "domain": "asciano.com.au"},
            ],
            "Manufacturing": [
                {"name": "BlueScope Steel", "domain": "bluescope.com"},
                {"name": "Amcor", "domain": "amcor.com"},
                {"name": "Brambles", "domain": "brambles.com"},
                {"name": "Cochlear", "domain": "cochlear.com"},
                {"name": "ResMed", "domain": "resmed.com"},
            ],
            "Agriculture": [
                {"name": "Elders", "domain": "elders.com.au"},
                {"name": "GrainCorp", "domain": "graincorp.com.au"},
                {"name": "Costa Group", "domain": "costagroup.com.au"},
                {"name": "Ruralco", "domain": "ruralco.com.au"},
                {"name": "Landmark", "domain": "landmark.com.au"},
            ],
            "Tourism & Hospitality": [
                {"name": "Crown Resorts", "domain": "crownresorts.com.au"},
                {"name": "Accor", "domain": "accor.com"},
                {"name": "Flight Centre", "domain": "flightcentre.com.au"},
                {"name": "Webjet", "domain": "webjet.com.au"},
                {"name": "Expedia", "domain": "expedia.com.au"},
            ]
        }
        
        for industry, company_list in major_corporations.items():
            for company_info in company_list:
                company = CompanyData(
                    name=company_info["name"],
                    domain=company_info["domain"],
                    industry=industry,
                    source="Major Corporations",
                    verified=True,
                    last_updated=datetime.now().isoformat()
                )
                companies.append(company)
        
        logger.success(f"✅ Collected {len(companies)} major corporations")
        return companies
    
    async def _find_company_domain(self, company_name: str, asx_code: str = None) -> str:
        """Find company domain based on name and ASX code."""
        # Common domain patterns for Australian companies
        domain_patterns = [
            f"{company_name.lower().replace(' ', '').replace('limited', '').replace('ltd', '')}.com.au",
            f"{company_name.lower().replace(' ', '').replace('limited', '').replace('ltd', '')}.com",
            f"{asx_code.lower()}.com.au" if asx_code else None,
            f"{asx_code.lower()}.com" if asx_code else None,
        ]
        
        # Remove None values
        domain_patterns = [d for d in domain_patterns if d]
        
        for domain in domain_patterns:
            if await self._verify_domain(domain):
                return domain
        
        return ""
    
    async def _verify_domain(self, domain: str) -> bool:
        """Verify if a domain is accessible."""
        try:
            if not domain:
                return False
            
            # Add protocol if missing
            if not domain.startswith(('http://', 'https://')):
                domain = f"https://{domain}"
            
            async with self.session.head(domain, allow_redirects=True) as response:
                return response.status == 200
        except:
            return False
    
    async def enrich_company_data(self, company: CompanyData) -> CompanyData:
        """Enrich company data with additional information."""
        try:
            if not company.domain:
                return company
            
            # Add protocol if missing
            website_url = company.domain
            if not website_url.startswith(('http://', 'https://')):
                website_url = f"https://{website_url}"
            
            company.website_url = website_url
            
            # Try to find career page
            career_urls = [
                f"{website_url}/careers",
                f"{website_url}/jobs",
                f"{website_url}/careers/",
                f"{website_url}/jobs/",
                f"{website_url}/about/careers",
                f"{website_url}/about/jobs",
            ]
            
            for career_url in career_urls:
                if await self._verify_domain(career_url):
                    company.career_url = career_url
                    break
            
            # Determine company size based on industry and name
            if any(keyword in company.name.lower() for keyword in ['group', 'corporation', 'limited', 'ltd']):
                company.size = "Large"
            elif any(keyword in company.name.lower() for keyword in ['pty', 'proprietary']):
                company.size = "Medium"
            else:
                company.size = "Medium"
            
            return company
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to enrich data for {company.name}: {e}")
            return company
    
    async def collect_all_companies(self) -> List[CompanyData]:
        """Collect companies from all sources."""
        logger.info("🚀 Starting comprehensive company data collection...")
        
        all_companies = []
        
        # Collect from different sources
        sources = [
            ("ASX Companies", self.collect_asx_companies),
            ("Government Companies", self.collect_government_companies),
            ("Major Corporations", self.collect_major_corporations),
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
            if i % 50 == 0:
                logger.info(f"   Processing company {i+1}/{len(unique_companies)}")
            
            enriched_company = await self.enrich_company_data(company)
            enriched_companies.append(enriched_company)
            
            # Add small delay to avoid overwhelming servers
            await asyncio.sleep(0.1)
        
        logger.success(f"✅ Data enrichment complete")
        return enriched_companies
    
    def save_to_csv(self, companies: List[CompanyData], filename: str = "australian_companies_comprehensive.csv"):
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
        logger.info("📊 Dataset Summary:")
        logger.info(f"   Total Companies: {len(companies)}")
        logger.info(f"   With Domains: {len([c for c in companies if c.domain])}")
        logger.info(f"   With Career URLs: {len([c for c in companies if c.career_url])}")
        logger.info(f"   Verified: {len([c for c in companies if c.verified])}")
        
        # Industry breakdown
        industry_counts = df['industry'].value_counts()
        logger.info("   Industry Breakdown:")
        for industry, count in industry_counts.head(10).items():
            logger.info(f"     {industry}: {count}")
        
        return filepath


async def main():
    """Main function to collect Australian company data."""
    collector = AustralianCompanyCollector()
    
    try:
        await collector.initialize()
        
        # Collect all companies
        companies = await collector.collect_all_companies()
        
        # Save to CSV
        filepath = collector.save_to_csv(companies)
        
        logger.success(f"🎉 Collection complete! Data saved to {filepath}")
        
    except Exception as e:
        logger.error(f"❌ Collection failed: {e}")
        raise
    finally:
        await collector.close()


if __name__ == "__main__":
    asyncio.run(main())
