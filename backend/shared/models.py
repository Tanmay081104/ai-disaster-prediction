"""
Shared data models for the disaster prediction platform.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from enum import Enum
from pydantic import BaseModel, validator
from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
import uuid

Base = declarative_base()


class DisasterType(str, Enum):
    WILDFIRE = "wildfire"
    FLOOD = "flood"
    EARTHQUAKE = "earthquake"
    HURRICANE = "hurricane"
    TORNADO = "tornado"
    DROUGHT = "drought"
    LANDSLIDE = "landslide"
    VOLCANIC_ERUPTION = "volcanic_eruption"
    TSUNAMI = "tsunami"


class AlertSeverityLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DataSourceType(str, Enum):
    SATELLITE = "satellite"
    IOT_SENSOR = "iot_sensor"
    WEATHER_API = "weather_api"
    SOCIAL_MEDIA = "social_media"
    SEISMIC = "seismic"
    NEWS = "news"


class GeographicCoordinate(BaseModel):
    """Geographic coordinate model."""
    latitude: float
    longitude: float
    
    @validator('latitude')
    def validate_latitude(cls, v):
        if not -90 <= v <= 90:
            raise ValueError('Latitude must be between -90 and 90')
        return v
    
    @validator('longitude')
    def validate_longitude(cls, v):
        if not -180 <= v <= 180:
            raise ValueError('Longitude must be between -180 and 180')
        return v


class BoundingBox(BaseModel):
    """Bounding box model for geographic areas."""
    north: float
    south: float
    east: float
    west: float
    
    @validator('north')
    def validate_north(cls, v):
        if not -90 <= v <= 90:
            raise ValueError('North must be between -90 and 90')
        return v
    
    @validator('south')
    def validate_south(cls, v):
        if not -90 <= v <= 90:
            raise ValueError('South must be between -90 and 90')
        return v


# Database Models (SQLAlchemy)
class DisasterEvent(Base):
    """Disaster event database model."""
    __tablename__ = "disaster_events"
    
    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    disaster_type = Column(String, index=True)
    severity = Column(String, index=True)
    location_lat = Column(Float)
    location_lon = Column(Float)
    affected_area = Column(JSON)  # Store bounding box as JSON
    confidence_score = Column(Float)
    prediction_time = Column(DateTime, default=datetime.utcnow)
    estimated_impact_time = Column(DateTime)
    data_sources = Column(JSON)  # List of data sources used
    metadata = Column(JSON)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AlertRecord(Base):
    """Alert record database model."""
    __tablename__ = "alert_records"
    
    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    event_id = Column(String, index=True)  # Foreign key to disaster event
    severity = Column(String, index=True)
    message = Column(Text)
    language = Column(String)
    target_area = Column(JSON)  # Geographic area for targeting
    notification_channels = Column(JSON)  # SMS, email, push, etc.
    recipients_count = Column(Integer)
    sent_at = Column(DateTime)
    delivery_status = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


# Pydantic Models (API)
class SatelliteImageData(BaseModel):
    """Satellite image data model."""
    image_id: str
    timestamp: datetime
    satellite_name: str
    coordinates: GeographicCoordinate
    bounding_box: BoundingBox
    resolution: float  # meters per pixel
    bands: List[str]  # spectral bands
    cloud_coverage: float
    image_url: str
    processed: bool = False
    metadata: Dict[str, Any] = {}


class IoTSensorData(BaseModel):
    """IoT sensor data model."""
    sensor_id: str
    sensor_type: str  # temperature, humidity, seismic, etc.
    timestamp: datetime
    coordinates: GeographicCoordinate
    value: Union[float, int, str]
    unit: str
    quality_score: float
    metadata: Dict[str, Any] = {}


class WeatherData(BaseModel):
    """Weather data model."""
    station_id: str
    timestamp: datetime
    coordinates: GeographicCoordinate
    temperature: float
    humidity: float
    pressure: float
    wind_speed: float
    wind_direction: float
    precipitation: float
    visibility: float
    conditions: str
    source: str = "openweather"


class SocialMediaPost(BaseModel):
    """Social media post model."""
    post_id: str
    platform: str  # twitter, facebook, etc.
    user_id: str
    timestamp: datetime
    text: str
    language: str
    coordinates: Optional[GeographicCoordinate] = None
    location_name: Optional[str] = None
    sentiment_score: Optional[float] = None
    relevance_score: Optional[float] = None
    disaster_keywords: List[str] = []
    media_urls: List[str] = []


class SeismicData(BaseModel):
    """Seismic data model."""
    event_id: str
    timestamp: datetime
    coordinates: GeographicCoordinate
    magnitude: float
    depth: float  # kilometers
    source: str = "usgs"
    location_description: str
    significance: int
    tsunami_alert: bool = False


class DisasterPrediction(BaseModel):
    """Disaster prediction model."""
    prediction_id: str
    disaster_type: DisasterType
    coordinates: GeographicCoordinate
    affected_area: BoundingBox
    confidence_score: float
    severity: AlertSeverityLevel
    estimated_impact_time: datetime
    estimated_duration: int  # hours
    data_sources: List[DataSourceType]
    risk_factors: Dict[str, float]
    recommended_actions: List[str]
    created_at: datetime = datetime.utcnow()
    updated_at: datetime = datetime.utcnow()


class AlertMessage(BaseModel):
    """Alert message model."""
    alert_id: str
    event_id: str
    severity: AlertSeverityLevel
    disaster_type: DisasterType
    title: str
    message: str
    language: str = "en"
    coordinates: GeographicCoordinate
    affected_area: BoundingBox
    evacuation_routes: List[Dict[str, Any]] = []
    emergency_contacts: List[Dict[str, str]] = []
    recommended_actions: List[str] = []
    expiration_time: datetime
    channels: List[str] = ["sms", "email", "push"]
    created_at: datetime = datetime.utcnow()


class RiskZone(BaseModel):
    """Risk zone model."""
    zone_id: str
    disaster_type: DisasterType
    coordinates: List[GeographicCoordinate]  # Polygon vertices
    risk_level: str  # low, medium, high, critical
    population_density: int
    vulnerability_score: float
    historical_events: int
    infrastructure_risk: float
    evacuation_capacity: int
    updated_at: datetime = datetime.utcnow()


class HistoricalEvent(BaseModel):
    """Historical disaster event model."""
    event_id: str
    disaster_type: DisasterType
    start_date: datetime
    end_date: Optional[datetime] = None
    coordinates: GeographicCoordinate
    affected_area: BoundingBox
    severity: AlertSeverityLevel
    casualties: Optional[int] = None
    economic_damage: Optional[float] = None  # USD
    affected_population: Optional[int] = None
    data_sources: List[str] = []
    description: Optional[str] = None
    lessons_learned: List[str] = []


class UserPreferences(BaseModel):
    """User preferences for alerts."""
    user_id: str
    phone_number: Optional[str] = None
    email: Optional[str] = None
    preferred_language: str = "en"
    location: Optional[GeographicCoordinate] = None
    alert_radius: float = 50.0  # kilometers
    disaster_types: List[DisasterType] = []
    minimum_severity: AlertSeverityLevel = AlertSeverityLevel.MEDIUM
    channels: List[str] = ["sms", "email"]
    quiet_hours: Optional[Dict[str, str]] = None  # {"start": "22:00", "end": "06:00"}
    created_at: datetime = datetime.utcnow()
    updated_at: datetime = datetime.utcnow()


class APIResponse(BaseModel):
    """Standard API response model."""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    errors: Optional[List[str]] = None
    timestamp: datetime = datetime.utcnow()


class WebSocketMessage(BaseModel):
    """WebSocket message model."""
    type: str  # prediction, alert, status_update, etc.
    event_id: Optional[str] = None
    data: Dict[str, Any]
    timestamp: datetime = datetime.utcnow()


class MLModelMetrics(BaseModel):
    """ML model performance metrics."""
    model_name: str
    model_version: str
    disaster_type: DisasterType
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    false_positive_rate: float
    training_date: datetime
    evaluation_date: datetime
    sample_size: int
    performance_trend: str  # improving, stable, degrading
