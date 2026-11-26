export interface JobSummary {
  total_columns: number;
  classified_columns: number;
  low_confidence_columns: number;
  total_anomalies: number;
  high_severity: number;
  medium_severity: number;
  low_severity: number;
}

export interface JobMetrics {
  dataset_size_rows: number;
  dataset_size_cols: number;
  classification_time_s: number;
  anomaly_time_s: number;
  total_stage2_time_s: number;
  low_confidence_count: number;
}

export interface ColumnProfile {
  column: string;
  pandas_dtype: string;
  logical_type: string;
  total_values: number;
  missing_values: number;
  missing_percentage: number;
  unique_values: number;
  sample_values: string[];
  min_value: string;
  max_value: string;
  mean: string;
  median: string;
  std_dev: string;
}

export interface ProfilingResults {
  rows: number;
  columns: number;
  duplicate_rows: number;
  total_missing_values: number;
  quality_score: number;
  initial_quality_score?: number;
  has_applied_cleansing?: boolean;
  column_profiles: ColumnProfile[];
  anomalies: Anomaly[];
}

export interface SemanticMapping {
  column: string;
  predicted_type: string;
  confidence: number;
  status: 'ML-Classified' | 'Rule-Based' | 'Needs Review';
  raw_prediction: string;
  reason?: string;
  suggested_action?: string;
}

export interface Anomaly {
  issue_id: string;
  column: string;
  row_index: number;
  value?: string;
  anomaly_type: string;
  severity: 'High' | 'Medium' | 'Low';
  method: string;
  description: string;
}

export interface CleansingSuggestion {
  issue_id: string;
  column: string;
  row_index: number;
  original_value: string;
  issue_type: string;
  severity: 'High' | 'Medium' | 'Low';
  suggested_value: string;
  confidence: number;
  reason: string;
  action: string;
  approved: boolean;
}

export interface DatasetPreviewResponse {
  original_preview: Record<string, any>[];
  cleaned_preview: Record<string, any>[];
  changed_rows: number[];
  changes_log: {
    row_index: number;
    column: string;
    old_value: string;
    new_value: string;
    issue_type: string;
    confidence: number;
    approved: boolean;
  }[];
}

export interface UploadResponse {
  filename: string;
  filepath: string;
  filesize: number;
  rows: number;
  columns: number;
  available_sheets: string[];
  sheet_names?: string[];
  selected_sheet?: string;
  detected_encoding?: string;
}

export interface JobStatus {
  job_id: string;
  status: 'Pending' | 'Running' | 'Completed' | 'Failed';
  progress_stage1: number;
  progress_stage2: number;
  progress_stage3: number;
  progress_stage4: number;
  error_message?: string;
  created_at: number;
  completed_at?: number;
}

// ── Stage 3 Target Schema Types ──
export interface TargetSchemaField {
  field_name: string;
  display_name: string;
  data_type: string;
  is_required: boolean;
  is_unique: boolean;
  description: string;
}

export interface TargetSchemaTemplate {
  schema_id: string;
  schema_name: string;
  description: string;
  fields: TargetSchemaField[];
}

export interface SchemaMappingItem {
  source_column: string;
  target_field: string | null;
  confidence: number;
  status: 'Auto-Mapped' | 'User-Mapped' | 'Unmapped';
  transformation_rule: string;
}

// ── Stage 4 Pre-Migration Gate Types ──
export interface ValidationGateItem {
  check_id: string;
  field_name: string;
  check_type: string;
  status: 'Pass' | 'Fail' | 'Warning';
  message: string;
  failing_rows_count: number;
}

export interface MigrationGateResponse {
  job_id: string;
  readiness_score: number;
  gate_status: 'READY_FOR_MIGRATION' | 'MIGRATION_BLOCKED' | 'NEEDS_REVIEW';
  checks: ValidationGateItem[];
  total_checks: number;
  passed_checks: number;
  failed_checks: number;
  warnings_count?: number;
}
