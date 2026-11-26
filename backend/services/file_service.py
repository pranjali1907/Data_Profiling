import os
import shutil
import pandas as pd
from typing import Dict, Any, Tuple
from backend.config import UPLOAD_DIR

def save_uploaded_file(file_content: bytes, filename: str) -> str:
    """
    Saves the binary upload contents to the uploads folder.
    Returns the absolute path to the saved file.
    """
    target_path = os.path.join(UPLOAD_DIR, filename)
    with open(target_path, "wb") as f:
        f.write(file_content)
    return target_path

def detect_file_encoding(file_path: str) -> str:
    """
    Detects encoding of a CSV file. Falls back to standard encodings if needed.
    """
    encodings = ["utf-8", "latin-1", "utf-16", "cp1252", "utf-8-sig"]
    for enc in encodings:
        try:
            with open(file_path, "r", encoding=enc) as f:
                f.read(1024)
            return enc
        except Exception:
            continue
    return "unknown"

def inspect_dataset_properties(file_path: str) -> Dict[str, Any]:
    """
    Reads basic metadata about a dataset without loading the whole file if possible.
    """
    ext = os.path.splitext(file_path)[1].lower()
    file_size = os.path.getsize(file_path)
    
    properties = {
        "file_size_bytes": file_size,
        "rows": 0,
        "columns": 0,
        "encoding": "n/a",
        "sheet_names": []
    }
    
    if ext in {".xlsx", ".xls"}:
        try:
            xl = pd.ExcelFile(file_path)
            properties["sheet_names"] = xl.sheet_names
            # Read first sheet dimension
            df = xl.parse(sheet_name=xl.sheet_names[0], nrows=1)
            properties["columns"] = len(df.columns)
            # Read all to count rows (or approximate)
            df_full = xl.parse(sheet_name=xl.sheet_names[0])
            properties["rows"] = len(df_full)
        except Exception:
            pass
    else:
        # CSV
        enc = detect_file_encoding(file_path)
        properties["encoding"] = enc
        try:
            # Count lines
            with open(file_path, "r", encoding=enc, errors="ignore") as f:
                lines = sum(1 for _ in f)
            properties["rows"] = max(0, lines - 1) # subtract header
            
            # Read header
            df = pd.read_csv(file_path, encoding=enc, nrows=1, on_bad_lines="skip")
            properties["columns"] = len(df.columns)
        except Exception:
            pass
            
    return properties

def load_dataset(file_path: str, sheet_name: str = None) -> pd.DataFrame:
    """
    Bulletproof dataset loader. Handles CSV and Excel safely with fallbacks.
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext in {".xlsx", ".xls"}:
        try:
            target_sheet = sheet_name if sheet_name else 0
            return pd.read_excel(file_path, sheet_name=target_sheet)
        except Exception as e:
            raise ValueError(f"Could not load Excel file sheet: {str(e)}")
            
    # CSV handling
    encodings = ["utf-8", "latin-1", "utf-16", "cp1252", "utf-8-sig"]
    delimiters = [",", ";", "\t", "|"]
    
    for encoding in encodings:
        for delimiter in delimiters:
            try:
                df = pd.read_csv(
                    file_path,
                    encoding=encoding,
                    sep=delimiter,
                    on_bad_lines="skip",
                    keep_default_na=True
                )
                if df is not None and not df.empty:
                    return df
            except Exception:
                continue
                
    # Direct line-by-line fallback to strip null bytes
    for encoding in encodings:
        try:
            with open(file_path, "r", encoding=encoding, errors="ignore") as f:
                lines = f.readlines()
            cleaned_lines = [line.replace("\x00", "") for line in lines]
            
            from io import StringIO
            for delimiter in delimiters:
                try:
                    df = pd.read_csv(
                        StringIO("").join(cleaned_lines),
                        encoding=encoding,
                        sep=delimiter,
                        on_bad_lines="skip",
                        keep_default_na=True
                    )
                    if df is not None and not df.empty:
                        return df
                except Exception:
                    continue
        except Exception:
            continue

    raise ValueError("Could not parse file in any known CSV delimiter or encoding.")

def delete_file_safely(file_path: str):
    """
    Safely removes a file from disk.
    """
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception:
            pass
