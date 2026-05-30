import React, { useState, useEffect, useRef } from 'react';
import { api } from '../utils/api';
import MedicalCanvas from './MedicalCanvas';
import MetricsView from './MetricsView';
import Diagnostics from './Diagnostics';
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  Tabs,
  Tab,
  Button,
  Avatar,
  IconButton,
  Grid,
  Card,
  CardContent,
  Slider,
  CircularProgress,
  Alert,
  Tooltip
} from '@mui/material';
import {
  Logout,
  CloudUpload,
  AutoMode,
  Psychology,
  MonitorHeart,
  BarChart,
  Storage,
  Tune,
  FileDownload
} from '@mui/icons-material';

const Dashboard = ({ user, onLogout }) => {
  const [activeTab, setActiveTab] = useState(0);
  const [modelType, setModelType] = useState('best'); // Default 'best' (auto-selection)
  const [selectedFile, setSelectedFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [rawResults, setRawResults] = useState(null);
  const [error, setError] = useState('');

  // Confidence Weights Configuration
  const [weights, setWeights] = useState({ w1: 0.4, w2: 0.3, w3: 0.3 });
  const saveTimeoutRef = useRef(null);

  // Load weights from MongoDB on component load
  useEffect(() => {
    const loadConfig = async () => {
      try {
        const config = await api.config.getConfidence();
        setWeights({
          w1: config.w1 ?? 0.4,
          w2: config.w2 ?? 0.3,
          w3: config.w3 ?? 0.3
        });
      } catch (err) {
        console.error('Error fetching confidence config:', err);
      }
    };
    loadConfig();
  }, []);

  // Debounced API call to save weights in MongoDB
  const saveWeightsToDB = (w1, w2, w3) => {
    if (saveTimeoutRef.current) {
      clearTimeout(saveTimeoutRef.current);
    }
    saveTimeoutRef.current = setTimeout(async () => {
      try {
        await api.config.updateConfidence(w1, w2, w3);
      } catch (err) {
        console.error('Failed to persist weights to DB:', err);
      }
    }, 800);
  };

  const handleSliderChange = (name, newValue) => {
    setWeights(prev => {
      const updated = { ...prev, [name]: newValue };
      saveWeightsToDB(updated.w1, updated.w2, updated.w3);
      return updated;
    });
  };

  // Recalculated results computed instantly on the fly based on current weight sliders
  const getRecalculatedResults = () => {
    if (!rawResults) return null;
    
    // Normalize weights to sum to 1.0 for the mathematical formula
    const sum = weights.w1 + weights.w2 + weights.w3;
    const n1 = sum > 0 ? weights.w1 / sum : 0;
    const n2 = sum > 0 ? weights.w2 / sum : 0;
    const n3 = sum > 0 ? weights.w3 / sum : 0;

    // Recalculate fused score: n1 * Softmax + n2 * TTA + n3 * Stability
    const newConfidence = n1 * rawResults.prob_confidence + n2 * rawResults.tta_confidence + n3 * rawResults.mc_confidence;
    
    // Reliability category
    let category = "Low";
    let warning_message = "";
    if (newConfidence >= 0.85) {
      category = "High";
    } else if (newConfidence >= 0.70) {
      category = "Medium";
    } else {
      category = "Low";
      warning_message = "Manual Clinical Review Recommended";
    }

    // Append path planner warning if applicable
    if (rawResults.path_status === "No Safe Catheter Path Found") {
      if (warning_message) {
        warning_message += " | No Safe Catheter Path Found";
      } else {
        warning_message = "No Safe Catheter Path Found";
      }
    }

    return {
      ...rawResults,
      confidence: newConfidence,
      category,
      is_untrustworthy: category === "Low" || rawResults.path_status === "No Safe Catheter Path Found",
      warning_message
    };
  };

  const results = getRecalculatedResults();

  // File picker handler
  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
      setError('');
      setRawResults(null);
    }
  };

  const [dragOver, setDragOver] = useState(false);
  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setSelectedFile(e.dataTransfer.files[0]);
      setError('');
      setRawResults(null);
    }
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    setLoading(true);
    setError('');
    try {
      const data = await api.inference.uploadScan(selectedFile, modelType);
      setRawResults(data);
    } catch (err) {
      console.error(err);
      setError(err.message || 'Error executing AI pipeline.');
    } finally {
      setLoading(false);
    }
  };

  const downloadReport = () => {
    if (!results) return;
    const reportData = {
      patient_info: {
        analyzed_by: user.name,
        date: new Date().toISOString()
      },
      model_metadata: {
        architecture: results.model_type,
        prediction_confidence: `${(results.confidence * 100).toFixed(2)}%`,
        category: results.category,
        is_untrustworthy: results.is_untrustworthy
      },
      catheter_stats: {
        path_status: results.path_status,
        path_distance_mm: (results.path_distance * 0.15).toFixed(2),
        path_traversal_risk: `${results.path_risk.toFixed(2)}/100`,
        skin_entry_angle_deg: `${results.insertion_angle.toFixed(2)}°`,
        entry_point: results.entry_point,
        target_nerve_point: results.target_point
      }
    };
    
    const blob = new Blob([JSON.stringify(reportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `clinical_guidance_report_${results.model_type}.json`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <Box sx={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', bgcolor: '#0f172a' }}>
      {/* App Bar Navigation */}
      <AppBar position="static" sx={{ background: 'rgba(15, 23, 42, 0.8)', backdropFilter: 'blur(10px)', borderBottom: '1px solid rgba(255, 255, 255, 0.08)' }}>
        <Toolbar sx={{ justifyContent: 'space-between' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <MonitorHeart sx={{ color: '#06b6d4', fontSize: 32 }} />
            <Typography variant="h6" sx={{ color: '#ffffff', fontWeight: 800, letterSpacing: '-0.5px' }}>
              SmartNerve AI Cockpit
            </Typography>
          </Box>

          <Tabs 
            value={activeTab} 
            onChange={(e, val) => setActiveTab(val)} 
            textColor="inherit"
            indicatorColor="info"
            sx={{
              '& .MuiTab-root': {
                textTransform: 'none',
                fontWeight: 600,
                fontSize: '0.9rem',
                minWidth: 120,
                color: '#94a3b8',
                '&.Mui-selected': { color: '#06b6d4' }
              }
            }}
          >
            <Tab icon={<Psychology />} iconPosition="start" label="Scanning Cockpit" />
            <Tab icon={<Storage />} iconPosition="start" label="Dataset Diagnostics" />
            <Tab icon={<BarChart />} iconPosition="start" label="Clinical Analytics" />
          </Tabs>

          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Box sx={{ textAlign: 'right' }}>
              <Typography variant="body2" sx={{ color: '#ffffff', fontWeight: 600 }}>{user.name}</Typography>
              <Typography variant="caption" sx={{ color: '#64748b' }}>{user.role || 'Clinician'}</Typography>
            </Box>
            <Avatar sx={{ bgcolor: '#06b6d4', fontWeight: 'bold' }}>{user.name.charAt(0)}</Avatar>
            <Tooltip title="Log Out">
              <IconButton onClick={onLogout} color="error">
                <Logout />
              </IconButton>
            </Tooltip>
          </Box>
        </Toolbar>
      </AppBar>

      {/* Main Content Area */}
      <Box sx={{ flexGrow: 1, p: 3 }}>
        {activeTab === 0 && (
          <Grid container spacing={3}>
            {/* Left Controls Card */}
            <Grid item xs={12} md={4}>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
                <Card sx={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
                  <CardContent sx={{ p: 3 }}>
                    <Typography variant="subtitle1" sx={{ color: '#ffffff', fontWeight: 700, mb: 2 }}>
                      Ultrasound Diagnostics Panel
                    </Typography>

                    {/* Model Selectors */}
                    <Box sx={{ mb: 3 }}>
                      <Typography variant="caption" sx={{ color: '#64748b', fontWeight: 'bold', mb: 1, display: 'block' }}>
                        SELECT MODEL ARCHITECTURE
                      </Typography>
                      <Grid container spacing={1}>
                        <Grid item xs={6}>
                          <Button 
                            fullWidth 
                            variant={modelType === 'best' ? 'contained' : 'outlined'} 
                            color="info" 
                            onClick={() => setModelType('best')}
                            sx={{ textTransform: 'none', borderRadius: 2, fontSize: '0.75rem', fontWeight: 600 }}
                            startIcon={<AutoMode />}
                          >
                            Auto Best
                          </Button>
                        </Grid>
                        <Grid item xs={6}>
                          <Button 
                            fullWidth 
                            variant={modelType === 'transunet' ? 'contained' : 'outlined'} 
                            color="info" 
                            onClick={() => setModelType('transunet')}
                            sx={{ textTransform: 'none', borderRadius: 2, fontSize: '0.75rem', fontWeight: 600 }}
                          >
                            TransUNet
                          </Button>
                        </Grid>
                        <Grid item xs={6}>
                          <Button 
                            fullWidth 
                            variant={modelType === 'attention_unet' ? 'contained' : 'outlined'} 
                            color="info" 
                            onClick={() => setModelType('attention_unet')}
                            sx={{ textTransform: 'none', borderRadius: 2, fontSize: '0.75rem', fontWeight: 600 }}
                          >
                            Attn U-Net
                          </Button>
                        </Grid>
                        <Grid item xs={6}>
                          <Button 
                            fullWidth 
                            variant={modelType === 'unet' ? 'contained' : 'outlined'} 
                            color="info" 
                            onClick={() => setModelType('unet')}
                            sx={{ textTransform: 'none', borderRadius: 2, fontSize: '0.75rem', fontWeight: 600 }}
                          >
                            U-Net
                          </Button>
                        </Grid>
                      </Grid>
                    </Box>

                    {/* Drag & Drop File Zone */}
                    <Box 
                      onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                      onDragLeave={() => setDragOver(false)}
                      onDrop={handleDrop}
                      sx={{
                        border: '2px dashed',
                        borderColor: dragOver ? '#06b6d4' : 'rgba(255, 255, 255, 0.1)',
                        borderRadius: 3,
                        p: 3,
                        textAlign: 'center',
                        bgcolor: dragOver ? 'rgba(6, 182, 212, 0.05)' : 'transparent',
                        transition: 'all 0.2s',
                        cursor: 'pointer',
                        mb: 3
                      }}
                    >
                      <input 
                        type="file" 
                        id="file-picker" 
                        accept=".tif,.tiff,.png,.jpg,.jpeg" 
                        onChange={handleFileChange} 
                        style={{ display: 'none' }} 
                      />
                      <label htmlFor="file-picker" style={{ cursor: 'pointer' }}>
                        <CloudUpload sx={{ fontSize: 40, color: selectedFile ? '#06b6d4' : '#64748b', mb: 1 }} />
                        <Typography variant="body2" sx={{ color: '#ffffff', fontWeight: 500 }}>
                          {selectedFile ? selectedFile.name : 'Drag & drop ultrasound scan'}
                        </Typography>
                        <Typography variant="caption" sx={{ color: '#64748b', display: 'block', mt: 0.5 }}>
                          Supports TIF, PNG, or JPG formats
                        </Typography>
                        <Button size="small" variant="contained" color="secondary" sx={{ mt: 2, textTransform: 'none', borderRadius: 1.5 }}>
                          Browse Files
                        </Button>
                      </label>
                    </Box>

                    {error && (
                      <Alert severity="error" sx={{ mb: 2, borderRadius: 2 }}>
                        {error}
                      </Alert>
                    )}

                    <Button
                      fullWidth
                      variant="contained"
                      color="info"
                      disabled={!selectedFile || loading}
                      onClick={handleAnalyze}
                      sx={{ py: 1.5, borderRadius: 2.5, fontWeight: 'bold', textTransform: 'none' }}
                    >
                      {loading ? (
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                          <CircularProgress size={20} color="inherit" />
                          <span>Processing Pipeline...</span>
                        </Box>
                      ) : (
                        'Run Diagnostics & Guidance'
                      )}
                    </Button>

                    {results && (
                      <Button
                        fullWidth
                        variant="outlined"
                        color="inherit"
                        onClick={downloadReport}
                        startIcon={<FileDownload />}
                        sx={{ mt: 1.5, py: 1.25, borderRadius: 2.5, textTransform: 'none', color: '#e2e8f0', borderColor: 'rgba(255, 255, 255, 0.15)' }}
                      >
                        Download Guidance Report
                      </Button>
                    )}
                  </CardContent>
                </Card>

                {/* Configuration Slider Card */}
                <Card sx={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
                  <CardContent sx={{ p: 3 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
                      <Tune sx={{ color: '#eab308' }} />
                      <Typography variant="subtitle2" sx={{ color: '#ffffff', fontWeight: 700 }}>
                        Confidence Estimation Controls
                      </Typography>
                    </Box>

                    <Typography variant="body2" sx={{ color: '#94a3b8', mb: 3 }}>
                      Adjust weights for fused safety confidence calculations. Changes recalculate dashboard metrics instantly.
                    </Typography>

                    {/* Weight 1 Slider */}
                    <Box sx={{ mb: 2.5 }}>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                        <Typography variant="caption" sx={{ color: '#94a3b8' }}>w1: Softmax Probability Margin</Typography>
                        <Typography variant="caption" sx={{ color: '#ffffff', fontWeight: 'bold' }}>{weights.w1.toFixed(2)}</Typography>
                      </Box>
                      <Slider 
                        value={weights.w1} 
                        onChange={(e, val) => handleSliderChange('w1', val)}
                        min={0.0} 
                        max={1.0} 
                        step={0.05} 
                        color="info"
                      />
                    </Box>

                    {/* Weight 2 Slider */}
                    <Box sx={{ mb: 2.5 }}>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                        <Typography variant="caption" sx={{ color: '#94a3b8' }}>w2: Test-Time Augmentation</Typography>
                        <Typography variant="caption" sx={{ color: '#ffffff', fontWeight: 'bold' }}>{weights.w2.toFixed(2)}</Typography>
                      </Box>
                      <Slider 
                        value={weights.w2} 
                        onChange={(e, val) => handleSliderChange('w2', val)}
                        min={0.0} 
                        max={1.0} 
                        step={0.05} 
                        color="info"
                      />
                    </Box>

                    {/* Weight 3 Slider */}
                    <Box sx={{ mb: 1 }}>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                        <Typography variant="caption" sx={{ color: '#94a3b8' }}>w3: MC Dropout Stability</Typography>
                        <Typography variant="caption" sx={{ color: '#ffffff', fontWeight: 'bold' }}>{weights.w3.toFixed(2)}</Typography>
                      </Box>
                      <Slider 
                        value={weights.w3} 
                        onChange={(e, val) => handleSliderChange('w3', val)}
                        min={0.0} 
                        max={1.0} 
                        step={0.05} 
                        color="info"
                      />
                    </Box>
                  </CardContent>
                </Card>
              </Box>
            </Grid>

            {/* Right Display Viewport */}
            <Grid item xs={12} md={8}>
              {results ? (
                <MedicalCanvas results={results} />
              ) : (
                <Card sx={{ height: '100%', minHeight: 500, display: 'flex', justifyContent: 'center', alignItems: 'center', background: 'rgba(30, 41, 59, 0.25)', border: '1px dashed rgba(255, 255, 255, 0.1)', borderRadius: 3 }}>
                  <CardContent sx={{ textAlign: 'center', maxWidth: 450 }}>
                    <MonitorHeart sx={{ fontSize: 64, color: 'rgba(255,255,255,0.06)', mb: 2 }} />
                    <Typography variant="h6" sx={{ color: '#e2e8f0', fontWeight: 600, mb: 1 }}>
                      Ultrasound Cockpit Idle
                    </Typography>
                    <Typography variant="body2" sx={{ color: '#64748b', lineHeight: 1.6 }}>
                      Please upload an ultrasound scan and click "Run Diagnostics" to launch the neural segmentation and safe catheter path planning visualizations.
                    </Typography>
                  </CardContent>
                </Card>
              )}
            </Grid>
          </Grid>
        )}

        {activeTab === 1 && <Diagnostics />}

        {activeTab === 2 && <MetricsView />}
      </Box>
    </Box>
  );
};

export default Dashboard;
