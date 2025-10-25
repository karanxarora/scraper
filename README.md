# Australian Job Scraper

A production-ready, ethical job scraper that extracts job postings from Australian company career pages using advanced web scraping techniques.

## Features

- **200+ Australian Companies**: Covers major employers across 20+ industries
- **ATS Platform Detection**: Automatically detects and adapts to different Applicant Tracking Systems
- **Ethical Scraping**: Respects robots.txt, implements rate limiting, and uses proper delays
- **Async/Concurrent Processing**: Handles hundreds of parallel scrapes with semaphore control
- **Content-Based Deduplication**: Uses Blake2b hashing to prevent duplicate job postings
- **Comprehensive Error Handling**: Exponential backoff retries and circuit breaker patterns
- **Production Ready**: Full logging, database integration, and CSV export

## Supported ATS Platforms

- Workday
- Greenhouse
- Lever
- SmartRecruiters
- iCIMS
- Taleo
- BambooHR
- Jobvite
- Ashby
- Breezy
- Custom solutions

## Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd australian-job-scraper
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Install Playwright browsers:**
```bash
playwright install chromium
```

4. **Set up PostgreSQL database:**
```bash
# Create database
createdb job_scraper

# Set environment variables
cp env.example .env
# Edit .env with your database credentials
```

5. **Configure environment variables:**
```bash
# Copy example environment file
cp env.example .env

# Edit .env with your settings
DATABASE_URL=postgresql://username:password@localhost:5432/job_scraper
DB_POOL_MIN=5
DB_POOL_MAX=20
MAX_CONCURRENT_SCRAPERS=10
BATCH_SIZE=50
REQUESTS_PER_MINUTE=5
```

## Usage

### Basic Usage

```bash
python main.py
```

### Configuration

The scraper can be configured via environment variables in `.env`:

```env
# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/job_scraper
DB_POOL_MIN=5
DB_POOL_MAX=20

# Scraping Configuration
MAX_CONCURRENT_SCRAPERS=10
BATCH_SIZE=50
REQUESTS_PER_MINUTE=5
BATCH_DELAY_SECONDS=30

# Browser Configuration
HEADLESS=true
USER_AGENT=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36
VIEWPORT_WIDTH=1920
VIEWPORT_HEIGHT=1080

# Proxy Configuration (optional)
PROXY_FILE=data/proxies.txt
PROXY_COOLDOWN_MINUTES=5

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=logs/scraper.log
LOG_ROTATION=500 MB
LOG_RETENTION=10 days
```

## Architecture

### Phase 1: Company List Management
- Loads 200+ Australian companies from CSV
- Supports major employers across all industries
- Database integration with company metadata

### Phase 2: ATS Platform Detection
- Automatic detection of Applicant Tracking Systems
- Platform-specific scraping strategies
- Support for 10+ major ATS platforms

### Phase 3: Playwright Integration
- Modern browser automation with Playwright
- JavaScript rendering support
- Async/await throughout

### Phase 4: Anti-Bot Measures
- Per-domain rate limiting
- Proxy rotation support
- Exponential backoff retries

### Phase 5: Ethical Compliance
- robots.txt respect
- Identifiable user agents
- Proper request delays

### Phase 6: Scalable Architecture
- Batch processing (50 companies per batch)
- Concurrent scraping (10 parallel scrapers)
- Connection pooling

### Phase 7: Data Quality
- Content-based deduplication
- Blake2b hashing
- Data integrity checks

### Phase 8: Error Handling
- Comprehensive logging
- Circuit breaker patterns
- Graceful degradation

### Phase 9: Production Deployment
- Complete orchestration
- CSV export
- Performance monitoring

## Database Schema

### Companies Table
```sql
CREATE TABLE companies (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) UNIQUE NOT NULL,
    career_url TEXT NOT NULL,
    ats_platform VARCHAR(50),
    industry VARCHAR(100),
    size VARCHAR(50),
    last_scraped TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Jobs Table
```sql
CREATE TABLE jobs (
    id SERIAL PRIMARY KEY,
    job_title VARCHAR(500) NOT NULL,
    job_url TEXT UNIQUE NOT NULL,
    location VARCHAR(255),
    job_type VARCHAR(100),
    description TEXT,
    posted_date TIMESTAMP,
    company_name VARCHAR(255) NOT NULL,
    ats_platform VARCHAR(50),
    content_hash VARCHAR(32) UNIQUE NOT NULL,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Scrape Logs Table
```sql
CREATE TABLE scrape_logs (
    id SERIAL PRIMARY KEY,
    company_name VARCHAR(255) NOT NULL,
    url TEXT NOT NULL,
    status VARCHAR(50) NOT NULL,
    jobs_found INTEGER DEFAULT 0,
    error_message TEXT,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Output

The scraper generates:

1. **Timestamped CSV files** in `output/` directory
2. **Comprehensive logs** in `logs/scraper.log`
3. **Database records** with full job details
4. **Performance statistics** and success rates

## Performance

- **Concurrent Processing**: 10 parallel scrapers
- **Batch Processing**: 50 companies per batch
- **Rate Limiting**: 5 requests per minute per domain
- **Memory Efficient**: Connection pooling and resource cleanup
- **Scalable**: Handles 200+ companies efficiently

## Error Handling

- **Exponential Backoff**: 1s → 2s → 10s retry delays
- **Circuit Breaker**: Stops retrying after 3 attempts
- **Graceful Degradation**: Continues processing on individual failures
- **Comprehensive Logging**: All errors logged with context

## Ethical Considerations

- **robots.txt Compliance**: Checks and respects robots.txt files
- **Rate Limiting**: Prevents server overload
- **Identifiable User Agent**: Uses proper identification
- **Public Data Only**: Only scrapes publicly available job postings
- **Respectful Delays**: Adds delays between requests

## Monitoring

The scraper provides detailed monitoring:

- Real-time progress updates
- Success/failure rates
- Performance metrics
- Error tracking
- Resource usage

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:

1. Check the logs in `logs/scraper.log`
2. Review the database scrape_logs table
3. Check your environment configuration
4. Open an issue on GitHub

## Changelog

### v1.0.0
- Initial release
- Support for 200+ Australian companies
- 10+ ATS platform detection
- Full async/await implementation
- Production-ready error handling
- Comprehensive logging and monitoring
