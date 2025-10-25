"""ATS (Applicant Tracking System) platform detection and classification."""

import re
from typing import Optional, Dict, Any
from urllib.parse import urlparse
from loguru import logger


class ATSDetector:
    """Detects ATS platforms based on URL patterns and page content."""
    
    # ATS URL patterns and signatures
    ATS_PATTERNS = {
        'workday': [
            r'myworkdayjobs\.com',
            r'wd[0-9]+\.myworkdayjobs\.com',
            r'workday\.com.*jobs'
        ],
        'greenhouse': [
            r'boards\.greenhouse\.io',
            r'grnh\.se',
            r'/boards/',
            r'greenhouse\.io.*jobs'
        ],
        'lever': [
            r'jobs\.lever\.co',
            r'lever\.co.*jobs',
            r'lever\.co.*careers'
        ],
        'smartrecruiters': [
            r'jobs\.smartrecruiters\.com',
            r'smartrecruiters\.com.*jobs'
        ],
        'icims': [
            r'icims\.com/jobs',
            r'icims\.com.*careers'
        ],
        'taleo': [
            r'taleo\.net',
            r'oracle\.com.*taleo'
        ],
        'bamboohr': [
            r'bamboohr\.com',
            r'bamboohr\.com.*careers'
        ],
        'jobvite': [
            r'jobvite\.com',
            r'jobvite\.com.*jobs'
        ],
        'ashby': [
            r'ashbyhq\.com',
            r'jobs\.ashbyhq\.com'
        ],
        'breezy': [
            r'breezy\.hr',
            r'breezy\.hr.*jobs'
        ]
    }
    
    # HTML content indicators for each ATS
    ATS_CONTENT_INDICATORS = {
        'workday': [
            'workday',
            'wd-',
            'myworkday',
            'workdayjobs'
        ],
        'greenhouse': [
            'greenhouse',
            'grnh',
            'boards.greenhouse',
            'greenhouse.io'
        ],
        'lever': [
            'lever',
            'lever.co',
            'lever-'
        ],
        'smartrecruiters': [
            'smartrecruiters',
            'smartrecruiters.com'
        ],
        'icims': [
            'icims',
            'iCIMS'
        ],
        'taleo': [
            'taleo',
            'oracle taleo'
        ],
        'bamboohr': [
            'bamboohr',
            'bamboo hr'
        ],
        'jobvite': [
            'jobvite',
            'jobvite.com'
        ],
        'ashby': [
            'ashby',
            'ashbyhq'
        ],
        'breezy': [
            'breezy',
            'breezy.hr'
        ]
    }
    
    def identify_ats_platform(self, url: str, html_content: str = None) -> str:
        """
        Identify ATS platform based on URL patterns and HTML content.
        
        Args:
            url: Career page URL
            html_content: Optional HTML content for additional analysis
            
        Returns:
            Detected ATS platform name or 'custom' if unknown
        """
        try:
            # First, check URL patterns
            detected_platform = self._check_url_patterns(url)
            if detected_platform:
                logger.debug(f"🔍 Detected ATS from URL: {detected_platform}")
                return detected_platform
            
            # If HTML content provided, check content indicators
            if html_content:
                detected_platform = self._check_content_indicators(html_content)
                if detected_platform:
                    logger.debug(f"🔍 Detected ATS from content: {detected_platform}")
                    return detected_platform
            
            logger.debug(f"🔍 No ATS detected for URL: {url}")
            return "custom"
            
        except Exception as e:
            logger.warning(f"⚠️ Error detecting ATS for {url}: {e}")
            return "custom"
    
    def _check_url_patterns(self, url: str) -> Optional[str]:
        """Check URL against known ATS patterns."""
        url_lower = url.lower()
        
        for platform, patterns in self.ATS_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, url_lower):
                    return platform
        
        return None
    
    def _check_content_indicators(self, html_content: str) -> Optional[str]:
        """Check HTML content for ATS indicators."""
        content_lower = html_content.lower()
        
        # Count matches for each platform
        platform_scores = {}
        
        for platform, indicators in self.ATS_CONTENT_INDICATORS.items():
            score = 0
            for indicator in indicators:
                if indicator.lower() in content_lower:
                    score += 1
            platform_scores[platform] = score
        
        # Return platform with highest score (minimum 2 matches)
        if platform_scores:
            best_platform = max(platform_scores, key=platform_scores.get)
            if platform_scores[best_platform] >= 2:
                return best_platform
        
        return None
    
    def get_platform_scraper_config(self, platform: str) -> Dict[str, Any]:
        """
        Get platform-specific scraping configuration.
        
        Args:
            platform: Detected ATS platform name
            
        Returns:
            Configuration dictionary for the platform
        """
        configs = {
            'workday': {
                'job_selector': '.css-1q2dra3, .css-1q2dra3 a',
                'title_selector': '.css-1q2dra3 a',
                'location_selector': '.css-1q2dra3 .css-1q2dra3',
                'wait_selector': '.css-1q2dra3',
                'pagination_selector': '.css-1q2dra3'
            },
            'greenhouse': {
                'job_selector': '.opening',
                'title_selector': '.opening a',
                'location_selector': '.location',
                'wait_selector': '.opening',
                'pagination_selector': '.pagination'
            },
            'lever': {
                'job_selector': '.posting',
                'title_selector': '.posting-title a',
                'location_selector': '.posting-categories',
                'wait_selector': '.posting',
                'pagination_selector': '.pagination'
            },
            'smartrecruiters': {
                'job_selector': '.opening',
                'title_selector': '.opening a',
                'location_selector': '.location',
                'wait_selector': '.opening',
                'pagination_selector': '.pagination'
            },
            'custom': {
                'job_selector': 'a[href*="job"], a[href*="career"], .job, .position',
                'title_selector': 'a, .job-title, .position-title',
                'location_selector': '.location, .city, .address',
                'wait_selector': 'body',
                'pagination_selector': '.pagination, .next, .more'
            }
        }
        
        return configs.get(platform, configs['custom'])


# Global ATS detector instance
ats_detector = ATSDetector()
