"""
AI Focus Panel
==============
Display AI-related topics and creators.
"""

from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.console import Group
from rich.columns import Columns
from typing import List, Dict, Any

from ...utils.formatting import format_large_number
from ...utils.colors import ColorScheme, get_network_icon


class AIFocusPanel:
    """
    Renders AI-focused panels showing:
    - AI Topic trends
    - AI-related creators
    - AI coin performance
    """
    
    AI_KEYWORDS = [
        "ai", "artificial intelligence", "machine learning", "gpt",
        "llm", "chatgpt", "openai", "claude", "gemini", "copilot",
        "neural", "deep learning"
    ]
    
    def __init__(self, scheme: str = "neon"):
        self.scheme = scheme
        self.colors = ColorScheme.get_scheme(scheme)
    
    def render_ai_topics(
        self,
        topics: List[Dict[str, Any]],
        title: str = "🤖 AI TOPICS",
    ) -> Panel:
        """Render AI-related topics."""
        # Filter for AI topics
        ai_topics = [
            t for t in topics
            if any(kw in t.get("topic", "").lower() for kw in self.AI_KEYWORDS)
        ][:8]
        
        lines = []
        for i, topic in enumerate(ai_topics):
            rank = topic.get("topic_rank", i + 1)
            name = topic.get("title", topic.get("topic", "Unknown"))[:25]
            interactions = format_large_number(topic.get("interactions_24h", 0))
            
            line = Text()
            line.append(f"{rank:>3}. ", style=self.colors["text_dim"])
            line.append(f"{name}", style=self.colors["accent"])
            line.append(f" │ {interactions}", style=self.colors["text_dim"])
            lines.append(line)
        
        if not lines:
            lines.append(Text("No AI topics in top trends", style=self.colors["text_dim"]))
        
        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['accent']}]{title}[/]",
            border_style=self.colors["accent"],
            padding=(0, 1),
        )
    
    def render_ai_creators(
        self,
        creators: List[Dict[str, Any]],
        title: str = "🤖 AI CREATORS",
    ) -> Panel:
        """Render AI-focused creators."""
        # This would ideally filter by topic_influence, but we show top overall for now
        lines = []
        for i, creator in enumerate(creators[:8]):
            network = creator.get("creator_network", "twitter")
            icon = get_network_icon(network)
            name = creator.get("creator_display_name", creator.get("creator_name", "unknown"))[:20]
            interactions = format_large_number(creator.get("interactions_24h", 0))
            
            line = Text()
            line.append(f"{icon} ", style=self.colors["text"])
            line.append(f"{name}", style=self.colors["secondary"])
            line.append(f" │ {interactions}/24h", style=self.colors["text_dim"])
            lines.append(line)
        
        if not lines:
            lines.append(Text("No creators loaded", style=self.colors["text_dim"]))
        
        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['secondary']}]{title}[/]",
            border_style=self.colors["secondary"],
            padding=(0, 1),
        )
    
    def render_ai_coins(
        self,
        coins: List[Dict[str, Any]],
        title: str = "🤖 AI COINS",
    ) -> Panel:
        """Render AI-category coins."""
        # Filter for AI category coins
        ai_coins = [
            c for c in coins
            if "ai" in (c.get("categories", "") or "").lower()
        ][:8]
        
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['accent']}",
            border_style=self.colors["text_dim"],
            expand=True,
            padding=(0, 1),
        )
        
        table.add_column("Symbol", width=6)
        table.add_column("Price", justify="right", width=10)
        table.add_column("24h", justify="right", width=7)
        table.add_column("GSc", justify="right", width=4)
        
        for coin in ai_coins:
            symbol = coin.get("symbol", "???")
            price = coin.get("price", 0)
            change = coin.get("percent_change_24h", 0)
            galaxy = coin.get("galaxy_score", 0)
            
            change_style = self.colors["bullish"] if change > 0 else self.colors["bearish"]
            
            # Format price
            if price < 0.01:
                price_str = f"${price:.6f}"
            elif price < 1:
                price_str = f"${price:.4f}"
            else:
                price_str = f"${price:.2f}"
            
            table.add_row(
                Text(symbol, style=f"bold {self.colors['primary']}"),
                price_str,
                Text(f"{change:+.1f}%", style=change_style),
                f"{galaxy:.0f}",
            )
        
        if not ai_coins:
            return Panel(
                Text("No AI coins in top 100", style=self.colors["text_dim"]),
                title=f"[bold {self.colors['accent']}]{title}[/]",
                border_style=self.colors["accent"],
            )
        
        return Panel(
            table,
            title=f"[bold {self.colors['accent']}]{title}[/]",
            border_style=self.colors["accent"],
            padding=(0, 1),
        )
    
    def render_combined(
        self,
        topics: List[Dict[str, Any]],
        creators: List[Dict[str, Any]],
        coins: List[Dict[str, Any]],
    ) -> Panel:
        """Render combined AI focus view."""
        # Create side-by-side panels
        topic_content = self.render_ai_topics(topics)
        creator_content = self.render_ai_creators(creators)
        
        return Panel(
            Columns([topic_content, creator_content], equal=True),
            title=f"[bold {self.colors['accent']}]🤖 AI FOCUS[/]",
            border_style=self.colors["accent"],
        )
