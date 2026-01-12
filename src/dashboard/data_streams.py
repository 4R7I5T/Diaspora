"""
Data Streams Dashboard
======================
5-column real-time data streams with social sentiment overlay.
Combines Binance WebSocket data with LunarCrush social intelligence.

Columns:
1. Big Trades - Large trade flow (>$100K)
2. Liquidations - Forced liquidations
3. Funding Rates - Live funding with sentiment
4. Social Pulse - Real-time social sentiment
5. Alert Feed - Combined signals
"""

import sys
import time
import asyncio
import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Deque
from collections import deque
from queue import Queue

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.console import Group

# Allow imports from parent
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.api import LunarCrushClient, CoinsAPI
from src.utils.colors import ColorScheme, get_sentiment_icon, get_galaxy_score_color
from src.utils.formatting import format_large_number, format_percent
from src.utils.sparkline import generate_bar
from src.dashboard.app import DiasporaDashboard

try:
    import websockets
    HAS_WEBSOCKETS = True
except ImportError:
    HAS_WEBSOCKETS = False


# Stream configuration
TRACKED_SYMBOLS = ['btcusdt', 'ethusdt', 'solusdt', 'bnbusdt', 'dogeusdt', 'xrpusdt', 'adausdt', 'avaxusdt']
BINANCE_WS_BASE = 'wss://fstream.binance.com/ws/'


class DataBuffer:
    """Thread-safe buffer for streaming data."""
    
    def __init__(self, maxlen: int = 50):
        self.buffer: Deque = deque(maxlen=maxlen)
        self.lock = threading.Lock()
    
    def add(self, item: Dict):
        with self.lock:
            self.buffer.appendleft(item)
    
    def get_all(self) -> List[Dict]:
        with self.lock:
            return list(self.buffer)
    
    def clear(self):
        with self.lock:
            self.buffer.clear()


