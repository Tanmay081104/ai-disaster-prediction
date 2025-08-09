"""
ML Pipeline Service for Disaster Prediction Platform.
Handles deep learning image classification, time-series forecasting, and NLP analysis.
"""

import asyncio
import logging
import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import traceback

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torchvision import transforms, models
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from prophet import Prophet
import cv2
from PIL import Image
import io
import base64

# Kafka and database imports
from kafka import KafkaConsumer, KafkaProducer
import redis
import pymongo
from motor.motor_asyncio import AsyncIOMotorClient

# Import shared modules
import sys
sys.path.append('/app/shared')
from config import get_settings, get_kafka_config, get_database_config
from models import (
    SatelliteImageData, IoTSensorData, WeatherData, SocialMediaPost, 
    SeismicData, DisasterPrediction, DisasterType, AlertSeverityLevel
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
kafka_config = get_kafka_config()
db_config = get_database_config()


class WildfireDetectionModel(nn.Module):
    """CNN model for wildfire detection from satellite imagery."""
    
    def __init__(self, num_classes=2):
        super(WildfireDetectionModel, self).__init__()
        # Use pre-trained ResNet50 as backbone
        self.backbone = models.resnet50(pretrained=True)
        self.backbone.fc = nn.Linear(self.backbone.fc.in_features, 512)
        
        # Custom layers for wildfire detection
        self.classifier = nn.Sequential(
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, num_classes)
        )
        
    def forward(self, x):
        features = self.backbone(x)
        return self.classifier(features)


class FloodDetectionModel(nn.Module):
    """CNN model for flood detection from satellite imagery."""
    
    def __init__(self, num_classes=2):
        super(FloodDetectionModel, self).__init__()
        # Use pre-trained EfficientNet as backbone
        self.backbone = models.efficientnet_b3(pretrained=True)
        self.backbone.classifier = nn.Linear(self.backbone.classifier[1].in_features, 512)
        
        # Custom layers for flood detection
        self.classifier = nn.Sequential(
            nn.ReLU(),
            nn.Dropout(0.4),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, num_classes)
        )
        
    def forward(self, x):
        features = self.backbone(x)
        return self.classifier(features)


class TimeSeriesForecaster:
    """Time series forecasting for seismic and weather data."""
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        
    def prepare_data(self, data: List[Dict], target_column: str) -> pd.DataFrame:
        """Prepare time series data for forecasting."""
        df = pd.DataFrame(data)
        df['ds'] = pd.to_datetime(df['timestamp'])
        df['y'] = df[target_column]
        return df[['ds', 'y']].dropna()
        
    def train_prophet_model(self, data: List[Dict], target_column: str, disaster_type: str):
        """Train Prophet model for time series forecasting."""
        try:
            df = self.prepare_data(data, target_column)
            
            if len(df) < 10:
                logger.warning(f"Insufficient data for {disaster_type} forecasting")
                return None
                
            model = Prophet(
                daily_seasonality=True,
                weekly_seasonality=True,
                yearly_seasonality=True,
                changepoint_prior_scale=0.05
            )
            
            model.fit(df)
            self.models[f"{disaster_type}_{target_column}"] = model
            
            logger.info(f"Trained Prophet model for {disaster_type} - {target_column}")
            return model
            
        except Exception as e:
            logger.error(f"Error training Prophet model: {e}")
            return None
            
    def forecast(self, disaster_type: str, target_column: str, periods: int = 24) -> Optional[pd.DataFrame]:
        """Generate forecasts using trained model."""
        model_key = f"{disaster_type}_{target_column}"
        if model_key not in self.models:
            return None
            
        try:
            model = self.models[model_key]
            future = model.make_future_dataframe(periods=periods, freq='H')
            forecast = model.predict(future)
            
            return forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(periods)
            
        except Exception as e:
            logger.error(f"Error generating forecast: {e}")
            return None


