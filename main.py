"""
Stock Scanner - Command Line Application
Fetches US stocks and identifies high volume opportunities
"""
import sys
from config import Config
from services.polygon_client import PolygonClient
from services.scanner import StockScanner
from utils.date_utils import get_last_trading_day, validate_date
from utils.excel_export import ExcelExporter


def main():
    """Main application entry point"""
    
    # Validate configuration
    try:
        Config.validate()
    except ValueError as e:
        print(f"\n❌ Configuration Error: {e}")
        print("Please create a .env file and add your Polygon API key.")
        sys.exit(1)
    
    print("\n" + "="*60)
    print("📊 STOCK SCANNER")
    print("="*60)
    print(f"Market Cap Range: ${Config.MIN_MARKET_CAP:,.0f} - ${Config.MAX_MARKET_CAP:,.0f}")
    print("="*60 + "\n")
    
    # Ask for date
    date_input = input("📅 Enter date (YYYY-MM-DD) or press Enter for last trading day: ").strip()
    
    if date_input:
        try:
            validate_date(date_input)
            scan_date = date_input
            print(f"✅ Using date: {scan_date}")
        except ValueError as e:
            print(f"❌ {e}")
            sys.exit(1)
    else:
        try:
            scan_date = get_last_trading_day()
            print(f"✅ Using last trading day: {scan_date}")
        except Exception as e:
            print(f"❌ Error calculating last trading day: {e}")
            sys.exit(1)
    
    print("\n" + "="*60)
    print(f"🎯 Scanning for: {scan_date}")
    print("="*60)
    
    try:
        # Initialize Polygon client
        print("\n🔌 Connecting to Polygon.io...")
        client = PolygonClient()
        
        # Fetch all US stock tickers
        tickers = client.fetch_all_us_stocks()
        
        if not tickers:
            print("❌ No tickers fetched. Exiting.")
            sys.exit(1)
        
        # Initialize scanner
        scanner = StockScanner(client)
        
        # Calculate previous trading day
        from datetime import datetime, timedelta
        from utils.date_utils import get_last_trading_day as get_prev_trading_day
        
        print(f"\n📅 Calculating previous trading day...")
        scan_date_obj = datetime.strptime(scan_date, '%Y-%m-%d')
        previous_date = get_prev_trading_day(scan_date_obj - timedelta(days=1))
        print(f"   Previous trading day: {previous_date}")
        print(f"   Current scan day: {scan_date}")
        
        # Run scan with threading
        results = scanner.scan(scan_date, previous_date, tickers, max_workers=Config.MAX_WORKERS)
        
        # Display results
        if results:
            print("\n" + "="*60)
            print(f"🎉 FOUND {len(results)} STOCKS")
            print("="*60)
            
            # Show top 10
            print("\n📈 Top 10 Stocks by Previous Day Ratio:")
            print("-" * 90)
            print(f"{'#':<3} {'Ticker':<8} {'Prev Ratio':<12} {'Vol Drop':<12} {'Price Chg%':<12} {'MCap':<15}")
            print("-" * 90)
            
            for i, stock in enumerate(results[:10], 1):
                print(f"{i:<3} {stock['ticker']:<8} "
                      f"{stock['prev_ratio']:<12} "
                      f"{stock['volume_drop_pct']:>6.1f}%     "
                      f"{stock['price_change_pct']:>6.2f}%      "
                      f"${stock['market_cap']:>13,.0f}")
            
            if len(results) > 10:
                print(f"\n... and {len(results) - 10} more stocks")
            
            # Export to Excel
            if Config.EXCEL_EXPORT_ENABLED:
                print("\n" + "="*60)
                print("💾 Exporting to Excel...")
                print("="*60)
                
                exporter = ExcelExporter(Config.EXCEL_FILENAME)
                added, duplicates, filepath = exporter.export_results(results, scan_date)
                
                print(f"✅ Export complete!")
                print(f"   File: {filepath}")
                print(f"   New records: {added}")
                print(f"   Duplicates skipped: {duplicates}")
        else:
            print("\n❌ No stocks found meeting the criteria.")
        
        print("\n" + "="*60)
        print("✅ SCAN COMPLETE")
        print("="*60 + "\n")
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Scan interrupted by user.")
        sys.exit(0)
    
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
