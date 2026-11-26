import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api import upload, analysis, reports

# Configure logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Data Quality Studio",
    version="3.0",
    description="Backend API for stage-based data profiling, classification, and cleansing review."
)

# Enable CORS for React/Vite local frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permits requests from Vite/localhost or external origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(upload.router)
app.include_router(analysis.router)
app.include_router(reports.router)

@app.get("/")
def read_root():
    return {
        "title": "AI Data Quality Studio API",
        "status": "Running",
        "endpoints": {
            "upload": "/api/upload",
            "analyze": "/api/analyze",
            "report": "/api/analyze/{job_id}/report"
        }
    }
