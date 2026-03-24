import React, { useState, useEffect } from 'react';
import {
    Box,
    Typography,
    Card,
    CardContent,
    Button,
    LinearProgress,
    Chip,
    List,
    ListItem,
    ListItemText,
    ListItemIcon,
    Divider,
    Alert,
    Paper,
} from '@mui/material';
import {
    Security,
    ReportProblem,
    CheckCircle,
    Shield,
    Radar,
    GppMaybe,
    Lock,
    History,
    Info,
} from '@mui/icons-material';
import { govColors } from '../../theme/governmentTheme';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

interface BreachAttempt {
    id: string;
    timestamp: string;
    sourceIp: string;
    attemptType: string;
    status: 'Blocked' | 'Mitigated' | 'Monitoring';
    riskScore: number;
}

interface SecurityStatus {
    threatLevel: number;
    alerts: BreachAttempt[];
    protectionStatus: {
        kAnonymity: string;
        lDiversity: string;
        tCloseness: string;
        recordSuppression: string;
    };
}

export const SecurityMonitor: React.FC = () => {
    const [status, setStatus] = useState<SecurityStatus | null>(null);
    const [loading, setLoading] = useState(true);
    const [activeSimulation, setActiveSimulation] = useState(false);

    const fetchSecurityStatus = async () => {
        try {
            const response = await axios.get(`${API_URL}/api/v1/security/status`);
            setStatus(response.data);
        } catch (error) {
            console.error('Failed to fetch security status:', error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchSecurityStatus();
        const interval = setInterval(fetchSecurityStatus, 10000);
        return () => clearInterval(interval);
    }, []);

    const simulateBreach = async () => {
        setActiveSimulation(true);
        try {
            await axios.post(`${API_URL}/api/v1/security/simulate-breach`);
            await fetchSecurityStatus();
        } catch (error) {
            console.error('Failed to simulate breach:', error);
        } finally {
            setActiveSimulation(false);
        }
    };

    const handleLockdown = async () => {
        if (window.confirm('WARNING: This will initiate a system-wide data access lockdown. Proceed?')) {
            try {
                await axios.post(`${API_URL}/api/v1/security/lockdown`);
                await fetchSecurityStatus();
                alert('DATA ACCESS REVOKED: System in lockdown mode.');
            } catch (error) {
                console.error('Lockdown failed:', error);
            }
        }
    };

    if (loading && !status) {
        return <LinearProgress />;
    }

    const threatLevel = status?.threatLevel || 0;
    const breachAttempts = status?.alerts || [];

    return (
        <Box>
            <Box sx={{ mb: 4, display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 2 }}>
                <Box>
                    <Typography variant="h4" fontWeight={700} color={govColors.primary.main} sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                        <Security fontSize="large" color={threatLevel > 70 ? "error" : "primary"} />
                        Security & Breach Monitor
                    </Typography>
                    <Typography variant="body1" color="text.secondary">
                        Backend-connected privacy protection monitoring and threat detection
                    </Typography>
                </Box>
                <Button
                    variant="contained"
                    color="error"
                    startIcon={activeSimulation ? <Radar sx={{ animation: 'spin 2s linear infinite' }} /> : <ReportProblem />}
                    onClick={simulateBreach}
                    disabled={activeSimulation}
                    sx={{ borderRadius: 2, px: 3 }}
                >
                    {activeSimulation ? 'Analyzing Threat...' : 'Simulate Breach Attempt'}
                </Button>
            </Box>

            {/* Main Grid Layout using Box with CSS Grid */}
            <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 2fr' }, gap: 3, mb: 3 }}>
                {/* Threat Level Indicator */}
                <Card sx={{ borderTop: `4px solid ${threatLevel > 70 ? '#f44336' : '#2196f3'}` }}>
                    <CardContent>
                        <Typography variant="h6" fontWeight={600} gutterBottom>Current Threat Level</Typography>
                        <Box sx={{ mt: 3, mb: 1, textAlign: 'center' }}>
                            <Typography variant="h2" fontWeight={800} color={threatLevel > 70 ? 'error' : 'primary'}>
                                {threatLevel}%
                            </Typography>
                            <Typography variant="body2" color="text.secondary">Global Privacy Risk Index</Typography>
                        </Box>
                        <Box sx={{ width: '100%', mt: 4 }}>
                            <LinearProgress
                                variant="determinate"
                                value={threatLevel}
                                color={threatLevel > 70 ? 'error' : 'primary'}
                                sx={{ height: 10, borderRadius: 5 }}
                            />
                        </Box>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 1 }}>
                            <Typography variant="caption">Low Risk</Typography>
                            <Typography variant="caption">Critical</Typography>
                        </Box>
                    </CardContent>
                </Card>

                {/* Protection Health */}
                <Card>
                    <CardContent>
                        <Typography variant="h6" fontWeight={600} gutterBottom>Privacy Protection Health</Typography>
                        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' }, gap: 2, mt: 1 }}>
                            {[
                                { label: 'K-Anonymity Enforcement', status: status?.protectionStatus.kAnonymity || 'Active', color: 'success' },
                                { label: 'L-Diversity Index', status: status?.protectionStatus.lDiversity || 'Optimal', color: 'success' },
                                { label: 'T-Closeness Threshold', status: status?.protectionStatus.tCloseness || 'Verified', color: 'info' },
                                { label: 'Record Suppression', status: status?.protectionStatus.recordSuppression || 'Dynamic', color: 'success' },
                            ].map((stat, i) => (
                                <Paper key={i} variant="outlined" sx={{ p: 2, display: 'flex', alignItems: 'center', gap: 2, bgcolor: govColors.background.grey }}>
                                    <CheckCircle color="success" />
                                    <Box>
                                        <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>{stat.label}</Typography>
                                        <Typography variant="body2" fontWeight={600}>{stat.status}</Typography>
                                    </Box>
                                </Paper>
                            ))}
                        </Box>
                    </CardContent>
                </Card>
            </Box>

            <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '2fr 1fr' }, gap: 3 }}>
                {/* Recent Breach Attempts from Backend */}
                <Card>
                    <CardContent>
                        <Typography variant="h6" fontWeight={600} gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                            <History sx={{ color: govColors.primary.main }} />
                            Backend Security Logs (Live)
                        </Typography>
                        <List sx={{ width: '100%', mt: 1 }}>
                            {breachAttempts.map((attempt, index) => (
                                <React.Fragment key={attempt.id}>
                                    <ListItem alignItems="flex-start" sx={{ px: 0 }}>
                                        <ListItemIcon sx={{ minWidth: 45 }}>
                                            <GppMaybe color={attempt.riskScore > 80 ? 'error' : 'warning'} />
                                        </ListItemIcon>
                                        <ListItemText
                                            primary={
                                                <Box sx={{ display: 'flex', justifyContent: 'space-between', width: '100%' }}>
                                                    <Typography variant="body1" fontWeight={600}>
                                                        {attempt.attemptType}
                                                    </Typography>
                                                    <Chip
                                                        label={attempt.status}
                                                        size="small"
                                                        color={attempt.status === 'Blocked' ? 'success' : 'info'}
                                                        variant="outlined"
                                                    />
                                                </Box>
                                            }
                                            secondary={
                                                <Box sx={{ mt: 0.5 }}>
                                                    <Typography variant="body2" component="span" color="text.primary">
                                                        IP: {attempt.sourceIp}
                                                    </Typography>
                                                    {" — "}{attempt.timestamp}
                                                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 1 }}>
                                                        <Typography variant="caption">Risk Score:</Typography>
                                                        <Box sx={{ width: 100 }}>
                                                            <LinearProgress
                                                                variant="determinate"
                                                                value={attempt.riskScore}
                                                                color={attempt.riskScore > 80 ? 'error' : 'warning'}
                                                                sx={{ height: 4, borderRadius: 2 }}
                                                            />
                                                        </Box>
                                                        <Typography variant="caption" fontWeight={700}>{attempt.riskScore}</Typography>
                                                    </Box>
                                                </Box>
                                            }
                                        />
                                    </ListItem>
                                    {index < breachAttempts.length - 1 && <Divider component="li" />}
                                </React.Fragment>
                            ))}
                        </List>
                    </CardContent>
                </Card>

                {/* Breach Prevention Engine */}
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
                    <Card sx={{ bgcolor: threatLevel > 90 ? '#b71c1c' : govColors.primary.main, color: 'white', transition: 'background-color 0.5s' }}>
                        <CardContent>
                            <Typography variant="h6" fontWeight={600} mb={2} sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                <Shield />
                                Auto-Mitigation Engine
                            </Typography>
                            <Typography variant="body2" sx={{ opacity: 0.9, mb: 3 }}>
                                The backend engine monitor logs every data request. Detected pattern shifts trigger automatic k-anonymity adjustments to prevent re-identification.
                            </Typography>
                            <Alert severity={threatLevel > 90 ? "error" : "info"} sx={{ bgcolor: 'rgba(255,255,255,0.1)', color: 'white', border: '1px solid rgba(255,255,255,0.2)' }}>
                                State: <strong>{threatLevel > 90 ? "CRITICAL ALERT" : "MONITORING"}</strong>
                            </Alert>
                        </CardContent>
                    </Card>

                    <Card>
                        <CardContent>
                            <Typography variant="h6" fontWeight={600} gutterBottom>Emergency System Controls</Typography>
                            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 2 }}>
                                <Button
                                    variant="contained"
                                    color="error"
                                    fullWidth
                                    startIcon={<Lock />}
                                    onClick={handleLockdown}
                                >
                                    Initiate Global Lockdown
                                </Button>
                                <Button
                                    variant="outlined"
                                    color="primary"
                                    fullWidth
                                    startIcon={<Info />}
                                >
                                    Export Security Audit Trail
                                </Button>
                            </Box>
                        </CardContent>
                    </Card>
                </Box>
            </Box>

            <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
        </Box>
    );
};
