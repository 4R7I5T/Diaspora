"""
Creators API
============
Endpoints for social creators/influencers from LunarCrush.
"""

from typing import Dict, List, Optional, Any
from .client import LunarCrushClient


class CreatorsAPI:
    """
    LunarCrush Creators API endpoints.
    
    Provides access to:
    - Trending creators list
    - Creator details
    - Creator posts
    - Creator time series
    """
    
    NETWORKS = ["twitter", "youtube", "instagram", "reddit", "tiktok"]
    
    def __init__(self, client: LunarCrushClient):
        self.client = client
    
    def get_list(self) -> Dict[str, Any]:
        """
        Get list of trending creators across all social platforms.
        
        Returns:
            Dict with creator list sorted by interactions
        """
        return self.client.get("/public/creators/list/v1", cache_ttl=60)
    
    def get_creator(self, network: str, creator_id: str) -> Dict[str, Any]:
        """
        Get details for a specific creator.
        
        Args:
            network: Social network (twitter, youtube, instagram, reddit, tiktok)
            creator_id: Unique ID or screen name
        
        Returns:
            Dict with creator details including topic influence, community
        """
        if network not in self.NETWORKS:
            raise ValueError(f"Invalid network. Must be one of: {self.NETWORKS}")
        
        return self.client.get(f"/public/creator/{network}/{creator_id}/v1", cache_ttl=120)
    
    def get_posts(self, network: str, creator_id: str) -> Dict[str, Any]:
        """
        Get recent posts from a creator.
        
        Args:
            network: Social network
            creator_id: Creator ID
        
        Returns:
            Dict with creator's posts
        """
        return self.client.get(f"/public/creator/{network}/{creator_id}/posts/v1", cache_ttl=60)
    
    def get_time_series(
        self,
        network: str,
        creator_id: str,
        bucket: str = "hour",
        interval: str = "1w",
    ) -> Dict[str, Any]:
        """
        Get time series data for a creator.
        
        Args:
            network: Social network
            creator_id: Creator ID
            bucket: "hour" or "day"
            interval: Time interval
        
        Returns:
            Dict with time series data
        """
        return self.client.get(
            f"/public/creator/{network}/{creator_id}/time-series/v1",
            params={"bucket": bucket, "interval": interval},
            cache_ttl=300
        )
    
    def get_top_creators(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get top creators by interactions."""
        result = self.get_list()
        creators = result.get("data", [])
        return creators[:limit]
    
    def get_twitter_creators(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get top Twitter/X creators."""
        result = self.get_list()
        creators = result.get("data", [])
        return [c for c in creators if c.get("creator_network") == "twitter"][:limit]
    
    def get_crypto_influencers(self) -> List[Dict[str, Any]]:
        """
        Get crypto-focused influencers.
        
        Filters creators who have crypto-related topic influence.
        """
        result = self.get_list()
        creators = result.get("data", [])
        
        crypto_keywords = [
            "bitcoin", "btc", "ethereum", "eth", "crypto", "blockchain",
            "solana", "defi", "nft", "web3"
        ]
        
        crypto_creators = []
        for creator in creators:
            # Check if creator has been fetched with full details
            topic_influence = creator.get("topic_influence", [])
            for topic in topic_influence:
                if any(kw in topic.get("topic", "").lower() for kw in crypto_keywords):
                    crypto_creators.append(creator)
                    break
        
        return crypto_creators if crypto_creators else creators[:20]
