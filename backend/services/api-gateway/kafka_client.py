"""
Kafka client for message queue operations in the API Gateway.
"""

import json
import logging
import asyncio
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime

from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import KafkaError

# Import shared modules
import sys
sys.path.append('/app/shared')
from config import get_settings, get_kafka_config

settings = get_settings()
kafka_config = get_kafka_config()
logger = logging.getLogger(__name__)


class KafkaClient:
    """Async Kafka client for producing and consuming messages."""
    
    def __init__(self):
        self.producer: Optional[KafkaProducer] = None
        self.consumers: Dict[str, KafkaConsumer] = {}
        self.running = False
        self.message_handlers: Dict[str, List[Callable]] = {}
        
    async def start(self):
        """Start Kafka producer and consumers."""
        try:
            # Initialize producer
            self.producer = KafkaProducer(
                bootstrap_servers=kafka_config['bootstrap_servers'],
                value_serializer=lambda v: json.dumps(v, default=str).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                max_request_size=10485760,  # 10MB
                compression_type='gzip',
                acks='all',
                retries=3,
                retry_backoff_ms=1000
            )
            
            self.running = True
            logger.info("Kafka client started successfully")
            
            # Start consumer tasks for each topic
            for topic_name in kafka_config['topics'].values():
                asyncio.create_task(self._consume_messages(topic_name))
                
        except Exception as e:
            logger.error(f"Failed to start Kafka client: {e}")
            raise
            
    async def stop(self):
        """Stop Kafka producer and consumers."""
        self.running = False
        
        # Close producer
        if self.producer:
            self.producer.close()
            self.producer = None
            
        # Close consumers
        for consumer in self.consumers.values():
            consumer.close()
        self.consumers.clear()
        
        logger.info("Kafka client stopped")
        
    async def send_message(
        self, 
        topic: str, 
        message: Dict[str, Any], 
        key: Optional[str] = None
    ) -> bool:
        """Send message to Kafka topic."""
        if not self.producer or not self.running:
            logger.error("Kafka producer not available")
            return False
            
        try:
            # Add metadata
            message['timestamp'] = datetime.utcnow().isoformat()
            message['source'] = 'api-gateway'
            
            # Send message
            future = self.producer.send(
                topic=topic,
                value=message,
                key=key
            )
            
            # Wait for confirmation (with timeout)
            record_metadata = future.get(timeout=10)
            
            logger.info(f"Message sent to {topic}:{record_metadata.partition}:{record_metadata.offset}")
            return True
            
        except KafkaError as e:
            logger.error(f"Failed to send message to {topic}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending message to {topic}: {e}")
            return False
            
    def add_message_handler(self, topic: str, handler: Callable[[Dict[str, Any]], None]):
        """Add message handler for a specific topic."""
        if topic not in self.message_handlers:
            self.message_handlers[topic] = []
        self.message_handlers[topic].append(handler)
        
    async def _consume_messages(self, topic: str):
        """Consume messages from a Kafka topic."""
        try:
            consumer = KafkaConsumer(
                topic,
                bootstrap_servers=kafka_config['bootstrap_servers'],
                auto_offset_reset='latest',
                enable_auto_commit=True,
                group_id=f'api-gateway-{topic}',
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                consumer_timeout_ms=1000
            )
            
            self.consumers[topic] = consumer
            logger.info(f"Started consuming from topic: {topic}")
            
            while self.running:
                try:
                    for message in consumer:
                        if not self.running:
                            break
                            
                        try:
                            # Process message with registered handlers
                            if topic in self.message_handlers:
                                for handler in self.message_handlers[topic]:
                                    await asyncio.get_event_loop().run_in_executor(
                                        None, handler, message.value
                                    )
                            
                            logger.debug(f"Processed message from {topic}: {message.offset}")
                            
                        except Exception as e:
                            logger.error(f"Error processing message from {topic}: {e}")
                            
                except Exception as e:
                    if self.running:
                        logger.error(f"Error consuming from {topic}: {e}")
                        await asyncio.sleep(5)  # Wait before retrying
                        
        except Exception as e:
            logger.error(f"Failed to start consumer for {topic}: {e}")
            
    async def get_topic_info(self, topic: str) -> Dict[str, Any]:
        """Get information about a Kafka topic."""
        try:
            if topic in self.consumers:
                consumer = self.consumers[topic]
                partitions = consumer.partitions_for_topic(topic)
                return {
                    'topic': topic,
                    'partitions': list(partitions) if partitions else [],
                    'consumer_group': consumer.config['group_id'],
                    'status': 'active' if self.running else 'inactive'
                }
        except Exception as e:
            logger.error(f"Failed to get info for topic {topic}: {e}")
            
        return {'topic': topic, 'status': 'error'}
        
    async def send_prediction_update(self, prediction: Dict[str, Any]):
        """Send prediction update to predictions topic."""
        return await self.send_message(
            kafka_config['topics']['predictions'],
            prediction,
            key=prediction.get('prediction_id')
        )
        
    async def send_alert(self, alert: Dict[str, Any]):
        """Send alert to alerts topic."""
        return await self.send_message(
            kafka_config['topics']['alerts'],
            alert,
            key=alert.get('alert_id')
        )
        
    async def send_satellite_data(self, satellite_data: Dict[str, Any]):
        """Send satellite data to satellite images topic."""
        return await self.send_message(
            kafka_config['topics']['satellite_images'],
            satellite_data,
            key=satellite_data.get('image_id')
        )
        
    async def send_sensor_data(self, sensor_data: Dict[str, Any]):
        """Send IoT sensor data to sensors topic."""
        return await self.send_message(
            kafka_config['topics']['iot_sensors'],
            sensor_data,
            key=sensor_data.get('sensor_id')
        )
        
    async def send_weather_data(self, weather_data: Dict[str, Any]):
        """Send weather data to weather topic."""
        return await self.send_message(
            kafka_config['topics']['weather_data'],
            weather_data,
            key=weather_data.get('station_id')
        )
        
    async def send_social_media_data(self, social_data: Dict[str, Any]):
        """Send social media data to social media topic."""
        return await self.send_message(
            kafka_config['topics']['social_media'],
            social_data,
            key=social_data.get('post_id')
        )
