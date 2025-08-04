"""
Anomaly Detection System for Smart City Analytics
Detects unusual patterns in traffic, air quality, and system metrics
"""

import numpy as np
import pandas as pd
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from sklearn.ensemble import IsolationForest
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.decomposition import PCA
from sklearn.covariance import EllipticEnvelope
from scipy import stats
import pickle
import os
import asyncio

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Advanced anomaly detection with multiple algorithms"""

    def __init__(self, model_path: str = "models/"):
        self.model_path = model_path

        # Multiple anomaly detection models
        self.models = {
            "isolation_forest": IsolationForest(
                contamination=0.1, random_state=42, n_jobs=-1
            ),
            "dbscan": DBSCAN(eps=0.5, min_samples=5),
            "elliptic_envelope": EllipticEnvelope(contamination=0.1, random_state=42),
            "statistical": None,  # Custom statistical methods
        }

        self.scalers = {}
        self.pca_models = {}
        self.thresholds = {}
        self.feature_columns = []
        self.is_trained = False
        self.anomaly_history = []

        # Anomaly severity thresholds
        self.severity_thresholds = {
            "low": 0.3,
            "medium": 0.5,
            "high": 0.7,
            "critical": 0.9,
        }

        os.makedirs(model_path, exist_ok=True)

    def prepare_features(
        self, data: pd.DataFrame, data_type: str = "mixed"
    ) -> pd.DataFrame:
        """Prepare features for anomaly detection"""
        try:
            features_df = data.copy()

            # Time-based features
            if "timestamp" in features_df.columns:
                features_df["hour"] = pd.to_datetime(features_df["timestamp"]).dt.hour
                features_df["day_of_week"] = pd.to_datetime(
                    features_df["timestamp"]
                ).dt.dayofweek
                features_df["is_weekend"] = (features_df["day_of_week"] >= 5).astype(
                    int
                )
                features_df["is_rush_hour"] = (
                    features_df["hour"].isin([7, 8, 17, 18, 19]).astype(int)
                )

            # Data type specific features
            if data_type == "traffic":
                required_cols = ["congestion_level", "avg_speed", "vehicle_count"]

                # Traffic-specific derived features
                if all(col in features_df.columns for col in required_cols):
                    features_df["speed_congestion_ratio"] = features_df["avg_speed"] / (
                        features_df["congestion_level"] + 1
                    )
                    features_df["vehicles_per_congestion"] = features_df[
                        "vehicle_count"
                    ] / (features_df["congestion_level"] + 1)
                    features_df["congestion_speed_product"] = (
                        features_df["congestion_level"] * features_df["avg_speed"]
                    )

                # Traffic flow efficiency
                if "lane_occupancy" in features_df.columns:
                    features_df["flow_efficiency"] = features_df["vehicle_count"] / (
                        features_df["lane_occupancy"] + 0.1
                    )

                feature_cols = [
                    col
                    for col in [
                        "congestion_level",
                        "avg_speed",
                        "vehicle_count",
                        "hour",
                        "day_of_week",
                        "is_weekend",
                        "is_rush_hour",
                        "speed_congestion_ratio",
                        "vehicles_per_congestion",
                        "congestion_speed_product",
                        "lane_occupancy",
                        "flow_efficiency",
                    ]
                    if col in features_df.columns
                ]

            elif data_type == "air_quality":
                required_cols = ["aqi", "pm25"]

                # Air quality specific features
                if all(col in features_df.columns for col in required_cols):
                    features_df["pollutant_ratio"] = features_df["pm25"] / (
                        features_df["aqi"] + 1
                    )

                # Multi-pollutant interactions
                pollutants = ["pm25", "pm10", "no2", "o3", "co", "so2"]
                available_pollutants = [
                    col for col in pollutants if col in features_df.columns
                ]

                if len(available_pollutants) >= 2:
                    # Calculate pollutant diversity index
                    pollutant_values = features_df[available_pollutants].values
                    features_df["pollutant_diversity"] = stats.entropy(
                        pollutant_values + 1e-10, axis=1
                    )
                    features_df["max_pollutant"] = np.max(pollutant_values, axis=1)
                    features_df["pollutant_range"] = np.ptp(pollutant_values, axis=1)

                feature_cols = (
                    ["aqi"]
                    + available_pollutants
                    + [
                        "hour",
                        "day_of_week",
                        "is_weekend",
                        "is_rush_hour",
                        "pollutant_ratio",
                        "pollutant_diversity",
                        "max_pollutant",
                        "pollutant_range",
                    ]
                )
                feature_cols = [
                    col for col in feature_cols if col in features_df.columns
                ]

            else:  # Mixed or general data
                # Use all numerical columns
                numerical_cols = features_df.select_dtypes(include=[np.number]).columns
                feature_cols = [
                    col for col in numerical_cols if col not in ["id", "timestamp"]
                ]

                # Add derived features
                if len(feature_cols) >= 2:
                    # Statistical features across metrics
                    numeric_data = features_df[feature_cols].values
                    features_df["metric_mean"] = np.mean(numeric_data, axis=1)
                    features_df["metric_std"] = np.std(numeric_data, axis=1)
                    features_df["metric_range"] = np.ptp(numeric_data, axis=1)

                    feature_cols.extend(["metric_mean", "metric_std", "metric_range"])

            # Location-based features (if available)
            if "latitude" in features_df.columns and "longitude" in features_df.columns:
                # Distance from city center (assumed at 40.7589, -73.9851)
                center_lat, center_lon = 40.7589, -73.9851
                features_df["distance_from_center"] = np.sqrt(
                    (features_df["latitude"] - center_lat) ** 2
                    + (features_df["longitude"] - center_lon) ** 2
                )
                feature_cols.append("distance_from_center")

            self.feature_columns = feature_cols
            return features_df[feature_cols].fillna(0)

        except Exception as e:
            logger.error(f"Feature preparation error: {e}")
            raise

    async def train_models(
        self, training_data: pd.DataFrame, data_type: str = "mixed"
    ) -> Dict[str, Any]:
        """Train anomaly detection models"""
        try:
            logger.info(f"Training anomaly detection models for {data_type} data...")

            # Prepare features
            features_df = self.prepare_features(training_data, data_type)

            if len(features_df) < 100:
                raise ValueError("Insufficient training data for anomaly detection")

            # Scale features
            scaler = RobustScaler()  # More robust to outliers
            X_scaled = scaler.fit_transform(features_df)
            self.scalers[f"{data_type}_scaler"] = scaler

            # Apply PCA for dimensionality reduction (optional)
            if X_scaled.shape[1] > 10:
                pca = PCA(n_components=min(10, X_scaled.shape[1]), random_state=42)
                X_pca = pca.fit_transform(X_scaled)
                self.pca_models[f"{data_type}_pca"] = pca
            else:
                X_pca = X_scaled

            # Train models
            model_results = {}

            # 1. Isolation Forest
            try:
                iso_forest = self.models["isolation_forest"]
                iso_forest.fit(X_pca)

                # Get anomaly scores
                scores = iso_forest.decision_function(X_pca)
                predictions = iso_forest.predict(X_pca)

                # Calculate threshold for different severity levels
                anomaly_scores = (
                    scores[predictions == -1]
                    if len(scores[predictions == -1]) > 0
                    else scores
                )

                model_results["isolation_forest"] = {
                    "trained": True,
                    "anomaly_count": len(anomaly_scores),
                    "score_range": (float(np.min(scores)), float(np.max(scores))),
                    "threshold": float(
                        np.percentile(scores, 10)
                    ),  # Bottom 10% as anomalies
                }

            except Exception as e:
                logger.error(f"Isolation Forest training error: {e}")
                model_results["isolation_forest"] = {"trained": False, "error": str(e)}

            # 2. DBSCAN Clustering
            try:
                dbscan = DBSCAN(eps=0.5, min_samples=max(5, len(X_pca) // 100))
                cluster_labels = dbscan.fit_predict(X_pca)

                # Points labeled as -1 are anomalies
                anomaly_count = len(cluster_labels[cluster_labels == -1])
                cluster_count = len(set(cluster_labels)) - (
                    1 if -1 in cluster_labels else 0
                )

                model_results["dbscan"] = {
                    "trained": True,
                    "anomaly_count": anomaly_count,
                    "cluster_count": cluster_count,
                    "anomaly_ratio": anomaly_count / len(cluster_labels),
                }

            except Exception as e:
                logger.error(f"DBSCAN training error: {e}")
                model_results["dbscan"] = {"trained": False, "error": str(e)}

            # 3. Elliptic Envelope (Robust covariance)
            try:
                elliptic = self.models["elliptic_envelope"]
                elliptic.fit(X_pca)

                predictions = elliptic.predict(X_pca)
                scores = elliptic.decision_function(X_pca)

                model_results["elliptic_envelope"] = {
                    "trained": True,
                    "anomaly_count": len(predictions[predictions == -1]),
                    "score_range": (float(np.min(scores)), float(np.max(scores))),
                }

            except Exception as e:
                logger.error(f"Elliptic Envelope training error: {e}")
                model_results["elliptic_envelope"] = {"trained": False, "error": str(e)}

            # 4. Statistical Methods
            try:
                # Z-score based detection
                z_scores = np.abs(stats.zscore(X_scaled, axis=0))
                statistical_anomalies = np.any(z_scores > 3, axis=1)  # 3-sigma rule

                # IQR based detection
                Q1 = np.percentile(X_scaled, 25, axis=0)
                Q3 = np.percentile(X_scaled, 75, axis=0)
                IQR = Q3 - Q1

                # Points outside 1.5*IQR are potential outliers
                outlier_mask = np.any(
                    (X_scaled < (Q1 - 1.5 * IQR)) | (X_scaled > (Q3 + 1.5 * IQR)),
                    axis=1,
                )

                # Store statistical thresholds
                self.thresholds[f"{data_type}_statistical"] = {
                    "z_threshold": 3,
                    "iqr_multiplier": 1.5,
                    "Q1": Q1.tolist(),
                    "Q3": Q3.tolist(),
                    "IQR": IQR.tolist(),
                }

                model_results["statistical"] = {
                    "trained": True,
                    "z_score_anomalies": int(np.sum(statistical_anomalies)),
                    "iqr_anomalies": int(np.sum(outlier_mask)),
                    "combined_anomalies": int(
                        np.sum(statistical_anomalies | outlier_mask)
                    ),
                }

            except Exception as e:
                logger.error(f"Statistical methods error: {e}")
                model_results["statistical"] = {"trained": False, "error": str(e)}

            self.is_trained = True

            # Save models
            await self.save_models(data_type)

            logger.info("✅ Anomaly detection models training completed")

            return {
                "status": "success",
                "data_type": data_type,
                "training_samples": len(features_df),
                "features_used": len(self.feature_columns),
                "model_results": model_results,
            }

        except Exception as e:
            logger.error(f"Anomaly detection training error: {e}")
            return {"status": "error", "message": str(e)}

    async def detect_anomalies(
        self, data: pd.DataFrame, data_type: str = "mixed", sensitivity: str = "medium"
    ) -> Dict[str, Any]:
        """Detect anomalies in new data"""
        try:
            if not self.is_trained:
                await self.load_models(data_type)
                if not self.is_trained:
                    return {"status": "error", "message": "Models not trained"}

            # Prepare features
            features_df = self.prepare_features(data, data_type)

            if len(features_df) == 0:
                return {"status": "error", "message": "No features available"}

            # Scale features
            scaler_key = f"{data_type}_scaler"
            if scaler_key not in self.scalers:
                return {
                    "status": "error",
                    "message": f"Scaler not found for {data_type}",
                }

            X_scaled = self.scalers[scaler_key].transform(features_df)

            # Apply PCA if available
            pca_key = f"{data_type}_pca"
            if pca_key in self.pca_models:
                X_processed = self.pca_models[pca_key].transform(X_scaled)
            else:
                X_processed = X_scaled

            # Detect anomalies using multiple methods
            anomaly_results = []
            ensemble_scores = np.zeros(len(X_processed))
            method_count = 0

            # 1. Isolation Forest
            try:
                iso_scores = self.models["isolation_forest"].decision_function(
                    X_processed
                )
                iso_predictions = self.models["isolation_forest"].predict(X_processed)

                # Normalize scores to 0-1 range
                iso_scores_norm = (iso_scores - np.min(iso_scores)) / (
                    np.max(iso_scores) - np.min(iso_scores) + 1e-10
                )
                ensemble_scores += iso_scores_norm
                method_count += 1

                for i, (score, pred) in enumerate(
                    zip(iso_scores_norm, iso_predictions)
                ):
                    if pred == -1:
                        anomaly_results.append(
                            {
                                "index": i,
                                "method": "isolation_forest",
                                "anomaly_score": float(score),
                                "severity": self._determine_severity(
                                    score, sensitivity
                                ),
                                "details": {
                                    "raw_score": float(iso_scores[i]),
                                    "prediction": int(pred),
                                },
                            }
                        )

            except Exception as e:
                logger.error(f"Isolation Forest detection error: {e}")

            # 2. DBSCAN
            try:
                cluster_labels = DBSCAN(eps=0.5, min_samples=5).fit_predict(X_processed)

                for i, label in enumerate(cluster_labels):
                    if label == -1:  # Anomaly
                        anomaly_results.append(
                            {
                                "index": i,
                                "method": "dbscan",
                                "anomaly_score": 0.8,  # DBSCAN doesn't provide scores
                                "severity": self._determine_severity(0.8, sensitivity),
                                "details": {"cluster_label": int(label)},
                            }
                        )

            except Exception as e:
                logger.error(f"DBSCAN detection error: {e}")

            # 3. Elliptic Envelope
            try:
                elliptic_scores = self.models["elliptic_envelope"].decision_function(
                    X_processed
                )
                elliptic_predictions = self.models["elliptic_envelope"].predict(
                    X_processed
                )

                # Normalize scores
                elliptic_scores_norm = (elliptic_scores - np.min(elliptic_scores)) / (
                    np.max(elliptic_scores) - np.min(elliptic_scores) + 1e-10
                )
                ensemble_scores += elliptic_scores_norm
                method_count += 1

                for i, (score, pred) in enumerate(
                    zip(elliptic_scores_norm, elliptic_predictions)
                ):
                    if pred == -1:
                        anomaly_results.append(
                            {
                                "index": i,
                                "method": "elliptic_envelope",
                                "anomaly_score": float(score),
                                "severity": self._determine_severity(
                                    score, sensitivity
                                ),
                                "details": {"raw_score": float(elliptic_scores[i])},
                            }
                        )

            except Exception as e:
                logger.error(f"Elliptic Envelope detection error: {e}")

            # 4. Statistical Methods
            try:
                threshold_key = f"{data_type}_statistical"
                if threshold_key in self.thresholds:
                    thresholds = self.thresholds[threshold_key]

                    # Z-score detection
                    z_scores = np.abs(stats.zscore(X_scaled, axis=0))
                    z_anomalies = np.any(z_scores > thresholds["z_threshold"], axis=1)

                    # IQR detection
                    Q1 = np.array(thresholds["Q1"])
                    Q3 = np.array(thresholds["Q3"])
                    IQR = np.array(thresholds["IQR"])

                    iqr_anomalies = np.any(
                        (X_scaled < (Q1 - 1.5 * IQR)) | (X_scaled > (Q3 + 1.5 * IQR)),
                        axis=1,
                    )

                    for i in range(len(X_scaled)):
                        if z_anomalies[i] or iqr_anomalies[i]:
                            max_z_score = np.max(z_scores[i])
                            anomaly_score = min(
                                1.0, max_z_score / 5.0
                            )  # Normalize to 0-1

                            anomaly_results.append(
                                {
                                    "index": i,
                                    "method": "statistical",
                                    "anomaly_score": float(anomaly_score),
                                    "severity": self._determine_severity(
                                        anomaly_score, sensitivity
                                    ),
                                    "details": {
                                        "max_z_score": float(max_z_score),
                                        "z_anomaly": bool(z_anomalies[i]),
                                        "iqr_anomaly": bool(iqr_anomalies[i]),
                                    },
                                }
                            )

                    ensemble_scores += np.where(z_anomalies | iqr_anomalies, 1.0, 0.0)
                    method_count += 1

            except Exception as e:
                logger.error(f"Statistical detection error: {e}")

            # Calculate ensemble scores
            if method_count > 0:
                ensemble_scores /= method_count

            # Aggregate results by index
            aggregated_anomalies = {}
            for result in anomaly_results:
                idx = result["index"]
                if idx not in aggregated_anomalies:
                    aggregated_anomalies[idx] = {
                        "index": idx,
                        "methods": [],
                        "scores": [],
                        "max_severity": "low",
                        "ensemble_score": float(ensemble_scores[idx]),
                        "details": {},
                    }

                agg = aggregated_anomalies[idx]
                agg["methods"].append(result["method"])
                agg["scores"].append(result["anomaly_score"])
                agg["details"][result["method"]] = result["details"]

                # Update max severity
                severities = ["low", "medium", "high", "critical"]
                if severities.index(result["severity"]) > severities.index(
                    agg["max_severity"]
                ):
                    agg["max_severity"] = result["severity"]

            # Convert to list and add data context
            final_anomalies = []
            for agg in aggregated_anomalies.values():
                idx = agg["index"]

                # Add original data context
                original_data = data.iloc[idx].to_dict() if idx < len(data) else {}

                final_anomalies.append(
                    {
                        "anomaly_id": f"{data_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{idx}",
                        "index": idx,
                        "methods_detected": agg["methods"],
                        "method_count": len(agg["methods"]),
                        "avg_score": float(np.mean(agg["scores"])),
                        "max_score": float(np.max(agg["scores"])),
                        "ensemble_score": agg["ensemble_score"],
                        "severity": agg["max_severity"],
                        "confidence": min(
                            1.0, len(agg["methods"]) / 4.0
                        ),  # Based on method agreement
                        "detected_at": datetime.now().isoformat(),
                        "data_type": data_type,
                        "original_data": original_data,
                        "detection_details": agg["details"],
                        "recommended_actions": self._generate_recommendations(
                            agg["max_severity"], data_type, original_data
                        ),
                    }
                )

            # Sort by severity and score
            severity_order = {"critical": 4, "high": 3, "medium": 2, "low": 1}
            final_anomalies.sort(
                key=lambda x: (severity_order[x["severity"]], x["max_score"]),
                reverse=True,
            )

            # Store in history
            self.anomaly_history.extend(final_anomalies)
            if len(self.anomaly_history) > 1000:  # Keep last 1000 anomalies
                self.anomaly_history = self.anomaly_history[-1000:]

            return {
                "status": "success",
                "detection_time": datetime.now().isoformat(),
                "data_type": data_type,
                "samples_analyzed": len(data),
                "anomalies_detected": len(final_anomalies),
                "severity_breakdown": self._get_severity_breakdown(final_anomalies),
                "anomalies": final_anomalies,
                "summary": self._generate_detection_summary(final_anomalies, data_type),
            }

        except Exception as e:
            logger.error(f"Anomaly detection error: {e}")
            return {"status": "error", "message": str(e)}

    def _determine_severity(self, score: float, sensitivity: str) -> str:
        """Determine anomaly severity based on score and sensitivity"""
        # Adjust thresholds based on sensitivity
        sensitivity_multipliers = {"low": 1.3, "medium": 1.0, "high": 0.7}

        multiplier = sensitivity_multipliers.get(sensitivity, 1.0)

        if score >= self.severity_thresholds["critical"] * multiplier:
            return "critical"
        elif score >= self.severity_thresholds["high"] * multiplier:
            return "high"
        elif score >= self.severity_thresholds["medium"] * multiplier:
            return "medium"
        else:
            return "low"

    def _generate_recommendations(
        self, severity: str, data_type: str, original_data: Dict
    ) -> List[str]:
        """Generate recommendations based on anomaly"""
        recommendations = []

        if data_type == "traffic":
            if severity in ["critical", "high"]:
                recommendations.extend(
                    [
                        "Immediate traffic management intervention required",
                        "Deploy traffic control personnel to affected area",
                        "Consider implementing temporary traffic restrictions",
                        "Monitor for potential incidents or accidents",
                    ]
                )
            elif severity == "medium":
                recommendations.extend(
                    [
                        "Increased monitoring recommended",
                        "Review traffic signal timing",
                        "Consider alternative route suggestions",
                    ]
                )
            else:
                recommendations.append("Continue normal monitoring")

        elif data_type == "air_quality":
            if severity in ["critical", "high"]:
                recommendations.extend(
                    [
                        "Issue public health advisory immediately",
                        "Investigate pollution sources in the area",
                        "Recommend limiting outdoor activities",
                        "Consider temporary emission restrictions",
                    ]
                )
            elif severity == "medium":
                recommendations.extend(
                    [
                        "Monitor air quality closely",
                        "Alert sensitive groups",
                        "Review recent industrial activity",
                    ]
                )
            else:
                recommendations.append("Continue routine monitoring")

        else:  # General recommendations
            if severity in ["critical", "high"]:
                recommendations.extend(
                    [
                        "Immediate investigation required",
                        "Verify sensor functionality",
                        "Check for system issues",
                    ]
                )
            else:
                recommendations.append("Monitor for recurring patterns")

        return recommendations

    def _get_severity_breakdown(self, anomalies: List[Dict]) -> Dict[str, int]:
        """Get count of anomalies by severity"""
        breakdown = {"low": 0, "medium": 0, "high": 0, "critical": 0}
        for anomaly in anomalies:
            severity = anomaly.get("severity", "low")
            if severity in breakdown:
                breakdown[severity] += 1
        return breakdown

    def _generate_detection_summary(self, anomalies: List[Dict], data_type: str) -> str:
        """Generate a summary of the detection results"""
        if not anomalies:
            return f"No anomalies detected in {data_type} data."

        severity_counts = self._get_severity_breakdown(anomalies)
        critical_high = severity_counts["critical"] + severity_counts["high"]

        if critical_high > 0:
            return f"ALERT: {critical_high} critical/high severity anomalies detected in {data_type} data requiring immediate attention."
        elif severity_counts["medium"] > 0:
            return f"WARNING: {severity_counts['medium']} medium severity anomalies detected in {data_type} data."
        else:
            return f"INFO: {severity_counts['low']} low severity anomalies detected in {data_type} data."

    async def save_models(self, data_type: str):
        """Save trained models to disk"""
        try:
            model_file = os.path.join(
                self.model_path, f"anomaly_models_{data_type}.pkl"
            )

            model_data = {
                "models": self.models,
                "scalers": self.scalers,
                "pca_models": self.pca_models,
                "thresholds": self.thresholds,
                "feature_columns": self.feature_columns,
                "is_trained": self.is_trained,
                "data_type": data_type,
                "created_at": datetime.now().isoformat(),
            }

            with open(model_file, "wb") as f:
                pickle.dump(model_data, f)

            logger.info(f"Anomaly models saved to {model_file}")

        except Exception as e:
            logger.error(f"Error saving anomaly models: {e}")

    async def load_models(self, data_type: str):
        """Load trained models from disk"""
        try:
            model_file = os.path.join(
                self.model_path, f"anomaly_models_{data_type}.pkl"
            )

            if not os.path.exists(model_file):
                logger.warning(f"No saved anomaly models found for {data_type}")
                return False

            with open(model_file, "rb") as f:
                model_data = pickle.load(f)

            self.models = model_data.get("models", {})
            self.scalers = model_data.get("scalers", {})
            self.pca_models = model_data.get("pca_models", {})
            self.thresholds = model_data.get("thresholds", {})
            self.feature_columns = model_data.get("feature_columns", [])
            self.is_trained = model_data.get("is_trained", False)

            logger.info(f"Anomaly models loaded for {data_type}")
            return True

        except Exception as e:
            logger.error(f"Error loading anomaly models: {e}")
            return False

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the anomaly detection models"""
        return {
            "is_trained": self.is_trained,
            "feature_count": len(self.feature_columns),
            "available_models": list(self.models.keys()),
            "scalers": list(self.scalers.keys()),
            "thresholds": list(self.thresholds.keys()),
            "anomaly_history_size": len(self.anomaly_history),
        }

    def get_anomaly_statistics(self) -> Dict[str, Any]:
        """Get statistics from anomaly history"""
        if not self.anomaly_history:
            return {"total_anomalies": 0}

        # Count by severity
        severity_counts = {"low": 0, "medium": 0, "high": 0, "critical": 0}
        data_type_counts = {}

        for anomaly in self.anomaly_history:
            severity = anomaly.get("severity", "low")
            if severity in severity_counts:
                severity_counts[severity] += 1

            data_type = anomaly.get("data_type", "unknown")
            data_type_counts[data_type] = data_type_counts.get(data_type, 0) + 1

        return {
            "total_anomalies": len(self.anomaly_history),
            "severity_breakdown": severity_counts,
            "data_type_breakdown": data_type_counts,
            "recent_anomalies": len(
                [
                    a
                    for a in self.anomaly_history
                    if datetime.fromisoformat(a["detected_at"])
                    > datetime.now() - timedelta(hours=24)
                ]
            ),
        }


if __name__ == "__main__":

    async def test_anomaly_detector():
        detector = AnomalyDetector()

        # Create sample data with anomalies
        np.random.seed(42)
        normal_data = np.random.normal(50, 10, (100, 5))
        anomaly_data = np.random.normal(150, 20, (10, 5))  # Clear anomalies

        combined_data = np.vstack([normal_data, anomaly_data])

        df = pd.DataFrame(
            combined_data,
            columns=["metric1", "metric2", "metric3", "metric4", "metric5"],
        )
        df["timestamp"] = pd.date_range("2024-01-01", periods=len(df), freq="H")

        # Train models
        print("Training anomaly detection models...")
        train_result = await detector.train_models(df, "mixed")
        print(f"Training result: {train_result}")

        # Detect anomalies
        print("Detecting anomalies...")
        detection_result = await detector.detect_anomalies(df, "mixed", "medium")
        print(f"Detection result: {detection_result}")

    asyncio.run(test_anomaly_detector())
