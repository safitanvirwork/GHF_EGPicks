"""
Date utilities for calculating trading days
"""
from datetime import datetime, timedelta
import exchange_calendars as xcals


def get_last_trading_day(reference_date=None):
    """
    Get the last trading day on or before the given date.
    
    Args:
        reference_date: Date string (YYYY-MM-DD) or datetime object.
                       If None, uses current date.
    
    Returns:
        Date string in YYYY-MM-DD format
    """
    # Get XNYS calendar (NYSE - represents US market trading days)
    xnys = xcals.get_calendar('XNYS')
    
    # Parse reference date and normalize to midnight
    if reference_date is None:
        ref_dt = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    elif isinstance(reference_date, str):
        ref_dt = datetime.strptime(reference_date, '%Y-%m-%d')
    else:
        ref_dt = reference_date.replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Get the previous trading day (or the same day if it's a trading day)
    # Look back up to 10 days to find a trading day
    for i in range(10):
        check_date = ref_dt - timedelta(days=i)
        # Ensure time is normalized to midnight
        check_date = check_date.replace(hour=0, minute=0, second=0, microsecond=0)
        if xnys.is_session(check_date):
            return check_date.strftime('%Y-%m-%d')
    
    raise ValueError(f"No trading days found before {ref_dt.strftime('%Y-%m-%d')}")



def validate_date(date_str):
    """
    Validate date string format.
    
    Args:
        date_str: Date string to validate
    
    Returns:
        True if valid, raises ValueError if not
    """
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        raise ValueError(
            f"Invalid date format: '{date_str}'. "
            "Expected format: YYYY-MM-DD (e.g., 2026-01-31)"
        )


def format_date(date_obj):
    """
    Format datetime object to YYYY-MM-DD string.
    
    Args:
        date_obj: datetime object
    
    Returns:
        Date string in YYYY-MM-DD format
    """
    return date_obj.strftime('%Y-%m-%d')

