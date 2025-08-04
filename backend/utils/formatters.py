"""
Response formatting utilities
"""

from datetime import datetime
from typing import Dict, Any, Optional, List
import json


def format_response(
    data: Any, message: str = "Success", status_code: int = 200
) -> Dict[str, Any]:
    """Format successful API response"""
    return {
        "status": "success",
        "message": message,
        "data": data,
        "timestamp": datetime.now().isoformat(),
        "status_code": status_code,
    }


def format_error_response(
    error: str, status_code: int = 400, details: Optional[Dict] = None
) -> Dict[str, Any]:
    """Format error response"""
    response = {
        "status": "error",
        "error": error,
        "timestamp": datetime.now().isoformat(),
        "status_code": status_code,
    }

    if details:
        response["details"] = details

    return response


def format_validation_error(errors: List[str]) -> Dict[str, Any]:
    """Format validation error response"""
    return format_error_response(
        error="Validation failed",
        status_code=422,
        details={"validation_errors": errors},
    )


def format_geojson_feature(
    lat: float, lon: float, properties: Dict[str, Any]
) -> Dict[str, Any]:
    """Format data as GeoJSON feature"""
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": properties,
    }


def format_time_series(
    data: List[Dict], time_field: str = "timestamp", value_field: str = "value"
) -> Dict[str, Any]:
    """Format data as time series"""
    return {
        "type": "time_series",
        "data": [
            {"time": item[time_field], "value": item[value_field]}
            for item in data
            if time_field in item and value_field in item
        ],
        "count": len(data),
    }
