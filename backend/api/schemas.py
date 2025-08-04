"""
Pydantic schemas for Smart City Analytics API
Defines request/response models for API endpoints
"""

from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum

# ============================================
# Enums
# ============================================


class MapOverlayType(str, Enum):
    traffic = "traffic"
    air_quality = "air_quality"
    weather = "weather"


class SeverityLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class AnomalyStatus(str, Enum):
    active = "active"
    investigating = "investigating"
    resolved = "resolved"
    false_positive = "false_positive"


# ============================================
# Request Models
# ============================================


class LocationRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90, description="Latitude coordinate")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude coordinate")


class PredictionRequest(LocationRequest):
    hours: int = Field(3, ge=1, le=24, description="Hours ahead for prediction")


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500, description="User query")
    context: Optional[Dict[str, Any]] = None


class TimeRangeRequest(BaseModel):
    start_time: datetime
    end_time: datetime

    @validator("end_time")
    def end_time_must_be_after_start(cls, v, values):
        if "start_time" in values and v <= values["start_time"]:
            raise ValueError("end_time must be after start_time")
        return v


# ============================================
# Response Models
# ============================================


class TrafficPredictionResponse(BaseModel):
    location_id: str
    latitude: float
    longitude: float
    current_congestion: int = Field(..., ge=0, le=10)
    predicted_congestion: List[int]
    prediction_hours: List[int]
    confidence_score: float = Field(..., ge=0, le=1)
    last_updated: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class AirQualityPredictionResponse(BaseModel):
    location_id: str
    latitude: float
    longitude: float
    current_aqi: int = Field(..., ge=0, le=500)
    predicted_aqi: List[int]
    pollutant_breakdown: Dict[str, float]
    prediction_hours: List[int]
    confidence_score: float = Field(..., ge=0, le=1)
    health_advisory: str
    last_updated: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class MapOverlayResponse(BaseModel):
    type: str
    features: List[Dict[str, Any]]
    last_updated: datetime
    total_features: int = Field(..., ge=0)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class ChatResponse(BaseModel):
    response: str
    action_taken: Optional[str] = None
    data_provided: Optional[Dict[str, Any]] = None
    confidence: float = Field(..., ge=0, le=1)
    timestamp: datetime = Field(default_factory=datetime.now)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class DashboardOverviewResponse(BaseModel):
    timestamp: datetime
    system_status: Dict[str, Any]
    traffic: Dict[str, Any]
    air_quality: Dict[str, Any]
    weather: Dict[str, Any]
    alerts: List[Dict[str, Any]]
    recent_activities: List[Dict[str, Any]]

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class HealthCheckResponse(BaseModel):
    status: str
    timestamp: datetime
    version: str
    uptime: Optional[str] = None
    services: Dict[str, Any]
    metrics: Dict[str, Any]

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class AnomalyResponse(BaseModel):
    id: int
    location_id: str
    anomaly_type: str
    severity: SeverityLevel
    anomaly_score: float
    details: Optional[Dict[str, Any]] = None
    detected_at: datetime
    resolved_at: Optional[datetime] = None
    status: AnomalyStatus

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class DatabaseStatsResponse(BaseModel):
    postgresql: Dict[str, Any]
    mongodb: Dict[str, Any]
    last_updated: datetime = Field(default_factory=datetime.now)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# ============================================
# WebSocket Models
# ============================================


class WebSocketMessage(BaseModel):
    type: str
    data: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    room: Optional[str] = "default"

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class WebSocketResponse(BaseModel):
    type: str
    status: str
    message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.now)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# ============================================
# Data Models (for internal use)
# ============================================


class WeatherData(BaseModel):
    timestamp: datetime
    latitude: float
    longitude: float
    temperature: float
    humidity: int
    pressure: float
    wind_speed: float
    wind_direction: int
    weather_condition: str
    precipitation: float = 0.0


class TrafficData(BaseModel):
    timestamp: datetime
    location_id: str
    latitude: float
    longitude: float
    vehicle_count: int
    avg_speed: float
    congestion_level: int


class AirQualityData(BaseModel):
    timestamp: datetime
    location_id: str
    latitude: float
    longitude: float
    aqi: int
    pm25: float
    pm10: float = 0.0
    no2: float
    o3: float
    co: float = 0.0
    so2: float = 0.0


# ============================================
# Validation Functions
# ============================================


def validate_coordinates(latitude: float, longitude: float) -> bool:
    """Validate coordinate ranges"""
    return -90 <= latitude <= 90 and -180 <= longitude <= 180


def validate_aqi(aqi: int) -> bool:
    """Validate AQI range"""
    return 0 <= aqi <= 500


def validate_congestion_level(level: int) -> bool:
    """Validate traffic congestion level"""
    return 0 <= level <= 10
