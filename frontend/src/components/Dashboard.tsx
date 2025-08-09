import React, { useState, useEffect } from 'react';
import {
  Box,
  Grid,
  Paper,
  Typography,
  Card,
  CardContent,
  AppBar,
  Toolbar,
  IconButton,
  Badge,
  Avatar,
  Chip,
  LinearProgress,
} from '@mui/material';
import {
  Warning,
  Notifications,
  Menu,
  Map,
  Timeline,
  Settings,
  ExitToApp,
  WifiOff,
  Wifi,
} from '@mui/icons-material';
import { useSelector, useDispatch } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { RootState } from '../store/store';
import { useWebSocket } from '../services/WebSocketService';
import MapView from './MapView';

// Quick stats component
const QuickStats: React.FC = () => {
  const { predictions } = useSelector((state: RootState) => state.disasters);
  const { alerts } = useSelector((state: RootState) => state.alerts);

  const activePredictions = predictions.length;
  const criticalAlerts = alerts.filter(a => a.severity === 'critical').length;
  const highRiskEvents = predictions.filter(p => p.severity === 'high' || p.severity === 'critical').length;

  const stats = [
    { label: 'Active Predictions', value: activePredictions, color: 'primary' },
    { label: 'Critical Alerts', value: criticalAlerts, color: 'error' },
    { label: 'High Risk Events', value: highRiskEvents, color: 'warning' },
    { label: 'Monitored Regions', value: 847, color: 'info' },
  ];

  return (
    <Grid container spacing={3}>
      {stats.map((stat, index) => (
        <Grid item xs={12} sm={6} md={3} key={index}>
          <Paper
            sx={{
              p: 2,
              display: 'flex',
              flexDirection: 'column',
              height: 120,
              background: 'linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0.05) 100%)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255,255,255,0.1)',
            }}
          >
            <Typography variant="body2" color="text.secondary" gutterBottom>
              {stat.label}
            </Typography>
            <Typography variant="h4" component="div" color={`${stat.color}.main`} sx={{ fontWeight: 'bold' }}>
              {stat.value}
            </Typography>
            <Box sx={{ mt: 'auto' }}>
              <LinearProgress variant="determinate" value={Math.random() * 100} color={stat.color as any} />
            </Box>
          </Paper>
        </Grid>
      ))}
    </Grid>
  );
};

// Recent alerts component
const RecentAlerts: React.FC = () => {
  const { alerts } = useSelector((state: RootState) => state.alerts);
  const recentAlerts = alerts.slice(0, 5);

  const getSeverityColor = (severity?: string) => {
    switch (severity) {
      case 'critical': return 'error';
      case 'high': return 'error';
      case 'medium': return 'warning';
      case 'low': return 'success';
      default: return 'default';
    }
  };

  return (
    <Paper sx={{ p: 3, height: '400px', overflow: 'auto' }}>
      <Typography variant="h6" gutterBottom>
        Recent Alerts
      </Typography>
      {recentAlerts.map((alert) => (
        <Card key={alert.id} sx={{ mb: 2, backgroundColor: 'rgba(255,255,255,0.05)' }}>
          <CardContent sx={{ py: 2, '&:last-child': { pb: 2 } }}>
            <Box display="flex" justifyContent="space-between" alignItems="flex-start">
              <Box flex={1}>
                <Typography variant="subtitle2" gutterBottom>
                  {alert.title}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {alert.message}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {new Date(alert.timestamp).toLocaleString()}
                </Typography>
              </Box>
              <Chip 
                label={alert.severity?.toUpperCase() || 'INFO'} 
                size="small" 
                color={getSeverityColor(alert.severity) as any}
                sx={{ ml: 2 }}
              />
            </Box>
          </CardContent>
        </Card>
      ))}
    </Paper>
  );
};

