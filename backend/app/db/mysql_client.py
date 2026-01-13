"""MySQL database client setup."""
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from app.config import settings
from app.core.logger import setup_logger

logger = setup_logger(__name__)

# Global database engine and session
_engine = None
_SessionLocal = None
Base = declarative_base()


def get_database_url() -> str:
    """Get MySQL database URL from settings."""
    db_user = getattr(settings, 'db_user', 'root')
    db_password = getattr(settings, 'db_password', '')
    db_host = getattr(settings, 'db_host', 'localhost')
    db_port = getattr(settings, 'db_port', 3306)
    db_name = getattr(settings, 'db_name', 'rag_assistant')
    
    return f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"


def get_engine():
    """Get or create database engine."""
    global _engine
    
    if _engine is None:
        database_url = get_database_url()
        _engine = create_engine(
            database_url,
            pool_pre_ping=True,
            pool_recycle=3600,
            echo=False  # Set to True for SQL query logging
        )
        logger.info("✅ MySQL engine created")
    
    return _engine


def get_session() -> Session:
    """Get database session."""
    global _SessionLocal
    
    if _SessionLocal is None:
        engine = get_engine()
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    return _SessionLocal()


def init_db():
    """Initialize database tables."""
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database tables initialized")






