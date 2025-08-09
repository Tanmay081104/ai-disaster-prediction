"""
Simplified API Gateway for demonstration purposes.
This version works without Kafka, databases, or complex ML dependencies.
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import uuid
import random

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# In-memory data storage for demo
predictions_db = []
alerts_db = []
connected_clients = []

# Mock data generator
def generate_mock_prediction():
    disaster_types = ['wildfire', 'flood', 'earthquake', 'hurricane', 'tornado']
    severities = ['low', 'medium', 'high', 'critical']
    
    # US coordinates for realistic locations
    locations = [
        {'lat': 34.0522, 'lon': -118.2437, 'name': 'Los Angeles'},
        {'lat': 40.7128, 'lon': -74.0060, 'name': 'New York'},
        {'lat': 37.7749, 'lon': -122.4194, 'name': 'San Francisco'},
        {'lat': 25.7617, 'lon': -80.1918, 'name': 'Miami'},
        {'lat': 41.8781, 'lon': -87.6298, 'name': 'Chicago'},
        {'lat': 29.7604, 'lon': -95.3698, 'name': 'Houston'},
        {'lat': 47.6062, 'lon': -122.3321, 'name': 'Seattle'},
    ]
    
    location = random.choice(locations)
    disaster_type = random.choice(disaster_types)
    severity = random.choice(severities)
    confidence = random.uniform(0.6, 0.95)
    
    prediction = {
        'prediction_id': str(uuid.uuid4()),
        'disaster_type': disaster_type,
        'coordinates': {
            'latitude': location['lat'] + random.uniform(-0.1, 0.1),
            'longitude': location['lon'] + random.uniform(-0.1, 0.1)
        },
        'affected_area': {
            'north': location['lat'] + 0.1,
            'south': location['lat'] - 0.1,
            'east': location['lon'] + 0.1,
            'west': location['lon'] - 0.1
        },
        'confidence_score': confidence,
        'severity': severity,
        'estimated_impact_time': (datetime.utcnow() + timedelta(hours=random.randint(1, 24))).isoformat(),
        'estimated_duration': random.randint(6, 48),
        'data_sources': random.sample(['satellite', 'iot_sensor', 'weather_api', 'social_media'], random.randint(1, 3)),
        'risk_factors': {'confidence': confidence, 'historical_frequency': random.uniform(0.1, 0.8)},
        'recommended_actions': get_recommended_actions(disaster_type),
        'created_at': datetime.utcnow().isoformat(),
        'updated_at': datetime.utcnow().isoformat(),
        'location_name': location['name']
    }
    
    return prediction

def get_recommended_actions(disaster_type: str) -> List[str]:
    """Get recommended actions for disaster type."""
    actions_map = {
        'wildfire': [
            'Evacuate immediately if in affected area',
            'Close all windows and doors',
            'Stay indoors and avoid smoke',
            'Have emergency supplies ready'
        ],
        'flood': [
            'Move to higher ground immediately',
            'Avoid walking or driving through flood waters',
            'Turn off utilities if safe to do so',
            'Have emergency supplies ready'
        ],
        'earthquake': [
            'Drop, cover, and hold on',
            'Stay away from windows and heavy objects',
            'If outdoors, move away from buildings',
            'Check for injuries and hazards after shaking stops'
        ],
        'hurricane': [
            'Evacuate if instructed by authorities',
            'Board up windows and secure outdoor items',
            'Stock up on emergency supplies',
            'Stay indoors during the storm'
        ],
        'tornado': [
            'Seek shelter in a basement or interior room',
            'Stay away from windows',
            'Protect yourself from debris',
            'Listen for weather updates'
        ]
    }
    
    return actions_map.get(disaster_type, ['Follow local emergency guidance'])

# Initialize FastAPI app
app = FastAPI(
    title="Disaster Prediction Platform API",
    description="AI-driven global disaster prediction and real-time response platform (Demo)",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize with some mock data
for _ in range(5):
    predictions_db.append(generate_mock_prediction())

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.utcnow()}

# Authentication endpoints (simplified)
@app.post("/auth/token")
async def login(username: str, password: str):
    """Authenticate user and return access token (demo)."""
    if username == "admin" and password == "admin":
        return {"access_token": "demo-token", "token_type": "bearer"}
    raise HTTPException(status_code=401, detail="Invalid credentials")

# Real-time predictions endpoint
@app.get("/api/v1/predictions")
async def get_predictions(
    disaster_type: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 100
):
    """Get current disaster predictions."""
    results = predictions_db.copy()
    
    if disaster_type:
        results = [p for p in results if p['disaster_type'] == disaster_type]
    
    if severity:
        results = [p for p in results if p['severity'] == severity]
    
    return results[:limit]

# Risk zones endpoint
@app.get("/api/v1/risk-zones")
async def get_risk_zones():
    """Get risk zones."""
    # Mock risk zones
    risk_zones = [
        {
            'zone_id': 'rz1',
            'disaster_type': 'wildfire',
            'coordinates': [[[-118.3, 34.1], [-118.2, 34.1], [-118.2, 34.0], [-118.3, 34.0], [-118.3, 34.1]]],
            'risk_level': 'high',
            'population_density': 50000,
            'vulnerability_score': 0.8,
            'historical_events': 5,
            'infrastructure_risk': 0.7,
            'evacuation_capacity': 80000
        },
        {
            'zone_id': 'rz2',
            'disaster_type': 'earthquake',
            'coordinates': [[[-122.5, 37.8], [-122.4, 37.8], [-122.4, 37.7], [-122.5, 37.7], [-122.5, 37.8]]],
            'risk_level': 'critical',
            'population_density': 75000,
            'vulnerability_score': 0.9,
            'historical_events': 8,
            'infrastructure_risk': 0.85,
            'evacuation_capacity': 60000
        }
    ]
    return risk_zones

# Active alerts endpoint
@app.get("/api/v1/alerts/active")
async def get_active_alerts():
    """Get active alerts."""
    return alerts_db

# WebSocket endpoint for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates."""
    await websocket.accept()
    connected_clients.append(websocket)
    
    try:
        # Send initial data
        await websocket.send_text(json.dumps({
            'type': 'connection_established',
            'data': {'message': 'Connected to disaster prediction platform'}
        }))
        
        while True:
            # Wait for messages from client
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
                message = json.loads(data)
                
                if message.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
                    
            except asyncio.TimeoutError:
                # No message received, continue
                pass
            except Exception as e:
                logger.error(f"Error handling WebSocket message: {e}")
                break
                
    except WebSocketDisconnect:
        connected_clients.remove(websocket)
        logger.info(f"WebSocket disconnected. Active connections: {len(connected_clients)}")

