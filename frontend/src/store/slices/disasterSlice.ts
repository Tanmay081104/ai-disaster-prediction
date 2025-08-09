import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';

// Types
interface DisasterEvent {
  id: string;
  type: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  coordinates: [number, number];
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

interface DisasterState {
  disasters: DisasterEvent[];
  predictions: DisasterEvent[];
  riskZones: RiskZone[];
  loading: boolean;
  error: string | null;
  lastUpdated: string | null;
}

const initialState: DisasterState = {
  disasters: [],
  predictions: [
    // Mock data for demonstration
    {
      id: '1',
      type: 'wildfire',
      severity: 'high',
      coordinates: [-118.2437, 34.0522], // Los Angeles
      confidence: 0.85,
      timestamp: new Date().toISOString(),
      title: 'High Risk Wildfire Detection',
      description: 'Elevated fire risk detected in Griffith Park area based on satellite imagery and weather conditions.'
    },
    {
      id: '2',
      type: 'flood',
      severity: 'medium',
      coordinates: [-87.6298, 41.8781], // Chicago
      confidence: 0.72,
      timestamp: new Date(Date.now() - 3600000).toISOString(),
      title: 'Flood Warning',
      description: 'Rising water levels detected along Chicago River. Monitor conditions closely.'
    },
    {
      id: '3',
      type: 'earthquake',
      severity: 'critical',
      coordinates: [-122.4194, 37.7749], // San Francisco
      confidence: 0.91,
      timestamp: new Date(Date.now() - 1800000).toISOString(),
      title: 'Seismic Activity Alert',
      description: 'Significant seismic activity detected. Magnitude 6.2 predicted within 24 hours.'
    }
  ],
  riskZones: [
    // Mock risk zones
    {
      id: 'rz1',
      type: 'wildfire',
      coordinates: [[[-118.3, 34.1], [-118.2, 34.1], [-118.2, 34.0], [-118.3, 34.0], [-118.3, 34.1]]],
      riskLevel: 'high',
      population: 50000
    }
  ],
  loading: false,
  error: null,
  lastUpdated: null,
};

// Async thunks
export const fetchPredictions = createAsyncThunk(
  'disasters/fetchPredictions',
  async (_, { rejectWithValue }) => {
    try {
      const response = await fetch('/api/v1/predictions');
      if (!response.ok) {
        throw new Error('Failed to fetch predictions');
      }
      const data = await response.json();
      return data;
    } catch (error) {
      return rejectWithValue(error instanceof Error ? error.message : 'Unknown error');
    }
  }
);

export const fetchRiskZones = createAsyncThunk(
  'disasters/fetchRiskZones',
  async (_, { rejectWithValue }) => {
    try {
      const response = await fetch('/api/v1/risk-zones');
      if (!response.ok) {
        throw new Error('Failed to fetch risk zones');
      }
      const data = await response.json();
      return data;
    } catch (error) {
      return rejectWithValue(error instanceof Error ? error.message : 'Unknown error');
    }
  }
);

// Slice
const disasterSlice = createSlice({
  name: 'disasters',
  initialState,
  reducers: {
    addPrediction: (state, action: PayloadAction<DisasterEvent>) => {
      state.predictions.unshift(action.payload);
      state.lastUpdated = new Date().toISOString();
    },
    updatePrediction: (state, action: PayloadAction<DisasterEvent>) => {
      const index = state.predictions.findIndex(p => p.id === action.payload.id);
      if (index !== -1) {
        state.predictions[index] = action.payload;
      }
    },
    removePrediction: (state, action: PayloadAction<string>) => {
      state.predictions = state.predictions.filter(p => p.id !== action.payload);
    },
    addRiskZone: (state, action: PayloadAction<RiskZone>) => {
      state.riskZones.push(action.payload);
    },
    updateRiskZone: (state, action: PayloadAction<RiskZone>) => {
      const index = state.riskZones.findIndex(rz => rz.id === action.payload.id);
      if (index !== -1) {
        state.riskZones[index] = action.payload;
      }
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch predictions
      .addCase(fetchPredictions.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchPredictions.fulfilled, (state, action) => {
        state.loading = false;
        state.predictions = action.payload;
        state.lastUpdated = new Date().toISOString();
      })
      .addCase(fetchPredictions.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      // Fetch risk zones
      .addCase(fetchRiskZones.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchRiskZones.fulfilled, (state, action) => {
        state.loading = false;
        state.riskZones = action.payload;
      })
      .addCase(fetchRiskZones.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      });
  },
});

export const {
  addPrediction,
  updatePrediction,
  removePrediction,
  addRiskZone,
  updateRiskZone,
  clearError,
} = disasterSlice.actions;

export default disasterSlice.reducer;