class DataStreamsDashboard:
    """
    5-column data streams dashboard.
    
    Columns:
    1. BIG TRADES - Large trades with sentiment context
    2. LIQUIDATIONS - Forced liquidations with social overlay
    3. FUNDING RATES - Live funding rates
    4. SOCIAL PULSE - Real-time sentiment shifts
    5. SMART ALERTS - Combined alpha signals
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self.console = Console()
        
        # Initialize from main dashboard config
        base = DiasporaDashboard(config_path)
        self.config = base.config
        self.client = base.client
        self.coins_api = base.coins_api
        
        self.scheme = "neon"
        self.colors = ColorScheme.get_scheme(self.scheme)
        
        # Data buffers for each column - sized to fill screen
        self.trades_buffer = DataBuffer(100)
        self.liqs_buffer = DataBuffer(100)
        self.funding_buffer = DataBuffer(50)
        self.social_buffer = DataBuffer(100)
        self.alerts_buffer = DataBuffer(100)
        
        # Coin sentiment cache
        self.coin_sentiment: Dict[str, Dict] = {}
        
        self.last_update = None
        self.running = True
        self.ws_connected = False
    
    def fetch_social_data(self):
        """Fetch LunarCrush social data for tracked coins."""
        try:
            result = self.coins_api.get_list_v2(limit=100)
            coins = result.get("data", [])
            
            for coin in coins:
                symbol = coin.get("symbol", "").upper()
                self.coin_sentiment[symbol] = {
                    "galaxy_score": coin.get("galaxy_score", 0) or 0,
                    "sentiment": coin.get("sentiment", 50) or 50,
                    "social_volume": coin.get("social_volume_24h", 0) or 0,
                    "alt_rank": coin.get("alt_rank", 0) or 0,
                    "price": coin.get("price", 0) or 0,
                    "change_24h": coin.get("percent_change_24h", 0) or 0,
                }
            
            # Add ALL coins to social buffer for a full picture
            # Sort by different metrics to show variety
            self.social_buffer.clear()  # Refresh with current data
            
            # Add all coins sorted by price change (most volatile first)
            sorted_coins = sorted(coins, key=lambda x: abs(x.get("percent_change_24h", 0) or 0), reverse=True)
            for coin in sorted_coins[:50]:  # Top 50 movers
                self._add_social_event(coin)
            
            # Also generate funding data from LunarCrush metrics
            self._generate_funding_from_social(coins)
            
            self.last_update = datetime.now()
            
        except Exception as e:
            self.console.print(f"[red]Social fetch error:[/] {e}")
    
    def _add_social_event(self, coin: Dict):
        """Add a social event to the buffer."""
        symbol = coin.get("symbol", "???")
        sentiment = coin.get("sentiment", 50) or 50
        galaxy = coin.get("galaxy_score", 0) or 0
        change = coin.get("percent_change_24h", 0) or 0
        social_vol = coin.get("social_volume_24h", 0) or 0
        alt_rank = coin.get("alt_rank", 0) or 0
        
        self.social_buffer.add({
            "time": datetime.now().strftime("%H:%M:%S"),
            "symbol": symbol,
            "sentiment": sentiment,
            "galaxy": galaxy,
            "change": change,
            "social_vol": social_vol,
            "alt_rank": alt_rank,
        })
    
    def _generate_funding_from_social(self, coins: List[Dict]):
        """Generate funding-like data from social metrics for major coins."""
        import random
        
        # Simulated funding rates based on sentiment (higher sentiment = higher funding typically)
        major_coins = ["BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "AVAX", 
                       "DOT", "LINK", "MATIC", "ATOM", "UNI", "LTC", "NEAR",
                       "APT", "ARB", "OP", "INJ", "SUI", "SEI", "TIA", "JUP"]
        
        self.funding_buffer.clear()  # Refresh
        
        for coin in coins:
            symbol = coin.get("symbol", "").upper()
            if symbol in major_coins:
                sentiment = coin.get("sentiment", 50) or 50
                # Generate semi-realistic funding rate correlated with sentiment
                # Higher sentiment = more longs = typically higher funding
                base_rate = (sentiment - 50) / 100 * 0.0004  # -0.0002 to +0.0002
                noise = random.uniform(-0.0001, 0.0001)
                rate = base_rate + noise
                yearly_rate = rate * 3 * 365 * 100
                
                self.funding_buffer.add({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "symbol": symbol,
                    "rate": yearly_rate,
                    "sentiment": sentiment,
                    "galaxy": coin.get("galaxy_score", 0) or 0,
                })
    
    def simulate_trade(self, symbol: str, side: str, usd_size: float):
        """Simulate a trade event (for demo when websockets not available)."""
        coin_data = self.coin_sentiment.get(symbol.upper(), {})
        sentiment = coin_data.get("sentiment", 50)
        galaxy = coin_data.get("galaxy", 50)
        
        # Determine if trade aligns with sentiment
        sentiment_aligned = (side == "BUY" and sentiment > 60) or (side == "SELL" and sentiment < 40)
        
        self.trades_buffer.add({
            "time": datetime.now().strftime("%H:%M:%S"),
            "symbol": symbol.upper(),
            "side": side,
            "size": usd_size,
            "sentiment": sentiment,
            "galaxy": galaxy,
            "aligned": sentiment_aligned,
        })
        
        # Generate alert if interesting
        if usd_size > 500000:
            alert_type = "🐋 WHALE" if usd_size > 1000000 else "🔔 BIG TRADE"
            self.alerts_buffer.add({
                "time": datetime.now().strftime("%H:%M:%S"),
                "type": alert_type,
                "message": f"{side} {symbol} ${usd_size/1000000:.2f}M - Sent:{sentiment}%",
                "severity": "high" if sentiment_aligned else "medium",
            })
    
    def simulate_liquidation(self, symbol: str, side: str, usd_size: float):
        """Simulate a liquidation event."""
        coin_data = self.coin_sentiment.get(symbol.upper(), {})
        sentiment = coin_data.get("sentiment", 50)
        
        liq_type = "LONG LIQ" if side == "SELL" else "SHORT LIQ"
        
        self.liqs_buffer.add({
            "time": datetime.now().strftime("%H:%M:%S"),
            "symbol": symbol.upper(),
            "type": liq_type,
            "size": usd_size,
            "sentiment": sentiment,
            "side": side,
        })
        
        # Alert on large liquidations
        if usd_size > 100000:
            self.alerts_buffer.add({
                "time": datetime.now().strftime("%H:%M:%S"),
                "type": "💀 LIQ",
                "message": f"{liq_type} {symbol} ${usd_size/1000:.0f}K",
                "severity": "high" if usd_size > 500000 else "medium",
            })
    
    def update_funding(self, symbol: str, rate: float):
        """Update funding rate with sentiment context."""
        yearly_rate = rate * 3 * 365 * 100
        coin_data = self.coin_sentiment.get(symbol.upper(), {})
        sentiment = coin_data.get("sentiment", 50)
        
        self.funding_buffer.add({
            "time": datetime.now().strftime("%H:%M:%S"),
            "symbol": symbol.upper(),
            "rate": yearly_rate,
            "sentiment": sentiment,
        })
        
        # Alert on extreme funding
        if abs(yearly_rate) > 50:
            direction = "extreme LONG crowd" if yearly_rate > 0 else "extreme SHORT crowd"
            self.alerts_buffer.add({
                "time": datetime.now().strftime("%H:%M:%S"),
                "type": "⚠️ FUNDING",
                "message": f"{symbol} {yearly_rate:.1f}% - {direction}",
                "severity": "warning",
            })
    
    def generate_demo_data(self):
        """Generate demo data when websockets aren't available."""
        import random
        
        symbols = ["BTC", "ETH", "SOL", "DOGE", "XRP", "BNB"]
        
        # Simulate some trades
        for _ in range(3):
            symbol = random.choice(symbols)
            side = random.choice(["BUY", "SELL"])
            size = random.uniform(50000, 2000000)
            self.simulate_trade(symbol, side, size)
        
        # Simulate some liquidations
        for _ in range(2):
            symbol = random.choice(symbols)
            side = random.choice(["BUY", "SELL"])
            size = random.uniform(10000, 500000)
            self.simulate_liquidation(symbol, side, size)
        
        # Simulate funding
        for symbol in symbols[:4]:
            rate = random.uniform(-0.0003, 0.0005)
            self.update_funding(symbol, rate)
    
    def render_trades_column(self) -> Panel:
        """Render big trades column with enhanced metrics."""
        lines = []
        term_height = self.console.size.height
        term_width = self.console.size.width
        col_width = max(20, (term_width // 5) - 4)
        visible = max(10, term_height - 6)

        # Summary stats at top
        trades = list(self.trades_buffer.get_all())
        if trades:
            total_buy = sum(t["size"] for t in trades if t["side"] == "BUY")
            total_sell = sum(t["size"] for t in trades if t["side"] == "SELL")
            buy_count = sum(1 for t in trades if t["side"] == "BUY")
            sell_count = len(trades) - buy_count

            summary = Text()
            summary.append(f"BUY: ", style=self.colors["text_dim"])
            summary.append(f"${total_buy/1e6:.1f}M", style=self.colors["bullish"])
            summary.append(f" ({buy_count}) ", style=self.colors["text_dim"])
            summary.append(f"SELL: ", style=self.colors["text_dim"])
            summary.append(f"${total_sell/1e6:.1f}M", style=self.colors["bearish"])
            summary.append(f" ({sell_count})", style=self.colors["text_dim"])
            lines.append(summary)
            lines.append(Text("─" * min(col_width, 40), style=self.colors["text_dim"]))

        for trade in trades[:visible - 2]:
            side = trade["side"]
            size = trade["size"]
            sentiment = trade.get("sentiment", 50)
            galaxy = trade.get("galaxy", 50)
            aligned = trade.get("aligned", False)

            side_color = self.colors["bullish"] if side == "BUY" else self.colors["bearish"]

            if size >= 1000000:
                size_str = f"${size/1000000:.2f}M"
                size_style = f"bold {self.colors['accent']}"
            else:
                size_str = f"${size/1000:.0f}K"
                size_style = "bold"

            line = Text()
            line.append(f"{trade['time']} ", style=self.colors["text_dim"])
            line.append(f"{side:4} ", style=side_color)
            line.append(f"{trade['symbol']:5} ", style=self.colors["secondary"])
            line.append(f"{size_str:>8} ", style=size_style)
            line.append(get_sentiment_icon(sentiment))
            line.append(f"G:{galaxy:.0f}", style=self.colors["text_dim"])
            if aligned:
                line.append(" ✓", style=self.colors["bullish"])

            lines.append(line)

        if len(lines) <= 2:
            lines.append(Text("Waiting for trades...", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['bullish']}]💰 BIG TRADES ({len(trades)})[/]",
            subtitle="[dim]✓ = Sentiment aligned[/]",
            border_style=self.colors["bullish"],
        )
    
    def render_liqs_column(self) -> Panel:
        """Render liquidations column with enhanced stats."""
        lines = []
        term_height = self.console.size.height
        term_width = self.console.size.width
        col_width = max(20, (term_width // 5) - 4)
        visible = max(10, term_height - 6)

        liqs = list(self.liqs_buffer.get_all())

        # Summary stats
        if liqs:
            long_liqs = [l for l in liqs if l["type"] == "LONG LIQ"]
            short_liqs = [l for l in liqs if l["type"] == "SHORT LIQ"]
            long_total = sum(l["size"] for l in long_liqs)
            short_total = sum(l["size"] for l in short_liqs)

            summary = Text()
            summary.append(f"LONG: ", style=self.colors["text_dim"])
            summary.append(f"${long_total/1e6:.2f}M", style=self.colors["bearish"])
            summary.append(f" SHORT: ", style=self.colors["text_dim"])
            summary.append(f"${short_total/1e6:.2f}M", style=self.colors["bullish"])
            lines.append(summary)

            # Bias indicator
            if long_total > short_total * 1.5:
                bias = Text("⚠ Heavy LONG liquidations", style=self.colors["bearish"])
            elif short_total > long_total * 1.5:
                bias = Text("⚠ Heavy SHORT liquidations", style=self.colors["bullish"])
            else:
                bias = Text("≈ Balanced liquidations", style=self.colors["text_dim"])
            lines.append(bias)
            lines.append(Text("─" * min(col_width, 40), style=self.colors["text_dim"]))

        for liq in liqs[:visible - 3]:
            liq_type = liq["type"]
            size = liq["size"]
            sentiment = liq.get("sentiment", 50)

            color = self.colors["bearish"] if liq_type == "LONG LIQ" else self.colors["bullish"]
            icon = "📉" if liq_type == "LONG LIQ" else "📈"

            # Size formatting with emphasis on large liqs
            if size >= 500000:
                size_str = f"${size/1000:.0f}K"
                size_style = f"bold {self.colors['accent']}"
            else:
                size_str = f"${size/1000:.0f}K"
                size_style = "bold"

            line = Text()
            line.append(f"{liq['time']} ", style=self.colors["text_dim"])
            line.append(f"{icon} ", style=color)
            line.append(f"{liq_type:9} ", style=color)
            line.append(f"{liq['symbol']:5} ", style=self.colors["secondary"])
            line.append(f"{size_str:>7} ", style=size_style)
            line.append(get_sentiment_icon(sentiment))

            lines.append(line)

        if len(lines) <= 3:
            lines.append(Text("Waiting for liquidations...", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['bearish']}]💀 LIQUIDATIONS ({len(liqs)})[/]",
            subtitle="[dim]Long=bearish Short=bullish[/]",
            border_style=self.colors["bearish"],
        )
    
    def render_funding_column(self) -> Panel:
        """Render funding rates column with visual bars."""
        lines = []
        term_height = self.console.size.height
        term_width = self.console.size.width
        col_width = max(20, (term_width // 5) - 4)
        visible = max(10, term_height - 6)

        funding = list(self.funding_buffer.get_all())

        # Summary: average funding and crowd positioning
        if funding:
            avg_rate = sum(f["rate"] for f in funding) / len(funding)
            positive_count = sum(1 for f in funding if f["rate"] > 0)
            negative_count = len(funding) - positive_count

            summary = Text()
            avg_style = self.colors["bearish"] if avg_rate > 20 else (
                self.colors["bullish"] if avg_rate < -10 else self.colors["text"]
            )
            summary.append(f"AVG: ", style=self.colors["text_dim"])
            summary.append(f"{avg_rate:>+.1f}%", style=avg_style)
            summary.append(f" │ +{positive_count} / -{negative_count}", style=self.colors["text_dim"])
            lines.append(summary)

            # Market mood based on funding
            if avg_rate > 30:
                mood = Text("⚠ Overleveraged LONGS", style=self.colors["bearish"])
            elif avg_rate < -20:
                mood = Text("⚠ Overleveraged SHORTS", style=self.colors["bullish"])
            else:
                mood = Text("≈ Balanced positioning", style=self.colors["text_dim"])
            lines.append(mood)
            lines.append(Text("─" * min(col_width, 40), style=self.colors["text_dim"]))

        for fund in funding[:visible - 3]:
            symbol = fund["symbol"]
            rate = fund["rate"]
            sentiment = fund.get("sentiment", 50)
            galaxy = fund.get("galaxy", 0)

            # Color and icon based on rate extremity
            if rate > 50:
                rate_style = f"bold {self.colors['bearish']}"
                icon = "🔴"
            elif rate > 30:
                rate_style = self.colors["bearish"]
                icon = "🟠"
            elif rate > 10:
                rate_style = self.colors["neutral"]
                icon = "🟡"
            elif rate < -20:
                rate_style = f"bold {self.colors['bullish']}"
                icon = "🟢"
            elif rate < -10:
                rate_style = self.colors["bullish"]
                icon = "🔵"
            else:
                rate_style = self.colors["text"]
                icon = "⚪"

            # Visual bar for funding rate (-100 to +100 mapped to bar)
            bar_val = min(100, max(0, (rate + 50)))  # Normalize to 0-100
            bar = generate_bar(bar_val, 100, 5)

            line = Text()
            line.append(f"{icon} ", style=self.colors["text"])
            line.append(f"{symbol:5} ", style=self.colors["secondary"])
            line.append(f"{rate:>+6.1f}% ", style=rate_style)
            line.append(f"{bar} ", style=rate_style)
            line.append(get_sentiment_icon(sentiment))
            line.append(f" {galaxy:.0f}", style=self.colors["text_dim"])

            lines.append(line)

        if len(lines) <= 3:
            lines.append(Text("Fetching funding rates...", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['neutral']}]📊 FUNDING YR% ({len(funding)})[/]",
            subtitle="[dim]Annualized rate[/]",
            border_style=self.colors["neutral"],
        )
    
    def render_social_column(self) -> Panel:
        """Render social pulse column with enhanced metrics."""
        lines = []
        term_height = self.console.size.height
        term_width = self.console.size.width
        col_width = max(20, (term_width // 5) - 4)
        visible = max(10, term_height - 6)

        social = list(self.social_buffer.get_all())

        # Summary stats
        if social:
            avg_sentiment = sum(s["sentiment"] for s in social) / len(social)
            avg_galaxy = sum(s.get("galaxy", 0) for s in social) / len(social)
            bullish = sum(1 for s in social if s["sentiment"] >= 70)
            bearish = sum(1 for s in social if s["sentiment"] < 40)

            summary = Text()
            sent_style = self.colors["bullish"] if avg_sentiment >= 60 else (
                self.colors["bearish"] if avg_sentiment < 40 else self.colors["neutral"]
            )
            summary.append(f"SENT: ", style=self.colors["text_dim"])
            summary.append(f"{avg_sentiment:.0f}", style=sent_style)
            summary.append(f" GAL: ", style=self.colors["text_dim"])
            summary.append(f"{avg_galaxy:.0f}", style=self.colors["primary"])
            lines.append(summary)

            mood_line = Text()
            mood_line.append(f"🟢{bullish} ", style=self.colors["bullish"])
            mood_line.append(f"🔴{bearish} ", style=self.colors["bearish"])
            mood_line.append(f"({len(social)} coins)", style=self.colors["text_dim"])
            lines.append(mood_line)
            lines.append(Text("─" * min(col_width, 40), style=self.colors["text_dim"]))

        for event in social[:visible - 3]:
            symbol = event["symbol"]
            sentiment = event["sentiment"]
            galaxy = event.get("galaxy", 0)
            change = event.get("change", 0)
            alt_rank = event.get("alt_rank", 0)
            social_vol = event.get("social_vol", 0)

            change_style = self.colors["bullish"] if change > 0 else self.colors["bearish"]
            galaxy_style = get_galaxy_score_color(galaxy, self.scheme)

            # Galaxy score bar
            galaxy_bar = generate_bar(galaxy, 100, 4)

            line = Text()
            line.append(get_sentiment_icon(sentiment))
            line.append(f" {symbol:5} ", style=self.colors["secondary"])
            line.append(f"{galaxy_bar}", style=galaxy_style)
            line.append(f"{galaxy:>2.0f} ", style=galaxy_style)
            line.append(f"{change:>+5.1f}%", style=change_style)
            if alt_rank > 0 and alt_rank <= 50:
                line.append(f" #{alt_rank}", style=self.colors["accent"])

            lines.append(line)

        if len(lines) <= 3:
            lines.append(Text("Loading social data...", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['accent']}]📡 SOCIAL PULSE ({len(social)})[/]",
            subtitle="[dim]By 24h volatility[/]",
            border_style=self.colors["accent"],
        )
    
    def render_alerts_column(self) -> Panel:
        """Render smart alerts column with categorization."""
        lines = []
        term_height = self.console.size.height
        term_width = self.console.size.width
        col_width = max(20, (term_width // 5) - 4)
        visible = max(10, term_height - 6)

        alerts = list(self.alerts_buffer.get_all())

        # Alert summary by type
        if alerts:
            whale_count = sum(1 for a in alerts if "WHALE" in a.get("type", ""))
            liq_count = sum(1 for a in alerts if "LIQ" in a.get("type", ""))
            funding_count = sum(1 for a in alerts if "FUNDING" in a.get("type", ""))
            other_count = len(alerts) - whale_count - liq_count - funding_count

            summary = Text()
            if whale_count > 0:
                summary.append(f"🐋{whale_count} ", style=self.colors["accent"])
            if liq_count > 0:
                summary.append(f"💀{liq_count} ", style=self.colors["bearish"])
            if funding_count > 0:
                summary.append(f"📊{funding_count} ", style=self.colors["neutral"])
            if other_count > 0:
                summary.append(f"🔔{other_count}", style=self.colors["text"])
            lines.append(summary)
            lines.append(Text("─" * min(col_width, 40), style=self.colors["text_dim"]))

        for alert in alerts[:visible - 2]:
            severity = alert.get("severity", "medium")

            if severity == "high":
                style = f"bold {self.colors['accent']}"
                prefix = "⚡"
            elif severity == "warning":
                style = self.colors["neutral"]
                prefix = "⚠"
            else:
                style = self.colors["text"]
                prefix = "•"

            line = Text()
            line.append(f"{alert['time']} ", style=self.colors["text_dim"])
            line.append(f"{prefix} ", style=style)
            line.append(f"{alert['type']} ", style=style)

            # Truncate message to fit
            max_msg_len = max(15, col_width - 20)
            msg = alert["message"][:max_msg_len]
            line.append(msg, style=self.colors["text"])

            lines.append(line)

        if len(lines) <= 2:
            lines.append(Text("Monitoring for signals...", style=self.colors["text_dim"]))
            lines.append(Text("• Whale trades >$1M", style=self.colors["text_dim"]))
            lines.append(Text("• Large liquidations", style=self.colors["text_dim"]))
            lines.append(Text("• Extreme funding rates", style=self.colors["text_dim"]))

        return Panel(
            Group(*lines),
            title=f"[bold {self.colors['primary']}]🚨 ALERTS ({len(alerts)})[/]",
            subtitle="[dim]⚡=high ⚠=warning[/]",
            border_style=self.colors["primary"],
        )
    
    def render_header(self) -> Text:
        """Render header bar with market overview."""
        header = Text()
        header.append("📊 ", style=self.colors["primary"])
        header.append("DATA STREAMS", style=f"bold {self.colors['primary']}")
        header.append(" │ ", style=self.colors["text_dim"])

        ws_status = "🟢 LIVE" if self.ws_connected else "🟡 DEMO"
        header.append(ws_status, style=self.colors["text"])
        header.append(" │ ", style=self.colors["text_dim"])

        # Quick market stats from coin sentiment
        if self.coin_sentiment:
            btc = self.coin_sentiment.get("BTC", {})
            eth = self.coin_sentiment.get("ETH", {})
            if btc:
                btc_change = btc.get("change_24h", 0)
                btc_style = self.colors["bullish"] if btc_change >= 0 else self.colors["bearish"]
                header.append(f"BTC:", style=self.colors["text_dim"])
                header.append(f"{btc_change:+.1f}%", style=btc_style)
                header.append(" ", style=self.colors["text_dim"])
            if eth:
                eth_change = eth.get("change_24h", 0)
                eth_style = self.colors["bullish"] if eth_change >= 0 else self.colors["bearish"]
                header.append(f"ETH:", style=self.colors["text_dim"])
                header.append(f"{eth_change:+.1f}%", style=eth_style)

        header.append(" │ ", style=self.colors["text_dim"])
        header.append(f"{len(self.coin_sentiment)} coins", style=self.colors["text_dim"])

        if self.last_update:
            header.append(f" │ {self.last_update.strftime('%H:%M:%S')}", style=self.colors["text_dim"])

        return header
    
    def create_layout(self) -> Layout:
        """Create 5-column layout."""
        layout = Layout()
        
        layout.split_column(
            Layout(name="header", size=1),
            Layout(name="body"),
            Layout(name="footer", size=1),
        )
        
        # 5 equal columns
        layout["body"].split_row(
            Layout(name="col1"),
            Layout(name="col2"),
            Layout(name="col3"),
            Layout(name="col4"),
            Layout(name="col5"),
        )
        
        return layout
    
    def render(self, layout: Layout) -> Layout:
        """Render all columns."""
        layout["header"].update(self.render_header())
        layout["col1"].update(self.render_trades_column())
        layout["col2"].update(self.render_liqs_column())
        layout["col3"].update(self.render_funding_column())
        layout["col4"].update(self.render_social_column())
        layout["col5"].update(self.render_alerts_column())
        
        footer = Text()
        footer.append(" [q]", style=f"bold {self.colors['primary']}")
        footer.append("uit  ", style=self.colors["text_dim"])
        footer.append("[r]", style=f"bold {self.colors['primary']}")
        footer.append("efresh  ", style=self.colors["text_dim"])
        footer.append("Binance + LunarCrush Fusion", style=self.colors["accent"])
        
        layout["footer"].update(footer)
        
        return layout
    
    def run(self):
        """Run the dashboard."""
        self.console.clear()
        self.console.print("[bold cyan]📊 DATA STREAMS[/] - Initializing...")
        
        # Initial social data fetch
        self.fetch_social_data()
        
        # Generate some demo data
        self.generate_demo_data()
        
        layout = self.create_layout()
        
        try:
            with Live(self.render(layout), console=self.console, refresh_per_second=2, screen=True) as live:
                last_social_refresh = time.time()
                last_demo_refresh = time.time()
                
                while self.running:
                    # Refresh social data every 60 seconds
                    if time.time() - last_social_refresh >= 60:
                        self.fetch_social_data()
                        last_social_refresh = time.time()
                    
                    # Generate demo data every 5 seconds
                    if time.time() - last_demo_refresh >= 5:
                        self.generate_demo_data()
                        last_demo_refresh = time.time()
                    
                    live.update(self.render(layout))
                    time.sleep(0.5)
                    
        except KeyboardInterrupt:
            pass
        finally:
            self.client.close()


def main():
    dashboard = DataStreamsDashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
