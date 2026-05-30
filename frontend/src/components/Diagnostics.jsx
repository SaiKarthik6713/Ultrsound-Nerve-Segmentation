import React, { useState, useEffect } from 'react';
import { api } from '../utils/api';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
  Chip,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Button,
  CircularProgress,
  Alert,
  AlertTitle
} from '@mui/material';
import { 
  CheckCircle, 
  Warning, 
  Error,
  FolderOpen, 
  People,
  PhotoSizeSelectActual, 
  Refresh, 
  Analytics 
} from '@mui/icons-material';

const Diagnostics = () => {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const loadReport = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.diagnostics.getReport();
      setReport(data);
    } catch (err) {
      console.error(err);
      setError(err.message || 'Failed to fetch dataset diagnostics report.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReport();
  }, []);

  const getStatusChip = (status) => {
    if (status === 'Healthy') {
      return <Chip icon={<CheckCircle />} label="HEALTHY" color="success" />;
    } else if (status === 'Warnings Active') {
      return <Chip icon={<Warning />} label="WARNINGS" color="warning" />;
    } else {
      return <Chip icon={<Error />} label="CORRUPTED" color="error" />;
    }
  };

  if (loading && !report) {
    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', py: 8 }}>
        <CircularProgress color="info" />
        <Typography variant="body2" sx={{ color: '#94a3b8', mt: 2 }}>
          Scanning directories and verifying image-mask pairings...
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ py: 3 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 4 }}>
        <Box>
          <Typography variant="h5" sx={{ color: '#ffffff', fontWeight: 700 }}>
            Dataset Diagnostics & Integrity verification
          </Typography>
          <Typography variant="body2" sx={{ color: '#94a3b8' }}>
            Leak-proof patient-aware splits and file consistency report
          </Typography>
        </Box>
        <Button
          variant="contained"
          color="info"
          startIcon={<Refresh />}
          onClick={loadReport}
          disabled={loading}
          sx={{ textTransform: 'none', borderRadius: 2 }}
        >
          Rescan Dataset
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 4, borderRadius: 2 }}>
          <AlertTitle>Scan Failure</AlertTitle>
          {error}
        </Alert>
      )}

      {report && (
        <Grid container spacing={3}>
          {/* Health Status & Warning Logs */}
          <Grid item xs={12}>
            <Card sx={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
              <CardContent>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
                  <Typography variant="h6" sx={{ color: '#ffffff', fontWeight: 600 }}>
                    Diagnostics Overview
                  </Typography>
                  {getStatusChip(report.status)}
                </Box>

                {report.errors && report.errors.length > 0 ? (
                  <Box sx={{ mt: 2 }}>
                    {report.errors.map((err, idx) => (
                      <Alert key={idx} severity={report.status === 'Corrupted' ? 'error' : 'warning'} sx={{ mb: 1.5, borderRadius: 2 }}>
                        {err}
                      </Alert>
                    ))}
                  </Box>
                ) : (
                  <Alert severity="success" sx={{ borderRadius: 2 }}>
                    All image-mask pairings verified successfully. No orphan files detected.
                  </Alert>
                )}
                
                <Typography variant="caption" sx={{ display: 'block', mt: 3, color: '#64748b' }}>
                  Diagnostics executed at: {new Date(report.timestamp).toLocaleString()}
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          {/* Training Counter Cards */}
          <Grid item xs={12} md={6}>
            <Card sx={{ height: '100%', background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 3 }}>
                  <FolderOpen sx={{ color: '#06b6d4' }} />
                  <Typography variant="h6" sx={{ color: '#ffffff', fontWeight: 600 }}>
                    Training Directory (train/)
                  </Typography>
                </Box>
                
                <List sx={{ color: '#e2e8f0', p: 0 }}>
                  <ListItem sx={{ px: 0 }}>
                    <ListItemText primary="Total Files" secondary={`${report.train?.total_files || 0} items`} />
                  </ListItem>
                  <ListItem sx={{ px: 0 }}>
                    <ListItemText primary="Raw Ultrasound Scans (.tif)" secondary={`${report.train?.images_count || 0} images`} />
                  </ListItem>
                  <ListItem sx={{ px: 0 }}>
                    <ListItemText primary="Ground Truth Nerve Masks (_mask.tif)" secondary={`${report.train?.masks_count || 0} masks`} />
                  </ListItem>
                </List>
              </CardContent>
            </Card>
          </Grid>

          {/* Testing Counter Cards */}
          <Grid item xs={12} md={6}>
            <Card sx={{ height: '100%', background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 3 }}>
                  <FolderOpen sx={{ color: '#3b82f6' }} />
                  <Typography variant="h6" sx={{ color: '#ffffff', fontWeight: 600 }}>
                    Testing Directory (test/)
                  </Typography>
                </Box>

                <List sx={{ color: '#e2e8f0', p: 0 }}>
                  <ListItem sx={{ px: 0 }}>
                    <ListItemText primary="Total Files" secondary={`${report.test?.total_files || 0} items`} />
                  </ListItem>
                  <ListItem sx={{ px: 0 }}>
                    <ListItemText primary="Unlabeled Scans for Testing" secondary={`${report.test?.images_count || 0} images`} />
                  </ListItem>
                  <ListItem sx={{ px: 0 }}>
                    <ListItemText primary="Label Masking Availability" secondary="Masks not included (Evaluation phase only)" />
                  </ListItem>
                </List>
              </CardContent>
            </Card>
          </Grid>

          {/* Resolutions */}
          <Grid item xs={12} md={4}>
            <Card sx={{ height: '100%', background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 3 }}>
                  <PhotoSizeSelectActual sx={{ color: '#a855f7' }} />
                  <Typography variant="h6" sx={{ color: '#ffffff', fontWeight: 600 }}>
                    Ultrasound Dimensions
                  </Typography>
                </Box>

                {report.train?.resolutions && Object.keys(report.train.resolutions).length > 0 ? (
                  <List sx={{ p: 0 }}>
                    {Object.entries(report.train.resolutions).map(([res, count]) => (
                      <ListItem key={res} sx={{ px: 0 }}>
                        <ListItemText 
                          primary={
                            <Typography sx={{ color: '#ffffff', fontWeight: 500 }}>
                              {res} Resolution
                            </Typography>
                          } 
                          secondary={
                            <Typography variant="body2" sx={{ color: '#94a3b8' }}>
                              Found in {count} images (Sampled)
                            </Typography>
                          } 
                        />
                      </ListItem>
                    ))}
                  </List>
                ) : (
                  <Typography variant="body2" sx={{ color: '#94a3b8' }}>
                    No resolutions scanned.
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Grid>

          {/* Patient Split Details */}
          <Grid item xs={12} md={8}>
            <Card sx={{ height: '100%', background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: 3 }}>
              <CardContent>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 3 }}>
                  <People sx={{ color: '#eab308' }} />
                  <Typography variant="h6" sx={{ color: '#ffffff', fontWeight: 600 }}>
                    Patient-Aware Split Scheme (Leak-Proof)
                  </Typography>
                </Box>

                <Typography variant="body2" sx={{ color: '#94a3b8', mb: 3 }}>
                  Determined by patient ID grouping before scan index. Prevents scans of the same subject from being shared between training and test sets.
                </Typography>

                <Grid container spacing={2}>
                  <Grid item xs={4}>
                    <Box sx={{ p: 2, background: 'rgba(6, 182, 212, 0.05)', borderRadius: 2, border: '1px solid rgba(6, 182, 212, 0.1)' }}>
                      <Typography variant="body2" sx={{ color: '#06b6d4', fontWeight: 500 }}>
                        Train (70%)
                      </Typography>
                      <Typography variant="h5" sx={{ color: '#ffffff', fontWeight: 700, my: 0.5 }}>
                        {report.splits?.train_patients || 0}
                      </Typography>
                      <Typography variant="caption" sx={{ color: '#64748b' }}>
                        {report.splits?.train_images || 0} scans
                      </Typography>
                    </Box>
                  </Grid>

                  <Grid item xs={4}>
                    <Box sx={{ p: 2, background: 'rgba(168, 85, 247, 0.05)', borderRadius: 2, border: '1px solid rgba(168, 85, 247, 0.1)' }}>
                      <Typography variant="body2" sx={{ color: '#a855f7', fontWeight: 500 }}>
                        Validation (15%)
                      </Typography>
                      <Typography variant="h5" sx={{ color: '#ffffff', fontWeight: 700, my: 0.5 }}>
                        {report.splits?.val_patients || 0}
                      </Typography>
                      <Typography variant="caption" sx={{ color: '#64748b' }}>
                        {report.splits?.val_images || 0} scans
                      </Typography>
                    </Box>
                  </Grid>

                  <Grid item xs={4}>
                    <Box sx={{ p: 2, background: 'rgba(234, 179, 8, 0.05)', borderRadius: 2, border: '1px solid rgba(234, 179, 8, 0.1)' }}>
                      <Typography variant="body2" sx={{ color: '#eab308', fontWeight: 500 }}>
                        Test (15%)
                      </Typography>
                      <Typography variant="h5" sx={{ color: '#ffffff', fontWeight: 700, my: 0.5 }}>
                        {report.splits?.test_patients || 0}
                      </Typography>
                      <Typography variant="caption" sx={{ color: '#64748b' }}>
                        {report.splits?.test_images || 0} scans
                      </Typography>
                    </Box>
                  </Grid>
                </Grid>
                
                <Box sx={{ mt: 3, p: 2, background: 'rgba(255,255,255,0.02)', borderRadius: 2, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Typography variant="body2" sx={{ color: '#94a3b8' }}>
                    Total Unique Subjects: <strong>{report.splits?.total_patients || 0} Patients</strong>
                  </Typography>
                  <Typography variant="body2" sx={{ color: '#94a3b8' }}>
                    Total Dataset Scans: <strong>{((report.splits?.train_images || 0) + (report.splits?.val_images || 0) + (report.splits?.test_images || 0))} scans</strong>
                  </Typography>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}
    </Box>
  );
};

export default Diagnostics;
