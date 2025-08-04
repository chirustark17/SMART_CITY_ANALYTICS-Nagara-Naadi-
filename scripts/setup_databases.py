"""
Database setup script for Smart City Analytics
Run this first after installing PostgreSQL and MongoDB
"""

import os
import sys
import asyncio
import logging
from datetime import datetime
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_postgresql_database():
    """Create PostgreSQL database if it doesn't exist"""
    try:
        # Connect to PostgreSQL server (not specific database)
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            user=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD"),
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()

        # Create database if it doesn't exist
        db_name = os.getenv("POSTGRES_DB", "smart_city")
        cursor.execute(
            f"SELECT 1 FROM pg_catalog.pg_database WHERE datname = '{db_name}'"
        )
        exists = cursor.fetchone()

        if not exists:
            cursor.execute(f"CREATE DATABASE {db_name}")
            logger.info(f"✅ Created PostgreSQL database: {db_name}")
        else:
            logger.info(f"📋 PostgreSQL database {db_name} already exists")

        cursor.close()
        conn.close()
        return True

    except Exception as e:
        logger.error(f"❌ Error creating PostgreSQL database: {e}")
        return False


def setup_postgresql_tables():
    """Create PostgreSQL tables with optimized schema"""
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            database=os.getenv("POSTGRES_DB", "smart_city"),
            user=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD"),
        )
        cursor = conn.cursor()

        # SQL commands to create tables
        sql_commands = [
            """
            CREATE TABLE IF NOT EXISTS weather_logs (
                id SERIAL PRIMARY KEY,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                latitude DECIMAL(10, 8) NOT NULL,
                longitude DECIMAL(11, 8) NOT NULL,
                temperature DECIMAL(5, 2),
                humidity INTEGER CHECK (humidity >= 0 AND humidity <= 100),
                pressure DECIMAL(7, 2),
                wind_speed DECIMAL(5, 2) CHECK (wind_speed >= 0),
                wind_direction INTEGER CHECK (wind_direction >= 0 AND wind_direction <= 359),
                weather_condition VARCHAR(100),
                precipitation DECIMAL(5, 2) DEFAULT 0.0,
                visibility DECIMAL(5, 2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS traffic_hourly (
                id SERIAL PRIMARY KEY,
                timestamp TIMESTAMP NOT NULL,
                latitude DECIMAL(10, 8) NOT NULL,
                longitude DECIMAL(11, 8) NOT NULL,
                location_id VARCHAR(50) NOT NULL,
                vehicle_count INTEGER NOT NULL DEFAULT 0 CHECK (vehicle_count >= 0),
                avg_speed DECIMAL(5, 2) NOT NULL DEFAULT 0 CHECK (avg_speed >= 0),
                congestion_level INTEGER NOT NULL DEFAULT 0 CHECK (congestion_level >= 0 AND congestion_level <= 10),
                lane_occupancy DECIMAL(3, 2) CHECK (lane_occupancy >= 0 AND lane_occupancy <= 1),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(location_id, timestamp)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS air_quality_hourly (
                id SERIAL PRIMARY KEY,
                timestamp TIMESTAMP NOT NULL,
                latitude DECIMAL(10, 8) NOT NULL,
                longitude DECIMAL(11, 8) NOT NULL,
                location_id VARCHAR(50) NOT NULL,
                aqi INTEGER NOT NULL DEFAULT 0 CHECK (aqi >= 0 AND aqi <= 500),
                pm25 DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (pm25 >= 0),
                pm10 DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (pm10 >= 0),
                no2 DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (no2 >= 0),
                so2 DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (so2 >= 0),
                o3 DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (o3 >= 0),
                co DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (co >= 0),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(location_id, timestamp)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS ml_predictions (
                id SERIAL PRIMARY KEY,
                model_type VARCHAR(50) NOT NULL,
                location_id VARCHAR(50) NOT NULL,
                prediction_timestamp TIMESTAMP NOT NULL,
                predicted_values JSONB NOT NULL,
                confidence_score DECIMAL(5, 4) CHECK (confidence_score >= 0 AND confidence_score <= 1),
                model_version VARCHAR(20),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS anomalies (
                id SERIAL PRIMARY KEY,
                location_id VARCHAR(50) NOT NULL,
                anomaly_type VARCHAR(100) NOT NULL,
                severity VARCHAR(20) NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
                anomaly_score DECIMAL(8, 4) NOT NULL,
                affected_metrics JSONB,
                details JSONB,
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP NULL,
                status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'investigating', 'resolved', 'false_positive'))
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS user_sessions (
                id SERIAL PRIMARY KEY,
                session_id VARCHAR(100) UNIQUE NOT NULL,
                user_preferences JSONB,
                last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
        ]

        # Execute table creation
        for i, sql in enumerate(sql_commands, 1):
            cursor.execute(sql)
            logger.info(f"  ✅ Created table {i}/6")

        # Create indexes for better performance
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_weather_timestamp ON weather_logs(timestamp DESC);",
            "CREATE INDEX IF NOT EXISTS idx_traffic_timestamp_location ON traffic_hourly(timestamp DESC, location_id);",
            "CREATE INDEX IF NOT EXISTS idx_air_quality_timestamp_location ON air_quality_hourly(timestamp DESC, location_id);",
            "CREATE INDEX IF NOT EXISTS idx_predictions_model_location_time ON ml_predictions(model_type, location_id, prediction_timestamp DESC);",
            "CREATE INDEX IF NOT EXISTS idx_anomalies_status_detected ON anomalies(status, detected_at DESC) WHERE status = 'active';",
        ]

        for i, index in enumerate(indexes, 1):
            cursor.execute(index)
            logger.info(f"  📊 Created index {i}/{len(indexes)}")

        # Create views for common queries
        views = [
            """
            CREATE OR REPLACE VIEW current_city_status AS
            SELECT
                'traffic' as metric_type,
                AVG(congestion_level) as avg_value,
                COUNT(*) as location_count,
                MAX(timestamp) as last_updated
            FROM traffic_hourly
            WHERE timestamp > NOW() - INTERVAL '1 hour'
            UNION ALL
            SELECT
                'air_quality' as metric_type,
                AVG(aqi) as avg_value,
                COUNT(*) as location_count,
                MAX(timestamp) as last_updated
            FROM air_quality_hourly
            WHERE timestamp > NOW() - INTERVAL '1 hour'
            """,
            """
            CREATE OR REPLACE VIEW active_anomalies AS
            SELECT
                location_id,
                anomaly_type,
                severity,
                detected_at,
                details
            FROM anomalies
            WHERE status = 'active'
            AND detected_at > NOW() - INTERVAL '24 hours'
            ORDER BY
                CASE severity
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    ELSE 4
                END,
                detected_at DESC
            """,
        ]

        for i, view in enumerate(views, 1):
            cursor.execute(view)
            logger.info(f"  👁️  Created view {i}/{len(views)}")

        conn.commit()
        cursor.close()
        conn.close()

        logger.info("✅ PostgreSQL tables setup completed successfully!")
        return True

    except Exception as e:
        logger.error(f"❌ PostgreSQL table setup error: {e}")
        return False


def setup_mongodb_collections():
    """Setup MongoDB collections with validation"""
    try:
        client = MongoClient(os.getenv("MONGODB_URL", "mongodb://localhost:27017"))
        db = client[os.getenv("MONGODB_DB", "smart_city_raw")]

        # Test connection
        client.admin.command("ismaster")
        logger.info("✅ Connected to MongoDB")

        # Collection configurations with validation
        collections_config = {
            "traffic_raw": {
                "validator": {
                    "$jsonSchema": {
                        "bsonType": "object",
                        "required": [
                            "timestamp",
                            "location_id",
                            "latitude",
                            "longitude",
                            "sensor_data",
                        ],
                        "properties": {
                            "timestamp": {"bsonType": "date"},
                            "location_id": {"bsonType": "string", "minLength": 1},
                            "latitude": {
                                "bsonType": "double",
                                "minimum": -90,
                                "maximum": 90,
                            },
                            "longitude": {
                                "bsonType": "double",
                                "minimum": -180,
                                "maximum": 180,
                            },
                            "sensor_data": {
                                "bsonType": "object",
                                "required": [
                                    "vehicle_count",
                                    "avg_speed",
                                    "congestion_level",
                                ],
                                "properties": {
                                    "vehicle_count": {"bsonType": "int", "minimum": 0},
                                    "avg_speed": {"bsonType": "double", "minimum": 0},
                                    "congestion_level": {
                                        "bsonType": "int",
                                        "minimum": 0,
                                        "maximum": 10,
                                    },
                                },
                            },
                        },
                    }
                }
            },
            "air_quality_raw": {
                "validator": {
                    "$jsonSchema": {
                        "bsonType": "object",
                        "required": [
                            "timestamp",
                            "location_id",
                            "latitude",
                            "longitude",
                            "sensor_data",
                        ],
                        "properties": {
                            "timestamp": {"bsonType": "date"},
                            "location_id": {"bsonType": "string", "minLength": 1},
                            "latitude": {
                                "bsonType": "double",
                                "minimum": -90,
                                "maximum": 90,
                            },
                            "longitude": {
                                "bsonType": "double",
                                "minimum": -180,
                                "maximum": 180,
                            },
                            "sensor_data": {
                                "bsonType": "object",
                                "required": ["aqi", "pm25"],
                                "properties": {
                                    "aqi": {
                                        "bsonType": "int",
                                        "minimum": 0,
                                        "maximum": 500,
                                    },
                                    "pm25": {"bsonType": "double", "minimum": 0},
                                },
                            },
                        },
                    }
                }
            },
            "weather_raw": {
                "validator": {
                    "$jsonSchema": {
                        "bsonType": "object",
                        "required": ["timestamp", "weather_data"],
                        "properties": {
                            "timestamp": {"bsonType": "date"},
                            "weather_data": {"bsonType": "object"},
                        },
                    }
                }
            },
        }

        # Create collections
        for collection_name, config in collections_config.items():
            try:
                db.create_collection(collection_name, **config)
                logger.info(f"  ✅ Created MongoDB collection: {collection_name}")
            except Exception as e:
                if "already exists" in str(e):
                    logger.info(f"  📋 Collection {collection_name} already exists")
                else:
                    logger.warning(f"  ⚠️  {collection_name}: {e}")

        # Create indexes
        index_definitions = [
            ("traffic_raw", [("timestamp", -1), ("location_id", 1)]),
            ("air_quality_raw", [("timestamp", -1), ("location_id", 1)]),
            ("weather_raw", [("timestamp", -1)]),
        ]

        for collection_name, index_spec in index_definitions:
            db[collection_name].create_index(index_spec, background=True)
            logger.info(f"  📊 Created index on {collection_name}")

        # Set TTL for automatic cleanup (30 days)
        for collection_name in ["traffic_raw", "air_quality_raw", "weather_raw"]:
            db[collection_name].create_index(
                "timestamp", expireAfterSeconds=30 * 24 * 60 * 60
            )

        logger.info("✅ MongoDB collections setup completed!")
        client.close()
        return True

    except Exception as e:
        logger.error(f"❌ MongoDB setup error: {e}")
        return False


def test_connections():
    """Test all database connections"""
    logger.info("🧪 Testing database connections...")

    success = True

    # Test PostgreSQL
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            database=os.getenv("POSTGRES_DB", "smart_city"),
            user=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD"),
        )
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        logger.info(f"  ✅ PostgreSQL: {version[:50]}...")
        cursor.close()
        conn.close()

    except Exception as e:
        logger.error(f"  ❌ PostgreSQL connection failed: {e}")
        success = False

    # Test MongoDB
    try:
        client = MongoClient(os.getenv("MONGODB_URL", "mongodb://localhost:27017"))
        server_info = client.server_info()
        logger.info(f"  ✅ MongoDB: Version {server_info['version']}")
        client.close()

    except Exception as e:
        logger.error(f"  ❌ MongoDB connection failed: {e}")
        success = False

    return success


def main():
    """Main setup function"""
    print("🚀 Smart City Database Setup")
    print("=" * 50)

    # Check environment file
    if not os.path.exists(".env"):
        logger.error("❌ .env file not found! Please create it from .env.example")
        return False

    success = True

    # Check required environment variables
    required_vars = [
        "POSTGRES_HOST",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_DB",
    ]
    missing_vars = [var for var in required_vars if not os.getenv(var)]

    if missing_vars:
        logger.error(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        logger.error("Please update your .env file with the correct values")
        return False

    # Setup PostgreSQL
    logger.info("🔧 Setting up PostgreSQL...")
    if create_postgresql_database() and setup_postgresql_tables():
        logger.info("✅ PostgreSQL setup completed")
    else:
        success = False

    # Setup MongoDB
    logger.info("🔧 Setting up MongoDB...")
    if setup_mongodb_collections():
        logger.info("✅ MongoDB setup completed")
    else:
        success = False

    # Test connections
    if test_connections():
        logger.info("✅ All database connections successful")
    else:
        success = False

    if success:
        print("\n🎉 Database setup completed successfully!")
        print("\nNext steps:")
        print("1. Install Python dependencies: pip install -r requirements.txt")
        print("2. Run data ingestion: python backend/services/data_ingestion.py")
        print("3. Start the API server: python backend/api/main.py")
        print("4. Open browser to: http://localhost:8000")
    else:
        print("\n❌ Database setup failed. Please check the errors above.")
        print("\nTroubleshooting tips:")
        print("- Ensure PostgreSQL and MongoDB are running")
        print("- Check your .env file has correct database credentials")
        print("- Verify database user has proper permissions")

    return success


if __name__ == "__main__":
    main()
