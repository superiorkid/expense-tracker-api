from app.core.config import get_configs
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

config = get_configs()
DATABASE_URL: str = config.database_url


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models"""

    pass


# Create database engine (manages connection pool)
engine = create_engine(
    DATABASE_URL,
    pool_size=20,  # Keep 20 connections ready
    max_overflow=40,  # Allow 40 more during spikes
    pool_timeout=30,  # Wait 30s for connection
    pool_recycle=3600,  # Recycle every hour
    pool_pre_ping=True,  # Test connection before use
    echo=False,  # Don't log SQL in production
)

# Create session factory
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
