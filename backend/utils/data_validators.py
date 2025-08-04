"""
Data validation utilities for Smart City Analytics
"""

import re
from datetime import datetime
from typing import Dict, Any, Optional, List, Union
import logging

logger = logging.getLogger(__name__)


def validate_coordinates(latitude: float, longitude: float) -> bool:
    """Validate geographic coordinates"""
    try:
        return -90 <= latitude <= 90 and -180 <= longitude <= 180
    except (TypeError, ValueError):
        return False


def validate_timestamp(timestamp: Union[str, datetime]) -> bool:
    """Validate timestamp format"""
    try:
        if isinstance(timestamp, str):
            datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        elif isinstance(timestamp, datetime):
            return True
        else:
            return False
        return True
    except (ValueError, TypeError):
        return False


def validate_sensor_data(data: Dict[str, Any], data_type: str) -> Dict[str, Any]:
    """Validate sensor data based on type"""
    errors = []
    validated_data = data.copy()

    if data_type == "traffic":
        errors.extend(_validate_traffic_data(validated_data))
    elif data_type == "air_quality":
        errors.extend(_validate_air_quality_data(validated_data))
    elif data_type == "weather":
        errors.extend(_validate_weather_data(validated_data))

    return {"valid": len(errors) == 0, "errors": errors, "data": validated_data}


def _validate_traffic_data(data: Dict[str, Any]) -> List[str]:
    """Validate traffic sensor data"""
    errors = []

    # Congestion level validation
    congestion = data.get("congestion_level")
    if congestion is not None:
        if not isinstance(congestion, (int, float)) or not 0 <= congestion <= 10:
            errors.append("Congestion level must be between 0 and 10")

    # Speed validation
    speed = data.get("avg_speed")
    if speed is not None:
        if not isinstance(speed, (int, float)) or speed < 0 or speed > 200:
            errors.append("Speed must be between 0 and 200 km/h")

    # Vehicle count validation
    vehicles = data.get("vehicle_count")
    if vehicles is not None:
        if not isinstance(vehicles, int) or vehicles < 0:
            errors.append("Vehicle count must be a non-negative integer")

    return errors


def _validate_air_quality_data(data: Dict[str, Any]) -> List[str]:
    """Validate air quality sensor data"""
    errors = []

    # AQI validation
    aqi = data.get("aqi")
    if aqi is not None:
        if not isinstance(aqi, (int, float)) or not 0 <= aqi <= 500:
            errors.append("AQI must be between 0 and 500")

    # PM2.5 validation
    pm25 = data.get("pm25")
    if pm25 is not None:
        if not isinstance(pm25, (int, float)) or pm25 < 0:
            errors.append("PM2.5 must be non-negative")

    # NO2 validation
    no2 = data.get("no2")
    if no2 is not None:
        if not isinstance(no2, (int, float)) or no2 < 0:
            errors.append("NO2 must be non-negative")

    return errors


def _validate_weather_data(data: Dict[str, Any]) -> List[str]:
    """Validate weather sensor data"""
    errors = []

    # Temperature validation
    temp = data.get("temperature")
    if temp is not None:
        if not isinstance(temp, (int, float)) or not -50 <= temp <= 60:
            errors.append("Temperature must be between -50 and 60°C")

    # Humidity validation
    humidity = data.get("humidity")
    if humidity is not None:
        if not isinstance(humidity, (int, float)) or not 0 <= humidity <= 100:
            errors.append("Humidity must be between 0 and 100%")

    # Wind speed validation
    wind = data.get("wind_speed")
    if wind is not None:
        if not isinstance(wind, (int, float)) or wind < 0:
            errors.append("Wind speed must be non-negative")

    return errors
