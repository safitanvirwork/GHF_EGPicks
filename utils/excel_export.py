"""
Excel export utilities for saving scan results
"""
import os
from datetime import datetime
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from config import Config


class ExcelExporter:
    """Handle Excel export of stock scanner results"""
    
    def __init__(self, filename='scan_results.xlsx'):
        """
        Initialize Excel exporter.
        
        Args:
            filename: Name of Excel file (will be created in project root)
        """
        self.filename = filename
        self.filepath = os.path.join(os.getcwd(), filename)
    
    @staticmethod
    def _format_number(num):
        """
        Format number in human-readable format (M, B).
        
        Args:
            num: Number to format
        
        Returns:
            Formatted string like "10.5M" or "1.2B"
        """
        if num >= 1_000_000_000:
            return f"{num / 1_000_000_000:.1f}B"
        elif num >= 1_000_000:
            return f"{num / 1_000_000:.1f}M"
        else:
            return f"{num:,.0f}"
    
    def _create_new_workbook(self):
        """Create a new workbook with headers"""
        wb = Workbook()
        ws = wb.active
        ws.title = "Stock Scans"
        
        # Define headers - simplified to essential columns
        headers = [
            'Scan Date',
            'Ticker',
            'Market Cap',
            'Yesterday Volume',
            'Today Volume',
            'Ratio',
            'Price Change %'
        ]
        
        # Write headers with styling
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.alignment = Alignment(horizontal='center')
        
        # Set column widths
        ws.column_dimensions['A'].width = 12  # Scan Date
        ws.column_dimensions['B'].width = 10  # Ticker
        ws.column_dimensions['C'].width = 12  # Market Cap
        ws.column_dimensions['D'].width = 15  # Yesterday Volume
        ws.column_dimensions['E'].width = 15  # Today Volume
        ws.column_dimensions['F'].width = 10  # Ratio
        ws.column_dimensions['G'].width = 14  # Price Change %
        
        return wb
    
    def _get_existing_records(self, ws):
        """
        Get existing ticker-date combinations to avoid duplicates.
        
        Args:
            ws: Worksheet object
        
        Returns:
            Set of (ticker, date) tuples
        """
        existing = set()
        for row in ws.iter_rows(min_row=2, max_col=2, values_only=True):
            if row[0] and row[1]:  # scan_date and ticker
                existing.add((row[1].upper(), row[0]))  # (ticker, date)
        return existing
    
    def _update_headers(self, ws):
        """Update headers in existing worksheet to match current format"""
        expected_headers = [
            'Scan Date',
            'Ticker',
            'Market Cap',
            'Yesterday Volume',
            'Today Volume',
            'Ratio',
            'Price Change %'
        ]
        
        # Update header row
        for col, header in enumerate(expected_headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.alignment = Alignment(horizontal='center')
    
    def export_results(self, results, scan_date):
        """
        Export results to Excel, appending new data and avoiding duplicates.
        
        Args:
            results: List of stock dictionaries
            scan_date: Date of the scan
        
        Returns:
            Tuple of (total_added, total_duplicates, filepath)
        """
        # Create or load workbook
        if os.path.exists(self.filepath):
            wb = load_workbook(self.filepath)
            ws = wb.active
            # Update headers to match current format
            self._update_headers(ws)
            existing_records = self._get_existing_records(ws)
        else:
            wb = self._create_new_workbook()
            ws = wb.active
            existing_records = set()
        
        # Add results
        added_count = 0
        duplicate_count = 0
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        for result in results:
            ticker = result['ticker'].upper()
            
            # Check if this ticker-date combination already exists
            if (ticker, scan_date) in existing_records:
                duplicate_count += 1
                continue
            
            # Add new row with simplified data
            row_data = [
                scan_date,
                ticker,
                self._format_number(result['market_cap']),  # Market cap formatted
                self._format_number(result['prev_volume']),  # Yesterday volume
                self._format_number(result['curr_volume']),  # Today volume
                result['prev_ratio'],  # Ratio (already formatted like "5.24x")
                f"{result['price_change_pct']:.2f}%"  # Price change %
            ]
            
            ws.append(row_data)
            added_count += 1
            existing_records.add((ticker, scan_date))
        
        # Save workbook
        wb.save(self.filepath)
        
        print(f"\n{'='*60}")
        print(f"Excel Export Summary")
        print(f"{'='*60}")
        print(f"File: {self.filepath}")
        print(f"New records added: {added_count}")
        print(f"Duplicates skipped: {duplicate_count}")
        print(f"Total records in file: {ws.max_row - 1}")
        print(f"{'='*60}\n")
        
        return added_count, duplicate_count, self.filepath
    
    def get_summary(self):
        """
        Get summary statistics from the Excel file.
        
        Returns:
            Dictionary with summary statistics
        """
        if not os.path.exists(self.filepath):
            return {
                'exists': False,
                'total_records': 0
            }
        
        wb = load_workbook(self.filepath, read_only=True)
        ws = wb.active
        
        total_records = ws.max_row - 1  # Exclude header
        unique_tickers = set()
        scan_dates = set()
        
        for row in ws.iter_rows(min_row=2, max_col=2, values_only=True):
            if row[0] and row[1]:  # scan_date and ticker
                scan_dates.add(row[0])
                unique_tickers.add(row[1])
        
        wb.close()
        
        return {
            'exists': True,
            'filepath': self.filepath,
            'total_records': total_records,
            'unique_tickers': len(unique_tickers),
            'scan_dates': len(scan_dates)
        }
