from sqlalchemy import create_engine, MetaData, inspect
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
import os
from typing import Generator

from app.config import settings

# Create database engine
if settings.database_url.startswith("sqlite"):
    # SQLite specific configuration
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=settings.debug
    )
else:
    # PostgreSQL or other databases
    engine = create_engine(
        settings.database_url,
        echo=settings.debug
    )

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

# Metadata for schema operations
metadata = MetaData()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency to get database session.
    
    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Create all database tables."""
    # Import all models to register them with Base
    from app.models.video import Video
    from app.models.transcript import Transcript, TranscriptSegment
    from app.models.edit_action import EditAction, VideoExport
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created successfully")


def drop_tables():
    """Drop all database tables (use with caution!)."""
    Base.metadata.drop_all(bind=engine)
    print("⚠️ All database tables dropped")


def reset_database():
    """Reset database by dropping and recreating all tables."""
    print("🔄 Resetting database...")
    drop_tables()
    create_tables()
    print("✅ Database reset complete")


async def init_db():
    """Initialize database with any required data."""
    try:
        create_tables()
        
        # Add any initial data here if needed
        # For example, default export presets, etc.
        
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        raise


def check_db_connection() -> bool:
    """
    Check if database connection is working.
    
    Returns:
        bool: True if connection is successful, False otherwise
    """
    try:
        db = SessionLocal()
        # Try to execute a simple query
        db.execute("SELECT 1")
        db.close()
        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False


# Database utility functions
class DatabaseManager:
    """Database management utilities."""
    
    @staticmethod
    def get_table_info():
        """Get information about all tables."""
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        table_info = {}
        for table in tables:
            columns = inspector.get_columns(table)
            table_info[table] = {
                "columns": [col["name"] for col in columns],
                "column_count": len(columns)
            }
        
        return table_info
    
    @staticmethod
    def get_database_size():
        """Get database size (SQLite only)."""
        if settings.database_url.startswith("sqlite"):
            db_path = settings.database_url.replace("sqlite:///", "")
            if os.path.exists(db_path):
                return os.path.getsize(db_path)
        return None
    
    @staticmethod
    def backup_database(backup_path: str):
        """Create database backup (SQLite only)."""
        if settings.database_url.startswith("sqlite"):
            import shutil
            db_path = settings.database_url.replace("sqlite:///", "")
            if os.path.exists(db_path):
                shutil.copy2(db_path, backup_path)
                return True
        return False
