import React, { useState } from 'react';
import { GoogleLogin } from '@react-oauth/google';
import { api } from '../utils/api';
import { 
  Box, 
  Card, 
  CardContent, 
  Typography, 
  Button, 
  Alert, 
  CircularProgress,
  Container,
  Divider
} from '@mui/material';
import { Shield, PlayArrow, Hub } from '@mui/icons-material';

const Login = ({ onLoginSuccess }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleGoogleSuccess = async (credentialResponse) => {
    setLoading(true);
    setError('');
    try {
      const data = await api.auth.loginWithGoogle(credentialResponse.credential);
      onLoginSuccess(data.user);
    } catch (err) {
      console.error(err);
      setError(err.message || 'Google Authentication failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setLoading(true);
    setError('');
    try {
      const mockToken = `mock_token_dev_${Math.floor(Math.random() * 100000)}`;
      const data = await api.auth.loginWithGoogle(mockToken);
      onLoginSuccess(data.user);
    } catch (err) {
      console.error(err);
      setError('Development demo login failed. Verify that MongoDB and Flask Auth Service are running.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Container maxWidth="sm">
      <Box 
        sx={{
          minHeight: '100vh',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          py: 4
        }}
      >
        <Card 
          sx={{
            width: '100%',
            maxWidth: 480,
            borderRadius: 4,
            border: '1px solid rgba(255, 255, 255, 0.08)',
            background: 'linear-gradient(135deg, rgba(30,41,59,0.7) 0%, rgba(15,23,42,0.85) 100%)',
            backdropFilter: 'blur(20px)',
            boxShadow: '0 8px 32px 0 rgba(0, 0, 0, 0.37)'
          }}
        >
          <CardContent sx={{ p: 4, textAlign: 'center' }}>
            {/* Logo */}
            <Box 
              sx={{
                width: 64,
                height: 64,
                borderRadius: '50%',
                background: 'rgba(6, 182, 212, 0.1)',
                border: '1px solid rgba(6, 182, 212, 0.3)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                mx: 'auto',
                mb: 3,
                boxShadow: '0 0 20px rgba(6, 182, 212, 0.2)'
              }}
            >
              <Shield sx={{ fontSize: 36, color: '#06b6d4' }} />
            </Box>

            <Typography 
              variant="h4" 
              component="h1" 
              sx={{ 
                fontWeight: '800', 
                color: '#ffffff',
                mb: 1,
                letterSpacing: '-0.5px'
              }}
            >
              SmartNerve AI
            </Typography>

            <Typography 
              variant="body2" 
              sx={{ 
                color: '#94a3b8', 
                mb: 4,
                lineHeight: 1.5
              }}
            >
              Ultrasound Nerve Segmentation & Safe Catheter Insertion Cockpit
            </Typography>

            <Divider sx={{ my: 3, borderColor: 'rgba(255, 255, 255, 0.08)' }} />

            {error && (
              <Alert severity="error" sx={{ mb: 3, textAlign: 'left', borderRadius: 2 }}>
                {error}
              </Alert>
            )}

            <Typography 
              variant="body2" 
              sx={{ 
                color: '#64748b', 
                mb: 4,
                textAlign: 'left'
              }}
            >
              Access the clinical pipeline using Google Single Sign-On or bypass using the offline developer bypass mode below.
            </Typography>

            {loading ? (
              <Box sx={{ py: 3 }}>
                <CircularProgress color="info" />
                <Typography variant="body2" sx={{ color: '#94a3b8', mt: 2 }}>
                  Authenticating secure clinical session...
                </Typography>
              </Box>
            ) : (
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                {/* Google Sign-in */}
                <Box 
                  sx={{ 
                    display: 'flex', 
                    justifyContent: 'center',
                    backgroundColor: '#ffffff',
                    borderRadius: '8px',
                    p: '2px',
                    border: '1px solid #dadce0',
                    width: '100%'
                  }}
                >
                  <GoogleLogin 
                    onSuccess={handleGoogleSuccess}
                    onError={() => setError('Google Sign-In failed')}
                    useOneTap
                  />
                </Box>

                <Button 
                  variant="outlined" 
                  color="info"
                  onClick={handleDemoLogin}
                  startIcon={<PlayArrow />}
                  sx={{ 
                    py: 1.5, 
                    borderRadius: 2,
                    textTransform: 'none',
                    fontWeight: 600,
                    borderColor: 'rgba(6, 182, 212, 0.3)',
                    color: '#06b6d4',
                    '&:hover': {
                      borderColor: '#06b6d4',
                      backgroundColor: 'rgba(6, 182, 212, 0.05)'
                    }
                  }}
                >
                  Instant Development Bypass (1-Click)
                </Button>
              </Box>
            )}
            
            <Typography variant="caption" sx={{ display: 'block', mt: 4, color: '#475569' }}>
              Research Prototype | Academic Clinical Engine v1.0
            </Typography>
          </CardContent>
        </Card>
      </Box>
    </Container>
  );
};

export default Login;
