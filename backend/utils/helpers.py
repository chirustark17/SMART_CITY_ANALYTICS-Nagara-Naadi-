"""
Helper utility functions
"""

import uuid
import math
from datetime import datetime, timedelta
from typing import Tuple, Dict, Any, Optional
import hashlib


def generate_id(prefix: str = "") -> str:
    """Generate unique ID"""
    return f"{prefix}{uuid.uuid4().hex[:8]}"


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points using Haversine formula"""
    R = 6371  # Earth's radius in kilometers

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = math.sin(delta_lat / 2) * math.sin(delta_lat / 2) + math.cos(
        lat1_rad
    ) * math.cos(lat2_rad) * math.sin(delta_lon / 2) * math.sin(delta_lon / 2)

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = R * c

    return distance


def get_time_range(period: str) -> Tuple[datetime, datetime]:
    """Get start and end times for a period"""
    end_time = datetime.now()

    if period == "1h":
        start_time = end_time - timedelta(hours=1)
    elif period == "6h":
        start_time = end_time - timedelta(hours=6)
    elif period == "24h":
        start_time = end_time - timedelta(hours=24)
    elif period == "7d":
        start_time = end_time - timedelta(days=7)
    elif period == "30d":
        start_time = end_time - timedelta(days=30)
    else:
        start_time = end_time - timedelta(hours=24)  # Default to 24h

    return start_time, end_time


def hash_data(data: str) -> str:
    """Generate hash of data"""
    return hashlib.sha256(data.encode()).hexdigest()[:16]


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers"""
    try:
        return numerator / denominator if denominator != 0 else default
    except (TypeError, ZeroDivisionError):
        return default


def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp value between min and max"""
    return max(min_val, min(value, max_val))
