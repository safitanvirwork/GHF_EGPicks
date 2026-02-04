"""
Stock scanner service for analyzing volume vs market cap
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from services.polygon_client import PolygonClient
from config import Config


class StockScanner:
    """Scanner for finding high-volume stocks"""
    
    def __init__(self, polygon_client=None):
        """
        Initialize scanner.
        
        Args:
            polygon_client: PolygonClient instance (creates new one if not provided)
        """
        self.client = polygon_client or PolygonClient()
        self.min_mcap = Config.MIN_MARKET_CAP
        self.max_mcap = Config.MAX_MARKET_CAP
        self.results_lock = Lock()
    
    def _process_ticker(self, ticker, date, previous_date):
        """
        Process a single ticker (designed to run in thread).
        
        Criteria:
        1. Previous day (date-1): Volume × Close Price > Market Cap
        2. Current day (date): 
           - Volume < Previous day volume (cooling off)
           - Daily change % < 15%
        
        Args:
            ticker: Stock ticker symbol
            date: Current date string in YYYY-MM-DD format
            previous_date: Previous trading day string in YYYY-MM-DD format
        
        Returns:
            Stock data dict if criteria met, None otherwise
        """
        try:
            # Get shares outstanding
            shares_outstanding = self.client.get_shares_outstanding(ticker)
            
            if not shares_outstanding:
                return None
            
            # Get daily bar data for PREVIOUS day (D-1)
            prev_bar = self.client.get_daily_bar(ticker, previous_date)
            
            if not prev_bar or not prev_bar.get('close') or not prev_bar.get('volume') or not prev_bar.get('open'):
                return None
            
            prev_close = prev_bar['close']
            prev_volume = prev_bar['volume']
            prev_open = prev_bar['open']
            prev_dollar_volume = prev_volume * prev_close
            
            # Calculate HISTORICAL market cap for previous day
            prev_market_cap = shares_outstanding * prev_close
            
            # Check market cap range on PREVIOUS day
            if prev_market_cap < self.min_mcap or prev_market_cap > self.max_mcap:
                return None
            
            # Check if previous day had high volume (Volume × Close > Market Cap)
            if prev_dollar_volume <= prev_market_cap:
                return None
            
            # Get daily bar data for CURRENT day (D)
            curr_bar = self.client.get_daily_bar(ticker, date)
            
            if not curr_bar or not curr_bar.get('close') or not curr_bar.get('volume') or not curr_bar.get('open'):
                return None
            
            curr_close = curr_bar['close']
            curr_volume = curr_bar['volume']
            curr_open = curr_bar['open']
            curr_dollar_volume = curr_volume * curr_close
            
            # Check if current day volume is LOWER than previous day (cooling off)
            if curr_volume >= prev_volume:
                return None
            
            # Calculate day-over-day price change % (compare D close to D-1 close)
            price_change_pct = abs((curr_close - prev_close) / prev_close) * 100
            
            # Check if price change is under 15%
            if price_change_pct >= 15.0:
                return None
            
            # Get MACD indicator for CURRENT day
            macd_data = self.client.get_macd(ticker, date)
            
            if not macd_data or macd_data.get('histogram') is None:
                return None  # Skip if MACD data unavailable
            
            # Check if MACD histogram is positive (green bars only)
            if macd_data['histogram'] <= 0:
                return None  # Skip stocks with negative/flat histogram
            
            # Calculate intraday change for reporting
            intraday_change_pct = abs((curr_close - curr_open) / curr_open) * 100
            
            # Calculate ratios for previous day (the spike day)
            ratio_numeric = prev_dollar_volume / prev_market_cap
            ratio_formatted = f"{ratio_numeric:.2f}x"
            
            return {
                'ticker': ticker,
                'company_name': curr_bar.get('ticker', ticker),
                'market_cap': prev_market_cap,  # Use historical market cap from D-1
                'shares_outstanding': shares_outstanding,
                # Previous day data (spike day)
                'prev_date': previous_date,
                'prev_closing_price': prev_close,
                'prev_volume': prev_volume,
                'prev_dollar_volume': prev_dollar_volume,
                'prev_ratio': ratio_formatted,
                'prev_ratio_numeric': ratio_numeric,
                # Current day data (cooldown day)
                'curr_date': date,
                'curr_closing_price': curr_close,
                'curr_volume': curr_volume,
                'curr_dollar_volume': curr_dollar_volume,
                'volume_drop_pct': ((prev_volume - curr_volume) / prev_volume) * 100,
                'price_change_pct': price_change_pct,  # Day-over-day (used for filtering)
                'intraday_change_pct': intraday_change_pct,  # Intraday (for reference)
                'price_change': curr_close - prev_close,
                # MACD indicator data
                'macd_histogram': macd_data['histogram'],
                'macd_line': macd_data['macd'],
                'macd_signal': macd_data['signal']
            }
            
        except Exception as e:
            # Silently skip errors for individual tickers
            return None
    
    def scan(self, date, previous_date, tickers, max_workers=20):
        """
        Scan for stocks meeting criteria on given date using multi-threading.
        
        Criteria:
        1. Previous day (date-1): Volume × Close Price > Market Cap (high volume spike)
        2. Current day (date):
           - Volume < Previous day volume (cooling off)
           - Daily change % < 15% (price stability)
        
        Args:
            date: Current date string in YYYY-MM-DD format
            previous_date: Previous trading day string in YYYY-MM-DD format
            tickers: List of ticker symbols to scan
            max_workers: Number of concurrent threads (default: 20)
        
        Returns:
            List of stocks with analysis data, sorted by previous day ratio (highest first)
        """
        print(f"\n📊 Scanning {len(tickers)} tickers...")
        print(f"💰 Market cap range: ${self.min_mcap:,.0f} - ${self.max_mcap:,.0f}")
        print(f"📅 Previous day (spike): {previous_date}")
        print(f"📅 Current day (cooldown): {date}")
        print(f"⚡ Using {max_workers} concurrent threads for faster processing")
        print(f"\n🔍 Criteria:")
        print(f"   1. {previous_date}: Volume × Price > Market Cap")
        print(f"   2. {date}: Volume < {previous_date} volume")
        print(f"   3. {date}: Price change from {previous_date} < 15%")
        print(f"   4. {date}: MACD histogram > 0 (green bars only)")
        
        results = []
        processed = 0
        total = len(tickers)
        
        # Use ThreadPoolExecutor for concurrent processing
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_ticker = {
                executor.submit(self._process_ticker, ticker, date, previous_date): ticker 
                for ticker in tickers
            }
            
            # Process completed tasks as they finish
            for future in as_completed(future_to_ticker):
                processed += 1
                
                # Get result
                result = future.result()
                if result:
                    with self.results_lock:
                        results.append(result)
                
                # Show progress every 100 tickers
                if processed % 100 == 0 or processed == total:
                    print(f"⏳ Progress: {processed}/{total} tickers processed, {len(results)} stocks found")
        
        # Sort by previous day ratio (highest first)
        results.sort(key=lambda x: x['prev_ratio_numeric'], reverse=True)
        
        print(f"\n✅ Scan complete: {len(results)} stocks found meeting all criteria")
        
        return results
    
    def format_results(self, results, scan_date):
        """
        Format scan results for API response.
        
        Args:
            results: List of stock analysis data
            scan_date: Date that was scanned
        
        Returns:
            Formatted response dictionary
        """
        return {
            'scan_date': scan_date,
            'criteria': {
                'min_market_cap': self.min_mcap,
                'max_market_cap': self.max_mcap,
                'filter': 'Volume × Close Price > Market Cap'
            },
            'stocks': results,
            'total_stocks': len(results)
        }
