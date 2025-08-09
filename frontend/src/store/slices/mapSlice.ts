import { createSlice, PayloadAction } from '@reduxjs/toolkit';

interface ViewState {
  longitude: number;
  latitude: number;
  zoom: number;
  pitch: number;
  bearing: number;
}

interface MapFilters {
  disasterTypes: string[];
  minSeverity: string;
  timeRange: [number, number];
}

interface ActiveLayers {
  predictions: boolean;
  riskZones: boolean;
  heatmap: boolean;
  evacuationRoutes: boolean;
  [key: string]: boolean;
}

interface MapState {
  viewState: ViewState;
  activeLayers: ActiveLayers;
  filters: MapFilters;
  selectedEvent: string | null;
  mapStyle: string;
}

const initialState: MapState = {
  viewState: {
    longitude: -98.5795,
    latitude: 39.8283,
    zoom: 4,
    pitch: 0,
    bearing: 0,
  },
  activeLayers: {
    predictions: true,
    riskZones: false,
    heatmap: false,
    evacuationRoutes: false,
  },
  filters: {
    disasterTypes: ['wildfire', 'flood', 'earthquake', 'hurricane'],
    minSeverity: 'low',
    timeRange: [0, 24],
  },
  selectedEvent: null,
  mapStyle: 'mapbox://styles/mapbox/dark-v10',
};

const mapSlice = createSlice({
  name: 'map',
  initialState,
  reducers: {
    updateMapView: (state, action: PayloadAction<ViewState>) => {
      state.viewState = action.payload;
    },
    toggleLayer: (state, action: PayloadAction<string>) => {
      const layer = action.payload;
      state.activeLayers[layer] = !state.activeLayers[layer];
    },
    setLayerActive: (state, action: PayloadAction<{ layer: string; active: boolean }>) => {
      state.activeLayers[action.payload.layer] = action.payload.active;
    },
    setMapFilters: (state, action: PayloadAction<Partial<MapFilters>>) => {
      state.filters = { ...state.filters, ...action.payload };
    },
    selectEvent: (state, action: PayloadAction<string | null>) => {
      state.selectedEvent = action.payload;
    },
    setMapStyle: (state, action: PayloadAction<string>) => {
      state.mapStyle = action.payload;
    },
  },
});

export const {
  updateMapView,
  toggleLayer,
  setLayerActive,
  setMapFilters,
  selectEvent,
  setMapStyle,
} = mapSlice.actions;

export default mapSlice.reducer;
