import React, { useEffect, useState } from 'react';
import { api } from '../utils/api';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
  LinearProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  CircularProgress,
  Alert
} from '@mui/material';
import { Award, Calendar, OfflineBolt, CheckCircle } from '@mui/icons-material';

const MetricsView = () => {
  const [benchmarks, setBenchmarks] = useState([]);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const benchData = await api.metrics.getBenchmarks();
        const histData = await api.metrics.getHistory();
        setBenchmarks(benchData);
        setHistory(histData);
      } catch (err) {
        console.error('Error fetching analytics data:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', py: 8 }}>
        <CircularProgress color="info" />
        <Typography variant="body2" sx={{ color: '#94a3b8', mt: 2 }}>
          Loading clinical baseline models and scanning audits...
        </Typography>
      </Box>
    );
  }

  const formatModelName = (name) => {
    if (name === 'unet') return 'Standard U-Net';
    if (name === 'attention_unet') return 'Attention U-Net';
    if (name === 'transunet') return 'TransUNet (Transformer)';
    return name.toUpperCase();
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
      {/* 1. Research Benchmark Comparisons */}
      <Card sx={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
        <CardContent sx={{ p: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 2 }}>
            <Award sx={{ color: '#06b6d4', fontSize: 28 }} />
            <Typography variant="h6" sx={{ color: '#ffffff', fontWeight: 600 }}>
              Clinical Benchmark Comparisons
            </Typography>
          </Box>
          <Typography variant="body2" sx={{ color: '#94a3b8', mb: 4 }}>
            Comparative evaluation metrics on the test split. TransUNet achieves superior segmentation quality by leveraging global self-attention.
          </Typography>

          <Grid container spacing={3}>
            {benchmarks.map((model) => (
              <Grid item xs={12} md={4} key={model.Model}>
                <Box 
                  sx={{ 
                    p: 2.5, 
                    borderRadius: 2, 
                    border: '1px solid rgba(255, 255, 255, 0.05)', 
                    background: model.Model === 'transunet' ? 'rgba(6, 182, 212, 0.03)' : 'rgba(255, 255, 255, 0.01)'
                  }}
                >
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
                    <Typography variant="subtitle1" sx={{ color: '#ffffff', fontWeight: 700 }}>
                      {formatModelName(model.Model)}
                    </Typography>
                    {model.Model === 'transunet' && (
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, bgcolor: '#06b6d4', px: 1, py: 0.25, borderRadius: 1 }}>
                        <OfflineBolt sx={{ fontSize: 14, color: '#0f172a' }} />
                        <Typography variant="caption" sx={{ color: '#0f172a', fontWeight: 'bold' }}>
                          BEST
                        </Typography>
                      </Box>
                    )}
                  </Box>

                  {/* Dice Score Bar */}
                  <Box sx={{ mb: 2 }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                      <Typography variant="caption" sx={{ color: '#94a3b8' }}>Dice Score</Typography>
                      <Typography variant="caption" sx={{ color: '#ffffff', fontWeight: 600 }}>{(model.Dice * 100).toFixed(1)}%</Typography>
                    </Box>
                    <LinearProgress 
                      variant="determinate" 
                      value={model.Dice * 100} 
                      color={model.Model === 'transunet' ? 'info' : 'inherit'}
                      sx={{ height: 6, borderRadius: 3, bgcolor: 'rgba(255,255,255,0.05)' }}
                    />
                  </Box>

                  {/* IoU Bar */}
                  <Box sx={{ mb: 2 }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                      <Typography variant="caption" sx={{ color: '#94a3b8' }}>Mean IoU</Typography>
                      <Typography variant="caption" sx={{ color: '#ffffff', fontWeight: 600 }}>{(model.IoU * 100).toFixed(1)}%</Typography>
                    </Box>
                    <LinearProgress 
                      variant="determinate" 
                      value={model.IoU * 100} 
                      color={model.Model === 'transunet' ? 'info' : 'inherit'}
                      sx={{ height: 6, borderRadius: 3, bgcolor: 'rgba(255,255,255,0.05)' }}
                    />
                  </Box>

                  {/* Recall */}
                  <Box sx={{ mb: 1 }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                      <Typography variant="caption" sx={{ color: '#64748b' }}>Sensitivity / Recall</Typography>
                      <Typography variant="caption" sx={{ color: '#e2e8f0' }}>{(model.Recall * 100).toFixed(1)}%</Typography>
                    </Box>
                  </Box>
                  
                  {/* Inference Time */}
                  <Box sx={{ mt: 1.5, pt: 1.5, borderTop: '1px solid rgba(255,255,255,0.05)', display: 'flex', justifyContent: 'space-between' }}>
                    <Typography variant="caption" sx={{ color: '#64748b' }}>Latency</Typography>
                    <Typography variant="caption" sx={{ color: '#22c55e', fontWeight: 600 }}>{((model.Inference_Time || model["Inference Time"] || 0.05) * 1000).toFixed(0)} ms</Typography>
                  </Box>
                </Box>
              </Grid>
            ))}
          </Grid>
        </CardContent>
      </Card>

      {/* 2. Chronological Scan Analysis Log */}
      <Card sx={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
        <CardContent sx={{ p: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 2 }}>
            <Calendar sx={{ color: '#a855f7', fontSize: 28 }} />
            <Typography variant="h6" sx={{ color: '#ffffff', fontWeight: 600 }}>
              System Scanning Log History
            </Typography>
          </Box>
          <Typography variant="body2" sx={{ color: '#94a3b8', mb: 3 }}>
            Chronological audit of scans analyzed on this terminal, stored in MongoDB.
          </Typography>

          {history.length === 0 ? (
            <Alert severity="info" sx={{ borderRadius: 2 }}>
              No scans logged in database yet. Run a detection from the Upload panel.
            </Alert>
          ) : (
            <TableContainer component={Paper} sx={{ bgcolor: 'transparent', boxShadow: 'none', border: '1px solid rgba(255,255,255,0.05)' }}>
              <Table size="small">
                <TableHead sx={{ bgcolor: 'rgba(255, 255, 255, 0.02)' }}>
                  <TableRow>
                    <TableCell sx={{ color: '#94a3b8', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>Timestamp</TableCell>
                    <TableCell sx={{ color: '#94a3b8', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>Model Architecture</TableCell>
                    <TableCell sx={{ color: '#94a3b8', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>Confidence</TableCell>
                    <TableCell sx={{ color: '#94a3b8', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>Insertion Angle</TableCell>
                    <TableCell sx={{ color: '#94a3b8', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>Risk Score</TableCell>
                    <TableCell sx={{ color: '#94a3b8', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>Status</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {history.map((item, idx) => (
                    <TableRow key={idx} sx={{ '&:hover': { bgcolor: 'rgba(255,255,255,0.01)' } }}>
                      <TableCell sx={{ color: '#e2e8f0', borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                        {new Date(item.timestamp).toLocaleString()}
                      </TableCell>
                      <TableCell sx={{ color: '#e2e8f0', borderBottom: '1px solid rgba(255,255,255,0.04)', fontWeight: 600 }}>
                        {formatModelName(item.model_type)}
                      </TableCell>
                      <TableCell sx={{ 
                        borderBottom: '1px solid rgba(255,255,255,0.04)',
                        color: item.confidence_score >= 0.85 ? '#10b981' : (item.confidence_score >= 0.70 ? '#f59e0b' : '#ef4444'),
                        fontWeight: 'bold'
                      }}>
                        {(item.confidence_score * 100).toFixed(0)}%
                      </TableCell>
                      <TableCell sx={{ color: '#e2e8f0', borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                        {item.has_nerve && item.insertion_angle ? `${item.insertion_angle.toFixed(1)}°` : 'N/A'}
                      </TableCell>
                      <TableCell sx={{ color: '#e2e8f0', borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                        {item.has_nerve && item.path_risk ? `${item.path_risk.toFixed(1)}/100` : 'N/A'}
                      </TableCell>
                      <TableCell sx={{ 
                        borderBottom: '1px solid rgba(255,255,255,0.04)',
                        color: item.path_status === 'Safe Path Found' ? '#10b981' : (item.has_nerve ? '#ef4444' : '#94a3b8')
                      }}>
                        {item.path_status || (item.has_nerve ? 'No Safe Path' : 'Nerve Absent')}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};

export default MetricsView;
