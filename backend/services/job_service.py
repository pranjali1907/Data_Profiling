import uuid
import time
import logging
import threading
from typing import Dict, Any, List, Optional
import pandas as pd
from backend.services.file_service import load_dataset
from backend.services.profiling_service import run_stage1_profiling
from backend.services.classification_service import run_stage2_classification
from backend.services.cleansing_service import generate_cleansing_suggestions, apply_cleansing
from backend.services.schema_mapping_service import generate_automated_schema_mapping
from backend.services.migration_validation_service import run_stage4_migration_validation

logger = logging.getLogger(__name__)

# In-memory job state store
JOBS: Dict[str, Dict[str, Any]] = {}

def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    return JOBS.get(job_id)

def create_analysis_job(file_path: str, sheet_name: Optional[str] = None) -> str:
    """
    Creates a new analysis job in the registry.
    """
    job_id = str(uuid.uuid4())
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "Pending",
        "progress_stage1": 0,
        "progress_stage2": 0,
        "progress_stage3": 0,
        "progress_stage4": 0,
        "file_path": file_path,
        "sheet_name": sheet_name,
        "profiling_results": None,
        "initial_quality_score": None,
        "classification_results": None,
        "cleansing_suggestions": [],
        "target_schema_id": "native",

        "schema_mappings": [],
        "migration_gate_results": None,
        "cleaned_df": None,
        "changes_log": [],
        "error_message": None,
        "created_at": time.time(),
        "completed_at": None
    }
    return job_id

def process_job_async(job_id: str):
    """
    Worker function executed in the background daemon thread.
    Executes Stage 1 Profiling, Stage 2 AI Classification & Cleansing, Stage 3 Schema Mapping, Stage 4 Validation Gate.
    """
    job = JOBS.get(job_id)
    if not job:
        return
        
    try:
        job["status"] = "Running"
        job["progress_stage1"] = 10
        job["progress_stage2"] = 5
        job["progress_stage3"] = 0
        job["progress_stage4"] = 0
        
        file_path = job["file_path"]
        sheet = job["sheet_name"]
        
        # 1. Load dataset
        logger.info(f"Job {job_id}: Loading dataset...")
        df = load_dataset(file_path, sheet_name=sheet)
        job["progress_stage1"] = 30
        job["progress_stage2"] = 15
        
        if df.empty:
            raise ValueError("Dataset is empty.")
            
        # 2. STAGE 2 — AI SEMANTIC CLASSIFICATION (Shared across all stages)
        logger.info(f"Job {job_id}: Running Stage 2 AI Semantic Classification...")
        job["progress_stage2"] = 35
        sem_res = run_stage2_classification(df)
        job["classification_results"] = sem_res
        job["progress_stage2"] = 70

        # 3. STAGE 1 — DATA PROFILING & OUTLIERS (Reuses sem_res - 0 redundant scan!)
        logger.info(f"Job {job_id}: Running Stage 1 Data Profiling...")
        job["progress_stage1"] = 50
        prof_res = run_stage1_profiling(df, classifications=sem_res)
        job["profiling_results"] = prof_res
        job["initial_quality_score"] = prof_res["quality_score"]
        job["progress_stage1"] = 100

        # Stage 2 Cleansing Recommendations
        sugg_res = generate_cleansing_suggestions(df, sem_res)
        job["cleansing_suggestions"] = sugg_res
        job["progress_stage2"] = 100
        
        # Default cleaned df is copy of original
        job["cleaned_df"] = df.copy()
        
        # 4. STAGE 3 — AUTOMATED TARGET SCHEMA MAPPING
        logger.info(f"Job {job_id}: Running Stage 3 Target Schema Mapping...")
        job["progress_stage3"] = 50
        mappings = generate_automated_schema_mapping(list(df.columns), sem_res, job["target_schema_id"])
        job["schema_mappings"] = mappings
        job["progress_stage3"] = 100
        
        # 5. STAGE 4 — PRE-MIGRATION VALIDATION GATE
        logger.info(f"Job {job_id}: Running Stage 4 Pre-Migration Validation Gate...")
        job["progress_stage4"] = 50
        gate_res = run_stage4_migration_validation(df, mappings, job["target_schema_id"], classifications=sem_res)
        job["migration_gate_results"] = gate_res
        job["progress_stage4"] = 100

        
        job["status"] = "Completed"
        job["completed_at"] = time.time()
        logger.info(f"Job {job_id}: Processed all 4 stages successfully!")
        
    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}", exc_info=True)
        job["status"] = "Failed"
        job["error_message"] = str(e)
        job["completed_at"] = time.time()

def run_job_in_background(job_id: str):
    """
    Spawns a daemon thread to execute the 4-stage analysis job non-blockingly.
    """
    thread = threading.Thread(target=process_job_async, args=(job_id,), daemon=True)
    thread.start()
