import io
import pandas as pd
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse, PlainTextResponse
from backend.services.job_service import get_job
from backend.services.report_service import generate_text_report

router = APIRouter(prefix="/api")

@router.get("/analyze/{job_id}/download/csv")
def download_cleaned_csv(job_id: str):
    """
    Downloads the final cleaned dataset as a CSV file.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
        
    cleaned_df = job.get("cleaned_df")
    if cleaned_df is None:
        raise HTTPException(status_code=400, detail="Cleaned dataset not available. Please run/apply cleaning first.")
        
    # Write to string buffer
    stream = io.StringIO()
    cleaned_df.to_csv(stream, index=False)
    
    # Return as stream response
    response = StreamingResponse(
        iter([stream.getvalue()]),
        media_type="text/csv"
    )
    response.headers["Content-Disposition"] = "attachment; filename=cleaned_dataset.csv"
    return response

@router.get("/analyze/{job_id}/download/excel")
def download_cleaned_excel(job_id: str):
    """
    Downloads the final cleaned dataset as an Excel file.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
        
    cleaned_df = job.get("cleaned_df")
    if cleaned_df is None:
        raise HTTPException(status_code=400, detail="Cleaned dataset not available. Please run/apply cleaning first.")
        
    # Write to bytes buffer
    stream = io.BytesIO()
    with pd.ExcelWriter(stream, engine="openpyxl") as writer:
        cleaned_df.to_excel(writer, index=False, sheet_name="Cleaned Data")
        
    stream.seek(0)
    
    # Return as stream response
    response = StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response.headers["Content-Disposition"] = "attachment; filename=cleaned_dataset.xlsx"
    return response

@router.get("/analyze/{job_id}/report")
def download_profiling_report(job_id: str):
    """
    Returns the generated quality profiling and cleaning report as plain text.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
        
    if job["status"] != "Completed":
        raise HTTPException(status_code=400, detail="Job analysis is not completed yet.")
        
    report_text = generate_text_report(job)
    
    return PlainTextResponse(content=report_text)
