# 🌙 DIASPORA

**LunarCrush Social Intelligence Dashboard**

A comprehensive, persistent terminal dashboard displaying crypto social trends, sentiment, and social backing for the top 100 major cryptocurrencies.

![Dashboard](https://img.shields.io/badge/Terminal-Dashboard-00ff88?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.8+-blue?style=for-the-badge)
![LunarCrush](https://img.shields.io/badge/LunarCrush-API%20v4-purple?style=for-the-badge)

## Features

### 📊 Top 100 Coins Panel
- Real-time prices with 24h/7d/30d changes
- **Galaxy Score™** - LunarCrush's proprietary social health metric
- **AltRank™** - Relative performance vs all tracked assets
- **Sentiment** - Community sentiment analysis (bearish/neutral/bullish)
- Social Volume and Dominance percentages
- ASCII sparklines for trend visualization

### 🔥 Trending Topics
- Real-time trending social topics
- Rank movement indicators (▲ rising, ▼ falling)
- Contributor and post counts
- 24h interaction metrics

### 🎯 Hot Creators
- Top crypto influencers across platforms
- Network icons (Twitter/X, YouTube, Reddit, TikTok)
- Follower counts and interaction rates
- Real-time ranking

### 📁 Categories
- Social category breakdowns
- Dominance percentages
- Crypto and AI category highlights

### 📰 Live Feed
- Real-time crypto posts and news
- Sentiment scoring with visual indicators
- Creator attribution and timestamps

### 🤖 AI Focus
- Dedicated AI topic tracking
- AI-related coin performance
- AI creator highlights

## Quick Start

```bash
cd diaspora && ./run.sh
```

This opens the **interactive menu** to select a dashboard:

| # | Dashboard | Description |
|---|-----------|-------------|
| 1 | **Main** | Top 100 coins, topics, creators, categories |
| 2 | **Alpha Hunter** | Momentum detection, divergence signals |
| 3 | **Stocks Social** | Stock social intelligence |
| 4 | **Creator Intel** | Influencer analysis by network |
| 5 | **Watchlist** | Track favorite coins with alerts |
| 6 | **News Intel** | Aggregated news & sentiment |

### Direct Launch
```bash
./run.sh alpha    # Launch Alpha Hunter directly
./run.sh stocks   # Launch Stocks dashboard
./run.sh creators # Launch Creator Intel
./run.sh watchlist # Launch Watchlist
./run.sh news     # Launch News Intel
```

## Configuration

Edit `config/config.yaml` to customize:

```yaml
api:
  key: "your-lunarcrush-api-key"
  
dashboard:
  refresh_interval: 30    # Auto-refresh in seconds
  coins_to_display: 100   # Number of coins
  theme: "neon"           # "neon" or "dark"
```

## Keyboard Controls

| Key | Action |
|-----|--------|
| `q` | Quit dashboard |
| `r` | Force refresh |
| `↑/↓` | Scroll coins list |
| `1-5` | Focus specific panel |
| `a` | Toggle AI focus panel |
| `?` | Show help |

## API Endpoints Used

The dashboard leverages the full LunarCrush API v4:

- **Coins**: List, Detail, Time Series, Meta
- **Topics**: List, Detail, Posts, News, Creators
- **Categories**: List, Detail, Topics, Creators
- **Creators**: List, Detail, Posts, Time Series
- **Posts**: Detail, Time Series

## Project Structure

```
diaspora/
├── config/
│   └── config.yaml         # Configuration
├── src/
│   ├── api/                 # LunarCrush API client
│   ├── dashboard/           # Terminal UI
│   │   ├── panels/          # Individual panels
│   │   └── app.py           # Main application
│   ├── data/                # Persistence layer
│   └── utils/               # Formatting, colors, sparklines
├── data/
│   └── state.db             # Persistent state (auto-created)
├── run.sh                   # Launch script
└── requirements.txt         # Dependencies
```

## Requirements

- Python 3.8+
- LunarCrush API key ([Get one here](https://lunarcrush.com/developers))

## Dependencies

- `rich` - Terminal UI framework
- `httpx` - HTTP client
- `pyyaml` - Configuration
- `python-dotenv` - Environment management

## Persistence

The dashboard saves state to `data/state.db`:
- Scroll positions
- Active panel selection
- Historical coin snapshots for trend analysis
- Resumes exactly where you left off

---

**Built with 🌙 by the Diaspora Project**
