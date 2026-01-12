"""
Formatting Utilities
====================
Number, currency, and time formatting for dashboard display.
"""

from datetime import datetime, timezone
from typing import Union


def format_number(value: Union[int, float], precision: int = 0) -> str:
    """Format a number with thousands separators."""
    if value is None:
        return "N/A"
    if precision > 0:
        return f"{value:,.{precision}f}"
    return f"{value:,.0f}"


def format_currency(value: Union[int, float], precision: int = 2, symbol: str = "$") -> str:
    """Format a value as currency."""
    if value is None:
        return "N/A"
    
    # Handle very small numbers (for low-cap coins)
    if abs(value) < 0.01 and value != 0:
        return f"{symbol}{value:.6f}"
    
    return f"{symbol}{value:,.{precision}f}"


def format_percent(value: Union[int, float], include_sign: bool = True) -> str:
    """Format a value as percentage."""
    if value is None:
        return "N/A"
    
    if include_sign and value > 0:
        return f"+{value:.2f}%"
    return f"{value:.2f}%"


def format_large_number(value: Union[int, float, str]) -> str:
    """
    Format large numbers with K/M/B/T suffixes.
    
    Examples:
        1234 -> "1.2K"
        1234567 -> "1.2M"
        1234567890 -> "1.2B"
    """
    if value is None:
        return "N/A"
    
    # Handle string values from API
    if isinstance(value, str):
        try:
            value = float(value.replace(",", ""))
        except (ValueError, AttributeError):
            return "N/A"
    
    abs_value = abs(value)
    sign = "-" if value < 0 else ""
    
    if abs_value >= 1_000_000_000_000:
        return f"{sign}{abs_value / 1_000_000_000_000:.1f}T"
    elif abs_value >= 1_000_000_000:
        return f"{sign}{abs_value / 1_000_000_000:.1f}B"
    elif abs_value >= 1_000_000:
        return f"{sign}{abs_value / 1_000_000:.1f}M"
    elif abs_value >= 1_000:
        return f"{sign}{abs_value / 1_000:.1f}K"
    else:
        return f"{sign}{abs_value:.0f}"


def format_time_ago(timestamp: Union[int, datetime]) -> str:
    """
    Format a timestamp as "X ago" string.
    
    Args:
        timestamp: Unix timestamp or datetime object
    
    Returns:
        Human-readable time difference (e.g., "5m ago", "2h ago")
    """
    if timestamp is None:
        return "N/A"
    
    if isinstance(timestamp, (int, float)):
        dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
    else:
        dt = timestamp
    
    now = datetime.now(timezone.utc)
    diff = now - dt
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return f"{int(seconds)}s ago"
    elif seconds < 3600:
        return f"{int(seconds / 60)}m ago"
    elif seconds < 86400:
        return f"{int(seconds / 3600)}h ago"
    elif seconds < 604800:
        return f"{int(seconds / 86400)}d ago"
    else:
        return f"{int(seconds / 604800)}w ago"


def format_rank_change(current: int, previous: int) -> str:
    """
    Format rank change with arrow indicator.
    
    Returns:
        "▲ N" for improvement, "▼ N" for decline, "=" for no change
    """
    if current is None or previous is None:
        return ""
    
    diff = previous - current  # Lower rank is better
    
    if diff > 0:
        return f"▲{diff}"
    elif diff < 0:
        return f"▼{abs(diff)}"
    else:
        return "="


def truncate_text(text: str, max_length: int = 50, suffix: str = "...") -> str:
    """Truncate text to max length with suffix."""
    if text is None:
        return ""
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix
