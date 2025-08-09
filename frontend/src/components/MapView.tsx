import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { Box, Paper, Toolbar, IconButton, Typography, ToggleButtonGroup, ToggleButton, Slider } from '@mui/material';
import { Layers, Timeline, FilterList, Fullscreen, MyLocation } from '@mui/icons-material';
import Map, { Source, Layer, ViewStateChangeEvent } from 'react-map-gl';
import DeckGL from '@deck.gl/react/typed';
import { HeatmapLayer, ScatterplotLayer, GeoJsonLayer, ArcLayer } from '@deck.gl/layers';
import { useSelector, useDispatch } from 'react-redux';

import { RootState } from '../store/store';
import { updateMapView, toggleLayer, setMapFilters } from '../store/slices/mapSlice';
import { useWebSocket } from '../services/WebSocketService';

// Types
interface DisasterEvent {
  id: string;
  type: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  coordinates: [number, number];
  radius: number;
  confidence: number;
  timestamp: string;
  title: string;
  description: string;
}

interface RiskZone {
  id: string;
  type: string;
  coordinates: number[][][];
  riskLevel: 'low' | 'medium' | 'high' | 'critical';
  population: number;
}

// Mapbox token - In production, use environment variable
const MAPBOX_TOKEN = process.env.REACT_APP_MAPBOX_TOKEN || '';

// Color schemes for different disaster types
const DISASTER_COLORS: Record<string, [number, number, number]> = {
  wildfire: [255, 87, 34],
  flood: [33, 150, 243],
  earthquake: [156, 39, 176],
  hurricane: [76, 175, 80],
  tornado: [255, 193, 7],
  drought: [121, 85, 72],
  landslide: [158, 158, 158],
  volcanic_eruption: [244, 67, 54],
  tsunami: [3, 169, 244],
};

// Severity colors
const SEVERITY_COLORS: Record<string, [number, number, number]> = {
  low: [76, 175, 80],
  medium: [255, 193, 7],
  high: [255, 152, 0],
  critical: [244, 67, 54],
};

