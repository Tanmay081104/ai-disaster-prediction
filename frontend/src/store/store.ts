import { configureStore } from '@reduxjs/toolkit';
import disasterReducer from './slices/disasterSlice';
import authReducer from './slices/authSlice';
import mapReducer from './slices/mapSlice';
import alertReducer from './slices/alertSlice';
import uiReducer from './slices/uiSlice';

export const store = configureStore({
  reducer: {
    disasters: disasterReducer,
    auth: authReducer,
    map: mapReducer,
    alerts: alertReducer,
    ui: uiReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: ['persist/PERSIST', 'persist/REHYDRATE'],
      },
    }),
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
