"""
Categories API
==============
Endpoints for social categories from LunarCrush.
"""

from typing import Dict, List, Optional, Any
from .client import LunarCrushClient


class CategoriesAPI:
    """
    LunarCrush Categories API endpoints.
    
    Provides access to:
    - Categories list
    - Category details
    - Category topics
    - Category creators
    - Category posts and news
    - Category time series
    """
    
    def __init__(self, client: LunarCrushClient):
        self.client = client
    
    def get_list(self) -> Dict[str, Any]:
        """
        Get list of all social categories.
        
        Returns:
            Dict with category list including rank, contributors, posts
        """
        return self.client.get("/public/categories/list/v1", cache_ttl=300)
    
    def get_category(self, category: str) -> Dict[str, Any]:
        """
        Get details for a specific category.
        
        Args:
            category: Category name (lowercase)
        
        Returns:
            Dict with category details
        """
        return self.client.get(f"/public/category/{category}/v1", cache_ttl=300)
    
    def get_topics(self, category: str) -> Dict[str, Any]:
        """
        Get topics within a category.
        
        Args:
            category: Category name
        
        Returns:
            Dict with topics in this category
        """
        return self.client.get(f"/public/category/{category}/topics/v1", cache_ttl=120)
    
    def get_creators(self, category: str) -> Dict[str, Any]:
        """
        Get top creators in a category.
        
        Args:
            category: Category name
        
        Returns:
            Dict with top creators
        """
        return self.client.get(f"/public/category/{category}/creators/v1", cache_ttl=120)
    
    def get_posts(self, category: str) -> Dict[str, Any]:
        """
        Get top posts in a category.
        
        Args:
            category: Category name
        
        Returns:
            Dict with top posts
        """
        return self.client.get(f"/public/category/{category}/posts/v1", cache_ttl=60)
    
    def get_news(self, category: str) -> Dict[str, Any]:
        """
        Get news in a category.
        
        Args:
            category: Category name
        
        Returns:
            Dict with news articles
        """
        return self.client.get(f"/public/category/{category}/news/v1", cache_ttl=60)
    
    def get_time_series(
        self,
        category: str,
        bucket: str = "hour",
        interval: str = "1w",
    ) -> Dict[str, Any]:
        """
        Get time series data for a category.
        
        Args:
            category: Category name
            bucket: "hour" or "day"
            interval: Time interval
        
        Returns:
            Dict with time series data
        """
        return self.client.get(
            f"/public/category/{category}/time-series/v1",
            params={"bucket": bucket, "interval": interval},
            cache_ttl=300
        )
    
    def get_crypto_category(self) -> Dict[str, Any]:
        """Get the cryptocurrencies category."""
        return self.get_category("cryptocurrencies")
    
    def get_ai_category(self) -> Dict[str, Any]:
        """Get the AI category."""
        return self.get_category("ai")
    
    def get_all_categories_ranked(self) -> List[Dict[str, Any]]:
        """Get all categories sorted by rank."""
        result = self.get_list()
        categories = result.get("data", [])
        return sorted(categories, key=lambda x: x.get("category_rank", 999))
