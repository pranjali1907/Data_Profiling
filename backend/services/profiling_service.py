import re
import pandas as pd
import numpy as np
from typing import Dict, Any, List
from backend.services.quality_score_service import calculate_quality_score
from backend.services.ai_service import classify_column_heuristically

TYPE_LABELS = {
    "IDENTIFIER": "Identifier",
    "PERSON_NAME": "Person Name",
    "EMAIL": "Email",
    "PHONE_NUMBER": "Phone Number",
    "DATE": "Date",
    "AGE": "Age",
    "CURRENCY": "Currency",
    "PERCENTAGE": "Percentage",
    "POSTAL_CODE": "Postal Code",
    "CITY": "City",
    "STATE": "State",
    "COUNTRY": "Country",
    "ADDRESS": "Address",
    "URL": "URL",
    "IP_ADDRESS": "IP Address",
    "BOOLEAN": "Boolean",
    "CATEGORY": "Category",
    "NUMERIC": "Numeric",
    "TEXT": "Text",
    "UNKNOWN": "Text"
}

def detect_column_logical_type(col: pd.Series, col_name: str = "") -> str:
    """
    Infers logical type of a column using high-precision local AI classifier.
    """
    res = classify_column_heuristically(col_name, col)
    raw_type = res.get("predicted_type", "TEXT")
    return TYPE_LABELS.get(raw_type, "Text")

def detect_case_inconsistencies_count(non_null_vals: List[str]) -> int:
    """
    Counts actual case discrepancy instances (e.g. 'mumbai' vs 'Mumbai') in O(N) time.
    """
    if len(non_null_vals) < 2:
        return 0
    
    from collections import Counter
    norm_counts = Counter()
    lowercased_variants = {}
    
    for val in non_null_vals:
        norm = val.lower().strip()
        norm_counts[norm] += 1
        lowercased_variants.setdefault(norm, set()).add(val)
        
    inconsistent_count = sum(
        norm_counts[norm]
        for norm, variants in lowercased_variants.items()
        if len(variants) > 1
    )
    return inconsistent_count

