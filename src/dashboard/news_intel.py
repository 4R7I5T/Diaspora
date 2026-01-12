"""
News Intelligence Dashboard
===========================
Aggregated news and social posts analysis.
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

from src.api import LunarCrushClient, TopicsAPI, CategoriesAPI
from src.utils.colors import ColorScheme, get_sentiment_icon, get_network_icon
from src.utils.formatting import format_time_ago, format_large_number, truncate_text
from src.utils.sparkline import generate_bar
from src.dashboard.app import DiasporaDashboard


class NewsIntelDashboard:
    """
    News intelligence dashboard.
    
    Features:
    - Aggregated crypto news
    - Top posts by engagement
    - Sentiment analysis
    - Source credibility
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self.console = Console()
        
        base = DiasporaDashboard(config_path)
        self.config = base.config
        self.client = base.client
        self.topics_api = base.topics_api
        self.categories_api = CategoriesAPI(self.client)
        
        self.scheme = "neon"
        self.colors = ColorScheme.get_scheme(self.scheme)
        
        self.data = {
            "btc_posts": [],
            "eth_posts": [],
            "sol_posts": [],
            "crypto_posts": [],
            "all_posts": [],
            "sentiment_summary": {},
        }
        
        self.last_update = None
        self.scroll_offset = 0
        self.running = True
    
    def fetch_data(self):
        """Fetch news and posts data."""
        try:
            all_posts = []
            
            # Fetch posts from major crypto topics (last 2 days only to ensure freshness)
            topics = ["bitcoin", "ethereum", "solana", "crypto"]
            start_ts = int(time.time()) - (86400 * 2)  # Last 48 hours
            
            for topic in topics:
                try:
                    # Pass start timestamp to filter for recent posts
                    result = self.topics_api.get_posts(topic, start=start_ts)
                    posts = result.get("data", [])
                    
                    # Tag posts with topic
                    for p in posts:
                        p["source_topic"] = topic
                    
                    self.data[f"{topic.replace(' ', '_')}_posts"] = posts[:10]
                    all_posts.extend(posts)
                except:
                    pass
            
            # Sort all posts by interactions
            all_posts.sort(key=lambda x: x.get("interactions_24h", 0), reverse=True)
            self.data["all_posts"] = all_posts[:50]
            
            # Calculate sentiment summary
            sentiments = [p.get("post_sentiment", 3) for p in all_posts if p.get("post_sentiment")]
            if sentiments:
                avg_sentiment = sum(sentiments) / len(sentiments)
                bullish = sum(1 for s in sentiments if s >= 3.5)
                bearish = sum(1 for s in sentiments if s < 2.5)
                neutral = len(sentiments) - bullish - bearish
                
                self.data["sentiment_summary"] = {
                    "average": avg_sentiment,
                    "bullish": bullish,
                    "bearish": bearish,
                    "neutral": neutral,
                    "total": len(sentiments),
                }
            
            self.last_update = datetime.now()
            
        except Exception as e:
            self.console.print(f"[red]Error:[/] {e}")
    
    def render_all_posts(self) -> Panel:
        """Render all posts feed with enhanced metrics."""
        lines = []

        term_height = self.console.size.height
        term_width = self.console.size.width
        visible_rows = max(10, term_height - 6)

        visible_posts = self.data["all_posts"][self.scroll_offset:self.scroll_offset + visible_rows]

        # Find max interactions for bar scaling
        max_int = max((p.get("interactions_24h", 0) or 0 for p in self.data["all_posts"]), default=1)

        for post in visible_posts:
            sentiment = post.get("post_sentiment", 3) or 3
            interactions = post.get("interactions_24h", 0) or 0
            topic = post.get("source_topic", "crypto")[:6]

            # Dynamic title length based on terminal width
            title_max = max(30, min(60, term_width - 50))
            title = truncate_text(post.get("post_title", "No title"), title_max)
            creator = post.get("creator_name", "unknown")[:10]
            time_ago = format_time_ago(post.get("post_created", 0))

            # Post type icon
            post_type = post.get("post_type", "").split("-")[0]
            icon = get_network_icon(post_type if post_type else "twitter")

            # Sentiment icon (scale 1-5 to 0-100)
            sent_icon = get_sentiment_icon(sentiment * 20)

            # Engagement bar
            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 4)

            line = Text()
            line.append(f"{sent_icon} ", style=self.colors["text"])
            line.append(f"{topic:6} ", style=self.colors["accent"])
            line.append(f"{icon} ", style=self.colors["secondary"])
            line.append(f'"{title}" ', style=self.colors["text"])
            line.append(f"@{creator:10} ", style=self.colors["secondary"])
            line.append(f"{int_bar}", style=self.colors["primary"])
            line.append(f"{format_large_number(interactions):>6} ", style=self.colors["primary"])
            line.append(f"{time_ago}", style=self.colors["text_dim"])

            lines.append(line)

        if not lines:
            lines.append(Text("Loading posts...", style=self.colors["text_dim"]))

        scroll_info = f" [{self.scroll_offset + 1}-{min(self.scroll_offset + visible_rows, len(self.data['all_posts']))}/{len(self.data['all_posts'])}]"

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['primary']}]📰 LIVE CRYPTO FEED{scroll_info}[/]",
            subtitle="[dim]Sorted by engagement[/]",
            border_style=self.colors["text_dim"],
        )
    
    def render_sentiment_summary(self) -> Panel:
        """Render sentiment analysis summary."""
        summary = self.data.get("sentiment_summary", {})
        
        if not summary:
            return Panel(Text("Analyzing sentiment...", style=self.colors["text_dim"]))
        
        avg = summary.get("average", 3)
        bullish = summary.get("bullish", 0)
        bearish = summary.get("bearish", 0)
        neutral = summary.get("neutral", 0)
        total = summary.get("total", 1)
        
        # Overall mood
        if avg >= 3.5:
            mood = "🟢 BULLISH"
            mood_style = self.colors["bullish"]
        elif avg <= 2.5:
            mood = "🔴 BEARISH"
            mood_style = self.colors["bearish"]
        else:
            mood = "🟡 NEUTRAL"
            mood_style = self.colors["neutral"]
        
        lines = [
            Text(f"  Overall: ", style=self.colors["text_dim"]).append(mood, style=mood_style),
            Text(f"  Score: {avg:.2f}/5.0", style=self.colors["text"]),
            Text(),
            Text(f"  🟢 Bullish: {bullish} ({bullish/total*100:.0f}%)", style=self.colors["bullish"]),
            Text(f"  🟡 Neutral: {neutral} ({neutral/total*100:.0f}%)", style=self.colors["neutral"]),
            Text(f"  🔴 Bearish: {bearish} ({bearish/total*100:.0f}%)", style=self.colors["bearish"]),
            Text(),
            Text(f"  Total: {total} posts analyzed", style=self.colors["text_dim"]),
        ]
        
        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['accent']}]💭 SENTIMENT ANALYSIS[/]",
            border_style=self.colors["accent"],
        )
    
    def render_btc_posts(self) -> Panel:
        """Render Bitcoin-specific posts with enhanced metrics."""
        lines = []

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 3
        visible_rows = max(5, panel_height - 4)

        btc_posts = self.data.get("btc_posts", [])
        max_int = max((p.get("interactions_24h", 0) or 0 for p in btc_posts), default=1)

        for post in btc_posts[:visible_rows]:
            title = truncate_text(post.get("post_title", "No title"), 35)
            sentiment = post.get("post_sentiment", 3) or 3
            interactions = post.get("interactions_24h", 0) or 0
            time_ago = format_time_ago(post.get("post_created", 0))

            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 3)

            line = Text()
            line.append(get_sentiment_icon(sentiment * 20))
            line.append(f" {title} ", style=self.colors["text"])
            line.append(f"{int_bar}", style="#f7931a")
            line.append(f" {time_ago}", style=self.colors["text_dim"])
            lines.append(line)

        if not lines:
            lines.append(Text("No BTC posts", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold #f7931a]₿ BITCOIN ({len(btc_posts)})[/]",
            border_style="#f7931a",
        )

    def render_eth_posts(self) -> Panel:
        """Render Ethereum-specific posts with enhanced metrics."""
        lines = []

        term_height = self.console.size.height
        panel_height = (term_height - 4) // 3
        visible_rows = max(5, panel_height - 4)

        eth_posts = self.data.get("ethereum_posts", [])
        max_int = max((p.get("interactions_24h", 0) or 0 for p in eth_posts), default=1)

        for post in eth_posts[:visible_rows]:
            title = truncate_text(post.get("post_title", "No title"), 35)
            sentiment = post.get("post_sentiment", 3) or 3
            interactions = post.get("interactions_24h", 0) or 0
            time_ago = format_time_ago(post.get("post_created", 0))

            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 3)

            line = Text()
            line.append(get_sentiment_icon(sentiment * 20))
            line.append(f" {title} ", style=self.colors["text"])
            line.append(f"{int_bar}", style="#627eea")
            line.append(f" {time_ago}", style=self.colors["text_dim"])
            lines.append(line)

        if not lines:
            lines.append(Text("No ETH posts", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold #627eea]Ξ ETHEREUM ({len(eth_posts)})[/]",
            border_style="#627eea",
        )
    
    def render_header(self) -> Panel:
        """Render header with sentiment overview."""
        header = Text()
        header.append("📰 ", style=self.colors["primary"])
        header.append("NEWS INTELLIGENCE", style=f"bold {self.colors['primary']}")
        header.append(" │ ", style=self.colors["text_dim"])

        # Sentiment summary in header
        summary = self.data.get("sentiment_summary", {})
        if summary:
            avg = summary.get("average", 3)
            bullish = summary.get("bullish", 0)
            bearish = summary.get("bearish", 0)

            if avg >= 3.5:
                mood_icon = "🟢"
                mood_style = self.colors["bullish"]
            elif avg <= 2.5:
                mood_icon = "🔴"
                mood_style = self.colors["bearish"]
            else:
                mood_icon = "🟡"
                mood_style = self.colors["neutral"]

            header.append(f"{mood_icon} ", style=mood_style)
            header.append(f"🟢{bullish} ", style=self.colors["bullish"])
            header.append(f"🔴{bearish}", style=self.colors["bearish"])
            header.append(" │ ", style=self.colors["text_dim"])

        # Topic counts
        btc_count = len(self.data.get("btc_posts", []))
        eth_count = len(self.data.get("ethereum_posts", []))
        header.append(f"₿{btc_count} ", style="#f7931a")
        header.append(f"Ξ{eth_count}", style="#627eea")

        header.append(" │ ", style=self.colors["text_dim"])
        header.append(f"{len(self.data['all_posts'])} total", style=self.colors["text_dim"])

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
            Layout(name="feed", ratio=2),
            Layout(name="sidebar", ratio=1),
        )
        
        layout["sidebar"].split_column(
            Layout(name="sentiment"),
            Layout(name="btc"),
            Layout(name="eth"),
        )
        
        return layout
    
    def render(self, layout: Layout) -> Layout:
        """Render all panels."""
        layout["header"].update(self.render_header())
        layout["feed"].update(self.render_all_posts())
        layout["sentiment"].update(self.render_sentiment_summary())
        layout["btc"].update(self.render_btc_posts())
        layout["eth"].update(self.render_eth_posts())
        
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
        self.console.print("[bold cyan]📰 NEWS INTELLIGENCE[/] - Loading...")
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
    dashboard = NewsIntelDashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