// Active predictions component
const ActivePredictions: React.FC = () => {
  const { predictions } = useSelector((state: RootState) => state.disasters);
  const navigate = useNavigate();

  const handleViewOnMap = () => {
    navigate('/map');
  };

  return (
    <Paper sx={{ p: 3, height: '400px', overflow: 'auto' }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
        <Typography variant="h6">
          Active Predictions
        </Typography>
        <IconButton onClick={handleViewOnMap} color="primary">
          <Map />
        </IconButton>
      </Box>
      {predictions.map((prediction) => (
        <Card key={prediction.id} sx={{ mb: 2, backgroundColor: 'rgba(255,255,255,0.05)' }}>
          <CardContent sx={{ py: 2, '&:last-child': { pb: 2 } }}>
            <Box display="flex" justifyContent="space-between" alignItems="flex-start">
              <Box flex={1}>
                <Typography variant="subtitle2" gutterBottom sx={{ textTransform: 'capitalize' }}>
                  {prediction.type.replace('_', ' ')} - {prediction.title}
                </Typography>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  {prediction.description}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Confidence: {(prediction.confidence * 100).toFixed(1)}% | {new Date(prediction.timestamp).toLocaleString()}
                </Typography>
              </Box>
              <Chip 
                label={prediction.severity.toUpperCase()} 
                size="small" 
                color={
                  prediction.severity === 'critical' ? 'error' :
                  prediction.severity === 'high' ? 'error' :
                  prediction.severity === 'medium' ? 'warning' : 'success'
                }
                sx={{ ml: 2 }}
              />
            </Box>
          </CardContent>
        </Card>
      ))}
    </Paper>
  );
};

const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const { unreadCount } = useSelector((state: RootState) => state.alerts);
  const { user, isAuthenticated } = useSelector((state: RootState) => state.auth);
  const { isConnected } = useWebSocket();

  const [currentTime, setCurrentTime] = useState(new Date());

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date());
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
    }
  }, [isAuthenticated, navigate]);

  const handleNotificationClick = () => {
    navigate('/alerts');
  };

  const handleMapClick = () => {
    navigate('/map');
  };

  const handleSettingsClick = () => {
    navigate('/settings');
  };

  if (!isAuthenticated) {
    return null;
  }

  return (
    <Box sx={{ flexGrow: 1 }}>
      {/* App Bar */}
      <AppBar position="static" elevation={0} sx={{ backgroundColor: 'rgba(26, 26, 26, 0.95)', backdropFilter: 'blur(10px)' }}>
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            Disaster Prediction Platform
          </Typography>
          
          <Typography variant="body2" sx={{ mr: 3 }}>
            {currentTime.toLocaleString()}
          </Typography>

          <Box sx={{ display: 'flex', alignItems: 'center', mr: 2 }}>
            {isConnected ? (
              <Wifi color="success" sx={{ mr: 1 }} />
            ) : (
              <WifiOff color="error" sx={{ mr: 1 }} />
            )}
            <Typography variant="caption">
              {isConnected ? 'Connected' : 'Disconnected'}
            </Typography>
          </Box>

          <IconButton color="inherit" onClick={handleNotificationClick}>
            <Badge badgeContent={unreadCount} color="error">
              <Notifications />
            </Badge>
          </IconButton>

          <IconButton color="inherit" onClick={handleMapClick}>
            <Map />
          </IconButton>

          <IconButton color="inherit" onClick={handleSettingsClick}>
            <Settings />
          </IconButton>

          <Avatar sx={{ ml: 2, width: 32, height: 32 }}>
            {user?.username.charAt(0).toUpperCase()}
          </Avatar>
        </Toolbar>
      </AppBar>

      {/* Main Content */}
      <Box sx={{ p: 3 }}>
        <Grid container spacing={3}>
          {/* Quick Stats */}
          <Grid item xs={12}>
            <QuickStats />
          </Grid>

          {/* Map View */}
          <Grid item xs={12} md={8}>
            <Paper 
              sx={{ 
                height: '600px', 
                overflow: 'hidden',
                backgroundColor: 'rgba(26, 26, 26, 0.95)',
                border: '1px solid rgba(255,255,255,0.1)'
              }}
            >
              <MapView />
            </Paper>
          </Grid>

          {/* Side Panel */}
          <Grid item xs={12} md={4}>
            <Grid container spacing={3}>
              <Grid item xs={12}>
                <RecentAlerts />
              </Grid>
            </Grid>
          </Grid>

          {/* Active Predictions */}
          <Grid item xs={12}>
            <ActivePredictions />
          </Grid>
        </Grid>
      </Box>
    </Box>
  );
};

export default Dashboard;
