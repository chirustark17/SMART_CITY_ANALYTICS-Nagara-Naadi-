"""
Smart City Urban Analytics - Main FastAPI Application
This is the core application file that handles all API endpoints and real-time features
"""

import asyncio
import os
import logging
import json
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import uvicorn
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
    BackgroundTasks,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import text

# Import local modules
from .database import (
    get_db,
    get_mongo_db,
    db_manager,
    test_all_connections,
    get_database_stats,
)
from .schemas import *
from .models import *

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("logs/smart_city.log"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)

# Create logs directory if it doesn't exist
os.makedirs("logs", exist_ok=True)

# Global variables
websocket_manager = None
background_tasks_running = False

# ============================================
# WebSocket Manager for Real-time Updates
# ============================================


class WebSocketConnectionManager:
    """Manages WebSocket connections and broadcasting"""

    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
        self.connection_data: Dict[WebSocket, Dict] = {}

    async def connect(self, websocket: WebSocket, room: str = "default"):
        """Connect client to a room"""
        await websocket.accept()

        if room not in self.active_connections:
            self.active_connections[room] = []

        self.active_connections[room].append(websocket)
        self.connection_data[websocket] = {
            "room": room,
            "connected_at": datetime.now(),
            "last_ping": datetime.now(),
        }

        logger.info(
            f"WebSocket connected to room {room}. Total: {self.get_connection_count()}"
        )

    def disconnect(self, websocket: WebSocket):
        """Disconnect client"""
        if websocket in self.connection_data:
            room = self.connection_data[websocket]["room"]

            if room in self.active_connections:
                self.active_connections[room].remove(websocket)
                if not self.active_connections[room]:
                    del self.active_connections[room]

            del self.connection_data[websocket]

    async def send_personal_message(self, websocket: WebSocket, message: dict):
        """Send message to specific client"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            self.disconnect(websocket)

    async def broadcast_to_room(self, room: str, message: dict):
        """Broadcast to all clients in a room"""
        if room in self.active_connections:
            disconnected = []

            for connection in self.active_connections[room]:
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected.append(connection)

            for connection in disconnected:
                self.disconnect(connection)

    async def broadcast_to_all(self, message: dict):
        """Broadcast to all connected clients"""
        for room in list(self.active_connections.keys()):
            await self.broadcast_to_room(room, message)

    def get_connection_count(self) -> int:
        """Get total connection count"""
        return sum(len(connections) for connections in self.active_connections.values())


# ============================================
# Application Lifespan Management
# ============================================


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown"""
    global websocket_manager, background_tasks_running

    # Startup
    logger.info("🚀 Starting Smart City Analytics API...")

    try:
        # Initialize WebSocket manager
        websocket_manager = WebSocketConnectionManager()

        # Start background tasks
        background_tasks_running = True
        asyncio.create_task(broadcast_real_time_data())
        asyncio.create_task(cleanup_old_data())

        logger.info("✅ Application startup completed")

    except Exception as e:
        logger.error(f"❌ Startup error: {e}")
        raise

    yield

    # Shutdown
    logger.info("🔄 Shutting down application...")
    background_tasks_running = False
    db_manager.close_mongodb()
    logger.info("✅ Shutdown completed")


# ============================================
# FastAPI App Configuration
# ============================================

app = FastAPI(
    title="Smart City Urban Analytics API",
    description="Real-time urban analytics platform with AI-powered insights",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# Middleware
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="frontend"), name="static")

# ============================================
# Background Tasks
# ============================================


async def broadcast_real_time_data():
    """Background task to broadcast real-time updates"""
    while background_tasks_running:
        try:
            if websocket_manager and websocket_manager.get_connection_count() > 0:
                # Generate real-time data
                current_time = datetime.now()

                # Simulate real-time data (replace with actual data queries)
                data = {
                    "type": "live_update",
                    "timestamp": current_time.isoformat(),
                    "data": {
                        "traffic": {
                            "avg_congestion": 3.2
                            + (hash(str(current_time.minute)) % 5),
                            "avg_speed": 42.5 + (hash(str(current_time.second)) % 10),
                            "status": "smooth",
                        },
                        "air_quality": {
                            "avg_aqi": 45 + (hash(str(current_time.hour)) % 20),
                            "status": "good",
                        },
                        "system": {
                            "active_connections": websocket_manager.get_connection_count(),
                            "timestamp": current_time.isoformat(),
                        },
                    },
                }

                await websocket_manager.broadcast_to_all(data)

            await asyncio.sleep(30)  # Broadcast every 30 seconds

        except Exception as e:
            logger.error(f"Broadcast error: {e}")
            await asyncio.sleep(60)


