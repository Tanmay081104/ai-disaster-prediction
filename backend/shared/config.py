"""
Shared configuration settings for the disaster prediction platform.
"""

import os
from typing import List, Optional
from pydantic import BaseSettings, validator


class Settings(BaseSettings):
    """Application settings."""
    
    # Database Configuration
    database_url: str = "postgresql://disaster_user:disaster_pass@localhost:5432/disaster_db"
    mongodb_url: str = "mongodb://disaster_user:disaster_pass@localhost:27017/"
    redis_url: str = "redis://localhost:6379"
    influxdb_url: str = "http://localhost:8086"
    influxdb_token: str = ""
    influxdb_org: str = "disaster-prediction"
    influxdb_bucket: str = "sensor-data"
    
    # Message Queue
    kafka_bootstrap_servers: str = "localhost:29092"
    kafka_topics: dict = {
        "satellite_images": "satellite-images",
        "iot_sensors": "iot-sensors", 
        "weather_data": "weather-data",
        "social_media": "social-media",
        "predictions": "predictions",
        "alerts": "alerts"
    }
    
    # API Keys
    openweather_api_key: Optional[str] = None
    nasa_api_key: Optional[str] = None
    usgs_api_key: Optional[str] = None
    
    # Social Media APIs
    twitter_bearer_token: Optional[str] = None
    twitter_api_key: Optional[str] = None
    twitter_api_secret: Optional[str] = None
    twitter_access_token: Optional[str] = None
    twitter_access_token_secret: Optional[str] = None
    
    # Notification Services
    twilio_account_sid: Optional[str] = None
    twilio_auth_token: Optional[str] = None
    twilio_phone_number: Optional[str] = None
    sendgrid_api_key: Optional[str] = None
    sendgrid_from_email: str = "alerts@disaster-prediction.com"
    
    # Cloud Services
    google_cloud_project_id: Optional[str] = None
    google_application_credentials: Optional[str] = None
    google_cloud_storage_bucket: Optional[str] = None
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: str = "us-west-2"
    aws_s3_bucket: Optional[str] = None
    
    # Security
    jwt_secret_key: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    
    # Application Settings
    debug: bool = True
    log_level: str = "info"
    max_workers: int = 4
    cache_ttl: int = 300
    
    # ML Model Settings
    model_update_interval: int = 3600
    batch_size: int = 32
    confidence_threshold: float = 0.8
    
    # Geospatial Settings
    default_map_center_lat: float = 39.8283
    default_map_center_lon: float = -98.5795
    default_map_zoom: int = 4
    
    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 60
    
    # Monitoring
    prometheus_port: int = 9090
    grafana_port: int = 3001
    
    class Config:
        env_file = ".env"
        case_sensitive = False


class DisasterTypes:
    """Disaster type constants."""
    WILDFIRE = "wildfire"
    FLOOD = "flood"
    EARTHQUAKE = "earthquake"
    HURRICANE = "hurricane"
    TORNADO = "tornado"
    DROUGHT = "drought"
    LANDSLIDE = "landslide"
    VOLCANIC_ERUPTION = "volcanic_eruption"
    TSUNAMI = "tsunami"
    
    ALL_TYPES = [
        WILDFIRE, FLOOD, EARTHQUAKE, HURRICANE, 
        TORNADO, DROUGHT, LANDSLIDE, VOLCANIC_ERUPTION, TSUNAMI
    ]


class AlertSeverity:
    """Alert severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    
    ALL_LEVELS = [LOW, MEDIUM, HIGH, CRITICAL]


class DataSources:
    """Data source identifiers."""
    SATELLITE = "satellite"
    IOT_SENSOR = "iot_sensor"
    WEATHER_API = "weather_api"
    SOCIAL_MEDIA = "social_media"
    SEISMIC = "seismic"
    NEWS = "news"
    
    ALL_SOURCES = [
        SATELLITE, IOT_SENSOR, WEATHER_API, 
        SOCIAL_MEDIA, SEISMIC, NEWS
    ]


class SupportedLanguages:
    """Supported languages for multilingual alerts."""
    ENGLISH = "en"
    SPANISH = "es"
    FRENCH = "fr"
    GERMAN = "de"
    CHINESE = "zh"
    JAPANESE = "ja"
    ARABIC = "ar"
    PORTUGUESE = "pt"
    RUSSIAN = "ru"
    HINDI = "hi"
    
    ALL_LANGUAGES = [
        ENGLISH, SPANISH, FRENCH, GERMAN, CHINESE,
        JAPANESE, ARABIC, PORTUGUESE, RUSSIAN, HINDI
    ]


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings


def get_kafka_config():
    """Get Kafka configuration."""
    return {
        'bootstrap_servers': settings.kafka_bootstrap_servers,
        'topics': settings.kafka_topics
    }


def get_database_config():
    """Get database configuration."""
    return {
        'postgresql': settings.database_url,
        'mongodb': settings.mongodb_url,
        'redis': settings.redis_url,
        'influxdb': {
            'url': settings.influxdb_url,
            'token': settings.influxdb_token,
            'org': settings.influxdb_org,
            'bucket': settings.influxdb_bucket
        }
    }
