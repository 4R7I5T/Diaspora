"""
Topics Panel
============
Display trending social topics.
"""

from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from typing import List, Dict, Any

from ...utils.formatting import format_large_number, format_rank_change
from ...utils.colors import ColorScheme
from ...utils.sparkline import generate_bar


class TopicsPanel:
    """
    Renders the Trending Topics panel showing:
    - Topic rank with movement
    - Topic name
    - Contributors count
    - Posts count
    - Interactions
    """

    def __init__(self, scheme: str = "neon"):
        self.scheme = scheme
        self.colors = ColorScheme.get_scheme(scheme)
        self.scroll_offset = 0
        self.visible_rows = 10

    def render(
        self,
        topics: List[Dict[str, Any]],
        title: str = "TRENDING TOPICS",
        show_crypto_only: bool = False,
    ) -> Panel:
        """
        Render the topics table.

        Args:
            topics: List of topic data from LunarCrush API
            title: Panel title
            show_crypto_only: Filter to crypto-related topics

        Returns:
            Rich Panel containing the topics table
        """
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['secondary']}",
            border_style=self.colors["text_dim"],
            expand=True,
            padding=(0, 1),
            box=None,
        )

        # Define columns - optimized for space
        table.add_column("#", justify="right", width=3)
        table.add_column("Δ", justify="center", width=2)
        table.add_column("Topic", width=16)
        table.add_column("Users", justify="right", width=6)
        table.add_column("Engagement", justify="left", width=14)

        visible_topics = topics[self.scroll_offset:self.scroll_offset + self.visible_rows]

        # Calculate max interactions for bar scaling
        max_int = max((t.get("interactions_24h", 0) or 0 for t in topics), default=1)

        for i, topic in enumerate(visible_topics):
            rank = topic.get("topic_rank", i + 1)
            prev_rank = topic.get("topic_rank_1h_previous", rank) or rank

            # Rank change indicator with magnitude
            diff = prev_rank - rank
            if diff > 0:
                if diff >= 10:
                    change = Text(f"▲▲", style=f"bold {self.colors['bullish']}")
                else:
                    change = Text("▲", style=self.colors["bullish"])
            elif diff < 0:
                if diff <= -10:
                    change = Text(f"▼▼", style=f"bold {self.colors['bearish']}")
                else:
                    change = Text("▼", style=self.colors["bearish"])
            else:
                change = Text("─", style=self.colors["text_dim"])

            # Topic name with styling
            topic_name = topic.get("title", topic.get("topic", "Unknown"))
            topic_text = Text(topic_name[:16])

            # Highlight crypto topics
            crypto_keywords = ["bitcoin", "btc", "ethereum", "eth", "crypto", "solana", "defi", "nft", "web3"]
            if any(kw in topic_name.lower() for kw in crypto_keywords):
                topic_text.stylize(f"bold {self.colors['accent']}")

            # Engagement with bar
            interactions = topic.get("interactions_24h", 0) or 0
            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 5)

            table.add_row(
                str(rank),
                change,
                topic_text,
                format_large_number(topic.get("num_contributors", 0)),
                Text(f"{int_bar}{format_large_number(interactions)}", style=self.colors["primary"]),
            )

        # Scroll indicator
        scroll_info = ""
        if len(topics) > self.visible_rows:
            scroll_info = f" [{self.scroll_offset + 1}-{min(self.scroll_offset + self.visible_rows, len(topics))}/{len(topics)}]"

        return Panel(
            table,
            title=f"[bold {self.colors['secondary']}]{title}{scroll_info}[/]",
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
