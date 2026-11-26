from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class JobSummary(BaseModel):
    total_columns: int
    classified_columns: int
    low_confidence_columns: int
    total_anomalies: int
    high_severity: int
    medium_severity: int
    low_severity: int

class JobMetrics(BaseModel):
    dataset_size_rows: int
    dataset_size_cols: int
    classification_time_s: float
    anomaly_time_s: float
    total_stage2_time_s: float
    low_confidence_count: int

class SemanticMapping(BaseModel):
    column: str
    predicted_type: str
    confidence: float
    status: str
    raw_prediction: str
    reason: Optional[str] = None
    suggested_action: Optional[str] = None

class Anomaly(BaseModel):
    issue_id: str
    column: str
    row_index: int
    value: Optional[str] = None
    anomaly_type: str
    severity: str
    method: str
    description: str

class CleansingSuggestion(BaseModel):
    issue_id: str
    column: str
    row_index: int
    original_value: str
    issue_type: str
    severity: str
    suggested_value: str
    confidence: float
    reason: str
    action: str  # e.g., "Standardize", "Impute", "Remove", "Trim"
    approved: bool = True

class CleansingApprovalRequest(BaseModel):
    job_id: str
    approved_issue_ids: List[str]
    rejected_issue_ids: List[str]

class JobStatusResponse(BaseModel):
    job_id: str
    status: str  # Pending, Running, Completed, Failed
    progress_stage1: int
    progress_stage2: int
    progress_stage3: int = 0
    progress_stage4: int = 0
    error_message: Optional[str] = None
    created_at: float
    completed_at: Optional[float] = None

# ── Stage 3 Target Schema Mapping Models ──
class TargetSchemaField(BaseModel):
    field_name: str
    display_name: str
    data_type: str  # String, Integer, Float, Date, Email, Phone, Boolean
    is_required: bool = False
    is_unique: bool = False
    description: str = ""

class TargetSchemaTemplate(BaseModel):
    schema_id: str
    schema_name: str
    description: str
    fields: List[TargetSchemaField]

class SchemaMappingItem(BaseModel):
    source_column: str
    target_field: Optional[str] = None
    confidence: float = 0.0
    status: str = "Unmapped"  # Auto-Mapped, User-Mapped, Unmapped
    transformation_rule: str = "Direct Copy"

class SchemaMappingRequest(BaseModel):
    job_id: str
    target_schema_id: str
    mappings: List[SchemaMappingItem]

# ── Stage 4 Pre-Migration Gate Models ──
class ValidationGateItem(BaseModel):
    check_id: str
    field_name: str
    check_type: str  # Non-Null, Unique, Type-Match, Regex-Pattern, Value-Bound
    status: str      # Pass, Fail, Warning
    message: str
    failing_rows_count: int = 0

class MigrationGateResponse(BaseModel):
    job_id: str
    readiness_score: float  # 0.0 to 100.0%
    gate_status: str        # READY_FOR_MIGRATION, MIGRATION_BLOCKED, NEEDS_REVIEW
    checks: List[ValidationGateItem]
    total_checks: int
    passed_checks: int
    failed_checks: int
