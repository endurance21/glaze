"""Web search service using Tavily."""
from typing import List, Dict, Optional
from langchain_community.tools.tavily_search import TavilySearchResults

from core.logging import get_logger
from core.exceptions import RetrievalError
from config import settings

logger = get_logger(__name__)


class WebSearchService:
    """Service for web search operations."""
    
    def __init__(self):
        self._tavily: Optional[TavilySearchResults] = None
        self._initialize()
    
    def _initialize(self) -> None:
        """Initialize Tavily search."""
        try:
            if not settings.tavily_api_key:
                logger.warning("Tavily API key not provided, web search disabled")
                return
            
            self._tavily = TavilySearchResults(
                tavily_api_key=settings.tavily_api_key,
                max_results=settings.tavily_max_results
            )
            logger.info("Web search service initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize Tavily: {e}", exc_info=True)
            self._tavily = None
    
    def search(self, query: str) -> List[Dict]:
        """Search the web for a query."""
        if not self._tavily:
            logger.warning("Tavily not initialized, returning empty results")
            return []
        
        try:
            logger.info(f"Searching web for: {query[:50]}...")
            results = self._tavily.invoke(query)
            
            # Normalize results
            normalized_results = []
            for result in results:
                if isinstance(result, dict):
                    normalized_results.append({
                        "title": result.get("title", ""),
                        "url": result.get("url", result.get("link", "")),
                        "content": result.get("content", result.get("snippet", "")),
                        "score": result.get("score", 0.7)
                    })
            
            logger.info(f"Found {len(normalized_results)} web search results")
            return normalized_results
            
        except Exception as e:
            logger.error(f"Error in web search: {e}", exc_info=True)
            raise RetrievalError(f"Web search failed: {str(e)}")
    
    @property
    def is_available(self) -> bool:
        """Check if web search is available."""
        return self._tavily is not None


# Global instance
web_search_service = WebSearchService()






