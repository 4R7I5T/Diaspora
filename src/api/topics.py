"""
Topics API
==========
Endpoints for social topics from LunarCrush.
"""

from typing import Dict, List, Optional, Any
from .client import LunarCrushClient


class TopicsAPI:
    """
    LunarCrush Topics API endpoints.
    
    Provides access to:
    - Trending topics list
    - Topic details and metrics
    - Topic time series
    - Topic posts and news
    - Topic creators/influencers
    """
    
    def __init__(self, client: LunarCrushClient):
        self.client = client
    
    def get_list(self) -> Dict[str, Any]:
        """
        Get list of trending social topics.
        
        Returns:
            Dict with topic list including rank, contributors, posts, interactions
        """
        return self.client.get("/public/topics/list/v1", cache_ttl=60)
    
    def get_topic(self, topic: str) -> Dict[str, Any]:
        """
        Get details for a specific topic.
        
        Args:
            topic: Topic name (lowercase, letters/numbers/spaces/#/$)
        
        Returns:
            Dict with topic details
        """
        return self.client.get(f"/public/topic/{topic}/v1", cache_ttl=120)
    
    def get_time_series(
        self,
        topic: str,
        bucket: str = "hour",
        interval: Optional[str] = "1w",
        start: Optional[int] = None,
        end: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Get time series data for a topic.
        
        Args:
            topic: Topic name
            bucket: "hour" or "day"
            interval: Time interval
            start: Unix timestamp
            end: Unix timestamp
        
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
        
        return self.client.get(f"/public/topic/{topic}/time-series/v1", params=params, cache_ttl=300)
    
    def get_time_series_v2(
        self,
        topic: str,
        bucket: str = "hour",
        interval: str = "1w",
    ) -> Dict[str, Any]:
        """
        Get time series data (v2 endpoint with more metrics).
        """
        return self.client.get(
            f"/public/topic/{topic}/time-series/v2",
            params={"bucket": bucket, "interval": interval},
            cache_ttl=300
        )
    
    def get_posts(
        self,
        topic: str,
        start: Optional[int] = None,
        end: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Get top posts for a topic.
        
        Args:
            topic: Topic name
            start: Start timestamp (optional, rounds to day)
            end: End timestamp (optional)
        
        Returns:
            Dict with top posts by interactions
        """
        params = {}
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        
        return self.client.get(f"/public/topic/{topic}/posts/v1", params=params, cache_ttl=60)
    
    def get_news(self, topic: str) -> Dict[str, Any]:
        """
        Get news articles for a topic.
        
        Args:
            topic: Topic name
        
        Returns:
            Dict with news articles
        """
        return self.client.get(f"/public/topic/{topic}/news/v1", cache_ttl=60)
    
    def get_creators(self, topic: str) -> Dict[str, Any]:
        """
        Get top creators/influencers for a topic.
        
        Args:
            topic: Topic name
        
        Returns:
            Dict with top creators
        """
        return self.client.get(f"/public/topic/{topic}/creators/v1", cache_ttl=120)
    
    def get_whatsup(self, topic: str) -> Dict[str, Any]:
        """
        Get "what's up" summary for a topic.
        
        Args:
            topic: Topic name
        
        Returns:
            Dict with topic activity summary
        """
        return self.client.get(f"/public/topic/{topic}/whatsup/v1", cache_ttl=60)
    
    def get_trending_crypto_topics(self) -> List[Dict[str, Any]]:
        """Get trending crypto-related topics."""
        result = self.get_list()
        topics = result.get("data", [])
        
        # Filter for crypto-related topics
        crypto_keywords = [
            "bitcoin", "btc", "ethereum", "eth", "crypto", "blockchain",
            "defi", "nft", "web3", "solana", "sol", "doge", "xrp"
        ]
        
        return [
            t for t in topics
            if any(kw in t.get("topic", "").lower() for kw in crypto_keywords)
        ]
    
    def get_ai_topics(self) -> List[Dict[str, Any]]:
        """Get AI-related topics."""
        result = self.get_list()
        topics = result.get("data", [])
        
        ai_keywords = ["ai", "artificial intelligence", "gpt", "llm", "machine learning", "chatgpt"]
        
        return [
            t for t in topics
            if any(kw in t.get("topic", "").lower() for kw in ai_keywords)
        ]
