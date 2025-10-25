"""Comprehensive Australian company data collection orchestrator."""

import asyncio
import os
import sys
from loguru import logger
from datetime import datetime
import subprocess


class AustralianCompanyDataCollector:
    """Orchestrates the complete Australian company data collection process."""
    
    def __init__(self):
        self.start_time = None
        self.output_dir = "output"
        self.logs_dir = "logs"
        
    def setup_directories(self):
        """Create necessary directories."""
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)
        os.makedirs("data", exist_ok=True)
        
        logger.info("✅ Directories created")
    
    def configure_logging(self):
        """Configure logging for the collection process."""
        logger.remove()
        
        # File logging
        logger.add(
            f"{self.logs_dir}/company_collection.log",
            rotation="100 MB",
            retention="7 days",
            level="DEBUG",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
        )
        
        # Console logging
        logger.add(
            lambda msg: print(msg, end=""),
            level="INFO",
            format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}"
        )
        
        logger.info("✅ Logging configured")
    
    async def run_data_collection(self):
        """Run the complete data collection process."""
        self.start_time = datetime.now()
        
        logger.info("🚀 Starting Australian Company Data Collection")
        logger.info("=" * 60)
        
        try:
            # Step 1: Collect from basic sources
            logger.info("📊 Step 1: Collecting from basic sources...")
            await self._run_script("company_data_collector.py")
            
            # Step 2: Collect from enhanced sources
            logger.info("📊 Step 2: Collecting from enhanced sources...")
            await self._run_script("enhanced_company_collector.py")
            
            # Step 3: Merge all data
            logger.info("📊 Step 3: Merging all data...")
            await self._run_script("data_merger.py")
            
            # Step 4: Generate final reports
            logger.info("📊 Step 4: Generating final reports...")
            await self._generate_final_reports()
            
            # Calculate duration
            duration = datetime.now() - self.start_time
            
            logger.success("🎉 Data collection complete!")
            logger.info(f"⏱️ Total duration: {duration}")
            logger.info(f"📁 Output directory: {self.output_dir}")
            
        except Exception as e:
            logger.error(f"❌ Data collection failed: {e}")
            raise
    
    async def _run_script(self, script_name: str):
        """Run a Python script."""
        try:
            logger.info(f"🔄 Running {script_name}...")
            
            # Run the script
            result = subprocess.run(
                [sys.executable, script_name],
                capture_output=True,
                text=True,
                timeout=1800  # 30 minute timeout
            )
            
            if result.returncode == 0:
                logger.success(f"✅ {script_name} completed successfully")
                if result.stdout:
                    logger.debug(f"Output: {result.stdout}")
            else:
                logger.error(f"❌ {script_name} failed with return code {result.returncode}")
                if result.stderr:
                    logger.error(f"Error: {result.stderr}")
                raise Exception(f"Script {script_name} failed")
                
        except subprocess.TimeoutExpired:
            logger.error(f"❌ {script_name} timed out after 30 minutes")
            raise
        except Exception as e:
            logger.error(f"❌ Failed to run {script_name}: {e}")
            raise
    
    async def _generate_final_reports(self):
        """Generate final reports and summaries."""
        logger.info("📋 Generating final reports...")
        
        try:
            # Check what files were created
            output_files = os.listdir(self.output_dir)
            csv_files = [f for f in output_files if f.endswith('.csv')]
            
            logger.info(f"📁 Generated files:")
            for file in csv_files:
                file_path = os.path.join(self.output_dir, file)
                file_size = os.path.getsize(file_path)
                logger.info(f"   - {file} ({file_size:,} bytes)")
            
            # Generate summary report
            await self._create_summary_report(csv_files)
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to generate reports: {e}")
    
    async def _create_summary_report(self, csv_files: list):
        """Create a summary report of the collected data."""
        try:
            import pandas as pd
            
            summary = {
                'collection_date': datetime.now().isoformat(),
                'total_files': len(csv_files),
                'files': csv_files,
                'total_duration': str(datetime.now() - self.start_time) if self.start_time else 'Unknown'
            }
            
            # Analyze the main merged file
            merged_file = None
            for file in csv_files:
                if 'merged' in file or 'comprehensive' in file:
                    merged_file = file
                    break
            
            if merged_file:
                df = pd.read_csv(os.path.join(self.output_dir, merged_file))
                summary['total_companies'] = len(df)
                summary['companies_with_domains'] = len(df[df['domain'].notna() & (df['domain'] != '')])
                summary['companies_with_career_urls'] = len(df[df['career_url'].notna() & (df['career_url'] != '')])
                summary['verified_companies'] = len(df[df['verified'] == True])
                
                # Industry breakdown
                industry_counts = df['industry'].value_counts()
                summary['top_industries'] = industry_counts.head(10).to_dict()
                
                # Size breakdown
                size_counts = df['size'].value_counts()
                summary['size_distribution'] = size_counts.to_dict()
            
            # Save summary
            summary_file = os.path.join(self.output_dir, 'collection_summary.json')
            import json
            with open(summary_file, 'w') as f:
                json.dump(summary, f, indent=2)
            
            logger.success(f"📋 Summary report saved to {summary_file}")
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to create summary report: {e}")
    
    def print_usage_instructions(self):
        """Print usage instructions for the collected data."""
        logger.info("📖 Usage Instructions:")
        logger.info("=" * 40)
        logger.info("1. For job scraping, use the 'career_ready' dataset")
        logger.info("2. The merged dataset contains all collected companies")
        logger.info("3. Check the collection_summary.json for statistics")
        logger.info("4. Use the data with the job scraper:")
        logger.info("   python main.py")
        logger.info("=" * 40)


async def main():
    """Main function."""
    collector = AustralianCompanyDataCollector()
    
    try:
        # Setup
        collector.setup_directories()
        collector.configure_logging()
        
        # Run collection
        await collector.run_data_collection()
        
        # Print instructions
        collector.print_usage_instructions()
        
    except KeyboardInterrupt:
        logger.warning("⚠️ Collection interrupted by user")
    except Exception as e:
        logger.error(f"❌ Collection failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
