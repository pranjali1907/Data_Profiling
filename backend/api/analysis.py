from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
from backend.services.job_service import create_analysis_job, run_job_in_background, get_job
from backend.services.cleansing_service import apply_cleansing
from backend.services.file_service import load_dataset
from backend.services.schema_mapping_service import get_target_schema_templates, generate_automated_schema_mapping
from backend.services.migration_validation_service import run_stage4_migration_validation
from backend.models.analysis import CleansingApprovalRequest, SchemaMappingRequest

router = APIRouter(prefix="/api")

class AnalyzeRequest(BaseModel):
    filepath: str
    sheet_name: Optional[str] = None

@router.post("/analyze")
def run_analysis(req: AnalyzeRequest, background_tasks: BackgroundTasks):
    """
    Creates an analysis job and runs it in the background thread pool.
    """
    import os
    if not os.path.exists(req.filepath):
        raise HTTPException(
            status_code=400,
            detail="File path does not exist on server. Please upload the file first."
        )

    # 1. Register Job
    job_id = create_analysis_job(req.filepath, req.sheet_name)
    
    # 2. Run background execution
    background_tasks.add_task(run_job_in_background, job_id)
    
    return {"job_id": job_id, "status": "Pending"}

@router.get("/analyze/{job_id}/status")
def get_job_status(job_id: str):
    """
    Returns running status and Stage 1 to 4 progress.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
        
    return {
        "job_id": job_id,
        "status": job["status"],
        "progress_stage1": job["progress_stage1"],
        "progress_stage2": job["progress_stage2"],
        "progress_stage3": job.get("progress_stage3", 0),
        "progress_stage4": job.get("progress_stage4", 0),
        "error_message": job["error_message"],
        "created_at": job["created_at"],
        "completed_at": job["completed_at"]
    }

@router.get("/analyze/{job_id}/profiling")
def get_job_profiling(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
        
    if job["status"] != "Completed":
        raise HTTPException(status_code=400, detail="Job is not completed yet.")
        
    res = dict(job["profiling_results"])
    res["initial_quality_score"] = job.get("initial_quality_score", res.get("quality_score", 100.0))
    res["has_applied_cleansing"] = len(job.get("changes_log", [])) > 0
    return res

@router.get("/analyze/{job_id}/classification")
def get_job_classification(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
        
    if job["status"] != "Completed":
        raise HTTPException(status_code=400, detail="Job is not completed yet.")
        
    return job["classification_results"]

@router.get("/analyze/{job_id}/issues")
def get_job_issues(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
        
    if job["status"] != "Completed":
        raise HTTPException(status_code=400, detail="Job is not completed yet.")
        
    return job["cleansing_suggestions"]

@router.get("/analyze/{job_id}/preview")
def get_job_preview(job_id: str):
    """
    Returns a preview of the original and cleaned datasets, highlighting differences.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
        
    if job["status"] != "Completed":
        raise HTTPException(status_code=400, detail="Job is not completed yet.")
        
    orig_df = load_dataset(job["file_path"], job["sheet_name"])
    cleaned_df = job.get("cleaned_df", orig_df)
    
    # Take first 50 rows for preview
    orig_preview = orig_df.head(50).fillna("").to_dict(orient="records")
    clean_preview = cleaned_df.head(50).fillna("").to_dict(orient="records")
    
    # Changed rows index matches
    changes = job.get("changes_log", [])
    changed_rows = list(set(c["row_index"] for c in changes))
    
    return {
        "original_preview": orig_preview,
        "cleaned_preview": clean_preview,
        "changed_rows": changed_rows,
        "changes_log": changes
    }

@router.post("/analyze/{job_id}/apply-cleaning")
def apply_approved_cleansing(job_id: str, req: CleansingApprovalRequest):
    """
    Applies user-approved cleaning suggestions.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
        
    if job["status"] != "Completed":
        raise HTTPException(status_code=400, detail="Analysis must be completed first.")

    orig_df = load_dataset(job["file_path"], job["sheet_name"])
    
    suggestions = job.get("cleansing_suggestions", [])
    approved_suggs = [s for s in suggestions if s["issue_id"] in req.approved_issue_ids]
    
    try:
        cleaned_df, changes_log = apply_cleansing(orig_df, approved_suggs)
        job["cleaned_df"] = cleaned_df
        job["changes_log"] = changes_log
        
        # Re-run Stage 1 Profiling on updated cleaned_df to calculate improved Quality Score
        from backend.services.profiling_service import run_stage1_profiling
        cleaned_prof = run_stage1_profiling(cleaned_df)
        job["profiling_results"] = cleaned_prof

        # Re-run Stage 4 Validation Gate on updated cleaned_df
        mappings = job.get("schema_mappings", [])
        classifications = job.get("classification_results", [])
        gate_res = run_stage4_migration_validation(cleaned_df, mappings, job.get("target_schema_id", "enterprise_customer"), classifications=classifications)

        job["migration_gate_results"] = gate_res
        
        return {
            "status": "Success",
            "modified_rows_count": len(set(c["row_index"] for c in changes_log)),
            "issues_resolved": len(changes_log),
            "new_quality_score": cleaned_prof["quality_score"]
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to apply approved cleansing: {str(e)}"
        )

# ── STAGE 3 API ENDPOINTS ──
@router.get("/schema/templates")
def get_schema_templates():
    return get_target_schema_templates()

@router.get("/analyze/{job_id}/schema-mapping")
def get_job_schema_mapping(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
        
    return {
        "target_schema_id": job.get("target_schema_id", "native"),
        "mappings": job.get("schema_mappings", [])
    }

@router.get("/analyze/{job_id}/auto-map/{target_schema_id}")
def auto_map_schema_for_job(job_id: str, target_schema_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
    df = load_dataset(job["file_path"], job["sheet_name"])
    classifications = job.get("classification_results", [])
    mappings = generate_automated_schema_mapping(list(df.columns), classifications, target_schema_id)
    return {
        "target_schema_id": target_schema_id,
        "mappings": mappings
    }

@router.post("/analyze/{job_id}/map-schema")
def update_job_schema_mapping(job_id: str, req: SchemaMappingRequest):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
        
    mappings_dict = [m.dict() for m in req.mappings]
    job["target_schema_id"] = req.target_schema_id
    job["schema_mappings"] = mappings_dict
    
    # Re-evaluate Stage 4 Validation Gate with new mappings
    df = job.get("cleaned_df", load_dataset(job["file_path"], job["sheet_name"]))
    classifications = job.get("classification_results", [])
    gate_res = run_stage4_migration_validation(df, mappings_dict, req.target_schema_id, classifications=classifications)

    job["migration_gate_results"] = gate_res
    
    return {
        "status": "Success",
        "target_schema_id": req.target_schema_id,
        "mappings_count": len(mappings_dict),
        "readiness_score": gate_res["readiness_score"]
    }

# ── STAGE 4 API ENDPOINTS ──
@router.get("/analyze/{job_id}/migration-gate")
def get_job_migration_gate(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
        
    return job.get("migration_gate_results", {
        "readiness_score": 0.0,
        "gate_status": "NEEDS_REVIEW",
        "checks": [],
        "total_checks": 0,
        "passed_checks": 0,
        "failed_checks": 0
    })
