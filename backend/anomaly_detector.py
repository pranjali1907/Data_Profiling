import pandas as pd
import numpy as np
import re

def detect_anomalies(df, semantic_classifications):
    """
    General-purpose statistical anomaly detection.
    Detects:
      A. Wrong Data Type    — object cols storing 90%+ numeric/date vals  (Medium)
         Type Mismatch      — string-wrapped numbers inside object cols    (Medium)
      B. Numeric Outliers   — IQR method (requires >=10 valid values,
                               skips if IQR==0)                           (High)
      C. Rare Category Values — frequency < 2% & n=1; skipped for ID-like
                               columns (uniqueness > 0.80)                (Medium)
      D. Text Length Outliers — 3-Sigma rule; only for text-type columns,
                               requires >=20 values, capped at 15/col     (Medium)
      E. High Missing Rate  — missing_pct > 30%                           (Medium)
      F. Empty Column       — missing_pct == 100%                         (High)

    NOTE: Checks A and Type Mismatch are ONLY run on columns whose
    pandas dtype is 'object' (string/mixed). Columns already typed as
    int64, float64, or any other numeric dtype are NEVER flagged for
    Wrong Data Type — they are already the correct type.
    """
    anomalies = []
    sem_map = {item["column"]: item for item in semantic_classifications}

    for column in df.columns:
        col_data = df[column]
        total_rows = len(col_data)
        non_null_data = col_data.dropna()
        non_null_indices = non_null_data.index
        total_non_null = len(non_null_data)

        # ── E. HIGH MISSING RATE / F. EMPTY COLUMN ────────────────────────────
        missing_count = total_rows - total_non_null
        missing_pct = missing_count / total_rows if total_rows > 0 else 0.0

        if missing_pct == 1.0:
            anomalies.append({
                "column": column,
                "anomaly_type": "Empty Column",
                "severity": "High",
                "row_index": 0,
                "description": "Column contains no values. Remove before migration."
            })
            continue  # No further checks needed for empty columns

        if missing_pct > 0.30:
            anomalies.append({
                "column": column,
                "anomaly_type": "High Missing Rate",
                "severity": "Medium",
                "row_index": 0,
                "description": (
                    f"{missing_pct * 100:.1f}% of values are missing. "
                    f"Consider imputation or exclusion."
                )
            })

        if total_non_null == 0:
            continue

        col_sem_info = sem_map.get(column, {})
        pred_type = col_sem_info.get("predicted_type", "Unknown")

        is_numeric_dtype = pd.api.types.is_numeric_dtype(col_data)
        is_object_dtype = col_data.dtype == object

        uniqueness_ratio = non_null_data.nunique() / total_non_null if total_non_null > 0 else 0.0

        # ── A. WRONG DATA TYPE (object columns ONLY) ──────────────────────────
        if is_object_dtype:
            numeric_parsed = pd.to_numeric(non_null_data, errors="coerce")
            valid_numeric_count = int(numeric_parsed.notnull().sum())
            numeric_ratio = valid_numeric_count / total_non_null if total_non_null else 0

            if numeric_ratio >= 0.90:
                anomalies.append({
                    "column": column,
                    "value": "dtype=object (should be numeric)",
                    "anomaly_type": "Wrong Data Type",
                    "severity": "Medium",
                    "row_index": 0,
                    "description": (
                        f"Column '{column}' dtype is 'object' but "
                        f"{numeric_ratio*100:.1f}% of values are numeric. "
                        f"Recommended fix: pd.to_numeric(df['{column}'], errors='coerce')"
                    )
                })
                
                # Cell-level type mismatch check (capped at 50 flags)
                cell_flag_count = 0
                for idx in non_null_indices:
                    if cell_flag_count >= 50:
                        break
                    raw = col_data.loc[idx]
                    if isinstance(raw, str):
                        stripped = raw.strip()
                        try:
                            float(stripped)
                            anomalies.append({
                                "column": column,
                                "value": raw,
                                "anomaly_type": "Type Mismatch",
                                "severity": "Medium",
                                "row_index": int(idx) + 1,
                                "description": f"'{raw}' is stored as a string but represents a number. Should be cast to numeric."
                            })
                            cell_flag_count += 1
                        except ValueError:
                            anomalies.append({
                                "column": column,
                                "value": raw,
                                "anomaly_type": "Invalid Value",
                                "severity": "High",
                                "row_index": int(idx) + 1,
                                "description": f"'{raw}' cannot be parsed as a number in a column that is {numeric_ratio*100:.1f}% numeric."
                            })
                            cell_flag_count += 1

            else:
                try:
                    parsed_dates = pd.to_datetime(non_null_data, errors="coerce", format="mixed")
                    date_ratio = parsed_dates.notnull().sum() / total_non_null
                    if date_ratio >= 0.90:
                        anomalies.append({
                            "column": column,
                            "value": "dtype=object (should be datetime)",
                            "anomaly_type": "Wrong Data Type",
                            "severity": "Medium",
                            "row_index": 0,
                            "description": (
                                f"Column '{column}' is stored as text but "
                                f"{date_ratio*100:.1f}% of values are valid dates. "
                                f"Recommended fix: pd.to_datetime(df['{column}'], errors='coerce')"
                            )
                        })
                except Exception:
                    pass

        # ── B. NUMERIC OUTLIERS — IQR ─────────────────────────────────────────
        if is_numeric_dtype or pred_type in ["Numeric_Value", "Financial/Price"]:
            numeric_series = pd.to_numeric(col_data, errors="coerce")
            valid_num = numeric_series.dropna()

            if len(valid_num) >= 10:
                q1 = valid_num.quantile(0.25)
                q3 = valid_num.quantile(0.75)
                iqr = q3 - q1

                if iqr != 0:
                    lo = q1 - 1.5 * iqr
                    hi = q3 + 1.5 * iqr

                    for idx in valid_num.index:
                        val = valid_num.loc[idx]
                        if val < lo or val > hi:
                            anomalies.append({
                                "column": column,
                                "value": float(val),
                                "anomaly_type": "Numeric Outlier",
                                "method": "IQR",
                                "severity": "High",
                                "row_index": int(idx) + 1,
                                "description": f"Value {val} is outside the IQR fence [{lo:.2f}, {hi:.2f}]."
                            })

        # ── C. RARE CATEGORICAL VALUES ────────────────────────────────────────
        if not is_numeric_dtype and total_non_null >= 15 and uniqueness_ratio <= 0.80:
            vcounts = non_null_data.astype(str).str.strip().value_counts()
            for idx in non_null_indices:
                val = str(col_data.loc[idx]).strip()
                cnt = vcounts.get(val, 0)
                if cnt == 1 and (cnt / total_non_null) < 0.02:
                    anomalies.append({
                        "column": column,
                        "value": val,
                        "anomaly_type": "Rare Value",
                        "severity": "Medium",
                        "row_index": int(idx) + 1,
                        "description": "Value appears only once and is < 2% of entries. Possible typo or entry error."
                    })

        # ── D. TEXT LENGTH OUTLIERS — 3-Sigma ────────────────────────────────
        text_pred_types = ["Text_Description", "Name", "Address", "Text"]
        if pred_type in text_pred_types:
            str_lens = non_null_data.astype(str).str.len()
            if len(str_lens) >= 20:
                mu = str_lens.mean()
                sigma = str_lens.std()
                if sigma > 0:
                    lo_len = mu - 3 * sigma
                    hi_len = mu + 3 * sigma
                    text_flag_count = 0
                    for idx in str_lens.index:
                        if text_flag_count >= 15:
                            break
                        vlen = str_lens.loc[idx]
                        if vlen < lo_len or vlen > hi_len:
                            raw = str(col_data.loc[idx])
                            preview = raw[:50] + "…" if len(raw) > 50 else raw
                            anomalies.append({
                                "column": column,
                                "value_preview": preview,
                                "text_length": int(vlen),
                                "anomaly_type": "Text Length Outlier",
                                "method": "3-Sigma",
                                "severity": "Medium",
                                "row_index": int(idx) + 1,
                                "description": f"Text length {vlen} is outside 3-sigma range [{lo_len:.1f}, {hi_len:.1f}]."
                            })
                            text_flag_count += 1

    return anomalies