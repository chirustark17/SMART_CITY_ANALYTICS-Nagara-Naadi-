"""
Air Quality Prediction Model for Smart City Analytics
Uses machine learning to predict air quality indices and pollutant levels
"""

import numpy as np
import pandas as pd
import joblib
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.multioutput import MultiOutputRegressor
import os
import pickle
import asyncio

logger = logging.getLogger(__name__)

class AirQualityPredictor:
    """Advanced air quality prediction model for multiple pollutants"""

    def __init__(self, model_path: str = "models/"):
        self.model_path = model_path
        self.models = {
            'random_forest': MultiOutputRegressor(RandomForestRegressor(
                n_estimators=100,
                max_depth=12,
                random_state=42,
                n_jobs=-1
            )),
            'gradient_boost': MultiOutputRegressor(GradientBoostingRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42
            )),
            'ridge': MultiOutputRegressor(Ridge(alpha=1.0))
        }
        self.scalers = {}
        self.encoders = {}
        self.feature_columns = []
        self.target_columns = ['aqi', 'pm25', 'pm10', 'no2', 'o3', 'co', 'so2']
        self.is_trained = False
        self.model_metrics = {}

        # Air quality thresholds for health advisories
        self.aqi_thresholds = {
            'good': (0, 50),
            'moderate': (51, 100),
            'unhealthy_sensitive': (101, 150),
            'unhealthy': (151, 200),
            'very_unhealthy': (201, 300),
            'hazardous': (301, 500)
        }

        os.makedirs(model_path, exist_ok=True)

    def prepare_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """Prepare features for air quality prediction"""
        try:
            # Time-based features
            data['hour'] = pd.to_datetime(data['timestamp']).dt.hour
            data['day_of_week'] = pd.to_datetime(data['timestamp']).dt.dayofweek
            data['month'] = pd.to_datetime(data['timestamp']).dt.month
            data['season'] = ((pd.to_datetime(data['timestamp']).dt.month % 12) // 3 + 1)
            data['is_weekend'] = (data['day_of_week'] >= 5).astype(int)

            # Pollution pattern features
            data['is_rush_hour'] = ((data['hour'].isin([7, 8, 17, 18, 19]))).astype(int)
            data['is_daytime'] = ((data['hour'] >= 6) & (data['hour'] <= 18)).astype(int)
            data['is_winter'] = (data['month'].isin([12, 1, 2])).astype(int)

            # Cyclical encoding for time features
            data['hour_sin'] = np.sin(2 * np.pi * data['hour'] / 24)
            data['hour_cos'] = np.cos(2 * np.pi * data['hour'] / 24)
            data['month_sin'] = np.sin(2 * np.pi * data['month'] / 12)
            data['month_cos'] = np.cos(2 * np.pi * data['month'] / 12)
            data['day_sin'] = np.sin(2 * np.pi * data['day_of_week'] / 7)
            data['day_cos'] = np.cos(2 * np.pi * data['day_of_week'] / 7)

            # Location encoding
            if 'location_id' in data.columns:
                if 'location_encoder' not in self.encoders:
                    self.encoders['location_encoder'] = LabelEncoder()
                    data['location_encoded'] = self.encoders['location_encoder'].fit_transform(data['location_id'])
                else:
                    try:
                        data['location_encoded'] = self.encoders['location_encoder'].transform(data['location_id'])
                    except ValueError:
                        data['location_encoded'] = 0

            # Weather features (if available)
            weather_features = ['temperature', 'humidity', 'wind_speed', 'pressure']
            for feature in weather_features:
                if feature not in data.columns:
                    # Generate synthetic weather data based on time patterns
                    if feature == 'temperature':
                        data[feature] = 15 + 10 * np.sin(2 * np.pi * data['hour'] / 24) + np.random.normal(0, 2, len(data))
                    elif feature == 'humidity':
                        data[feature] = 60 + 20 * np.sin(2 * np.pi * (data['hour'] - 6) / 24) + np.random.normal(0, 5, len(data))
                    elif feature == 'wind_speed':
                        data[feature] = 5 + 3 * np.sin(2 * np.pi * data['hour'] / 24) + np.random.exponential(2, len(data))
                    elif feature == 'pressure':
                        data[feature] = 1013 + np.random.normal(0, 10, len(data))

            # Wind effect on pollution dispersion
            data['wind_effect'] = 1 / (1 + data['wind_speed'])  # Higher wind = lower pollution

            # Traffic correlation features
            if 'traffic_volume' not in data.columns:
                # Estimate traffic volume based on time patterns
                traffic_base = np.where(data['is_rush_hour'], 100, 50)
                traffic_base = np.where(data['is_weekend'], traffic_base * 0.7, traffic_base)
                data['traffic_volume'] = traffic_base + np.random.normal(0, 10, len(data))

            # Historical lag features
            if len(data) > 24:
                data = data.sort_values('timestamp')
                for pollutant in ['aqi', 'pm25', 'no2']:
                    if pollutant in data.columns:
                        data[f'{pollutant}_lag_1'] = data[pollutant].shift(1)
                        data[f'{pollutant}_lag_24'] = data[pollutant].shift(24)  # Same hour yesterday
                        data[f'{pollutant}_rolling_mean_3'] = data[pollutant].rolling(window=3).mean()
                        data[f'{pollutant}_rolling_std_3'] = data[pollutant].rolling(window=3).std()

            # Interaction features
            data['temp_humidity_interaction'] = data['temperature'] * data['humidity'] / 100
            data['traffic_wind_interaction'] = data['traffic_volume'] * data['wind_effect']

            # Select feature columns
            feature_cols = [
                'hour', 'day_of_week', 'month', 'season', 'is_weekend',
                'is_rush_hour', 'is_daytime', 'is_winter',
                'hour_sin', 'hour_cos', 'month_sin', 'month_cos', 'day_sin', 'day_cos',
                'latitude', 'longitude',
                'temperature', 'humidity', 'wind_speed', 'pressure', 'wind_effect',
                'traffic_volume', 'temp_humidity_interaction', 'traffic_wind_interaction'
            ]

            # Add encoded features
            if 'location_encoded' in data.columns:
                feature_cols.append('location_encoded')

            # Add lag features if they exist
            for pollutant in ['aqi', 'pm25', 'no2']:
                lag_features = [f'{pollutant}_lag_1', f'{pollutant}_lag_24',
                              f'{pollutant}_rolling_mean_3', f'{pollutant}_rolling_std_3']
                for feature in lag_features:
                    if feature in data.columns:
                        feature_cols.append(feature)

            # Filter to existing columns
            feature_cols = [col for col in feature_cols if col in data.columns]
            self.feature_columns = feature_cols

            return data[feature_cols].fillna(method='bfill').fillna(0)

        except Exception as e:
            logger.error(f"Feature preparation error: {e}")
            raise

    async def train_model(self, training_data: pd.DataFrame) -> Dict[str, Any]:
        """Train the air quality prediction model"""
        try:
            logger.info("Starting air quality prediction model training...")

            # Prepare features
            features_df = self.prepare_features(training_data)

            # Prepare targets
            available_targets = [col for col in self.target_columns if col in training_data.columns]
            if not available_targets:
                raise ValueError("No target columns found in training data")

            targets_df = training_data[available_targets].fillna(method='bfill').fillna(0)

            # Remove rows with invalid data
            valid_mask = ~(features_df.isnull().any(axis=1) | targets_df.isnull().any(axis=1))
            features_df = features_df[valid_mask]
            targets_df = targets_df[valid_mask]

            if len(features_df) < 100:
                raise ValueError("Insufficient training data (need at least 100 samples)")

            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                features_df, targets_df, test_size=0.2, random_state=42
            )

            # Scale features
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            self.scalers['feature_scaler'] = scaler

            # Train models
            model_scores = {}

            for model_name, model in self.models.items():
                try:
                    if model_name == 'ridge':
                        model.fit(X_train_scaled, y_train)
                        y_pred = model.predict(X_test_scaled)
                    else:
                        model.fit(X_train, y_train)
                        y_pred = model.predict(X_test)

                    # Calculate metrics for each target
                    target_metrics = {}
                    for i, target in enumerate(available_targets):
                        if y_test.shape[1] > i:
                            true_values = y_test.iloc[:, i]
                            pred_values = y_pred[:, i] if y_pred.ndim > 1 else y_pred

                            mse = mean_squared_error(true_values, pred_values)
                            mae = mean_absolute_error(true_values, pred_values)
                            r2 = r2_score(true_values, pred_values)

                            target_metrics[target] = {
                                'mse': mse,
                                'mae': mae,
                                'r2': r2,
                                'rmse': np.sqrt(mse)
                            }

                    # Overall metrics (average across targets)
                    avg_mae = np.mean([m['mae'] for m in target_metrics.values()])
                    avg_r2 = np.mean([m['r2'] for m in target_metrics.values()])

                    model_scores[model_name] = {
                        'overall_mae': avg_mae,
                        'overall_r2': avg_r2,
                        'target_metrics': target_metrics
                    }

                    logger.info(f"{model_name} - Overall MAE: {avg_mae:.3f}, R²: {avg_r2:.3f}")

                except Exception as e:
                    logger.error(f"Error training {model_name}: {e}")
                    model_scores[model_name] = {'error': str(e)}

            self.model_metrics = model_scores
            self.is_trained = True
            self.target_columns = available_targets

            # Save models
            await self.save_models()

            logger.info("✅ Air quality prediction model training completed")

            return {
                'status': 'success',
                'model_metrics': model_scores,
                'training_samples': len(X_train),
                'test_samples': len(X_test),
                'features_used': len(self.feature_columns),
                'targets_predicted': available_targets
            }

        except Exception as e:
            logger.error(f"Model training error: {e}")
            return {'status': 'error', 'message': str(e)}

    def _ensemble_predict(self, X, use_scaled: bool = False) -> Optional[np.ndarray]:
        """Create ensemble prediction from multiple models"""
        try:
            predictions = []
            weights = []

            for model_name, model in self.models.items():
                if model_name in self.model_metrics and 'error' not in self.model_metrics[model_name]:
                    try:
                        if model
