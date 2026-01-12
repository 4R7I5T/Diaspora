"""
Searches API
============
Endpoints for custom saved searches and watchlists from LunarCrush.
"""

from typing import Dict, List, Optional, Any
from .client import LunarCrushClient


class SearchesAPI:
    """
    LunarCrush Searches API endpoints.
    
    Provides access to:
    - Saved searches/watchlists
    - Create/update/delete searches
    - Run saved search queries
    """
    
    def __init__(self, client: LunarCrushClient):
        self.client = client
    
    def get_list(self) -> Dict[str, Any]:
        """
        Get list of all saved searches.
        
        Returns:
            Dict with saved searches
        """
        return self.client.get("/public/searches/list/v1", cache_ttl=60)
    
    def search(self, query: str) -> Dict[str, Any]:
        """
        Run a search query.
        
        Args:
            query: Search query string
        
        Returns:
            Dict with search results
        """
        return self.client.get("/public/searches/search/v1", params={"q": query}, cache_ttl=30)
    
    def get_search(self, search_id: str) -> Dict[str, Any]:
        """
        Get details for a specific saved search.
        
        Args:
            search_id: ID of the saved search
        
        Returns:
            Dict with search details and results
        """
        return self.client.get(f"/public/searches/{search_id}/v1", cache_ttl=60)
    
    def create(self, name: str, query: str, description: str = "") -> Dict[str, Any]:
        """
        Create a new saved search.
        
        Note: This may require write permissions on your API key.
        
        Args:
            name: Name for the saved search
            query: Search query
            description: Optional description
        
        Returns:
            Dict with created search details
        """
        # This would typically be a POST request
        # For now, return a placeholder as we may not have write access
        return {"error": "Create requires write API access"}
    
    def delete(self, search_id: str) -> Dict[str, Any]:
        """Delete a saved search."""
        return {"error": "Delete requires write API access"}
    
    def update(self, search_id: str, **kwargs) -> Dict[str, Any]:
        """Update a saved search."""
        return {"error": "Update requires write API access"}
