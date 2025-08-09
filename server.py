#!/usr/bin/env python3
"""
Simple API Server for Disaster Prediction Platform Demo
"""

import asyncio
import json
import logging
import random
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

try:
    from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import HTMLResponse
    from fastapi.staticfiles import StaticFiles
    import uvicorn
except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "fastapi", "uvicorn[standard]"])
    from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import HTMLResponse
    import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Global data storage for demo
predictions_db = []
alerts_db = []
connected_clients = []

def generate_mock_prediction():
    """Generate a realistic mock disaster prediction"""
    disaster_types = ['wildfire', 'flood', 'earthquake', 'hurricane', 'tornado']
    severities = ['low', 'medium', 'high', 'critical']
    
    locations = [
        {'lat': 34.0522, 'lon': -118.2437, 'name': 'Los Angeles, CA'},
        {'lat': 40.7128, 'lon': -74.0060, 'name': 'New York, NY'},
        {'lat': 37.7749, 'lon': -122.4194, 'name': 'San Francisco, CA'},
        {'lat': 25.7617, 'lon': -80.1918, 'name': 'Miami, FL'},
        {'lat': 41.8781, 'lon': -87.6298, 'name': 'Chicago, IL'},
        {'lat': 29.7604, 'lon': -95.3698, 'name': 'Houston, TX'},
        {'lat': 47.6062, 'lon': -122.3321, 'name': 'Seattle, WA'},
    ]
    
    location = random.choice(locations)
    disaster_type = random.choice(disaster_types)
    severity = random.choice(severities)
    confidence = round(random.uniform(0.6, 0.95), 2)
    
    # Add some noise to coordinates
    lat_offset = random.uniform(-0.05, 0.05)
    lon_offset = random.uniform(-0.05, 0.05)
    
    prediction = {
        'id': str(uuid.uuid4()),
        'type': disaster_type,
        'severity': severity,
        'coordinates': [location['lon'] + lon_offset, location['lat'] + lat_offset],
        'confidence': confidence,
        'timestamp': datetime.utcnow().isoformat(),
        'title': f'{disaster_type.title()} Alert - {location["name"]}',
        'description': f'{severity.title()} risk {disaster_type} detected near {location["name"]} with {confidence*100:.1f}% confidence',
        'location_name': location['name'],
        'estimated_impact_time': (datetime.utcnow() + timedelta(hours=random.randint(1, 24))).isoformat(),
        'data_sources': random.sample(['satellite', 'iot_sensor', 'weather_api', 'social_media'], random.randint(1, 3))
    }
    
    return prediction

