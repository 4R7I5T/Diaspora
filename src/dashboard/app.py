"""
Diaspora Dashboard - Main Application
=====================================
Persistent terminal dashboard for LunarCrush crypto social intelligence.
"""

import sys
import os
import time
import yaml
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.text import Text

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.api import LunarCrushClient, CoinsAPI, TopicsAPI, CategoriesAPI, CreatorsAPI, PostsAPI
from src.dashboard.panels import (
    CoinsPanel,
    TopicsPanel,
    CreatorsPanel,
    CategoriesPanel,
    NewsFeedPanel,
    AIFocusPanel,
    HeaderPanel,
)
from src.utils.colors import ColorScheme


class DiasporaDashboard:
    """
    Main dashboard application orchestrating all panels and data fetching.
    
    Features:
    - Live auto-refreshing display
    - Keyboard navigation
    - Multiple panel views
    - Persistent state
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize the dashboard."""
        self.console = Console()
        
        # Load config
        if config_path is None:
            # app.py is at diaspora/src/dashboard/app.py
            # Need to go up 3 levels to get to diaspora/
            config_path = Path(__file__).parent.parent.parent / "config" / "config.yaml"
        
        self.config = self._load_config(config_path)
        self.scheme = self.config.get("dashboard", {}).get("theme", "neon")
        self.colors = ColorScheme.get_scheme(self.scheme)
        
        # Initialize API client
        api_config = self.config.get("api", {})
        api_key = api_config.get("key", "")
        
        if not api_key:
            self.console.print("[bold red]Error:[/] No API key found in config!")
            self.console.print("Please add your LunarCrush API key to config/config.yaml")
            sys.exit(1)
        
        self.client = LunarCrushClient(
            api_key=api_key,
            requests_per_minute=api_config.get("requests_per_minute", 60),
            retry_attempts=api_config.get("retry_attempts", 3),
        )
        
        # Initialize API modules
        self.coins_api = CoinsAPI(self.client)
        self.topics_api = TopicsAPI(self.client)
        self.categories_api = CategoriesAPI(self.client)
        self.creators_api = CreatorsAPI(self.client)
        self.posts_api = PostsAPI(self.client)
        
        # Initialize panels
        self.header_panel = HeaderPanel(self.scheme)
        self.coins_panel = CoinsPanel(self.scheme)
        self.topics_panel = TopicsPanel(self.scheme)
        self.creators_panel = CreatorsPanel(self.scheme)
        self.categories_panel = CategoriesPanel(self.scheme)
        self.news_panel = NewsFeedPanel(self.scheme)
        self.ai_panel = AIFocusPanel(self.scheme)
        
        # Data storage
        self.data: Dict[str, Any] = {
            "coins": [],
            "topics": [],
            "creators": [],
            "categories": [],
            "posts": [],
            "news": [],
        }
        
        # State
        self.last_update = None
        self.api_status = "connecting"
        self.active_panel = "coins"  # coins, topics, creators, categories, ai
        self.running = True
        self.refresh_interval = self.config.get("dashboard", {}).get("refresh_interval", 30)
    
    def _load_config(self, config_path: Path) -> Dict:
        """Load configuration from YAML file."""
        try:
            with open(config_path, "r") as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            self.console.print(f"[yellow]Warning:[/] Config not found at {config_path}")
            return {}
        except Exception as e:
            self.console.print(f"[yellow]Warning:[/] Error loading config: {e}")
            return {}
    
    def fetch_data(self):
        """Fetch all data from the API."""
        try:
            self.api_status = "fetching"
            
            # Fetch coins (top 100)
            coins_result = self.coins_api.get_list_v2(limit=100)
            self.data["coins"] = coins_result.get("data", [])
            
            # Fetch topics
            topics_result = self.topics_api.get_list()
            self.data["topics"] = topics_result.get("data", [])
            
            # Fetch creators
            creators_result = self.creators_api.get_list()
            self.data["creators"] = creators_result.get("data", [])
            
            # Fetch categories
            categories_result = self.categories_api.get_list()
            self.data["categories"] = categories_result.get("data", [])
            
            # Fetch bitcoin posts as sample
            try:
                posts_result = self.topics_api.get_posts("bitcoin")
                self.data["posts"] = posts_result.get("data", [])
            except Exception:
                self.data["posts"] = []
            
            self.last_update = datetime.now()
            self.api_status = "connected"
            
        except Exception as e:
            self.api_status = "error"
            self.console.print(f"[red]API Error:[/] {e}")
    
    def create_layout(self) -> Layout:
        """Create the dashboard layout."""
        layout = Layout()
        
        # Main structure
        layout.split_column(
            Layout(name="header", size=5),
            Layout(name="body"),
            Layout(name="footer", size=1),
        )
        
        # Body split
        layout["body"].split_row(
            Layout(name="left", ratio=3),
            Layout(name="right", ratio=2),
        )
        
        # Left side - coins at top, feed at bottom
        layout["left"].split_column(
            Layout(name="coins", ratio=3),
            Layout(name="feed", ratio=1),
        )
        
        # Right side - topics, creators, categories
        layout["right"].split_column(
            Layout(name="topics", ratio=1),
            Layout(name="creators", ratio=1),
            Layout(name="categories", ratio=1),
        )
        
        return layout
    
    def render(self, layout: Layout) -> Layout:
        """Render all panels into the layout."""
        # Get client stats
        stats = self.client.get_stats()
        
        # Dynamically calculate visible rows based on terminal size
        term_height = self.console.size.height
        
        # Header (5) + Footer (1) = 6 lines overhead
        # Coins panel gets 3/4 of remaining body height (left side ratio 3:1)
        # Right panels split into 3 equal sections
        body_height = term_height - 6
        
        # Left side: coins panel gets 3/4 of body, feed gets 1/4
        # Subtract ~4 for panel borders and table headers
        coins_height = int((body_height * 0.75) - 4)
        feed_height = int((body_height * 0.25) - 3)
        
        # Right side: 3 equal panels, each gets ~1/3
        # Subtract ~3 for panel borders and headers per panel
        right_panel_height = int((body_height / 3) - 3)
        
        # Update panel visible rows dynamically
        self.coins_panel.visible_rows = max(5, coins_height)
        self.news_panel.visible_rows = max(3, feed_height)
        self.topics_panel.visible_rows = max(3, right_panel_height)
        self.creators_panel.visible_rows = max(3, right_panel_height)
        self.categories_panel.visible_rows = max(3, right_panel_height)
        
        # Header
        layout["header"].update(
            self.header_panel.render(
                last_update=self.last_update,
                api_status=self.api_status,
                request_count=stats["request_count"],
                cache_hits=stats["cache_hits"],
                total_coins=len(self.data["coins"]),
                total_topics=len(self.data["topics"]),
            )
        )
        
        # Coins panel
        layout["coins"].update(
            self.coins_panel.render(self.data["coins"])
        )
        
        # News feed
        layout["feed"].update(
            self.news_panel.render(self.data["posts"], self.data.get("news", []))
        )
        
        # Topics
        layout["topics"].update(
            self.topics_panel.render(self.data["topics"])
        )
        
        # Creators
        layout["creators"].update(
            self.creators_panel.render(self.data["creators"])
        )
        
        # Categories
        layout["categories"].update(
            self.categories_panel.render(self.data["categories"])
        )
        
        # Footer - help bar
        footer_text = Text()
        footer_text.append(" [q]", style=f"bold {self.colors['primary']}")
        footer_text.append("uit  ", style=self.colors["text_dim"])
        footer_text.append("[r]", style=f"bold {self.colors['primary']}")
        footer_text.append("efresh  ", style=self.colors["text_dim"])
        footer_text.append("[↑↓]", style=f"bold {self.colors['primary']}")
        footer_text.append("scroll  ", style=self.colors["text_dim"])
        footer_text.append("[1-5]", style=f"bold {self.colors['primary']}")
        footer_text.append("focus  ", style=self.colors["text_dim"])
        footer_text.append("[a]", style=f"bold {self.colors['accent']}")
        footer_text.append("i focus  ", style=self.colors["text_dim"])
        footer_text.append("[?]", style=f"bold {self.colors['primary']}")
        footer_text.append("help", style=self.colors["text_dim"])
        
        layout["footer"].update(footer_text)
        
        return layout
    
    def handle_input(self, key: str) -> bool:
        """
        Handle keyboard input.
        
        Returns:
            False if should quit, True otherwise
        """
        if key.lower() == "q":
            return False
        elif key.lower() == "r":
            self.fetch_data()
        elif key == "up":
            self.coins_panel.scroll_up()
        elif key == "down":
            self.coins_panel.scroll_down(max_items=len(self.data["coins"]))
        elif key == "1":
            self.active_panel = "coins"
        elif key == "2":
            self.active_panel = "topics"
        elif key == "3":
            self.active_panel = "creators"
        elif key == "4":
            self.active_panel = "categories"
        elif key.lower() == "a":
            self.active_panel = "ai"
        
        return True
    
    def run(self):
        """Run the dashboard in live mode."""
        self.console.clear()
        
        # Initial data fetch
        self.console.print("[bold cyan]🌙 DIASPORA[/] - Fetching initial data...")
        self.fetch_data()
        
        if self.api_status == "error":
            self.console.print("[red]Failed to connect to LunarCrush API. Check your API key.[/]")
            return
        
        layout = self.create_layout()
        
        try:
            with Live(
                self.render(layout),
                console=self.console,
                refresh_per_second=1,
                screen=True,
            ) as live:
                last_refresh = time.time()
                
                while self.running:
                    # Auto-refresh
                    if time.time() - last_refresh >= self.refresh_interval:
                        self.fetch_data()
                        last_refresh = time.time()
                    
                    # Update display
                    live.update(self.render(layout))
                    
                    # Small sleep to prevent CPU spinning
                    time.sleep(0.5)
                    
        except KeyboardInterrupt:
            pass
        finally:
            self.client.close()
            self.console.print("\n[bold cyan]🌙 DIASPORA[/] - Goodbye!")
    
    def run_once(self):
        """Run a single render (for testing)."""
        self.fetch_data()
        layout = self.create_layout()
        self.console.print(self.render(layout))


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Diaspora - LunarCrush Social Intelligence Dashboard"
    )
    parser.add_argument(
        "--config", "-c",
        help="Path to config file",
        default=None,
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run once and exit (for testing)",
    )
    
    args = parser.parse_args()
    
    dashboard = DiasporaDashboard(config_path=args.config)
    
    if args.once:
        dashboard.run_once()
    else:
        dashboard.run()


if __name__ == "__main__":
    main()
