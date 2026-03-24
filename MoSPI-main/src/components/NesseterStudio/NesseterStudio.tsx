import React, { useState } from 'react';
import {
    Box,
    Card,
    CardContent,
    Typography,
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
    List,
    ListItem,
    ListItemText,
    ListItemIcon,
} from '@mui/material';
import {
    CloudUpload,
    Code,
    Download,
    Storage,
    CheckCircle,
    AccountTree,
    AutoGraph,
    PlayArrow,
} from '@mui/icons-material';
import { govColors } from '../../theme/governmentTheme';
import APIService from '../../services/apiService';

export const NesseterStudio: React.FC = () => {
    const [file, setFile] = useState<File | null>(null);
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<any>(null);
    const [error, setError] = useState<string | null>(null);
    const [exportLoading, setExportLoading] = useState<string | null>(null);

    const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        if (event.target.files && event.target.files[0]) {
            setFile(event.target.files[0]);
            setError(null);
        }
    };

    const handleUpload = async () => {
        if (!file) return;

        setLoading(true);
        setError(null);
        setResult(null);

        try {
            const data = await APIService.uploadNesseterFile(file);
            setResult(data);
        } catch (err: any) {
            console.error('Upload error:', err);
            setError(err.response?.data?.detail || 'Failed to process .nesseter file');
        } finally {
            setLoading(false);
        }
    };

    const handleExport = async (format: 'csv' | 'json') => {
        if (!result?.table_name) return;

        setExportLoading(format);
        try {
            const blob = await APIService.exportNesseterData(result.table_name, format);

            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `${result.table_name}.${format}`);
            document.body.appendChild(link);
            link.click();
            link.remove();
        } catch (err) {
            console.error('Export error:', err);
            alert(`Failed to export as ${format.toUpperCase()}`);
        } finally {
            setExportLoading(null);
        }
    };

    return (
        <Box>
            <Typography variant="h4" fontWeight={700} color={govColors.primary.main} mb={1}>
                Nesseter Data Studio
            </Typography>
            <Typography variant="body1" color="text.secondary" mb={4}>
                Fully automated pipeline for transforming .nesseter metadata into structured, queryable data.
            </Typography>

            <Box
                sx={{
                    display: 'grid',
                    gridTemplateColumns: { xs: '1fr', md: '1fr 2fr' },
                    gap: 3,
                }}
            >
                {/* Upload Section */}
                <Box>
                    <Card sx={{ height: '100%' }}>
                        <CardContent>
                            <Typography variant="h6" fontWeight={600} mb={3} display="flex" alignItems="center">
                                <CloudUpload sx={{ mr: 1, color: govColors.primary.main }} />
                                Upload Pipeline
                            </Typography>

                            <Box
                                sx={{
                                    border: '2px dashed',
                                    borderColor: file ? govColors.success.main : 'divider',
                                    borderRadius: 2,
                                    p: 4,
                                    textAlign: 'center',
                                    mb: 3,
                                    backgroundColor: file ? `${govColors.success.light}10` : 'transparent',
                                }}
                            >
                                <input
                                    type="file"
                                    accept=".nesseter,.nesstar"
                                    id="nesseter-upload"
                                    style={{ display: 'none' }}
                                    onChange={handleFileChange}
                                />
                                <label htmlFor="nesseter-upload">
                                    <Button variant="outlined" component="span" sx={{ mb: 1 }}>
                                        Select .nesseter File
                                    </Button>
                                </label>
                                <Typography variant="caption" display="block" color="text.secondary">
                                    {file ? file.name : 'No file selected'}
                                </Typography>
                            </Box>

                            <Button
                                variant="contained"
                                fullWidth
                                size="large"
                                startIcon={loading ? <CircularProgress size={20} color="inherit" /> : <PlayArrow />}
                                disabled={!file || loading}
                                onClick={handleUpload}
                                sx={{
                                    backgroundColor: govColors.primary.main,
                                    '&:hover': { backgroundColor: govColors.primary.dark },
                                }}
                            >
                                {loading ? 'Processing Pipeline...' : 'Run Automated Pipeline'}
                            </Button>

                            {error && (
                                <Alert severity="error" sx={{ mt: 2 }}>
                                    <AlertTitle>Pipeline Error</AlertTitle>
                                    {error}
                                </Alert>
                            )}

                            {result && (
                                <Box sx={{ mt: 3 }}>
                                    <Typography variant="subtitle2" fontWeight={600} mb={1}>
                                        System Status
                                    </Typography>
                                    <List dense>
                                        <ListItem>
                                            <ListItemIcon><CheckCircle color="success" fontSize="small" /></ListItemIcon>
                                            <ListItemText primary="Decoded & Parsed" />
                                        </ListItem>
                                        <ListItem>
                                            <ListItemIcon><CheckCircle color="success" fontSize="small" /></ListItemIcon>
                                            <ListItemText primary="Auto-Structured" />
                                        </ListItem>
                                        <ListItem>
                                            <ListItemIcon><CheckCircle color="success" fontSize="small" /></ListItemIcon>
                                            <ListItemText primary="SQL Table Created" />
                                        </ListItem>
                                    </List>
                                </Box>
                            )}
                        </CardContent>
                    </Card>
                </Box>

                {/* Results Section */}
                <Box>
                    <Card sx={{ height: '100%', minHeight: 600 }}>
                        <CardContent>
                            {!result && !loading && (
                                <Box
                                    sx={{
                                        height: 500,
                                        display: 'flex',
                                        flexDirection: 'column',
                                        alignItems: 'center',
                                        justifyContent: 'center',
                                        opacity: 0.5,
                                    }}
                                >
                                    <AutoGraph sx={{ fontSize: 64, mb: 2 }} />
                                    <Typography variant="h6">Pipeline Results Placeholder</Typography>
                                    <Typography variant="body2">Structure, SQL, and Preview will appear here after processing.</Typography>
                                </Box>
                            )}

                            {loading && (
                                <Box sx={{ height: 500, display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'center', justifyContent: 'center' }}>
                                    <Box sx={{ textAlign: 'center' }}>
                                        <CircularProgress size={60} />
                                        <Typography sx={{ mt: 2 }} color="text.secondary">
                                            Executing Structure Analysis Engine...
                                        </Typography>
                                    </Box>
                                </Box>
                            )}

                            {result && (
                                <Box>
                                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
                                        <Typography variant="h6" fontWeight={600} display="flex" alignItems="center">
                                            <AccountTree sx={{ mr: 1, color: govColors.secondary.main }} />
                                            Structure Analysis: {result.structure_type}
                                        </Typography>
                                        <Box sx={{ display: 'flex', gap: 1 }}>
                                            <Button
                                                variant="outlined"
                                                size="small"
                                                startIcon={exportLoading === 'csv' ? <CircularProgress size={16} /> : <Download />}
                                                onClick={() => handleExport('csv')}
                                                disabled={!!exportLoading}
                                            >
                                                Export CSV
                                            </Button>
                                            <Button
                                                variant="outlined"
                                                size="small"
                                                startIcon={exportLoading === 'json' ? <CircularProgress size={16} /> : <Download />}
                                                onClick={() => handleExport('json')}
                                                disabled={!!exportLoading}
                                            >
                                                Export JSON
                                            </Button>
                                        </Box>
                                    </Box>

                                    <Grid container spacing={2} sx={{ mb: 4 }}>
                                        <Grid size={{ xs: 12, sm: 4 }}>
                                            <Paper variant="outlined" sx={{ p: 2, textAlign: 'center', bgcolor: `${govColors.primary.main}10` }}>
                                                <Typography variant="caption" color="text.secondary">Total Records</Typography>
                                                <Typography variant="h4" fontWeight={700} color="primary">
                                                    {result.row_count?.toLocaleString() || '0'}
                                                </Typography>
                                            </Paper>
                                        </Grid>
                                        <Grid size={{ xs: 12, sm: 4 }}>
                                            <Paper variant="outlined" sx={{ p: 2, textAlign: 'center', bgcolor: `${govColors.secondary.main}10` }}>
                                                <Typography variant="caption" color="text.secondary">Data Columns</Typography>
                                                <Typography variant="h4" fontWeight={700} color="secondary">
                                                    {result.column_count || '0'}
                                                </Typography>
                                            </Paper>
                                        </Grid>
                                        <Grid size={{ xs: 12, sm: 4 }}>
                                            <Paper variant="outlined" sx={{ p: 2, textAlign: 'center', bgcolor: `${govColors.success.main}10` }}>
                                                <Typography variant="caption" color="text.secondary">SQL Table</Typography>
                                                <Typography variant="body1" fontWeight={700} sx={{ mt: 1, wordBreak: 'break-all', color: 'success.main' }}>
                                                    {result.table_name}
                                                </Typography>
                                            </Paper>
                                        </Grid>
                                    </Grid>

                                    <Divider sx={{ my: 3 }} />

                                    <Typography variant="subtitle1" fontWeight={600} mb={1} display="flex" alignItems="center">
                                        <Storage sx={{ mr: 1, fontSize: 20 }} /> Data Preview
                                    </Typography>
                                    <TableContainer component={Paper} variant="outlined" sx={{ maxHeight: 300, mb: 4 }}>
                                        <Table size="small" stickyHeader>
                                            <TableHead>
                                                <TableRow>
                                                    {Object.keys(result.preview[0] || {}).map((col) => (
                                                        <TableCell key={col} sx={{ fontWeight: 700, bgcolor: govColors.background.grey }}>
                                                            {col}
                                                        </TableCell>
                                                    ))}
                                                </TableRow>
                                            </TableHead>
                                            <TableBody>
                                                {result.preview.map((row: any, i: number) => (
                                                    <TableRow key={i}>
                                                        {Object.values(row).map((val: any, j: number) => (
                                                            <TableCell key={j}>{String(val)}</TableCell>
                                                        ))}
                                                    </TableRow>
                                                ))}
                                            </TableBody>
                                        </Table>
                                    </TableContainer>

                                    <Typography variant="subtitle1" fontWeight={600} mb={1} display="flex" alignItems="center">
                                        <Code sx={{ mr: 1, fontSize: 20 }} /> Auto-Generated SQL Analysis
                                    </Typography>
                                    <Box
                                        sx={{
                                            display: 'grid',
                                            gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' },
                                            gap: 2,
                                        }}
                                    >
                                        {result.analysis_queries.map((q: any, i: number) => (
                                            <Box key={i}>
                                                <Paper sx={{ p: 2, bgcolor: '#f8f9fa', border: '1px solid #e9ecef' }}>
                                                    <Typography variant="caption" fontWeight={700} color="primary" sx={{ display: 'block', mb: 0.5 }}>
                                                        {q.name}
                                                    </Typography>
                                                    <Typography
                                                        variant="body2"
                                                        sx={{
                                                            fontFamily: 'monospace',
                                                            p: 1,
                                                            bgcolor: '#2d3436',
                                                            color: '#fab1a0',
                                                            borderRadius: 1,
                                                            fontSize: '0.75rem',
                                                            overflowX: 'auto',
                                                        }}
                                                    >
                                                        {q.sql}
                                                    </Typography>
                                                </Paper>
                                            </Box>
                                        ))}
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

export default NesseterStudio;
