"""
Configuration management for Stock Scanner API
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration"""
    
    # Polygon.io API settings
    POLYGON_API_KEY = os.getenv('POLYGON_API_KEY')
    POLYGON_BASE_URL = 'https://api.polygon.io'
    
    # US Stock Exchanges
    EXCHANGES = ['XNYS', 'XNAS', 'XASE']  # NYSE, NASDAQ, NYSE American
    
    # Flask settings
    FLASK_ENV = os.getenv('FLASK_ENV', 'development')
    FLASK_DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    PORT = int(os.getenv('PORT', 5000))
    
    # Market cap filter bounds (in USD)
    MIN_MARKET_CAP = 10_000_000  # 10M
    MAX_MARKET_CAP = 100_000_000  # 100M
    
    # API rate limiting (adjust based on your Polygon plan)
    REQUEST_DELAY = 0.1  # seconds between requests for free tier
    
    # Excel export settings
    EXCEL_FILENAME = os.getenv('EXCEL_FILENAME', 'scan_results.xlsx')
    EXCEL_EXPORT_ENABLED = os.getenv('EXCEL_EXPORT_ENABLED', 'True').lower() == 'true'
    
    # Threading configuration
    MAX_WORKERS = int(os.getenv('MAX_WORKERS', 20))  # Number of concurrent threads
    
    @classmethod
    def validate(cls):
        """Validate required configuration"""
        if not cls.POLYGON_API_KEY:
            raise ValueError(
                "POLYGON_API_KEY not found in environment. "
                "Please copy .env.example to .env and add your API key."
            )
        return True