# Initialize FastAPI app
app = FastAPI(
    title="🌍 Disaster Prediction Platform",
    description="AI-driven global disaster prediction and real-time response platform",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize with mock data
logger.info("Generating initial mock data...")
for _ in range(8):
    prediction = generate_mock_prediction()
    predictions_db.append(prediction)
    
    # Create corresponding alert for high/critical severity
    if prediction['severity'] in ['high', 'critical']:
        alert = {
            'id': str(uuid.uuid4()),
            'type': 'error' if prediction['severity'] == 'critical' else 'warning',
            'title': f'{prediction["type"].title()} {prediction["severity"].title()} Alert',
            'message': prediction['description'],
            'timestamp': prediction['timestamp'],
            'read': False,
            'severity': prediction['severity']
        }
        alerts_db.append(alert)

logger.info(f"Generated {len(predictions_db)} predictions and {len(alerts_db)} alerts")

@app.get("/")
async def root():
    """Root endpoint with platform information"""
    return {
        "message": "🌍 Disaster Prediction Platform API",
        "status": "online",
        "version": "1.0.0",
        "active_predictions": len(predictions_db),
        "active_alerts": len(alerts_db),
        "websocket_connections": len(connected_clients),
        "endpoints": {
            "api_docs": "/docs",
            "predictions": "/api/v1/predictions",
            "alerts": "/api/v1/alerts/active",
            "risk_zones": "/api/v1/risk-zones",
            "websocket": "/ws"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy", 
        "timestamp": datetime.utcnow().isoformat(),
        "service": "disaster-prediction-api"
    }

@app.post("/auth/token")
async def login(username: str, password: str):
    """Simple authentication for demo"""
    if username == "admin" and password == "admin":
        return {"access_token": "demo-token-" + str(uuid.uuid4()), "token_type": "bearer"}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/api/v1/predictions")
async def get_predictions(
    disaster_type: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 100
):
    """Get disaster predictions"""
    results = predictions_db.copy()
    
    if disaster_type:
        results = [p for p in results if p['type'] == disaster_type]
    
    if severity:
        results = [p for p in results if p['severity'] == severity]
    
    # Sort by timestamp (newest first)
    results.sort(key=lambda x: x['timestamp'], reverse=True)
    
    return results[:limit]

@app.get("/api/v1/alerts/active")
async def get_active_alerts():
    """Get active alerts"""
    return alerts_db

@app.get("/api/v1/risk-zones")
async def get_risk_zones():
    """Get risk zones"""
    risk_zones = [
        {
            'id': 'rz1',
            'type': 'wildfire',
            'coordinates': [[[-118.3, 34.1], [-118.2, 34.1], [-118.2, 34.0], [-118.3, 34.0], [-118.3, 34.1]]],
            'riskLevel': 'high',
            'population': 50000
        },
        {
            'id': 'rz2', 
            'type': 'earthquake',
            'coordinates': [[[-122.5, 37.8], [-122.4, 37.8], [-122.4, 37.7], [-122.5, 37.7], [-122.5, 37.8]]],
            'riskLevel': 'critical',
            'population': 75000
        }
    ]
    return risk_zones

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket for real-time updates"""
    await websocket.accept()
    connected_clients.append(websocket)
    logger.info(f"WebSocket connected. Total connections: {len(connected_clients)}")
    
    try:
        # Send welcome message
        await websocket.send_text(json.dumps({
            'type': 'connection_established',
            'data': {
                'message': 'Connected to Disaster Prediction Platform',
                'active_predictions': len(predictions_db),
                'active_alerts': len(alerts_db)
            }
        }))
        
        while True:
            try:
                # Wait for client messages
                data = await asyncio.wait_for(websocket.receive_text(), timeout=5.0)
                message = json.loads(data)
                
                if message.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
                elif message.get("type") == "subscribe":
                    await websocket.send_text(json.dumps({
                        "type": "subscribed",
                        "data": {"message": "Subscribed to real-time updates"}
                    }))
                    
            except asyncio.TimeoutError:
                # Send heartbeat
                await websocket.send_text(json.dumps({"type": "heartbeat"}))
                
    except WebSocketDisconnect:
        if websocket in connected_clients:
            connected_clients.remove(websocket)
        logger.info(f"WebSocket disconnected. Total connections: {len(connected_clients)}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        if websocket in connected_clients:
            connected_clients.remove(websocket)

async def broadcast_updates():
    """Background task to send real-time updates"""
    while True:
        try:
            await asyncio.sleep(45)  # Broadcast every 45 seconds
            
            if connected_clients and random.random() < 0.4:  # 40% chance
                new_prediction = generate_mock_prediction()
                predictions_db.insert(0, new_prediction)
                
                # Keep only latest 15 predictions
                if len(predictions_db) > 15:
                    predictions_db.pop()
                
                # Create alert for high severity
                if new_prediction['severity'] in ['high', 'critical']:
                    alert = {
                        'id': str(uuid.uuid4()),
                        'type': 'error' if new_prediction['severity'] == 'critical' else 'warning',
                        'title': f'{new_prediction["type"].title()} Alert',
                        'message': new_prediction['description'],
                        'timestamp': new_prediction['timestamp'],
                        'read': False,
                        'severity': new_prediction['severity']
                    }
                    alerts_db.insert(0, alert)
                    
                    # Keep only latest 10 alerts
                    if len(alerts_db) > 10:
                        alerts_db.pop()
                
                # Broadcast to all connected clients
                message = {
                    'type': 'prediction_update',
                    'data': {
                        'id': new_prediction['id'],
                        'disaster_type': new_prediction['type'],
                        'severity': new_prediction['severity'],
                        'location': {
                            'longitude': new_prediction['coordinates'][0],
                            'latitude': new_prediction['coordinates'][1]
                        },
                        'confidence': new_prediction['confidence'],
                        'timestamp': new_prediction['timestamp']
                    }
                }
                
                disconnected = []
                for client in connected_clients:
                    try:
                        await client.send_text(json.dumps(message))
                    except:
                        disconnected.append(client)
                
                # Clean up disconnected clients
                for client in disconnected:
                    if client in connected_clients:
                        connected_clients.remove(client)
                
                logger.info(f"Broadcast new {new_prediction['type']} prediction to {len(connected_clients)} clients")
                        
        except Exception as e:
            logger.error(f"Error in broadcast_updates: {e}")
            await asyncio.sleep(10)

@app.on_event("startup")
async def startup_event():
    """Start background tasks"""
    asyncio.create_task(broadcast_updates())
    logger.info("🚀 Disaster Prediction Platform API started!")
    logger.info("📡 Real-time WebSocket updates enabled")
    logger.info("🌐 API Documentation: http://localhost:8000/docs")
    print("\n" + "="*60)
    print("🌍 DISASTER PREDICTION PLATFORM")
    print("="*60)
    print(f"✅ API Server: http://localhost:8000")
    print(f"📚 API Docs: http://localhost:8000/docs")
    print(f"🔌 WebSocket: ws://localhost:8000/ws")
    print(f"🔑 Demo Login: admin / admin")
    print("="*60 + "\n")

if __name__ == "__main__":
    logger.info("Starting Disaster Prediction Platform API...")
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
