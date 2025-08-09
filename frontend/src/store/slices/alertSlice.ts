import { createSlice, PayloadAction } from '@reduxjs/toolkit';

interface Alert {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message: string;
  timestamp: string;
  read: boolean;
  severity?: 'low' | 'medium' | 'high' | 'critical';
}

interface AlertState {
  alerts: Alert[];
  activeAlerts: Alert[];
  unreadCount: number;
}

const initialState: AlertState = {
  alerts: [
    {
      id: '1',
      type: 'warning',
      title: 'Wildfire Risk Alert',
      message: 'High fire risk detected in Los Angeles area',
      timestamp: new Date().toISOString(),
      read: false,
      severity: 'high'
    },
    {
      id: '2',
      type: 'error',
      title: 'Earthquake Alert',
      message: 'Critical seismic activity detected in San Francisco',
      timestamp: new Date(Date.now() - 1800000).toISOString(),
      read: false,
      severity: 'critical'
    }
  ],
  activeAlerts: [],
  unreadCount: 2,
};

const alertSlice = createSlice({
  name: 'alerts',
  initialState,
  reducers: {
    addAlert: (state, action: PayloadAction<Omit<Alert, 'id' | 'timestamp' | 'read'>>) => {
      const alert: Alert = {
        ...action.payload,
        id: Date.now().toString(),
        timestamp: new Date().toISOString(),
        read: false,
      };
      state.alerts.unshift(alert);
      state.unreadCount += 1;
    },
    markAsRead: (state, action: PayloadAction<string>) => {
      const alert = state.alerts.find(a => a.id === action.payload);
      if (alert && !alert.read) {
        alert.read = true;
        state.unreadCount = Math.max(0, state.unreadCount - 1);
      }
    },
    markAllAsRead: (state) => {
      state.alerts.forEach(alert => {
        alert.read = true;
      });
      state.unreadCount = 0;
    },
    removeAlert: (state, action: PayloadAction<string>) => {
      const index = state.alerts.findIndex(a => a.id === action.payload);
      if (index !== -1) {
        const alert = state.alerts[index];
        if (!alert.read) {
          state.unreadCount = Math.max(0, state.unreadCount - 1);
        }
        state.alerts.splice(index, 1);
      }
    },
    clearAllAlerts: (state) => {
      state.alerts = [];
      state.unreadCount = 0;
    },
  },
});

export const {
  addAlert,
  markAsRead,
  markAllAsRead,
  removeAlert,
  clearAllAlerts,
} = alertSlice.actions;

export default alertSlice.reducer;
