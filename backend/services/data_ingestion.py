"""
Data Ingestion Service for Smart City Analytics
This service collects data from various sources and stores it in databases
"""

import asyncio
import json
import random
import requests
import logging
import signal
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pymongo import MongoClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv
import time
import threading

load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("logs/data_ingestion.log"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)

# Create logs directory
os.makedirs("logs", exist_ok=True)

# Database configurations
POSTGRES_URL = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "smart_city_raw")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

# Location definitions with realistic coordinates
LOCATIONS = [
    {
        "id": "downtown_financial",
        "name": "Downtown Financial District",
        "lat": 40.7589,
        "lon": -73.9851,
        "type": "commercial",
        "traffic_multiplier": 1.4,
        "pollution_base": 65,
    },
    {
        "id": "downtown_shopping",
        "name": "Downtown Shopping Center",
        "lat": 40.7505,
        "lon": -73.9934,
        "type": "commercial",
        "traffic_multiplier": 1.2,
        "pollution_base": 58,
    },
    {
        "id": "residential_north",
        "name": "North Residential Area",
        "lat": 40.7831,
        "lon": -73.9712,
        "type": "residential",
        "traffic_multiplier": 0.8,
        "pollution_base": 38,
    },
    {
        "id": "industrial_east",
        "name": "East Industrial Zone",
        "lat": 40.7282,
        "lon": -73.9942,
        "type": "industrial",
        "traffic_multiplier": 1.1,
        "pollution_base": 85,
    },
    {
        "id": "park_central",
        "name": "Central Park Area",
        "lat": 40.7712,
        "lon": -73.9740,
        "type": "recreational",
        "traffic_multiplier": 0.6,
        "pollution_base": 25,
    },
    {
        "id": "university_district",
        "name": "University District",
        "lat": 40.7549,
        "lon": -73.9840,
        "type": "educational",
        "traffic_multiplier": 0.9,
        "pollution_base": 42,
    },
]


