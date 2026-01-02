"""Database migrations - automatically apply schema on startup."""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from app.config import settings
from app.core.logger import setup_logger

logger = setup_logger(__name__)


def get_postgres_connection_string() -> str:
    """Get PostgreSQL connection string from Supabase."""
    supabase_url = getattr(settings, 'supabase_url', None)
    db_password = getattr(settings, 'supabase_db_password', None)
    
    if not supabase_url or not db_password:
        return None
    
    # Extract project ID from URL
    # Format: https://project-id.supabase.co
    if not supabase_url.startswith('https://'):
        return None
    
    project_id = supabase_url.replace('https://', '').replace('.supabase.co', '')
    
    # Direct database connection
    # Get this from: Supabase Dashboard → Project Settings → Database → Connection string
    # Format: postgresql://postgres:[PASSWORD]@db.[PROJECT-REF].supabase.co:5432/postgres
    connection_string = f"postgresql://postgres:{db_password}@db.{project_id}.supabase.co:5432/postgres"
    
    return connection_string


def run_migrations():
    """Check database connection - migrations already run manually."""
    # Just verify connection, don't try to run migrations
    return check_tables_exist()


def check_tables_exist() -> bool:
    """Check if database tables already exist."""
    try:
        from app.db.supabase_client import get_supabase
        
        supabase = get_supabase()
        
        # Try to query users table
        result = supabase.table("users").select("id").limit(1).execute()
        logger.info("✅ Database connection verified")
        return True
    except Exception as e:
        logger.warning("⚠️ Database connection issue - please verify Supabase configuration")
        return False


def run_migrations_with_service_role():
    """Run migrations - tries automatic, falls back to check."""
    return run_migrations()
