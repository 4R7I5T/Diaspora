"""
Stocks Social Dashboard
=======================
Social intelligence for stocks - mirroring crypto dashboard for equities.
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

from src.api import LunarCrushClient, StocksAPI
from src.utils.colors import ColorScheme, get_galaxy_score_color, get_sentiment_icon
from src.utils.formatting import format_currency, format_percent, format_large_number
from src.utils.sparkline import generate_bar
from src.dashboard.app import DiasporaDashboard


class StocksDashboard:
    """
    Stocks social intelligence dashboard.
    
    Features:
    - Top stocks by social volume
    - Stock social metrics (similar to crypto)
    - Sector breakdown
    - Social momentum
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self.console = Console()
        
        base = DiasporaDashboard(config_path)
        self.config = base.config
        self.client = base.client
        self.stocks_api = StocksAPI(self.client)
        
        self.scheme = "neon"
        self.colors = ColorScheme.get_scheme(self.scheme)
        
        self.data = {
            "stocks": [],
            "tech_stocks": [],
            "meme_stocks": [],
        }
        
        self.last_update = None
        self.scroll_offset = 0
        self.running = True
    
    def fetch_data(self):
        """Fetch stock data."""
        try:
            # Get top stocks by interactions
            result = self.stocks_api.get_list_v2(
                sort="interactions_24h",
                limit=100,
                desc=True
            )
            stocks = result.get("data", [])
            self.data["stocks"] = stocks

            # Filter for tech stocks (Mag 7 + semiconductors)
            tech_keywords = ["AAPL", "MSFT", "GOOGL", "GOOG", "META", "AMZN", "NVDA", "AMD", "INTC", "TSLA", "NFLX", "CRM", "ORCL", "ADBE", "AVGO", "QCOM"]
            self.data["tech_stocks"] = [s for s in stocks if s.get("symbol") in tech_keywords]

            # Meme stocks
            meme_keywords = ["GME", "AMC", "BBBY", "BB", "NOK", "PLTR", "WISH", "CLOV", "SPCE", "SOFI", "RIVN", "LCID"]
            self.data["meme_stocks"] = [s for s in stocks if s.get("symbol") in meme_keywords]

            # High sentiment stocks
            self.data["bullish_stocks"] = sorted(
                [s for s in stocks if (s.get("sentiment", 0) or 0) >= 70],
                key=lambda x: x.get("sentiment", 0) or 0,
                reverse=True
            )[:20]

            # Calculate market stats
            self._calculate_market_stats(stocks)

            self.last_update = datetime.now()

        except Exception as e:
            self.console.print(f"[red]Error:[/] {e}")

    def _calculate_market_stats(self, stocks: List[Dict]):
        """Calculate overall market statistics."""
        if not stocks:
            return

        gainers = sum(1 for s in stocks if (s.get("percent_change_24h", 0) or 0) > 0)
        losers = len(stocks) - gainers
        avg_galaxy = sum(s.get("galaxy_score", 0) or 0 for s in stocks) / len(stocks)
        avg_sentiment = sum(s.get("sentiment", 50) or 50 for s in stocks) / len(stocks)

        self.data["market_stats"] = {
            "gainers": gainers,
            "losers": losers,
            "avg_galaxy": avg_galaxy,
            "avg_sentiment": avg_sentiment,
            "total": len(stocks),
        }
    
    def render_stocks_table(self) -> Panel:
        """Render main stocks table with enhanced metrics."""
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['primary']}",
            expand=True,
            padding=(0, 1),
            box=None,
        )

        table.add_column("#", justify="right", width=3)
        table.add_column("", width=2)
        table.add_column("Symbol", width=6)
        table.add_column("Name", width=16)
        table.add_column("Price", justify="right", width=10)
        table.add_column("24h", justify="right", width=8)
        table.add_column("Galaxy", justify="left", width=10)
        table.add_column("Sent", justify="right", width=4)
        table.add_column("Engagement", justify="left", width=14)

        term_height = self.console.size.height
        visible_rows = max(10, term_height - 6)

        visible_stocks = self.data["stocks"][self.scroll_offset:self.scroll_offset + visible_rows]

        # Find max interactions for bar scaling
        max_int = max((s.get("interactions_24h", 0) or 0 for s in self.data["stocks"]), default=1)

        for i, stock in enumerate(visible_stocks):
            idx = self.scroll_offset + i + 1
            price_change = stock.get("percent_change_24h", 0) or 0
            change_style = self.colors["bullish"] if price_change >= 0 else self.colors["bearish"]
            galaxy = stock.get("galaxy_score", 0) or 0
            sentiment = stock.get("sentiment", 50) or 50
            interactions = stock.get("interactions_24h", 0) or 0

            galaxy_bar = generate_bar(galaxy, 100, 5)
            galaxy_style = get_galaxy_score_color(galaxy, self.scheme)

            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 5)

            table.add_row(
                str(idx),
                get_sentiment_icon(sentiment),
                Text(stock.get("symbol", "???"), style=f"bold {self.colors['secondary']}"),
                (stock.get("name", "Unknown") or "Unknown")[:16],
                format_currency(stock.get("price", 0)),
                Text(format_percent(price_change), style=change_style),
                Text(f"{galaxy_bar}{galaxy:.0f}", style=galaxy_style),
                str(int(sentiment)),
                Text(f"{int_bar}{format_large_number(interactions)}", style=self.colors["primary"]),
            )

        scroll_info = f" [{self.scroll_offset + 1}-{min(self.scroll_offset + visible_rows, len(self.data['stocks']))}/{len(self.data['stocks'])}]"

        return Panel(
            table,
            title=f"[bold {self.colors['primary']}]📈 STOCKS BY SOCIAL VOLUME{scroll_info}[/]",
            border_style=self.colors["text_dim"],
        )
    
    def render_tech_stocks(self) -> Panel:
        """Render tech stocks panel with enhanced metrics."""
        lines = []

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 2
        visible_rows = max(5, panel_height - 4)

        tech_stocks = self.data.get("tech_stocks", [])
        max_int = max((s.get("interactions_24h", 0) or 0 for s in tech_stocks), default=1)

        for stock in tech_stocks[:visible_rows]:
            symbol = stock.get("symbol", "???")
            price = format_currency(stock.get("price", 0))
            galaxy = stock.get("galaxy_score", 0) or 0
            sentiment = stock.get("sentiment", 50) or 50
            price_change = stock.get("percent_change_24h", 0) or 0
            interactions = stock.get("interactions_24h", 0) or 0

            price_style = self.colors["bullish"] if price_change >= 0 else self.colors["bearish"]
            galaxy_style = get_galaxy_score_color(galaxy, self.scheme)

            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 4)

            line = Text()
            line.append(get_sentiment_icon(sentiment))
            line.append(f" {symbol:5} ", style=f"bold {self.colors['secondary']}")
            line.append(f"{price:>9} ", style=self.colors["text"])
            line.append(f"{price_change:>+5.1f}% ", style=price_style)
            line.append(f"{int_bar}", style=self.colors["primary"])
            line.append(f"G:{galaxy:.0f}", style=galaxy_style)
            lines.append(line)

        if not lines:
            lines.append(Text("No tech stocks in top results", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['secondary']}]💻 TECH / MAG7 ({len(tech_stocks)})[/]",
            border_style=self.colors["secondary"],
        )

    def render_meme_stocks(self) -> Panel:
        """Render meme stocks panel with enhanced metrics."""
        lines = []

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 2
        visible_rows = max(5, panel_height - 4)

        meme_stocks = self.data.get("meme_stocks", [])
        max_int = max((s.get("interactions_24h", 0) or 0 for s in meme_stocks), default=1)

        for stock in meme_stocks[:visible_rows]:
            symbol = stock.get("symbol", "???")
            price = format_currency(stock.get("price", 0))
            sentiment = stock.get("sentiment", 50) or 50
            price_change = stock.get("percent_change_24h", 0) or 0
            interactions = stock.get("interactions_24h", 0) or 0

            price_style = self.colors["bullish"] if price_change >= 0 else self.colors["bearish"]

            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 4)

            line = Text()
            line.append("🎮 ", style=self.colors["accent"])
            line.append(f"{symbol:5} ", style=f"bold {self.colors['accent']}")
            line.append(f"{price:>8} ", style=self.colors["text"])
            line.append(f"{price_change:>+5.1f}% ", style=price_style)
            line.append(f"{int_bar}", style=self.colors["primary"])
            line.append(get_sentiment_icon(sentiment))
            lines.append(line)

        if not lines:
            lines.append(Text("No meme stocks trending", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['accent']}]🚀 MEME STOCKS ({len(meme_stocks)})[/]",
            border_style=self.colors["accent"],
        )
    
    def render_header(self) -> Panel:
        """Render header with market overview."""
        header = Text()
        header.append("📈 ", style=self.colors["primary"])
        header.append("STOCKS SOCIAL", style=f"bold {self.colors['primary']}")
        header.append(" │ ", style=self.colors["text_dim"])

        # Market stats
        stats = self.data.get("market_stats", {})
        if stats:
            gainers = stats.get("gainers", 0)
            losers = stats.get("losers", 0)
            avg_galaxy = stats.get("avg_galaxy", 0)
            avg_sentiment = stats.get("avg_sentiment", 50)

            header.append(f"🟢{gainers} ", style=self.colors["bullish"])
            header.append(f"🔴{losers}", style=self.colors["bearish"])
            header.append(" │ ", style=self.colors["text_dim"])
            header.append(f"AvgGal:{avg_galaxy:.0f} ", style=self.colors["primary"])
            header.append(f"Sent:{avg_sentiment:.0f}", style=self.colors["secondary"])

        header.append(" │ ", style=self.colors["text_dim"])
        header.append(f"{len(self.data['stocks'])} stocks", style=self.colors["text_dim"])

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
            Layout(name="main", ratio=3),
            Layout(name="sidebar", ratio=1),
        )
        
        layout["sidebar"].split_column(
            Layout(name="tech"),
            Layout(name="meme"),
        )
        
        return layout
    
    def render(self, layout: Layout) -> Layout:
        """Render all panels."""
        layout["header"].update(self.render_header())
        layout["main"].update(self.render_stocks_table())
        layout["tech"].update(self.render_tech_stocks())
        layout["meme"].update(self.render_meme_stocks())
        
        footer = Text()
        footer.append(" [q]", style=f"bold {self.colors['primary']}")
        footer.append("uit  ", style=self.colors["text_dim"])
        footer.append("[r]", style=f"bold {self.colors['primary']}")
        footer.append("efresh  ", style=self.colors["text_dim"])
        footer.append("[↑↓]", style=f"bold {self.colors['primary']}")
        footer.append("scroll", style=self.colors["text_dim"])
        
        layout["footer"].update(footer)
        
        return layout
    
    def run(self):
        """Run the dashboard."""
        self.console.clear()
        self.console.print("[bold cyan]📈 STOCKS SOCIAL[/] - Loading...")
        self.fetch_data()
        
        layout = self.create_layout()
        
        try:
            with Live(self.render(layout), console=self.console, refresh_per_second=1, screen=True) as live:
                last_refresh = time.time()
                
                while self.running:
                    if time.time() - last_refresh >= 60:
                        self.fetch_data()
                        last_refresh = time.time()
                    
                    live.update(self.render(layout))
                    time.sleep(0.5)
                    
        except KeyboardInterrupt:
            pass
        finally:
            self.client.close()


def main():
    dashboard = StocksDashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
