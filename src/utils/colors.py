"""
Color Utilities
===============
Color schemes and sentiment/trend coloring for the dashboard.
"""

from rich.style import Style
from rich.color import Color
from typing import Union


class ColorScheme:
    """Dashboard color scheme definitions."""
    
    # Neon/Cyberpunk theme (default)
    NEON = {
        # Primary colors
        "primary": "#00ff88",       # Neon green
        "secondary": "#00d4ff",     # Cyan
        "accent": "#ff00ff",        # Magenta
        "warning": "#ffaa00",       # Orange
        "danger": "#ff3366",        # Red-pink
        
        # Background
        "bg_dark": "#0a0a0f",
        "bg_panel": "#12121a",
        "bg_highlight": "#1a1a2e",
        
        # Text
        "text": "#e0e0e0",
        "text_dim": "#666680",
        "text_bright": "#ffffff",
        
        # Sentiment
        "bullish": "#00ff88",
        "neutral": "#ffaa00",
        "bearish": "#ff3366",
        
        # Galaxy Score gradient
        "galaxy_low": "#ff3366",
        "galaxy_mid": "#ffaa00",
        "galaxy_high": "#00ff88",
        
        # Social network colors
        "twitter": "#1da1f2",
        "youtube": "#ff0000",
        "reddit": "#ff4500",
        "tiktok": "#69c9d0",
        "instagram": "#e1306c",
    }
    
    # Dark mode (more subtle)
    DARK = {
        "primary": "#4ade80",
        "secondary": "#22d3ee",
        "accent": "#a78bfa",
        "warning": "#fbbf24",
        "danger": "#f87171",
        
        "bg_dark": "#0f0f0f",
        "bg_panel": "#1a1a1a",
        "bg_highlight": "#262626",
        
        "text": "#d4d4d4",
        "text_dim": "#737373",
        "text_bright": "#ffffff",
        
        "bullish": "#4ade80",
        "neutral": "#fbbf24",
        "bearish": "#f87171",
        
        "galaxy_low": "#f87171",
        "galaxy_mid": "#fbbf24",
        "galaxy_high": "#4ade80",
        
        "twitter": "#1da1f2",
        "youtube": "#ff0000",
        "reddit": "#ff4500",
        "tiktok": "#69c9d0",
        "instagram": "#e1306c",
    }
    
    @classmethod
    def get_scheme(cls, name: str = "neon") -> dict:
        """Get a color scheme by name."""
        schemes = {
            "neon": cls.NEON,
            "dark": cls.DARK,
        }
        return schemes.get(name.lower(), cls.NEON)


def get_sentiment_color(sentiment: Union[int, float], scheme: str = "neon") -> str:
    """
    Get color for a sentiment value.
    
    Args:
        sentiment: Sentiment score (0-100 or 1-5)
        scheme: Color scheme name
    
    Returns:
        Hex color code
    """
    colors = ColorScheme.get_scheme(scheme)
    
    # Normalize to 0-100 if needed
    if sentiment is not None and sentiment <= 5:
        sentiment = sentiment * 20
    
    if sentiment is None:
        return colors["text_dim"]
    elif sentiment >= 70:
        return colors["bullish"]
    elif sentiment >= 40:
        return colors["neutral"]
    else:
        return colors["bearish"]


def get_trend_color(current: float, previous: float, scheme: str = "neon") -> str:
    """
    Get color for a trend (positive/negative change).
    
    Args:
        current: Current value
        previous: Previous value
        scheme: Color scheme name
    
    Returns:
        Hex color code
    """
    colors = ColorScheme.get_scheme(scheme)
    
    if current is None or previous is None:
        return colors["text_dim"]
    
    change = current - previous
    
    if change > 0:
        return colors["bullish"]
    elif change < 0:
        return colors["bearish"]
    else:
        return colors["text_dim"]


def get_galaxy_score_color(score: float, scheme: str = "neon") -> str:
    """
    Get color for Galaxy Score (0-100).
    
    Creates a gradient from red (low) through yellow to green (high).
    """
    colors = ColorScheme.get_scheme(scheme)
    
    if score is None:
        return colors["text_dim"]
    elif score >= 70:
        return colors["galaxy_high"]
    elif score >= 40:
        return colors["galaxy_mid"]
    else:
        return colors["galaxy_low"]


def get_percent_change_color(change: float, scheme: str = "neon") -> str:
    """Get color for percentage change."""
    colors = ColorScheme.get_scheme(scheme)
    
    if change is None:
        return colors["text_dim"]
    elif change > 0:
        return colors["bullish"]
    elif change < 0:
        return colors["bearish"]
    else:
        return colors["text_dim"]


def get_network_color(network: str, scheme: str = "neon") -> str:
    """Get color for a social network."""
    colors = ColorScheme.get_scheme(scheme)
    network_key = network.lower().replace("x", "twitter")
    return colors.get(network_key, colors["text"])


def get_network_icon(network: str) -> str:
    """Get emoji icon for a social network."""
    icons = {
        "twitter": "🐦",
        "x": "🐦",
        "youtube": "📺",
        "reddit": "🔶",
        "tiktok": "🎵",
        "instagram": "📷",
    }
    return icons.get(network.lower(), "💬")


def get_sentiment_icon(sentiment: float) -> str:
    """Get emoji icon for sentiment level."""
    if sentiment is None:
        return "⚪"
    
    # Normalize to 0-100
    if sentiment <= 5:
        sentiment = sentiment * 20
    
    if sentiment >= 70:
        return "🟢"
    elif sentiment >= 40:
        return "🟡"
    else:
        return "🔴"
