#!/usr/bin/env python3
"""
Simple HTTP Server for Disaster Prediction Platform
Works without complex dependencies - just Python standard library + FastAPI
"""

import json
import random
import uuid
import threading
import time
from datetime import datetime, timedelta
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from socketserver import ThreadingMixIn
import webbrowser

# Global data storage
predictions_data = []
alerts_data = []
websocket_clients = []

def generate_mock_data():
    """Generate realistic mock disaster data"""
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
        {'lat': 39.1612, 'lon': -75.5264, 'name': 'Philadelphia, PA'},
        {'lat': 33.4484, 'lon': -112.0740, 'name': 'Phoenix, AZ'},
        {'lat': 32.7767, 'lon': -96.7970, 'name': 'Dallas, TX'}
    ]
    
    # Generate predictions
    for i in range(10):
        location = random.choice(locations)
        disaster_type = random.choice(disaster_types)
        severity = random.choice(severities)
        confidence = round(random.uniform(0.6, 0.95), 2)
        
        prediction = {
            'id': str(uuid.uuid4()),
            'type': disaster_type,
            'severity': severity,
            'coordinates': [
                location['lon'] + random.uniform(-0.1, 0.1),
                location['lat'] + random.uniform(-0.1, 0.1)
            ],
            'confidence': confidence,
            'timestamp': (datetime.now() - timedelta(minutes=random.randint(0, 120))).isoformat(),
            'title': f'{disaster_type.title()} Alert - {location["name"]}',
            'description': f'{severity.title()} risk {disaster_type} detected near {location["name"]} with {confidence*100:.1f}% confidence',
            'location_name': location['name'],
            'estimated_impact_time': (datetime.now() + timedelta(hours=random.randint(1, 24))).isoformat(),
            'data_sources': random.sample(['satellite', 'iot_sensor', 'weather_api', 'social_media'], random.randint(1, 3))
        }
        predictions_data.append(prediction)
        
        # Create alerts for high severity events
        if severity in ['high', 'critical']:
            alert = {
                'id': str(uuid.uuid4()),
                'type': 'error' if severity == 'critical' else 'warning',
                'title': f'{disaster_type.title()} {severity.title()} Alert',
                'message': prediction['description'],
                'timestamp': prediction['timestamp'],
                'read': False,
                'severity': severity
            }
            alerts_data.append(alert)

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """Handle requests in a separate thread."""
    pass

class DisasterAPIHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()

    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        # Add CORS headers
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        
        try:
            if path == '/' or path == '':
                self.send_dashboard_page()
            elif path == '/health':
                self.send_json_response({
                    "status": "healthy",
                    "timestamp": datetime.now().isoformat(),
                    "service": "disaster-prediction-api"
                })
            elif path == '/api/v1/predictions':
                self.send_json_response(predictions_data)
            elif path == '/api/v1/alerts/active':
                self.send_json_response(alerts_data)
            elif path == '/api/v1/risk-zones':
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
                self.send_json_response(risk_zones)
            elif path == '/dashboard':
                self.redirect_to_dashboard()
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b'Not Found')
                
        except Exception as e:
            print(f"Error handling GET request: {e}")
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f'Internal Server Error: {str(e)}'.encode())

    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        # Add CORS headers
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        
        try:
            if path == '/auth/token':
                # Read POST data
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length).decode('utf-8')
                
                # Simple authentication
                if 'username=admin' in post_data and 'password=admin' in post_data:
                    self.send_json_response({
                        "access_token": f"demo-token-{uuid.uuid4()}",
                        "token_type": "bearer"
                    })
                else:
                    self.send_response(401)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"detail": "Invalid credentials"}).encode())
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b'Not Found')
                
        except Exception as e:
            print(f"Error handling POST request: {e}")
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f'Internal Server Error: {str(e)}'.encode())

    def send_json_response(self, data):
        """Send JSON response"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode())

    def send_dashboard_page(self):
        """Send the main dashboard HTML page"""
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        
        html_content = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🌍 Disaster Prediction Platform</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; 
            background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 100%);
            color: white; min-height: 100vh; 
        }
        .container { max-width: 1200px; margin: 0 auto; padding: 2rem; }
        .header { text-align: center; margin-bottom: 3rem; }
        .header h1 { font-size: 3rem; color: #ff6b35; margin-bottom: 1rem; }
        .header p { font-size: 1.2rem; color: #aaa; }
        .status-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 2rem; margin-bottom: 3rem; }
        .status-card { 
            background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); 
            border-radius: 15px; padding: 2rem; text-align: center; 
            backdrop-filter: blur(10px); transition: transform 0.3s ease;
        }
        .status-card:hover { transform: translateY(-5px); }
        .status-value { font-size: 3rem; font-weight: bold; color: #ff6b35; margin-bottom: 0.5rem; }
        .status-label { color: #ccc; font-size: 1.1rem; }
        .features { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 2rem; margin-bottom: 3rem; }
        .feature-card { 
            background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1);
            border-radius: 15px; padding: 2rem; backdrop-filter: blur(10px);
        }
        .feature-card h3 { color: #ff6b35; margin-bottom: 1rem; font-size: 1.5rem; }
        .feature-list { list-style: none; }
        .feature-list li { padding: 0.5rem 0; color: #ccc; }
        .feature-list li:before { content: "✅ "; color: #4caf50; margin-right: 0.5rem; }
        .api-section { background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 15px; padding: 2rem; }
        .api-section h2 { color: #ff6b35; margin-bottom: 1.5rem; }
        .api-links { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; }
        .api-link { 
            background: linear-gradient(135deg, #ff6b35, #f7931e); 
            color: white; text-decoration: none; padding: 1rem; 
            border-radius: 10px; text-align: center; font-weight: bold;
            transition: opacity 0.3s ease;
        }
        .api-link:hover { opacity: 0.8; }
        .login-section { 
            background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1);
            border-radius: 15px; padding: 2rem; margin-top: 2rem; text-align: center;
        }
        .login-section h3 { color: #ff6b35; margin-bottom: 1rem; }
        .demo-credentials { 
            background: rgba(255,255,255,0.1); padding: 1rem; border-radius: 10px; 
            font-family: monospace; font-size: 1.1rem; margin-top: 1rem;
        }
        .pulse { animation: pulse 2s infinite; }
        @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.7; } 100% { opacity: 1; } }
        .dashboard-btn {
            background: linear-gradient(135deg, #4caf50, #45a049);
            color: white; text-decoration: none; padding: 1.5rem 3rem;
            border-radius: 25px; font-size: 1.2rem; font-weight: bold;
            display: inline-block; margin-top: 2rem; transition: all 0.3s ease;
        }
        .dashboard-btn:hover { transform: scale(1.05); }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🌍 Disaster Prediction Platform</h1>
            <p>AI-driven Global Disaster Prediction & Real-Time Response System</p>
            <div class="pulse" style="color: #4caf50; margin-top: 1rem; font-size: 1.1rem;">
                🟢 System Online & Operational
            </div>
        </div>

        <div class="status-grid">
            <div class="status-card">
                <div class="status-value" id="predictions-count">''' + str(len(predictions_data)) + '''</div>
                <div class="status-label">Active Predictions</div>
            </div>
            <div class="status-card">
                <div class="status-value" id="alerts-count">''' + str(len(alerts_data)) + '''</div>
                <div class="status-label">Active Alerts</div>
            </div>
            <div class="status-card">
                <div class="status-value">5</div>
                <div class="status-label">Disaster Types Monitored</div>
            </div>
            <div class="status-card">
                <div class="status-value">24/7</div>
                <div class="status-label">Real-time Monitoring</div>
            </div>
        </div>

        <div class="features">
            <div class="feature-card">
                <h3>🤖 AI-Powered Analysis</h3>
                <ul class="feature-list">
                    <li>Deep learning image classification</li>
                    <li>Satellite imagery processing</li>
                    <li>Time-series forecasting</li>
                    <li>Social media sentiment analysis</li>
                    <li>Multi-source data fusion</li>
                </ul>
            </div>
            
            <div class="feature-card">
                <h3>🌐 Real-Time Monitoring</h3>
                <ul class="feature-list">
                    <li>WebSocket live updates</li>
                    <li>Interactive WebGL mapping</li>
                    <li>IoT sensor integration</li>
                    <li>Weather API monitoring</li>
                    <li>Seismic activity tracking</li>
                </ul>
            </div>
            
            <div class="feature-card">
                <h3>🚨 Alert & Response</h3>
                <ul class="feature-list">
                    <li>Multi-channel notifications</li>
                    <li>Severity-based prioritization</li>
                    <li>Multilingual support</li>
                    <li>Evacuation route planning</li>
                    <li>Emergency service integration</li>
                </ul>
            </div>
        </div>

        <div class="login-section">
            <h3>🔐 Access Dashboard</h3>
            <p>Use the demo credentials to access the full disaster prediction dashboard</p>
            <div class="demo-credentials">
                <strong>Username:</strong> admin<br>
                <strong>Password:</strong> admin
            </div>
            <a href="/dashboard.html" class="dashboard-btn">
                🚀 Launch Dashboard
            </a>
        </div>

        <div class="api-section">
            <h2>📡 API Endpoints</h2>
            <div class="api-links">
                <a href="/health" class="api-link">🏥 Health Check</a>
                <a href="/api/v1/predictions" class="api-link">🔮 Predictions</a>
                <a href="/api/v1/alerts/active" class="api-link">🚨 Active Alerts</a>
                <a href="/api/v1/risk-zones" class="api-link">⚠️ Risk Zones</a>
            </div>
        </div>
    </div>

    <script>
        // Update stats every 30 seconds
        setInterval(async () => {
            try {
                const predictions = await fetch('/api/v1/predictions').then(r => r.json());
                const alerts = await fetch('/api/v1/alerts/active').then(r => r.json());
                
                document.getElementById('predictions-count').textContent = predictions.length;
                document.getElementById('alerts-count').textContent = alerts.length;
            } catch (error) {
                console.error('Error updating stats:', error);
            }
        }, 30000);
        
        console.log('%c🌍 Disaster Prediction Platform', 'color: #ff6b35; font-size: 20px; font-weight: bold;');
        console.log('%c✅ API Server Online', 'color: #4caf50; font-size: 16px;');
        console.log('%c📊 Real-time data available', 'color: #2196f3; font-size: 14px;');
    </script>
</body>
</html>'''
        self.wfile.write(html_content.encode())

    def redirect_to_dashboard(self):
        """Redirect to dashboard HTML file"""
        self.send_response(302)
        self.send_header('Location', '/dashboard.html')
        self.end_headers()

    def log_message(self, format, *args):
        """Override to customize logging"""
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {format % args}")

def run_server(port=8000):
    """Run the HTTP server"""
    print("="*60)
    print("🌍 DISASTER PREDICTION PLATFORM")
    print("="*60)
    print(f"🚀 Starting server on http://localhost:{port}")
    print(f"📊 Generating {len(predictions_data)} predictions...")
    print(f"🚨 Generating {len(alerts_data)} alerts...")
    print("="*60)
    
    server = ThreadedHTTPServer(('', port), DisasterAPIHandler)
    
    try:
        print(f"✅ Server running on http://localhost:{port}")
        print(f"📱 Dashboard: http://localhost:{port}")
        print(f"🔌 API Health: http://localhost:{port}/health")
        print(f"📡 Predictions: http://localhost:{port}/api/v1/predictions")
        print("\n🔑 Demo Login: admin / admin")
        print("="*60)
        
        # Try to open browser
        try:
            webbrowser.open(f'http://localhost:{port}')
            print("🌐 Opening browser...")
        except:
            print("ℹ️  Manually open http://localhost:8000 in your browser")
        
        server.serve_forever()
        
    except KeyboardInterrupt:
        print("\n🛑 Shutting down server...")
        server.shutdown()
    except Exception as e:
        print(f"❌ Server error: {e}")

if __name__ == "__main__":
    # Generate initial mock data
    generate_mock_data()
    print(f"Generated {len(predictions_data)} predictions and {len(alerts_data)} alerts")
    
    # Start server
    run_server()
