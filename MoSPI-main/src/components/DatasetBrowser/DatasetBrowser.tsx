import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Chip,
  Button,
  TextField,
  InputAdornment,
  Alert,
  AlertTitle,
  Tabs,
  Tab,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  ListItemSecondaryAction,
  IconButton,
  Divider,
  Avatar,
  Tooltip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  CircularProgress,
} from '@mui/material';
import {
  Search,
  FilterList,
  Download,
  Visibility,
  QueryBuilder,
  Home as HomeIcon,
  Timeline,
  DataUsage,
  Business,
  Factory,
  BarChart,
  History,
  AccountBalance,
  LocalHospital,
  Close,
  TableRows,
} from '@mui/icons-material';
import { govColors } from '../../theme/governmentTheme';
import APIService from '../../services/apiService';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

// Mock survey data based on real data.gov.in sectors
const surveyCategories = [
  {
    id: 'industries',
    name: 'Industries',
    icon: <Factory />,
    color: govColors.primary.main,
    count: 4500,
    description: 'Industrial production, establishment directories, and export-import data',
  },
  {
    id: 'statistics',
    name: 'Statistics',
    icon: <BarChart />,
    color: govColors.secondary.main,
    count: 12000,
    description: 'Demographic indicators, economic surveys, and administrative statistics',
  },
  {
    id: 'rural',
    name: 'Rural Development',
    icon: <HomeIcon />,
    color: govColors.success.main,
    count: 1800,
    description: 'MGNREGS, rural livelihood missions, and village infrastructure',
  },
  {
    id: 'health',
    name: 'Health & Family Welfare',
    icon: <LocalHospital />,
    color: govColors.info.main,
    count: 2400,
    description: 'Health facilities, prevalence data, and family health surveys',
  },
  {
    id: 'corporate',
    name: 'Corporate Affairs',
    icon: <Business />,
    color: govColors.government.gold,
    count: 950,
    description: 'Company master data, LLP registrations, and filings',
  },
  {
    id: 'finance',
    name: 'Finance',
    icon: <AccountBalance />,
    color: govColors.warning.main,
    count: 1200,
    description: 'Government expenditure, banking indicators, and fiscal data',
  },
];