# Background task to broadcast updates
async def broadcast_updates():
    """Background task to broadcast real-time updates."""
    while True:
        try:
            await asyncio.sleep(30)  # Broadcast every 30 seconds
            
            if connected_clients:
                # Generate new prediction occasionally
                if random.random() < 0.3:  # 30% chance
                    new_prediction = generate_mock_prediction()
                    predictions_db.insert(0, new_prediction)
                    
                    # Keep only latest 20 predictions
                    if len(predictions_db) > 20:
                        predictions_db.pop()
                    
                    # Broadcast to all connected clients
                    message = {
                        'type': 'prediction_update',
                        'data': {
                            'id': new_prediction['prediction_id'],
                            'disaster_type': new_prediction['disaster_type'],
                            'severity': new_prediction['severity'],
                            'location': new_prediction['coordinates'],
                            'confidence': new_prediction['confidence_score'],
                            'timestamp': new_prediction['created_at']
                        }
                    }
                    
                    disconnected_clients = []
                    for client in connected_clients:
                        try:
                            await client.send_text(json.dumps(message))
                        except Exception as e:
                            logger.error(f"Error sending to client: {e}")
                            disconnected_clients.append(client)
                    
                    # Remove disconnected clients
                    for client in disconnected_clients:
                        connected_clients.remove(client)
                        
        except Exception as e:
            logger.error(f"Error in broadcast_updates: {e}")
            await asyncio.sleep(5)

# Start background task
@app.on_event("startup")
async def startup_event():
    """Start background tasks."""
    asyncio.create_task(broadcast_updates())
    logger.info("Simplified API Gateway started successfully")

# Simple HTML page for testing
@app.get("/", response_class=HTMLResponse)
async def get_root():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Disaster Prediction Platform - API Gateway</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background-color: #1a1a1a; color: white; }
            .container { max-width: 800px; margin: 0 auto; }
            .status { background-color: #2a2a2a; padding: 20px; border-radius: 8px; margin: 20px 0; }
            .api-links { background-color: #2a2a2a; padding: 20px; border-radius: 8px; }
            .api-links a { color: #ff6b35; text-decoration: none; display: block; margin: 5px 0; }
            .api-links a:hover { text-decoration: underline; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🌍 Disaster Prediction Platform</h1>
            <div class="status">
                <h2>✅ API Gateway Status: Online</h2>
                <p><strong>Version:</strong> 1.0.0 (Demo)</p>
                <p><strong>Mode:</strong> Simplified Demo Mode</p>
                <p><strong>Active WebSocket Connections:</strong> <span id="connections">0</span></p>
            </div>
            
            <div class="api-links">
                <h3>📡 Available API Endpoints:</h3>
                <a href="/health">🏥 Health Check</a>
                <a href="/api/v1/predictions">🔮 Current Predictions</a>
                <a href="/api/v1/risk-zones">⚠️ Risk Zones</a>
                <a href="/api/v1/alerts/active">🚨 Active Alerts</a>
                <a href="/docs">📚 API Documentation (Swagger)</a>
            </div>
            
            <div class="status">
                <h3>🚀 Frontend Access:</h3>
                <p>React Dashboard: <a href="http://localhost:3000" target="_blank">http://localhost:3000</a></p>
                <p>Default Login: <strong>admin</strong> / <strong>admin</strong></p>
            </div>
        </div>
        
        <script>
            // Update connection count via WebSocket
            const ws = new WebSocket('ws://localhost:8000/ws');
            ws.onopen = function() {
                document.getElementById('connections').textContent = '1+';
            };
            ws.onclose = function() {
                document.getElementById('connections').textContent = '0';
            };
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    logger.info("Starting Simplified API Gateway...")
    uvicorn.run(
        "simple_main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
