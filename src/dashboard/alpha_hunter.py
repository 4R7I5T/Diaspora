"""
Alpha Hunter Dashboard
======================
Momentum detection and alpha signal hunting dashboard.
Focuses on finding coins before they trend using social velocity and divergences.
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

from src.api import LunarCrushClient, CoinsAPI, TopicsAPI
from src.utils.colors import ColorScheme, get_galaxy_score_color, get_sentiment_icon
from src.utils.formatting import format_currency, format_percent, format_large_number
from src.utils.sparkline import generate_sparkline, generate_bar
from src.dashboard.app import DiasporaDashboard


class AlphaHunterDashboard:
    """
    Alpha signal hunting dashboard.
    
    Features:
    - AltRank Movers: Coins rapidly improving in rank
    - Galaxy Score Divergence: Social health vs price mismatches
    - Social Velocity: Acceleration in mentions/interactions
    - Sentiment Shifts: Sudden sentiment changes
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self.console = Console()
        
        # Reuse config loading from main dashboard
        base = DiasporaDashboard(config_path)
        self.config = base.config
        self.client = base.client
        self.coins_api = base.coins_api
        self.topics_api = base.topics_api
        
        self.scheme = "neon"
        self.colors = ColorScheme.get_scheme(self.scheme)
        
        self.data = {
            "coins": [],
            "altrank_movers": [],
            "galaxy_divergence": [],
            "social_velocity": [],
            "sentiment_shifts": [],
        }
        
        self.last_update = None
        self.running = True
    
    def fetch_data(self):
        """Fetch and analyze data for alpha signals."""
        try:
            # Get top 100 coins
            result = self.coins_api.get_list_v2(limit=100)
            coins = result.get("data", [])
            self.data["coins"] = coins
            
            # Calculate AltRank Movers (biggest rank improvements)
            altrank_movers = []
            for coin in coins:
                alt_rank = coin.get("alt_rank", 0)
                alt_prev = coin.get("alt_rank_previous", alt_rank)
                if alt_prev and alt_rank:
                    change = alt_prev - alt_rank  # Positive = improvement
                    if change > 10:  # Significant improvement
                        coin["altrank_change"] = change
                        altrank_movers.append(coin)
            
            altrank_movers.sort(key=lambda x: x.get("altrank_change", 0), reverse=True)
            self.data["altrank_movers"] = altrank_movers
            
            # Galaxy Score Divergence (high galaxy but negative price = potential buy)
            divergence = []
            for coin in coins:
                galaxy = coin.get("galaxy_score", 0) or 0
                price_change = coin.get("percent_change_24h", 0) or 0
                
                # High social health but price dropping = potential alpha
                if galaxy >= 60 and price_change < -3:
                    coin["divergence_score"] = galaxy - (price_change * -5)
                    divergence.append(coin)
            
            divergence.sort(key=lambda x: x.get("divergence_score", 0), reverse=True)
            self.data["galaxy_divergence"] = divergence
            
            # Social Velocity (high interactions relative to market cap)
            velocity = []
            for coin in coins:
                interactions = coin.get("interactions_24h", 0) or 0
                market_cap = coin.get("market_cap", 1) or 1
                social_vol = coin.get("social_volume_24h", 0) or 0
                
                # Velocity = social engagement per market cap (normalized)
                vel_score = (interactions / (market_cap / 1e9)) if market_cap > 0 else 0
                # Relaxed threshold to show more data
                if vel_score > 1000:  
                    coin["velocity_score"] = vel_score
                    coin["social_volume"] = social_vol
                    velocity.append(coin)
            
            velocity.sort(key=lambda x: x.get("velocity_score", 0), reverse=True)
            self.data["social_velocity"] = velocity
            
            # Sentiment Shifts (find coins with strong bullish sentiment)
            sentiment_shifts = []
            for coin in coins:
                sentiment = coin.get("sentiment", 50) or 50
                galaxy = coin.get("galaxy_score", 0) or 0
                
                if sentiment >= 85 and galaxy >= 50:  # Very bullish
                    coin["sentiment_strength"] = sentiment + (galaxy / 2)
                    sentiment_shifts.append(coin)
            
            sentiment_shifts.sort(key=lambda x: x.get("sentiment_strength", 0), reverse=True)
            self.data["sentiment_shifts"] = sentiment_shifts
            
            self.last_update = datetime.now()
            
        except Exception as e:
            self.console.print(f"[red]Error:[/] {e}")
    
    def render_altrank_movers(self) -> Panel:
        """Render AltRank movers panel with enhanced metrics."""
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['primary']}",
            expand=True,
            padding=(0, 1),
            box=None,
        )

        table.add_column("", width=2)  # Sentiment icon
        table.add_column("Symbol", width=7)
        table.add_column("Price", justify="right", width=11)
        table.add_column("24h", justify="right", width=8)
        table.add_column("ALT", justify="right", width=4)
        table.add_column("Δ", justify="right", width=5)
        table.add_column("Galaxy", justify="left", width=10)
        table.add_column("SocVol", justify="right", width=8)

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 2
        visible_rows = max(5, panel_height - 4)

        movers = self.data.get("altrank_movers", [])

        for coin in movers[:visible_rows]:
            change = coin.get("altrank_change", 0)
            galaxy = coin.get("galaxy_score", 0) or 0
            sentiment = coin.get("sentiment", 50) or 50
            price_change = coin.get("percent_change_24h", 0) or 0
            social_vol = coin.get("social_volume_24h", 0) or 0

            # Galaxy bar
            galaxy_bar = generate_bar(galaxy, 100, 5)
            galaxy_style = get_galaxy_score_color(galaxy, self.scheme)
            price_style = self.colors["bullish"] if price_change >= 0 else self.colors["bearish"]

            # Rank change indicator with magnitude
            if change >= 50:
                change_style = f"bold {self.colors['bullish']}"
                change_text = f"▲{change}"
            elif change >= 20:
                change_style = self.colors["bullish"]
                change_text = f"▲{change}"
            else:
                change_style = self.colors["bullish"]
                change_text = f"▲{change}"

            table.add_row(
                get_sentiment_icon(sentiment),
                Text(coin.get("symbol", "???"), style=f"bold {self.colors['secondary']}"),
                format_currency(coin.get("price")),
                Text(format_percent(price_change), style=price_style),
                str(coin.get("alt_rank", 0)),
                Text(change_text, style=change_style),
                Text(f"{galaxy_bar}{galaxy:.0f}", style=galaxy_style),
                format_large_number(social_vol),
            )

        if not movers:
            table.add_row("-", "-", "-", "-", "-", "-", "-", "-")

        count = len(movers)
        return Panel(
            table,
            title=f"[bold {self.colors['primary']}]🚀 ALTRANK MOVERS ({count})[/]",
            subtitle=f"[dim]Rank improved >10 positions[/]",
            border_style=self.colors["primary"],
        )
    
    def render_divergence(self) -> Panel:
        """Render Galaxy/Price divergence panel with visual indicators."""
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['accent']}",
            expand=True,
            padding=(0, 1),
            box=None,
        )

        table.add_column("", width=2)
        table.add_column("Symbol", width=7)
        table.add_column("Price", justify="right", width=11)
        table.add_column("24h", justify="right", width=8)
        table.add_column("Galaxy", justify="left", width=10)
        table.add_column("Sent", justify="right", width=4)
        table.add_column("Signal", width=10)

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 2
        visible_rows = max(5, panel_height - 4)

        divergence = self.data.get("galaxy_divergence", [])

        for coin in divergence[:visible_rows]:
            price_change = coin.get("percent_change_24h", 0) or 0
            galaxy = coin.get("galaxy_score", 0) or 0
            sentiment = coin.get("sentiment", 50) or 50
            divergence_score = coin.get("divergence_score", 0) or 0

            galaxy_bar = generate_bar(galaxy, 100, 5)
            galaxy_style = get_galaxy_score_color(galaxy, self.scheme)

            # Signal strength based on divergence score
            if divergence_score >= 80:
                signal = "🔥 STRONG"
                signal_style = f"bold {self.colors['bullish']}"
            elif divergence_score >= 70:
                signal = "🟢 GOOD"
                signal_style = self.colors["bullish"]
            else:
                signal = "🟡 MILD"
                signal_style = self.colors["neutral"]

            table.add_row(
                get_sentiment_icon(sentiment),
                Text(coin.get("symbol", "???"), style=f"bold {self.colors['secondary']}"),
                format_currency(coin.get("price")),
                Text(format_percent(price_change), style=self.colors["bearish"]),
                Text(f"{galaxy_bar}{galaxy:.0f}", style=galaxy_style),
                str(int(sentiment)),
                Text(signal, style=signal_style),
            )

        if not divergence:
            table.add_row("-", "-", "-", "-", "-", "-", "-")

        count = len(divergence)
        return Panel(
            table,
            title=f"[bold {self.colors['accent']}]📊 DIVERGENCE ALPHA ({count})[/]",
            subtitle="[dim]High Galaxy + falling price = buy signal[/]",
            border_style=self.colors["accent"],
        )
    
    def render_velocity(self) -> Panel:
        """Render social velocity panel with enhanced metrics."""
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['secondary']}",
            expand=True,
            padding=(0, 1),
            box=None,
        )

        table.add_column("", width=2)
        table.add_column("Symbol", width=7)
        table.add_column("Price", justify="right", width=11)
        table.add_column("24h", justify="right", width=8)
        table.add_column("SocVol", justify="right", width=7)
        table.add_column("Velocity", justify="left", width=12)
        table.add_column("MCap", justify="right", width=7)

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 2
        visible_rows = max(5, panel_height - 4)

        velocity_data = self.data.get("social_velocity", [])

        # Find max velocity for bar scaling
        max_vel = max((c.get("velocity_score", 0) for c in velocity_data), default=1)

        for coin in velocity_data[:visible_rows]:
            velocity = coin.get("velocity_score", 0)
            sentiment = coin.get("sentiment", 50) or 50
            price_change = coin.get("percent_change_24h", 0) or 0
            market_cap = coin.get("market_cap", 0) or 0

            price_style = self.colors["bullish"] if price_change >= 0 else self.colors["bearish"]

            # Velocity bar (normalized to max)
            vel_pct = (velocity / max_vel * 100) if max_vel > 0 else 0
            vel_bar = generate_bar(vel_pct, 100, 5)

            # Velocity tier
            if velocity >= 100000:
                vel_style = f"bold {self.colors['accent']}"
            elif velocity >= 50000:
                vel_style = self.colors["primary"]
            else:
                vel_style = self.colors["text"]

            table.add_row(
                get_sentiment_icon(sentiment),
                Text(coin.get("symbol", "???"), style=f"bold {self.colors['secondary']}"),
                format_currency(coin.get("price")),
                Text(format_percent(price_change), style=price_style),
                format_large_number(coin.get("social_volume", 0)),
                Text(f"{vel_bar}{format_large_number(velocity)}", style=vel_style),
                format_large_number(market_cap),
            )

        if not velocity_data:
            table.add_row("-", "-", "-", "-", "-", "-", "-")

        count = len(velocity_data)
        return Panel(
            table,
            title=f"[bold {self.colors['secondary']}]⚡ SOCIAL VELOCITY ({count})[/]",
            subtitle="[dim]Social engagement / market cap[/]",
            border_style=self.colors["secondary"],
        )
    
    def render_sentiment(self) -> Panel:
        """Render sentiment leaders panel with enhanced visuals."""
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['bullish']}",
            expand=True,
            padding=(0, 1),
            box=None,
        )

        table.add_column("", width=2)
        table.add_column("Symbol", width=7)
        table.add_column("Price", justify="right", width=11)
        table.add_column("24h", justify="right", width=8)
        table.add_column("Sent", justify="left", width=10)
        table.add_column("Galaxy", justify="left", width=10)
        table.add_column("Mood", width=10)

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 2
        visible_rows = max(5, panel_height - 4)

        sentiment_data = self.data.get("sentiment_shifts", [])

        for coin in sentiment_data[:visible_rows]:
            sentiment = coin.get("sentiment", 50) or 50
            galaxy = coin.get("galaxy_score", 0) or 0
            price_change = coin.get("percent_change_24h", 0) or 0

            price_style = self.colors["bullish"] if price_change >= 0 else self.colors["bearish"]

            # Sentiment bar
            sent_bar = generate_bar(sentiment, 100, 5)
            galaxy_bar = generate_bar(galaxy, 100, 5)
            galaxy_style = get_galaxy_score_color(galaxy, self.scheme)

            # Mood indicator
            if sentiment >= 95:
                mood = "🔥 EXTREME"
                mood_style = f"bold {self.colors['accent']}"
            elif sentiment >= 90:
                mood = "🚀 ULTRA"
                mood_style = f"bold {self.colors['bullish']}"
            else:
                mood = "🟢 BULLISH"
                mood_style = self.colors["bullish"]

            table.add_row(
                get_sentiment_icon(sentiment),
                Text(coin.get("symbol", "???"), style=f"bold {self.colors['secondary']}"),
                format_currency(coin.get("price")),
                Text(format_percent(price_change), style=price_style),
                Text(f"{sent_bar}{sentiment:.0f}", style=self.colors["bullish"]),
                Text(f"{galaxy_bar}{galaxy:.0f}", style=galaxy_style),
                Text(mood, style=mood_style),
            )

        if not sentiment_data:
            table.add_row("-", "-", "-", "-", "-", "-", "-")

        count = len(sentiment_data)
        return Panel(
            table,
            title=f"[bold {self.colors['bullish']}]🎯 SENTIMENT LEADERS ({count})[/]",
            subtitle="[dim]Sentiment ≥85% + Galaxy ≥50[/]",
            border_style=self.colors["bullish"],
        )
    
    def render_header(self) -> Panel:
        """Render header with signal summary."""
        header = Text()
        header.append("🎯 ", style=self.colors["accent"])
        header.append("ALPHA HUNTER", style=f"bold {self.colors['primary']}")
        header.append(" │ ", style=self.colors["text_dim"])

        # Signal counts
        altrank_count = len(self.data.get("altrank_movers", []))
        divergence_count = len(self.data.get("galaxy_divergence", []))
        velocity_count = len(self.data.get("social_velocity", []))
        sentiment_count = len(self.data.get("sentiment_shifts", []))

        header.append(f"🚀{altrank_count} ", style=self.colors["primary"])
        header.append(f"📊{divergence_count} ", style=self.colors["accent"])
        header.append(f"⚡{velocity_count} ", style=self.colors["secondary"])
        header.append(f"🎯{sentiment_count}", style=self.colors["bullish"])

        header.append(" │ ", style=self.colors["text_dim"])
        header.append(f"{len(self.data.get('coins', []))} coins analyzed", style=self.colors["text_dim"])

        if self.last_update:
            header.append(f" │ {self.last_update.strftime('%H:%M:%S')}",
                         style=self.colors["text_dim"])

        return Panel(header, border_style=self.colors["primary"])
    
    def create_layout(self) -> Layout:
        """Create dashboard layout."""
        layout = Layout()
        
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="body"),
            Layout(name="footer", size=1),
        )
        
        layout["body"].split_row(
            Layout(name="left"),
            Layout(name="right"),
        )
        
        layout["left"].split_column(
            Layout(name="altrank"),
            Layout(name="divergence"),
        )
        
        layout["right"].split_column(
            Layout(name="velocity"),
            Layout(name="sentiment"),
        )
        
        return layout
    
    def render(self, layout: Layout) -> Layout:
        """Render all panels."""
        layout["header"].update(self.render_header())
        layout["altrank"].update(self.render_altrank_movers())
        layout["divergence"].update(self.render_divergence())
        layout["velocity"].update(self.render_velocity())
        layout["sentiment"].update(self.render_sentiment())
        
        footer = Text()
        footer.append(" [q]", style=f"bold {self.colors['primary']}")
        footer.append("uit  ", style=self.colors["text_dim"])
        footer.append("[r]", style=f"bold {self.colors['primary']}")
        footer.append("efresh  ", style=self.colors["text_dim"])
        footer.append("[m]", style=f"bold {self.colors['accent']}")
        footer.append("ain dashboard", style=self.colors["text_dim"])
        
        layout["footer"].update(footer)
        
        return layout
    
    def run(self):
        """Run the dashboard."""
        self.console.clear()
        self.console.print("[bold cyan]🎯 ALPHA HUNTER[/] - Loading signals...")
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
    """Main entry point."""
    dashboard = AlphaHunterDashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
