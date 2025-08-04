-- Smart City Analytics PostgreSQL Schema
-- This file contains the complete database schema for the application

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "postgis" CASCADE;

-- Create schema
CREATE SCHEMA IF NOT EXISTS smart_city;
SET search_path TO smart_city, public;

-- Weather logs table with full meteorological data
CREATE TABLE IF NOT EXISTS weather_logs (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    latitude DECIMAL(10, 8) NOT NULL CHECK (latitude >= -90 AND latitude <= 90),
    longitude DECIMAL(11, 8) NOT NULL CHECK (longitude >= -180 AND longitude <= 180),
    temperature DECIMAL(5, 2) CHECK (temperature >= -50 AND temperature <= 60),
    feels_like DECIMAL(5, 2),
    humidity INTEGER CHECK (humidity >= 0 AND humidity <= 100),
    pressure DECIMAL(7, 2) CHECK (pressure > 0),
    wind_speed DECIMAL(5, 2) CHECK (wind_speed >= 0),
    wind_direction INTEGER CHECK (wind_direction >= 0 AND wind_direction <= 359),
    wind_gust DECIMAL(5, 2),
    weather_condition VARCHAR(100),
    weather_description TEXT,
    precipitation DECIMAL(5, 2) DEFAULT 0.0 CHECK (precipitation >= 0),
    precipitation_type VARCHAR(20), -- rain, snow, sleet, etc.
    visibility DECIMAL(5, 2) CHECK (visibility >= 0),
    uv_index DECIMAL(3, 1) CHECK (uv_index >= 0),
    cloud_cover INTEGER CHECK (cloud_cover >= 0 AND cloud_cover <= 100),
    sunrise TIMESTAMP WITH TIME ZONE,
    sunset TIMESTAMP WITH TIME ZONE,
    data_source VARCHAR(50) DEFAULT 'api',
    data_quality_score DECIMAL(3, 2) DEFAULT 1.0 CHECK (data_quality_score >= 0 AND data_quality_score <= 1),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Traffic data with comprehensive metrics
CREATE TABLE IF NOT EXISTS traffic_hourly (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL CHECK (latitude >= -90 AND latitude <= 90),
    longitude DECIMAL(11, 8) NOT NULL CHECK (longitude >= -180 AND longitude <= 180),
    location_id VARCHAR(50) NOT NULL,
    location_name VARCHAR(200),
    road_type VARCHAR(50), -- highway, arterial, local, etc.
    direction VARCHAR(20), -- northbound, southbound, etc.
    vehicle_count INTEGER NOT NULL DEFAULT 0 CHECK (vehicle_count >= 0),
    avg_speed DECIMAL(5, 2) NOT NULL DEFAULT 0 CHECK (avg_speed >= 0),
    max_speed DECIMAL(5, 2) CHECK (max_speed >= 0),
    min_speed DECIMAL(5, 2) CHECK (min_speed >= 0),
    speed_limit DECIMAL(5, 2) CHECK (speed_limit > 0),
    congestion_level INTEGER NOT NULL DEFAULT 0 CHECK (congestion_level >= 0 AND congestion_level <= 10),
    lane_occupancy DECIMAL(3, 2) CHECK (lane_occupancy >= 0 AND lane_occupancy <= 1),
    number_of_lanes INTEGER CHECK (number_of_lanes > 0),
    vehicle_types JSONB, -- breakdown by vehicle type
    incidents INTEGER DEFAULT 0 CHECK (incidents >= 0),
    construction_active BOOLEAN DEFAULT FALSE,
    weather_impact VARCHAR(50),
    data_source VARCHAR(50) DEFAULT 'sensor',
    data_quality_score DECIMAL(3, 2) DEFAULT 1.0 CHECK (data_quality_score >= 0 AND data_quality_score <= 1),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(location_id, timestamp)
);

-- Comprehensive air quality monitoring
CREATE TABLE IF NOT EXISTS air_quality_hourly (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL CHECK (latitude >= -90 AND latitude <= 90),
    longitude DECIMAL(11, 8) NOT NULL CHECK (longitude >= -180 AND longitude <= 180),
    location_id VARCHAR(50) NOT NULL,
    location_name VARCHAR(200),
    station_type VARCHAR(50), -- urban, suburban, industrial, etc.
    aqi INTEGER NOT NULL DEFAULT 0 CHECK (aqi >= 0 AND aqi <= 500),
    aqi_category VARCHAR(50), -- Good, Moderate, etc.
    dominant_pollutant VARCHAR(20),
    pm25 DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (pm25 >= 0),
    pm10 DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (pm10 >= 0),
    no2 DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (no2 >= 0),
    so2 DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (so2 >= 0),
    o3 DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (o3 >= 0),
    co DECIMAL(8, 3) NOT NULL DEFAULT 0 CHECK (co >= 0),
    nh3 DECIMAL(8, 3) DEFAULT 0 CHECK (nh3 >= 0),
    pb DECIMAL(8, 3) DEFAULT 0 CHECK (pb >= 0),
    benzene DECIMAL(8, 3) DEFAULT 0 CHECK (benzene >= 0),
    toluene DECIMAL(8, 3) DEFAULT 0 CHECK (toluene >= 0),
    temperature DECIMAL(5, 2), -- Temperature at monitoring station
    humidity INTEGER CHECK (humidity >= 0 AND humidity <= 100),
    wind_speed DECIMAL(5, 2) CHECK (wind_speed >= 0),
    wind_direction INTEGER CHECK (wind_direction >= 0 AND wind_direction <= 359),
    pressure DECIMAL(7, 2) CHECK (pressure > 0),
    data_source VARCHAR(50) DEFAULT 'sensor',
    calibration_date TIMESTAMP WITH TIME ZONE,
    data_quality_score DECIMAL(3, 2) DEFAULT 1.0 CHECK (data_quality_score >= 0 AND data_quality_score <= 1),
    health_advisory TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(location_id, timestamp)
);

-- ML model predictions with metadata
CREATE TABLE IF NOT EXISTS ml_predictions (
    id SERIAL PRIMARY KEY,
    model_type VARCHAR(50) NOT NULL,
    model_version VARCHAR(20),
    location_id VARCHAR(50) NOT NULL,
    prediction_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    forecast_horizon_hours INTEGER NOT NULL CHECK (forecast_horizon_hours > 0),
    predicted_values JSONB NOT NULL,
    confidence_score DECIMAL(5, 4) CHECK (confidence_score >= 0 AND confidence_score <= 1),
    prediction_accuracy DECIMAL(5, 4) CHECK (prediction_accuracy >= 0 AND prediction_accuracy <= 1),
    input_features JSONB,
    model_parameters JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP WITH TIME ZONE,
    INDEX(model_type, location_id, prediction_timestamp DESC)
);

-- Enhanced anomaly detection with detailed tracking
CREATE TABLE IF NOT EXISTS anomalies (
    id SERIAL PRIMARY KEY,
    anomaly_uuid UUID DEFAULT uuid_generate_v4(),
    location_id VARCHAR(50) NOT NULL,
    location_name VARCHAR(200),
    anomaly_type VARCHAR(100) NOT NULL,
    category VARCHAR(50), -- traffic, air_quality, weather, system
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    anomaly_score DECIMAL(8, 4) NOT NULL CHECK (anomaly_score >= 0),
    threshold_value DECIMAL(8, 4),
    detected_value DECIMAL(8, 4),
    affected_metrics JSONB,
    detection_method VARCHAR(50), -- isolation_forest, statistical, etc.
    model_confidence DECIMAL(5, 4) CHECK (model_confidence >= 0 AND model_confidence <= 1),
    details JSONB,
    context_data JSONB,
    impact_assessment TEXT,
    root_cause_analysis TEXT,
    detected_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    acknowledged_at TIMESTAMP WITH TIME ZONE,
    resolved_at TIMESTAMP WITH TIME ZONE,
    false_positive_flag BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'investigating', 'resolved', 'false_positive', 'ignored')),
    assigned_to VARCHAR(100),
    resolution_notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- User sessions and preferences with detailed tracking
