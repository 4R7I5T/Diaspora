"""
Diaspora Dashboard Launcher
===========================
Unified launcher for all dashboard views.
"""

import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt

# Ensure imports work
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


DASHBOARDS = {
    "1": ("main", "Main Dashboard", "Top 100 coins, topics, creators, categories"),
    "2": ("alpha", "Alpha Hunter", "Momentum detection, divergence signals"),
    "3": ("stocks", "Stocks Social", "Stock social intelligence"),
    "4": ("creators", "Creator Intel", "Influencer analysis"),
    "5": ("watchlist", "Watchlist", "Track favorite coins"),
    "6": ("news", "News Intel", "Aggregated news & sentiment"),
    "7": ("streams", "Data Streams", "5-column live trades, liqs, funding, social"),
}


def show_menu():
    """Display dashboard selection menu."""
    console = Console()
    console.clear()
    
    # Header
    header = Text()
    header.append("🌙 ", style="bold cyan")
    header.append("DIASPORA", style="bold cyan")
    header.append(" - LunarCrush Social Intelligence Suite\n\n", style="dim")
    
    console.print(Panel(header, border_style="cyan"))
    
    console.print("\n[bold]Select a Dashboard:[/]\n")
    
    for key, (_, name, desc) in DASHBOARDS.items():
        console.print(f"  [bold cyan]{key}[/] │ [bold]{name}[/]")
        console.print(f"      [dim]{desc}[/]\n")
    
    console.print("  [bold red]q[/] │ [bold]Quit[/]\n")


def launch_dashboard(choice: str):
    """Launch the selected dashboard."""
    if choice == "1" or choice == "main":
        from src.dashboard.app import main
        main()
    elif choice == "2" or choice == "alpha":
        from src.dashboard.alpha_hunter import main
        main()
    elif choice == "3" or choice == "stocks":
        from src.dashboard.stocks_dashboard import main
        main()
    elif choice == "4" or choice == "creators":
        from src.dashboard.creator_intel import main
        main()
    elif choice == "5" or choice == "watchlist":
        from src.dashboard.watchlist import main
        main()
    elif choice == "6" or choice == "news":
        from src.dashboard.news_intel import main
        main()
    elif choice == "7" or choice == "streams":
        from src.dashboard.data_streams import main
        main()
    else:
        print(f"Unknown dashboard: {choice}")
        sys.exit(1)


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Diaspora Dashboard Suite")
    parser.add_argument(
        "dashboard",
        nargs="?",
        choices=["main", "alpha", "stocks", "creators", "watchlist", "news", "streams",
                 "1", "2", "3", "4", "5", "6", "7"],
        help="Dashboard to launch directly (skip menu)"
    )
    
    args = parser.parse_args()
    
    # If dashboard specified, launch directly
    if args.dashboard:
        launch_dashboard(args.dashboard)
        return
    
    # Otherwise show menu
    console = Console()
    
    while True:
        show_menu()
        
        choice = Prompt.ask(
            "[bold]Enter choice[/]",
            choices=["1", "2", "3", "4", "5", "6", "7", "q"],
            default="1"
        )
        
        if choice.lower() == "q":
            console.print("\n[bold cyan]🌙 Goodbye![/]\n")
            break
        
        launch_dashboard(choice)


if __name__ == "__main__":
    main()
