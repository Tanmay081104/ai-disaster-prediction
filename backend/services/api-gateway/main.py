"""
API Gateway for the Disaster Prediction Platform.
Main entry point for all external API requests and WebSocket connections.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

# Import shared modules
import sys
sys.path.append('/app/shared')
from config import get_settings, get_kafka_config, get_database_config
from models import (
    APIResponse, DisasterPrediction, AlertMessage, RiskZone,
    HistoricalEvent, UserPreferences, WebSocketMessage, DisasterType,
    AlertSeverityLevel, GeographicCoordinate, BoundingBox
)

# Import local modules
from database import get_db, init_database
from auth import verify_token, create_access_token
from kafka_client import KafkaClient
from websocket_manager import ConnectionManager
from rate_limiter import RateLimiter


# Prometheus metrics
request_counter = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint'])
request_duration = Histogram('http_request_duration_seconds', 'HTTP request duration')
websocket_connections = Counter('websocket_connections_total', 'Total WebSocket connections')


# Initialize settings
settings = get_settings()
security = HTTPBearer()
rate_limiter = RateLimiter()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    await init_database()
    await kafka_client.start()
    logger.info("API Gateway started successfully")
    yield
    # Shutdown
    await kafka_client.stop()
    logger.info("API Gateway shut down")


# Initialize FastAPI app
app = FastAPI(
    title="Disaster Prediction Platform API",
    description="AI-driven global disaster prediction and real-time response platform",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
kafka_client = KafkaClient()
connection_manager = ConnectionManager()
logger = logging.getLogger(__name__)


# Dependency for authentication
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify JWT token and return user info."""
    token = credentials.credentials
    payload = verify_token(token)
    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    return payload


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.utcnow()}


# Metrics endpoint
@app.get("/metrics")
async def get_metrics():
    """Prometheus metrics endpoint."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


# Authentication endpoints
@app.post("/auth/token")
async def login(username: str, password: str):
    """Authenticate user and return access token."""
    # In production, verify credentials against database
    if username == "admin" and password == "admin":  # Demo credentials
        token = create_access_token(data={"sub": username})
        return {"access_token": token, "token_type": "bearer"}
    raise HTTPException(status_code=401, detail="Invalid credentials")


# Real-time predictions endpoint
@app.get("/api/v1/predictions", response_model=List[DisasterPrediction])
async def get_predictions(
    disaster_type: Optional[DisasterType] = None,
    severity: Optional[AlertSeverityLevel] = None,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get current disaster predictions."""
    request_counter.labels(method="GET", endpoint="/predictions").inc()
    
    # In production, query from database
    predictions = []  # Placeholder
    
    return predictions


# Historical events endpoint
@app.get("/api/v1/events/historical", response_model=List[HistoricalEvent])
async def get_historical_events(
    disaster_type: Optional[DisasterType] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    bbox: Optional[str] = None,  # "north,south,east,west"
    limit: int = 1000,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get historical disaster events."""
    request_counter.labels(method="GET", endpoint="/events/historical").inc()
    
    # Parse bounding box if provided
    bounding_box = None
    if bbox:
        try:
            coords = list(map(float, bbox.split(',')))
            if len(coords) == 4:
                bounding_box = BoundingBox(
                    north=coords[0], south=coords[1],
                    east=coords[2], west=coords[3]
                )
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid bounding box format")
    
    # Query historical events (placeholder)
    events = []
    
    return events


# Risk zones endpoint
@app.get("/api/v1/risk-zones", response_model=List[RiskZone])
async def get_risk_zones(
    disaster_type: Optional[DisasterType] = None,
    risk_level: Optional[str] = None,
    bbox: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get risk zones."""
    request_counter.labels(method="GET", endpoint="/risk-zones").inc()
    
    # Query risk zones (placeholder)
    zones = []
    
    return zones


# User preferences endpoints
@app.post("/api/v1/users/preferences", response_model=APIResponse)
async def create_user_preferences(
    preferences: UserPreferences,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Create or update user alert preferences."""
    request_counter.labels(method="POST", endpoint="/users/preferences").inc()
    
    # Save preferences to database (placeholder)
    
    return APIResponse(
        success=True,
        message="Preferences saved successfully",
        data={"user_id": preferences.user_id}
    )


@app.get("/api/v1/users/preferences", response_model=UserPreferences)
async def get_user_preferences(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get user alert preferences."""
    request_counter.labels(method="GET", endpoint="/users/preferences").inc()
    
    # Query preferences from database (placeholder)
    preferences = UserPreferences(user_id=user_id)
    
    return preferences


# Alert endpoints
@app.get("/api/v1/alerts/active", response_model=List[AlertMessage])
async def get_active_alerts(
    severity: Optional[AlertSeverityLevel] = None,
    disaster_type: Optional[DisasterType] = None,
    bbox: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get active alerts."""
    request_counter.labels(method="GET", endpoint="/alerts/active").inc()
    
    # Query active alerts (placeholder)
    alerts = []
    
    return alerts


# Data ingestion webhook
@app.post("/api/v1/webhook/satellite")
async def satellite_webhook(
    data: Dict[str, Any],
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_user)
):
    """Webhook for satellite image data."""
    request_counter.labels(method="POST", endpoint="/webhook/satellite").inc()
    
    # Send to Kafka for processing
    background_tasks.add_task(
        kafka_client.send_message,
        "satellite-images",
        data
    )
    
    return APIResponse(
        success=True,
        message="Satellite data received and queued for processing"
    )


@app.post("/api/v1/webhook/iot")
async def iot_webhook(
    data: Dict[str, Any],
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_user)
):
    """Webhook for IoT sensor data."""
    request_counter.labels(method="POST", endpoint="/webhook/iot").inc()
    
    # Send to Kafka for processing
    background_tasks.add_task(
        kafka_client.send_message,
        "iot-sensors",
        data
    )
    
    return APIResponse(
        success=True,
        message="IoT data received and queued for processing"
    )


# WebSocket endpoint for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates."""
    await connection_manager.connect(websocket)
    websocket_connections.inc()
    
    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle different message types
            if message.get("type") == "subscribe":
                # Subscribe to specific disaster types or regions
                await connection_manager.subscribe(websocket, message.get("filters", {}))
            
            elif message.get("type") == "ping":
                # Respond to ping for connection health check
                await websocket.send_text(json.dumps({"type": "pong"}))
                
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)


# Background task to broadcast updates
async def broadcast_updates():
    """Background task to broadcast real-time updates."""
    while True:
        try:
            # Get latest predictions/alerts from Kafka or database
            # This is a placeholder - implement actual message consumption
            
            # Example broadcast
            message = WebSocketMessage(
                type="prediction_update",
                data={
                    "disaster_type": "wildfire",
                    "severity": "high",
                    "location": {"latitude": 34.05, "longitude": -118.25},
                    "confidence": 0.85
                }
            )
            
            await connection_manager.broadcast(message.dict())
            await asyncio.sleep(30)  # Broadcast every 30 seconds
            
        except Exception as e:
            logger.error(f"Error in broadcast_updates: {e}")
            await asyncio.sleep(10)


# Start background task
@app.on_event("startup")
async def startup_event():
    """Start background tasks."""
    asyncio.create_task(broadcast_updates())


# Rate limiting middleware
@app.middleware("http")
async def rate_limit_middleware(request, call_next):
    """Rate limiting middleware."""
    client_ip = request.client.host
    
    if not await rate_limiter.allow_request(client_ip):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please try again later."
        )
    
    response = await call_next(request)
    return response


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level
    )
