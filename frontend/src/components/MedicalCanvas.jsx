import React, { useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Tabs,
  Tab,
  Grid,
  Chip,
  Alert,
  AlertTitle,
  CircularProgress,
  List,
  ListItem,
  ListItemText,
  Divider
} from '@mui/material';
import {
  Route,
  Visibility,
  WarningAmber,
  CompassCalibration,
  Map,
  Fingerprint,
  Info
} from '@mui/icons-material';

const MedicalCanvas = ({ results }) => {
  const [activeTab, setActiveTab] = useState(0);

  if (!results) return null;

  const {
    has_nerve,
    confidence,
    prob_confidence,
    mc_confidence,
    tta_confidence,
    category,
    is_untrustworthy,
    warning_message,
    path_coordinates,
    entry_point,
    target_point,
    path_distance,
    path_risk,
    insertion_angle,
    path_status,
    visualizations
  } = results;

  // Tabs for the layers
  const tabsList = [
    { label: 'Catheter Path', key: 'path', icon: <Route />, src: visualizations.path },
    { label: 'Nerve Segment', key: 'overlay', icon: <Visibility />, src: visualizations.overlay },
    { label: 'Risk Map', key: 'risk_heatmap', icon: <Map />, src: visualizations.risk_heatmap },
    { label: 'Grad-CAM Overlay', key: 'gradcam_overlay', icon: <Fingerprint />, src: visualizations.gradcam_overlay },
    { label: 'Grad-CAM Heatmap', key: 'gradcam', icon: <Fingerprint />, src: visualizations.gradcam },
    { label: 'Transformer Attention', key: 'transformer_attention', icon: <CompassCalibration />, src: visualizations.transformer_attention, modelRequired: 'transunet' },
    { label: 'MC Uncertainty', key: 'uncertainty', icon: <CompassCalibration />, src: visualizations.uncertainty },
    { label: 'Original Ultrasound', key: 'original', icon: <Visibility />, src: visualizations.original }
  ];

  // Filter tabs if model is not TransUNet
  const visibleTabs = tabsList.filter(t => !t.modelRequired || results.model_type === t.modelRequired);
  const activeLayer = visibleTabs[activeTab];

  // Get color for confidence value
  const getConfidenceColor = (score) => {
    if (score >= 0.85) return '#10b981'; // Green
    if (score >= 0.70) return '#f59e0b'; // Orange
    return '#ef4444'; // Red
  };

  const handleTabChange = (event, newValue) => {
    setActiveTab(newValue);
  };

  return (
    <Grid container spacing={3}>
      {/* 1. Canvas Viewport */}
      <Grid item xs={12} lg={8}>
        <Card sx={{ background: 'rgba(30, 41, 59, 0.4)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
          <Box sx={{ borderBottom: 1, borderColor: 'rgba(255, 255, 255, 0.08)', bgcolor: 'rgba(15, 23, 42, 0.3)' }}>
            <Tabs 
              value={activeTab} 
              onChange={handleTabChange}
              variant="scrollable"
              scrollButtons="auto"
              textColor="info"
              indicatorColor="info"
              sx={{ minHeight: 48 }}
            >
              {visibleTabs.map((tab, idx) => (
                <Tab 
                  key={tab.key}
                  icon={tab.icon}
                  iconPosition="start"
                  label={tab.label}
                  disabled={!tab.src}
                  sx={{ 
                    color: '#94a3b8', 
                    fontSize: '0.78rem',
                    textTransform: 'none',
                    fontWeight: 600,
                    minHeight: 48,
                    '&.Mui-selected': { color: '#06b6d4' }
                  }}
                />
              ))}
            </Tabs>
          </Box>

          <CardContent sx={{ p: 2, display: 'flex', justifyContent: 'center', alignItems: 'center', bgcolor: '#020617', aspectRatio: '1/1', position: 'relative' }}>
            {activeLayer && activeLayer.src ? (
              <Box 
                component="img" 
                src={activeLayer.src} 
                alt={activeLayer.label} 
                sx={{ 
                  width: '100%', 
                  height: '100%', 
                  objectFit: 'contain',
                  borderRadius: 2,
                  border: '1px solid rgba(255, 255, 255, 0.03)'
                }} 
              />
            ) : (
              <Typography variant="body2" sx={{ color: '#64748b' }}>
                Visualization layer is not available
              </Typography>
            )}
          </CardContent>
        </Card>
      </Grid>

      {/* 2. Side Panel stats */}
      <Grid item xs={12} lg={4}>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
          {/* Prediction Trustworthiness */}
          <Card sx={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
            <CardContent sx={{ p: 3 }}>
              <Typography variant="caption" sx={{ color: '#64748b', fontWeight: 'bold', letterSpacing: 1 }}>
                PREDICTION TRUSTWORTHINESS
              </Typography>
              
              <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', my: 3 }}>
                <Box sx={{ position: 'relative', display: 'inline-flex' }}>
                  <CircularProgress 
                    variant="determinate" 
                    value={confidence * 100} 
                    size={120} 
                    thickness={5}
                    sx={{ color: getConfidenceColor(confidence) }}
                  />
                  <Box
                    sx={{
                      top: 0,
                      left: 0,
                      bottom: 0,
                      right: 0,
                      position: 'absolute',
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      justifyContent: 'center',
                    }}
                  >
                    <Typography variant="h4" component="div" sx={{ color: '#ffffff', fontWeight: 800 }}>
                      {(confidence * 100).toFixed(0)}%
                    </Typography>
                    <Chip 
                      label={category.toUpperCase()} 
                      size="small" 
                      sx={{ 
                        fontSize: '0.65rem', 
                        fontWeight: 'bold', 
                        height: 18,
                        bgcolor: getConfidenceColor(confidence) + '22',
                        color: getConfidenceColor(confidence),
                        border: `1px solid ${getConfidenceColor(confidence)}`
                      }} 
                    />
                  </Box>
                </Box>
                <Typography variant="caption" sx={{ color: '#94a3b8', mt: 1.5 }}>
                  Fused Safety Confidence Score
                </Typography>
              </Box>

              <Divider sx={{ my: 2, borderColor: 'rgba(255, 255, 255, 0.05)' }} />

              <List sx={{ p: 0 }} size="small">
                <ListItem sx={{ py: 0.75, px: 0 }}>
                  <ListItemText 
                    primary={<Typography sx={{ fontSize: '0.8rem', color: '#94a3b8' }}>Softmax Margin (w1=40%)</Typography>} 
                    secondary={null} 
                  />
                  <Typography sx={{ fontSize: '0.85rem', color: '#ffffff', fontWeight: 600 }}>
                    {(prob_confidence * 100).toFixed(0)}%
                  </Typography>
                </ListItem>
                <ListItem sx={{ py: 0.75, px: 0 }}>
                  <ListItemText 
                    primary={<Typography sx={{ fontSize: '0.8rem', color: '#94a3b8' }}>TTA Consistency (w2=30%)</Typography>} 
                    secondary={null} 
                  />
                  <Typography sx={{ fontSize: '0.85rem', color: '#ffffff', fontWeight: 600 }}>
                    {(tta_confidence * 100).toFixed(0)}%
                  </Typography>
                </ListItem>
                <ListItem sx={{ py: 0.75, px: 0 }}>
                  <ListItemText 
                    primary={<Typography sx={{ fontSize: '0.8rem', color: '#94a3b8' }}>MC Dropout Stability (w3=30%)</Typography>} 
                    secondary={null} 
                  />
                  <Typography sx={{ fontSize: '0.85rem', color: '#ffffff', fontWeight: 600 }}>
                    {(mc_confidence * 100).toFixed(0)}%
                  </Typography>
                </ListItem>
              </List>
            </CardContent>
          </Card>

          {/* Catheter Guidance Stats */}
          <Card sx={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
            <CardContent sx={{ p: 3 }}>
              <Typography variant="caption" sx={{ color: '#64748b', fontWeight: 'bold', letterSpacing: 1 }}>
                CATHETER GUIDANCE STATS
              </Typography>

              {!has_nerve ? (
                <Box sx={{ mt: 2, display: 'flex', gap: 1.5, p: 2, bgcolor: 'rgba(16, 185, 129, 0.05)', borderRadius: 2, border: '1px dashed #10b981' }}>
                  <Info sx={{ color: '#10b981' }} />
                  <Typography variant="body2" sx={{ color: '#10b981' }}>
                    No nerve bundle detected in scan. Catheter planning is idle.
                  </Typography>
                </Box>
              ) : path_status === 'No Safe Catheter Path Found' ? (
                <Box sx={{ mt: 2, display: 'flex', gap: 1.5, p: 2, bgcolor: 'rgba(239, 68, 68, 0.05)', borderRadius: 2, border: '1px dashed #ef4444' }}>
                  <WarningAmber sx={{ color: '#ef4444' }} />
                  <Typography variant="body2" sx={{ color: '#ef4444', fontWeight: 600 }}>
                    No Safe Catheter Path Found. Insertion aborted due to clearance or entry angle violations.
                  </Typography>
                </Box>
              ) : (
                <List sx={{ p: 0, mt: 1 }}>
                  <ListItem sx={{ py: 0.75, px: 0 }}>
                    <ListItemText primary={<Typography sx={{ fontSize: '0.8rem', color: '#94a3b8' }}>Insertion Status</Typography>} />
                    <Chip label="PATH APPROVED" color="success" size="small" sx={{ fontSize: '0.65rem', fontWeight: 'bold', height: 20 }} />
                  </ListItem>
                  <ListItem sx={{ py: 0.75, px: 0 }}>
                    <ListItemText primary={<Typography sx={{ fontSize: '0.8rem', color: '#94a3b8' }}>Skin Entry (X, Y)</Typography>} />
                    <Typography sx={{ fontSize: '0.85rem', color: '#ffffff', fontWeight: 600 }}>
                      X: {entry_point[0]}, Y: {entry_point[1]}
                    </Typography>
                  </ListItem>
                  <ListItem sx={{ py: 0.75, px: 0 }}>
                    <ListItemText primary={<Typography sx={{ fontSize: '0.8rem', color: '#94a3b8' }}>Target Center (X, Y)</Typography>} />
                    <Typography sx={{ fontSize: '0.85rem', color: '#ffffff', fontWeight: 600 }}>
                      X: {target_point[0]}, Y: {target_point[1]}
                    </Typography>
                  </ListItem>
                  <ListItem sx={{ py: 0.75, px: 0 }}>
                    <ListItemText primary={<Typography sx={{ fontSize: '0.8rem', color: '#94a3b8' }}>Skin Entry Angle</Typography>} />
                    <Typography sx={{ fontSize: '0.85rem', color: '#06b6d4', fontWeight: 700 }}>
                      {insertion_angle.toFixed(1)}°
                    </Typography>
                  </ListItem>
                  <ListItem sx={{ py: 0.75, px: 0 }}>
                    <ListItemText primary={<Typography sx={{ fontSize: '0.8rem', color: '#94a3b8' }}>Path Traversal Length</Typography>} />
                    <Typography sx={{ fontSize: '0.85rem', color: '#ffffff', fontWeight: 600 }}>
                      {(path_distance * 0.15).toFixed(1)} mm
                    </Typography>
                  </ListItem>
                  <ListItem sx={{ py: 0.75, px: 0 }}>
                    <ListItemText primary={<Typography sx={{ fontSize: '0.8rem', color: '#94a3b8' }}>Path Risk Score</Typography>} />
                    <Typography 
                      sx={{ 
                        fontSize: '0.85rem', 
                        fontWeight: 700, 
                        color: path_risk >= 40 ? '#ef4444' : (path_risk >= 15 ? '#f59e0b' : '#10b981') 
                      }}
                    >
                      {path_risk.toFixed(1)} / 100
                    </Typography>
                  </ListItem>
                </List>
              )}
            </CardContent>
          </Card>

          {/* Safety Alerts */}
          {is_untrustworthy && (
            <Alert severity="error" sx={{ borderRadius: 3, border: '1px solid #ef4444' }}>
              <AlertTitle sx={{ fontWeight: 'bold' }}>Clinical Safety Triggered</AlertTitle>
              {warning_message}
            </Alert>
          )}
        </Box>
      </Grid>
    </Grid>
  );
};

export default MedicalCanvas;
