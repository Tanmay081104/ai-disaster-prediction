import React from 'react';
import { Box, Typography, Paper } from '@mui/material';

const AlertsPanel: React.FC = () => {
  return (
    <Box sx={{ p: 3 }}>
      <Paper sx={{ p: 3 }}>
        <Typography variant="h4" gutterBottom>
          Alerts Panel
        </Typography>
        <Typography variant="body1">
          This is a placeholder for the alerts panel. It will show detailed alert management interface.
        </Typography>
      </Paper>
    </Box>
  );
};

export default AlertsPanel;
