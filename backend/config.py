import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Base paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_DIR = os.path.join(BASE_DIR, "storage")
UPLOAD_DIR = os.path.join(STORAGE_DIR, "uploads")
PROCESSED_DIR = os.path.join(STORAGE_DIR, "processed")
REPORTS_DIR = os.path.join(STORAGE_DIR, "reports")

# Ensure storage directories exist
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

# Application Configuration
MAX_CONTENT_LENGTH = int(os.getenv("MAX_FILE_SIZE_MB", "50")) * 1024 * 1024  # 50MB by default
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

# Quality Score Penalties (Configurable)
PENALTIES = {
    "missing": 1.5,        # Penalty per percent of missing values
    "duplicate": 5.0,      # Penalty per percent of duplicate rows
    "invalid": 2.0,        # Penalty per invalid format issue (email/phone/date)
    "outlier": 0.5,        # Penalty per outlier detected
    "inconsistency": 1.0   # Penalty per case/category inconsistency
}

# Local & OpenAI Configuration
USE_LOCAL_AI_ENGINE = True
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
