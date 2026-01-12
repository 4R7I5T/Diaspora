"""
Sparkline Generator
===================
ASCII sparkline charts for terminal display.
"""

from typing import List, Union, Optional


# Unicode block characters for sparklines (8 levels)
BLOCKS = " ▁▂▃▄▅▆█"


def generate_sparkline(
    values: List[Union[int, float]],
    width: Optional[int] = None,
    min_val: Optional[float] = None,
    max_val: Optional[float] = None,
) -> str:
    """
    Generate an ASCII sparkline from a list of values.
    
    Args:
        values: List of numeric values
        width: Target width (will resample if needed)
        min_val: Minimum value for scaling (auto if None)
        max_val: Maximum value for scaling (auto if None)
    
    Returns:
        String of Unicode block characters representing the data
    
    Example:
        >>> generate_sparkline([1, 2, 3, 4, 5, 4, 3, 2, 1])
        '▁▂▄▆█▆▄▂▁'
    """
    if not values or all(v is None for v in values):
        return ""
    
    # Filter out None values and convert to float
    clean_values = [float(v) for v in values if v is not None]
    
    if not clean_values:
        return ""
    
    # Resample to target width if needed
    if width and len(clean_values) > width:
        clean_values = _resample(clean_values, width)
    elif width and len(clean_values) < width:
        # Pad with last value
        clean_values = clean_values + [clean_values[-1]] * (width - len(clean_values))
    
    # Calculate range
    if min_val is None:
        min_val = min(clean_values)
    if max_val is None:
        max_val = max(clean_values)
    
    # Handle flat line case
    value_range = max_val - min_val
    if value_range == 0:
        return BLOCKS[4] * len(clean_values)  # Middle height for flat
    
    # Generate sparkline
    result = []
    for v in clean_values:
        # Normalize to 0-7 range
        normalized = (v - min_val) / value_range
        index = int(normalized * 7)
        index = max(0, min(7, index))  # Clamp to valid range
        result.append(BLOCKS[index + 1])  # +1 to skip space character
    
    return "".join(result)


def _resample(values: List[float], target_length: int) -> List[float]:
    """Resample a list to a target length using simple averaging."""
    if target_length >= len(values):
        return values
    
    result = []
    chunk_size = len(values) / target_length
    
    for i in range(target_length):
        start = int(i * chunk_size)
        end = int((i + 1) * chunk_size)
        chunk = values[start:end]
        if chunk:
            result.append(sum(chunk) / len(chunk))
    
    return result


def generate_bar(
    value: float,
    max_value: float = 100,
    width: int = 10,
    filled_char: str = "█",
    empty_char: str = "░",
) -> str:
    """
    Generate a horizontal bar for a single value.
    
    Args:
        value: Current value
        max_value: Maximum possible value
        width: Bar width in characters
        filled_char: Character for filled portion
        empty_char: Character for empty portion
    
    Returns:
        Bar string (e.g., "████░░░░░░")
    """
    if value is None or max_value <= 0:
        return empty_char * width
    
    ratio = min(1.0, max(0.0, value / max_value))
    filled = int(ratio * width)
    empty = width - filled
    
    return filled_char * filled + empty_char * empty


def generate_mini_chart(
    values: List[Union[int, float]],
    positive_char: str = "▲",
    negative_char: str = "▼",
    neutral_char: str = "─",
) -> str:
    """
    Generate a mini trend chart showing direction changes.
    
    Args:
        values: List of values (shows if each is higher/lower than previous)
        positive_char: Char for increase
        negative_char: Char for decrease
        neutral_char: Char for no change
    
    Returns:
        String of direction indicators
    """
    if not values or len(values) < 2:
        return ""
    
    result = []
    for i in range(1, len(values)):
        if values[i] is None or values[i - 1] is None:
            result.append(neutral_char)
        elif values[i] > values[i - 1]:
            result.append(positive_char)
        elif values[i] < values[i - 1]:
            result.append(negative_char)
        else:
            result.append(neutral_char)
    
    return "".join(result)