class SmartCityDataIngestionService:
    """Enhanced data ingestion service with realistic data generation"""

    def __init__(self):
        self.running = False
        self.postgres_engine = None
        self.postgres_session = None
        self.mongo_client = None
        self.mongo_db = None
        self._setup_database_connections()

        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop_ingestion()
        sys.exit(0)

    def _setup_database_connections(self):
        """Setup database connections with error handling"""
        try:
            # PostgreSQL
            self.postgres_engine = create_engine(
                POSTGRES_URL, pool_size=10, max_overflow=20, pool_pre_ping=True
            )
            SessionLocal = sessionmaker(bind=self.postgres_engine)
            self.postgres_session = SessionLocal
            logger.info("✅ PostgreSQL connection established")

            # MongoDB
            self.mongo_client = MongoClient(MONGODB_URL, serverSelectionTimeoutMS=5000)
            self.mongo_client.admin.command("ismaster")  # Test connection
            self.mongo_db = self.mongo_client[MONGODB_DB]
            logger.info("✅ MongoDB connection established")

        except Exception as e:
            logger.error(f"❌ Database connection error: {e}")
            raise e

    async def start_ingestion(self, interval_seconds: int = 300):
        """Start the data ingestion process"""
        self.running = True
        logger.info(f"🚀 Starting data ingestion with {interval_seconds}s intervals...")

        while self.running:
            cycle_start = time.time()

            try:
                # Run all ingestion tasks concurrently
                await asyncio.gather(
                    self.ingest_traffic_data(),
                    self.ingest_air_quality_data(),
                    self.ingest_weather_data(),
                    return_exceptions=True,
                )

                # Process raw data every 5 cycles (25 minutes)
                if int(time.time()) % (interval_seconds * 5) == 0:
                    await self.process_raw_data()

                cycle_time = time.time() - cycle_start
                logger.info(f"✅ Ingestion cycle completed in {cycle_time:.2f}s")

                # Wait for next cycle
                await asyncio.sleep(max(0, interval_seconds - cycle_time))

            except Exception as e:
                logger.error(f"❌ Ingestion cycle error: {e}")
                await asyncio.sleep(60)

    async def ingest_traffic_data(self):
        """Ingest realistic traffic data"""
        try:
            current_time = datetime.now()

            for location in LOCATIONS:
                traffic_data = self.generate_realistic_traffic_data(
                    location, current_time
                )

                # Store in MongoDB (raw data)
                collection = self.mongo_db.traffic_raw
                collection.insert_one(traffic_data)

            logger.info(f"🚗 Traffic data ingested for {len(LOCATIONS)} locations")

        except Exception as e:
            logger.error(f"❌ Traffic ingestion error: {e}")

    async def ingest_air_quality_data(self):
        """Ingest realistic air quality data"""
        try:
            current_time = datetime.now()

            for location in LOCATIONS:
                air_quality_data = self.generate_realistic_air_quality_data(
                    location, current_time
                )

                # Store in MongoDB (raw data)
                collection = self.mongo_db.air_quality_raw
                collection.insert_one(air_quality_data)

            logger.info(f"🌬️ Air quality data ingested for {len(LOCATIONS)} locations")

        except Exception as e:
            logger.error(f"❌ Air quality ingestion error: {e}")

    async def ingest_weather_data(self):
        """Ingest weather data from OpenWeatherMap API or generate realistic data"""
        try:
            current_time = datetime.now()

            if OPENWEATHER_API_KEY and OPENWEATHER_API_KEY != "YOUR_API_KEY_HERE":
                # Use real weather API
                await self._fetch_real_weather_data(current_time)
            else:
                # Generate realistic weather data
                await self._generate_weather_data(current_time)

            logger.info("🌤️ Weather data ingested")

        except Exception as e:
            logger.error(f"❌ Weather ingestion error: {e}")

    async def _fetch_real_weather_data(self, timestamp: datetime):
        """Fetch real weather data from OpenWeatherMap"""
        try:
            # Use New York coordinates as default
            lat, lon = 40.7128, -74.0060

            url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}&units=metric"

            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()

                weather_data = {
                    "timestamp": timestamp,
                    "weather_data": {
                        "temperature": data["main"]["temp"],
                        "humidity": data["main"]["humidity"],
                        "pressure": data["main"]["pressure"],
                        "wind_speed": data["wind"].get("speed", 0)
                        * 3.6,  # Convert m/s to km/h
                        "wind_direction": data["wind"].get("deg", 0),
                        "weather_condition": data["weather"][0]["description"],
                        "precipitation": data.get("rain", {}).get("1h", 0),
                        "visibility": data.get("visibility", 10000)
                        / 1000,  # Convert to km
                    },
                    "source": "openweathermap",
                }

                # Store in MongoDB
                self.mongo_db.weather_raw.insert_one(weather_data)

                # Also store in PostgreSQL
                await self._store_weather_in_postgres(weather_data, lat, lon)

        except Exception as e:
            logger.error(f"Real weather API error: {e}")
            # Fallback to generated data
            await self._generate_weather_data(timestamp)

    async def _generate_weather_data(self, timestamp: datetime):
        """Generate realistic weather data"""
        try:
            # Generate realistic weather based on season and time
            month = timestamp.month
            hour = timestamp.hour

            # Seasonal temperature base
            seasonal_temps = {
                1: -2,
                2: 1,
                3: 8,
                4: 15,
                5: 21,
                6: 26,
                7: 29,
                8: 28,
                9: 24,
                10: 17,
                11: 10,
                12: 3,
            }

            base_temp = seasonal_temps[month]

            # Daily temperature variation
            daily_variation = 8 * abs(math.cos((hour - 14) * math.pi / 12))
            temperature = base_temp + daily_variation + random.gauss(0, 3)

            # Other weather parameters
            humidity = max(20, min(95, random.gauss(60, 15)))
            pressure = random.gauss(1013, 10)
            wind_speed = max(0, random.exponential(5))
            wind_direction = random.randint(0, 359)

            # Weather conditions based on season and randomness
            conditions = self._determine_weather_condition(month, humidity, temperature)

            weather_data = {
                "timestamp": timestamp,
                "weather_data": {
                    "temperature": round(temperature, 1),
                    "humidity": int(humidity),
                    "pressure": round(pressure, 1),
                    "wind_speed": round(wind_speed, 1),
                    "wind_direction": wind_direction,
                    "weather_condition": conditions["condition"],
                    "precipitation": conditions["precipitation"],
                    "visibility": max(1, random.gauss(10, 3)),
                },
                "source": "simulated",
            }

            # Store in MongoDB
            self.mongo_db.weather_raw.insert_one(weather_data)

            # Store in PostgreSQL
            lat, lon = 40.7128, -74.0060  # Default NYC coordinates
            await self._store_weather_in_postgres(weather_data, lat, lon)

        except Exception as e:
            logger.error(f"Weather generation error: {e}")

    async def _store_weather_in_postgres(
        self, weather_data: dict, lat: float, lon: float
    ):
        """Store weather data in PostgreSQL"""
        try:
            session = self.postgres_session()

            weather_insert = text(
                """
                INSERT INTO weather_logs
                (timestamp, latitude, longitude, temperature, humidity, pressure,
                 wind_speed, wind_direction, weather_condition, precipitation, visibility)
                VALUES
                (:timestamp, :latitude, :longitude, :temperature, :humidity, :pressure,
                 :wind_speed, :wind_direction, :weather_condition, :precipitation, :visibility)
            """
            )

            weather_info = weather_data["weather_data"]
            session.execute(
                weather_insert,
                {
                    "timestamp": weather_data["timestamp"],
                    "latitude": lat,
                    "longitude": lon,
                    "temperature": weather_info["temperature"],
                    "humidity": weather_info["humidity"],
                    "pressure": weather_info["pressure"],
                    "wind_speed": weather_info["wind_speed"],
                    "wind_direction": weather_info["wind_direction"],
                    "weather_condition": weather_info["weather_condition"],
                    "precipitation": weather_info["precipitation"],
                    "visibility": weather_info["visibility"],
                },
            )

            session.commit()
            session.close()

        except Exception as e:
            logger.error(f"Weather PostgreSQL storage error: {e}")

    def generate_realistic_traffic_data(
        self, location: dict, timestamp: datetime
    ) -> dict:
        """Generate realistic traffic data based on location and time patterns"""
        hour = timestamp.hour
        day_of_week = timestamp.weekday()
        minute = timestamp.minute

        # Base traffic patterns by location type
        location_multipliers = {
            "commercial": {"rush_multiplier": 1.5, "base_traffic": 60},
            "residential": {"rush_multiplier": 1.2, "base_traffic": 30},
            "industrial": {"rush_multiplier": 1.8, "base_traffic": 45},
            "recreational": {"rush_multiplier": 0.8, "base_traffic": 25},
            "educational": {"rush_multiplier": 1.3, "base_traffic": 40},
        }

        multipliers = location_multipliers.get(
            location["type"], location_multipliers["commercial"]
        )

        # Time-based traffic patterns
        if hour in [7, 8, 17, 18, 19]:  # Rush hours
            base_congestion = 6 + random.randint(0, 3)
            base_vehicle_count = (
                multipliers["base_traffic"] * multipliers["rush_multiplier"]
            )
            base_speed = random.randint(15, 35)
        elif hour in [9, 10, 11, 14, 15, 16]:  # Business hours
            base_congestion = 4 + random.randint(0, 2)
            base_vehicle_count = multipliers["base_traffic"] * 1.1
            base_speed = random.randint(35, 55)
        elif hour in [12, 13]:  # Lunch time
            base_congestion = 5 + random.randint(0, 2)
            base_vehicle_count = multipliers["base_traffic"] * 1.3
            base_speed = random.randint(25, 45)
        else:  # Night/early morning
            base_congestion = 1 + random.randint(0, 2)
            base_vehicle_count = multipliers["base_traffic"] * 0.4
            base_speed = random.randint(45, 70)

        # Weekend adjustments
        if day_of_week >= 5:  # Weekend
            base_congestion = max(1, base_congestion - 2)
            base_vehicle_count *= 0.7
            base_speed = min(70, base_speed * 1.2)

        # Add some randomness and events
        if random.random() < 0.05:  # 5% chance of events
            base_congestion = min(10, base_congestion + random.randint(2, 4))
            base_vehicle_count *= 1.5
            base_speed = max(5, base_speed * 0.6)

        # Apply location-specific multiplier
        base_vehicle_count *= location["traffic_multiplier"]

        # Calculate lane occupancy based on congestion
        lane_occupancy = min(1.0, (base_congestion / 10) * random.uniform(0.8, 1.2))

        return {
            "timestamp": timestamp,
            "location_id": location["id"],
            "latitude": location["lat"],
            "longitude": location["lon"],
            "sensor_data": {
                "vehicle_count": max(0, int(base_vehicle_count + random.gauss(0, 5))),
                "avg_speed": max(5, base_speed + random.gauss(0, 3)),
                "congestion_level": max(0, min(10, int(base_congestion))),
                "lane_occupancy": round(lane_occupancy, 2),
                "vehicle_types": self._generate_vehicle_breakdown(
                    int(base_vehicle_count)
                ),
            },
            "raw_metadata": {
                "sensor_id": f"TRF_{location['id'][-4:].upper()}",
                "sensor_status": "active",
                "data_quality": random.choice(["excellent", "good", "fair"]),
                "last_maintenance": (
                    timestamp - timedelta(days=random.randint(1, 30))
                ).isoformat(),
            },
        }

    def generate_realistic_air_quality_data(
        self, location: dict, timestamp: datetime
    ) -> dict:
        """Generate realistic air quality data"""
        hour = timestamp.hour
        day_of_week = timestamp.weekday()
        month = timestamp.month

        # Base pollution by location type and season
        base_pollution = location["pollution_base"]

        # Seasonal adjustments
        seasonal_multipliers = {
            1: 1.3,
            2: 1.2,
            3: 1.0,
            4: 0.9,
            5: 0.8,
            6: 0.9,
            7: 1.0,
            8: 1.1,
            9: 0.9,
            10: 1.0,
            11: 1.2,
            12: 1.3,
        }
        base_pollution *= seasonal_multipliers[month]

        # Daily patterns
        if hour in [7, 8, 17, 18, 19]:  # Rush hours
            pollution_multiplier = 1.4
        elif hour in [10, 11, 12, 13, 14, 15, 16]:  # Daytime
            pollution_multiplier = 1.1
        else:  # Night/early morning
            pollution_multiplier = 0.8

        # Weekend adjustment
        if day_of_week >= 5:
            pollution_multiplier *= 0.8

        # Weather effects (simplified)
        wind_effect = random.uniform(0.7, 1.0)  # Wind reduces pollution

        base_aqi = max(
            10,
            int(
                base_pollution * pollution_multiplier * wind_effect + random.gauss(0, 8)
            ),
        )

        # Calculate individual pollutants based on AQI and location
        pm25 = max(0, base_aqi * random.uniform(0.3, 0.5) + random.gauss(0, 3))
        pm10 = max(0, pm25 * random.uniform(1.8, 2.2) + random.gauss(0, 5))
        no2 = max(0, base_aqi * random.uniform(0.4, 0.7) + random.gauss(0, 5))
        o3 = max(0, base_aqi * random.uniform(0.3, 0.6) + random.gauss(0, 4))
        co = max(0, base_aqi * random.uniform(0.1, 0.3) + random.gauss(0, 2))
        so2 = max(0, base_aqi * random.uniform(0.1, 0.4) + random.gauss(0, 3))

        # Add location-specific adjustments
        if location["type"] == "industrial":
            so2 *= 1.5
            co *= 1.3
        elif location["type"] == "recreational":
            pm25 *= 0.6
            no2 *= 0.7

        return {
            "timestamp": timestamp,
            "location_id": location["id"],
            "latitude": location["lat"],
            "longitude": location["lon"],
            "sensor_data": {
                "aqi": min(500, max(0, int(base_aqi))),
                "pm25": round(pm25, 1),
                "pm10": round(pm10, 1),
                "no2": round(no2, 1),
                "o3": round(o3, 1),
                "co": round(co, 1),
                "so2": round(so2, 1),
            },
            "raw_metadata": {
                "sensor_id": f"AQ_{location['id'][-4:].upper()}",
                "sensor_status": "active",
                "calibration_status": random.choice(
                    ["calibrated", "needs_calibration"]
                ),
                "data_quality": random.choice(["excellent", "good", "fair"]),
                "last_calibration": (
                    timestamp - timedelta(days=random.randint(1, 90))
                ).isoformat(),
            },
        }

    def _generate_vehicle_breakdown(self, total_vehicles: int) -> dict:
        """Generate realistic vehicle type breakdown"""
        if total_vehicles == 0:
            return {"car": 0, "truck": 0, "bus": 0, "motorcycle": 0, "bicycle": 0}

        # Typical urban vehicle distribution
        car_pct = random.uniform(0.75, 0.85)
        truck_pct = random.uniform(0.08, 0.15)
        bus_pct = random.uniform(0.02, 0.05)
        motorcycle_pct = random.uniform(0.02, 0.08)
        bicycle_pct = max(0, 1 - car_pct - truck_pct - bus_pct - motorcycle_pct)

        return {
            "car": int(total_vehicles * car_pct),
            "truck": int(total_vehicles * truck_pct),
            "bus": int(total_vehicles * bus_pct),
            "motorcycle": int(total_vehicles * motorcycle_pct),
            "bicycle": int(total_vehicles * bicycle_pct),
        }

    def _determine_weather_condition(
        self, month: int, humidity: float, temperature: float
    ) -> dict:
        """Determine weather condition based on parameters"""
        conditions = []

        # Seasonal preferences
        if month in [12, 1, 2]:  # Winter
            if temperature < 0:
                conditions.extend(["snow", "sleet"] * 2)
            conditions.extend(["overcast", "cloudy"] * 3)
        elif month in [6, 7, 8]:  # Summer
            conditions.extend(["clear", "partly cloudy"] * 4)
            if humidity > 70:
                conditions.extend(["thunderstorm", "rain shower"] * 1)
        else:  # Spring/Fall
            conditions.extend(["partly cloudy", "cloudy", "clear"] * 2)

        # Humidity effects
        if humidity > 80:
            conditions.extend(["rain", "drizzle"] * 2)
        elif humidity < 40:
            conditions.extend(["clear", "sunny"] * 2)

        condition = random.choice(conditions) if conditions else "partly cloudy"

        # Determine precipitation
        precipitation = 0.0
        if "rain" in condition or "storm" in condition:
            precipitation = random.exponential(2.0)
        elif "drizzle" in condition:
            precipitation = random.exponential(0.5)
        elif "snow" in condition:
            precipitation = random.exponential(1.0)

        return {"condition": condition, "precipitation": round(precipitation, 1)}

    async def process_raw_data(self):
        """Process raw data from MongoDB and store aggregated data in PostgreSQL"""
        try:
            logger.info("🔄 Processing raw data...")

            current_time = datetime.now()
            one_hour_ago = current_time - timedelta(hours=1)

            # Process traffic data
            await self._process_traffic_raw_data(one_hour_ago, current_time)

            # Process air quality data
            await self._process_air_quality_raw_data(one_hour_ago, current_time)

            logger.info("✅ Raw data processing completed")

        except Exception as e:
            logger.error(f"❌ Raw data processing error: {e}")

    async def _process_traffic_raw_data(self, start_time: datetime, end_time: datetime):
        """Process traffic raw data from MongoDB to PostgreSQL"""
        try:
            # Query raw traffic data
            collection = self.mongo_db.traffic_raw
            cursor = collection.find(
                {"timestamp": {"$gte": start_time, "$lt": end_time}}
            )

            raw_data = list(cursor)
            if not raw_data:
                return

            # Group by location and calculate averages
            location_data = {}
            for doc in raw_data:
                location_id = doc["location_id"]
                if location_id not in location_data:
                    location_data[location_id] = {
                        "latitude": doc["latitude"],
                        "longitude": doc["longitude"],
                        "vehicle_counts": [],
                        "speeds": [],
                        "congestion_levels": [],
                    }

                sensor_data = doc["sensor_data"]
                location_data[location_id]["vehicle_counts"].append(
                    sensor_data["vehicle_count"]
                )
                location_data[location_id]["speeds"].append(sensor_data["avg_speed"])
                location_data[location_id]["congestion_levels"].append(
                    sensor_data["congestion_level"]
                )

            # Store aggregated data in PostgreSQL
            session = self.postgres_session()

            for location_id, data in location_data.items():
                # Calculate averages
                avg_vehicle_count = sum(data["vehicle_counts"]) // len(
                    data["vehicle_counts"]
                )
                avg_speed = sum(data["speeds"]) / len(data["speeds"])
                avg_congestion = sum(data["congestion_levels"]) // len(
                    data["congestion_levels"]
                )

                # Check if record already exists
                existing_check = text(
                    """
                    SELECT id FROM traffic_hourly
                    WHERE location_id = :location_id AND timestamp = :timestamp
                """
                )

                existing = session.execute(
                    existing_check,
                    {
                        "location_id": location_id,
                        "timestamp": start_time.replace(
                            minute=0, second=0, microsecond=0
                        ),
                    },
                ).fetchone()

                if not existing:
                    insert_query = text(
                        """
                        INSERT INTO traffic_hourly
                        (timestamp, latitude, longitude, location_id, vehicle_count, avg_speed, congestion_level)
                        VALUES (:timestamp, :latitude, :longitude, :location_id, :vehicle_count, :avg_speed, :congestion_level)
                    """
                    )

                    session.execute(
                        insert_query,
                        {
                            "timestamp": start_time.replace(
                                minute=0, second=0, microsecond=0
                            ),
                            "latitude": data["latitude"],
                            "longitude": data["longitude"],
                            "location_id": location_id,
                            "vehicle_count": avg_vehicle_count,
                            "avg_speed": avg_speed,
                            "congestion_level": avg_congestion,
                        },
                    )

            session.commit()
            session.close()
            logger.info(f"📊 Processed traffic data for {len(location_data)} locations")

        except Exception as e:
            logger.error(f"Traffic processing error: {e}")

    async def _process_air_quality_raw_data(
        self, start_time: datetime, end_time: datetime
    ):
        """Process air quality raw data from MongoDB to PostgreSQL"""
        try:
            # Query raw air quality data
            collection = self.mongo_db.air_quality_raw
            cursor = collection.find(
                {"timestamp": {"$gte": start_time, "$lt": end_time}}
            )

            raw_data = list(cursor)
            if not raw_data:
                return

            # Group by location and calculate averages
            location_data = {}
            for doc in raw_data:
                location_id = doc["location_id"]
                if location_id not in location_data:
                    location_data[location_id] = {
                        "latitude": doc["latitude"],
                        "longitude": doc["longitude"],
                        "aqi_values": [],
                        "pm25_values": [],
                        "pm10_values": [],
                        "no2_values": [],
                        "o3_values": [],
                        "co_values": [],
                        "so2_values": [],
                    }

                sensor_data = doc["sensor_data"]
                location_data[location_id]["aqi_values"].append(sensor_data["aqi"])
                location_data[location_id]["pm25_values"].append(sensor_data["pm25"])
                location_data[location_id]["pm10_values"].append(sensor_data["pm10"])
                location_data[location_id]["no2_values"].append(sensor_data["no2"])
                location_data[location_id]["o3_values"].append(sensor_data["o3"])
                location_data[location_id]["co_values"].append(sensor_data["co"])
                location_data[location_id]["so2_values"].append(sensor_data["so2"])

            # Store aggregated data in PostgreSQL
            session = self.postgres_session()

            for location_id, data in location_data.items():
                # Calculate averages
                avg_aqi = sum(data["aqi_values"]) // len(data["aqi_values"])
                avg_pm25 = sum(data["pm25_values"]) / len(data["pm25_values"])
                avg_pm10 = sum(data["pm10_values"]) / len(data["pm10_values"])
                avg_no2 = sum(data["no2_values"]) / len(data["no2_values"])
                avg_o3 = sum(data["o3_values"]) / len(data["o3_values"])
                avg_co = sum(data["co_values"]) / len(data["co_values"])
                avg_so2 = sum(data["so2_values"]) / len(data["so2_values"])

                # Check if record already exists
                existing_check = text(
                    """
                    SELECT id FROM air_quality_hourly
                    WHERE location_id = :location_id AND timestamp = :timestamp
                """
                )

                existing = session.execute(
                    existing_check,
                    {
                        "location_id": location_id,
                        "timestamp": start_time.replace(
                            minute=0, second=0, microsecond=0
                        ),
                    },
                ).fetchone()

                if not existing:
                    insert_query = text(
                        """
                        INSERT INTO air_quality_hourly
                        (timestamp, latitude, longitude, location_id, aqi, pm25, pm10, no2, o3, co, so2)
                        VALUES (:timestamp, :latitude, :longitude, :location_id, :aqi, :pm25, :pm10, :no2, :o3, :co, :so2)
                    """
                    )

                    session.execute(
                        insert_query,
                        {
                            "timestamp": start_time.replace(
                                minute=0, second=0, microsecond=0
                            ),
                            "latitude": data["latitude"],
                            "longitude": data["longitude"],
                            "location_id": location_id,
                            "aqi": avg_aqi,
                            "pm25": avg_pm25,
                            "pm10": avg_pm10,
                            "no2": avg_no2,
                            "o3": avg_o3,
                            "co": avg_co,
                            "so2": avg_so2,
                        },
                    )

            session.commit()
            session.close()
            logger.info(
                f"🌬️ Processed air quality data for {len(location_data)} locations"
            )

        except Exception as e:
            logger.error(f"Air quality processing error: {e}")

    def stop_ingestion(self):
        """Stop the data ingestion service"""
        self.running = False
        logger.info("🛑 Data ingestion service stopped")

        # Close database connections
        if self.postgres_engine:
            self.postgres_engine.dispose()
        if self.mongo_client:
            self.mongo_client.close()


async def main():
    """Main function to run data ingestion service"""
    service = SmartCityDataIngestionService()

    try:
        logger.info("🚀 Starting Smart City Data Ingestion Service")
        await service.start_ingestion(interval_seconds=300)  # 5 minutes
    except KeyboardInterrupt:
        logger.info("🛑 Received interrupt signal, shutting down...")
    except Exception as e:
        logger.error(f"❌ Service error: {e}")
    finally:
        service.stop_ingestion()


if __name__ == "__main__":
    # Add math import at the top
    import math

    asyncio.run(main())
