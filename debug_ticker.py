"""
Debug script to check why a specific ticker doesn't appear in results
"""
from services.polygon_client import PolygonClient
from utils.date_utils import get_last_trading_day
from datetime import datetime, timedelta
from config import Config

def debug_ticker(ticker, date):
    """
    Debug why a ticker doesn't appear in scan results.
    
    Args:
        ticker: Stock ticker to debug
        date: Scan date (current day)
    """
    print("\n" + "="*80)
    print(f"🔍 DEBUGGING TICKER: {ticker}")
    print("="*80)
    
    # Initialize client
    client = PolygonClient()
    
    # Calculate previous date
    scan_date_obj = datetime.strptime(date, '%Y-%m-%d')
    previous_date = get_last_trading_day(scan_date_obj - timedelta(days=1))
    
    print(f"\n📅 Dates:")
    print(f"   Previous trading day (D-1): {previous_date}")
    print(f"   Scan date (D): {date}")
    
    # Get shares outstanding
    print(f"\n💰 Shares Outstanding Check:")
    shares_outstanding = client.get_shares_outstanding(ticker)
    if shares_outstanding:
        print(f"   Shares Outstanding: {shares_outstanding:,.0f}")
    else:
        print(f"   ❌ FAIL: Could not fetch shares outstanding")
        return
    
    # Get current market cap for reference
    current_market_cap = client.get_ticker_market_cap(ticker)
    if current_market_cap:
        print(f"   Current Market Cap (today): ${current_market_cap:,.0f}")
    
    # Get previous day data
    print(f"\n📊 Previous Day ({previous_date}) Data:")
    prev_bar = client.get_daily_bar(ticker, previous_date)
    if prev_bar:
        prev_close = prev_bar.get('close')
        prev_volume = prev_bar.get('volume')
        prev_open = prev_bar.get('open')
        
        print(f"   Open: ${prev_open:.2f}")
        print(f"   Close: ${prev_close:.2f}")
        print(f"   Volume: {prev_volume:,}")
        
        # Check if candle was positive (buying pressure)
        print(f"\n   📊 Candle Check (Histogram):")
        candle_change = prev_close - prev_open
        candle_pct = (candle_change / prev_open) * 100
        if prev_close > prev_open:
            print(f"   Candle: Green/Positive ({candle_pct:+.2f}%)")
            print(f"   ✅ PASS: Close > Open (buying pressure)")
        else:
            print(f"   Candle: Red/Negative ({candle_pct:+.2f}%)")
            print(f"   ❌ FAIL: Close <= Open (selling pressure)")
        
        # Calculate HISTORICAL market cap
        historical_market_cap = shares_outstanding * prev_close
        print(f"\n   📈 Historical Market Cap (D-1): ${historical_market_cap:,.0f}")
        print(f"   Min required: ${Config.MIN_MARKET_CAP:,.0f}")
        print(f"   Max allowed: ${Config.MAX_MARKET_CAP:,.0f}")
        
        if historical_market_cap < Config.MIN_MARKET_CAP:
            print(f"   ❌ FAIL: Historical market cap too low")
        elif historical_market_cap > Config.MAX_MARKET_CAP:
            print(f"   ❌ FAIL: Historical market cap too high")
        else:
            print(f"   ✅ PASS: Historical market cap in range")
        
        prev_dollar_volume = prev_volume * prev_close
        print(f"\n   Dollar Volume: ${prev_dollar_volume:,.0f}")
        
        if prev_dollar_volume > historical_market_cap:
            ratio = prev_dollar_volume / historical_market_cap
            print(f"   Ratio: {ratio:.2f}x")
            print(f"   ✅ PASS: Volume × Price > Historical Market Cap")
        else:
            ratio = prev_dollar_volume / historical_market_cap
            print(f"   Ratio: {ratio:.2f}x")
            print(f"   ❌ FAIL: Volume × Price NOT > Historical Market Cap")
            print(f"   Need: ${historical_market_cap:,.0f}, Got: ${prev_dollar_volume:,.0f}")
    else:
        print(f"   ❌ FAIL: Could not fetch bar data for {previous_date}")
        return
    
    # Get current day data
    print(f"\n📊 Current Day ({date}) Data:")
    curr_bar = client.get_daily_bar(ticker, date)
    if curr_bar:
        curr_close = curr_bar.get('close')
        curr_volume = curr_bar.get('volume')
        curr_open = curr_bar.get('open')
        
        print(f"   Open: ${curr_open:.2f}")
        print(f"   Close: ${curr_close:.2f}")
        print(f"   Volume: {curr_volume:,}")
        
        curr_dollar_volume = curr_volume * curr_close
        print(f"   Dollar Volume: ${curr_dollar_volume:,.0f}")
        
        # Check volume drop
        print(f"\n📉 Volume Comparison:")
        print(f"   Previous volume: {prev_volume:,}")
        print(f"   Current volume: {curr_volume:,}")
        
        if curr_volume < prev_volume:
            volume_drop_pct = ((prev_volume - curr_volume) / prev_volume) * 100
            print(f"   Volume drop: {volume_drop_pct:.2f}%")
            print(f"   ✅ PASS: Current volume < Previous volume")
        else:
            volume_increase_pct = ((curr_volume - prev_volume) / prev_volume) * 100
            print(f"   Volume increase: {volume_increase_pct:.2f}%")
            print(f"   ❌ FAIL: Current volume NOT < Previous volume")
        
        # Check day-over-day price change
        print(f"\n📈 Price Change Check (D-1 to D):")
        price_change = curr_close - prev_close
        price_change_pct = abs(price_change / prev_close) * 100
        print(f"   Previous close: ${prev_close:.2f}")
        print(f"   Current close: ${curr_close:.2f}")
        print(f"   Price change: ${price_change:.2f} ({price_change / prev_close * 100:+.2f}%)")
        print(f"   Absolute change: {price_change_pct:.2f}%")
        print(f"   Max allowed: 15.0%")
        
        if price_change_pct < 15.0:
            print(f"   ✅ PASS: Price change < 15%")
        else:
            print(f"   ❌ FAIL: Price change >= 15%")
        
        # Also show intraday change for reference
        intraday_change_pct = abs((curr_close - curr_open) / curr_open) * 100
        print(f"\n📊 Intraday Change (for reference):")
        print(f"   Open to Close: {intraday_change_pct:.2f}%")
        
    else:
        print(f"   ❌ FAIL: Could not fetch bar data for {date}")
        return
    
    print("\n" + "="*80)
    print("🎯 FINAL VERDICT:")
    print("="*80)
    
    # Check all criteria
    all_pass = True
    
    if not shares_outstanding:
        print("❌ Could not get shares outstanding")
        all_pass = False
    
    if not (Config.MIN_MARKET_CAP <= historical_market_cap <= Config.MAX_MARKET_CAP):
        print(f"❌ Historical market cap (D-1) out of range: ${historical_market_cap:,.0f}")
        all_pass = False
    
    if prev_close <= prev_open:
        print(f"❌ Previous day candle NOT positive (close <= open)")
        all_pass = False
    
    if prev_dollar_volume <= historical_market_cap:
        print("❌ Previous day volume × price NOT > historical market cap")
        all_pass = False
    
    if curr_volume >= prev_volume:
        print("❌ Current day volume NOT < previous day volume")
        all_pass = False
    
    if curr_bar:
        price_change_pct = abs((curr_bar['close'] - prev_bar['close']) / prev_bar['close']) * 100
        if price_change_pct >= 15.0:
            print(f"❌ Price change from D-1 to D >= 15% ({price_change_pct:.2f}%)")
            all_pass = False
    
    if all_pass:
        print("✅ ALL CRITERIA PASSED - Should appear in results!")
    else:
        print("❌ Did not meet all criteria")
    
    print("="*80 + "\n")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 3:
        print("\nUsage: python debug_ticker.py TICKER DATE")
        print("Example: python debug_ticker.py AIMD 2026-01-29")
        sys.exit(1)
    
    ticker = sys.argv[1].upper()
    date = sys.argv[2]
    
    debug_ticker(ticker, date)
