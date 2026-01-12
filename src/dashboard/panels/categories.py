"""
Categories Panel
================
Display social categories overview.
"""

from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from typing import List, Dict, Any

from ...utils.formatting import format_large_number, format_percent
from ...utils.colors import ColorScheme, get_percent_change_color


# Category emoji icons
CATEGORY_ICONS = {
    "cryptocurrencies": "🪙",
    "ai": "🤖",
    "technology": "💻",
    "gaming": "🎮",
    "musicians": "🎵",
    "celebrities": "⭐",
    "sports": "⚽",
    "fashion brands": "👗",
    "automotive": "🚗",
    "travel": "✈️",
    "countries": "🌍",
    "social networks": "💬",
    "food": "🍔",
    "finance": "💰",
    "entertainment": "🎬",
}


class CategoriesPanel:
    """
    Renders the Categories overview panel showing:
    - Category rank
    - Category name with icon
    - Social dominance %
    - Contributors
    - Trend indicator
    """
    
    def __init__(self, scheme: str = "neon"):
        self.scheme = scheme
        self.colors = ColorScheme.get_scheme(scheme)
        self.scroll_offset = 0
        self.visible_rows = 8
    
    def render(
        self,
        categories: List[Dict[str, Any]],
        title: str = "CATEGORIES",
    ) -> Panel:
        """
        Render the categories table.
        
        Args:
            categories: List of category data from LunarCrush API
            title: Panel title
        
        Returns:
            Rich Panel containing the categories table
        """
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['warning']}",
            border_style=self.colors["text_dim"],
            expand=True,
            padding=(0, 1),
        )
        
        # Define columns
        table.add_column("#", justify="right", width=3)
        table.add_column("", width=2)  # Icon
        table.add_column("Category", width=16)
        table.add_column("Dom%", justify="right", width=6)
        table.add_column("Contributors", justify="right", width=10)
        table.add_column("Δ", justify="center", width=3)
        
        visible_categories = categories[self.scroll_offset:self.scroll_offset + self.visible_rows]
        
        for i, cat in enumerate(visible_categories):
            rank = cat.get("category_rank", i + 1)
            prev_rank = cat.get("category_rank_1h_previous", rank)
            
            # Get icon
            cat_name = cat.get("category", "").lower()
            icon = CATEGORY_ICONS.get(cat_name, "📊")
            
            # Category title
            title_text = cat.get("title", cat_name.title())[:16]
            
            # Social dominance
            dominance = cat.get("social_dominance", 0)
            dom_text = f"{dominance:.1f}%"
            
            # Contributors
            contributors = format_large_number(cat.get("num_contributors", 0))
            
            # Rank change
            if rank < prev_rank:
                change = Text("▲", style=self.colors["bullish"])
            elif rank > prev_rank:
                change = Text("▼", style=self.colors["bearish"])
            else:
                change = Text("=", style=self.colors["text_dim"])
            
            # Highlight crypto and AI categories
            cat_style = ""
            if cat_name in ["cryptocurrencies", "ai"]:
                cat_style = f"bold {self.colors['primary']}"
            
            table.add_row(
                str(rank),
                icon,
                Text(title_text, style=cat_style),
                dom_text,
                contributors,
                change,
            )
        
        return Panel(
            table,
            title=f"[bold {self.colors['warning']}]{title}[/]",
            border_style=self.colors["text_dim"],
            padding=(0, 1),
        )
    
    def scroll_up(self, amount: int = 1):
        """Scroll up."""
        self.scroll_offset = max(0, self.scroll_offset - amount)
    
    def scroll_down(self, amount: int = 1, max_items: int = 50):
        """Scroll down."""
        max_offset = max(0, max_items - self.visible_rows)
        self.scroll_offset = min(max_offset, self.scroll_offset + amount)
