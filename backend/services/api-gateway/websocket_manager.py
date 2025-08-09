"""
WebSocket connection manager for real-time updates.
"""

import json
import logging
from typing import List, Dict, Any, Set
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections and broadcasting."""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_filters: Dict[WebSocket, Dict[str, Any]] = {}
        
    async def connect(self, websocket: WebSocket):
        """Accept WebSocket connection."""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.connection_filters[websocket] = {}
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")
        
    def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if websocket in self.connection_filters:
            del self.connection_filters[websocket]
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")
        
    async def subscribe(self, websocket: WebSocket, filters: Dict[str, Any]):
        """Subscribe connection to specific filters."""
        if websocket in self.connection_filters:
            self.connection_filters[websocket] = filters
            logger.info(f"WebSocket subscribed with filters: {filters}")
            
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """Send message to specific connection."""
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            self.disconnect(websocket)
            
    async def send_personal_json(self, data: Dict[str, Any], websocket: WebSocket):
        """Send JSON data to specific connection."""
        try:
            await websocket.send_json(data)
        except Exception as e:
            logger.error(f"Error sending personal JSON: {e}")
            self.disconnect(websocket)
            
    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients."""
        if not self.active_connections:
            return
            
        disconnected_connections = []
        
        for connection in self.active_connections:
            try:
                # Check if message matches connection filters
                if self._matches_filters(message, self.connection_filters.get(connection, {})):
                    await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to connection: {e}")
                disconnected_connections.append(connection)
                
        # Remove disconnected connections
        for connection in disconnected_connections:
            self.disconnect(connection)
            
    async def broadcast_to_region(self, message: Dict[str, Any], region_bounds: Dict[str, float]):
        """Broadcast message to connections interested in specific geographic region."""
        if not self.active_connections:
            return
            
        disconnected_connections = []
        
        for connection in self.active_connections:
            try:
                filters = self.connection_filters.get(connection, {})
                
                # Check if connection is interested in this region
                if self._in_geographic_region(message, region_bounds, filters):
                    await connection.send_json(message)
                    
            except Exception as e:
                logger.error(f"Error broadcasting to region: {e}")
                disconnected_connections.append(connection)
                
        # Remove disconnected connections
        for connection in disconnected_connections:
            self.disconnect(connection)
            
    async def broadcast_by_disaster_type(self, message: Dict[str, Any], disaster_type: str):
        """Broadcast message to connections interested in specific disaster type."""
        if not self.active_connections:
            return
            
        disconnected_connections = []
        
        for connection in self.active_connections:
            try:
                filters = self.connection_filters.get(connection, {})
                
                # Check if connection is interested in this disaster type
                if self._matches_disaster_type(disaster_type, filters):
                    await connection.send_json(message)
                    
            except Exception as e:
                logger.error(f"Error broadcasting by disaster type: {e}")
                disconnected_connections.append(connection)
                
        # Remove disconnected connections
        for connection in disconnected_connections:
            self.disconnect(connection)
            
    async def broadcast_alert(self, alert: Dict[str, Any]):
        """Broadcast alert to relevant connections."""
        if not self.active_connections:
            return
            
        # Extract alert information
        disaster_type = alert.get('disaster_type')
        severity = alert.get('severity')
        location = alert.get('coordinates', {})
        affected_area = alert.get('affected_area', {})
        
        disconnected_connections = []
        
        for connection in self.active_connections:
            try:
                filters = self.connection_filters.get(connection, {})
                
                # Check if connection should receive this alert
                if self._should_receive_alert(alert, filters):
                    await connection.send_json({
                        'type': 'alert',
                        'data': alert
                    })
                    
            except Exception as e:
                logger.error(f"Error broadcasting alert: {e}")
                disconnected_connections.append(connection)
                
        # Remove disconnected connections
        for connection in disconnected_connections:
            self.disconnect(connection)
            
    def _matches_filters(self, message: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Check if message matches connection filters."""
        if not filters:
            return True  # No filters means receive all messages
            
        # Check disaster type filter
        if 'disaster_types' in filters:
            disaster_type = message.get('disaster_type') or message.get('data', {}).get('disaster_type')
            if disaster_type and disaster_type not in filters['disaster_types']:
                return False
                
        # Check severity filter
        if 'min_severity' in filters:
            severity = message.get('severity') or message.get('data', {}).get('severity')
            if severity:
                severity_levels = ['low', 'medium', 'high', 'critical']
                msg_level_index = severity_levels.index(severity.lower()) if severity.lower() in severity_levels else 0
                min_level_index = severity_levels.index(filters['min_severity'].lower()) if filters['min_severity'].lower() in severity_levels else 0
                if msg_level_index < min_level_index:
                    return False
                    
        # Check geographic filter
        if 'geographic_bounds' in filters:
            location = message.get('coordinates') or message.get('data', {}).get('location')
            if location and not self._in_geographic_bounds(location, filters['geographic_bounds']):
                return False
                
        return True
        
    def _matches_disaster_type(self, disaster_type: str, filters: Dict[str, Any]) -> bool:
        """Check if disaster type matches connection filters."""
        if not filters or 'disaster_types' not in filters:
            return True
        return disaster_type in filters['disaster_types']
        
    def _in_geographic_region(self, message: Dict[str, Any], region_bounds: Dict[str, float], filters: Dict[str, Any]) -> bool:
        """Check if message location is in geographic region of interest."""
        location = message.get('coordinates') or message.get('data', {}).get('location')
        if not location:
            return True  # If no location data, send to all
            
        # Check if user has geographic filters
        if 'geographic_bounds' in filters:
            return self._in_geographic_bounds(location, filters['geographic_bounds'])
            
        return True
        
    def _in_geographic_bounds(self, location: Dict[str, float], bounds: Dict[str, float]) -> bool:
        """Check if location is within geographic bounds."""
        try:
            lat = location.get('latitude') or location.get('lat')
            lon = location.get('longitude') or location.get('lon')
            
            if lat is None or lon is None:
                return True  # If no valid location, include by default
                
            return (
                bounds.get('south', -90) <= lat <= bounds.get('north', 90) and
                bounds.get('west', -180) <= lon <= bounds.get('east', 180)
            )
        except (ValueError, TypeError):
            return True  # If error parsing coordinates, include by default
            
    def _should_receive_alert(self, alert: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Check if connection should receive this alert."""
        if not filters:
            return True  # No filters means receive all alerts
            
        # Check disaster type
        disaster_type = alert.get('disaster_type')
        if disaster_type and 'disaster_types' in filters:
            if disaster_type not in filters['disaster_types']:
                return False
                
        # Check severity
        severity = alert.get('severity')
        if severity and 'min_severity' in filters:
            severity_levels = ['low', 'medium', 'high', 'critical']
            alert_level_index = severity_levels.index(severity.lower()) if severity.lower() in severity_levels else 0
            min_level_index = severity_levels.index(filters['min_severity'].lower()) if filters['min_severity'].lower() in severity_levels else 0
            if alert_level_index < min_level_index:
                return False
                
        # Check geographic bounds
        location = alert.get('coordinates')
        if location and 'geographic_bounds' in filters:
            if not self._in_geographic_bounds(location, filters['geographic_bounds']):
                return False
                
        return True
        
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get statistics about active connections."""
        return {
            'total_connections': len(self.active_connections),
            'filtered_connections': len([c for c in self.connection_filters.values() if c]),
            'unfiltered_connections': len([c for c in self.connection_filters.values() if not c])
        }
