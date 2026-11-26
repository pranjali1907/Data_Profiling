import os
import re
from backend.config import ALLOWED_EXTENSIONS, MAX_CONTENT_LENGTH

def validate_file_extension(filename: str) -> bool:
    """
    Checks if the uploaded file's extension is in the allowed list.
    """
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS

def validate_file_size(size_bytes: int) -> bool:
    """
    Checks if the uploaded file size fits within the maximum limits.
    """
    return size_bytes <= MAX_CONTENT_LENGTH

def sanitize_filename(filename: str) -> str:
    """
    Sanitizes a filename to prevent directory traversal or invalid characters on disk.
    """
    # Get base name and replace non-alphanumeric chars (except dot, dash, underscore)
    base = os.path.basename(filename)
    name, ext = os.path.splitext(base)
    sanitized_name = re.sub(r"[^\w\-_]", "_", name)
    # Ensure name is not empty
    if not sanitized_name:
        sanitized_name = "uploaded_file"
    return f"{sanitized_name}{ext.lower()}"
