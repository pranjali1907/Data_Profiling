import axios from 'axios';
import type { 
  UploadResponse, 
  JobStatus, 
  ProfilingResults, 
  SemanticMapping, 
  CleansingSuggestion, 
  DatasetPreviewResponse,
  TargetSchemaTemplate,
  SchemaMappingItem,
  MigrationGateResponse
} from '../types';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/+$/, '');

const client = axios.create({
  baseURL: API_BASE_URL,
});

export const api = {
  uploadFile: async (file: File): Promise<UploadResponse> => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await client.post<UploadResponse>('/api/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return res.data;
  },

  startAnalysis: async (filepath: string, sheetName?: string): Promise<{ job_id: string; status: string }> => {
    const res = await client.post('/api/analyze', { filepath, sheet_name: sheetName });
    return res.data;
  },

  getJobStatus: async (jobId: string): Promise<JobStatus> => {
    const res = await client.get<JobStatus>(`/api/analyze/${jobId}/status`);
    return res.data;
  },

  getProfiling: async (jobId: string): Promise<ProfilingResults> => {
    const res = await client.get<ProfilingResults>(`/api/analyze/${jobId}/profiling`);
    return res.data;
  },

  getClassification: async (jobId: string): Promise<SemanticMapping[]> => {
    const res = await client.get<SemanticMapping[]>(`/api/analyze/${jobId}/classification`);
    return res.data;
  },

  getIssues: async (jobId: string): Promise<CleansingSuggestion[]> => {
    const res = await client.get<CleansingSuggestion[]>(`/api/analyze/${jobId}/issues`);
    return res.data;
  },

  getPreview: async (jobId: string): Promise<DatasetPreviewResponse> => {
    const res = await client.get<DatasetPreviewResponse>(`/api/analyze/${jobId}/preview`);
    return res.data;
  },

  applyCleansing: async (
    jobId: string, 
    approvedIssueIds: string[], 
    rejectedIssueIds: string[]
  ): Promise<{ status: string; modified_rows_count: number; issues_resolved: number }> => {
    const res = await client.post(`/api/analyze/${jobId}/apply-cleaning`, {
      job_id: jobId,
      approved_issue_ids: approvedIssueIds,
      rejected_issue_ids: rejectedIssueIds
    });
    return res.data;
  },

  // ── STAGE 3 API METHODS ──
  getSchemaTemplates: async (): Promise<TargetSchemaTemplate[]> => {
    const res = await client.get<TargetSchemaTemplate[]>('/api/schema/templates');
    return res.data;
  },

  getSchemaMapping: async (jobId: string): Promise<{ target_schema_id: string; mappings: SchemaMappingItem[] }> => {
    const res = await client.get<{ target_schema_id: string; mappings: SchemaMappingItem[] }>(`/api/analyze/${jobId}/schema-mapping`);
    return res.data;
  },

  autoMapSchema: async (jobId: string, targetSchemaId: string): Promise<{ target_schema_id: string; mappings: SchemaMappingItem[] }> => {
    const res = await client.get<{ target_schema_id: string; mappings: SchemaMappingItem[] }>(`/api/analyze/${jobId}/auto-map/${targetSchemaId}`);
    return res.data;
  },

  saveSchemaMapping: async (jobId: string, targetSchemaId: string, mappings: SchemaMappingItem[]): Promise<{ status: string; readiness_score: number }> => {
    const res = await client.post(`/api/analyze/${jobId}/map-schema`, {
      job_id: jobId,
      target_schema_id: targetSchemaId,
      mappings: mappings
    });
    return res.data;
  },

  // ── STAGE 4 API METHODS ──
  getMigrationGate: async (jobId: string): Promise<MigrationGateResponse> => {
    const res = await client.get<MigrationGateResponse>(`/api/analyze/${jobId}/migration-gate`);
    return res.data;
  },

  getDownloadCsvUrl: (jobId: string) => `${API_BASE_URL}/api/analyze/${jobId}/download/csv`,
  getDownloadExcelUrl: (jobId: string) => `${API_BASE_URL}/api/analyze/${jobId}/download/excel`,
  getDownloadReportUrl: (jobId: string) => `${API_BASE_URL}/api/analyze/${jobId}/report`,
};
export default api;
