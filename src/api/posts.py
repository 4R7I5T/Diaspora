"""
Posts API
=========
Endpoints for social posts from LunarCrush.
"""

from typing import Dict, List, Optional, Any
from .client import LunarCrushClient


class PostsAPI:
    """
    LunarCrush Posts API endpoints.
    
    Provides access to:
    - Post details
    - Posts time series
    """
    
    POST_TYPES = [
        "tweet",
        "youtube-video",
        "tiktok-video",
        "reddit-post",
        "instagram-post",
    ]
    
    def __init__(self, client: LunarCrushClient):
        self.client = client
    
    def get_post(self, post_type: str, post_id: str) -> Dict[str, Any]:
        """
        Get details for a specific post.
        
        Args:
            post_type: Type of post (tweet, youtube-video, tiktok-video, etc.)
            post_id: Unique ID of the post
        
        Returns:
            Dict with post details including metrics, creator info, topics
        """
        return self.client.get(f"/public/posts/{post_type}/{post_id}/v1", cache_ttl=300)
    
    def get_time_series(
        self,
        bucket: str = "hour",
        interval: str = "1w",
    ) -> Dict[str, Any]:
        """
        Get posts time series data.
        
        Args:
            bucket: "hour" or "day"
            interval: Time interval
        
        Returns:
            Dict with time series of post activity
        """
        return self.client.get(
            "/public/posts/time-series/v1",
            params={"bucket": bucket, "interval": interval},
            cache_ttl=300
        )
    
    def get_tweet(self, tweet_id: str) -> Dict[str, Any]:
        """Get a Twitter/X post by ID."""
        return self.get_post("tweet", tweet_id)
    
    def get_youtube_video(self, video_id: str) -> Dict[str, Any]:
        """Get a YouTube video post."""
        return self.get_post("youtube-video", video_id)
    
    def get_reddit_post(self, post_id: str) -> Dict[str, Any]:
        """Get a Reddit post."""
        return self.get_post("reddit-post", post_id)