async def cleanup_old_data():
    """Background task to cleanup old data"""
    while background_tasks_running:
        try:
            # Cleanup every hour
            await asyncio.sleep(3600)

            # This would contain actual cleanup logic
            logger.info("Running data cleanup...")

        except Exception as e:
            logger.error(f"Cleanup error: {e}")


# ============================================
# WebSocket Endpoints
# ============================================


@app.websocket("/ws/{room}")
async def websocket_endpoint(websocket: WebSocket, room: str = "default"):
    """WebSocket endpoint for real-time updates"""
    await websocket_manager.connect(websocket, room)

    try:
        # Send welcome message
        await websocket_manager.send_personal_message(
            websocket,
            {
                "type": "connection",
                "status": "connected",
                "room": room,
                "timestamp": datetime.now().isoformat(),
                "message": f"Connected to Smart City Analytics - Room: {room}",
            },
        )

        # Message handling loop
        while True:
            try:
                data = await websocket.receive_json()

                if data.get("type") == "ping":
                    await websocket_manager.send_personal_message(
                        websocket,
                        {"type": "pong", "timestamp": datetime.now().isoformat()},
                    )

                elif data.get("type") == "request_update":
                    # Send current data
                    await send_current_data_update(websocket)

            except Exception as e:
                logger.error(f"WebSocket message error: {e}")
                break

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected from room {room}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        websocket_manager.disconnect(websocket)


async def send_current_data_update(websocket: WebSocket):
    """Send current data to specific WebSocket"""
    try:
        current_data = {
            "type": "data_update",
            "timestamp": datetime.now().isoformat(),
            "data": {
                "traffic": {"avg_congestion": 3.2, "status": "smooth"},
                "air_quality": {"avg_aqi": 45, "status": "good"},
                "weather": {"temperature": 22, "condition": "Partly Cloudy"},
            },
        }
        await websocket_manager.send_personal_message(websocket, current_data)
    except Exception as e:
        logger.error(f"Error sending data update: {e}")


# ============================================
# Main API Endpoints
# ============================================


