"""Data merger to combine company data from multiple sources."""

import pandas as pd
import asyncio
from typing import List, Dict, Any
from loguru import logger
import os
from datetime import datetime
import json


class CompanyDataMerger:
    """Merges company data from multiple sources and creates comprehensive dataset."""
    
    def __init__(self):
        self.merged_data = []
        self.source_files = []
    
    def load_existing_data(self, file_path: str) -> pd.DataFrame:
        """Load existing company data from CSV."""
        try:
            df = pd.read_csv(file_path)
            logger.info(f"✅ Loaded {len(df)} companies from {file_path}")
            return df
        except Exception as e:
            logger.warning(f"⚠️ Failed to load {file_path}: {e}")
            return pd.DataFrame()
    
    def merge_company_data(self, companies_list: List[pd.DataFrame]) -> pd.DataFrame:
        """Merge multiple company datasets."""
        logger.info("🔄 Merging company data from multiple sources...")
        
        if not companies_list:
            logger.warning("⚠️ No data to merge")
            return pd.DataFrame()
        
        # Combine all dataframes
        merged_df = pd.concat(companies_list, ignore_index=True)
        
        # Remove duplicates based on domain (primary key)
        logger.info(f"📊 Before deduplication: {len(merged_df)} companies")
        
        # Sort by verification status and source priority
        source_priority = {
            'ASX': 1,
            'Government': 2,
            'Major Corporations': 3,
            'Web Directory': 4,
            'Industry Source': 5,
            'Social Media': 6,
            'Custom': 7
        }
        
        merged_df['source_priority'] = merged_df['source'].map(lambda x: source_priority.get(x.split(' - ')[0], 8))
        merged_df = merged_df.sort_values(['domain', 'source_priority', 'verified'], ascending=[True, True, False])
        
        # Remove duplicates, keeping the first (highest priority) entry
        merged_df = merged_df.drop_duplicates(subset=['domain'], keep='first')
        merged_df = merged_df.drop('source_priority', axis=1)
        
        logger.info(f"📊 After deduplication: {len(merged_df)} companies")
        
        return merged_df
    
    def enrich_merged_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Enrich merged data with additional processing."""
        logger.info("🔍 Enriching merged data...")
        
        # Fill missing values
        df['industry'] = df['industry'].fillna('Unknown')
        df['size'] = df['size'].fillna('Medium')
        df['verified'] = df['verified'].fillna(False)
        
        # Standardize industry names
        industry_mapping = {
            'Technology': 'Technology',
            'IT': 'Technology',
            'Software': 'Technology',
            'Fintech': 'Technology',
            'Banking': 'Banking & Finance',
            'Finance': 'Banking & Finance',
            'Financial Services': 'Banking & Finance',
            'Insurance': 'Banking & Finance',
            'Retail': 'Retail',
            'E-commerce': 'Retail',
            'Healthcare': 'Healthcare',
            'Medical': 'Healthcare',
            'Pharmaceutical': 'Healthcare',
            'Education': 'Education',
            'University': 'Education',
            'School': 'Education',
            'Government': 'Government',
            'Public Sector': 'Government',
            'Mining': 'Mining & Resources',
            'Resources': 'Mining & Resources',
            'Energy': 'Mining & Resources',
            'Oil & Gas': 'Mining & Resources',
            'Construction': 'Construction & Engineering',
            'Engineering': 'Construction & Engineering',
            'Real Estate': 'Real Estate',
            'Property': 'Real Estate',
            'Media': 'Media & Entertainment',
            'Entertainment': 'Media & Entertainment',
            'Telecommunications': 'Telecommunications',
            'Telco': 'Telecommunications',
            'Logistics': 'Logistics & Transport',
            'Transport': 'Logistics & Transport',
            'Manufacturing': 'Manufacturing',
            'Agriculture': 'Agriculture',
            'Food & Beverage': 'Food & Beverage',
            'Tourism': 'Tourism & Hospitality',
            'Hospitality': 'Tourism & Hospitality',
        }
        
        df['industry'] = df['industry'].map(industry_mapping).fillna(df['industry'])
        
        # Standardize company sizes
        size_mapping = {
            'Large': 'Large',
            'L': 'Large',
            'Enterprise': 'Large',
            'Medium': 'Medium',
            'M': 'Medium',
            'Mid-size': 'Medium',
            'Small': 'Small',
            'S': 'Small',
            'Startup': 'Small',
        }
        
        df['size'] = df['size'].map(size_mapping).fillna(df['size'])
        
        # Add timestamp
        df['last_updated'] = datetime.now().isoformat()
        
        # Generate company IDs
        df['company_id'] = range(1, len(df) + 1)
        
        logger.success("✅ Data enrichment complete")
        return df
    
    def validate_data_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate data quality and return statistics."""
        logger.info("🔍 Validating data quality...")
        
        stats = {
            'total_companies': len(df),
            'with_domains': len(df[df['domain'].notna() & (df['domain'] != '')]),
            'with_career_urls': len(df[df['career_url'].notna() & (df['career_url'] != '')]),
            'with_descriptions': len(df[df['description'].notna() & (df['description'] != '')]),
            'with_employee_counts': len(df[df['employees'].notna()]),
            'verified_companies': len(df[df['verified'] == True]),
            'industry_distribution': df['industry'].value_counts().to_dict(),
            'size_distribution': df['size'].value_counts().to_dict(),
            'source_distribution': df['source'].value_counts().to_dict(),
        }
        
        # Data quality issues
        issues = []
        
        # Check for missing domains
        missing_domains = len(df[df['domain'].isna() | (df['domain'] == '')])
        if missing_domains > 0:
            issues.append(f"{missing_domains} companies missing domains")
        
        # Check for duplicate names
        duplicate_names = len(df[df.duplicated(subset=['name'], keep=False)])
        if duplicate_names > 0:
            issues.append(f"{duplicate_names} companies with duplicate names")
        
        # Check for invalid domains
        invalid_domains = 0
        for domain in df['domain'].dropna():
            if not self._is_valid_domain(domain):
                invalid_domains += 1
        
        if invalid_domains > 0:
            issues.append(f"{invalid_domains} companies with invalid domains")
        
        stats['data_quality_issues'] = issues
        
        logger.info("📊 Data Quality Report:")
        logger.info(f"   Total Companies: {stats['total_companies']}")
        logger.info(f"   With Domains: {stats['with_domains']} ({stats['with_domains']/stats['total_companies']*100:.1f}%)")
        logger.info(f"   With Career URLs: {stats['with_career_urls']} ({stats['with_career_urls']/stats['total_companies']*100:.1f}%)")
        logger.info(f"   Verified: {stats['verified_companies']} ({stats['verified_companies']/stats['total_companies']*100:.1f}%)")
        
        if issues:
            logger.warning("⚠️ Data Quality Issues:")
            for issue in issues:
                logger.warning(f"   - {issue}")
        else:
            logger.success("✅ No data quality issues found")
        
        return stats
    
    def _is_valid_domain(self, domain: str) -> bool:
        """Check if domain is valid."""
        if not domain or pd.isna(domain):
            return False
        
        # Basic domain validation
        import re
        domain_pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$'
        return bool(re.match(domain_pattern, domain))
    
    def save_merged_data(self, df: pd.DataFrame, filename: str = "australian_companies_merged.csv"):
        """Save merged data to CSV."""
        logger.info(f"💾 Saving merged data to {filename}...")
        
        # Create output directory
        os.makedirs("output", exist_ok=True)
        
        # Save to CSV
        filepath = f"output/{filename}"
        df.to_csv(filepath, index=False)
        
        logger.success(f"✅ Saved to {filepath}")
        
        # Save statistics
        stats = self.validate_data_quality(df)
        stats_file = f"output/{filename.replace('.csv', '_stats.json')}"
        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2)
        
        logger.info(f"📊 Statistics saved to {stats_file}")
        
        return filepath, stats
    
    def create_career_urls_dataset(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create a dataset focused on companies with career URLs for job scraping."""
        logger.info("🎯 Creating career URLs dataset...")
        
        # Filter companies with career URLs
        career_df = df[df['career_url'].notna() & (df['career_url'] != '')].copy()
        
        # Add additional fields for job scraping
        career_df['scraping_priority'] = career_df.apply(self._calculate_scraping_priority, axis=1)
        career_df['estimated_jobs'] = career_df.apply(self._estimate_job_count, axis=1)
        
        # Sort by priority
        career_df = career_df.sort_values('scraping_priority', ascending=False)
        
        logger.success(f"✅ Created career dataset with {len(career_df)} companies")
        
        return career_df
    
    def _calculate_scraping_priority(self, row) -> int:
        """Calculate scraping priority for a company."""
        priority = 0
        
        # Base priority by source
        source_priority = {
            'ASX': 100,
            'Government': 90,
            'Major Corporations': 80,
            'Web Directory': 60,
            'Industry Source': 70,
            'Social Media': 50,
        }
        
        source = row.get('source', '').split(' - ')[0]
        priority += source_priority.get(source, 30)
        
        # Boost for verified companies
        if row.get('verified', False):
            priority += 20
        
        # Boost for large companies
        if row.get('size') == 'Large':
            priority += 15
        elif row.get('size') == 'Medium':
            priority += 10
        
        # Boost for companies with employee counts
        if pd.notna(row.get('employees')):
            priority += 10
        
        return priority
    
    def _estimate_job_count(self, row) -> int:
        """Estimate number of jobs based on company characteristics."""
        base_jobs = 10
        
        # Adjust based on company size
        size_multiplier = {
            'Large': 5,
            'Medium': 2,
            'Small': 1,
        }
        
        size = row.get('size', 'Medium')
        multiplier = size_multiplier.get(size, 2)
        
        # Adjust based on industry
        industry_multiplier = {
            'Technology': 1.5,
            'Healthcare': 1.3,
            'Banking & Finance': 1.2,
            'Retail': 1.1,
            'Government': 1.0,
        }
        
        industry = row.get('industry', 'Unknown')
        industry_mult = industry_multiplier.get(industry, 1.0)
        
        estimated = int(base_jobs * multiplier * industry_mult)
        return min(estimated, 200)  # Cap at 200 jobs


async def main():
    """Main function to merge company data."""
    merger = CompanyDataMerger()
    
    # Load data from different sources
    data_sources = [
        "output/australian_companies_comprehensive.csv",
        "output/australian_companies_enhanced.csv",
    ]
    
    companies_list = []
    
    for source in data_sources:
        if os.path.exists(source):
            df = merger.load_existing_data(source)
            if not df.empty:
                companies_list.append(df)
        else:
            logger.warning(f"⚠️ Source file not found: {source}")
    
    if not companies_list:
        logger.error("❌ No data sources found. Please run the data collectors first.")
        return
    
    # Merge data
    merged_df = merger.merge_company_data(companies_list)
    
    if merged_df.empty:
        logger.error("❌ No data to merge")
        return
    
    # Enrich data
    enriched_df = merger.enrich_merged_data(merged_df)
    
    # Save merged data
    filepath, stats = merger.save_merged_data(enriched_df)
    
    # Create career URLs dataset
    career_df = merger.create_career_urls_dataset(enriched_df)
    career_filepath = merger.save_merged_data(career_df, "australian_companies_career_ready.csv")
    
    logger.success(f"🎉 Data merging complete!")
    logger.info(f"📁 Merged dataset: {filepath}")
    logger.info(f"📁 Career-ready dataset: {career_filepath[0]}")


if __name__ == "__main__":
    asyncio.run(main())
