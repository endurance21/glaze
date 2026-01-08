"""Supabase PostgreSQL client setup."""
from supabase import create_client, Client
from app.config import settings
from app.core.logger import setup_logger

logger = setup_logger(__name__)

# Global Supabase client
_supabase: Client | None = None


def get_supabase() -> Client:
    """Get or create Supabase client."""
    global _supabase
    
    if _supabase is None:
        supabase_url = getattr(settings, 'supabase_url', None)
        supabase_key = getattr(settings, 'supabase_key', None)
        
        if not supabase_url or not supabase_key:
            raise ValueError("Supabase URL and key must be set in environment variables")
        
        _supabase = create_client(supabase_url, supabase_key)
        logger.info("✅ Supabase client initialized")
    
    return _supabase
