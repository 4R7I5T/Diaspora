"""
Stocks API
==========
Endpoints for stock social data from LunarCrush.
"""

from typing import Dict, List, Optional, Any
from .client import LunarCrushClient


class StocksAPI:
    """
    LunarCrush Stocks API endpoints.
    
    Provides access to:
    - Stocks list with social metrics
    - Individual stock details
    - Stock time series data
    """
    
    def __init__(self, client: LunarCrushClient):
        self.client = client
    
    def get_list_v2(
        self,
        sort: str = "interactions_24h",
        limit: int = 100,
        page: int = 0,
        desc: bool = True,
    ) -> Dict[str, Any]:
        """
        Get a snapshot of tracked stocks with social metrics.
        
        Args:
            sort: Sort by metric (interactions_24h, social_volume_24h, etc.)
            limit: Number of results (max 1000)
            page: Page number (0-indexed)
            desc: Descending order
        
        Returns:
            Dict with stock list and config
        """
        params = {
            "sort": sort,
            "limit": limit,
            "page": page,
        }
        if desc:
            params["desc"] = "true"
        
        return self.client.get("/public/stocks/list/v2", params=params, cache_ttl=60)
    
    def get_list(self, limit: int = 100) -> Dict[str, Any]:
        """Get basic stocks list (v1 endpoint)."""
        return self.client.get("/public/stocks/list/v1", params={"limit": limit}, cache_ttl=60)
    
    def get_stock(self, symbol: str) -> Dict[str, Any]:
        """
        Get detailed data for a specific stock.
        
        Args:
            symbol: Stock symbol (e.g., "AAPL", "TSLA")
        
        Returns:
            Dict with stock details
        """
        return self.client.get(f"/public/stocks/{symbol}/v1", cache_ttl=120)
    
    def get_time_series(
        self,
        symbol: str,
        bucket: str = "hour",
        interval: str = "1w",
        start: Optional[int] = None,
        end: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Get time series data for a stock.
        
        Args:
            symbol: Stock symbol
            bucket: "hour" or "day"
            interval: Time interval (1w, 1m, etc.)
            start: Unix timestamp for start
            end: Unix timestamp for end
        
        Returns:
            Dict with time series data
        """
        params = {"bucket": bucket}
        if interval and not start:
            params["interval"] = interval
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        
        return self.client.get(f"/public/stocks/{symbol}/time-series/v1", params=params, cache_ttl=300)
    
    def get_top_by_social_volume(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get stocks sorted by social volume."""
        result = self.get_list_v2(sort="social_volume_24h", limit=limit, desc=True)
        return result.get("data", [])
    
    def get_top_by_interactions(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get stocks sorted by social interactions."""
        result = self.get_list_v2(sort="interactions_24h", limit=limit, desc=True)
        return result.get("data", [])
