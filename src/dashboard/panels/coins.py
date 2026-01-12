"""
Coins Panel
===========
Display top 100 cryptocurrencies with social metrics.
"""

from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.console import Group
from typing import List, Dict, Any, Optional

from ...utils.formatting import (
    format_currency,
    format_percent,
    format_large_number,
    format_rank_change,
)
from ...utils.colors import (
    get_sentiment_color,
    get_galaxy_score_color,
    get_percent_change_color,
    get_sentiment_icon,
    ColorScheme,
)
from ...utils.sparkline import generate_sparkline, generate_bar


class CoinsPanel:
    """
    Renders the Top 100 Coins panel showing:
    - Rank, Symbol, Name
    - Price with 24h change
    - Galaxy Score with visual bar
    - AltRank with trend
    - Sentiment with icon
    - Social Volume and Dominance
    """
    
    def __init__(self, scheme: str = "neon"):
        self.scheme = scheme
        self.colors = ColorScheme.get_scheme(scheme)
        self.scroll_offset = 0
        self.visible_rows = 15
    
    def render(
        self,
        coins: List[Dict[str, Any]],
        time_series_data: Optional[Dict[str, List[float]]] = None,
        title: str = "TOP 100 COINS BY SOCIAL METRICS",
    ) -> Panel:
        """
        Render the coins table as a Rich Panel.

        Args:
            coins: List of coin data from LunarCrush API
            time_series_data: Optional dict of symbol -> price history for sparklines
            title: Panel title

        Returns:
            Rich Panel containing the coins table
        """
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['primary']}",
            border_style=self.colors["text_dim"],
            expand=True,
            padding=(0, 1),
            box=None,
        )

        # Define columns - optimized for space utilization
        table.add_column("#", justify="right", style=self.colors["text_dim"], width=3)
        table.add_column("", width=2)  # Sentiment icon
        table.add_column("Symbol", style="bold", width=6)
        table.add_column("Price", justify="right", width=11)
        table.add_column("24h", justify="right", width=8)
        table.add_column("7d", justify="right", width=8)
        table.add_column("Galaxy", justify="left", width=10)
        table.add_column("ALT", justify="right", width=5)
        table.add_column("SocVol", justify="right", width=8)
        table.add_column("Dominance", justify="left", width=10)

        # Get visible coins based on scroll
        visible_coins = coins[self.scroll_offset:self.scroll_offset + self.visible_rows]

        # Calculate max social volume for bar scaling
        max_soc_vol = max((c.get("social_volume_24h", 0) or 0 for c in coins), default=1)

        for i, coin in enumerate(visible_coins):
            row_index = self.scroll_offset + i + 1

            # Format values
            symbol = coin.get("symbol", "???")
            price = format_currency(coin.get("price"))

            # 24h and 7d change with color
            change_24h = coin.get("percent_change_24h", 0) or 0
            change_7d = coin.get("percent_change_7d", 0) or 0
            change_24h_color = get_percent_change_color(change_24h, self.scheme)
            change_7d_color = get_percent_change_color(change_7d, self.scheme)
            change_24h_text = Text(format_percent(change_24h), style=change_24h_color)
            change_7d_text = Text(format_percent(change_7d), style=change_7d_color)

            # Galaxy Score with color and bar
            galaxy_score = coin.get("galaxy_score", 0) or 0
            gs_color = get_galaxy_score_color(galaxy_score, self.scheme)
            gs_bar = generate_bar(galaxy_score, 100, 5)
            gs_text = Text(f"{gs_bar}{galaxy_score:.0f}", style=gs_color)

            # AltRank with trend indicator
            alt_rank = coin.get("alt_rank", 0) or 0
            alt_prev = coin.get("alt_rank_previous", alt_rank) or alt_rank
            if alt_rank < alt_prev:
                alt_text = Text(f"▲{alt_rank}", style=self.colors["bullish"])
            elif alt_rank > alt_prev:
                alt_text = Text(f"▼{alt_rank}", style=self.colors["bearish"])
            else:
                alt_text = Text(f" {alt_rank}", style=self.colors["text"])

            # Sentiment with icon
            sentiment = coin.get("sentiment", 50) or 50
            sent_icon = get_sentiment_icon(sentiment)

            # Social Volume with bar
            soc_vol = coin.get("social_volume_24h", 0) or 0
            soc_pct = (soc_vol / max_soc_vol * 100) if max_soc_vol > 0 else 0
            soc_bar = generate_bar(soc_pct, 100, 4)

            # Social Dominance
            dominance = coin.get("social_dominance", 0) or 0
            dom_bar = generate_bar(dominance * 10, 100, 4)  # Scale up for visibility
            dom_text = Text(f"{dom_bar}{dominance:.2f}%", style=self.colors["accent"])

            table.add_row(
                str(row_index),
                sent_icon,
                Text(symbol, style=f"bold {self.colors['secondary']}"),
                price,
                change_24h_text,
                change_7d_text,
                gs_text,
                alt_text,
                Text(f"{soc_bar}{format_large_number(soc_vol)}", style=self.colors["primary"]),
                dom_text,
            )

        # Add scroll indicator if needed
        scroll_info = ""
        if len(coins) > self.visible_rows:
            scroll_info = f" [{self.scroll_offset + 1}-{min(self.scroll_offset + self.visible_rows, len(coins))}/{len(coins)}]"

        return Panel(
            table,
            title=f"[bold {self.colors['primary']}]{title}{scroll_info}[/]",
            subtitle="[dim]GSc=Galaxy ALT=AltRank Dom=Social Dominance[/]",
            border_style=self.colors["text_dim"],
            padding=(0, 1),
        )
    
    def scroll_up(self, amount: int = 1):
        """Scroll up in the coins list."""
        self.scroll_offset = max(0, self.scroll_offset - amount)
    
    def scroll_down(self, amount: int = 1, max_items: int = 100):
        """Scroll down in the coins list."""
        max_offset = max(0, max_items - self.visible_rows)
        self.scroll_offset = min(max_offset, self.scroll_offset + amount)
    
    def set_visible_rows(self, rows: int):
        """Set number of visible rows."""
        self.visible_rows = max(5, rows)


