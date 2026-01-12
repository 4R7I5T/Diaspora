"""
Watchlist Dashboard
===================
Custom watchlist and search management dashboard.
"""

import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.console import Group

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.api import LunarCrushClient, CoinsAPI, TopicsAPI, SearchesAPI
from src.utils.colors import ColorScheme, get_galaxy_score_color, get_sentiment_icon
from src.utils.formatting import format_currency, format_percent, format_large_number
from src.utils.sparkline import generate_bar
from src.dashboard.app import DiasporaDashboard


# Default watchlist coins
DEFAULT_WATCHLIST = [
    "BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "AVAX", "DOT", "LINK", "MATIC",
    "ATOM", "UNI", "LTC", "NEAR", "APT", "ARB", "OP", "INJ", "SUI", "SEI"
]


class WatchlistDashboard:
    """
    Custom watchlist dashboard.
    
    Features:
    - Track favorite coins
    - Quick sentiment overview
    - Custom alerts (visual)
    - Compare coins side by side
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self.console = Console()
        
        base = DiasporaDashboard(config_path)
        self.config = base.config
        self.client = base.client
        self.coins_api = base.coins_api
        self.searches_api = SearchesAPI(self.client)
        
        self.scheme = "neon"
        self.colors = ColorScheme.get_scheme(self.scheme)
        
        self.watchlist = DEFAULT_WATCHLIST.copy()
        self.data = {
            "all_coins": [],
            "watchlist_coins": [],
            "alerts": [],
        }
        
        self.last_update = None
        self.running = True
    
    def fetch_data(self):
        """Fetch watchlist data."""
        try:
            # Get all coins
            result = self.coins_api.get_list_v2(limit=500)
            all_coins = result.get("data", [])
            self.data["all_coins"] = all_coins
            
            # Filter to watchlist
            watchlist_coins = []
            for symbol in self.watchlist:
                for coin in all_coins:
                    if coin.get("symbol", "").upper() == symbol.upper():
                        watchlist_coins.append(coin)
                        break
            
            self.data["watchlist_coins"] = watchlist_coins
            
            # Generate alerts based on thresholds
            self.data["alerts"] = self._check_alerts(watchlist_coins)
            
            self.last_update = datetime.now()
            
        except Exception as e:
            self.console.print(f"[red]Error:[/] {e}")
    
    def _check_alerts(self, coins: List[Dict]) -> List[Dict]:
        """Check for alert conditions."""
        alerts = []
        
        for coin in coins:
            symbol = coin.get("symbol", "???")
            
            # Galaxy Score alert (high or low)
            galaxy = coin.get("galaxy_score", 50) or 50
            if galaxy >= 80:
                alerts.append({
                    "symbol": symbol,
                    "type": "galaxy_high",
                    "message": f"🟢 {symbol}: Galaxy Score {galaxy:.0f} (Very High!)",
                    "severity": "positive"
                })
            elif galaxy <= 30:
                alerts.append({
                    "symbol": symbol,
                    "type": "galaxy_low",
                    "message": f"🔴 {symbol}: Galaxy Score {galaxy:.0f} (Low)",
                    "severity": "warning"
                })
            
            # Price change alerts
            change_24h = coin.get("percent_change_24h", 0) or 0
            if change_24h >= 10:
                alerts.append({
                    "symbol": symbol,
                    "type": "pump",
                    "message": f"🚀 {symbol}: +{change_24h:.1f}% in 24h",
                    "severity": "positive"
                })
            elif change_24h <= -10:
                alerts.append({
                    "symbol": symbol,
                    "type": "dump",
                    "message": f"📉 {symbol}: {change_24h:.1f}% in 24h",
                    "severity": "negative"
                })
            
            # Sentiment alerts
            sentiment = coin.get("sentiment", 50) or 50
            if sentiment >= 90:
                alerts.append({
                    "symbol": symbol,
                    "type": "sentiment_ultra",
                    "message": f"🔥 {symbol}: Ultra bullish sentiment ({sentiment})",
                    "severity": "positive"
                })
        
        return alerts
    
    def render_watchlist(self) -> Panel:
        """Render main watchlist table with enhanced metrics."""
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['primary']}",
            expand=True,
            padding=(0, 1),
            box=None,
        )

        table.add_column("", width=2)
        table.add_column("Symbol", width=6)
        table.add_column("Price", justify="right", width=12)
        table.add_column("24h", justify="right", width=8)
        table.add_column("7d", justify="right", width=8)
        table.add_column("Galaxy", justify="left", width=11)
        table.add_column("ALT", justify="right", width=5)
        table.add_column("Sentiment", justify="left", width=10)
        table.add_column("SocVol", justify="right", width=8)

        term_height = self.console.size.height
        visible_rows = max(10, term_height - 6)

        for coin in self.data["watchlist_coins"][:visible_rows]:
            symbol = coin.get("symbol", "???")
            change_24h = coin.get("percent_change_24h", 0) or 0
            change_7d = coin.get("percent_change_7d", 0) or 0
            galaxy = coin.get("galaxy_score", 0) or 0
            sentiment = coin.get("sentiment", 50) or 50
            alt_rank = coin.get("alt_rank", 0) or 0

            # Color coding
            c24_style = self.colors["bullish"] if change_24h >= 0 else self.colors["bearish"]
            c7_style = self.colors["bullish"] if change_7d >= 0 else self.colors["bearish"]
            galaxy_style = get_galaxy_score_color(galaxy, self.scheme)

            # Visual bars
            galaxy_bar = generate_bar(galaxy, 100, 5)
            sent_bar = generate_bar(sentiment, 100, 4)
            sent_style = self.colors["bullish"] if sentiment >= 70 else (
                self.colors["neutral"] if sentiment >= 40 else self.colors["bearish"]
            )

            table.add_row(
                get_sentiment_icon(sentiment),
                Text(symbol, style=f"bold {self.colors['secondary']}"),
                format_currency(coin.get("price")),
                Text(format_percent(change_24h), style=c24_style),
                Text(format_percent(change_7d), style=c7_style),
                Text(f"{galaxy_bar}{galaxy:.0f}", style=galaxy_style),
                str(alt_rank) if alt_rank > 0 else "-",
                Text(f"{sent_bar}{sentiment:.0f}", style=sent_style),
                format_large_number(coin.get("social_volume_24h", 0)),
            )

        found = len(self.data['watchlist_coins'])
        total = len(self.watchlist)
        return Panel(
            table,
            title=f"[bold {self.colors['primary']}]⭐ MY WATCHLIST ({found}/{total})[/]",
            subtitle="[dim]Tracking social metrics[/]",
            border_style=self.colors["primary"],
        )
    
    def render_alerts(self) -> Panel:
        """Render alerts panel with categorized signals."""
        lines = []

        term_height = self.console.size.height
        panel_height = max(10, term_height - 12)
        visible_alerts = max(5, panel_height)

        alerts = self.data.get("alerts", [])

        # Group alerts by type
        galaxy_alerts = [a for a in alerts if "galaxy" in a.get("type", "")]
        price_alerts = [a for a in alerts if a.get("type") in ["pump", "dump"]]
        sentiment_alerts = [a for a in alerts if "sentiment" in a.get("type", "")]

        # Summary line
        if alerts:
            summary = Text()
            if galaxy_alerts:
                summary.append(f"⭐{len(galaxy_alerts)} ", style=self.colors["primary"])
            if price_alerts:
                summary.append(f"📈{len(price_alerts)} ", style=self.colors["secondary"])
            if sentiment_alerts:
                summary.append(f"💭{len(sentiment_alerts)}", style=self.colors["accent"])
            lines.append(summary)
            lines.append(Text("─" * 30, style=self.colors["text_dim"]))

        for alert in alerts[:visible_alerts - 2]:
            severity = alert.get("severity", "neutral")
            alert_type = alert.get("type", "")

            if severity == "positive":
                style = self.colors["bullish"]
                prefix = "✓"
            elif severity == "negative":
                style = self.colors["bearish"]
                prefix = "⚠"
            else:
                style = self.colors["neutral"]
                prefix = "•"

            line = Text()
            line.append(f"{prefix} ", style=style)
            line.append(alert["message"], style=style)
            lines.append(line)

        if len(lines) <= 2:
            lines.append(Text("✓ All coins within normal ranges", style=self.colors["text_dim"]))
            lines.append(Text("• Galaxy Score alerts: <30 or >80", style=self.colors["text_dim"]))
            lines.append(Text("• Price alerts: >±10% in 24h", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['accent']}]🔔 ALERTS ({len(alerts)})[/]",
            subtitle="[dim]Real-time signals[/]",
            border_style=self.colors["accent"],
        )
    
    def render_quick_stats(self) -> Panel:
        """Render quick statistics with visual indicators."""
        coins = self.data["watchlist_coins"]

        if not coins:
            return Panel(Text("Loading...", style=self.colors["text_dim"]))

        # Calculate stats
        gainers = sum(1 for c in coins if (c.get("percent_change_24h") or 0) > 0)
        losers = len(coins) - gainers
        avg_galaxy = sum(c.get("galaxy_score", 0) or 0 for c in coins) / len(coins) if coins else 0
        avg_sentiment = sum(c.get("sentiment", 50) or 50 for c in coins) / len(coins) if coins else 50
        total_social_vol = sum(c.get("social_volume_24h", 0) or 0 for c in coins)

        # Gainer/loser ratio bar
        gainer_pct = (gainers / len(coins) * 100) if coins else 50
        ratio_bar = generate_bar(gainer_pct, 100, 10)

        # Galaxy and sentiment bars
        galaxy_bar = generate_bar(avg_galaxy, 100, 8)
        sent_bar = generate_bar(avg_sentiment, 100, 8)

        galaxy_style = get_galaxy_score_color(avg_galaxy, self.scheme)
        sent_style = self.colors["bullish"] if avg_sentiment >= 60 else (
            self.colors["bearish"] if avg_sentiment < 40 else self.colors["neutral"]
        )

        lines = [
            Text(f"  🟢 ", style=self.colors["bullish"]).append(
                f"{gainers}", style=self.colors["bullish"]
            ).append(f" {ratio_bar} ", style=self.colors["text_dim"]).append(
                f"{losers}", style=self.colors["bearish"]
            ).append(f" 🔴", style=self.colors["bearish"]),
            Text(),
            Text(f"  ⭐ Galaxy: ", style=self.colors["text_dim"]).append(
                f"{galaxy_bar}{avg_galaxy:.1f}", style=galaxy_style
            ),
            Text(f"  💭 Sent:   ", style=self.colors["text_dim"]).append(
                f"{sent_bar}{avg_sentiment:.0f}", style=sent_style
            ),
            Text(),
            Text(f"  📢 Social: {format_large_number(total_social_vol)}", style=self.colors["secondary"]),
        ]

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['secondary']}]📈 WATCHLIST STATS[/]",
            border_style=self.colors["secondary"],
        )
    
    def render_header(self) -> Panel:
        """Render header with watchlist overview."""
        header = Text()
        header.append("⭐ ", style=self.colors["accent"])
        header.append("WATCHLIST", style=f"bold {self.colors['primary']}")
        header.append(" │ ", style=self.colors["text_dim"])

        # Quick summary
        coins = self.data.get("watchlist_coins", [])
        alerts = self.data.get("alerts", [])

        if coins:
            gainers = sum(1 for c in coins if (c.get("percent_change_24h") or 0) > 0)
            losers = len(coins) - gainers
            header.append(f"🟢{gainers} ", style=self.colors["bullish"])
            header.append(f"🔴{losers}", style=self.colors["bearish"])
            header.append(" │ ", style=self.colors["text_dim"])

        if alerts:
            positive = sum(1 for a in alerts if a.get("severity") == "positive")
            negative = sum(1 for a in alerts if a.get("severity") == "negative")
            header.append(f"🔔{len(alerts)} alerts", style=self.colors["accent"])
            if positive > 0:
                header.append(f" (+{positive})", style=self.colors["bullish"])
            if negative > 0:
                header.append(f" (-{negative})", style=self.colors["bearish"])
            header.append(" │ ", style=self.colors["text_dim"])

        header.append(f"{len(self.watchlist)} tracked", style=self.colors["text_dim"])

        if self.last_update:
            header.append(f" │ {self.last_update.strftime('%H:%M:%S')}", style=self.colors["text_dim"])

        return Panel(header, border_style=self.colors["primary"])
    
    def create_layout(self) -> Layout:
        """Create layout."""
        layout = Layout()
        
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="body"),
            Layout(name="footer", size=1),
        )
        
        layout["body"].split_row(
            Layout(name="main", ratio=2),
            Layout(name="sidebar", ratio=1),
        )
        
        layout["sidebar"].split_column(
            Layout(name="alerts"),
            Layout(name="stats", size=6),
        )
        
        return layout
    
    def render(self, layout: Layout) -> Layout:
        """Render all panels."""
        layout["header"].update(self.render_header())
        layout["main"].update(self.render_watchlist())
        layout["alerts"].update(self.render_alerts())
        layout["stats"].update(self.render_quick_stats())
        
        footer = Text()
        footer.append(" [q]", style=f"bold {self.colors['primary']}")
        footer.append("uit  ", style=self.colors["text_dim"])
        footer.append("[r]", style=f"bold {self.colors['primary']}")
        footer.append("efresh  ", style=self.colors["text_dim"])
        footer.append("Edit watchlist in config", style=self.colors["text_dim"])
        
        layout["footer"].update(footer)
        
        return layout
    
    def run(self):
        """Run the dashboard."""
        self.console.clear()
        self.console.print("[bold cyan]⭐ WATCHLIST[/] - Loading...")
        self.fetch_data()
        
        layout = self.create_layout()
        
        try:
            with Live(self.render(layout), console=self.console, refresh_per_second=1, screen=True) as live:
                last_refresh = time.time()
                
                while self.running:
                    if time.time() - last_refresh >= 30:
                        self.fetch_data()
                        last_refresh = time.time()
                    
                    live.update(self.render(layout))
                    time.sleep(0.5)
                    
        except KeyboardInterrupt:
            pass
        finally:
            self.client.close()


def main():
    dashboard = WatchlistDashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
