"""
Traffic Prediction Model for Smart City Analytics
Uses machine learning to predict traffic congestion patterns
"""

import numpy as np
import pandas as pd
import joblib
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import os
import pickle
import asyncio

logger = logging.getLogger(__name__)


class TrafficPredictor:
    """Advanced traffic prediction model with ensemble methods"""

    def __init__(self, model_path: str = "models/"):
        self.model_path = model_path
        self.models = {
            "random_forest": RandomForestRegressor(
                n_estimators=100, max_depth=10, random_state=42, n_jobs=-1
            ),
            "gradient_boost": GradientBoostingRegressor(
                n_estimators=100, max_depth=6, learning_rate=0.1, random_state=42
            ),
            "linear": LinearRegression(),
        }
        self.scalers = {}
        self.encoders = {}
        self.feature_columns = []
        self.is_trained = False
        self.model_metrics = {}

        # Ensure model directory exists
        os.makedirs(model_path, exist_ok=True)

    def prepare_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """Prepare features for training/prediction"""
        try:
            # Create time-based features
            data["hour"] = pd.to_datetime(data["timestamp"]).dt.hour
            data["day_of_week"] = pd.to_datetime(data["timestamp"]).dt.dayofweek
            data["month"] = pd.to_datetime(data["timestamp"]).dt.month
            data["is_weekend"] = (data["day_of_week"] >= 5).astype(int)

            # Create rush hour features
            data["is_morning_rush"] = (
                (data["hour"] >= 7) & (data["hour"] <= 9)
            ).astype(int)
            data["is_evening_rush"] = (
                (data["hour"] >= 17) & (data["hour"] <= 19)
            ).astype(int)
            data["is_rush_hour"] = (
                data["is_morning_rush"] | data["is_evening_rush"]
            ).astype(int)

            # Create seasonal features
            data["hour_sin"] = np.sin(2 * np.pi * data["hour"] / 24)
            data["hour_cos"] = np.cos(2 * np.pi * data["hour"] / 24)
            data["day_sin"] = np.sin(2 * np.pi * data["day_of_week"] / 7)
            data["day_cos"] = np.cos(2 * np.pi * data["day_of_week"] / 7)

            # Location-based features
            if "location_id" in data.columns:
                if "location_encoder" not in self.encoders:
                    self.encoders["location_encoder"] = LabelEncoder()
                    data["location_encoded"] = self.encoders[
                        "location_encoder"
                    ].fit_transform(data["location_id"])
                else:
                    try:
                        data["location_encoded"] = self.encoders[
                            "location_encoder"
                        ].transform(data["location_id"])
                    except ValueError:
                        # Handle unseen locations
                        data["location_encoded"] = 0

            # Weather impact features (if available)
            if "weather_condition" in data.columns:
                data["is_bad_weather"] = (
                    data["weather_condition"]
                    .isin(["rain", "snow", "storm"])
                    .astype(int)
                )

            # Historical features (rolling averages)
            if len(data) > 24:  # Need sufficient data
                data = data.sort_values("timestamp")
                data["congestion_lag_1"] = data["congestion_level"].shift(1)
                data["congestion_lag_2"] = data["congestion_level"].shift(2)
                data["congestion_rolling_mean_3"] = (
                    data["congestion_level"].rolling(window=3).mean()
                )
                data["congestion_rolling_std_3"] = (
                    data["congestion_level"].rolling(window=3).std()
                )
                data["speed_lag_1"] = data["avg_speed"].shift(1)
                data["vehicle_count_lag_1"] = data["vehicle_count"].shift(1)

            # Select feature columns
            feature_cols = [
                "hour",
                "day_of_week",
                "month",
                "is_weekend",
                "is_morning_rush",
                "is_evening_rush",
                "is_rush_hour",
                "hour_sin",
                "hour_cos",
                "day_sin",
                "day_cos",
                "latitude",
                "longitude",
                "vehicle_count",
                "avg_speed",
            ]

            # Add encoded features if they exist
            if "location_encoded" in data.columns:
                feature_cols.append("location_encoded")
            if "is_bad_weather" in data.columns:
                feature_cols.append("is_bad_weather")

            # Add lag features if they exist
            lag_features = [
                "congestion_lag_1",
                "congestion_lag_2",
                "congestion_rolling_mean_3",
                "congestion_rolling_std_3",
                "speed_lag_1",
                "vehicle_count_lag_1",
            ]
            for feature in lag_features:
                if feature in data.columns:
                    feature_cols.append(feature)

            # Filter to existing columns
            feature_cols = [col for col in feature_cols if col in data.columns]
            self.feature_columns = feature_cols

            return data[feature_cols].fillna(0)

        except Exception as e:
            logger.error(f"Feature preparation error: {e}")
            raise

    async def train_model(
        self, training_data: pd.DataFrame, target_column: str = "congestion_level"
    ) -> Dict[str, Any]:
        """Train the traffic prediction model"""
        try:
            logger.info("Starting traffic prediction model training...")

            # Prepare features
            features_df = self.prepare_features(training_data)
            target = training_data[target_column].values

            # Remove rows with NaN in target
            mask = ~np.isnan(target)
            features_df = features_df[mask]
            target = target[mask]

            if len(features_df) < 50:
                raise ValueError(
                    "Insufficient training data (need at least 50 samples)"
                )

            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                features_df, target, test_size=0.2, random_state=42
            )

            # Scale features
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            self.scalers["feature_scaler"] = scaler

            # Train ensemble models
            model_scores = {}

            for model_name, model in self.models.items():
                try:
                    # Train model
                    if model_name == "linear":
                        model.fit(X_train_scaled, y_train)
                        y_pred = model.predict(X_test_scaled)
                    else:
                        model.fit(X_train, y_train)
                        y_pred = model.predict(X_test)

                    # Calculate metrics
                    mse = mean_squared_error(y_test, y_pred)
                    mae = mean_absolute_error(y_test, y_pred)
                    r2 = r2_score(y_test, y_pred)

                    model_scores[model_name] = {
                        "mse": mse,
                        "mae": mae,
                        "r2": r2,
                        "rmse": np.sqrt(mse),
                    }

                    logger.info(f"{model_name} - MAE: {mae:.3f}, R²: {r2:.3f}")

                except Exception as e:
                    logger.error(f"Error training {model_name}: {e}")
                    model_scores[model_name] = {"error": str(e)}

            self.model_metrics = model_scores
            self.is_trained = True

            # Save models
            await self.save_models()

            # Create ensemble predictions
            ensemble_pred = self._ensemble_predict(X_test, use_scaled=True)
            if ensemble_pred is not None:
                ensemble_mae = mean_absolute_error(y_test, ensemble_pred)
                ensemble_r2 = r2_score(y_test, ensemble_pred)
                model_scores["ensemble"] = {
                    "mae": ensemble_mae,
                    "r2": ensemble_r2,
                    "rmse": np.sqrt(mean_squared_error(y_test, ensemble_pred)),
                }

            logger.info("✅ Traffic prediction model training completed")

            return {
                "status": "success",
                "model_metrics": model_scores,
                "training_samples": len(X_train),
                "test_samples": len(X_test),
                "features_used": len(self.feature_columns),
                "feature_names": self.feature_columns,
            }

        except Exception as e:
            logger.error(f"Model training error: {e}")
            return {"status": "error", "message": str(e)}

    def _ensemble_predict(self, X, use_scaled: bool = False) -> Optional[np.ndarray]:
        """Create ensemble prediction from multiple models"""
        try:
            predictions = []
            weights = []

            for model_name, model in self.models.items():
                if (
                    model_name in self.model_metrics
                    and "error" not in self.model_metrics[model_name]
                ):
                    try:
                        if model_name == "linear" and use_scaled:
                            pred = model.predict(X)
                        elif model_name == "linear":
                            X_scaled = self.scalers["feature_scaler"].transform(X)
                            pred = model.predict(X_scaled)
                        else:
                            pred = model.predict(X)

                        predictions.append(pred)

                        # Weight by R² score
                        r2_score = self.model_metrics[model_name].get("r2", 0)
                        weights.append(max(0, r2_score))  # Ensure non-negative weight

                    except Exception as e:
                        logger.warning(
                            f"Error in ensemble prediction for {model_name}: {e}"
                        )
                        continue

            if not predictions:
                return None

            # Weighted average
            if sum(weights) > 0:
                predictions = np.array(predictions)
                weights = np.array(weights) / sum(weights)  # Normalize weights
                ensemble = np.average(predictions, axis=0, weights=weights)
            else:
                # Simple average if no valid weights
                ensemble = np.mean(predictions, axis=0)

            return ensemble

        except Exception as e:
            logger.error(f"Ensemble prediction error: {e}")
            return None

    async def predict(
        self, input_data: pd.DataFrame, hours_ahead: int = 3
    ) -> Dict[str, Any]:
        """Make traffic predictions"""
        try:
            if not self.is_trained:
                await self.load_models()
                if not self.is_trained:
                    return {"status": "error", "message": "Model not trained"}

            # Prepare features
            features_df = self.prepare_features(input_data)

            # Make predictions
            predictions = []

            # Current prediction
            current_pred = self._ensemble_predict(features_df)
            if current_pred is not None:
                predictions.extend(current_pred)

            # Future predictions (simplified approach)
            for i in range(1, hours_ahead + 1):
                # Simulate future time
                future_data = input_data.copy()
                current_time = pd.to_datetime(future_data["timestamp"].iloc[0])
                future_time = current_time + timedelta(hours=i)
                future_data["timestamp"] = future_time

                # Update time-based features
                future_features = self.prepare_features(future_data)

                # Predict
                future_pred = self._ensemble_predict(future_features)
                if future_pred is not None:
                    predictions.extend(future_pred)

            # Calculate confidence based on model performance
            confidence = self._calculate_prediction_confidence()

            return {
                "status": "success",
                "predictions": predictions,
                "confidence": confidence,
                "hours_ahead": hours_ahead,
                "model_used": "ensemble",
                "prediction_time": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return {"status": "error", "message": str(e)}

    def _calculate_prediction_confidence(self) -> float:
        """Calculate prediction confidence based on model performance"""
        try:
            if "ensemble" in self.model_metrics:
                r2 = self.model_metrics["ensemble"].get("r2", 0)
                return max(0.5, min(1.0, r2))  # Bound between 0.5 and 1.0

            # Use best individual model performance
            best_r2 = 0
            for metrics in self.model_metrics.values():
                if isinstance(metrics, dict) and "r2" in metrics:
                    best_r2 = max(best_r2, metrics["r2"])

            return max(0.5, min(1.0, best_r2))

        except Exception:
            return 0.75  # Default confidence

    async def save_models(self):
        """Save trained models to disk"""
        try:
            model_file = os.path.join(self.model_path, "traffic_prediction_models.pkl")

            model_data = {
                "models": self.models,
                "scalers": self.scalers,
                "encoders": self.encoders,
                "feature_columns": self.feature_columns,
                "model_metrics": self.model_metrics,
                "is_trained": self.is_trained,
                "created_at": datetime.now().isoformat(),
            }

            with open(model_file, "wb") as f:
                pickle.dump(model_data, f)

            logger.info(f"Traffic models saved to {model_file}")

        except Exception as e:
            logger.error(f"Error saving models: {e}")

    async def load_models(self):
        """Load trained models from disk"""
        try:
            model_file = os.path.join(self.model_path, "traffic_prediction_models.pkl")

            if not os.path.exists(model_file):
                logger.warning("No saved traffic models found")
                return False

            with open(model_file, "rb") as f:
                model_data = pickle.load(f)

            self.models = model_data.get("models", {})
            self.scalers = model_data.get("scalers", {})
            self.encoders = model_data.get("encoders", {})
            self.feature_columns = model_data.get("feature_columns", [])
            self.model_metrics = model_data.get("model_metrics", {})
            self.is_trained = model_data.get("is_trained", False)

            logger.info("Traffic models loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Error loading models: {e}")
            return False

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model"""
        return {
            "is_trained": self.is_trained,
            "model_metrics": self.model_metrics,
            "feature_count": len(self.feature_columns),
            "feature_names": self.feature_columns,
            "available_models": list(self.models.keys()),
        }

    async def retrain_if_needed(
        self, new_data: pd.DataFrame, retrain_threshold: float = 0.1
    ):
        """Retrain model if performance degrades"""
        try:
            if not self.is_trained:
                return await self.train_model(new_data)

            # Test current model performance on new data
            features_df = self.prepare_features(new_data)
            target = new_data["congestion_level"].values

            # Remove rows with NaN
            mask = ~np.isnan(target)
            features_df = features_df[mask]
            target = target[mask]

            if len(features_df) < 10:
                return {"status": "insufficient_data"}

            # Make predictions
            predictions = self._ensemble_predict(features_df)
            if predictions is None:
                return {"status": "prediction_error"}

            # Calculate current performance
            current_mae = mean_absolute_error(target, predictions)

            # Compare with expected performance
            expected_mae = self.model_metrics.get("ensemble", {}).get(
                "mae", float("inf")
            )

            if current_mae > expected_mae * (1 + retrain_threshold):
                logger.info(
                    f"Model performance degraded (MAE: {current_mae:.3f} vs {expected_mae:.3f}), retraining..."
                )
                return await self.train_model(new_data)

            return {
                "status": "no_retrain_needed",
                "current_mae": current_mae,
                "expected_mae": expected_mae,
            }

        except Exception as e:
            logger.error(f"Retrain check error: {e}")
            return {"status": "error", "message": str(e)}


# Utility functions
async def create_sample_training_data() -> pd.DataFrame:
    """Create sample training data for testing"""
    np.random.seed(42)

    # Generate timestamps
    start_time = datetime.now() - timedelta(days=30)
    timestamps = [start_time + timedelta(hours=i) for i in range(30 * 24)]

    data = []
    locations = [
        "downtown_financial",
        "downtown_shopping",
        "residential_north",
        "industrial_east",
    ]

    for timestamp in timestamps:
        for location in locations:
            # Simulate realistic traffic patterns
            hour = timestamp.hour
            day_of_week = timestamp.weekday()

            # Base congestion by time and location
            if location.startswith("downtown"):
                base_congestion = 4
            elif location.startswith("residential"):
                base_congestion = 2
            else:
                base_congestion = 3

            # Rush hour effects
            if hour in [7, 8, 17, 18, 19]:
                base_congestion += 3
            elif hour in [9, 10, 11, 14, 15, 16]:
                base_congestion += 1

            # Weekend effects
            if day_of_week >= 5:
                base_congestion -= 1

            # Add noise
            congestion = max(0, min(10, base_congestion + np.random.normal(0, 1)))

            # Correlated metrics
            avg_speed = max(10, 60 - (congestion * 4) + np.random.normal(0, 3))
            vehicle_count = max(0, congestion * 20 + np.random.normal(0, 10))

            # Coordinates (simplified)
            coords = {
                "downtown_financial": (40.7589, -73.9851),
                "downtown_shopping": (40.7505, -73.9934),
                "residential_north": (40.7831, -73.9712),
                "industrial_east": (40.7282, -73.9942),
            }

            lat, lon = coords[location]

            data.append(
                {
                    "timestamp": timestamp,
                    "location_id": location,
                    "latitude": lat,
                    "longitude": lon,
                    "congestion_level": congestion,
                    "avg_speed": avg_speed,
                    "vehicle_count": vehicle_count,
                }
            )

    return pd.DataFrame(data)


if __name__ == "__main__":

    async def test_traffic_predictor():
        """Test the traffic predictor"""
        predictor = TrafficPredictor()

        # Create sample data
        print("Creating sample training data...")
        training_data = await create_sample_training_data()
        print(f"Created {len(training_data)} training samples")

        # Train model
        print("Training model...")
        result = await predictor.train_model(training_data)
        print(f"Training result: {result}")

        # Make prediction
        print("Making predictions...")
        sample_input = training_data.head(1)
        prediction = await predictor.predict(sample_input, hours_ahead=3)
        print(f"Prediction result: {prediction}")

        # Get model info
        info = predictor.get_model_info()
        print(f"Model info: {info}")

    asyncio.run(test_traffic_predictor())
