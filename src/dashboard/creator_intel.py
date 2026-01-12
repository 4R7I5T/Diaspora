"""
Creator Intelligence Dashboard
==============================
Deep dive on social influencers and their crypto impact.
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

from src.api import LunarCrushClient, CreatorsAPI, TopicsAPI
from src.utils.colors import ColorScheme, get_network_icon, get_network_color
from src.utils.formatting import format_large_number
from src.utils.sparkline import generate_bar
from src.dashboard.app import DiasporaDashboard


class CreatorIntelDashboard:
    """
    Creator intelligence dashboard.
    
    Features:
    - Top creators by network
    - Topic influence breakdown
    - Creator reach analysis
    - Crypto-focused influencers
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self.console = Console()
        
        base = DiasporaDashboard(config_path)
        self.config = base.config
        self.client = base.client
        self.creators_api = base.creators_api
        self.topics_api = base.topics_api
        
        self.scheme = "neon"
        self.colors = ColorScheme.get_scheme(self.scheme)
        
        self.data = {
            "creators": [],
            "twitter_creators": [],
            "youtube_creators": [],
            "crypto_creators": [],
            "selected_creator": None,
        }
        
        self.last_update = None
        self.running = True
    
    def fetch_data(self):
        """Fetch creator data."""
        try:
            # Get all creators
            result = self.creators_api.get_list()
            creators = result.get("data", [])
            self.data["creators"] = creators

            # Filter by network
            self.data["twitter_creators"] = [
                c for c in creators
                if c.get("creator_network") == "twitter"
            ][:30]

            self.data["youtube_creators"] = [
                c for c in creators
                if c.get("creator_network") == "youtube"
            ][:30]

            self.data["reddit_creators"] = [
                c for c in creators
                if c.get("creator_network") == "reddit"
            ][:20]

            self.data["tiktok_creators"] = [
                c for c in creators
                if c.get("creator_network") == "tiktok"
            ][:20]

            # Try to get crypto-specific creators from bitcoin topic
            try:
                btc_creators = self.topics_api.get_creators("bitcoin")
                self.data["crypto_creators"] = btc_creators.get("data", [])
            except:
                self.data["crypto_creators"] = []

            # Calculate network stats
            self._calculate_network_stats(creators)

            self.last_update = datetime.now()

        except Exception as e:
            self.console.print(f"[red]Error:[/] {e}")

    def _calculate_network_stats(self, creators: List[Dict]):
        """Calculate statistics per network."""
        networks = {}
        for c in creators:
            network = c.get("creator_network", "unknown")
            if network not in networks:
                networks[network] = {"count": 0, "followers": 0, "interactions": 0}
            networks[network]["count"] += 1
            networks[network]["followers"] += c.get("creator_followers", 0) or 0
            networks[network]["interactions"] += c.get("interactions_24h", 0) or 0
        self.data["network_stats"] = networks
    
    def render_all_creators(self) -> Panel:
        """Render all creators table with enhanced metrics."""
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['primary']}",
            expand=True,
            padding=(0, 1),
            box=None,
        )

        table.add_column("#", justify="right", width=3)
        table.add_column("", width=2)
        table.add_column("Creator", width=16)
        table.add_column("Network", width=8)
        table.add_column("Followers", justify="right", width=10)
        table.add_column("Posts", justify="right", width=6)
        table.add_column("Engagement", justify="left", width=14)

        term_height = self.console.size.height
        visible_rows = max(10, term_height - 6)

        # Find max interactions for bar scaling
        max_int = max((c.get("interactions_24h", 0) or 0 for c in self.data["creators"]), default=1)

        for i, creator in enumerate(self.data["creators"][:visible_rows]):
            network = creator.get("creator_network", "unknown")
            icon = get_network_icon(network)
            interactions = creator.get("interactions_24h", 0) or 0

            # Engagement bar
            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 5)

            table.add_row(
                str(creator.get("creator_rank", i + 1)),
                icon,
                Text(creator.get("creator_display_name", creator.get("creator_name", "???"))[:16],
                     style=get_network_color(network, self.scheme)),
                network.title()[:8],
                format_large_number(creator.get("creator_followers", 0)),
                str(creator.get("creator_posts", 0) or 0),
                Text(f"{int_bar}{format_large_number(interactions)}",
                     style=self.colors["primary"]),
            )

        count = len(self.data["creators"])
        return Panel(
            table,
            title=f"[bold {self.colors['primary']}]👥 ALL CREATORS ({count})[/]",
            border_style=self.colors["text_dim"],
        )
    
    def render_twitter_creators(self) -> Panel:
        """Render Twitter/X creators with engagement metrics."""
        lines = []

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 3
        visible_rows = max(5, panel_height - 4)

        twitter_creators = self.data.get("twitter_creators", [])
        max_int = max((c.get("interactions_24h", 0) or 0 for c in twitter_creators), default=1)

        for creator in twitter_creators[:visible_rows]:
            name = creator.get("creator_display_name", creator.get("creator_name", "???"))[:14]
            followers = format_large_number(creator.get("creator_followers", 0))
            interactions = creator.get("interactions_24h", 0) or 0

            # Engagement bar
            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 4)

            line = Text()
            line.append("🐦 ", style=self.colors["twitter"])
            line.append(f"@{name:14} ", style=self.colors["twitter"])
            line.append(f"{followers:>7} ", style=self.colors["text_dim"])
            line.append(f"{int_bar}", style=self.colors["primary"])
            line.append(f"{format_large_number(interactions)}", style=self.colors["primary"])
            lines.append(line)

        if not lines:
            lines.append(Text("Loading Twitter creators...", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['twitter']}]🐦 TWITTER/X ({len(twitter_creators)})[/]",
            border_style=self.colors["twitter"],
        )

    def render_youtube_creators(self) -> Panel:
        """Render YouTube creators with engagement metrics."""
        lines = []

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 3
        visible_rows = max(5, panel_height - 4)

        youtube_creators = self.data.get("youtube_creators", [])
        max_int = max((c.get("interactions_24h", 0) or 0 for c in youtube_creators), default=1)

        for creator in youtube_creators[:visible_rows]:
            name = creator.get("creator_display_name", creator.get("creator_name", "???"))[:14]
            followers = format_large_number(creator.get("creator_followers", 0))
            interactions = creator.get("interactions_24h", 0) or 0

            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 4)

            line = Text()
            line.append("📺 ", style="#ff0000")
            line.append(f"{name:14} ", style="#ff0000")
            line.append(f"{followers:>7} ", style=self.colors["text_dim"])
            line.append(f"{int_bar}", style=self.colors["primary"])
            line.append(f"{format_large_number(interactions)}", style=self.colors["primary"])
            lines.append(line)

        if not lines:
            lines.append(Text("Loading YouTube creators...", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold #ff0000]📺 YOUTUBE ({len(youtube_creators)})[/]",
            border_style="#ff0000",
        )

    def render_crypto_creators(self) -> Panel:
        """Render crypto-focused creators with enhanced metrics."""
        lines = []

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 3
        visible_rows = max(5, panel_height - 4)

        crypto_creators = self.data.get("crypto_creators", [])
        max_int = max((c.get("interactions_24h", 0) or 0 for c in crypto_creators), default=1)

        for creator in crypto_creators[:visible_rows]:
            name = creator.get("creator_name", "???")[:12]
            interactions = creator.get("interactions_24h", 0) or 0
            rank = creator.get("creator_rank", "?")
            network = creator.get("creator_network", "twitter")
            icon = get_network_icon(network)

            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 4)

            line = Text()
            line.append(f"#{rank:<3}", style=self.colors["text_dim"])
            line.append(f"{icon} ", style=get_network_color(network, self.scheme))
            line.append(f"@{name:12} ", style=self.colors["secondary"])
            line.append(f"{int_bar}", style=self.colors["accent"])
            line.append(f"{format_large_number(interactions)}", style=self.colors["primary"])
            lines.append(line)

        if not lines:
            lines.append(Text("Fetching crypto influencers...", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['accent']}]₿ CRYPTO INFLUENCERS ({len(crypto_creators)})[/]",
            border_style=self.colors["accent"],
        )
    
    def render_header(self) -> Panel:
        """Render header with network breakdown."""
        header = Text()
        header.append("👥 ", style=self.colors["secondary"])
        header.append("CREATOR INTELLIGENCE", style=f"bold {self.colors['primary']}")
        header.append(" │ ", style=self.colors["text_dim"])

        # Network breakdown
        stats = self.data.get("network_stats", {})
        twitter_count = stats.get("twitter", {}).get("count", 0)
        youtube_count = stats.get("youtube", {}).get("count", 0)
        reddit_count = stats.get("reddit", {}).get("count", 0)

        header.append(f"🐦{twitter_count} ", style=self.colors["twitter"])
        header.append(f"📺{youtube_count} ", style="#ff0000")
        header.append(f"🔶{reddit_count}", style="#ff4500")

        header.append(" │ ", style=self.colors["text_dim"])
        header.append(f"{len(self.data['creators'])} total", style=self.colors["text_dim"])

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
            Layout(name="twitter"),
            Layout(name="youtube"),
            Layout(name="crypto"),
        )
        
        return layout
    
    def render(self, layout: Layout) -> Layout:
        """Render all panels."""
        layout["header"].update(self.render_header())
        layout["main"].update(self.render_all_creators())
        layout["twitter"].update(self.render_twitter_creators())
        layout["youtube"].update(self.render_youtube_creators())
        layout["crypto"].update(self.render_crypto_creators())
        
        footer = Text()
        footer.append(" [q]", style=f"bold {self.colors['primary']}")
        footer.append("uit  ", style=self.colors["text_dim"])
        footer.append("[r]", style=f"bold {self.colors['primary']}")
        footer.append("efresh", style=self.colors["text_dim"])
        
        layout["footer"].update(footer)
        
        return layout
    
    def run(self):
        """Run the dashboard."""
        self.console.clear()
        self.console.print("[bold cyan]👥 CREATOR INTELLIGENCE[/] - Loading...")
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
    dashboard = CreatorIntelDashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
