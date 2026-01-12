"""
Creators Panel
==============
Display top social creators/influencers.
"""

from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from typing import List, Dict, Any

from ...utils.formatting import format_large_number
from ...utils.colors import ColorScheme, get_network_icon, get_network_color
from ...utils.sparkline import generate_bar


class CreatorsPanel:
    """
    Renders the Hot Creators panel showing:
    - Creator rank
    - Network icon (Twitter, YouTube, etc.)
    - Display name and handle
    - Follower count
    - 24h interactions
    """

    def __init__(self, scheme: str = "neon"):
        self.scheme = scheme
        self.colors = ColorScheme.get_scheme(scheme)
        self.scroll_offset = 0
        self.visible_rows = 8

    def render(
        self,
        creators: List[Dict[str, Any]],
        title: str = "HOT CREATORS",
    ) -> Panel:
        """
        Render the creators table.

        Args:
            creators: List of creator data from LunarCrush API
            title: Panel title

        Returns:
            Rich Panel containing the creators table
        """
        table = Table(
            show_header=True,
            header_style=f"bold {self.colors['accent']}",
            border_style=self.colors["text_dim"],
            expand=True,
            padding=(0, 1),
            box=None,
        )

        # Define columns - optimized for space
        table.add_column("#", justify="right", width=3)
        table.add_column("", width=2)  # Network icon
        table.add_column("Creator", width=14)
        table.add_column("Flwrs", justify="right", width=6)
        table.add_column("Engagement", justify="left", width=14)

        visible_creators = creators[self.scroll_offset:self.scroll_offset + self.visible_rows]

        # Calculate max interactions for bar scaling
        max_int = max((c.get("interactions_24h", 0) or 0 for c in creators), default=1)

        for i, creator in enumerate(visible_creators):
            rank = creator.get("creator_rank", i + 1)

            # Network icon
            network = creator.get("creator_network", "twitter")
            icon = get_network_icon(network)

            # Creator name
            display_name = creator.get("creator_display_name", "")
            handle = creator.get("creator_name", "unknown")

            if display_name and display_name != handle:
                name_text = Text(f"{display_name[:14]}")
            else:
                name_text = Text(f"@{handle[:14]}")

            name_text.stylize(get_network_color(network, self.scheme))

            # Followers
            followers = format_large_number(creator.get("creator_followers", 0))

            # Interactions with bar
            interactions = creator.get("interactions_24h", 0) or 0
            int_pct = (interactions / max_int * 100) if max_int > 0 else 0
            int_bar = generate_bar(int_pct, 100, 5)

            table.add_row(
                str(rank),
                icon,
                name_text,
                followers,
                Text(f"{int_bar}{format_large_number(interactions)}", style=self.colors["primary"]),
            )

        # Scroll indicator
        scroll_info = ""
        if len(creators) > self.visible_rows:
            scroll_info = f" [{self.scroll_offset + 1}-{min(self.scroll_offset + self.visible_rows, len(creators))}/{len(creators)}]"

        return Panel(
            table,
            title=f"[bold {self.colors['accent']}]{title}{scroll_info}[/]",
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
