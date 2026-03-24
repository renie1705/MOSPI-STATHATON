import React, { useState } from 'react';
import {
  Box,
  Paper,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Button,
  Alert,
  Divider,
  SelectChangeEvent,
  OutlinedInput,
  CircularProgress,
  Accordion,
  AccordionSummary,
  AccordionDetails,
} from '@mui/material';
import {
  FilterList as FilterIcon,
  Clear as ClearIcon,
  Send as SendIcon,
  ExpandMore as ExpandMoreIcon,
  Security as SecurityIcon,
  CheckCircle as CheckCircleIcon,
  Warning as WarningIcon,
  Block as BlockIcon,
} from '@mui/icons-material';
import axios from 'axios';

interface FilterState {
  survey: string;
  states: string[];
  ageGroup: string;
  gender: string;
  education: string;
}

interface PrivacyResponse {
  success: boolean;
  original_query: string;
  final_query: string;
  privacy_action: string;
  risk_level: string;
  reason: string;
  timestamp: string;
  metadata: {
    min_cell_count_enforced: number;
    has_aggregation: boolean;
    transformation_applied: boolean;
  };
}

const SURVEYS = [
  { id: 'PLFS_2023_24', name: 'PLFS 2023-24 (Periodic Labour Force Survey)' },
  { id: 'HCES_2022_23', name: 'HCES 2022-23 (Household Consumer Expenditure)' },
  { id: 'ASI_2022_23', name: 'ASI 2022-23 (Annual Survey of Industries)' },
  { id: 'NFHS_5', name: 'NFHS-5 (National Family Health Survey)' },
  { id: 'NSS_78', name: 'NSS 78th Round (All India Debt & Investment)' },
];

const INDIAN_STATES = [
  'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh',
  'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka',
  'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram',
  'Nagaland', 'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu',
  'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
  'Delhi', 'Jammu & Kashmir', 'Ladakh', 'Puducherry', 'Chandigarh',
  'Dadra & Nagar Haveli', 'Daman & Diu', 'Lakshadweep', 'Andaman & Nicobar',
];

const AGE_GROUPS = ['15-29', '30-44', '45-59', '60+', 'All Ages'];
const GENDERS = ['Male', 'Female', 'Other', 'All'];
const EDUCATION_LEVELS = [
  'Illiterate',
  'Primary',
  'Middle',
  'Secondary',
  'Higher Secondary',
  'Graduate',
  'Post Graduate',
  'All Levels',
];

