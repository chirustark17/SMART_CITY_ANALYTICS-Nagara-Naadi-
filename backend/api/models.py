"""
SQLAlchemy models for Smart City Analytics
Defines the database schema and relationships
"""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    Boolean,
    JSON,
    Text,
    Index,
)
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB
from .database import Base


class WeatherLog(Base):
    """Weather data model"""

    __tablename__ = "weather_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    temperature = Column(Float)
    humidity = Column(Integer)
    pressure = Column(Float)
    wind_speed = Column(Float)
    wind_direction = Column(Integer)
    weather_condition = Column(String(100))
    precipitation = Column(Float, default=0.0)
    visibility = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Indexes
    __table_args__ = (
        Index("idx_weather_timestamp", "timestamp"),
        Index("idx_weather_location", "latitude", "longitude"),
    )


class TrafficHourly(Base):
    """Traffic data model"""

    __tablename__ = "traffic_hourly"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location_id = Column(String(50), nullable=False)
    vehicle_count = Column(Integer, default=0)
    avg_speed = Column(Float, default=0.0)
    congestion_level = Column(Integer, default=0)
    lane_occupancy = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Indexes
    __table_args__ = (
        Index("idx_traffic_timestamp_location", "timestamp", "location_id"),
        Index("idx_traffic_congestion", "congestion_level"),
    )


class AirQualityHourly(Base):
    """Air quality data model"""

    __tablename__ = "air_quality_hourly"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location_id = Column(String(50), nullable=False)
    aqi = Column(Integer, default=0)
    pm25 = Column(Float, default=0.0)
    pm10 = Column(Float, default=0.0)
    no2 = Column(Float, default=0.0)
    so2 = Column(Float, default=0.0)
    o3 = Column(Float, default=0.0)
    co = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Indexes
    __table_args__ = (
        Index("idx_air_quality_timestamp_location", "timestamp", "location_id"),
        Index("idx_air_quality_aqi", "aqi"),
    )


class MLPrediction(Base):
    """ML model predictions"""

    __tablename__ = "ml_predictions"

    id = Column(Integer, primary_key=True, index=True)
    model_type = Column(String(50), nullable=False)
    location_id = Column(String(50), nullable=False)
    prediction_timestamp = Column(DateTime(timezone=True), nullable=False)
    predicted_values = Column(JSONB)
    confidence_score = Column(Float)
    model_version = Column(String(20))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Indexes
    __table_args__ = (
        Index(
            "idx_predictions_model_location_time",
            "model_type",
            "location_id",
            "prediction_timestamp",
        ),
    )


class Anomaly(Base):
    """Anomaly detection results"""

    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(String(50), nullable=False)
    anomaly_type = Column(String(100), nullable=False)
    severity = Column(String(20), nullable=False)  # low, medium, high, critical
    anomaly_score = Column(Float, nullable=False)
    affected_metrics = Column(JSONB)
    details = Column(JSONB)
    detected_at = Column(DateTime(timezone=True), server_default=func.now())
    resolved_at = Column(DateTime(timezone=True))
    status = Column(
        String(20), default="active"
    )  # active, investigating, resolved, false_positive

    # Indexes
    __table_args__ = (
        Index("idx_anomalies_status_detected", "status", "detected_at"),
        Index("idx_anomalies_location_severity", "location_id", "severity"),
    )


class UserSession(Base):
    """User session management"""

    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, nullable=False, index=True)
    user_preferences = Column(JSONB)
    last_activity = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
