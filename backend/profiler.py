import pandas as pd
import numpy as np
import re

def detect_column_type(col):
    if pd.api.types.is_numeric_dtype(col):
        return "Numeric"
    elif pd.api.types.is_datetime64_any_dtype(col):
        return "Date"
    else:
        # Check if we can parse it as a date
        try:
            parsed_dates = pd.to_datetime(col.dropna(), errors="coerce", format="mixed")
            # If a high percentage of non-null values parse successfully as dates, detect as Date
            if len(parsed_dates.dropna()) > 0 and (len(parsed_dates.dropna()) / len(col.dropna())) > 0.8:
                return "Date"
        except (ValueError, TypeError):
            pass
        return "Text"

def detect_format(col):
    """
    Heuristically detects the predominant data format of a column's values.
    Returns one of: 'Email', 'Phone Number', 'Date/Time', 'UUID', 'Currency',
                    'URL', 'Free Text', 'Numeric', 'Categorical', '—'
    """
    non_null = col.dropna()
    total = len(non_null)

    if total == 0:
        return "—"

    # Numeric dtype → Numeric immediately
    if pd.api.types.is_numeric_dtype(col):
        return "Numeric"

    str_vals = non_null.astype(str).str.strip()

    # Email: >= 50% contain '@'
    at_pct = float(str_vals.str.contains("@", regex=False).sum()) / total
    if at_pct >= 0.50:
        return "Email"

    # Phone Number: >= 50% strip to 7-15 digit string
    def phone_digit_like(v):
        cleaned = re.sub(r"\D", "", str(v))
        return 7 <= len(cleaned) <= 15

    phone_pct = float(sum(phone_digit_like(v) for v in non_null)) / total
    if phone_pct >= 0.50:
        return "Phone Number"

    # Date/Time: >= 50% parseable as dates
    try:
        parsed_dates = pd.to_datetime(non_null, errors="coerce", format="mixed")
        date_pct = float(parsed_dates.notnull().sum()) / total
        if date_pct >= 0.50:
            return "Date/Time"
    except Exception:
        pass

    # UUID: >= 50% match UUID regex
    uuid_regex = re.compile(
        r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
    )
    uuid_pct = float(str_vals.apply(lambda v: bool(uuid_regex.match(v))).sum()) / total
    if uuid_pct >= 0.50:
        return "UUID"

    # Currency: >= 50% match currency pattern
    currency_regex = re.compile(r'^[$€£¥₹]?[\d,]+\.?\d*$')
    currency_pct = float(str_vals.apply(lambda v: bool(currency_regex.match(v))).sum()) / total
    if currency_pct >= 0.50:
        return "Currency"

    # URL: >= 50% start with http/https
    url_pct = float(str_vals.str.lower().str.startswith(("http://", "https://")).sum()) / total
    if url_pct >= 0.50:
        return "URL"

    # Categorical: low uniqueness ratio (< 10% unique values)
    uniqueness_ratio = non_null.nunique() / total
    if uniqueness_ratio < 0.10:
        return "Categorical"

    # Free Text: high mean length suggests descriptive content
    mean_len = float(str_vals.str.len().mean())
    if mean_len > 40:
        return "Free Text"

    return "—"

def load_dataframe_safely(file_path):
    is_excel = False
    try:
        with open(file_path, "rb") as f:
            header = f.read(4)
            if header == b"PK\x03\x04" or header == b"\xd0\xcf\x11\xe0":
                is_excel = True
    except Exception:
        pass

    if is_excel or file_path.endswith((".xlsx", ".xls")):
        try:
            return pd.read_excel(file_path)
        except Exception:
            pass

    encodings = ["utf-8", "latin-1", "utf-16", "cp1252", "utf-8-sig"]
    delimiters = [",", ";", "\t", "|"]
    
    for encoding in encodings:
        for delimiter in delimiters:
            try:
                df = pd.read_csv(
                    file_path,
                    encoding=encoding,
                    sep=delimiter,
                    on_bad_lines='skip',
                    keep_default_na=True
                )
                if df is not None and not df.empty:
                    return df
            except Exception:
                continue

    # Fallback to reading lines while ignoring null bytes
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
                        on_bad_lines='skip',
                        keep_default_na=True
                    )
                    if df is not None and not df.empty:
                        return df
                except Exception:
                    continue
        except Exception:
            continue

    raise ValueError("Could not parse the file in any known format.")

def profile_dataset(file_path):
    df = load_dataframe_safely(file_path)
    total_rows = len(df)
    total_cols = len(df.columns)
    duplicate_rows = int(df.duplicated().sum())

    total_cells = total_rows * total_cols
    total_missing = int(df.isnull().sum().sum())
    missing_percentage = round((total_missing / total_cells) * 100, 2) if total_cells > 0 else 0.0

    dup_pct = (duplicate_rows / total_rows) * 100 if total_rows > 0 else 0.0
    quality_score = max(0, min(100, round(100 - (missing_percentage + dup_pct * 10))))

    column_profiles = []
    for column in df.columns:
        col = df[column]
        total = len(col)
        missing = int(col.isnull().sum())
        unique = int(col.nunique())
        
        if total > 0:
            missing_pct_col = round((missing / total) * 100, 2)
        else:
            missing_pct_col = 0.0

        detected_type = detect_column_type(col)
        sample_values = col.dropna().head(3).astype(str).tolist()

        if pd.api.types.is_numeric_dtype(col):
            min_value = str(col.min())
            max_value = str(col.max())
        else:
            min_value = "—"
            max_value = "—"

        try:
            vc = col.value_counts()
            if len(vc) > 0:
                top_value = f"{vc.index[0]} ({int(vc.iloc[0])}x)"
            else:
                top_value = "—"
        except Exception:
            top_value = "—"

        detected_format = detect_format(col)

        profile = {
            "column": column,
            "pandas_dtype": str(col.dtype),
            "detected_type": detected_type,
            "total_values": total,
            "missing_values": missing,
            "missing_percentage": missing_pct_col,
            "unique_values": unique,
            "sample_values": sample_values,
            "min_value": min_value,
            "max_value": max_value,
            "top_value": top_value,
            "detected_format": detected_format
        }
        column_profiles.append(profile)

    preview_records = df.head(20).fillna("").to_dict(orient="records")

    return {
        "rows": total_rows,
        "columns": total_cols,
        "duplicate_rows": duplicate_rows,
        "total_missing_values": total_missing,
        "quality_score": quality_score,
        "column_profiles": column_profiles,
        "preview_records": preview_records
    }