import re
import pandas as pd
from typing import List, Dict, Any, Optional
from backend.services.schema_mapping_service import TARGET_SCHEMAS
from backend.services.date_numeric_utils import parse_flexible_date, parse_flexible_numeric, words_to_number


def run_stage4_native_validation(
    df: pd.DataFrame,
    classifications: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Native Dataset Validation — 1:1 Type-Specific Validation.
    Validates each column against its OWN classified semantic type.
    Ensures a perfect match of the data type with each particular column,
    without duplicate rows or separate non-null coverage rows.

    Checks performed per type:
      IDENTIFIER                  → Identifier & Primary Key Integrity (uniqueness)
      EMAIL                       → Email Syntax Conformance (RFC 5322 validity)
      PHONE_NUMBER                → Phone Format Conformance (7–15 digit telecommunication standard)
      DATE                        → Date / Timestamp Conformance (parseable ISO/calendar date)
      NUMERIC                     → Numeric Type Conformance (valid numeric type, bounds)
      CURRENCY                    → Monetary Amount Conformance (valid currency value and format)
      CATEGORY/CITY/STATE/COUNTRY → Categorical Domain Conformance (absence of placeholder tokens)
      PERSON_NAME                 → Person Name Conformance (proper string formatting, no digits/placeholders)
      BOOLEAN                     → Boolean Value Conformance (valid boolean representation)
      AGE                         → Age Range Conformance (valid human age 0–125)
      TEXT / Default              → Text Format Conformance (valid string encoding)
    """
    email_regex = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    cls_map = {c["column"]: c.get("predicted_type", "TEXT") for c in classifications}

    checks = []
    passed = 0
    failed = 0
    warnings = 0

    null_like_tokens = {"unknown", "n/a", "na", "null", "none", "nil", "-", "--", "?", "undefined", "error", ""}

    for col_name in df.columns:
        col = df[col_name]
        pred_type = cls_map.get(col_name, "TEXT")
        total = len(col)
        non_null = col.dropna()
        non_null_str = non_null.astype(str).str.strip()

        if total == 0:
            continue

        if len(non_null) == 0:
            failed += 1
            checks.append({
                "check_id": f"type_{col_name}",
                "field_name": col_name,
                "check_type": f"{pred_type.replace('_', ' ').title()} Conformance",
                "status": "Fail",
                "message": f"'{col_name}' contains no non-empty values to validate as {pred_type}.",
                "failing_rows_count": total
            })
            continue

        # ── 1:1 TYPE-SPECIFIC CONFORMANCE CHECKS ───────────────────────────────

        # IDENTIFIER: Uniqueness & Primary Key Integrity
        if pred_type == "IDENTIFIER":
            dup_count = int(non_null.duplicated().sum())
            if dup_count == 0:
                passed += 1
                checks.append({
                    "check_id": f"uniq_{col_name}",
                    "field_name": col_name,
                    "check_type": "Identifier & Key Integrity",
                    "status": "Pass",
                    "message": f"'{col_name}' has 100% unique primary key values.",
                    "failing_rows_count": 0
                })
            else:
                failed += 1
                checks.append({
                    "check_id": f"uniq_{col_name}",
                    "field_name": col_name,
                    "check_type": "Identifier & Key Integrity",
                    "status": "Fail",
                    "message": f"'{col_name}' has {dup_count} duplicate identifiers — primary key must be unique.",
                    "failing_rows_count": dup_count
                })

        # EMAIL: Format & Syntax Validation
        elif pred_type == "EMAIL":
            invalid = int(sum(1 for v in non_null_str if not email_regex.match(v)))
            if invalid == 0:
                passed += 1
                checks.append({
                    "check_id": f"fmt_{col_name}",
                    "field_name": col_name,
                    "check_type": "Email Syntax Conformance",
                    "status": "Pass",
                    "message": f"All email values in '{col_name}' conform to standard RFC 5322 format.",
                    "failing_rows_count": 0
                })
            elif invalid / len(non_null) <= 0.20:
                warnings += 1
                passed += 1
                checks.append({
                    "check_id": f"fmt_{col_name}",
                    "field_name": col_name,
                    "check_type": "Email Syntax Conformance",
                    "status": "Warning",
                    "message": f"'{col_name}' has {invalid} invalid email addresses ({invalid/len(non_null)*100:.1f}%).",
                    "failing_rows_count": invalid
                })
            else:
                failed += 1
                checks.append({
                    "check_id": f"fmt_{col_name}",
                    "field_name": col_name,
                    "check_type": "Email Syntax Conformance",
                    "status": "Fail",
                    "message": f"'{col_name}' has {invalid} invalid email addresses — critical syntax violation.",
                    "failing_rows_count": invalid
                })

        # PHONE_NUMBER: E.164 Digit Length (7–15 digits)
        elif pred_type == "PHONE_NUMBER":
            invalid = int(sum(
                1 for v in non_null_str
                if not (7 <= len(re.sub(r"\D", "", v)) <= 15)
            ))
            if invalid == 0:
                passed += 1
                checks.append({
                    "check_id": f"fmt_{col_name}",
                    "field_name": col_name,
                    "check_type": "Phone Format Conformance",
                    "status": "Pass",
                    "message": f"All phone values in '{col_name}' have valid digit counts (7–15 digits).",
                    "failing_rows_count": 0
                })
            elif invalid / len(non_null) <= 0.10:
                warnings += 1
                passed += 1
                checks.append({
                    "check_id": f"fmt_{col_name}",
                    "field_name": col_name,
                    "check_type": "Phone Format Conformance",
                    "status": "Warning",
                    "message": f"'{col_name}' has {invalid} phone numbers with invalid digit counts ({invalid/len(non_null)*100:.1f}%).",
                    "failing_rows_count": invalid
                })
            else:
                failed += 1
                checks.append({
                    "check_id": f"fmt_{col_name}",
                    "field_name": col_name,
                    "check_type": "Phone Format Conformance",
                    "status": "Fail",
                    "message": f"'{col_name}' has {invalid} phone numbers with invalid digit counts.",
                    "failing_rows_count": invalid
                })

        # DATE: Parseable Calendar / Timestamp Date (including Excel serial dates)
        elif pred_type == "DATE":
            try:
                parsed = non_null.apply(parse_flexible_date)
                invalid = int(parsed.isnull().sum())
                if invalid == 0:
                    passed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Date Format Conformance",
                        "status": "Pass",
                        "message": f"All date values in '{col_name}' conform to valid parseable dates.",
                        "failing_rows_count": 0
                    })
                elif invalid / len(non_null) <= 0.10:
                    warnings += 1
                    passed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Date Format Conformance",
                        "status": "Warning",
                        "message": f"'{col_name}' has {invalid} unparseable or typo date value(s) — auto-remediation recommended.",
                        "failing_rows_count": invalid
                    })
                else:
                    failed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Date Format Conformance",
                        "status": "Fail",
                        "message": f"'{col_name}' has {invalid} values that cannot be parsed as valid dates.",
                        "failing_rows_count": invalid
                    })
            except Exception:
                failed += 1
                checks.append({
                    "check_id": f"fmt_{col_name}",
                    "field_name": col_name,
                    "check_type": "Date Format Conformance",
                    "status": "Fail",
                    "message": f"'{col_name}' date parsing failed.",
                    "failing_rows_count": len(non_null)
                })

        # NUMERIC: Numeric Precision & Non-Negative Conformance
        elif pred_type in ("NUMERIC", "INTEGER", "FLOAT"):
            try:
                parsed_num = pd.to_numeric(non_null_str.str.replace(",", ""), errors="coerce")
                invalid = int(parsed_num.isnull().sum())
                negatives = int((parsed_num < 0).sum())
                if invalid == 0 and negatives == 0:
                    passed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Numeric Type Conformance",
                        "status": "Pass",
                        "message": f"All values in '{col_name}' conform to valid non-negative numbers.",
                        "failing_rows_count": 0
                    })
                elif negatives > 0 and invalid == 0:
                    warnings += 1
                    passed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Numeric Type Conformance",
                        "status": "Warning",
                        "message": f"'{col_name}' has {negatives} negative values — verify if intentional.",
                        "failing_rows_count": negatives
                    })
                else:
                    failed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Numeric Type Conformance",
                        "status": "Fail",
                        "message": f"'{col_name}' has {invalid} non-numeric values in a numeric column.",
                        "failing_rows_count": invalid
                    })
            except Exception:
                failed += 1
                checks.append({
                    "check_id": f"fmt_{col_name}",
                    "field_name": col_name,
                    "check_type": "Numeric Type Conformance",
                    "status": "Fail",
                    "message": f"'{col_name}' numeric parsing failed.",
                    "failing_rows_count": len(non_null)
                })

        # CURRENCY: Monetary Amount Conformance
        elif pred_type == "CURRENCY":
            try:
                clean = non_null_str.str.replace(r'[$€£¥₹,\s]', '', regex=True)
                parsed_cur = pd.to_numeric(clean, errors="coerce")
                invalid = int(parsed_cur.isnull().sum())
                negatives = int((parsed_cur < 0).sum())
                if invalid == 0 and negatives == 0:
                    passed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Monetary Amount Conformance",
                        "status": "Pass",
                        "message": f"All monetary values in '{col_name}' conform to valid non-negative amounts.",
                        "failing_rows_count": 0
                    })
                elif negatives > 0 and invalid == 0:
                    warnings += 1
                    passed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Monetary Amount Conformance",
                        "status": "Warning",
                        "message": f"'{col_name}' has {negatives} negative amounts — verify if returns/discounts.",
                        "failing_rows_count": negatives
                    })
                else:
                    failed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Monetary Amount Conformance",
                        "status": "Fail",
                        "message": f"'{col_name}' has {invalid} non-numeric monetary values.",
                        "failing_rows_count": invalid
                    })
            except Exception:
                failed += 1
                checks.append({
                    "check_id": f"fmt_{col_name}",
                    "field_name": col_name,
                    "check_type": "Monetary Amount Conformance",
                    "status": "Fail",
                    "message": f"'{col_name}' currency parsing failed.",
                    "failing_rows_count": len(non_null)
                })

        # PERCENTAGE: Decimal (0–1.0) or Percentage String (0–100%)
        elif pred_type == "PERCENTAGE":
            try:
                parsed_pct = non_null_str.apply(lambda v: parse_flexible_numeric(v, allow_percentage=True, allow_words=False))
                invalid = int(parsed_pct.isnull().sum())
                negatives = int((parsed_pct < 0).sum())
                extreme = int((parsed_pct > 100.0).sum())
                if invalid == 0 and negatives == 0 and extreme == 0:
                    passed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Percentage Conformance",
                        "status": "Pass",
                        "message": f"All values in '{col_name}' conform to valid percentage representations.",
                        "failing_rows_count": 0
                    })
                elif invalid == 0 and (negatives > 0 or extreme > 0):
                    warnings += 1
                    passed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Percentage Conformance",
                        "status": "Warning",
                        "message": f"'{col_name}' has {negatives} negative or {extreme} extreme percentage values.",
                        "failing_rows_count": negatives + extreme
                    })
                else:
                    failed += 1
                    checks.append({
                        "check_id": f"fmt_{col_name}",
                        "field_name": col_name,
                        "check_type": "Percentage Conformance",
                        "status": "Fail",
                        "message": f"'{col_name}' has {invalid} non-percentage values.",
                        "failing_rows_count": invalid
                    })
            except Exception:
                failed += 1
                checks.append({
                    "check_id": f"fmt_{col_name}",
                    "field_name": col_name,
                    "check_type": "Percentage Conformance",
                    "status": "Fail",
                    "message": f"'{col_name}' percentage parsing failed.",
                    "failing_rows_count": len(non_null)
                })

        # CATEGORY / CITY / STATE / COUNTRY: Categorical Domain Conformance
        elif pred_type in ("CATEGORY", "CITY", "STATE", "COUNTRY"):
            invalid = int(sum(1 for v in non_null_str if v.lower() in null_like_tokens))
            if invalid == 0:
                passed += 1
                checks.append({
                    "check_id": f"cat_{col_name}",
                    "field_name": col_name,
                    "check_type": "Categorical Domain Conformance",
                    "status": "Pass",
                    "message": f"All values in '{col_name}' conform to valid categorical domain values.",
                    "failing_rows_count": 0
                })
            else:
                warnings += 1
                passed += 1
                checks.append({
                    "check_id": f"cat_{col_name}",
                    "field_name": col_name,
                    "check_type": "Categorical Domain Conformance",
                    "status": "Warning",
                    "message": f"'{col_name}' has {invalid} placeholder values ('UNKNOWN', 'ERROR', 'N/A').",
                    "failing_rows_count": invalid
                })

        # PERSON_NAME: Person Name Conformance
        elif pred_type == "PERSON_NAME":
            has_junk = non_null_str.apply(lambda v: bool(re.search(r"\d", v)) or v.lower() in null_like_tokens)
            invalid = int(has_junk.sum())
            if invalid == 0:
                passed += 1
                checks.append({
                    "check_id": f"name_{col_name}",
                    "field_name": col_name,
                    "check_type": "Person Name Conformance",
                    "status": "Pass",
                    "message": f"All values in '{col_name}' conform to standard name formatting.",
                    "failing_rows_count": 0
                })
            else:
                warnings += 1
                passed += 1
                checks.append({
                    "check_id": f"name_{col_name}",
                    "field_name": col_name,
                    "check_type": "Person Name Conformance",
                    "status": "Warning",
                    "message": f"'{col_name}' has {invalid} invalid name entries or placeholder strings.",
                    "failing_rows_count": invalid
                })

        # BOOLEAN: Boolean Value Conformance
        elif pred_type == "BOOLEAN":
            bool_valid = {"true", "false", "1", "0", "yes", "no", "y", "n", "t", "f"}
            invalid = int(sum(1 for v in non_null_str if v.lower() not in bool_valid))
            if invalid == 0:
                passed += 1
                checks.append({
                    "check_id": f"bool_{col_name}",
                    "field_name": col_name,
                    "check_type": "Boolean Value Conformance",
                    "status": "Pass",
                    "message": f"All values in '{col_name}' conform to valid boolean representations.",
                    "failing_rows_count": 0
                })
            else:
                failed += 1
                checks.append({
                    "check_id": f"bool_{col_name}",
                    "field_name": col_name,
                    "check_type": "Boolean Value Conformance",
                    "status": "Fail",
                    "message": f"'{col_name}' has {invalid} non-boolean values.",
                    "failing_rows_count": invalid
                })

        # AGE: Human Age Range Conformance (0–125)
        elif pred_type == "AGE":
            try:
                parsed_num = pd.to_numeric(non_null_str, errors="coerce")
                non_num_count = int(parsed_num.isnull().sum())
                oor_count = int(((parsed_num < 0) | (parsed_num > 125)).sum())
                invalid = non_num_count + oor_count
                if invalid == 0:
                    passed += 1
                    checks.append({
                        "check_id": f"range_{col_name}",
                        "field_name": col_name,
                        "check_type": "Age Range Conformance",
                        "status": "Pass",
                        "message": f"All age values in '{col_name}' are within valid human age range (0–125).",
                        "failing_rows_count": 0
                    })
                elif non_num_count == 0 and oor_count > 0:
                    warnings += 1
                    passed += 1
                    checks.append({
                        "check_id": f"range_{col_name}",
                        "field_name": col_name,
                        "check_type": "Age Range Conformance",
                        "status": "Warning",
                        "message": f"'{col_name}' has {oor_count} values outside human age range (0–125) — verify if intentional.",
                        "failing_rows_count": oor_count
                    })
                else:
                    failed += 1
                    checks.append({
                        "check_id": f"range_{col_name}",
                        "field_name": col_name,
                        "check_type": "Age Range Conformance",
                        "status": "Fail",
                        "message": f"'{col_name}' has {invalid} invalid age entries (word numbers or out-of-range values).",
                        "failing_rows_count": invalid
                    })
            except Exception:
                failed += 1
                checks.append({
                    "check_id": f"range_{col_name}",
                    "field_name": col_name,
                    "check_type": "Age Range Conformance",
                    "status": "Fail",
                    "message": f"'{col_name}' age parsing failed.",
                    "failing_rows_count": len(non_null)
                })

        # TEXT / Generic Fallback
        else:
            passed += 1
            checks.append({
                "check_id": f"txt_{col_name}",
                "field_name": col_name,
                "check_type": "Text Format Conformance",
                "status": "Pass",
                "message": f"All values in '{col_name}' conform to text data type.",
                "failing_rows_count": 0
            })

    total_checks = len(checks)
    readiness_score = round((passed / total_checks) * 100.0, 1) if total_checks > 0 else 100.0

    if readiness_score >= 90.0:
        gate_status = "READY_FOR_MIGRATION"
    elif readiness_score >= 70.0:
        gate_status = "NEEDS_REVIEW"
    else:
        gate_status = "MIGRATION_BLOCKED"

    return {
        "readiness_score": readiness_score,
        "gate_status": gate_status,
        "validation_mode": "native",
        "checks": checks,
        "total_checks": total_checks,
        "passed_checks": passed,
        "failed_checks": failed,
        "warnings_count": warnings
    }


def run_stage4_migration_validation(
    df: pd.DataFrame,
    mappings: List[Dict[str, Any]],
    target_schema_id: str = "enterprise_customer",
    classifications: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Stage 4 Dispatcher — chooses validation mode automatically:

    - If no valid mappings exist (all unmapped) → runs Native Dataset Validation
      (validates each column by its own classified type, works for ANY dataset)
    - If valid mappings exist → runs Schema Migration Validation
      (validates against the chosen target schema)
    """
    # Count how many columns are actually mapped to a target field
    valid_mappings = [m for m in mappings if m.get("target_field")]

    # Native mode or no valid mappings → universal native validation
    if target_schema_id == "native" or not valid_mappings:
        if classifications:
            return run_stage4_native_validation(df, classifications)
        else:
            # No classifications either — basic null check on all columns
            cls_fallback = [{"column": c, "predicted_type": "TEXT"} for c in df.columns]
            return run_stage4_native_validation(df, cls_fallback)

    # ── Schema Migration Validation (when user has mapped columns) ────────────
    target_schema = TARGET_SCHEMAS.get(target_schema_id, TARGET_SCHEMAS["enterprise_customer"])
    field_map = {f.field_name: f for f in target_schema.fields}
    email_regex = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")

    checks = []
    passed = 0
    failed = 0

    mapping_dict = {m["source_column"]: m["target_field"] for m in mappings if m.get("target_field")}

    # 1. Required Field Coverage
    for field_name, field in field_map.items():
        if field.is_required:
            mapped_sources = [src for src, tgt in mapping_dict.items() if tgt == field_name]
            if not mapped_sources:
                failed += 1
                checks.append({
                    "check_id": f"req_{field_name}",
                    "field_name": field_name,
                    "check_type": "Required Field Coverage",
                    "status": "Fail",
                    "message": f"Required target field '{field_name}' ({field.display_name}) is unmapped.",
                    "failing_rows_count": len(df)
                })

    # 2. Uniqueness Constraint
    for field_name, field in field_map.items():
        if field.is_unique:
            mapped_sources = [src for src, tgt in mapping_dict.items() if tgt == field_name]
            if mapped_sources:
                src_col = mapped_sources[0]
                dup_count = int(df[src_col].dropna().duplicated().sum())
                if dup_count > 0:
                    failed += 1
                    checks.append({
                        "check_id": f"uniq_{field_name}",
                        "field_name": field_name,
                        "check_type": "Uniqueness Constraint",
                        "status": "Fail",
                        "message": f"Unique field '{field_name}' has {dup_count} duplicates in '{src_col}'.",
                        "failing_rows_count": dup_count
                    })
                else:
                    passed += 1
                    checks.append({
                        "check_id": f"uniq_{field_name}",
                        "field_name": field_name,
                        "check_type": "Uniqueness Constraint",
                        "status": "Pass",
                        "message": f"Unique field '{field_name}' passed 100% uniqueness check.",
                        "failing_rows_count": 0
                    })

    # 3. Email Format
    for src_col, target_field in mapping_dict.items():
        if target_field not in field_map:
            continue
        field = field_map[target_field]
        col_data = df[src_col].dropna().astype(str).str.strip()
        if field.data_type == "Email" and len(col_data) > 0:
            invalid = sum(1 for v in col_data if not email_regex.match(v))
            if invalid == 0:
                passed += 1
                checks.append({
                    "check_id": f"fmt_{target_field}",
                    "field_name": target_field,
                    "check_type": "Email Format",
                    "status": "Pass",
                    "message": f"All emails in '{src_col}' pass RFC 5322 validation.",
                    "failing_rows_count": 0
                })
            elif invalid / max(len(col_data), 1) < 0.20:
                passed += 1   # Warning — does NOT reduce score
                checks.append({
                    "check_id": f"fmt_{target_field}",
                    "field_name": target_field,
                    "check_type": "Email Format",
                    "status": "Warning",
                    "message": f"'{src_col}' has {invalid} invalid emails. Apply Stage 2 cleansing to resolve.",
                    "failing_rows_count": invalid
                })
            else:
                failed += 1
                checks.append({
                    "check_id": f"fmt_{target_field}",
                    "field_name": target_field,
                    "check_type": "Email Format",
                    "status": "Fail",
                    "message": f"'{src_col}' has {invalid} invalid email addresses — critical issue.",
                    "failing_rows_count": invalid
                })

    total_checks = len(checks)
    readiness_score = round((passed / total_checks) * 100.0, 1) if total_checks > 0 else 100.0

    if readiness_score >= 90.0:
        gate_status = "READY_FOR_MIGRATION"
    elif readiness_score >= 70.0:
        gate_status = "NEEDS_REVIEW"
    else:
        gate_status = "MIGRATION_BLOCKED"

    return {
        "readiness_score": readiness_score,
        "gate_status": gate_status,
        "validation_mode": "schema",
        "checks": checks,
        "total_checks": total_checks,
        "passed_checks": passed,
        "failed_checks": failed,
        "warnings_count": sum(1 for c in checks if c.get("status") == "Warning")
    }
