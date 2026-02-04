"""
Polygon.io API client wrapper
"""
import time
import requests
from config import Config


class PolygonClient:
    """Client for interacting with Polygon.io API"""
    
    def __init__(self, api_key=None):
        """
        Initialize Polygon client.
        
        Args:
            api_key: Polygon API key (uses config if not provided)
        """
        self.api_key = api_key or Config.POLYGON_API_KEY
        self.base_url = Config.POLYGON_BASE_URL
        self.request_delay = Config.REQUEST_DELAY
        
        if not self.api_key:
            raise ValueError("Polygon API key is required")
    
    def _make_request(self, endpoint, params=None):
        """
        Make API request with error handling.
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
        
        Returns:
            Response JSON data
        """
        url = f"{self.base_url}{endpoint}"
        
        # Add API key to params
        if params is None:
            params = {}
        params['apiKey'] = self.api_key
        
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            # Rate limiting
            time.sleep(self.request_delay)
            
            return response.json()
        
        except requests.exceptions.HTTPError as e:
            if response.status_code == 429:
                raise Exception("Rate limit exceeded. Please upgrade your Polygon plan or try again later.")
            elif response.status_code == 401:
                raise Exception("Invalid API key. Please check your POLYGON_API_KEY in .env file.")
            else:
                raise Exception(f"API request failed: {str(e)}")
        
        except requests.exceptions.RequestException as e:
            raise Exception(f"Network error: {str(e)}")
    
    def fetch_all_us_stocks(self):
        """
        Fetch all tickers from main US exchanges (XNYS, XNAS, XASE).
        Handles pagination across each exchange.
        
        Returns:
            List of ticker symbols (strings)
        """
        exchanges = Config.EXCHANGES
        all_tickers = []

        for exch in exchanges:
            print(f"\n🚀 Fetching tickers for {exch}...")
            url = f"{self.base_url}/v3/reference/tickers?market=stocks&active=true&type=CS&locale=us&exchange={exch}&limit=1000&apiKey={self.api_key}"

            while url:
                try:
                    response = requests.get(url, timeout=30)
                    response.raise_for_status()
                    
                    data = response.json()
                    results = data.get("results", [])
                    
                    # Append only ticker symbols
                    all_tickers.extend([item["ticker"] for item in results])

                    # Check for next page
                    url = data.get("next_url")
                    if url:
                        url += f"&apiKey={self.api_key}"  # re-append API key for pagination

                    print(f"📈 {exch}: {len(results)} tickers fetched, total so far {len(all_tickers)}")
                    
                    # Rate limiting
                    time.sleep(self.request_delay)
                
                except requests.exceptions.RequestException as e:
                    print(f"⚠️  Error fetching from {exch}: {str(e)}")
                    break

        print(f"\n✅ Done! Total tickers fetched across exchanges: {len(all_tickers)}")
        return all_tickers
    
    def get_ticker_market_cap(self, ticker):
        """
        Get market cap for a specific ticker.
        
        Args:
            ticker: Stock ticker symbol
        
        Returns:
            Market cap value or None
        """
        endpoint = f"/v3/reference/tickers/{ticker}"
        
        try:
            data = self._make_request(endpoint)
            
            if 'results' in data:
                return data['results'].get('market_cap')
            
            return None
        
        except Exception:
            return None
    
    
    def get_shares_outstanding(self, ticker):
        """
        Get shares outstanding for a ticker.
        
        Args:
            ticker: Stock ticker symbol
        
        Returns:
            Shares outstanding or None
        """
        endpoint = f"/v3/reference/tickers/{ticker}"
        
        try:
            data = self._make_request(endpoint)
            
            if 'results' in data:
                # Try to get weighted shares outstanding
                shares = data['results'].get('weighted_shares_outstanding')
                if not shares:
                    # Fallback to share_class_shares_outstanding
                    shares = data['results'].get('share_class_shares_outstanding')
                return shares
            
            return None
        
        except Exception:
            return None
    
    def get_daily_bar(self, ticker, date):
        """
        Get daily OHLCV data for a ticker on a specific date.
        
        Args:
            ticker: Stock ticker symbol
            date: Date in YYYY-MM-DD format
        
        Returns:
            Daily bar data or None if not found
        """
        endpoint = f"/v2/aggs/ticker/{ticker}/range/1/day/{date}/{date}"
        
        try:
            data = self._make_request(endpoint)
            
            if data.get('resultsCount', 0) > 0 and 'results' in data:
                bar = data['results'][0]
                return {
                    'ticker': ticker,
                    'date': date,
                    'open': bar.get('o'),
                    'high': bar.get('h'),
                    'low': bar.get('l'),
                    'close': bar.get('c'),
                    'volume': bar.get('v'),
                    'vwap': bar.get('vw'),
                    'transactions': bar.get('n')
                }
            
            return None
        
        except Exception as e:
            print(f"Warning: Could not fetch data for {ticker}: {str(e)}")
            return None
    
    def get_macd(self, ticker, date):
        """
        Get MACD indicator for a ticker on a specific date.
        
        MACD Histogram = MACD Line - Signal Line
        - Positive histogram (> 0) = Green bars = Bullish
        - Negative histogram (< 0) = Red bars = Bearish
        
        Args:
            ticker: Stock ticker symbol
            date: Date in YYYY-MM-DD format
        
        Returns:
            dict with 'macd', 'signal', 'histogram' or None if not available
        """
        # Convert date to timestamp (milliseconds)
        from datetime import datetime
        date_obj = datetime.strptime(date, '%Y-%m-%d')
        timestamp = int(date_obj.timestamp() * 1000)
        
        endpoint = f"/v1/indicators/macd/{ticker}"
        params = {
            'timestamp': timestamp,
            'timespan': 'day',
            'adjusted': 'true',
            'short_window': 12,
            'long_window': 26,
            'signal_window': 9,
            'series_type': 'close',
            'order': 'desc',
            'limit': 1
        }
        
        try:
            data = self._make_request(endpoint, params)
            
            if data.get('status') == 'OK' and 'results' in data and 'values' in data['results']:
                values = data['results']['values']
                if len(values) > 0:
                    value = values[0]
                    macd = value.get('value')
                    signal = value.get('signal')
                    
                    if macd is not None and signal is not None:
                        histogram = macd - signal
                        return {
                            'macd': macd,
                            'signal': signal,
                            'histogram': histogram
                        }
            
            return None
        
        except Exception:
            # Silently return None if MACD data unavailable
            return None
    
    def get_ticker_details(self, ticker):
        """
        Get detailed information about a ticker including market cap.
        
        Args:
            ticker: Stock ticker symbol
        
        Returns:
            Ticker details or None if not found
        """
        endpoint = f"/v3/reference/tickers/{ticker}"
        
        try:
            data = self._make_request(endpoint)
            
            if 'results' in data:
                result = data['results']
                return {
                    'ticker': result.get('ticker'),
                    'name': result.get('name'),
                    'market_cap': result.get('market_cap'),
                    'primary_exchange': result.get('primary_exchange'),
                    'type': result.get('type'),
                    'currency': result.get('currency_name', 'USD')
                }
            
            return None
        
        except Exception as e:
            print(f"Warning: Could not fetch details for {ticker}: {str(e)}")
            return None