const featuredSurveys = [
  {
    id: 'shg-2026',
    name: 'Village-wise Self Help Group (SHG) and Members Count',
    description: 'Comprehensive count of rural SHGs and membership distribution across villages',
    category: 'Rural Development',
    status: 'Live',
    records: '640K',
    lastUpdated: '2026-02-03',
    size: '120 MB',
    access: 'Public',
    downloads: '15.4K',
    source: 'data.gov.in',
  },
  {
    id: 'corporate-master',
    name: 'Company Master Data',
    description: 'Detailed master records for registered companies including status and capital',
    category: 'Corporate Affairs',
    status: 'Updated',
    records: '1.2M',
    lastUpdated: '2025-11-14',
    size: '850 MB',
    access: 'Public',
    downloads: '45.2K',
    source: 'data.gov.in',
  },
  {
    id: 'hiv-prevalence',
    name: 'State/UT-wise HIV Prevalence Indicators',
    description: 'Historical and projected prevalence data across different population groups',
    category: 'Health & Family Welfare',
    status: 'Available',
    records: '45K',
    lastUpdated: '2025-08-22',
    size: '15 MB',
    access: 'Public',
    downloads: '5.6K',
    source: 'data.gov.in',
  },
  {
    id: 'mgnregs-2025',
    name: 'MGNREGS Works Completed and Fund Released (2024-25)',
    description: 'Real-time tracking of employment scheme execution and financial disbursements',
    category: 'Rural Development',
    status: 'Live',
    records: '2.1M',
    lastUpdated: '2025-01-31',
    size: '1.4 GB',
    access: 'Public',
    downloads: '28.9K',
    source: 'data.gov.in',
  },
];

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`tabpanel-${index}`}
      aria-labelledby={`tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ py: 3 }}>{children}</Box>}
    </div>
  );
}

export const DatasetBrowser: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);

  // Real datasets from backend
  const [liveSurveys, setLiveSurveys] = useState<any[]>([]);
  const [isLoadingLive, setIsLoadingLive] = useState(true);

  // Preview Modal State
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewData, setPreviewData] = useState<any>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [selectedSurveyName, setSelectedSurveyName] = useState('');

  useEffect(() => {
    const fetchLiveSurveys = async () => {
      setIsLoadingLive(true);
      
      try {
        // Create axios instances with short timeouts (2 seconds)
        const fastAxios = axios.create({ timeout: 2000 });
        
        // Try all endpoints in parallel with Promise.race - use first one that responds
        const requests = [
          fastAxios.get(`${API_URL}/api/v1/mospi/all-datasets`).then(r => {
            if (r.data.success && r.data.data) return r.data.data;
            throw new Error('Invalid response format');
          }),
          fastAxios.get(`${API_URL}/api/datasets`).then(r => {
            if (r.data.success && r.data.data) return r.data.data;
            if (r.data.datasets) return r.data.datasets;
            throw new Error('Invalid response format');
          }),
          fastAxios.get(`${API_URL}/api/v1/surveys/list`).then(r => {
            if (r.data.success) return r.data.data.surveys;
            throw new Error('Invalid response format');
          })
        ];
        
        // Race to get the fastest response (2 second timeout)
        const timeoutPromise = new Promise((_, reject) => 
          setTimeout(() => reject(new Error('Timeout')), 2500)
        );
        
        try {
          const data = await Promise.race([...requests, timeoutPromise]);
          if (data && data.length > 0) {
            setLiveSurveys(data);
            setIsLoadingLive(false);
            return;
          }
        } catch (raceError) {
          console.warn('All API endpoints timed out or failed, using featured surveys', raceError);
        }
      } catch (error) {
        console.error('Error fetching surveys:', error);
      }
      
      // Fallback: Use featured surveys instantly when APIs fail/timeout
      setLiveSurveys(featuredSurveys);
      setIsLoadingLive(false);
    };
    
    fetchLiveSurveys();
  }, []);

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'active':
      case 'live':
        return 'success';
      case 'available':
      case 'updated':
        return 'primary';
      case 'pending':
        return 'warning';
      default:
        return 'default';
    }
  };

  const getCategoryIcon = (category: string) => {
    const cat = surveyCategories.find(c => c.name === category);
    return cat ? cat.icon : <DataUsage />;
  };

  const handlePreview = async (survey: any) => {
    setSelectedSurveyName(survey.name || survey.fullName);
    setPreviewOpen(true);
    setPreviewLoading(true);
    setPreviewData(null);

    // If it's a mock survey (from featuredSurveys), we don't have real data to fetch
    // unless we mock it too.
    if (survey.id.startsWith('shg-') || survey.id === 'corporate-master' || survey.id === 'hiv-prevalence' || survey.id === 'mgnregs-2025') {
      // Mock response for featured surveys
      setTimeout(() => {
        setPreviewData({
          columns: [
            { id: 'id', name: 'Record ID' },
            { id: 'state', name: 'State' },
            { id: 'district', name: 'District' },
            { id: 'value', name: 'Measure Value' },
            { id: 'status', name: 'Status' }
          ],
          records: Array.from({ length: 10 }).map((_, i) => ({
            id: `REC-${1000 + i}`,
            state: ['Tamil Nadu', 'Kerala', 'Karnataka', 'Maharashtra'][i % 4],
            district: `District ${Math.floor(Math.random() * 20) + 1}`,
            value: (Math.random() * 1000).toFixed(2),
            status: 'Verified'
          })),
          total: 15400
        });
        setPreviewLoading(false);
      }, 800);
      return;
    }

    try {
      // Try to get sample data from the new endpoint
      const tableId = survey.id || (survey.tables && survey.tables[0]);
      if (tableId) {
        try {
          // Try new sample endpoint first
          const sampleResponse = await axios.get(`${API_URL}/api/datasets/${tableId}/sample?limit=10`);
          if (sampleResponse.data.success && sampleResponse.data.data.samples) {
            const samples = sampleResponse.data.data.samples;
            const columns = survey.variables ? survey.variables.map((v: string) => ({ id: v, name: v })) : 
              Object.keys(samples[0] || {}).map(k => ({ id: k, name: k }));
            setPreviewData({
              columns: columns,
              records: samples,
              total: survey.recordCount || samples.length
            });
            setPreviewLoading(false);
            return;
          }
        } catch (sampleError) {
          console.log('Sample endpoint not available, trying preview endpoint...');
        }

        // Fallback to preview endpoint
        const response = await axios.get(`${API_URL}/api/v1/surveys/preview/${tableId}`);
        if (response.data.success) {
          setPreviewData(response.data);
        }
      } else {
        throw new Error("No table ID found for this survey");
      }
    } catch (error) {
      console.error('Failed to fetch preview:', error);
      setPreviewData({ error: 'Failed to load preview data. The dataset might still be processing.' });
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleDownloadNesseter = async (datasetId: string) => {
    try {
      setPreviewLoading(true);
      console.log(`Downloading dataset ${datasetId} in Nesseter format...`);
      
      // Use the API service to download
      await APIService.triggerNesseterDownload(datasetId, `${datasetId}.nesseter`);
      
      // Show success message
      alert(`✓ Successfully downloaded ${datasetId}.nesseter`);
    } catch (error) {
      console.error('Failed to download Nesseter file:', error);
      alert('Failed to download Nesseter file. Please try again.');
    } finally {
      setPreviewLoading(false);
      setPreviewOpen(false);
    }
  };

  const displaySurveys = liveSurveys.length > 0 ? [...liveSurveys, ...featuredSurveys] : featuredSurveys;

  return (
    <Box>
      {/* Header Alert */}
      <Alert
        severity="info"
        sx={{
          mb: 3,
          backgroundColor: govColors.government.lightBlue,
          border: `1px solid ${govColors.primary.main}`,
        }}
      >
        <AlertTitle sx={{ fontWeight: 600 }}>
          Statistical Survey Repository
        </AlertTitle>
        Browse and access India's comprehensive microdata from across all government sectors.
        Recent updates found as of <strong>February 2026</strong> are now synchronized.
      </Alert>

      {/* Search and Filter */}
      <Card sx={{ mb: 3 }}>
        <CardContent sx={{ pb: 2 }}>
          <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
            <TextField
              placeholder="Search surveys, datasets, or keywords..."
              variant="outlined"
              size="medium"
              fullWidth
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <Search color="action" />
                  </InputAdornment>
                ),
              }}
            />
            <Button
              variant="outlined"
              startIcon={<FilterList />}
              sx={{ minWidth: 120 }}
            >
              Filters
            </Button>
          </Box>

          <Typography variant="body2" color="text.secondary">
            Showing {displaySurveys.length} surveys from Official Government Repositories
          </Typography>
        </CardContent>
      </Card>

      {/* Navigation Tabs */}
      <Box sx={{ borderBottom: 1, borderColor: 'divider', mb: 3 }}>
        <Tabs value={tabValue} onChange={handleTabChange} aria-label="survey browser tabs">
          <Tab label="Explore Datasets" />
          <Tab label="Browse by Sector" />
          <Tab label="Recent Synchronization" />
        </Tabs>
      </Box>

      {/* Tab Content */}
      <TabPanel value={tabValue} index={0}>
        {/* All Surveys */}
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          {isLoadingLive ? (
            <Box sx={{ py: 10, textAlign: 'center' }}>
              <CircularProgress />
              <Typography sx={{ mt: 2 }} color="text.secondary">Connecting to Data Repositories...</Typography>
            </Box>
          ) : displaySurveys.filter(s =>
            s.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
            s.description?.toLowerCase().includes(searchQuery.toLowerCase()) ||
            s.category?.toLowerCase().includes(searchQuery.toLowerCase())
          ).map((survey) => (
            <Card key={survey.id} sx={{ '&:hover': { boxShadow: 4 }, transition: 'box-shadow 0.2s' }}>
              <CardContent>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 2 }}>
                  <Box sx={{ flex: 1 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                      <Avatar
                        sx={{
                          width: 40,
                          height: 40,
                          backgroundColor: `${govColors.primary.main}20`,
                          color: govColors.primary.main,
                          mr: 2,
                        }}
                      >
                        {getCategoryIcon(survey.category || 'Statistics')}
                      </Avatar>
                      <Box>
                        <Typography variant="h6" fontWeight={600}>
                          {survey.name || survey.fullName}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          {survey.description}
                        </Typography>
                      </Box>
                    </Box>
                  </Box>
                  <Box sx={{ display: 'flex', gap: 1 }}>
                    <Chip
                      label={survey.status}
                      color={getStatusColor(survey.status) as any}
                      size="small"
                    />
                    <Chip
                      label={survey.access || 'Public'}
                      variant="outlined"
                      size="small"
                    />
                    <Chip
                      label={survey.source || 'MoSPI'}
                      size="small"
                      sx={{ bgcolor: `${govColors.primary.main}10`, color: govColors.primary.main, fontWeight: 600 }}
                    />
                  </Box>
                </Box>

                <Box sx={{ display: 'flex', gap: 4, mb: 2, flexWrap: 'wrap' }}>
                  <Box>
                    <Typography variant="caption" color="text.secondary">Records</Typography>
                    <Typography variant="body2" fontWeight={600}>{survey.records || survey.recordCount || 'N/A'}</Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">Size</Typography>
                    <Typography variant="body2" fontWeight={600}>{survey.size || 'Varies'}</Typography>
                  </Box>
                  <Box>
                    <Typography variant="caption" color="text.secondary">Last Updated</Typography>
                    <Typography variant="body2" fontWeight={600}>{survey.lastUpdated || survey.year || '2024'}</Typography>
                  </Box>
                </Box>

                <Divider sx={{ my: 2 }} />

                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Chip
                    label={survey.category || 'Statistics'}
                    variant="outlined"
                    size="small"
                    icon={getCategoryIcon(survey.category || 'Statistics')}
                  />
                  <Box sx={{ display: 'flex', gap: 1 }}>
                    <Tooltip title="Preview Dataset">
                      <IconButton size="small" color="primary" onClick={() => handlePreview(survey)}>
                        <Visibility />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Build Query">
                      <IconButton size="small" color="secondary">
                        <QueryBuilder />
                      </IconButton>
                    </Tooltip>
                    <Button
                      variant="contained"
                      size="small"
                      startIcon={<Download />}
                      sx={{ textTransform: 'none' }}
                      component="a"
                      href={`${API_URL}/api/v1/nesseter/export/${survey.id}/csv`}
                      onClick={(e) => {
                        console.log(`Downloading CSV for ${survey.id}...`);
                      }}
                      download
                    >
                      Access Data
                    </Button>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          ))}
        </Box>
      </TabPanel>

      {/* Preview Dialog */}
      <Dialog
        open={previewOpen}
        onClose={() => setPreviewOpen(false)}
        maxWidth="lg"
        fullWidth
        PaperProps={{ sx: { minHeight: '60vh' } }}
      >
        <DialogTitle sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <TableRows color="primary" />
            <Typography variant="h6" fontWeight={700}>Data Preview: {selectedSurveyName}</Typography>
          </Box>
          <IconButton onClick={() => setPreviewOpen(false)}><Close /></IconButton>
        </DialogTitle>
        <DialogContent dividers>
          {previewLoading ? (
            <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', py: 10 }}>
              <CircularProgress />
              <Typography sx={{ mt: 2 }}>Fetching sample records...</Typography>
            </Box>
          ) : previewData?.error ? (
            <Alert severity="warning">{previewData.error}</Alert>
          ) : previewData ? (
            <Box>
              <Alert severity="success" sx={{ mb: 3 }}>
                Showing a sample of <strong>{previewData.records.length}</strong> records from a total of <strong>{previewData.total.toLocaleString()}</strong> rows.
              </Alert>
              <TableContainer component={Paper} variant="outlined">
                <Table stickyHeader size="small">
                  <TableHead>
                    <TableRow>
                      {previewData.columns.map((col: any) => (
                        <TableCell key={col.id} sx={{ fontWeight: 700, bgcolor: govColors.background.grey }}>
                          {col.name}
                        </TableCell>
                      ))}
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {previewData.records.map((row: any, idx: number) => (
                      <TableRow key={idx}>
                        {previewData.columns.map((col: any) => (
                          <TableCell key={col.id}>
                            {String(row[col.id] || '')}
                          </TableCell>
                        ))}
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </Box>
          ) : (
            <Typography color="text.secondary">No preview available for this dataset.</Typography>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={() => setPreviewOpen(false)}>Close Preview</Button>
          <Button 
            variant="contained" 
            startIcon={<Download />}
            onClick={() => handleDownloadNesseter(previewData?.dataset_id || selectedSurveyName)}
            sx={{ backgroundColor: govColors.primary.main }}
          >
            Download as Nesseter
          </Button>
          <Button variant="outlined" startIcon={<Download />}>Standard Download</Button>
        </DialogActions>
      </Dialog>

      <TabPanel value={tabValue} index={1}>
        {/* Browse by Category */}
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, mb: 3 }}>
          {surveyCategories.map((category) => (
            <Card
              key={category.id}
              sx={{
                minWidth: 300,
                flex: 1,
                cursor: 'pointer',
                border: selectedCategory === category.id ? `2px solid ${category.color}` : 'none',
                '&:hover': {
                  boxShadow: 4,
                  transform: 'translateY(-2px)',
                  transition: 'all 0.2s ease-in-out'
                }
              }}
              onClick={() => setSelectedCategory(category.id)}
            >
              <CardContent sx={{ textAlign: 'center', py: 3 }}>
                <Box
                  sx={{
                    width: 64,
                    height: 64,
                    borderRadius: 2,
                    backgroundColor: `${category.color}20`,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: category.color,
                    margin: '0 auto 16px',
                  }}
                >
                  {React.cloneElement(category.icon, { sx: { fontSize: 32 } })}
                </Box>
                <Typography variant="h6" fontWeight={600} mb={1}>
                  {category.name}
                </Typography>
                <Typography variant="body2" color="text.secondary" mb={2}>
                  {category.description}
                </Typography>
                <Chip
                  label={`${category.count} surveys`}
                  size="small"
                  sx={{
                    backgroundColor: `${category.color}20`,
                    color: category.color,
                    fontWeight: 600
                  }}
                />
              </CardContent>
            </Card>
          ))}
        </Box>
      </TabPanel>

      <TabPanel value={tabValue} index={2}>
        {/* Recent Updates */}
        <Card>
          <CardContent>
            <Typography variant="h6" fontWeight={600} mb={2}>
              Recently Synchronized Survey Metadata
            </Typography>
            <List>
              {displaySurveys
                .sort((a: any, b: any) => {
                  const dateA = new Date(a.lastUpdated || a.year || '2024').getTime();
                  const dateB = new Date(b.lastUpdated || b.year || '2024').getTime();
                  return dateB - dateA;
                })
                .slice(0, 10)
                .map((survey, index) => (
                  <React.Fragment key={survey.id}>
                    <ListItem>
                      <ListItemIcon>
                        <Avatar
                          sx={{
                            width: 32,
                            height: 32,
                            backgroundColor: `${govColors.primary.main}20`,
                            color: govColors.primary.main,
                          }}
                        >
                          <Timeline fontSize="small" />
                        </Avatar>
                      </ListItemIcon>
                      <ListItemText
                        primary={survey.name || survey.fullName}
                        secondary={`Updated: ${survey.lastUpdated || survey.year || '2024'} • ${survey.records || survey.recordCount || 'N/A'} records`}
                      />
                      <ListItemSecondaryAction>
                        <Tooltip title="Preview Dataset">
                          <IconButton edge="end" onClick={() => handlePreview(survey)}>
                            <Visibility />
                          </IconButton>
                        </Tooltip>
                      </ListItemSecondaryAction>
                    </ListItem>
                    {index < 9 && index < displaySurveys.length - 1 && <Divider />}
                  </React.Fragment>
                ))}
            </List>
          </CardContent>
        </Card>
      </TabPanel>
    </Box>
  );
};

export default DatasetBrowser;
