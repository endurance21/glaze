"""LangSmith tracing setup."""
import os
from core.logging import get_logger
from config import settings

logger = get_logger(__name__)


def setup_langsmith_tracing():
    """Setup LangSmith tracing if enabled."""
    if not settings.langsmith_tracing:
        logger.info("LangSmith tracing is disabled")
        return
    
    if not settings.langsmith_api_key:
        logger.warning("LangSmith tracing enabled but API key not provided")
        return
    
    try:
        # Set LangSmith environment variables
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_ENDPOINT"] = settings.langsmith_endpoint or "https://api.smith.langchain.com"
        os.environ["LANGCHAIN_API_KEY"] = settings.langsmith_api_key
        
        if settings.langsmith_project:
            os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project
        
        logger.info(f"LangSmith tracing enabled for project: {settings.langsmith_project}")
        
    except Exception as e:
        logger.error(f"Failed to setup LangSmith tracing: {e}", exc_info=True)