export const VisualQueryFilters: React.FC = () => {
  const [filters, setFilters] = useState<FilterState>({
    survey: '',
    states: [],
    ageGroup: '',
    gender: '',
    education: '',
  });

  const [output, setOutput] = useState<string>('');
  const [showOutput, setShowOutput] = useState(false);
  const [loading, setLoading] = useState(false);
  const [privacyResponse, setPrivacyResponse] = useState<PrivacyResponse | null>(null);
  const [error, setError] = useState<string>('');

  const handleSurveyChange = (event: SelectChangeEvent) => {
    setFilters({ ...filters, survey: event.target.value });
  };

  const handleStateChange = (event: SelectChangeEvent<string[]>) => {
    const value = event.target.value;
    setFilters({
      ...filters,
      states: typeof value === 'string' ? value.split(',') : value,
    });
  };

  const handleAgeGroupChange = (event: SelectChangeEvent) => {
    setFilters({ ...filters, ageGroup: event.target.value });
  };

  const handleGenderChange = (event: SelectChangeEvent) => {
    setFilters({ ...filters, gender: event.target.value });
  };

  const handleEducationChange = (event: SelectChangeEvent) => {
    setFilters({ ...filters, education: event.target.value });
  };

  const handleClearFilters = () => {
    setFilters({
      survey: '',
      states: [],
      ageGroup: '',
      gender: '',
      education: '',
    });
    setOutput('');
    setShowOutput(false);
    setPrivacyResponse(null);
    setError('');
  };

  const generateSQLQuery = (): string => {
    // Generate a SQL query from the filters
    const tableName = filters.survey.toLowerCase().replace(/_/g, '_') + '.person';
    
    let whereConditions: string[] = [];
    
    if (filters.states.length > 0) {
      const statesStr = filters.states.map(s => `'${s}'`).join(', ');
      whereConditions.push(`state IN (${statesStr})`);
    }
    
    if (filters.ageGroup && filters.ageGroup !== 'All Ages') {
      const [min, max] = filters.ageGroup.replace('+', '-999').split('-').map(Number);
      if (max === 999) {
        whereConditions.push(`age >= ${min}`);
      } else {
        whereConditions.push(`age BETWEEN ${min} AND ${max}`);
      }
    }
    
    if (filters.gender && filters.gender !== 'All') {
      whereConditions.push(`gender = '${filters.gender}'`);
    }
    
    if (filters.education && filters.education !== 'All Levels') {
      whereConditions.push(`education_level = '${filters.education}'`);
    }
    
    const whereClause = whereConditions.length > 0 
      ? `WHERE ${whereConditions.join(' AND ')}`
      : '';
    
    return `SELECT person_id, age, gender, wages, education_level FROM ${tableName} ${whereClause}`;
  };

  const handleApplyFilters = async () => {
    setLoading(true);
    setError('');
    setPrivacyResponse(null);
    
    try {
      // Generate SQL query from filters
      const sqlQuery = generateSQLQuery();
      
      const queryPayload = {
        survey: filters.survey,
        filters: {
          states: filters.states,
          ageGroup: filters.ageGroup,
          gender: filters.gender,
          education: filters.education,
        },
        timestamp: new Date().toISOString(),
      };

      setOutput(JSON.stringify(queryPayload, null, 2));

      // Call backend privacy enforcement API
      const response = await axios.post<PrivacyResponse>(
        'http://localhost:5000/api/v1/query/inspect',
        {
          query: sqlQuery,
          privacy_level: 'standard',
          metadata: {
            user_id: 'ui_user',
            purpose: 'visual filter query'
          }
        },
        {
          headers: {
            'Content-Type': 'application/json',
            'X-API-Key': 'test_key_12345'
          },
          timeout: 10000
        }
      );

      setPrivacyResponse(response.data);
      setShowOutput(true);
      
    } catch (err: any) {
      console.error('Error calling privacy API:', err);
      
      if (err.code === 'ECONNREFUSED') {
        setError('Backend server is not running. Please start the FastAPI server: cd backend && python fastapi_integration.py');
      } else if (err.response) {
        setError(`API Error: ${err.response.data?.detail || err.message}`);
      } else {
        setError(`Connection Error: ${err.message}`);
      }
      
      // Show fallback JSON output
      const fallbackPayload = {
        survey: filters.survey,
        filters: {
          states: filters.states,
          ageGroup: filters.ageGroup,
          gender: filters.gender,
          education: filters.education,
        },
        timestamp: new Date().toISOString(),
        note: 'Backend privacy engine not available - showing filter JSON only'
      };
      
      setOutput(JSON.stringify(fallbackPayload, null, 2));
      setShowOutput(true);
    } finally {
      setLoading(false);
    }
  };

  const isFormValid = filters.survey !== '';

  return (
    <Box sx={{ p: 3 }}>
      {/* Header Section */}
      <Box sx={{ mb: 4 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 1 }}>
          <FilterIcon sx={{ fontSize: 32, color: 'primary.main' }} />
          <Typography variant="h4" sx={{ fontWeight: 600, color: '#003366' }}>
            Visual Query Filters
          </Typography>
        </Box>
        <Typography variant="body1" color="text.secondary">
          Build custom queries visually by selecting filters below. Choose your survey and apply demographic filters to generate structured query parameters.
        </Typography>
      </Box>

      {/* Main Filter Form */}
      <Paper
        elevation={0}
        sx={{
          p: 4,
          border: '1px solid',
          borderColor: 'divider',
          borderRadius: 2,
          mb: 3,
        }}
      >
        <Typography variant="h6" sx={{ mb: 3, color: '#003366', fontWeight: 600 }}>
          Query Configuration
        </Typography>

        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', md: 'repeat(2, 1fr)' },
            gap: 3,
          }}
        >
          {/* Survey Selection - Full Width */}
          <Box sx={{ gridColumn: { xs: '1', md: '1 / -1' } }}>
            <FormControl fullWidth required>
              <InputLabel>Select Survey</InputLabel>
              <Select
                value={filters.survey}
                onChange={handleSurveyChange}
                label="Select Survey"
                sx={{
                  '& .MuiOutlinedInput-notchedOutline': {
                    borderColor: '#003366',
                  },
                }}
              >
                <MenuItem value="">
                  <em>Choose a survey dataset</em>
                </MenuItem>
                {SURVEYS.map((survey) => (
                  <MenuItem key={survey.id} value={survey.id}>
                    {survey.name}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Box>

          {/* State Multi-Select - Full Width */}
          <Box sx={{ gridColumn: { xs: '1', md: '1 / -1' } }}>
            <FormControl fullWidth>
              <InputLabel>States/UTs</InputLabel>
              <Select
                multiple
                value={filters.states}
                onChange={handleStateChange}
                input={<OutlinedInput label="States/UTs" />}
                renderValue={(selected) => (
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                    {selected.map((value) => (
                      <Chip
                        key={value}
                        label={value}
                        size="small"
                        sx={{
                          bgcolor: '#FF6600',
                          color: 'white',
                          '& .MuiChip-deleteIcon': { color: 'white' },
                        }}
                      />
                    ))}
                  </Box>
                )}
              >
                <MenuItem value="">
                  <em>All States</em>
                </MenuItem>
                {INDIAN_STATES.map((state) => (
                  <MenuItem key={state} value={state}>
                    {state}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Box>

          {/* Age Group */}
          <FormControl fullWidth>
            <InputLabel>Age Group</InputLabel>
            <Select
              value={filters.ageGroup}
              onChange={handleAgeGroupChange}
              label="Age Group"
            >
              <MenuItem value="">
                <em>All Ages</em>
              </MenuItem>
              {AGE_GROUPS.map((age) => (
                <MenuItem key={age} value={age}>
                  {age} years
                </MenuItem>
              ))}
            </Select>
          </FormControl>

          {/* Gender */}
          <FormControl fullWidth>
            <InputLabel>Gender</InputLabel>
            <Select
              value={filters.gender}
              onChange={handleGenderChange}
              label="Gender"
            >
              <MenuItem value="">
                <em>All Genders</em>
              </MenuItem>
              {GENDERS.map((gender) => (
                <MenuItem key={gender} value={gender}>
                  {gender}
                </MenuItem>
              ))}
            </Select>
          </FormControl>

          {/* Education Level */}
          <Box sx={{ gridColumn: { xs: '1', md: '1 / -1' } }}>
            <FormControl fullWidth>
              <InputLabel>Education Level</InputLabel>
              <Select
                value={filters.education}
                onChange={handleEducationChange}
                label="Education Level"
              >
                <MenuItem value="">
                  <em>All Education Levels</em>
                </MenuItem>
                {EDUCATION_LEVELS.map((edu) => (
                  <MenuItem key={edu} value={edu}>
                    {edu}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Box>
        </Box>

        <Divider sx={{ my: 3 }} />

        {/* Action Buttons */}
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'flex-end',
            gap: 2,
            flexWrap: 'wrap',
          }}
        >
          <Button
            variant="outlined"
            startIcon={<ClearIcon />}
            onClick={handleClearFilters}
            sx={{
              borderColor: '#003366',
              color: '#003366',
              '&:hover': {
                borderColor: '#003366',
                bgcolor: 'rgba(0, 51, 102, 0.04)',
              },
            }}
          >
            Clear All
          </Button>
          <Button
            variant="contained"
            startIcon={loading ? <CircularProgress size={20} color="inherit" /> : <SendIcon />}
            onClick={handleApplyFilters}
            disabled={!isFormValid || loading}
            sx={{
              bgcolor: '#003366',
              '&:hover': { bgcolor: '#002244' },
              px: 4,
            }}
          >
            {loading ? 'Processing...' : 'Apply Filters & Check Privacy'}
          </Button>
        </Box>
      </Paper>

      {/* Error Display */}
      {error && (
        <Alert severity="error" sx={{ mt: 3 }} onClose={() => setError('')}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
            Connection Error
          </Typography>
          {error}
        </Alert>
      )}

      {/* Privacy Enforcement Results */}
      {showOutput && privacyResponse && (
        <Box sx={{ mt: 3 }}>
          {/* Privacy Action Header */}
          <Paper
            elevation={0}
            sx={{
              p: 3,
              mb: 2,
              border: '2px solid',
              borderColor: 
                privacyResponse.privacy_action === 'ALLOWED' ? 'success.main' :
                privacyResponse.privacy_action === 'AGGREGATED' ? 'warning.main' :
                'error.main',
              borderRadius: 2,
              bgcolor:
                privacyResponse.privacy_action === 'ALLOWED' ? 'success.lighter' :
                privacyResponse.privacy_action === 'AGGREGATED' ? 'warning.lighter' :
                'error.lighter',
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
              <SecurityIcon sx={{ fontSize: 36, color: '#003366' }} />
              <Box>
                <Typography variant="h5" sx={{ fontWeight: 600, color: '#003366' }}>
                  Privacy Enforcement Results
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Automatic privacy protection applied to your query
                </Typography>
              </Box>
            </Box>

            <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', mt: 2 }}>
              <Chip
                icon={
                  privacyResponse.privacy_action === 'ALLOWED' ? <CheckCircleIcon /> :
                  privacyResponse.privacy_action === 'AGGREGATED' ? <WarningIcon /> :
                  <BlockIcon />
                }
                label={`Privacy Action: ${privacyResponse.privacy_action}`}
                color={
                  privacyResponse.privacy_action === 'ALLOWED' ? 'success' :
                  privacyResponse.privacy_action === 'AGGREGATED' ? 'warning' :
                  'error'
                }
                sx={{ fontWeight: 600 }}
              />
              <Chip
                label={`Risk Level: ${privacyResponse.risk_level}`}
                color={
                  privacyResponse.risk_level === 'SAFE' ? 'success' :
                  privacyResponse.risk_level === 'UNSAFE' ? 'warning' :
                  'error'
                }
              />
              <Chip
                label={`k-anonymity: ${privacyResponse.metadata.min_cell_count_enforced} min records`}
                variant="outlined"
              />
            </Box>
          </Paper>

          {/* Reason */}
          <Alert 
            severity={
              privacyResponse.privacy_action === 'ALLOWED' ? 'success' :
              privacyResponse.privacy_action === 'AGGREGATED' ? 'warning' :
              'error'
            }
            sx={{ mb: 2 }}
          >
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 0.5 }}>
              Privacy Analysis:
            </Typography>
            {privacyResponse.reason}
          </Alert>

          {/* Query Transformation */}
          <Accordion defaultExpanded>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Typography variant="h6" sx={{ fontWeight: 600 }}>
                Original Query (Your Filters)
              </Typography>
            </AccordionSummary>
            <AccordionDetails>
              <Paper
                sx={{
                  p: 2,
                  bgcolor: '#f5f5f5',
                  border: '1px solid #ddd',
                  borderRadius: 1,
                  fontFamily: 'monospace',
                  fontSize: 13,
                  overflowX: 'auto',
                }}
              >
                <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
                  {privacyResponse.original_query}
                </pre>
              </Paper>
            </AccordionDetails>
          </Accordion>

          <Accordion defaultExpanded sx={{ mt: 2 }}>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Typography variant="h6" sx={{ fontWeight: 600 }}>
                Privacy-Safe Query (Backend Transformed)
              </Typography>
            </AccordionSummary>
            <AccordionDetails>
              <Paper
                sx={{
                  p: 2,
                  bgcolor: '#e8f5e9',
                  border: '1px solid #4caf50',
                  borderRadius: 1,
                  fontFamily: 'monospace',
                  fontSize: 13,
                  overflowX: 'auto',
                }}
              >
                <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
                  {privacyResponse.final_query}
                </pre>
              </Paper>
              
              {privacyResponse.metadata.transformation_applied && (
                <Alert severity="info" sx={{ mt: 2 }}>
                  <Typography variant="body2">
                    <strong>What Changed:</strong> The backend automatically aggregated your query to prevent
                    raw microdata exposure. COUNT(*) and GROUP BY were added to ensure k-anonymity protection.
                  </Typography>
                </Alert>
              )}
            </AccordionDetails>
          </Accordion>

          {/* Metadata */}
          <Paper elevation={0} sx={{ p: 2, mt: 2, bgcolor: '#f9f9f9', border: '1px solid #ddd' }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
              Technical Metadata
            </Typography>
            <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 1 }}>
              <Typography variant="body2">
                <strong>Has Aggregation:</strong> {privacyResponse.metadata.has_aggregation ? 'Yes' : 'No'}
              </Typography>
              <Typography variant="body2">
                <strong>Transformed:</strong> {privacyResponse.metadata.transformation_applied ? 'Yes' : 'No'}
              </Typography>
              <Typography variant="body2">
                <strong>Timestamp:</strong> {new Date(privacyResponse.timestamp).toLocaleString()}
              </Typography>
            </Box>
          </Paper>
        </Box>
      )}

      {/* Output Display - Fallback JSON */}
      {showOutput && !privacyResponse && (
        <Paper
          elevation={0}
          sx={{
            p: 3,
            mt: 3,
            border: '1px solid',
            borderColor: 'info.main',
            borderRadius: 2,
            bgcolor: 'info.lighter',
          }}
        >
          <Typography variant="h6" sx={{ mb: 2, color: '#003366', fontWeight: 600 }}>
            Filter Configuration JSON
          </Typography>
          <Paper
            sx={{
              p: 2,
              bgcolor: '#f5f5f5',
              border: '1px solid #ddd',
              borderRadius: 1,
              fontFamily: 'monospace',
              fontSize: 14,
              overflowX: 'auto',
            }}
          >
            <pre style={{ margin: 0 }}>{output}</pre>
          </Paper>
        </Paper>
      )}

      {/* Info Section */}
      <Paper
        elevation={0}
        sx={{
          p: 3,
          mt: 3,
          border: '1px solid',
          borderColor: 'info.light',
          borderRadius: 2,
          bgcolor: 'info.lighter',
        }}
      >
        <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1, color: '#003366' }}>
          ℹ️ How to Use
        </Typography>
        <Typography variant="body2" color="text.secondary" component="div">
          <ul style={{ margin: '8px 0', paddingLeft: '20px' }}>
            <li>Select a survey dataset (required)</li>
            <li>Choose one or more states/UTs to filter by geography</li>
            <li>Select demographic filters: age group, gender, education level</li>
            <li>Click "Apply Filters" to generate the query JSON</li>
            <li>The generated JSON will be sent to the backend for data retrieval</li>
          </ul>
        </Typography>
      </Paper>
    </Box>
  );
};
