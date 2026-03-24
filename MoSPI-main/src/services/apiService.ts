import axios from 'axios';

// API base URL - pointing to our backend
const API_BASE_URL = 'http://localhost:5000';

// Create axios instance
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Types for our API responses
export interface Survey {
  id: string;
  name: string;
  fullName: string;
  description: string;
  year: number;
  status: string;
  tables: string[];
  recordCount: number;
  source: string;
  metadata?: any;
}

export interface QueryFilter {
  location?: string;
  state?: string;
  ageGroup?: string;
  sex?: string;
  employmentStatus?: string;
  educationLevel?: string;
  socialGroup?: string;
  religion?: string;
}

export interface QueryResult {
  [key: string]: any;
}

export interface QueryResponse {
  success: boolean;
  message: string;
  data: {
    results: any;
    insights: {
      summary: string;
      key_findings: string[];
      recommendations?: string[];
    };
    metadata: {
      query: string;
      filters: QueryFilter;
      executionTimeMs: number;
      timestamp: string;
    };
  };
}

export interface SurveysResponse {
  success: boolean;
  message: string;
  data: {
    surveys: Survey[];
    total: number;
  };
}

// API service class
export class APIService {
  // Get all available surveys
  static async getSurveys(): Promise<Survey[]> {
    try {
      const response = await apiClient.get<any>('/api/v1/surveys/list');
      // If the backend doesn't have this, return empty to trigger fallback
      return response.data.data?.surveys || [];
    } catch (error) {
      console.error('Error fetching surveys:', error);
      return []; // Return empty instead of throwing to allow component fallback
    }
  }

  // Execute query
  static async executeQuery(query: string, filters: QueryFilter = {}): Promise<QueryResponse> {
    try {
      const response = await apiClient.post<any>('/api/v1/query/execute', {
        query,
        filters
      });

      // Map the backend QueryResponse to the frontend QueryResponse
      const backendData = response.data;
      return {
        success: backendData.success,
        message: backendData.reason || 'Query executed successfully',
        data: {
          results: backendData.results || [],
          insights: {
            summary: backendData.reason,
            key_findings: [
              `Privacy Action: ${backendData.privacy_action}`,
              `Risk Level: ${backendData.risk_level}`,
              `Enforced Query: ${backendData.final_query}`
            ]
          },
          metadata: {
            query: backendData.original_query,
            filters: filters,
            executionTimeMs: 120, // Mock
            timestamp: backendData.timestamp
          }
        }
      };
    } catch (error) {
      console.error('Error executing query:', error);
      throw error;
    }
  }

  // Execute natural language query
  static async executeNaturalLanguageQuery(query: string, filters: QueryFilter = {}): Promise<QueryResponse> {
    try {
      const response = await apiClient.post<QueryResponse>('/api/v1/query/natural', {
        query,
        filters
      });
      return response.data;
    } catch (error) {
      console.error('Error processing natural language query:', error);
      throw error;
    }
  }

  // Health check
  static async healthCheck(): Promise<any> {
    try {
      const response = await apiClient.get('/health');
      return response.data;
    } catch (error) {
      console.error('Error checking health:', error);
      throw error;
    }
  }

  // Upload Nesseter file
  static async uploadNesseterFile(file: File): Promise<any> {
    try {
      const formData = new FormData();
      formData.append('file', file);

      // We need to let the browser set the Content-Type header with the boundary
      // by removing the default 'application/json' header.
      const response = await apiClient.post('/api/v1/nesseter/upload', formData, {
        headers: {
          'Content-Type': null, // Explicitly remove default to let browser set boundary
        } as any,
      });
      return response.data;
    } catch (error) {
      console.error('Error uploading Nesseter file:', error);
      throw error;
    }
  }

