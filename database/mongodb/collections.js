/**
 * MongoDB Collections Setup for Smart City Analytics
 * This file contains collection schemas and indexes for MongoDB
 */

// Connect to MongoDB
use smart_city_raw;

// Traffic Raw Data Collection
db.createCollection("traffic_raw", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["timestamp", "location_id", "latitude", "longitude", "sensor_data"],
      properties: {
        timestamp: {~
          bsonType: "date",
          description: "must be a date and is required"
        },
        location_id: {
          bsonType: "string",
          minLength: 1,
          description: "must be a string and is required"
        },
        latitude: {
          bsonType: "double",
          minimum: -90,
          maximum: 90,
          description: "must be a number between -90 and 90"
        },
        longitude: {
          bsonType: "double",
          minimum: -180,
          maximum: 180,
          description: "must be a number between -180 and 180"
        },
        sensor_data: {
          bsonType: "object",
          required: ["vehicle_count", "avg_speed", "congestion_level"],
          properties: {
            vehicle_count: {
              bsonType: "int",
              minimum: 0,
              description: "must be a non-negative integer"
            },
            avg_speed: {
              bsonType: "double",
              minimum: 0,
              description: "must be a non-negative number"
            },
            congestion_level: {
              bsonType: "int",
              minimum: 0,
              maximum: 10,
              description: "must be an integer between 0 and 10"
            },
            lane_occupancy: {
              bsonType: "double",
              minimum: 0,
              maximum: 1
            },
            vehicle_types: {
              bsonType: "object"
            }
          }
        },
        raw_metadata: {
          bsonType: "object",
          properties: {
            sensor_id: { bsonType: "string" },
            sensor_status: { bsonType: "string" },
            data_quality: { bsonType: "string" },
            last_maintenance: { bsonType: "string" }
          }
        }
      }
    }
  }
});

// Air Quality Raw Data Collection
db.createCollection("air_quality_raw", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["timestamp", "location_id", "latitude", "longitude", "sensor_data"],
      properties: {
        timestamp: {
          bsonType: "date",
          description: "must be a date and is required"
        },
        location_id: {
          bsonType: "string",
          minLength: 1,
          description: "must be a string and is required"
        },
        latitude: {
          bsonType: "double",
          minimum: -90,
          maximum: 90
        },
        longitude: {
          bsonType: "double",
          minimum: -180,
          maximum: 180
        },
        sensor_data: {
          bsonType: "object",
          required: ["aqi", "pm25"],
          properties: {
            aqi: {
              bsonType: "int",
              minimum: 0,
              maximum: 500,
              description: "Air Quality Index between 0 and 500"
            },
            pm25: {
              bsonType: "double",
              minimum: 0,
              description: "PM2.5 concentration in μg/m³"
            },
            pm10: {
              bsonType: "double",
              minimum: 0
            },
            no2: {
              bsonType: "double",
              minimum: 0
            },
            o3: {
              bsonType: "double",
              minimum: 0
            },
            co: {
              bsonType: "double",
              minimum: 0
            },
            so2: {
              bsonType: "double",
              minimum: 0
            }
          }
        },
        raw_metadata: {
          bsonType: "object",
          properties: {
            sensor_id: { bsonType: "string" },
            sensor_status: { bsonType: "string" },
            calibration_status: { bsonType: "string" },
            data_quality: { bsonType: "string" },
            last_calibration: { bsonType: "string" }
          }
        }
      }
    }
  }
});

// Weather Raw Data Collection
db.createCollection("weather_raw", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["timestamp", "weather_data"],
      properties: {
        timestamp: {
          bsonType: "date",
          description: "must be a date and is required"
        },
        weather_data: {
          bsonType: "object",
          properties: {
            temperature: { bsonType: "double" },
            humidity: { bsonType: "int", minimum: 0, maximum: 100 },
            pressure: { bsonType: "double", minimum: 0 },
            wind_speed: { bsonType: "double", minimum: 0 },
            wind_direction: { bsonType: "int", minimum: 0, maximum: 359 },
            weather_condition: { bsonType: "string" },
            precipitation: { bsonType: "double", minimum: 0 },
            visibility: { bsonType: "double", minimum: 0 }
          }
        },
        source: {
          bsonType: "string",
          description: "Data source identifier"
        }
      }
    }
  }
});

// Event Logs Collection for system events and user actions
db.createCollection("event_logs", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["timestamp", "event_type", "event_data"],
      properties: {
        timestamp: { bsonType: "date" },
        event_type: {
          bsonType: "string",
          enum: ["user_action", "system_event", "api_call", "error", "alert"]
        },
        event_data: { bsonType: "object" },
        user_id: { bsonType: "string" },
        session_id: { bsonType: "string" },
        severity: {
          bsonType: "string",
          enum: ["info", "warning", "error", "critical"]
        }
      }
    }
  }
});

// Real-time Data Cache Collection
db.createCollection("realtime_cache", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["cache_key", "data", "created_at"],
      properties: {
        cache_key: { bsonType: "string" },
        data: { bsonType: "object" },
        created_at: { bsonType: "date" },
        expires_at: { bsonType: "date" },
        cache_type: { bsonType: "string" }
      }
    }
  }
});

// Create indexes for optimal performance

// Traffic Raw Data Indexes
db.traffic_raw.createIndex({ "timestamp": -1, "location_id": 1 });
db.traffic_raw.createIndex({ "location_id": 1, "timestamp": -1 });
db.traffic_raw.createIndex({ "timestamp": -1 });
db.traffic_raw.createIndex({ "sensor_data.congestion_level": -1 });
db.traffic_raw.createIndex({
  "timestamp": -1
}, {
  expireAfterSeconds: 2592000  // 30 days TTL
});

// Air Quality Raw Data Indexes
db.air_quality_raw.createIndex({ "timestamp": -1, "location_id": 1 });
db.air_quality_raw.createIndex({ "location_id": 1, "timestamp": -1 });
db.air_quality_raw.createIndex({ "timestamp": -1 });
db.air_quality_raw.createIndex({ "sensor_data.aqi": -1 });
db.air_quality_raw.createIndex({
  "timestamp": -1
}, {
  expireAfterSeconds: 2592000  // 30 days TTL
});

// Weather Raw Data Indexes
db.weather_raw.createIndex({ "timestamp": -1 });
db.weather_raw.createIndex({ "weather_data.temperature": 1 });
db.weather_raw.createIndex({
  "timestamp": -1
}, {
  expireAfterSeconds: 7776000  // 90 days TTL
});

// Event Logs Indexes
db.event_logs.createIndex({ "timestamp": -1 });
db.event_logs.createIndex({ "event_type": 1, "timestamp": -1 });
db.event_logs.createIndex({ "user_id": 1, "timestamp": -1 });
db.event_logs.createIndex({ "severity": 1, "timestamp": -1 });
db.event_logs.createIndex({
  "timestamp": -1
}, {
  expireAfterSeconds: 7776000  // 90 days TTL
});

// Real-time Cache Indexes
db.realtime_cache.createIndex({ "cache_key": 1 }, { unique: true });
db.realtime_cache.createIndex({ "expires_at": 1 }, { expireAfterSeconds: 0 });
db.realtime_cache.createIndex({ "cache_type": 1 });

// Geospatial indexes for location-based queries
db.traffic_raw.createIndex({ "location": "2dsphere" });
db.air_quality_raw.createIndex({ "location": "2dsphere" });

print("MongoDB collections and indexes created successfully!");