class SentimentAnalyzer:
    """NLP model for sentiment and situational analysis from social media."""
    
    def __init__(self):
        # Load pre-trained sentiment analysis model
        self.sentiment_pipeline = pipeline(
            "sentiment-analysis",
            model="cardiffnlp/twitter-roberta-base-sentiment-latest"
        )
        
        # Load disaster-specific classification model
        self.disaster_classifier = pipeline(
            "text-classification",
            model="distilbert-base-uncased"  # In production, use disaster-specific model
        )
        
        # Disaster keywords for relevance scoring
        self.disaster_keywords = {
            'wildfire': ['fire', 'smoke', 'burning', 'flames', 'wildfire', 'forest fire'],
            'flood': ['flood', 'flooding', 'water', 'rain', 'river', 'overflow'],
            'earthquake': ['earthquake', 'quake', 'tremor', 'shaking', 'seismic'],
            'hurricane': ['hurricane', 'storm', 'wind', 'cyclone', 'typhoon'],
            'tornado': ['tornado', 'twister', 'funnel', 'whirlwind'],
            'drought': ['drought', 'dry', 'arid', 'water shortage', 'parched'],
            'landslide': ['landslide', 'mudslide', 'rockslide', 'slope failure'],
        }
        
    def analyze_post(self, post: SocialMediaPost) -> Dict[str, Any]:
        """Analyze social media post for disaster relevance and sentiment."""
        try:
            text = post.text.lower()
            
            # Sentiment analysis
            sentiment_result = self.sentiment_pipeline(post.text)[0]
            sentiment_score = sentiment_result['score'] if sentiment_result['label'] == 'POSITIVE' else -sentiment_result['score']
            
            # Disaster relevance scoring
            relevance_scores = {}
            max_relevance = 0
            most_relevant_disaster = None
            
            for disaster_type, keywords in self.disaster_keywords.items():
                score = sum(1 for keyword in keywords if keyword in text) / len(keywords)
                relevance_scores[disaster_type] = score
                
                if score > max_relevance:
                    max_relevance = score
                    most_relevant_disaster = disaster_type
                    
            # Extract disaster keywords found
            found_keywords = []
            for disaster_type, keywords in self.disaster_keywords.items():
                found_keywords.extend([kw for kw in keywords if kw in text])
                
            return {
                'sentiment_score': sentiment_score,
                'sentiment_label': sentiment_result['label'],
                'relevance_score': max_relevance,
                'most_relevant_disaster': most_relevant_disaster,
                'disaster_keywords': found_keywords,
                'all_relevance_scores': relevance_scores
            }
            
        except Exception as e:
            logger.error(f"Error analyzing post: {e}")
            return {
                'sentiment_score': 0.0,
                'sentiment_label': 'NEUTRAL',
                'relevance_score': 0.0,
                'most_relevant_disaster': None,
                'disaster_keywords': [],
                'all_relevance_scores': {}
            }