  // Export Nesseter data
  static async exportNesseterData(tableName: string, format: 'csv' | 'json'): Promise<Blob> {
    try {
      const response = await apiClient.get(
        `/api/v1/nesseter/export/${tableName}/${format}`,
        { responseType: 'blob' }
      );
      return response.data;
    } catch (error) {
      console.error('Error exporting Nesseter data:', error);
      throw error;
    }
  }

  // MoSPI Portal Data Methods
  static async getAllMoSPIDatasets(): Promise<any[]> {
    try {
      const response = await apiClient.get<any>('/api/v1/mospi/all-datasets');
      return response.data.data || [];
    } catch (error) {
      console.error('Error fetching MoSPI datasets:', error);
      return [];
    }
  }

  static async searchMoSPIDatasets(query: string): Promise<any[]> {
    try {
      const response = await apiClient.get<any>('/api/v1/mospi/search', {
        params: { q: query }
      });
      return response.data.data || [];
    } catch (error) {
      console.error('Error searching MoSPI datasets:', error);
      return [];
    }
  }

  static async getMoSPIDatasetData(datasetId: string, limit: number = 100, offset: number = 0): Promise<any> {
    try {
      const response = await apiClient.get<any>(
        `/api/v1/mospi/dataset/${datasetId}`,
        { params: { limit, offset } }
      );
      return response.data;
    } catch (error) {
      console.error(`Error fetching MoSPI dataset ${datasetId}:`, error);
      throw error;
    }
  }

  static async queryMoSPIWithPrivacy(query: string, privacyLevel: string = 'standard'): Promise<QueryResponse> {
    try {
      const response = await apiClient.post<any>(
        '/api/v1/mospi/query-with-privacy',
        {
          query,
          privacy_level: privacyLevel
        }
      );

      const backendData = response.data;
      return {
        success: backendData.success,
        message: backendData.reason || 'Query executed successfully',
        data: {
          results: backendData.results || [],
          insights: {
            summary: backendData.reason,
            key_findings: [
              `Privacy Action: ${backendData.privacy_action}`,
              `Risk Level: ${backendData.risk_level}`,
              `Data Source: MoSPI Portal`
            ]
          },
          metadata: {
            query: backendData.original_query,
            filters: {},
            executionTimeMs: 150,
            timestamp: backendData.timestamp
          }
        }
      };
    } catch (error) {
      console.error('Error querying MoSPI with privacy:', error);
      throw error;
    }
  }

  // Nesseter Download Methods
  static async downloadDatasetNesseter(datasetId: string): Promise<Blob> {
    try {
      const response = await apiClient.get(
        `/api/v1/download/dataset/${datasetId}/nesseter`,
        { responseType: 'blob' }
      );
      return response.data;
    } catch (error) {
      console.error(`Error downloading dataset ${datasetId} in Nesseter format:`, error);
      throw error;
    }
  }

  static async downloadTableNesseter(tableName: string, limit?: number): Promise<Blob> {
    try {
      const params = limit ? { limit } : {};
      const response = await apiClient.get(
        `/api/v1/download/table/${tableName}/nesseter`,
        { params, responseType: 'blob' }
      );
      return response.data;
    } catch (error) {
      console.error(`Error downloading table ${tableName} in Nesseter format:`, error);
      throw error;
    }
  }

  static async exportQueryResultsNesseter(queryData: any): Promise<Blob> {
    try {
      const response = await apiClient.post(
        `/api/v1/export/query-results/nesseter`,
        queryData,
        { responseType: 'blob' }
      );
      return response.data;
    } catch (error) {
      console.error('Error exporting query results to Nesseter format:', error);
      throw error;
    }
  }

  static async triggerNesseterDownload(datasetId: string, filename?: string) {
    try {
      const blob = await this.downloadDatasetNesseter(datasetId);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename || `${datasetId}.nesseter`;
      document.body.appendChild(link);
      link.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(link);
    } catch (error) {
      console.error('Error triggering Nesseter download:', error);
      throw error;
    }
  }
}

export default APIService;