const MapView: React.FC = () => {
  const dispatch = useDispatch();
  const { viewState, activeLayers, filters } = useSelector((state: RootState) => state.map);
  const { disasters, predictions, riskZones } = useSelector((state: RootState) => state.disasters);
  const { sendMessage } = useWebSocket();

  const [timeRange, setTimeRange] = useState<[number, number]>([0, 24]);
  const [selectedLayer, setSelectedLayer] = useState<string>('predictions');
  const [mapStyle, setMapStyle] = useState('mapbox://styles/mapbox/dark-v10');

  // Subscribe to real-time updates
  useEffect(() => {
    sendMessage({
      type: 'subscribe',
      filters: {
        disaster_types: filters.disasterTypes,
        min_severity: filters.minSeverity,
        geographic_bounds: {
          north: viewState.latitude + 5,
          south: viewState.latitude - 5,
          east: viewState.longitude + 5,
          west: viewState.longitude - 5,
        },
      },
    });
  }, [viewState, filters, sendMessage]);

  // Handle view state changes
  const handleViewStateChange = useCallback((evt: ViewStateChangeEvent) => {
    dispatch(updateMapView(evt.viewState));
  }, [dispatch]);

  // Create disaster prediction layer
  const predictionLayer = useMemo(() => {
    if (!activeLayers.predictions || !predictions.length) return null;

    const filteredPredictions = predictions.filter(prediction => {
      const eventTime = new Date(prediction.timestamp).getHours();
      return eventTime >= timeRange[0] && eventTime <= timeRange[1];
    });

    return new ScatterplotLayer({
      id: 'disaster-predictions',
      data: filteredPredictions,
      getPosition: (d: any) => d.coordinates,
      getRadius: (d: any) => d.confidence * 10000,
      getFillColor: (d: any) => [...DISASTER_COLORS[d.type] || [255, 255, 255], d.confidence * 255],
      getLineColor: [255, 255, 255],
      getLineWidth: 2,
      radiusMinPixels: 5,
      radiusMaxPixels: 50,
      pickable: true,
      autoHighlight: true,
      onClick: (info) => {
        if (info.object) {
          console.log('Clicked prediction:', info.object);
          // Handle click event - show popup or details
        }
      },
    });
  }, [activeLayers.predictions, predictions, timeRange]);

  // Create risk zones layer
  const riskZonesLayer = useMemo(() => {
    if (!activeLayers.riskZones || !riskZones.length) return null;

    return new GeoJsonLayer({
      id: 'risk-zones',
      data: {
        type: 'FeatureCollection',
        features: riskZones.map((zone: RiskZone) => ({
          type: 'Feature',
          geometry: {
            type: 'Polygon',
            coordinates: zone.coordinates,
          },
          properties: {
            ...zone,
          },
        })),
      },
      filled: true,
      getFillColor: (d: any) => [...SEVERITY_COLORS[d.properties.riskLevel] || [128, 128, 128], 100],
      getLineColor: [255, 255, 255],
      getLineWidth: 1,
      pickable: true,
      autoHighlight: true,
    });
  }, [activeLayers.riskZones, riskZones]);

  // Create heatmap layer for disaster density
  const heatmapLayer = useMemo(() => {
    if (!activeLayers.heatmap || !disasters.length) return null;

    return new HeatmapLayer({
      id: 'disaster-heatmap',
      data: disasters,
      getPosition: (d: any) => d.coordinates,
      getWeight: (d: any) => {
        const severityWeights = { low: 1, medium: 2, high: 3, critical: 4 };
        return severityWeights[d.severity] || 1;
      },
      radiusPixels: 100,
    });
  }, [activeLayers.heatmap, disasters]);

  // Create evacuation routes layer
  const evacuationRoutesLayer = useMemo(() => {
    if (!activeLayers.evacuationRoutes) return null;

    // Mock evacuation routes data
    const routes = [
      {
        from: [-118.2437, 34.0522],
        to: [-118.1937, 34.0822],
      },
      {
        from: [-118.2537, 34.0422],
        to: [-118.1837, 34.0722],
      },
    ];

    return new ArcLayer({
      id: 'evacuation-routes',
      data: routes,
      getSourcePosition: (d: any) => d.from,
      getTargetPosition: (d: any) => d.to,
      getSourceColor: [0, 255, 0],
      getTargetColor: [255, 0, 0],
      getWidth: 5,
    });
  }, [activeLayers.evacuationRoutes]);

  // Combine all layers
  const layers = [
    heatmapLayer,
    riskZonesLayer,
    predictionLayer,
    evacuationRoutesLayer,
  ].filter(Boolean);

  // Handle layer toggle
  const handleLayerToggle = (event: React.MouseEvent<HTMLElement>, newLayers: string[]) => {
    newLayers.forEach(layer => {
      dispatch(toggleLayer(layer));
    });
  };

  // Handle time range change
  const handleTimeRangeChange = (event: Event, newValue: number | number[]) => {
    setTimeRange(newValue as [number, number]);
  };

  return (
    <Box sx={{ height: '100vh', width: '100%', position: 'relative' }}>
      {/* Map Controls */}
      <Paper
        sx={{
          position: 'absolute',
          top: 16,
          left: 16,
          zIndex: 1000,
          p: 2,
          minWidth: 300,
          backgroundColor: 'rgba(26, 26, 26, 0.95)',
          backdropFilter: 'blur(10px)',
        }}
      >
        <Typography variant="h6" gutterBottom>
          Disaster Prediction Map
        </Typography>

        {/* Layer Controls */}
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" gutterBottom>
            Active Layers
          </Typography>
          <ToggleButtonGroup
            value={Object.keys(activeLayers).filter(key => activeLayers[key])}
            onChange={handleLayerToggle}
            size="small"
          >
            <ToggleButton value="predictions">
              <Layers sx={{ mr: 1 }} />
              Predictions
            </ToggleButton>
            <ToggleButton value="riskZones">
              Risk Zones
            </ToggleButton>
            <ToggleButton value="heatmap">
              Heatmap
            </ToggleButton>
            <ToggleButton value="evacuationRoutes">
              Routes
            </ToggleButton>
          </ToggleButtonGroup>
        </Box>

        {/* Time Range Filter */}
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" gutterBottom>
            Time Range (Hours): {timeRange[0]}h - {timeRange[1]}h
          </Typography>
          <Slider
            value={timeRange}
            onChange={handleTimeRangeChange}
            valueLabelDisplay="auto"
            min={0}
            max={24}
            step={1}
            marks={[
              { value: 0, label: '0h' },
              { value: 6, label: '6h' },
              { value: 12, label: '12h' },
              { value: 18, label: '18h' },
              { value: 24, label: '24h' },
            ]}
          />
        </Box>
      </Paper>

      {/* Map Controls */}
      <Paper
        sx={{
          position: 'absolute',
          top: 16,
          right: 16,
          zIndex: 1000,
          p: 1,
          backgroundColor: 'rgba(26, 26, 26, 0.95)',
          backdropFilter: 'blur(10px)',
        }}
      >
        <IconButton color="primary" onClick={() => console.log('Fullscreen')}>
          <Fullscreen />
        </IconButton>
        <IconButton color="primary" onClick={() => console.log('Center on location')}>
          <MyLocation />
        </IconButton>
        <IconButton color="primary" onClick={() => console.log('Open filters')}>
          <FilterList />
        </IconButton>
      </Paper>

      {/* Main Map */}
      <DeckGL
        initialViewState={viewState}
        controller={true}
        layers={layers}
        onViewStateChange={handleViewStateChange}
        getTooltip={({ object }) => {
          if (object) {
            return {
              html: `
                <div style="background: rgba(0,0,0,0.8); color: white; padding: 8px; border-radius: 4px;">
                  <strong>${object.type || object.properties?.type}</strong><br/>
                  Severity: ${object.severity || object.properties?.riskLevel}<br/>
                  Confidence: ${(object.confidence * 100).toFixed(1)}%<br/>
                  Time: ${new Date(object.timestamp).toLocaleString()}
                </div>
              `,
              style: {
                backgroundColor: 'transparent',
                border: 'none',
                color: 'white',
              },
            };
          }
          return null;
        }}
      >
        <Map
          mapboxAccessToken={MAPBOX_TOKEN}
          mapStyle={mapStyle}
          style={{ width: '100%', height: '100%' }}
        />
      </DeckGL>

      {/* Legend */}
      <Paper
        sx={{
          position: 'absolute',
          bottom: 16,
          left: 16,
          zIndex: 1000,
          p: 2,
          backgroundColor: 'rgba(26, 26, 26, 0.95)',
          backdropFilter: 'blur(10px)',
        }}
      >
        <Typography variant="subtitle2" gutterBottom>
          Disaster Types
        </Typography>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 1 }}>
          {Object.entries(DISASTER_COLORS).map(([type, color]) => (
            <Box key={type} sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Box
                sx={{
                  width: 12,
                  height: 12,
                  borderRadius: '50%',
                  backgroundColor: `rgb(${color.join(',')})`,
                }}
              />
              <Typography variant="caption" sx={{ textTransform: 'capitalize' }}>
                {type.replace('_', ' ')}
              </Typography>
            </Box>
          ))}
        </Box>

        <Typography variant="subtitle2" gutterBottom sx={{ mt: 2 }}>
          Severity Levels
        </Typography>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 1 }}>
          {Object.entries(SEVERITY_COLORS).map(([severity, color]) => (
            <Box key={severity} sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Box
                sx={{
                  width: 12,
                  height: 12,
                  borderRadius: 2,
                  backgroundColor: `rgb(${color.join(',')})`,
                }}
              />
              <Typography variant="caption" sx={{ textTransform: 'capitalize' }}>
                {severity}
              </Typography>
            </Box>
          ))}
        </Box>
      </Paper>
    </Box>
  );
};

export default MapView;