class CoinDetailPanel:
    """Detailed view of a single coin."""
    
    def __init__(self, scheme: str = "neon"):
        self.scheme = scheme
        self.colors = ColorScheme.get_scheme(scheme)
    
    def render(self, coin: Dict[str, Any], time_series: List[Dict] = None) -> Panel:
        """Render detailed coin view."""
        symbol = coin.get("symbol", "???")
        name = coin.get("name", "Unknown")
        
        # Build content
        lines = []
        
        # Header
        lines.append(Text(f"  {name} ({symbol})", style=f"bold {self.colors['primary']}"))
        lines.append(Text())
        
        # Price section
        price = format_currency(coin.get("price"))
        lines.append(Text(f"  Price: {price}", style="bold"))
        
        change_24h = coin.get("percent_change_24h", 0)
        change_7d = coin.get("percent_change_7d", 0)
        change_30d = coin.get("percent_change_30d", 0)
        
        changes_line = Text("  Changes: ")
        changes_line.append(format_percent(change_24h), style=get_percent_change_color(change_24h, self.scheme))
        changes_line.append(" (24h) | ")
        changes_line.append(format_percent(change_7d), style=get_percent_change_color(change_7d, self.scheme))
        changes_line.append(" (7d) | ")
        changes_line.append(format_percent(change_30d), style=get_percent_change_color(change_30d, self.scheme))
        changes_line.append(" (30d)")
        lines.append(changes_line)
        
        lines.append(Text())
        
        # Social metrics
        galaxy = coin.get("galaxy_score", 0)
        alt_rank = coin.get("alt_rank", 0)
        sentiment = coin.get("sentiment", 0)
        
        lines.append(Text(f"  Galaxy Score: ", style="dim").append(
            f"{galaxy:.0f}", style=get_galaxy_score_color(galaxy, self.scheme)
        ))
        lines.append(Text(f"  AltRank: {alt_rank}"))
        lines.append(Text(f"  Sentiment: {get_sentiment_icon(sentiment)} {sentiment}%"))
        
        lines.append(Text())
        
        # Market data
        market_cap = format_large_number(coin.get("market_cap", 0))
        volume = format_large_number(coin.get("volume_24h", 0))
        social_dom = coin.get("social_dominance", 0)
        
        lines.append(Text(f"  Market Cap: {market_cap}"))
        lines.append(Text(f"  24h Volume: {volume}"))
        lines.append(Text(f"  Social Dominance: {social_dom:.2f}%"))
        
        # Sparkline if we have time series
        if time_series:
            prices = [ts.get("close", 0) for ts in time_series]
            if prices:
                lines.append(Text())
                lines.append(Text("  7-Day Price Trend:", style="dim"))
                lines.append(Text(f"  {generate_sparkline(prices, width=40)}", 
                                 style=self.colors["secondary"]))
        
        return Panel(
            Group(*lines),
            title=f"[bold]{symbol}[/]",
            border_style=self.colors["primary"],
        )
