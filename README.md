# Stock Scanner

A command-line tool that scans US stocks to identify high-volume trading opportunities using Polygon.io data.

## Features

- 🔍 **Exchange-Based Scanning**: Fetches tickers from NYSE, NASDAQ, and NYSE American
- 📊 **Market Cap Filter**: Scans stocks with market cap between $10M and $100M
- 💰 **Volume Analysis**: Identifies stocks where `Volume × Close Price > Market Cap`
- 📅 **Interactive Date Selection**: Prompts for date or defaults to last trading day
- 📈 **Ratio Calculation**: Shows how many times the dollar volume exceeds market cap
- 🎯 **Sorted Results**: Returns stocks ordered by highest ratio first
- 📁 **Excel Export**: Automatically saves results with duplicate prevention
- 🔄 **Append Mode**: New scans add to existing Excel file

## Prerequisites

- Python 3.8+
- Polygon.io API key ([Get one free here](https://polygon.io/))

## Installation

1. **Navigate to the project directory**:
   ```bash
   cd /Users/safitanvir/Workspace/fetchEGStock
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your Polygon API key:
   ```
   POLYGON_API_KEY=your_actual_api_key_here
   EXCEL_EXPORT_ENABLED=True
   EXCEL_FILENAME=scan_results.xlsx
   ```

## Usage

### Run the Scanner

```bash
python main.py
```

The app will:
1. Prompt you for a date (or press Enter to use last trading day)
2. Fetch all tickers from US exchanges (XNYS, XNAS, XASE)
3. Scan each ticker for market cap and volume data
4. Display results and export to Excel

### Example Session

```
============================================================
📊 STOCK SCANNER
============================================================
Market Cap Range: $10,000,000 - $100,000,000
============================================================

📅 Enter date (YYYY-MM-DD) or press Enter for last trading day: 
✅ Using last trading day: 2026-01-31

============================================================
🎯 Scanning for: 2026-01-31
============================================================

🔌 Connecting to Polygon.io...

🚀 Fetching tickers for XNYS...
📈 XNYS: 1000 tickers fetched, total so far 1000
📈 XNYS: 856 tickers fetched, total so far 1856

🚀 Fetching tickers for XNAS...
📈 XNAS: 1000 tickers fetched, total so far 2856
...

✅ Done! Total tickers fetched across exchanges: 5247

📊 Scanning 5247 tickers for 2026-01-31...
💰 Market cap range: $10,000,000 - $100,000,000
⏳ Progress: 50/5247 tickers processed, 2 stocks found
⏳ Progress: 100/5247 tickers processed, 5 stocks found
...

✅ Scan complete: 15 stocks found meeting criteria

============================================================
🎉 FOUND 15 STOCKS
============================================================

📈 Top 10 Stocks by Ratio:
------------------------------------------------------------
1. ABCD   | Ratio:    5.23x | MCap: $ 45,000,000 | Vol: $ 235,350,000
2. WXYZ   | Ratio:    3.15x | MCap: $ 22,500,000 | Vol: $  70,875,000
...

============================================================
💾 Exporting to Excel...
============================================================
File: /Users/safitanvir/Workspace/fetchEGStock/scan_results.xlsx
New records added: 15
Duplicates skipped: 0
Total records in file: 15

✅ Export complete!
   File: /Users/safitanvir/Workspace/fetchEGStock/scan_results.xlsx
   New records: 15
   Duplicates skipped: 0

============================================================
✅ SCAN COMPLETE
============================================================
```

## Configuration

Edit [`config.py`](file:///Users/safitanvir/Workspace/fetchEGStock/config.py) to customize:

### Market Cap Range
```python
MIN_MARKET_CAP = 10_000_000   # $10M
MAX_MARKET_CAP = 100_000_000  # $100M
```

### Exchanges to Scan
```python
EXCHANGES = ['XNYS', 'XNAS', 'XASE']  # NYSE, NASDAQ, NYSE American
```

### Rate Limiting
```python
REQUEST_DELAY = 0.1  # seconds between requests
```

### Excel Export Settings
```python
EXCEL_EXPORT_ENABLED = True
EXCEL_FILENAME = 'scan_results.xlsx'
```

Or use `.env` file:
```
EXCEL_EXPORT_ENABLED=True
EXCEL_FILENAME=scan_results.xlsx
```

## How It Works

1. **Prompt for Date**: Asks user for scan date or uses last trading day
2. **Fetch Tickers**: Retrieves all tickers from US exchanges (NYSE, NASDAQ, NYSE American)
3. **Get Market Cap**: Fetches market cap for each ticker individually
4. **Filter by Market Cap**: Keeps only stocks between $10M-$100M
5. **Analyze Volume**: Gets daily bar data for the specified date
6. **Calculate Ratio**: Computes `(Volume × Close Price) / Market Cap`
7. **Filter Results**: Returns only stocks where ratio > 1.0
8. **Sort & Display**: Orders by highest ratio and shows top 10
9. **Excel Export**: Saves all results with duplicate prevention

## Excel Export

Results are automatically saved to an Excel file with:

- **Formatted Headers**: Professional styling with colors
- **Duplicate Prevention**: Same ticker won't be added twice for same date
- **Timestamp**: Each record includes when it was added
- **Append Mode**: New scans add to existing data

### Excel Columns

| Column | Description |
|--------|-------------|
| Scan Date | Date the scan was performed |
| Ticker | Stock symbol |
| Company Name | Full company name |
| Market Cap | Market capitalization in USD |
| Closing Price | Close price on scan date |
| Volume | Trading volume |
| Dollar Volume | Volume × Close Price |
| Ratio | Formatted ratio (e.g., "2.50x") |
| Ratio Numeric | Numeric value for sorting |
| Added At | Timestamp when record was added |

## Project Structure

```
fetchEGStock/
├── main.py                   # CLI application entry point
├── config.py                 # Configuration settings
├── requirements.txt          # Python dependencies
├── .env                      # Your API keys (not in git)
├── .env.example             # Environment template
├── scan_results.xlsx        # Generated Excel file (gitignored)
├── services/
│   ├── polygon_client.py    # Polygon API wrapper
│   └── scanner.py           # Stock scanning logic
└── utils/
    ├── date_utils.py        # Trading day calculations
    └── excel_export.py      # Excel export functionality
```

## Troubleshooting

### "POLYGON_API_KEY not found"
- Make sure `.env` file exists (copy from `.env.example`)
- Check that your API key is correctly pasted in `.env`

### "Rate limit exceeded"
- Free tier has request limits
- Increase `REQUEST_DELAY` in `config.py`
- Consider upgrading your Polygon plan

### "No trading days found"
- Use a more recent date
- Press Enter to use last trading day automatically

### Excel File Permission Error
- Close the Excel file if it's open
- The file must be closed for the app to write to it

### Port 5000 Already in Use
- This is a CLI app, not a web server
- The old Flask app (app.py) can be ignored
- Just run `python main.py`

## Notes

- **Performance**: Scanning thousands of tickers takes time due to API rate limits. Be patient!
- **Free Tier Limits**: Polygon.io free tier has rate limits. The app includes delays between requests.
- **Trading Days Only**: The app automatically handles weekends and holidays.

## License

MIT