class MLPipelineService:
    """Main ML Pipeline Service for disaster prediction."""
    
    def __init__(self):
        # Initialize components
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        logger.info(f"Using device: {self.device}")
        
        # Load models
        self.wildfire_model = WildfireDetectionModel()
        self.flood_model = FloodDetectionModel()
        self.time_series_forecaster = TimeSeriesForecaster()
        self.sentiment_analyzer = SentimentAnalyzer()
        
        # Image preprocessing
        self.image_transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
        
        # Kafka components
        self.consumer = None
        self.producer = None
        
        # Database connections
        self.redis_client = None
        self.mongo_client = None
        
        # Load pre-trained models if available
        self._load_models()
        
    def _load_models(self):
        """Load pre-trained models from disk."""
        try:
            # Load wildfire model
            wildfire_path = '/app/models/wildfire_model.pth'
            if os.path.exists(wildfire_path):
                self.wildfire_model.load_state_dict(torch.load(wildfire_path, map_location=self.device))
                self.wildfire_model.eval()
                logger.info("Loaded wildfire detection model")
                
            # Load flood model
            flood_path = '/app/models/flood_model.pth'
            if os.path.exists(flood_path):
                self.flood_model.load_state_dict(torch.load(flood_path, map_location=self.device))
                self.flood_model.eval()
                logger.info("Loaded flood detection model")
                
        except Exception as e:
            logger.warning(f"Could not load pre-trained models: {e}")
            
    async def start(self):
        """Start the ML Pipeline Service."""
        try:
            # Initialize Kafka
            self.producer = KafkaProducer(
                bootstrap_servers=kafka_config['bootstrap_servers'],
                value_serializer=lambda v: json.dumps(v, default=str).encode('utf-8')
            )
            
            # Initialize Redis
            self.redis_client = redis.Redis.from_url(db_config['redis'])
            
            # Initialize MongoDB
            self.mongo_client = AsyncIOMotorClient(db_config['mongodb'])
            self.mongo_db = self.mongo_client.disaster_prediction
            
            # Start consumers
            await asyncio.gather(
                self._consume_satellite_data(),
                self._consume_iot_data(),
                self._consume_weather_data(),
                self._consume_social_media_data(),
                self._consume_seismic_data(),
                self._periodic_forecasting()
            )
            
        except Exception as e:
            logger.error(f"Error starting ML Pipeline Service: {e}")
            raise
            
    async def _consume_satellite_data(self):
        """Consume and process satellite image data."""
        consumer = KafkaConsumer(
            kafka_config['topics']['satellite_images'],
            bootstrap_servers=kafka_config['bootstrap_servers'],
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            group_id='ml-pipeline-satellite'
        )
        
        for message in consumer:
            try:
                data = message.value
                await self._process_satellite_image(data)
                
            except Exception as e:
                logger.error(f"Error processing satellite data: {e}")
                
    async def _process_satellite_image(self, data: Dict[str, Any]):
        """Process satellite image for disaster detection."""
        try:
            # Download and preprocess image
            image_data = await self._download_image(data['image_url'])
            if image_data is None:
                return
                
            image = self.image_transform(image_data).unsqueeze(0).to(self.device)
            
            # Run wildfire detection
            with torch.no_grad():
                wildfire_output = self.wildfire_model(image)
                wildfire_prob = torch.softmax(wildfire_output, dim=1)[0][1].item()
                
            # Run flood detection
            with torch.no_grad():
                flood_output = self.flood_model(image)
                flood_prob = torch.softmax(flood_output, dim=1)[0][1].item()
                
            # Determine most likely disaster type
            predictions = {
                'wildfire': wildfire_prob,
                'flood': flood_prob
            }
            
            # Create predictions for significant detections
            for disaster_type, confidence in predictions.items():
                if confidence > settings.confidence_threshold:
                    await self._create_prediction(
                        disaster_type=disaster_type,
                        confidence=confidence,
                        coordinates=[data['coordinates']['longitude'], data['coordinates']['latitude']],
                        data_sources=['satellite'],
                        metadata={
                            'image_id': data['image_id'],
                            'satellite_name': data['satellite_name'],
                            'resolution': data['resolution']
                        }
                    )
                    
        except Exception as e:
            logger.error(f"Error processing satellite image: {e}")
            traceback.print_exc()
            
    async def _consume_iot_data(self):
        """Consume and process IoT sensor data."""
        consumer = KafkaConsumer(
            kafka_config['topics']['iot_sensors'],
            bootstrap_servers=kafka_config['bootstrap_servers'],
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            group_id='ml-pipeline-iot'
        )
        
        for message in consumer:
            try:
                data = message.value
                await self._process_iot_data(data)
                
            except Exception as e:
                logger.error(f"Error processing IoT data: {e}")
                
    async def _process_iot_data(self, data: Dict[str, Any]):
        """Process IoT sensor data for anomaly detection."""
        try:
            sensor_type = data['sensor_type']
            value = data['value']
            coordinates = [data['coordinates']['longitude'], data['coordinates']['latitude']]
            
            # Store data for time series analysis
            await self._store_sensor_data(data)
            
            # Check for anomalies based on sensor type
            if sensor_type == 'temperature' and value > 45:  # High temperature threshold
                await self._create_prediction(
                    disaster_type='wildfire',
                    confidence=min(0.8, (value - 45) / 15),
                    coordinates=coordinates,
                    data_sources=['iot_sensor'],
                    metadata={'sensor_id': data['sensor_id'], 'temperature': value}
                )
                
            elif sensor_type == 'seismic' and value > 4.0:  # Seismic activity threshold
                await self._create_prediction(
                    disaster_type='earthquake',
                    confidence=min(0.9, value / 7.0),
                    coordinates=coordinates,
                    data_sources=['iot_sensor'],
                    metadata={'sensor_id': data['sensor_id'], 'magnitude': value}
                )
                
            elif sensor_type == 'water_level' and value > 2.0:  # Flood threshold
                await self._create_prediction(
                    disaster_type='flood',
                    confidence=min(0.85, value / 5.0),
                    coordinates=coordinates,
                    data_sources=['iot_sensor'],
                    metadata={'sensor_id': data['sensor_id'], 'water_level': value}
                )
                
        except Exception as e:
            logger.error(f"Error processing IoT data: {e}")
            
    async def _consume_social_media_data(self):
        """Consume and process social media data."""
        consumer = KafkaConsumer(
            kafka_config['topics']['social_media'],
            bootstrap_servers=kafka_config['bootstrap_servers'],
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            group_id='ml-pipeline-social'
        )
        
        for message in consumer:
            try:
                data = message.value
                await self._process_social_media_post(data)
                
            except Exception as e:
                logger.error(f"Error processing social media data: {e}")
                
    async def _process_social_media_post(self, data: Dict[str, Any]):
        """Process social media post for disaster detection."""
        try:
            post = SocialMediaPost(**data)
            analysis = self.sentiment_analyzer.analyze_post(post)
            
            # Create prediction if relevance is high and sentiment indicates urgency
            if (analysis['relevance_score'] > 0.3 and 
                analysis['sentiment_score'] < -0.5 and  # Negative sentiment (fear, urgency)
                analysis['most_relevant_disaster']):
                
                coordinates = None
                if post.coordinates:
                    coordinates = [post.coordinates.longitude, post.coordinates.latitude]
                else:
                    # Try to geocode location_name if available
                    # This would require a geocoding service
                    pass
                    
                if coordinates:
                    await self._create_prediction(
                        disaster_type=analysis['most_relevant_disaster'],
                        confidence=analysis['relevance_score'] * 0.7,  # Social media has lower confidence
                        coordinates=coordinates,
                        data_sources=['social_media'],
                        metadata={
                            'post_id': post.post_id,
                            'platform': post.platform,
                            'sentiment_score': analysis['sentiment_score'],
                            'keywords': analysis['disaster_keywords']
                        }
                    )
                    
        except Exception as e:
            logger.error(f"Error processing social media post: {e}")
            
    async def _create_prediction(
        self, 
        disaster_type: str, 
        confidence: float, 
        coordinates: List[float],
        data_sources: List[str],
        metadata: Dict[str, Any]
    ):
        """Create and send disaster prediction."""
        try:
            prediction = DisasterPrediction(
                prediction_id=f"pred_{datetime.utcnow().timestamp()}",
                disaster_type=disaster_type,
                coordinates={'latitude': coordinates[1], 'longitude': coordinates[0]},
                affected_area={
                    'north': coordinates[1] + 0.1,
                    'south': coordinates[1] - 0.1,
                    'east': coordinates[0] + 0.1,
                    'west': coordinates[0] - 0.1
                },
                confidence_score=confidence,
                severity=self._calculate_severity(confidence),
                estimated_impact_time=datetime.utcnow() + timedelta(hours=2),
                estimated_duration=12,
                data_sources=data_sources,
                risk_factors={'confidence': confidence},
                recommended_actions=self._get_recommended_actions(disaster_type)
            )
            
            # Send to Kafka
            self.producer.send(
                kafka_config['topics']['predictions'],
                value=prediction.dict()
            )
            
            # Store in MongoDB
            await self.mongo_db.predictions.insert_one(prediction.dict())
            
            # Cache in Redis for quick access
            self.redis_client.setex(
                f"prediction:{prediction.prediction_id}",
                3600,  # 1 hour expiry
                json.dumps(prediction.dict(), default=str)
            )
            
            logger.info(f"Created prediction: {disaster_type} at {coordinates} with confidence {confidence:.2f}")
            
        except Exception as e:
            logger.error(f"Error creating prediction: {e}")
            
    def _calculate_severity(self, confidence: float) -> str:
        """Calculate severity based on confidence score."""
        if confidence >= 0.8:
            return 'critical'
        elif confidence >= 0.6:
            return 'high'
        elif confidence >= 0.4:
            return 'medium'
        else:
            return 'low'
            
    def _get_recommended_actions(self, disaster_type: str) -> List[str]:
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
            ]
        }
        
        return actions_map.get(disaster_type, ['Follow local emergency guidance'])

    async def _download_image(self, image_url: str) -> Optional[Image.Image]:
        """Download and return PIL image from URL."""
        # In production, implement proper image downloading
        # This is a placeholder
        return None
        
    async def _store_sensor_data(self, data: Dict[str, Any]):
        """Store sensor data for time series analysis."""
        # Store in MongoDB for historical analysis
        await self.mongo_db.sensor_data.insert_one(data)
        
    async def _periodic_forecasting(self):
        """Periodic task for time series forecasting."""
        while True:
            try:
                await asyncio.sleep(3600)  # Run every hour
                
                # Get historical sensor data
                sensor_data = await self.mongo_db.sensor_data.find().to_list(1000)
                
                if len(sensor_data) > 50:  # Minimum data for forecasting
                    # Group by sensor type and location
                    grouped_data = {}
                    for record in sensor_data:
                        key = f"{record['sensor_type']}_{record['sensor_id']}"
                        if key not in grouped_data:
                            grouped_data[key] = []
                        grouped_data[key].append(record)
                        
                    # Generate forecasts
                    for key, data in grouped_data.items():
                        if len(data) > 20:  # Minimum for meaningful forecast
                            sensor_type = data[0]['sensor_type']
                            forecast = self.time_series_forecaster.forecast(
                                disaster_type=sensor_type,
                                target_column='value',
                                periods=24
                            )
                            
                            if forecast is not None:
                                # Check for anomalies in forecast
                                await self._analyze_forecast(forecast, data[0])
                                
            except Exception as e:
                logger.error(f"Error in periodic forecasting: {e}")
                
    async def _analyze_forecast(self, forecast: pd.DataFrame, sensor_info: Dict):
        """Analyze forecast for potential disasters."""
        try:
            # Check for significant increases in predicted values
            max_predicted = forecast['yhat'].max()
            current_value = sensor_info['value']
            
            if max_predicted > current_value * 1.5:  # 50% increase threshold
                # Determine disaster type based on sensor type
                disaster_mapping = {
                    'temperature': 'wildfire',
                    'seismic': 'earthquake',
                    'water_level': 'flood',
                    'wind_speed': 'hurricane'
                }
                
                disaster_type = disaster_mapping.get(sensor_info['sensor_type'])
                if disaster_type:
                    confidence = min(0.7, (max_predicted - current_value) / current_value)
                    coordinates = [
                        sensor_info['coordinates']['longitude'],
                        sensor_info['coordinates']['latitude']
                    ]
                    
                    await self._create_prediction(
                        disaster_type=disaster_type,
                        confidence=confidence,
                        coordinates=coordinates,
                        data_sources=['time_series_forecast'],
                        metadata={
                            'sensor_id': sensor_info['sensor_id'],
                            'current_value': current_value,
                            'predicted_max': max_predicted,
                            'forecast_horizon': '24h'
                        }
                    )
                    
        except Exception as e:
            logger.error(f"Error analyzing forecast: {e}")


async def main():
    """Main function to run the ML Pipeline Service."""
    logger.info("Starting ML Pipeline Service...")
    
    service = MLPipelineService()
    await service.start()


if __name__ == "__main__":
    asyncio.run(main())
