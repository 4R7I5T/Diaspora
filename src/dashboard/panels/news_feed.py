"""
News Feed Panel
===============
Display live crypto news and top posts.
"""

from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.console import Group
from typing import List, Dict, Any

from ...utils.formatting import format_time_ago, truncate_text
from ...utils.colors import ColorScheme, get_sentiment_icon, get_network_icon


class NewsFeedPanel:
    """
    Renders the News & Posts feed showing:
    - Sentiment indicator
    - Post title/content
    - Creator
    - Time ago
    """
    
    def __init__(self, scheme: str = "neon"):
        self.scheme = scheme
        self.colors = ColorScheme.get_scheme(scheme)
        self.scroll_offset = 0
        self.visible_rows = 8
    
    def render(
        self,
        posts: List[Dict[str, Any]],
        news: List[Dict[str, Any]] = None,
        title: str = "LIVE FEED - Crypto News & Posts",
    ) -> Panel:
        """
        Render the news/posts feed.
        
        Args:
            posts: List of post data from LunarCrush API
            news: Optional list of news articles
            title: Panel title
        
        Returns:
            Rich Panel containing the feed
        """
        # Combine posts and news, sorted by time
        all_items = []
        
        for post in (posts or []):
            all_items.append({
                "type": "post",
                "sentiment": post.get("post_sentiment", 3),
                "title": post.get("post_title", ""),
                "creator": post.get("creator_name", "unknown"),
                "network": post.get("post_type", "tweet").split("-")[0],
                "time": post.get("post_created", 0),
                "link": post.get("post_link", ""),
                "interactions": post.get("interactions_24h", 0),
            })
        
        for article in (news or []):
            all_items.append({
                "type": "news",
                "sentiment": article.get("sentiment", 3),
                "title": article.get("title", ""),
                "creator": article.get("source", "News"),
                "network": "news",
                "time": article.get("published", 0),
                "link": article.get("url", ""),
            })
        
        # Sort by time (most recent first)
        all_items.sort(key=lambda x: x.get("time", 0), reverse=True)
        
        # Build feed lines
        lines = []
        visible_items = all_items[self.scroll_offset:self.scroll_offset + self.visible_rows]
        
        for item in visible_items:
            sentiment = item.get("sentiment", 3)
            sent_icon = get_sentiment_icon(sentiment * 20 if sentiment <= 5 else sentiment)
            
            title_text = truncate_text(item.get("title", "No title"), 55)
            creator = item.get("creator", "unknown")[:15]
            time_ago = format_time_ago(item.get("time", 0))
            
            # Network icon
            network = item.get("network", "")
            if network == "tweet":
                network = "twitter"
            net_icon = get_network_icon(network) if network != "news" else "📰"
            
            # Build the line
            line = Text()
            line.append(f"[{sent_icon} ", style=self.colors["text_dim"])
            
            # Sentiment score
            if sentiment <= 5:
                line.append(f"{sentiment:.1f}", style=self.colors["text"])
            else:
                line.append(f"{sentiment:.0f}", style=self.colors["text"])
            
            line.append("] ", style=self.colors["text_dim"])
            line.append(f'"{title_text}"', style=self.colors["text"])
            line.append(f" - {net_icon} ", style=self.colors["text_dim"])
            line.append(f"@{creator}", style=self.colors["secondary"])
            line.append(f"  {time_ago}", style=self.colors["text_dim"])
            
            lines.append(line)
        
        if not lines:
            lines.append(Text("No recent posts or news", style=self.colors["text_dim"]))
        
        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['primary']}]{title}[/]",
            subtitle=f"[dim][Sentiment][/]",
            border_style=self.colors["text_dim"],
            padding=(0, 1),
        )
    
    def scroll_up(self, amount: int = 1):
        """Scroll up."""
        self.scroll_offset = max(0, self.scroll_offset - amount)
    
    def scroll_down(self, amount: int = 1, max_items: int = 100):
        """Scroll down."""
        max_offset = max(0, max_items - self.visible_rows)
        self.scroll_offset = min(max_offset, self.scroll_offset + amount)
