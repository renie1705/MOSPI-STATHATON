import React, { useState } from 'react';
import {
    Box,
    Card,
    CardContent,
    Typography,
    TextField,
    Button,
    Grid,
    CircularProgress,
    Alert,
    AlertTitle,
    Divider,
    Paper,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    Chip,
} from '@mui/material';
import {
    Storage,
    Search,
    Security,
    DataArray,
    CloudDownload,
    Info,
} from '@mui/icons-material';
import { govColors } from '../../theme/governmentTheme';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

export const DataGateway: React.FC = () => {
    const [resourceId, setResourceId] = useState('15560fd4-ca3a-4933-9118-2081d6d3765e');
    const [limit, setLimit] = useState(10);
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<any>(null);
    const [error, setError] = useState<string | null>(null);

    const handleFetch = async () => {
        setLoading(true);
        setError(null);
        setResult(null);

        try {
            const response = await axios.post(`${API_URL}/api/v1/gateway/fetch`, {
                resource_id: resourceId,
                limit: limit,
            });

            if (response.data.success) {
                setResult(response.data);
            } else {
                setError(response.data.error || 'Failed to fetch data');
            }
        } catch (err: any) {
            console.error('Fetch error:', err);
            setError(err.response?.data?.detail || err.message || 'An error occurred while fetching data');
        } finally {
            setLoading(false);
        }
    };

    return (
        <Box>
            <Typography variant="h4" fontWeight={700} color={govColors.primary.main} mb={1}>
                Government Data Gateway
            </Typography>
            <Typography variant="body1" color="text.secondary" mb={4}>
                Access real-time statistical datasets from India's Open Government Data (OGD) Platform through our privacy-enforcement layer.
            </Typography>

            <Box
                sx={{
                    display: 'grid',
                    gridTemplateColumns: { xs: '1fr', md: '1fr 2fr' },
                    gap: 3,
                }}
            >
                {/* Connection Panel */}
                <Box>
                    <Card sx={{ height: '100%' }}>
                        <CardContent>
                            <Typography variant="h6" fontWeight={600} mb={2} display="flex" alignItems="center">
                                <CloudDownload sx={{ mr: 1, color: govColors.primary.main }} />
                                Connect to Resource
                            </Typography>

                            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
                                <TextField
                                    label="OGD Resource ID"
                                    placeholder="e.g., 3bcefe14-23..."
                                    variant="outlined"
                                    fullWidth
                                    value={resourceId}
                                    onChange={(e) => setResourceId(e.target.value)}
                                    helperText="Enter the unique identifier from data.gov.in"
                                />

                                <TextField
                                    label="Record Limit"
                                    type="number"
                                    variant="outlined"
                                    fullWidth
                                    value={limit}
                                    onChange={(e) => setLimit(parseInt(e.target.value) || 10)}
                                    inputProps={{ min: 1, max: 100 }}
                                />

                                <Button
                                    variant="contained"
                                    size="large"
                                    startIcon={loading ? <CircularProgress size={20} color="inherit" /> : <Search />}
                                    disabled={loading || !resourceId}
                                    onClick={handleFetch}
                                    sx={{
                                        py: 1.5,
                                        backgroundColor: govColors.primary.main,
                                        '&:hover': { backgroundColor: govColors.primary.dark }
                                    }}
                                >
                                    {loading ? 'Fetching...' : 'Fetch Live Data'}
                                </Button>

                                <Alert severity="info" sx={{ mt: 2 }}>
                                    <AlertTitle sx={{ fontSize: '0.875rem', fontWeight: 600 }}>Privacy Info</AlertTitle>
                                    <Typography variant="caption">
                                        All data fetched through this gateway is automatically processed by our <strong>Live Aggregation Engine</strong> if sensitive fields are detected.
                                    </Typography>
                                </Alert>
                            </Box>
                        </CardContent>
                    </Card>
                </Box>

                {/* Results Panel */}
                <Box>
                    <Card sx={{ height: '100%', minHeight: 500 }}>
                        <CardContent>
                            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                                <Typography variant="h6" fontWeight={600} display="flex" alignItems="center">
                                    <DataArray sx={{ mr: 1, color: govColors.secondary.main }} />
                                    Data Preview
                                </Typography>
                                {result && (
                                    <Chip
                                        icon={<Security fontSize="small" />}
                                        label="Privacy Enforced"
                                        color="success"
                                        variant="outlined"
                                        size="small"
                                    />
                                )}
                            </Box>

                            {!result && !loading && !error && (
                                <Box sx={{
                                    height: 300,
                                    display: 'flex',
                                    flexDirection: 'column',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    opacity: 0.5
                                }}>
                                    <Storage sx={{ fontSize: 64, mb: 2 }} />
                                    <Typography>No data fetched yet. Enter a Resource ID and click fetch.</Typography>
                                </Box>
                            )}

                            {loading && (
                                <Box sx={{ height: 300, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                                    <CircularProgress color="primary" />
                                </Box>
                            )}

                            {error && (
                                <Alert severity="error" sx={{ mb: 2 }}>
                                    <AlertTitle>Error Accessing OGD API</AlertTitle>
                                    {error}
                                    <Typography variant="body2" sx={{ mt: 1 }}>
                                        Please verify your API key and Resource ID. Some government datasets require additional authorization.
                                    </Typography>
                                </Alert>
                            )}

                            {result && result.data && (
                                <Box>
                                    <Box sx={{ mb: 2, p: 2, bgcolor: govColors.background.grey, borderRadius: 1 }}>
                                        <Typography variant="subtitle2" color="primary">Resource Info:</Typography>
                                        <Typography variant="body2"><strong>Title:</strong> {result.data.title || 'Untitled Dataset'}</Typography>
                                        <Typography variant="body2"><strong>Source:</strong> {result.source}</Typography>
                                    </Box>

                                    <TableContainer component={Paper} variant="outlined" sx={{ maxHeight: 400 }}>
                                        <Table stickyHeader size="small">
                                            <TableHead>
                                                <TableRow>
                                                    {(result.data.field || result.data.fields || []).map((field: any) => (
                                                        <TableCell key={field.id} sx={{ fontWeight: 700, backgroundColor: govColors.background.grey }}>
                                                            {field.name || field.label || field.id}
                                                        </TableCell>
                                                    ))}
                                                </TableRow>
                                            </TableHead>
                                            <TableBody>
                                                {result.data.records && result.data.records.length > 0 ? (
                                                    result.data.records.map((record: any, idx: number) => (
                                                        <TableRow key={idx}>
                                                            {(result.data.field || result.data.fields || []).map((field: any) => (
                                                                <TableCell key={field.id}>
                                                                    {record[field.id]}
                                                                </TableCell>
                                                            ))}
                                                        </TableRow>
                                                    ))
                                                ) : (
                                                    <TableRow>
                                                        <TableCell colSpan={(result.data.field || result.data.fields || []).length} align="center">
                                                            No records found in this dataset.
                                                        </TableCell>
                                                    </TableRow>
                                                )}
                                            </TableBody>
                                        </Table>
                                    </TableContainer>

                                    <Box sx={{ mt: 2, display: 'flex', justifyContent: 'flex-end' }}>
                                        <Typography variant="caption" color="text.secondary">
                                            Showing {result.data.records?.length || 0} of {result.data.total || 0} records
                                        </Typography>
                                    </Box>
                                </Box>
                            )}
                        </CardContent>
                    </Card>
                </Box>
            </Box>
        </Box>
    );
};

export default DataGateway;
