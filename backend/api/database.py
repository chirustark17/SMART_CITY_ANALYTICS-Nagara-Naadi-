"""
Database connection management for Smart City Analytics
This file handles all database connections and session management
"""

import os
import logging
from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from dotenv import load_dotenv
from typing import Generator
import asyncio

load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================
# PostgreSQL Configuration
# ============================================

POSTGRES_URL = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"

# Create SQLAlchemy engine with connection pooling
engine = create_engine(
    POSTGRES_URL,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=False,  # Set to True for SQL debugging
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ============================================
# MongoDB Configuration
# ============================================

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "smart_city_raw")


class DatabaseManager:
    """Enhanced database manager with connection pooling and error handling"""

    def __init__(self):
        self.mongo_client = None
        self.mongo_db = None
        self._connect_mongodb()

    def _connect_mongodb(self):
        """Connect to MongoDB with retry logic"""
        try:
            self.mongo_client = MongoClient(
                MONGODB_URL,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=10000,
                socketTimeoutMS=20000,
                maxPoolSize=50,
                retryWrites=True,
                retryReads=True,
                w="majority",
            )

            # Test connection
            self.mongo_client.admin.command("ismaster")
            self.mongo_db = self.mongo_client[MONGODB_DB]
            logger.info("✅ MongoDB connected successfully")

        except ConnectionFailure as e:
            logger.error(f"❌ MongoDB connection failed: {e}")
            raise e
        except Exception as e:
            logger.error(f"❌ Unexpected MongoDB error: {e}")
            raise e

    def get_mongo_collection(self, collection_name: str):
        """Get MongoDB collection with error handling"""
        try:
            if not self.mongo_db:
                self._connect_mongodb()
            return self.mongo_db[collection_name]
        except Exception as e:
            logger.error(f"Error getting collection {collection_name}: {e}")
            raise e

    def test_mongodb_connection(self) -> bool:
        """Test MongoDB connection"""
        try:
            if self.mongo_client:
                self.mongo_client.admin.command("ismaster")
                return True
        except Exception as e:
            logger.error(f"MongoDB connection test failed: {e}")
        return False

    def close_mongodb(self):
        """Close MongoDB connection"""
        if self.mongo_client:
            self.mongo_client.close()
            logger.info("✅ MongoDB connection closed")


# Global database manager instance
db_manager = DatabaseManager()

# ============================================
# Dependency Functions for FastAPI
# ============================================


def get_db() -> Generator[Session, None, None]:
    """
    Dependency function to get PostgreSQL database session
    Use this in FastAPI endpoints like: db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise e
    finally:
        db.close()


def get_mongo_db():
    """
    Dependency function to get MongoDB database
    Use this in FastAPI endpoints like: mongo_db = Depends(get_mongo_db)
    """
    return db_manager.mongo_db


# ============================================
# Database Health Check Functions
# ============================================


def test_postgresql_connection() -> bool:
    """Test PostgreSQL connection"""
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            return result.fetchone()[0] == 1
    except Exception as e:
        logger.error(f"PostgreSQL connection test failed: {e}")
        return False


def test_all_connections() -> dict:
    """Test all database connections and return status"""
    return {
        "postgresql": test_postgresql_connection(),
        "mongodb": db_manager.test_mongodb_connection(),
    }


# ============================================
# Database Utilities
# ============================================


def create_tables():
    """Create all database tables"""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("✅ All database tables created")
        return True
    except Exception as e:
        logger.error(f"❌ Error creating tables: {e}")
        return False


async def get_database_stats():
    """Get database statistics"""
    stats = {
        "postgresql": {"connected": False, "tables": 0, "total_records": 0},
        "mongodb": {"connected": False, "collections": 0, "total_documents": 0},
    }

    # PostgreSQL stats
    try:
        with engine.connect() as conn:
            # Count tables
            result = conn.execute(
                text(
                    """
                SELECT COUNT(*) FROM information_schema.tables
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            """
                )
            )
            stats["postgresql"]["tables"] = result.fetchone()[0]

            # Count total records (approximate)
            result = conn.execute(
                text(
                    """
                SELECT SUM(n_tup_ins) FROM pg_stat_user_tables
            """
                )
            )
            total = result.fetchone()[0]
            stats["postgresql"]["total_records"] = total if total else 0
            stats["postgresql"]["connected"] = True

    except Exception as e:
        logger.error(f"Error getting PostgreSQL stats: {e}")

    # MongoDB stats
    try:
        if db_manager.mongo_db:
            collections = db_manager.mongo_db.list_collection_names()
            stats["mongodb"]["collections"] = len(collections)

            total_docs = 0
            for collection_name in collections:
                count = db_manager.mongo_db[collection_name].count_documents({})
                total_docs += count

            stats["mongodb"]["total_documents"] = total_docs
            stats["mongodb"]["connected"] = True

    except Exception as e:
        logger.error(f"Error getting MongoDB stats: {e}")

    return stats


# ============================================
# Connection Cleanup
# ============================================


def cleanup_connections():
    """Cleanup all database connections"""
    try:
        # Close SQLAlchemy engine
        engine.dispose()
        logger.info("✅ PostgreSQL connections closed")

        # Close MongoDB
        db_manager.close_mongodb()

    except Exception as e:
        logger.error(f"Error during connection cleanup: {e}")


# Test connections on import
if __name__ == "__main__":
    logger.info("Testing database connections...")
    connections = test_all_connections()
    for db_name, status in connections.items():
        status_icon = "✅" if status else "❌"
        logger.info(f"{status_icon} {db_name}: {'Connected' if status else 'Failed'}")