@app.get("/")
async def serve_frontend():
    """Serve the main frontend application"""
    try:
        with open("frontend/index.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    except FileNotFoundError:
        return HTMLResponse(
            content="""
            <html>
                <head><title>Smart City Analytics</title></head>
                <body>
                    <h1>Smart City Analytics API</h1>
                    <p>Frontend files not found. Please ensure frontend/index.html exists.</p>
                    <p>API Documentation: <a href="/api/docs">/api/docs</a></p>
                </body>
            </html>
            """,
            status_code=404,
        )


@app.get("/api/health", response_model=HealthCheckResponse)
async def health_check():
    """Comprehensive health check endpoint"""
    try:
        current_time = datetime.now()

        # Test database connections
        db_status = test_all_connections()

        # Get database stats
        db_stats = await get_database_stats()

        health_data = {
            "status": "healthy" if all(db_status.values()) else "degraded",
            "timestamp": current_time,
            "version": "2.0.0",
            "services": {
                "postgresql": {
                    "status": "healthy" if db_status["postgresql"] else "unhealthy"
                },
                "mongodb": {
                    "status": "healthy" if db_status["mongodb"] else "unhealthy"
                },
                "websockets": {
                    "status": "healthy",
                    "active_connections": (
                        websocket_manager.get_connection_count()
                        if websocket_manager
                        else 0
                    ),
                },
            },
            "metrics": {
                "database_stats": db_stats,
                "active_websocket_connections": (
                    websocket_manager.get_connection_count() if websocket_manager else 0
                ),
            },
        }

        return health_data

    except Exception as e:
        logger.error(f"Health check error: {e}")
        raise HTTPException(status_code=503, detail=f"Health check failed: {str(e)}")


@app.get("/api/dashboard/overview", response_model=DashboardOverviewResponse)
async def get_dashboard_overview(db: Session = Depends(get_db)):
    """Get comprehensive dashboard overview"""
    try:
        current_time = datetime.now()

        # Get traffic data (last hour)
        traffic_query = text(
            """
            SELECT
                AVG(congestion_level) as avg_congestion,
                AVG(avg_speed) as avg_speed,
                COUNT(*) as data_points
            FROM traffic_hourly
            WHERE timestamp > :hour_ago
        """
        )

        traffic_result = db.execute(
            traffic_query, {"hour_ago": current_time - timedelta(hours=1)}
        ).fetchone()

        # Get air quality data (last hour)
        air_query = text(
            """
            SELECT
                AVG(aqi) as avg_aqi,
                AVG(pm25) as avg_pm25,
                COUNT(*) as data_points
            FROM air_quality_hourly
            WHERE timestamp > :hour_ago
        """
        )

        air_result = db.execute(
            air_query, {"hour_ago": current_time - timedelta(hours=1)}
        ).fetchone()

        # Get weather data (latest)
        weather_query = text(
            """
            SELECT temperature, weather_condition, humidity, wind_speed
            FROM weather_logs
            ORDER BY timestamp DESC
            LIMIT 1
        """
        )

        weather_result = db.execute(weather_query).fetchone()

        # Get active anomalies
        anomaly_query = text(
            """
            SELECT COUNT(*) as active_anomalies
            FROM anomalies
            WHERE status = 'active' AND detected_at > :day_ago
        """
        )

        anomaly_result = db.execute(
            anomaly_query, {"day_ago": current_time - timedelta(days=1)}
        ).fetchone()

        dashboard_data = {
            "timestamp": current_time,
            "system_status": {
                "active_sensors": 24,
                "websocket_connections": (
                    websocket_manager.get_connection_count() if websocket_manager else 0
                ),
                "data_points_per_hour": (
                    traffic_result.data_points if traffic_result else 0
                )
                + (air_result.data_points if air_result else 0),
                "system_health": "operational",
            },
            "traffic": {
                "avg_congestion": (
                    float(traffic_result.avg_congestion)
                    if traffic_result and traffic_result.avg_congestion
                    else 3.2
                ),
                "avg_speed": (
                    float(traffic_result.avg_speed)
                    if traffic_result and traffic_result.avg_speed
                    else 42.5
                ),
                "status": "smooth",
                "trend": "stable",
            },
            "air_quality": {
                "avg_aqi": (
                    int(air_result.avg_aqi) if air_result and air_result.avg_aqi else 45
                ),
                "avg_pm25": (
                    float(air_result.avg_pm25)
                    if air_result and air_result.avg_pm25
                    else 12.3
                ),
                "status": "good",
                "trend": "stable",
            },
            "weather": {
                "temperature": (
                    float(weather_result.temperature)
                    if weather_result and weather_result.temperature
                    else 22.0
                ),
                "condition": (
                    weather_result.weather_condition
                    if weather_result and weather_result.weather_condition
                    else "Partly Cloudy"
                ),
                "humidity": (
                    int(weather_result.humidity)
                    if weather_result and weather_result.humidity
                    else 65
                ),
                "wind_speed": (
                    float(weather_result.wind_speed)
                    if weather_result and weather_result.wind_speed
                    else 5.2
                ),
            },
            "alerts": [],
            "recent_activities": [
                {
                    "type": "system",
                    "message": "Real-time monitoring active",
                    "timestamp": current_time.isoformat(),
                }
            ],
        }

        return dashboard_data

    except Exception as e:
        logger.error(f"Dashboard overview error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve dashboard data")


@app.get("/api/predictions/traffic", response_model=TrafficPredictionResponse)
async def get_traffic_prediction(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    hours: int = Query(3, ge=1, le=24),
    db: Session = Depends(get_db),
):
    """Get traffic congestion predictions"""
    try:
        # Find nearest location
        location_query = text(
            """
            SELECT DISTINCT location_id, latitude, longitude, congestion_level, avg_speed, timestamp
            FROM traffic_hourly
            WHERE ABS(latitude - :lat) < 0.01 AND ABS(longitude - :lon) < 0.01
            ORDER BY timestamp DESC
            LIMIT 1
        """
        )

        current_data = db.execute(location_query, {"lat": lat, "lon": lon}).fetchone()

        if not current_data:
            # Return mock prediction if no data found
            current_data_mock = type(
                "MockData",
                (),
                {
                    "location_id": f'location_{hash(f"{lat},{lon}") % 1000}',
                    "latitude": lat,
                    "longitude": lon,
                    "congestion_level": 3,
                    "avg_speed": 42.5,
                    "timestamp": datetime.now(),
                },
            )()
            current_data = current_data_mock

        # Generate predictions (simplified - replace with actual ML model)
        base_congestion = current_data.congestion_level
        predictions = []

        for hour in range(1, hours + 1):
            # Simple prediction logic (replace with actual ML model)
            hour_of_day = (datetime.now().hour + hour) % 24
            if hour_of_day in [7, 8, 17, 18, 19]:  # Rush hours
                pred = min(10, base_congestion + 2)
            elif hour_of_day in [22, 23, 0, 1, 2, 3, 4, 5]:  # Night
                pred = max(1, base_congestion - 2)
            else:
                pred = base_congestion

            predictions.append(pred)

        return TrafficPredictionResponse(
            location_id=current_data.location_id,
            latitude=current_data.latitude,
            longitude=current_data.longitude,
            current_congestion=current_data.congestion_level,
            predicted_congestion=predictions,
            prediction_hours=list(range(1, hours + 1)),
            confidence_score=0.85,
            last_updated=current_data.timestamp,
        )

    except Exception as e:
        logger.error(f"Traffic prediction error: {e}")
        raise HTTPException(
            status_code=500, detail="Failed to generate traffic prediction"
        )


@app.get("/api/predictions/air_quality", response_model=AirQualityPredictionResponse)
async def get_air_quality_prediction(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    hours: int = Query(3, ge=1, le=24),
    db: Session = Depends(get_db),
):
    """Get air quality predictions"""
    try:
        # Find nearest location
        location_query = text(
            """
            SELECT DISTINCT location_id, latitude, longitude, aqi, pm25, no2, o3, timestamp
            FROM air_quality_hourly
            WHERE ABS(latitude - :lat) < 0.01 AND ABS(longitude - :lon) < 0.01
            ORDER BY timestamp DESC
            LIMIT 1
        """
        )

        current_data = db.execute(location_query, {"lat": lat, "lon": lon}).fetchone()

        if not current_data:
            # Return mock prediction if no data found
            current_data_mock = type(
                "MockData",
                (),
                {
                    "location_id": f'location_{hash(f"{lat},{lon}") % 1000}',
                    "latitude": lat,
                    "longitude": lon,
                    "aqi": 45,
                    "pm25": 12.3,
                    "no2": 25.4,
                    "o3": 65.2,
                    "timestamp": datetime.now(),
                },
            )()
            current_data = current_data_mock

        # Generate predictions (simplified)
        base_aqi = current_data.aqi
        predictions = []

        for hour in range(1, hours + 1):
            # Simple prediction logic
            hour_of_day = (datetime.now().hour + hour) % 24
            if hour_of_day in [7, 8, 17, 18, 19]:  # Rush hours
                pred = min(200, base_aqi + 10)
            elif hour_of_day in [22, 23, 0, 1, 2, 3, 4, 5]:  # Night
                pred = max(10, base_aqi - 5)
            else:
                pred = base_aqi

            predictions.append(pred)

        # Generate health advisory
        latest_aqi = predictions[-1] if predictions else base_aqi
        if latest_aqi <= 50:
            health_advisory = (
                "Air quality is satisfactory. Great for outdoor activities."
            )
        elif latest_aqi <= 100:
            health_advisory = "Air quality is acceptable for most people."
        elif latest_aqi <= 150:
            health_advisory = (
                "Sensitive individuals should limit prolonged outdoor exposure."
            )
        else:
            health_advisory = "Everyone should limit outdoor activities."

        return AirQualityPredictionResponse(
            location_id=current_data.location_id,
            latitude=current_data.latitude,
            longitude=current_data.longitude,
            current_aqi=current_data.aqi,
            predicted_aqi=predictions,
            pollutant_breakdown={
                "pm25": float(current_data.pm25),
                "no2": float(current_data.no2),
                "o3": float(current_data.o3),
            },
            prediction_hours=list(range(1, hours + 1)),
            confidence_score=0.82,
            health_advisory=health_advisory,
            last_updated=current_data.timestamp,
        )

    except Exception as e:
        logger.error(f"Air quality prediction error: {e}")
        raise HTTPException(
            status_code=500, detail="Failed to generate air quality prediction"
        )


@app.get("/api/map/overlays", response_model=MapOverlayResponse)
async def get_map_overlays(
    overlay_type: MapOverlayType = Query(...), db: Session = Depends(get_db)
):
    """Get GeoJSON data for map overlays"""
    try:
        features = []
        current_time = datetime.now()

        if overlay_type == MapOverlayType.traffic:
            query = text(
                """
                SELECT DISTINCT ON (location_id)
                    location_id, latitude, longitude, congestion_level,
                    vehicle_count, avg_speed, timestamp
                FROM traffic_hourly
                WHERE timestamp > :two_hours_ago
                ORDER BY location_id, timestamp DESC
            """
            )

            data = db.execute(
                query, {"two_hours_ago": current_time - timedelta(hours=2)}
            ).fetchall()

            for row in data:
                color = get_traffic_color(row.congestion_level)
                features.append(
                    {
                        "type": "Feature",
                        "geometry": {
                            "type": "Point",
                            "coordinates": [float(row.longitude), float(row.latitude)],
                        },
                        "properties": {
                            "location_id": row.location_id,
                            "congestion_level": row.congestion_level,
                            "vehicle_count": row.vehicle_count,
                            "avg_speed": float(row.avg_speed),
                            "color": color,
                            "popup_text": f"""
                        <strong>{row.location_id}</strong><br>
                        Traffic Level: {row.congestion_level}/10<br>
                        Average Speed: {row.avg_speed:.1f} km/h<br>
                        Vehicles: {row.vehicle_count}<br>
                        Updated: {row.timestamp.strftime('%H:%M')}
                        """,
                            "timestamp": row.timestamp.isoformat(),
                        },
                    }
                )

        elif overlay_type == MapOverlayType.air_quality:
            query = text(
                """
                SELECT DISTINCT ON (location_id)
                    location_id, latitude, longitude, aqi, pm25, no2, o3, timestamp
                FROM air_quality_hourly
                WHERE timestamp > :two_hours_ago
                ORDER BY location_id, timestamp DESC
            """
            )

            data = db.execute(
                query, {"two_hours_ago": current_time - timedelta(hours=2)}
            ).fetchall()

            for row in data:
                color = get_aqi_color(row.aqi)
                quality_level = get_aqi_level(row.aqi)
                features.append(
                    {
                        "type": "Feature",
                        "geometry": {
                            "type": "Point",
                            "coordinates": [float(row.longitude), float(row.latitude)],
                        },
                        "properties": {
                            "location_id": row.location_id,
                            "aqi": row.aqi,
                            "pm25": float(row.pm25),
                            "quality_level": quality_level,
                            "color": color,
                            "popup_text": f"""
                        <strong>{row.location_id}</strong><br>
                        AQI: {row.aqi} ({quality_level})<br>
                        PM2.5: {row.pm25:.1f} μg/m³<br>
                        NO2: {row.no2:.1f} μg/m³<br>
                        O3: {row.o3:.1f} μg/m³<br>
                        Updated: {row.timestamp.strftime('%H:%M')}
                        """,
                            "timestamp": row.timestamp.isoformat(),
                        },
                    }
                )

        return MapOverlayResponse(
            type=overlay_type.value,
            features=features,
            last_updated=current_time,
            total_features=len(features),
        )

    except Exception as e:
        logger.error(f"Map overlay error: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate map overlay")


@app.post("/api/chat", response_model=ChatResponse)
async def chat_with_assistant(request: ChatRequest):
    """AI Chat Assistant endpoint"""
    try:
        query = request.query.lower()
        current_time = datetime.now()

        # Simple rule-based responses (replace with actual AI model)
        if any(word in query for word in ["traffic", "congestion", "road"]):
            response_text = "Current traffic conditions are moderate with an average congestion level of 3.2/10. Peak hours typically see higher congestion around 8 AM and 6 PM."
            action = "traffic_query"
            data = {"avg_congestion": 3.2, "status": "moderate"}

        elif any(word in query for word in ["air", "quality", "pollution", "aqi"]):
            response_text = "Air quality is currently good with an AQI of 45. PM2.5 levels are at 12.3 μg/m³, which is within healthy limits."
            action = "air_quality_query"
            data = {"aqi": 45, "pm25": 12.3, "status": "good"}

        elif any(word in query for word in ["weather", "temperature", "climate"]):
            response_text = "Current weather is partly cloudy with a temperature of 22°C. Humidity is at 65% with light winds at 5 km/h."
            action = "weather_query"
            data = {"temperature": 22, "condition": "Partly Cloudy", "humidity": 65}

        elif any(word in query for word in ["help", "what", "how"]):
            response_text = "I can help you with traffic conditions, air quality data, weather information, and city analytics. Try asking: 'How is the traffic?' or 'What's the air quality like?'"
            action = "help_query"
            data = {}

        else:
            response_text = "I'm here to help with smart city data! Ask me about traffic, air quality, weather, or city analytics."
            action = "general_query"
            data = {}

        return ChatResponse(
            response=response_text,
            action_taken=action,
            data_provided=data,
            confidence=0.85,
            timestamp=current_time,
        )

    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process chat query")


@app.get("/api/anomalies")
async def get_anomalies(
    limit: int = Query(10, ge=1, le=100),
    severity: Optional[SeverityLevel] = None,
    db: Session = Depends(get_db),
):
    """Get recent anomalies"""
    try:
        query_parts = ["SELECT * FROM anomalies WHERE status = 'active'"]
        params = {}

        if severity:
            query_parts.append("AND severity = :severity")
            params["severity"] = severity.value

        query_parts.append("ORDER BY detected_at DESC LIMIT :limit")
        params["limit"] = limit

        query = text(" ".join(query_parts))
        anomalies = db.execute(query, params).fetchall()

        return {
            "anomalies": [
                {
                    "id": anomaly.id,
                    "location_id": anomaly.location_id,
                    "type": anomaly.anomaly_type,
                    "severity": anomaly.severity,
                    "score": float(anomaly.anomaly_score),
                    "detected_at": anomaly.detected_at.isoformat(),
                    "details": anomaly.details,
                }
                for anomaly in anomalies
            ],
            "total": len(anomalies),
            "timestamp": datetime.now().isoformat(),
        }

    except Exception as e:
        logger.error(f"Anomalies error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve anomalies")


# ============================================
# Helper Functions
# ============================================


def get_traffic_color(congestion_level: int) -> str:
    """Get color for traffic congestion level"""
    if congestion_level <= 3:
        return "#22c55e"  # Green
    elif congestion_level <= 6:
        return "#eab308"  # Yellow
    elif congestion_level <= 8:
        return "#f97316"  # Orange
    else:
        return "#ef4444"  # Red


def get_aqi_color(aqi: int) -> str:
    """Get color for AQI level"""
    if aqi <= 50:
        return "#22c55e"  # Green
    elif aqi <= 100:
        return "#eab308"  # Yellow
    elif aqi <= 150:
        return "#f97316"  # Orange
    elif aqi <= 200:
        return "#ef4444"  # Red
    else:
        return "#991b1b"  # Dark red


def get_aqi_level(aqi: int) -> str:
    """Get AQI quality level description"""
    if aqi <= 50:
        return "Good"
    elif aqi <= 100:
        return "Moderate"
    elif aqi <= 150:
        return "Unhealthy for Sensitive Groups"
    elif aqi <= 200:
        return "Unhealthy"
    else:
        return "Very Unhealthy"


# ============================================
# Run Application
# ============================================

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", 8000)),
        reload=True,
        log_level="info",
    )
