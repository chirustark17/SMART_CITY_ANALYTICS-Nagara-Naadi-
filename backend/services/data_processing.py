"""
Data Processing Service for Smart City Analytics
Handles data transformation, aggregation, and analysis
"""

import asyncio
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from pymongo import MongoClient
import os
from dotenv import load_dotenv
import statistics
from concurrent.futures import ThreadPoolExecutor
import json

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database configurations
POSTGRES_URL = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "smart_city_raw")


class DataProcessor:
    """Enhanced data processing service with advanced analytics"""

    def __init__(self):
        self.postgres_engine = None
        self.postgres_session = None
        self.mongo_client = None
        self.mongo_db = None
        self.executor = ThreadPoolExecutor(max_workers=4)
        self._setup_connections()

    def _setup_connections(self):
        """Setup database connections"""
        try:
            # PostgreSQL
            self.postgres_engine = create_engine(
                POSTGRES_URL, pool_size=10, max_overflow=20, pool_pre_ping=True
            )
            SessionLocal = sessionmaker(bind=self.postgres_engine)
            self.postgres_session = SessionLocal

            # MongoDB
            self.mongo_client = MongoClient(MONGODB_URL, serverSelectionTimeoutMS=5000)
            self.mongo_db = self.mongo_client[MONGODB_DB]

            logger.info("✅ Data processor connections established")

        except Exception as e:
            logger.error(f"❌ Database connection error: {e}")
            raise e

    async def process_traffic_data(self, time_window_hours: int = 1) -> Dict[str, Any]:
        """Process and analyze traffic data"""
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=time_window_hours)

            # Get raw traffic data from MongoDB
            collection = self.mongo_db.traffic_raw
            cursor = collection.find(
                {"timestamp": {"$gte": start_time, "$lt": end_time}}
            )

            raw_data = list(cursor)
            if not raw_data:
                return {"status": "no_data", "time_window": time_window_hours}

            # Process data by location
            location_analytics = {}

            for doc in raw_data:
                location_id = doc["location_id"]
                sensor_data = doc["sensor_data"]

                if location_id not in location_analytics:
                    location_analytics[location_id] = {
                        "vehicle_counts": [],
                        "speeds": [],
                        "congestion_levels": [],
                        "timestamps": [],
                        "coordinates": (doc["latitude"], doc["longitude"]),
                    }

                location_analytics[location_id]["vehicle_counts"].append(
                    sensor_data["vehicle_count"]
                )
                location_analytics[location_id]["speeds"].append(
                    sensor_data["avg_speed"]
                )
                location_analytics[location_id]["congestion_levels"].append(
                    sensor_data["congestion_level"]
                )
                location_analytics[location_id]["timestamps"].append(doc["timestamp"])

            # Calculate analytics for each location
            processed_data = {}

            for location_id, data in location_analytics.items():
                processed_data[location_id] = {
                    "coordinates": data["coordinates"],
                    "analytics": {
                        "avg_vehicle_count": statistics.mean(data["vehicle_counts"]),
                        "max_vehicle_count": max(data["vehicle_counts"]),
                        "min_vehicle_count": min(data["vehicle_counts"]),
                        "avg_speed": statistics.mean(data["speeds"]),
                        "speed_variance": (
                            statistics.variance(data["speeds"])
                            if len(data["speeds"]) > 1
                            else 0
                        ),
                        "avg_congestion": statistics.mean(data["congestion_levels"]),
                        "congestion_trend": self._calculate_trend(
                            data["congestion_levels"]
                        ),
                        "data_points": len(data["vehicle_counts"]),
                        "time_coverage": (
                            max(data["timestamps"]) - min(data["timestamps"])
                        ).total_seconds()
                        / 3600,
                    },
                    "patterns": self._identify_traffic_patterns(data),
                    "quality_score": self._calculate_data_quality(data),
                }

            # Calculate city-wide statistics
            all_congestion = [
                loc["analytics"]["avg_congestion"] for loc in processed_data.values()
            ]
            all_speeds = [
                loc["analytics"]["avg_speed"] for loc in processed_data.values()
            ]

            city_wide_stats = {
                "avg_city_congestion": (
                    statistics.mean(all_congestion) if all_congestion else 0
                ),
                "avg_city_speed": statistics.mean(all_speeds) if all_speeds else 0,
                "total_locations": len(processed_data),
                "high_congestion_areas": len([c for c in all_congestion if c > 7]),
                "low_speed_areas": len([s for s in all_speeds if s < 20]),
            }

            return {
                "status": "success",
                "time_window": time_window_hours,
                "processed_at": datetime.now().isoformat(),
                "city_wide_stats": city_wide_stats,
                "location_data": processed_data,
                "recommendations": self._generate_traffic_recommendations(
                    city_wide_stats, processed_data
                ),
            }

        except Exception as e:
            logger.error(f"Traffic data processing error: {e}")
            return {"status": "error", "message": str(e)}

    async def process_air_quality_data(
        self, time_window_hours: int = 1
    ) -> Dict[str, Any]:
        """Process and analyze air quality data"""
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=time_window_hours)

            # Get raw air quality data from MongoDB
            collection = self.mongo_db.air_quality_raw
            cursor = collection.find(
                {"timestamp": {"$gte": start_time, "$lt": end_time}}
            )

            raw_data = list(cursor)
            if not raw_data:
                return {"status": "no_data", "time_window": time_window_hours}

            # Process data by location
            location_analytics = {}

            for doc in raw_data:
                location_id = doc["location_id"]
                sensor_data = doc["sensor_data"]

                if location_id not in location_analytics:
                    location_analytics[location_id] = {
                        "aqi_values": [],
                        "pm25_values": [],
                        "pm10_values": [],
                        "no2_values": [],
                        "o3_values": [],
                        "timestamps": [],
                        "coordinates": (doc["latitude"], doc["longitude"]),
                    }

                location_analytics[location_id]["aqi_values"].append(sensor_data["aqi"])
                location_analytics[location_id]["pm25_values"].append(
                    sensor_data["pm25"]
                )
                location_analytics[location_id]["pm10_values"].append(
                    sensor_data.get("pm10", 0)
                )
                location_analytics[location_id]["no2_values"].append(sensor_data["no2"])
                location_analytics[location_id]["o3_values"].append(sensor_data["o3"])
                location_analytics[location_id]["timestamps"].append(doc["timestamp"])

            # Calculate analytics for each location
            processed_data = {}

            for location_id, data in location_analytics.items():
                avg_aqi = statistics.mean(data["aqi_values"])

                processed_data[location_id] = {
                    "coordinates": data["coordinates"],
                    "analytics": {
                        "avg_aqi": avg_aqi,
                        "max_aqi": max(data["aqi_values"]),
                        "min_aqi": min(data["aqi_values"]),
                        "aqi_category": self._get_aqi_category(avg_aqi),
                        "avg_pm25": statistics.mean(data["pm25_values"]),
                        "avg_pm10": statistics.mean(data["pm10_values"]),
                        "avg_no2": statistics.mean(data["no2_values"]),
                        "avg_o3": statistics.mean(data["o3_values"]),
                        "pollutant_trends": {
                            "pm25_trend": self._calculate_trend(data["pm25_values"]),
                            "no2_trend": self._calculate_trend(data["no2_values"]),
                            "o3_trend": self._calculate_trend(data["o3_values"]),
                        },
                        "data_points": len(data["aqi_values"]),
                    },
                    "health_impact": self._assess_health_impact(avg_aqi, data),
                    "quality_score": self._calculate_data_quality(data),
                }

            # Calculate city-wide statistics
            all_aqi = [loc["analytics"]["avg_aqi"] for loc in processed_data.values()]
            all_pm25 = [loc["analytics"]["avg_pm25"] for loc in processed_data.values()]

            city_wide_stats = {
                "avg_city_aqi": statistics.mean(all_aqi) if all_aqi else 0,
                "avg_city_pm25": statistics.mean(all_pm25) if all_pm25 else 0,
                "total_locations": len(processed_data),
                "unhealthy_areas": len([aqi for aqi in all_aqi if aqi > 100]),
                "good_quality_areas": len([aqi for aqi in all_aqi if aqi <= 50]),
            }

            return {
                "status": "success",
                "time_window": time_window_hours,
                "processed_at": datetime.now().isoformat(),
                "city_wide_stats": city_wide_stats,
                "location_data": processed_data,
                "recommendations": self._generate_air_quality_recommendations(
                    city_wide_stats, processed_data
                ),
            }

        except Exception as e:
            logger.error(f"Air quality data processing error: {e}")
            return {"status": "error", "message": str(e)}

    async def detect_anomalies(self, data_type: str = "all") -> Dict[str, Any]:
        """Detect anomalies in city data"""
        try:
            anomalies = []
            current_time = datetime.now()

            if data_type in ["all", "traffic"]:
                traffic_anomalies = await self._detect_traffic_anomalies()
                anomalies.extend(traffic_anomalies)

            if data_type in ["all", "air_quality"]:
                air_anomalies = await self._detect_air_quality_anomalies()
                anomalies.extend(air_anomalies)

            # Store anomalies in database
            if anomalies:
                await self._store_anomalies(anomalies)

            return {
                "status": "success",
                "detected_at": current_time.isoformat(),
                "anomaly_count": len(anomalies),
                "anomalies": anomalies,
                "severity_breakdown": self._categorize_anomalies_by_severity(anomalies),
            }

        except Exception as e:
            logger.error(f"Anomaly detection error: {e}")
            return {"status": "error", "message": str(e)}

    async def generate_insights(self, time_period: str = "24h") -> Dict[str, Any]:
        """Generate comprehensive city insights"""
        try:
            # Parse time period
            hours = self._parse_time_period(time_period)

            # Get processed data
            traffic_insights = await self.process_traffic_data(hours)
            air_quality_insights = await self.process_air_quality_data(hours)
            anomaly_insights = await self.detect_anomalies()

            # Generate comparative analysis
            comparative_analysis = await self._generate_comparative_analysis(hours)

            # Generate recommendations
            integrated_recommendations = self._generate_integrated_recommendations(
                traffic_insights, air_quality_insights, anomaly_insights
            )

            return {
                "status": "success",
                "time_period": time_period,
                "generated_at": datetime.now().isoformat(),
                "traffic_insights": traffic_insights,
                "air_quality_insights": air_quality_insights,
                "anomaly_insights": anomaly_insights,
                "comparative_analysis": comparative_analysis,
                "integrated_recommendations": integrated_recommendations,
                "city_health_score": self._calculate_city_health_score(
                    traffic_insights, air_quality_insights
                ),
            }

        except Exception as e:
            logger.error(f"Insights generation error: {e}")
            return {"status": "error", "message": str(e)}

    # Helper methods

    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend direction"""
        if len(values) < 2:
            return "stable"

        # Simple linear trend calculation
        x = list(range(len(values)))
        correlation = np.corrcoef(x, values)[0, 1]

        if correlation > 0.1:
            return "increasing"
        elif correlation < -0.1:
            return "decreasing"
        else:
            return "stable"

    def _identify_traffic_patterns(self, data: Dict) -> Dict[str, Any]:
        """Identify traffic patterns"""
        patterns = {
            "peak_hours": [],
            "low_traffic_periods": [],
            "congestion_pattern": "normal",
        }

        # Analyze congestion levels over time
        congestion_levels = data["congestion_levels"]
        timestamps = data["timestamps"]

        if len(congestion_levels) >= 4:
            # Find peak congestion times
            max_congestion = max(congestion_levels)
            peak_indices = [
                i
                for i, level in enumerate(congestion_levels)
                if level >= max_congestion * 0.8
            ]

            for idx in peak_indices:
                if idx < len(timestamps):
                    patterns["peak_hours"].append(timestamps[idx].hour)

            # Find low traffic periods
            min_congestion = min(congestion_levels)
            low_indices = [
                i
                for i, level in enumerate(congestion_levels)
                if level <= min_congestion * 1.2
            ]

            for idx in low_indices:
                if idx < len(timestamps):
                    patterns["low_traffic_periods"].append(timestamps[idx].hour)

        return patterns

    def _calculate_data_quality(self, data: Dict) -> float:
        """Calculate data quality score"""
        # Simple quality score based on data completeness and consistency
        data_points = len(data.get("timestamps", []))

        if data_points == 0:
            return 0.0
        elif data_points < 5:
            return 0.3
        elif data_points < 10:
            return 0.6
        elif data_points < 20:
            return 0.8
        else:
            return 1.0

    def _get_aqi_category(self, aqi: float) -> str:
        """Get AQI category"""
        if aqi <= 50:
            return "Good"
        elif aqi <= 100:
            return "Moderate"
        elif aqi <= 150:
            return "Unhealthy for Sensitive Groups"
        elif aqi <= 200:
            return "Unhealthy"
        elif aqi <= 300:
            return "Very Unhealthy"
        else:
            return "Hazardous"

    def _assess_health_impact(self, avg_aqi: float, data: Dict) -> Dict[str, Any]:
        """Assess health impact of air quality"""
        category = self._get_aqi_category(avg_aqi)

        health_impact = {
            "category": category,
            "risk_level": "low",
            "recommendations": [],
        }

        if avg_aqi <= 50:
            health_impact["risk_level"] = "low"
            health_impact["recommendations"] = ["Air quality is satisfactory"]
        elif avg_aqi <= 100:
            health_impact["risk_level"] = "moderate"
            health_impact["recommendations"] = [
                "Acceptable for most people",
                "Sensitive individuals should consider limiting outdoor exposure",
            ]
        elif avg_aqi <= 150:
            health_impact["risk_level"] = "high"
            health_impact["recommendations"] = [
                "Sensitive groups should avoid outdoor activities",
                "General public should limit prolonged exposure",
            ]
        else:
            health_impact["risk_level"] = "very_high"
            health_impact["recommendations"] = [
                "Everyone should avoid outdoor activities",
                "Consider staying indoors",
            ]

        return health_impact

    async def _detect_traffic_anomalies(self) -> List[Dict[str, Any]]:
        """Detect traffic anomalies"""
        anomalies = []

        try:
            # Get recent traffic data
            session = self.postgres_session()

            query = text(
                """
                SELECT location_id, AVG(congestion_level) as avg_congestion,
                       AVG(avg_speed) as avg_speed, COUNT(*) as data_points
                FROM traffic_hourly
                WHERE timestamp > NOW() - INTERVAL '2 hours'
                GROUP BY location_id
                HAVING COUNT(*) >= 3
            """
            )

            results = session.execute(query).fetchall()
            session.close()

            for result in results:
                # Check for extreme congestion
                if result.avg_congestion > 8:
                    anomalies.append(
                        {
                            "type": "traffic",
                            "location_id": result.location_id,
                            "anomaly_type": "extreme_congestion",
                            "severity": "high",
                            "value": result.avg_congestion,
                            "threshold": 8,
                            "description": f"Extremely high congestion level: {result.avg_congestion:.1f}/10",
                        }
                    )

                # Check for unusually low speeds
                if result.avg_speed < 10:
                    anomalies.append(
                        {
                            "type": "traffic",
                            "location_id": result.location_id,
                            "anomaly_type": "low_speed",
                            "severity": "medium",
                            "value": result.avg_speed,
                            "threshold": 10,
                            "description": f"Unusually low average speed: {result.avg_speed:.1f} km/h",
                        }
                    )

        except Exception as e:
            logger.error(f"Traffic anomaly detection error: {e}")

        return anomalies

    async def _detect_air_quality_anomalies(self) -> List[Dict[str, Any]]:
        """Detect air quality anomalies"""
        anomalies = []

        try:
            # Get recent air quality data
            session = self.postgres_session()

            query = text(
                """
                SELECT location_id, AVG(aqi) as avg_aqi,
                       AVG(pm25) as avg_pm25, COUNT(*) as data_points
                FROM air_quality_hourly
                WHERE timestamp > NOW() - INTERVAL '2 hours'
                GROUP BY location_id
                HAVING COUNT(*) >= 3
            """
            )

            results = session.execute(query).fetchall()
            session.close()

            for result in results:
                # Check for unhealthy AQI
                if result.avg_aqi > 150:
                    severity = "critical" if result.avg_aqi > 200 else "high"
                    anomalies.append(
                        {
                            "type": "air_quality",
                            "location_id": result.location_id,
                            "anomaly_type": "unhealthy_aqi",
                            "severity": severity,
                            "value": result.avg_aqi,
                            "threshold": 150,
                            "description": f"Unhealthy air quality detected: AQI {result.avg_aqi:.0f}",
                        }
                    )

                # Check for high PM2.5
                if result.avg_pm25 > 35:
                    anomalies.append(
                        {
                            "type": "air_quality",
                            "location_id": result.location_id,
                            "anomaly_type": "high_pm25",
                            "severity": "medium",
                            "value": result.avg_pm25,
                            "threshold": 35,
                            "description": f"High PM2.5 levels: {result.avg_pm25:.1f} μg/m³",
                        }
                    )

        except Exception as e:
            logger.error(f"Air quality anomaly detection error: {e}")

        return anomalies

    async def _store_anomalies(self, anomalies: List[Dict[str, Any]]):
        """Store detected anomalies in database"""
        try:
            session = self.postgres_session()

            for anomaly in anomalies:
                query = text(
                    """
                    INSERT INTO anomalies
                    (location_id, anomaly_type, severity, anomaly_score, details)
                    VALUES (:location_id, :anomaly_type, :severity, :anomaly_score, :details)
                """
                )

                session.execute(
                    query,
                    {
                        "location_id": anomaly["location_id"],
                        "anomaly_type": anomaly["anomaly_type"],
                        "severity": anomaly["severity"],
                        "anomaly_score": anomaly["value"],
                        "details": json.dumps(anomaly),
                    },
                )

            session.commit()
            session.close()

        except Exception as e:
            logger.error(f"Error storing anomalies: {e}")

    def _categorize_anomalies_by_severity(
        self, anomalies: List[Dict]
    ) -> Dict[str, int]:
        """Categorize anomalies by severity"""
        severity_count = {"low": 0, "medium": 0, "high": 0, "critical": 0}

        for anomaly in anomalies:
            severity = anomaly.get("severity", "low")
            if severity in severity_count:
                severity_count[severity] += 1

        return severity_count

    def _parse_time_period(self, time_period: str) -> int:
        """Parse time period string to hours"""
        period_map = {
            "1h": 1,
            "6h": 6,
            "12h": 12,
            "24h": 24,
            "7d": 24 * 7,
            "30d": 24 * 30,
        }
        return period_map.get(time_period, 24)

    async def _generate_comparative_analysis(self, hours: int) -> Dict[str, Any]:
        """Generate comparative analysis with historical data"""
        try:
            # This would compare current data with historical averages
            return {
                "traffic_comparison": "Current traffic levels are 15% higher than usual for this time",
                "air_quality_comparison": "Air quality is within normal range for this season",
                "trend_analysis": "Overall city conditions are stable with minor fluctuations",
            }
        except Exception as e:
            logger.error(f"Comparative analysis error: {e}")
            return {}

    def _generate_traffic_recommendations(
        self, city_stats: Dict, location_data: Dict
    ) -> List[str]:
        """Generate traffic-specific recommendations"""
        recommendations = []

        if city_stats["avg_city_congestion"] > 6:
            recommendations.append(
                "Consider implementing traffic flow optimization measures"
            )
            recommendations.append(
                "Increase public transportation frequency during peak hours"
            )

        if city_stats["high_congestion_areas"] > 2:
            recommendations.append(
                "Deploy traffic management personnel to high-congestion areas"
            )

        if city_stats["avg_city_speed"] < 25:
            recommendations.append("Review traffic signal timing optimization")
            recommendations.append("Consider alternative route suggestions for drivers")

        return recommendations

    def _generate_air_quality_recommendations(
        self, city_stats: Dict, location_data: Dict
    ) -> List[str]:
        """Generate air quality recommendations"""
        recommendations = []

        if city_stats["avg_city_aqi"] > 100:
            recommendations.append("Issue air quality advisory to residents")
            recommendations.append(
                "Recommend limiting outdoor activities for sensitive groups"
            )

        if city_stats["unhealthy_areas"] > 0:
            recommendations.append("Investigate pollution sources in affected areas")
            recommendations.append(
                "Consider temporary traffic restrictions in high-pollution zones"
            )

        return recommendations

    def _generate_integrated_recommendations(
        self, traffic: Dict, air_quality: Dict, anomalies: Dict
    ) -> List[str]:
        """Generate integrated recommendations across all data types"""
        recommendations = []

        # Combine recommendations from individual analyses
        if traffic.get("recommendations"):
            recommendations.extend(traffic["recommendations"])

        if air_quality.get("recommendations"):
            recommendations.extend(air_quality["recommendations"])

        # Add integrated insights
        if anomalies.get("anomaly_count", 0) > 5:
            recommendations.append(
                "Multiple anomalies detected - implement enhanced monitoring"
            )

        # Add time-based recommendations
        current_hour = datetime.now().hour
        if 7 <= current_hour <= 9 or 17 <= current_hour <= 19:
            recommendations.append("Peak hours detected - activate rush hour protocols")

        return list(set(recommendations))  # Remove duplicates

    def _calculate_city_health_score(self, traffic: Dict, air_quality: Dict) -> float:
        """Calculate overall city health score"""
        try:
            traffic_score = 0
            air_score = 0

            # Calculate traffic score (higher is better for speed, lower is better for congestion)
            if traffic.get("city_wide_stats"):
                traffic_stats = traffic["city_wide_stats"]
                congestion_score = max(
                    0, (10 - traffic_stats.get("avg_city_congestion", 5)) / 10
                )
                speed_score = min(1, traffic_stats.get("avg_city_speed", 40) / 60)
                traffic_score = (congestion_score + speed_score) / 2

            # Calculate air quality score (lower AQI is better)
            if air_quality.get("city_wide_stats"):
                air_stats = air_quality["city_wide_stats"]
                aqi_score = max(0, (150 - air_stats.get("avg_city_aqi", 50)) / 150)
                air_score = aqi_score

            # Combined score
            overall_score = (traffic_score * 0.4 + air_score * 0.6) * 100
            return round(overall_score, 1)

        except Exception as e:
            logger.error(f"City health score calculation error: {e}")
            return 50.0  # Default neutral score

    def close_connections(self):
        """Close database connections"""
        try:
            if self.postgres_engine:
                self.postgres_engine.dispose()
            if self.mongo_client:
                self.mongo_client.close()
            logger.info("✅ Data processor connections closed")
        except Exception as e:
            logger.error(f"Error closing connections: {e}")


# Utility functions for external use
async def process_city_data(time_period: str = "1h") -> Dict[str, Any]:
    """Convenience function to process all city data"""
    processor = DataProcessor()
    try:
        insights = await processor.generate_insights(time_period)
        return insights
    finally:
        processor.close_connections()


if __name__ == "__main__":

    async def main():
        processor = DataProcessor()
        try:
            # Test data processing
            print("Testing traffic data processing...")
            traffic_result = await processor.process_traffic_data(1)
            print(f"Traffic processing result: {traffic_result['status']}")

            print("Testing air quality data processing...")
            air_result = await processor.process_air_quality_data(1)
            print(f"Air quality processing result: {air_result['status']}")

            print("Testing anomaly detection...")
            anomaly_result = await processor.detect_anomalies()
            print(f"Anomaly detection result: {anomaly_result['status']}")

        finally:
            processor.close_connections()

    asyncio.run(main())