CREATE TABLE IF NOT EXISTS user_sessions (
    id SERIAL PRIMARY KEY,
    session_uuid UUID DEFAULT uuid_generate_v4(),
    session_id VARCHAR(100) UNIQUE NOT NULL,
    user_id VARCHAR(100),
    ip_address INET,
    user_agent TEXT,
    browser_info JSONB,
    location_info JSONB, -- Approximate location based on IP
    user_preferences JSONB,
    dashboard_config JSONB,
    subscription_types TEXT[], -- Array of subscription types
    access_permissions TEXT[],
    last_activity TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    activity_count INTEGER DEFAULT 1,
    total_time_spent INTEGER DEFAULT 0, -- in seconds
    pages_visited TEXT[],
    features_used TEXT[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP WITH TIME ZONE
);

-- System monitoring and performance metrics
CREATE TABLE IF NOT EXISTS system_metrics (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    metric_type VARCHAR(50) NOT NULL, -- cpu, memory, disk, network, api, database
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(15, 4) NOT NULL,
    unit VARCHAR(20), -- percent, bytes, requests, ms, etc.
    instance_id VARCHAR(100), -- server instance identifier
    component VARCHAR(50), -- api, database, ml_service, etc.
    tags JSONB, -- Additional metadata
    threshold_warning DECIMAL(15, 4),
    threshold_critical DECIMAL(15, 4),
    status VARCHAR(20) DEFAULT 'normal' CHECK (status IN ('normal', 'warning', 'critical')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Data quality monitoring
CREATE TABLE IF NOT EXISTS data_quality_logs (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    data_source VARCHAR(50) NOT NULL,
    data_type VARCHAR(50) NOT NULL, -- traffic, air_quality, weather
    location_id VARCHAR(50),
    quality_score DECIMAL(3, 2) NOT NULL CHECK (quality_score >= 0 AND quality_score <= 1),
    completeness_score DECIMAL(3, 2) CHECK (completeness_score >= 0 AND completeness_score <= 1),
    accuracy_score DECIMAL(3, 2) CHECK (accuracy_score >= 0 AND accuracy_score <= 1),
    timeliness_score DECIMAL(3, 2) CHECK (timeliness_score >= 0 AND timeliness_score <= 1),
    consistency_score DECIMAL(3, 2) CHECK (consistency_score >= 0 AND consistency_score <= 1),
    issues_detected JSONB,
    corrective_actions JSONB,
    data_volume INTEGER, -- Number of records processed
    processing_time_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Alerts and notifications
CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    alert_uuid UUID DEFAULT uuid_generate_v4(),
    alert_type VARCHAR(50) NOT NULL, -- anomaly, threshold, system, data_quality
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('info', 'warning', 'error', 'critical')),
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    category VARCHAR(50), -- traffic, air_quality, weather, system
    location_id VARCHAR(50),
    location_name VARCHAR(200),
    affected_area JSONB, -- Geographic area affected
    related_anomaly_id INTEGER REFERENCES anomalies(id),
    trigger_conditions JSONB,
    current_values JSONB,
    threshold_values JSONB,
    recommendations JSONB,
    escalation_level INTEGER DEFAULT 1 CHECK (escalation_level >= 1 AND escalation_level <= 5),
    auto_resolve BOOLEAN DEFAULT FALSE,
    sent_notifications JSONB, -- Track where notifications were sent
    acknowledged_by VARCHAR(100),
    acknowledged_at TIMESTAMP WITH TIME ZONE,
    resolved_by VARCHAR(100),
    resolved_at TIMESTAMP WITH TIME ZONE,
    resolution_notes TEXT,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'acknowledged', 'resolved', 'suppressed')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP WITH TIME ZONE
);

-- API usage tracking and analytics
CREATE TABLE IF NOT EXISTS api_usage_logs (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    request_id UUID DEFAULT uuid_generate_v4(),
    endpoint VARCHAR(200) NOT NULL,
    method VARCHAR(10) NOT NULL,
    status_code INTEGER NOT NULL,
    response_time_ms INTEGER,
    request_size_bytes INTEGER,
    response_size_bytes INTEGER,
    user_id VARCHAR(100),
    api_key_id VARCHAR(100),
    ip_address INET,
    user_agent TEXT,
    query_parameters JSONB,
    request_headers JSONB,
    error_message TEXT,
    rate_limited BOOLEAN DEFAULT FALSE,
    cache_hit BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Performance-optimized indexes
-- Weather logs indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_weather_timestamp ON weather_logs(timestamp DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_weather_location ON weather_logs(latitude, longitude);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_weather_condition ON weather_logs(weather_condition) WHERE weather_condition IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_weather_quality ON weather_logs(data_quality_score) WHERE data_quality_score < 0.8;

-- Traffic data indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_traffic_timestamp_location ON traffic_hourly(timestamp DESC, location_id);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_traffic_congestion ON traffic_hourly(congestion_level DESC) WHERE congestion_level > 7;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_traffic_speed ON traffic_hourly(avg_speed) WHERE avg_speed < 20;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_traffic_location_current ON traffic_hourly(location_id, timestamp DESC) WHERE timestamp > NOW() - INTERVAL '24 hours';
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_traffic_road_type ON traffic_hourly(road_type, timestamp DESC) WHERE road_type IS NOT NULL;

-- Air quality indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_air_quality_timestamp_location ON air_quality_hourly(timestamp DESC, location_id);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_air_quality_aqi ON air_quality_hourly(aqi DESC) WHERE aqi > 100;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_air_quality_pm25 ON air_quality_hourly(pm25 DESC) WHERE pm25 > 35;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_air_quality_current ON air_quality_hourly(location_id, timestamp DESC) WHERE timestamp > NOW() - INTERVAL '24 hours';
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_air_quality_category ON air_quality_hourly(aqi_category, timestamp DESC) WHERE aqi_category IS NOT NULL;

-- ML predictions indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_predictions_model_location_time ON ml_predictions(model_type, location_id, prediction_timestamp DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_predictions_confidence ON ml_predictions(confidence_score DESC) WHERE confidence_score > 0.8;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_predictions_active ON ml_predictions(expires_at) WHERE expires_at > NOW();

-- Anomalies indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_anomalies_status_detected ON anomalies(status, detected_at DESC) WHERE status = 'active';
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_anomalies_location_severity ON anomalies(location_id, severity, detected_at DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_anomalies_category_time ON anomalies(category, detected_at DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_anomalies_uuid ON anomalies(anomaly_uuid);

-- System metrics indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_system_metrics_type_time ON system_metrics(metric_type, timestamp DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_system_metrics_status ON system_metrics(status, timestamp DESC) WHERE status != 'normal';

-- User sessions indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sessions_activity ON user_sessions(last_activity DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sessions_uuid ON user_sessions(session_uuid);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sessions_user ON user_sessions(user_id, created_at DESC) WHERE user_id IS NOT NULL;

-- Alerts indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_alerts_status_severity ON alerts(status, severity, created_at DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_alerts_uuid ON alerts(alert_uuid);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_alerts_category_time ON alerts(category, created_at DESC);

-- API usage indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_api_usage_timestamp ON api_usage_logs(timestamp DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_api_usage_endpoint ON api_usage_logs(endpoint, timestamp DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_api_usage_user ON api_usage_logs(user_id, timestamp DESC) WHERE user_id IS NOT NULL;

-- Useful views for common queries
CREATE OR REPLACE VIEW current_city_overview AS
SELECT
    'traffic' as metric_type,
    AVG(congestion_level) as avg_value,
    MAX(congestion_level) as max_value,
    COUNT(*) as location_count,
    MAX(timestamp) as last_updated
FROM traffic_hourly
WHERE timestamp > NOW() - INTERVAL '1 hour'
UNION ALL
SELECT
    'air_quality' as metric_type,
    AVG(aqi) as avg_value,
    MAX(aqi) as max_value,
    COUNT(*) as location_count,
    MAX(timestamp) as last_updated
FROM air_quality_hourly
WHERE timestamp > NOW() - INTERVAL '1 hour';

CREATE OR REPLACE VIEW active_alerts_summary AS
SELECT
    severity,
    category,
    COUNT(*) as alert_count,
    MAX(created_at) as latest_alert
FROM alerts
WHERE status = 'active'
AND created_at > NOW() - INTERVAL '24 hours'
GROUP BY severity, category
ORDER BY
    CASE severity
        WHEN 'critical' THEN 1
        WHEN 'error' THEN 2
        WHEN 'warning' THEN 3
        ELSE 4
    END,
    alert_count DESC;

CREATE OR REPLACE VIEW system_health_summary AS
SELECT
    component,
    AVG(CASE WHEN status = 'normal' THEN 100 ELSE 0 END) as health_percentage,
    COUNT(*) as total_metrics,
    MAX(timestamp) as last_update
FROM system_metrics
WHERE timestamp > NOW() - INTERVAL '1 hour'
GROUP BY component;

-- Functions for data cleanup and maintenance
CREATE OR REPLACE FUNCTION cleanup_old_data() RETURNS void AS $$
BEGIN
    -- Clean up old weather data (older than 1 year)
    DELETE FROM weather_logs WHERE created_at < NOW() - INTERVAL '1 year';

    -- Clean up old traffic data (older than 6 months)
    DELETE FROM traffic_hourly WHERE created_at < NOW() - INTERVAL '6 months';

    -- Clean up old air quality data (older than 1 year)
    DELETE FROM air_quality_hourly WHERE created_at < NOW() - INTERVAL '1 year';

    -- Clean up old predictions (older than 1 month)
    DELETE FROM ml_predictions WHERE created_at < NOW() - INTERVAL '1 month';

    -- Clean up resolved anomalies (older than 3 months)
    DELETE FROM anomalies WHERE status = 'resolved' AND resolved_at < NOW() - INTERVAL '3 months';

    -- Clean up old system metrics (older than 3 months)
    DELETE FROM system_metrics WHERE created_at < NOW() - INTERVAL '3 months';

    -- Clean up expired sessions
    DELETE FROM user_sessions WHERE expires_at < NOW() OR last_activity < NOW() - INTERVAL '30 days';

    -- Clean up old API logs (older than 3 months)
    DELETE FROM api_usage_logs WHERE created_at < NOW() - INTERVAL '3 months';

    -- Update statistics
    ANALYZE;
END;
$$ LANGUAGE plpgsql;

-- Trigger to update updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column() RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply triggers to tables with updated_at columns
CREATE TRIGGER update_weather_logs_updated_at BEFORE UPDATE ON weather_logs FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_traffic_hourly_updated_at BEFORE UPDATE ON traffic_hourly FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_air_quality_hourly_updated_at BEFORE UPDATE ON air_quality_hourly FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_anomalies_updated_at BEFORE UPDATE ON anomalies FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_alerts_updated_at BEFORE UPDATE ON alerts FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Grant permissions (adjust as needed for your environment)
GRANT USAGE ON SCHEMA smart_city TO smart_city_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA smart_city TO smart_city_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA smart_city TO smart_city_user;

-- Comments for documentation
COMMENT ON TABLE weather_logs IS 'Comprehensive weather data from various sources including APIs and sensors';
COMMENT ON TABLE traffic_hourly IS 'Traffic flow data aggregated hourly with detailed metrics and categorization';
COMMENT ON TABLE air_quality_hourly IS 'Air quality measurements including AQI and various pollutant concentrations';
COMMENT ON TABLE ml_predictions IS 'Machine learning model predictions with confidence scores and metadata';
COMMENT ON TABLE anomalies IS 'Detected anomalies with detailed classification and tracking information';
COMMENT ON TABLE system_metrics IS 'System performance and health monitoring metrics';
COMMENT ON TABLE alerts IS 'Alert management system for notifications and escalation';
