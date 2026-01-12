"""
Coins API
=========
Endpoints for cryptocurrency data from LunarCrush.
"""

from typing import Dict, List, Optional, Any
from .client import LunarCrushClient


class CoinsAPI:
    """
    LunarCrush Coins API endpoints.
    
    Provides access to:
    - Coins list with metrics (Galaxy Score, AltRank, sentiment, etc.)
    - Individual coin details
    - Time series data
    - Coin metadata
    """
    
    def __init__(self, client: LunarCrushClient):
        self.client = client
    
    def get_list_v2(
        self,
        sort: str = "market_cap_rank",
        limit: int = 100,
        page: int = 0,
        desc: bool = False,  # False = ascending, so rank 1 comes first
        filter_categories: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Get a snapshot of all tracked coins with metrics.
        
        Args:
            sort: Sort by metric (market_cap_rank, galaxy_score, alt_rank, etc.)
            limit: Number of results (max 1000)
            page: Page number (0-indexed)
            desc: Descending order (set True for metrics like galaxy_score)
            filter_categories: Filter by categories (comma-separated)
        
        Returns:
            Dict with 'config' and 'data' containing coin list
        """
        params = {
            "sort": sort,
            "limit": limit,
            "page": page,
        }
        if desc:
            params["desc"] = "true"
        if filter_categories:
            params["filter"] = filter_categories
        
        return self.client.get("/public/coins/list/v2", params=params, cache_ttl=60)
    
    def get_list(self, limit: int = 100) -> Dict[str, Any]:
        """
        Get basic coin list (v1 endpoint).
        
        Args:
            limit: Number of results
        
        Returns:
            Dict with coin list
        """
        return self.client.get("/public/coins/list/v1", params={"limit": limit}, cache_ttl=60)
    
    def get_coin(self, coin: str | int) -> Dict[str, Any]:
        """
        Get detailed data for a specific coin.
        
        Args:
            coin: Coin symbol (e.g., "BTC") or numeric ID
        
        Returns:
            Dict with coin details including price, market cap, Galaxy Score, etc.
        """
        return self.client.get(f"/public/coins/{coin}/v1", cache_ttl=120)
    
    def get_time_series(
        self,
        coin: str | int,
        bucket: str = "hour",
        interval: Optional[str] = "1w",
        start: Optional[int] = None,
        end: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Get time series data for a coin.
        
        Args:
            coin: Coin symbol or ID
            bucket: "hour" or "day"
            interval: "1w", "1m", "3m", "1y" (ignored if start/end provided)
            start: Unix timestamp for start
            end: Unix timestamp for end
        
        Returns:
            Dict with time series data including OHLC, sentiment, social metrics
        """
        params = {"bucket": bucket}
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if interval and not start:
            params["interval"] = interval
        
        return self.client.get(f"/public/coins/{coin}/time-series/v2", params=params, cache_ttl=300)
    
    def get_meta(self, coin: str | int) -> Dict[str, Any]:
        """
        Get metadata for a coin (description, links, etc.).
        
        Args:
            coin: Coin symbol or ID
        
        Returns:
            Dict with coin metadata
        """
        return self.client.get(f"/public/coins/{coin}/meta/v1", cache_ttl=3600)
    
    def get_top_by_galaxy_score(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get top coins sorted by Galaxy Score."""
        result = self.get_list_v2(sort="galaxy_score", limit=limit, desc=True)
        return result.get("data", [])
    
    def get_top_by_sentiment(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get top coins sorted by sentiment."""
        result = self.get_list_v2(sort="sentiment", limit=limit, desc=True)
        return result.get("data", [])
    
    def get_top_by_social_volume(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get top coins sorted by social volume."""
        result = self.get_list_v2(sort="social_volume_24h", limit=limit, desc=True)
        return result.get("data", [])
    
    def get_ai_coins(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get AI-related coins."""
        result = self.get_list_v2(filter_categories="ai", limit=limit)
        return result.get("data", [])