def run_stage1_profiling(df: pd.DataFrame, classifications: List[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Executes detailed statistical profiling and anomaly scans on a dataset.
    Calculates initial Data Quality Score objectively based on actual data defects.
    Reuses classifications if available to eliminate redundant inference overhead.
    """
    rows = len(df)
    cols = len(df.columns)
    
    if rows == 0 or cols == 0:
        raise ValueError("Cannot profile an empty dataset.")
        
    duplicate_rows = int(df.duplicated().sum())
    total_missing = int(df.isnull().sum().sum())
    
    column_profiles = []
    anomalies = []
    
    outlier_count = 0
    invalid_count = 0
    inconsistency_count = 0

    cls_map = {c["column"]: c.get("predicted_type", "TEXT") for c in classifications} if classifications else None

    email_regex = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    phone_digits_regex = re.compile(r"\D")
    
    # ── Scan Column by Column ──
    for col_name in df.columns:
        col = df[col_name]
        total_vals = len(col)
        missing_vals = int(col.isnull().sum())
        unique_vals = int(col.nunique())
        
        missing_pct = round((missing_vals / total_vals) * 100.0, 2) if total_vals > 0 else 0.0
        if cls_map and col_name in cls_map:
            logical_type = TYPE_LABELS.get(cls_map[col_name], "Text")
        else:
            logical_type = detect_column_logical_type(col, col_name)
        
        # Build Profile Stats
        min_val = "—"
        max_val = "—"
        mean_val = "—"
        median_val = "—"
        std_val = "—"
        
        non_null_col = col.dropna()
        
        # Numeric Stats & Outlier Detection
        if pd.api.types.is_numeric_dtype(col) and len(non_null_col) > 0:
            min_val = str(col.min())
            max_val = str(col.max())
            mean_val = str(round(float(col.mean()), 2))
            median_val = str(round(float(col.median()), 2))
            std_val = str(round(float(col.std()), 2)) if len(non_null_col) > 1 else "0.0"
            
            # Numeric Outlier Scans (IQR)
            q1 = col.quantile(0.25)
            q3 = col.quantile(0.75)
            iqr = q3 - q1
            if iqr > 0:
                lo = q1 - 1.5 * iqr
                hi = q3 + 1.5 * iqr
                outliers = col[(col < lo) | (col > hi)]
                for idx, val in outliers.items():
                    outlier_count += 1
                    if len(anomalies) < 500:
                        anomalies.append({
                            "issue_id": f"anom_out_{col_name}_{idx}",
                            "column": col_name,
                            "row_index": int(idx) + 1,
                            "value": str(val),
                            "anomaly_type": "Outlier",
                            "severity": "High",
                            "method": "IQR Fence",
                            "description": f"Value {val} is outside normal bounds [{lo:.2f}, {hi:.2f}]."
                        })

        # Format & Type Validation Scans (only construct string list if needed)
        needs_strings = logical_type in ("Email", "Phone Number", "Category", "City", "State", "Country", "Person Name")
        non_null_str = non_null_col.astype(str).str.strip().tolist() if (needs_strings and len(non_null_col) > 0) else []

        if logical_type == "Email" and non_null_str:
            invalid_emails = sum(1 for v in non_null_str if not email_regex.match(v))
            invalid_count += invalid_emails
            if invalid_emails > 0 and len(anomalies) < 500:
                anomalies.append({
                    "issue_id": f"anom_email_{col_name}",
                    "column": col_name,
                    "row_index": 0,
                    "anomaly_type": "Invalid Email Format",
                    "severity": "High",
                    "method": "RFC 5322 Regex",
                    "description": f"Column '{col_name}' contains {invalid_emails} invalid email formats."
                })
        elif logical_type == "Phone Number" and non_null_str:
            invalid_phones = sum(1 for v in non_null_str if len(phone_digits_regex.sub("", v)) < 7 or len(phone_digits_regex.sub("", v)) > 15)
            invalid_count += invalid_phones
            if invalid_phones > 0 and len(anomalies) < 500:
                anomalies.append({
                    "issue_id": f"anom_phone_{col_name}",
                    "column": col_name,
                    "row_index": 0,
                    "anomaly_type": "Invalid Phone Format",
                    "severity": "High",
                    "method": "Digit Bounds",
                    "description": f"Column '{col_name}' contains {invalid_phones} phone numbers with invalid digit counts."
                })
        elif logical_type == "Date" and len(non_null_col) > 0:
            try:
                parsed_dates = pd.to_datetime(non_null_col, errors="coerce", format="mixed")
                invalid_dates = int(parsed_dates.isnull().sum())
                invalid_count += invalid_dates
                if invalid_dates > 0 and len(anomalies) < 500:
                    anomalies.append({
                        "issue_id": f"anom_date_{col_name}",
                        "column": col_name,
                        "row_index": 0,
                        "anomaly_type": "Invalid Date Format",
                        "severity": "High",
                        "method": "Datetime Parsing",
                        "description": f"Column '{col_name}' contains {invalid_dates} unparseable date values."
                    })
            except Exception:
                pass
        
        # Case Inconsistencies for Categorical / Text
        if logical_type in ["Category", "City", "State", "Country", "Person Name"] and non_null_str:
            cases_cnt = detect_case_inconsistencies_count(non_null_str)
            inconsistency_count += cases_cnt
            if cases_cnt > 0 and len(anomalies) < 500:
                anomalies.append({
                    "issue_id": f"anom_case_{col_name}",
                    "column": col_name,
                    "row_index": 0,
                    "anomaly_type": "Case Inconsistency",
                    "severity": "Medium",
                    "method": "Exact Standard Casing",
                    "description": f"Column '{col_name}' has {cases_cnt} case casing variations."
                })

        # Constant Columns
        if unique_vals == 1 and total_vals > 5 and len(anomalies) < 500:
            anomalies.append({
                "issue_id": f"anom_const_{col_name}",
                "column": col_name,
                "row_index": 0,
                "value": str(non_null_col.iloc[0]) if len(non_null_col) > 0 else "—",
                "anomaly_type": "Constant Column",
                "severity": "Low",
                "method": "Cardinality",
                "description": f"Column '{col_name}' has only 1 unique value."
            })
            
        # High Cardinality Category Warning (informational only — NO artificial DQ penalty)
        if logical_type == "Category" and unique_vals > 50 and len(anomalies) < 500:
            anomalies.append({
                "issue_id": f"anom_card_{col_name}",
                "column": col_name,
                "row_index": 0,
                "anomaly_type": "High Cardinality Category",
                "severity": "Low",
                "method": "Cardinality",
                "description": f"Category column '{col_name}' has {unique_vals} unique values."
            })
            
        # Missing values anomalies
        if missing_vals > 0 and len(anomalies) < 500:
            anomalies.append({
                "issue_id": f"anom_miss_{col_name}",
                "column": col_name,
                "row_index": 0,
                "anomaly_type": "Missing Values",
                "severity": "Medium" if missing_pct < 30 else "High",
                "method": "Null Count",
                "description": f"Column '{col_name}' is missing {missing_vals} values ({missing_pct}%)."
            })
            
        # Sample Values
        sample_values = non_null_col.head(3).astype(str).tolist()
        
        column_profiles.append({
            "column": col_name,
            "pandas_dtype": str(col.dtype),
            "logical_type": logical_type,
            "total_values": total_vals,
            "missing_values": missing_vals,
            "missing_percentage": missing_pct,
            "unique_values": unique_vals,
            "sample_values": sample_values,
            "min_value": min_val,
            "max_value": max_val,
            "mean": mean_val,
            "median": median_val,
            "std_dev": std_val
        })

    # Duplicate records anomalies
    if duplicate_rows > 0 and len(anomalies) < 500:
        anomalies.append({
            "issue_id": "anom_dup_rows",
            "column": "Dataset",
            "row_index": 0,
            "anomaly_type": "Duplicate Rows",
            "severity": "High",
            "method": "DataFrame Duplicate",
            "description": f"Found {duplicate_rows} duplicate rows in the dataset."
        })

    # Quality Score Calculation
    quality_score = calculate_quality_score(
        rows=rows,
        cols=cols,
        missing_count=total_missing,
        duplicate_rows=duplicate_rows,
        invalid_count=invalid_count,
        outlier_count=outlier_count,
        inconsistency_count=inconsistency_count
    )

    return {
        "rows": rows,
        "columns": cols,
        "duplicate_rows": duplicate_rows,
        "total_missing_values": total_missing,
        "quality_score": quality_score,
        "column_profiles": column_profiles,
        "anomalies": anomalies
    }
