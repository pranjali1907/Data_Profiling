from fastapi import APIRouter, UploadFile, File, HTTPException
from backend.utils.validators import validate_file_extension, validate_file_size, sanitize_filename
from backend.services.file_service import save_uploaded_file, inspect_dataset_properties

router = APIRouter(prefix="/api")

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Validates, saves the file and returns dataset metadata/properties.
    """
    if not validate_file_extension(file.filename):
        raise HTTPException(
            status_code=400,
            detail="Unsupported format. Only CSV, XLSX, and XLS files are supported."
        )

    # Read content to check size
    contents = await file.read()
    file_size = len(contents)
    
    if not validate_file_size(file_size):
        raise HTTPException(
            status_code=400,
            detail="File is too large. Maximum configurable limit exceeded."
        )

    sanitized_name = sanitize_filename(file.filename)
    
    try:
        # Save file to uploads folder
        file_path = save_uploaded_file(contents, sanitized_name)
        
        # Extract properties
        props = inspect_dataset_properties(file_path)
        
        return {
            "filename": sanitized_name,
            "filepath": file_path,
            "filesize": file_size,
            "rows": props["rows"],
            "columns": props["columns"],
            "detected_encoding": props["encoding"],
            "sheet_names": props["sheet_names"]
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to process this file. Error: {str(e)}"
        )
