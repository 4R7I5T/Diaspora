"""
Header Panel
============
Dashboard header with title, time, and status indicators.
"""

from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich.console import Group
from datetime import datetime
from typing import Dict, Any, Optional

from ...utils.colors import ColorScheme


class HeaderPanel:
    """
    Renders the dashboard header showing:
    - Title and branding
    - Last update time
    - API status
    - Quick stats
    """
    
    def __init__(self, scheme: str = "neon"):
        self.scheme = scheme
        self.colors = ColorScheme.get_scheme(scheme)
    
    def render(
        self,
        last_update: Optional[datetime] = None,
        api_status: str = "connected",
        request_count: int = 0,
        cache_hits: int = 0,
        total_coins: int = 0,
        total_topics: int = 0,
    ) -> Panel:
        """
        Render the header panel.
        
        Args:
            last_update: Last data refresh time
            api_status: API connection status
            request_count: Number of API requests made
            cache_hits: Number of cache hits
            total_coins: Total coins loaded
            total_topics: Total topics loaded
        
        Returns:
            Rich Panel with header content
        """
        # Build header content
        table = Table.grid(expand=True)
        table.add_column("left", justify="left", ratio=1)
        table.add_column("center", justify="center", ratio=2)
        table.add_column("right", justify="right", ratio=1)
        
        # Left side - branding
        left = Text()
        left.append("🌙 ", style=self.colors["accent"])
        left.append("DIASPORA", style=f"bold {self.colors['primary']}")
        
        # Center - subtitle
        center = Text()
        center.append("LunarCrush Social Intelligence Dashboard", 
                     style=self.colors["text_dim"])
        
        # Right side - status
        right = Text()
        
        # API status indicator
        if api_status == "connected":
            right.append("● ", style=self.colors["bullish"])
        elif api_status == "error":
            right.append("● ", style=self.colors["bearish"])
        else:
            right.append("● ", style=self.colors["neutral"])
        
        # Last update time
        if last_update:
            time_str = last_update.strftime("%H:%M:%S")
            right.append(f"[Last: {time_str}]", style=self.colors["text_dim"])
        
        table.add_row(left, center, right)
        
        # Stats row
        stats = Text()
        stats.append("  📊 ", style=self.colors["text_dim"])
        stats.append(f"{total_coins}", style=self.colors["primary"])
        stats.append(" coins │ ", style=self.colors["text_dim"])
        stats.append(f"{total_topics}", style=self.colors["secondary"])
        stats.append(" topics │ ", style=self.colors["text_dim"])
        stats.append(f"{request_count}", style=self.colors["text"])
        stats.append(" reqs │ ", style=self.colors["text_dim"])
        
        cache_rate = cache_hits / (request_count + cache_hits) * 100 if (request_count + cache_hits) > 0 else 0
        stats.append(f"{cache_rate:.0f}%", style=self.colors["bullish"])
        stats.append(" cache", style=self.colors["text_dim"])
        
        return Panel(
            Group(table, stats),
            border_style=self.colors["primary"],
            padding=(0, 1),
        )
    
    def render_minimal(self, last_update: Optional[datetime] = None) -> Text:
        """Render a minimal single-line header."""
        header = Text()
        header.append("🌙 DIASPORA", style=f"bold {self.colors['primary']}")
        header.append(" │ ", style=self.colors["text_dim"])
        
        if last_update:
            time_str = last_update.strftime("%H:%M:%S")
            header.append(f"Updated: {time_str}", style=self.colors["text_dim"])
        
        return header
