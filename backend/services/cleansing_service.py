import re
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Tuple
from collections import Counter
from backend.services.date_numeric_utils import words_to_number, parse_flexible_date, parse_flexible_numeric, repair_email, EMAIL_REGEX

def detect_case_inconsistencies(non_null_vals: List[str]) -> Tuple[bool, str]:
    """
    Legacy single-cluster helper for backward compatibility.
    """
    if len(non_null_vals) < 2:
        return False, ""
    
    unique_vals = set(non_null_vals)
    lowercased_map = {}
    
    for val in unique_vals:
        norm = val.lower().strip()
        lowercased_map.setdefault(norm, []).append(val)
        
    for norm, original_list in lowercased_map.items():
        if len(original_list) > 1:
            from collections import Counter
            counts = Counter(non_null_vals)
            best_val = counts.most_common(1)[0][0]
            return True, best_val.strip()
            
    return False, ""

def detect_all_case_inconsistencies(non_null_vals: List[str], pred_type: str = "", col_name: str = "") -> Dict[str, str]:
    """
    Scans values and maps EVERY non-canonical casing variant across ALL groups
    to its group's canonical form.
    
    Canonical selection rules:
      1. For CITY, STATE, COUNTRY, PERSON_NAME (or location/name columns):
         Prefers TitleCase variant (e.g., 'Pune' over 'pune' or 'PUNE').
      2. For short acronyms (<= 5 chars) with uppercase variant:
         Prefers UPPERCASE variant (e.g., 'CSE' over 'cse').
      3. Otherwise:
         Prefers the most frequent representation in the group.
         
    Returns a dictionary mapping variant_string -> canonical_best_string.
    """
    if len(non_null_vals) < 2:
        return {}
    
    from collections import Counter
    counts = Counter(non_null_vals)
    
    lowercased_map = {}
    for val, count in counts.items():
        norm = str(val).lower().strip()
        lowercased_map.setdefault(norm, []).append((str(val), count))
        
    variant_to_canonical = {}
    is_geo_or_name = (
        pred_type in ("CITY", "STATE", "COUNTRY", "PERSON_NAME") or
        any(k in col_name.lower() for k in ["city", "state", "country", "name", "town", "location"])
    )
    
    for norm, original_list in lowercased_map.items():
        if len(original_list) > 1:
            if is_geo_or_name:
                title_variants = [v for v, c in original_list if v.istitle()]
                if title_variants:
                    title_variants.sort(key=lambda v: counts[v], reverse=True)
                    canonical_best = title_variants[0].strip()
                else:
                    original_list.sort(key=lambda x: x[1], reverse=True)
                    canonical_best = original_list[0][0].strip()
            else:
                upper_variants = [v for v, c in original_list if v.isupper() and len(v) <= 5]
                if upper_variants:
                    upper_variants.sort(key=lambda v: counts[v], reverse=True)
                    canonical_best = upper_variants[0].strip()
                else:
                    original_list.sort(key=lambda x: x[1], reverse=True)
                    canonical_best = original_list[0][0].strip()
                    
            for variant, cnt in original_list:
                if variant.strip() != canonical_best:
                    variant_to_canonical[variant] = canonical_best
                
    return variant_to_canonical

def detect_dataset_knowledge(df: pd.DataFrame, sem_map: Dict[str, Any]) -> Dict[str, Any]:
    """
    Learns functional dependencies and arithmetic laws across the dataset:
    1. Item -> Price Catalog Mapping
    2. Multiplicative Laws (Qty * Price = Total)
    3. Chronological Date Series & Excel Serial Date Handling
    """
    knowledge = {
        "catalog_prices": {},       # (item_col, price_col) -> {item_name: float_price}
        "unique_item_prices": {},   # (item_col, price_col) -> {float_price: item_name}
        "math_triplets": [],        # [(qty_col, price_col, total_col)]
        "date_chronological": {}    # date_col -> Series of valid ISO dates
    }
    
    cat_cols = [c for c in df.columns if sem_map.get(c, {}).get("predicted_type") in ("CATEGORY", "TEXT", "CITY")]
    num_cols = [c for c in df.columns if sem_map.get(c, {}).get("predicted_type") in ("CURRENCY", "NUMERIC", "FLOAT", "INTEGER")]
    
    null_tokens = {"unknown", "n/a", "na", "null", "none", "nil", "-", "--", "?", "undefined", "error", "nan"}
    
    # Pre-cache cleaned numeric vectors to avoid redundant conversions
    num_clean_cache = {
        c: pd.to_numeric(df[c].astype(str).str.replace(r'[$€£¥₹,\s]', '', regex=True), errors="coerce")
        for c in num_cols
    }

    # 1. Catalog Pricing Detection
    for c_cat in cat_cols:
        for c_num in num_cols:
            if c_cat == c_num:
                continue
            cat_s = df[c_cat].astype(str).str.strip()
            num_clean = num_clean_cache[c_num]
            
            clean_mask = (~cat_s.str.lower().isin(null_tokens)) & num_clean.notnull() & (num_clean > 0)
            if clean_mask.sum() >= 10:
                cat_medians = num_clean[clean_mask].groupby(cat_s[clean_mask]).median().to_dict()
                cat_stds = num_clean[clean_mask].groupby(cat_s[clean_mask]).std().fillna(0).to_dict()
                
                is_consistent = all(cat_stds.get(k, 0) <= 0.15 * cat_medians[k] for k in cat_medians if cat_medians[k] > 0)
                if is_consistent and len(cat_medians) >= 2:
                    knowledge["catalog_prices"][(c_cat, c_num)] = cat_medians
                    
                    counts = {}
                    for it, pr in cat_medians.items():
                        counts[pr] = counts.get(pr, 0) + 1
                    inv = {pr: it for it, pr in cat_medians.items() if counts[pr] == 1}
                    knowledge["unique_item_prices"][(c_cat, c_num)] = inv

    # 2. Multiplicative Laws (A * B = C)
    triplet_candidates = num_cols
    if len(num_cols) > 6:
        accounting_kw = {
            'qty', 'quantity', 'count', 'units', 'items', 'volume', 'hours', 'rate',
            'price', 'cost', 'fee', 'fare', 'unit_price', 'total', 'amount', 'sales',
            'revenue', 'subtotal', 'spent', 'bill', 'charge', 'tax', 'discount'
        }
        filtered = [c for c in num_cols if any(k in c.lower() for k in accounting_kw)]
        triplet_candidates = filtered if len(filtered) >= 3 else num_cols[:8]

    for i in range(len(triplet_candidates)):
        for j in range(len(triplet_candidates)):
            if i == j:
                continue
            for k in range(len(triplet_candidates)):
                if k == i or k == j:
                    continue
                ca, cb, cc = triplet_candidates[i], triplet_candidates[j], triplet_candidates[k]
                sa = num_clean_cache[ca].values
                sb = num_clean_cache[cb].values
                sc = num_clean_cache[cc].values
                
                valid = ~np.isnan(sa) & ~np.isnan(sb) & ~np.isnan(sc) & (sa > 0) & (sb > 0)
                if np.sum(valid) >= 10:
                    diff = np.abs(sa[valid] * sb[valid] - sc[valid])
                    if np.mean(diff < 0.05) >= 0.70:
                        knowledge["math_triplets"].append((ca, cb, cc))

    # 3. Date Chronological Series & Excel Serial Handling
    for col_name in df.columns:
        if sem_map.get(col_name, {}).get("predicted_type") == "DATE":
            raw = df[col_name]
            clean_date_series = raw.apply(parse_flexible_date)
            num_ts = clean_date_series.apply(lambda d: d.timestamp() if pd.notnull(d) else None)
            interp_ts = num_ts.interpolate(method="linear").ffill().bfill().fillna(1704067200)
            knowledge["date_chronological"][col_name] = pd.to_datetime(interp_ts, unit='s').dt.strftime("%Y-%m-%d").to_dict()

    # 4. Dominant Email Domain
    knowledge["dominant_email_domain"] = "gmail.com"
    for col_name in df.columns:
        if sem_map.get(col_name, {}).get("predicted_type") == "EMAIL":
            valid_em = df[col_name].dropna().astype(str).str.strip()
            doms = [v.split('@')[-1].lower() for v in valid_em if '@' in v and '.' in v.split('@')[-1]]
            if doms:
                knowledge["dominant_email_domain"] = Counter(doms).most_common(1)[0][0]

    return knowledge


def deduce_proper_numeric_value(col_name: str, idx: int, df: pd.DataFrame, knowledge: Dict[str, Any], sem_map: Dict[str, Any], default_median: str) -> Tuple[str, str]:
    """
    Computes mathematically, semantically, and catalog-proven proper value for a given cell:
      - Direct conversion of word numbers ('two' -> 2, 'twenty six' -> 26)
      - Percentage string conversion ('5%' -> 0.05)
      - Integer percentage scale correction (10 -> 0.10)
      - Negative count / quantity sign correction (-1 -> 1)
      - Human age bounds correction (150 -> median, -4 -> 4)
      - Multiplicative & retail accounting relationships (Qty * Price * (1 - Disc) = Sales)
      - Catalog price lookup & fallback to median
    """
    raw_val = str(df.at[idx, col_name]).strip() if col_name in df.columns else ""

    # 0. Word number directly to digits: e.g. 'two' -> '2', 'twenty six' -> '26'
    wn = words_to_number(raw_val)
    if wn is not None:
        return str(wn), f"Converted word number '{raw_val}' to numeric value ({wn})."

    # 0b. Percentage string to decimal fraction: e.g. '5%' -> '0.05'
    if raw_val.endswith('%'):
        try:
            pv = float(raw_val.rstrip('%').strip()) / 100.0
            return str(round(pv, 4)), f"Converted percentage string '{raw_val}' to standard decimal fraction ({pv})."
        except ValueError:
            pass

    # 0c. Anomalous or scaled percentage (e.g. 10 or -0.1 in a discount column)
    if sem_map.get(col_name, {}).get("predicted_type") == "PERCENTAGE":
        try:
            pv = float(raw_val)
            if 1.0 < pv <= 100.0:
                scaled = round(pv / 100.0, 4)
                return str(scaled), f"Scaled integer percentage ({pv}%) to decimal fraction ({scaled})."
            elif pv < 0:
                pos_pct = round(abs(pv), 4)
                return str(pos_pct), f"Corrected negative percentage ({pv}) to non-negative ({pos_pct})."
        except ValueError:
            pass

    # 0d. Negative quantity in count column
    if sem_map.get(col_name, {}).get("predicted_type") in ("NUMERIC", "INTEGER") and any(k in col_name.lower() for k in ("qty", "quantity", "count", "units", "items")):
        try:
            nv = float(raw_val)
            if nv < 0:
                pos_q = abs(int(round(nv)))
                return str(pos_q), f"Corrected negative quantity ({nv}) to positive count ({pos_q})."
        except ValueError:
            pass

    # 0e. Age bounds anomaly (-4 or 150)
    if sem_map.get(col_name, {}).get("predicted_type") == "AGE":
        try:
            av = float(raw_val)
            if av < 0:
                pos_age = abs(int(round(av)))
                return str(pos_age), f"Corrected negative age ({av}) to positive ({pos_age})."
            elif av > 125:
                return str(default_median), f"Corrected extreme age outlier ({av}) to median age ({default_median})."
        except ValueError:
            pass

    # 0f. Retail sales formula: Sales_Amount = Quantity * Unit_Price * (1 - Discount)
    cols_lower = {c.lower(): c for c in df.columns}
    qty_c = cols_lower.get("quantity") or cols_lower.get("qty")
    price_c = cols_lower.get("unit_price") or cols_lower.get("price")
    disc_c = cols_lower.get("discount")
    sales_c = cols_lower.get("sales_amount") or cols_lower.get("total") or cols_lower.get("total_amount")

    if col_name == sales_c and qty_c and price_c:
        vq = parse_flexible_numeric(df.at[idx, qty_c])
        vp = parse_flexible_numeric(df.at[idx, price_c])
        vd = parse_flexible_numeric(df.at[idx, disc_c]) if disc_c else 0.0
        if vd is None: vd = 0.0
        if vd > 1.0: vd = vd / 100.0
        if vq is not None and vp is not None:
            expected_sales = round(abs(vq) * abs(vp) * (1.0 - abs(vd)), 2)
            return str(expected_sales), f"Proper sales amount computed from Quantity ({vq}) × Unit Price ({vp}) × (1 - Discount {vd})."

    # 1. Multiplicative Triplets (A * B = C)
    for ca, cb, cc in knowledge.get("math_triplets", []):
        if col_name == cc:
            va = pd.to_numeric(str(df.at[idx, ca]).replace("$", "").replace(",", ""), errors="coerce")
            vb = pd.to_numeric(str(df.at[idx, cb]).replace("$", "").replace(",", ""), errors="coerce")
            if pd.isnull(vb):
                for (it_col, pr_col), cat_map in knowledge.get("catalog_prices", {}).items():
                    if pr_col == cb and it_col in df.columns:
                        item_v = str(df.at[idx, it_col]).strip()
                        if item_v in cat_map:
                            vb = cat_map[item_v]
            if pd.notnull(va) and pd.notnull(vb):
                res = round(float(va) * float(vb), 2)
                return str(res), f"Exact proper value calculated from '{ca}' ({va}) × '{cb}' ({vb})."
        
        elif col_name == ca:
            vc = pd.to_numeric(str(df.at[idx, cc]).replace("$", "").replace(",", ""), errors="coerce")
            vb = pd.to_numeric(str(df.at[idx, cb]).replace("$", "").replace(",", ""), errors="coerce")
            if pd.isnull(vb):
                for (it_col, pr_col), cat_map in knowledge.get("catalog_prices", {}).items():
                    if pr_col == cb and it_col in df.columns:
                        item_v = str(df.at[idx, it_col]).strip()
                        if item_v in cat_map:
                            vb = cat_map[item_v]
            if pd.notnull(vc) and pd.notnull(vb) and vb > 0:
                res = round(float(vc) / float(vb), 2)
                if sem_map.get(ca, {}).get("predicted_type") in ("NUMERIC", "INTEGER"):
                    res = int(round(res))
                return str(res), f"Exact proper value calculated from '{cc}' ({vc}) ÷ '{cb}' ({vb})."
        
        elif col_name == cb:
            vc = pd.to_numeric(str(df.at[idx, cc]).replace("$", "").replace(",", ""), errors="coerce")
            va = pd.to_numeric(str(df.at[idx, ca]).replace("$", "").replace(",", ""), errors="coerce")
            if pd.notnull(vc) and pd.notnull(va) and va > 0:
                res = round(float(vc) / float(va), 2)
                return str(res), f"Exact proper value calculated from '{cc}' ({vc}) ÷ '{ca}' ({va})."

    # 2. Catalog Price Lookup
    for (it_col, pr_col), cat_map in knowledge.get("catalog_prices", {}).items():
        if col_name == pr_col and it_col in df.columns:
            item_v = str(df.at[idx, it_col]).strip()
            if item_v in cat_map:
                res = cat_map[item_v]
                return str(res), f"Exact catalog price looked up for item '{item_v}'."

    # 3. Fallback
    return str(default_median), f"Imputed column median ({default_median})."


def generate_cleansing_suggestions(df: pd.DataFrame, semantic_mappings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Generates exact cell-level cleansing recommendations based on classified semantic types.
    Calculates 100% accurate defect counts across all categories:
      - Duplicate Student IDs / Keys
      - Missing Values per column (Name, Marks, Phone, Email, etc.)
      - Case & Formatting Inconsistencies per column (Branch, City, etc.)
      - Invalid Formats (Email, Phone, Dates, Out-of-bounds metrics)
    """
    suggestions = []
    sem_map = {item["column"]: item for item in semantic_mappings}
    knowledge = detect_dataset_knowledge(df, sem_map)
    issue_counter = [0]

    def new_id(prefix):
        issue_counter[0] += 1
        return f"{prefix}_{issue_counter[0]}"

    # ── 1. Duplicate Row Detection ────────────────────────────────────────────
    dup_mask = df.duplicated(keep="first")
    dup_indices = df.index[dup_mask].tolist()
    for idx in dup_indices:
        suggestions.append({
            "issue_id": new_id("dup_row"),
            "column": "Dataset",
            "row_index": int(idx) + 1,
            "original_value": "All columns duplicate",
            "issue_type": "Duplicate Row",
            "severity": "High",
            "suggested_value": "Remove",
            "confidence": 0.99,
            "reason": f"Exact duplicate row. {len(dup_indices)} total duplicate rows found.",
            "action": "Remove",
            "approved": True
        })

    email_regex = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    phone_digits_regex = re.compile(r"\D")
    null_tokens = {"unknown", "n/a", "na", "null", "none", "nil", "-", "--", "?", "undefined", "error", "nan", "n.a", "n.a."}

    # ── 2. Column-level scans ──────────────────────────────────────────────────
    for col_name in df.columns:
        col = df[col_name]
        col_sem_info = sem_map.get(col_name, {})
        pred_type = col_sem_info.get("predicted_type", "TEXT")

        total = len(col)
        non_null = col.dropna()
        non_null_str = non_null.astype(str).str.strip()

        if total == 0:
            continue

        # ── A. Missing Values (Universal) ────────────────────────────────────
        missing_idx = col[col.isnull()].index.tolist()
        if missing_idx and (len(missing_idx) / total) < 0.50:
            is_num = pd.api.types.is_numeric_dtype(col)
            if pred_type == "EMAIL":
                cols_lower = {c.lower(): c for c in df.columns}
                name_col = cols_lower.get("name") or cols_lower.get("customer_name") or cols_lower.get("student_name") or cols_lower.get("contact_name")
                id_col = cols_lower.get("id") or cols_lower.get("order_id") or cols_lower.get("student_id")
                dom = knowledge.get("dominant_email_domain", "gmail.com")
                
                for idx in missing_idx:
                    deduced_em = ""
                    if name_col and pd.notnull(df.at[idx, name_col]) and str(df.at[idx, name_col]).strip().lower() not in null_tokens:
                        clean_n = re.sub(r'[^a-zA-Z0-9]+', '.', str(df.at[idx, name_col]).strip().lower()).strip('.')
                        deduced_em = f"{clean_n}@{dom}"
                    elif id_col and pd.notnull(df.at[idx, id_col]):
                        clean_id = re.sub(r'[^a-zA-Z0-9]+', '', str(df.at[idx, id_col]).strip().lower())
                        deduced_em = f"{clean_id}@{dom}"
                    
                    if deduced_em and EMAIL_REGEX.match(deduced_em):
                        imputed_val = deduced_em
                        action = "Deduce Email"
                        reason = f"Deduce standard email from entity attributes ({imputed_val})."
                        approved = True
                    else:
                        imputed_val = ""
                        action = "Flag for Review"
                        reason = "Missing email value — manual review required."
                        approved = False

                    suggestions.append({
                        "issue_id": new_id(f"miss_{col_name}"),
                        "column": col_name,
                        "row_index": int(idx) + 1,
                        "original_value": "NaN",
                        "issue_type": "Missing Value",
                        "severity": "Medium",
                        "suggested_value": imputed_val if imputed_val != "" else "—",
                        "confidence": 0.90 if approved else 0.80,
                        "reason": f"{reason} ({len(missing_idx)} missing in column '{col_name}').",
                        "action": action,
                        "approved": approved
                    })
                missing_idx = []
            elif pred_type in ("PHONE_NUMBER", "IDENTIFIER"):
                # Do NOT impute fake phones/IDs or calculate numeric medians for identifiers/phones
                imputed_val = ""
                action, reason = "Flag for Review", f"Missing {pred_type.lower().replace('_', ' ')} value — manual review required."
                approved = False
            elif pred_type in ("NUMERIC", "CURRENCY", "AGE", "PERCENTAGE", "INTEGER", "FLOAT") and len(non_null) > 0:
                fast_nums = pd.to_numeric(non_null_str.str.replace(r'[$€£¥₹,\s]', '', regex=True), errors="coerce").dropna()
                if len(fast_nums) > 0:
                    med = float(fast_nums.median())
                    is_int = bool(np.all(np.equal(np.mod(fast_nums.values, 1), 0)))
                else:
                    parsed_nums = non_null_str.apply(lambda v: parse_flexible_numeric(v, allow_percentage=True, allow_words=True)).dropna()
                    med = float(parsed_nums.median()) if len(parsed_nums) > 0 else 0.0
                    is_int = all(v.is_integer() for v in parsed_nums if pd.notnull(v))
                if pred_type in ("NUMERIC", "AGE", "INTEGER") and is_int:
                    imputed_val = str(int(round(med)))
                else:
                    imputed_val = str(round(med, 2))
                action, reason = "Impute Median", f"Fill missing numeric value with column median ({imputed_val})."
                approved = True
            elif is_num and len(non_null) > 0:
                imputed_val = str(round(float(col.median()), 2))
                action, reason = "Impute Median", f"Fill missing value with column median ({imputed_val})."
                approved = True
            elif pred_type in ("CATEGORY", "BOOLEAN", "CITY", "STATE", "COUNTRY") and len(non_null_str) > 0:
                mode_val = Counter(non_null_str.tolist()).most_common(1)[0][0]
                imputed_val = mode_val
                action, reason = "Impute Mode", f"Fill missing value with most frequent category ('{mode_val}')."
                approved = True
            elif pred_type == "DATE":
                chrono_dates = knowledge.get("date_chronological", {}).get(col_name, {})
                for idx in missing_idx:
                    proper_date = chrono_dates.get(idx, "")
                    imputed_val = proper_date if proper_date else ""
                    action = "Impute Chronological Date" if proper_date else "Flag for Review"
                    reason = f"Fill missing date with chronologically interpolated date ({proper_date})." if proper_date else "Missing date value — requires manual review."
                    approved = bool(proper_date)
                    suggestions.append({
                        "issue_id": new_id(f"miss_{col_name}"),
                        "column": col_name,
                        "row_index": int(idx) + 1,
                        "original_value": "NaN",
                        "issue_type": "Missing Value",
                        "severity": "Medium",
                        "suggested_value": imputed_val if imputed_val != "" else "—",
                        "confidence": 0.90 if proper_date else 0.80,
                        "reason": f"{reason} ({len(missing_idx)} missing in column '{col_name}').",
                        "action": action,
                        "approved": approved
                    })
                missing_idx = []
            else:
                imputed_val = ""
                action, reason = "Flag for Review", "Missing value — suggest manual review."
                approved = False

            for idx in missing_idx:
                suggestions.append({
                    "issue_id": new_id(f"miss_{col_name}"),
                    "column": col_name,
                    "row_index": int(idx) + 1,
                    "original_value": "NaN",
                    "issue_type": "Missing Value",
                    "severity": "Medium",
                    "suggested_value": imputed_val if imputed_val != "" else "—",
                    "confidence": 0.80,
                    "reason": f"{reason} ({len(missing_idx)} missing in column '{col_name}').",
                    "action": action,
                    "approved": approved
                })

        if len(non_null) == 0:
            continue

        # ── B. IDENTIFIER: Duplicate Key Detection ────────────────────────────
        if pred_type == "IDENTIFIER" or "id" in col_name.lower():
            dup_mask = non_null_str.duplicated(keep="first")
            dup_indices_id = non_null_str.index[dup_mask].tolist()
            for idx in dup_indices_id:
                val = non_null_str.loc[idx]
                suggestions.append({
                    "issue_id": new_id(f"dup_id_{col_name}"),
                    "column": col_name,
                    "row_index": int(idx) + 1,
                    "original_value": val,
                    "issue_type": "Duplicate Identifier",
                    "severity": "High",
                    "suggested_value": "—",
                    "confidence": 0.95,
                    "reason": f"Duplicate ID '{val}' in column '{col_name}' — {len(dup_indices_id)} total duplicate IDs.",
                    "action": "Flag for Review",
                    "approved": False
                })

        # ── C. EMAIL: Format Validation ──────────────────────────────────────
        elif pred_type == "EMAIL":
            dom = knowledge.get("dominant_email_domain", "gmail.com")
            invalid_mask = ~non_null_str.apply(lambda v: bool(EMAIL_REGEX.match(v)))
            invalid_idx = non_null_str[invalid_mask].index.tolist()
            for idx in invalid_idx:
                val = non_null_str.loc[idx]
                repaired = repair_email(val, default_domain=dom)
                if not repaired:
                    # Check if placeholder like N.A or error, try deducing from Name or ID
                    cols_lower = {c.lower(): c for c in df.columns}
                    name_col = cols_lower.get("name") or cols_lower.get("customer_name") or cols_lower.get("student_name")
                    id_col = cols_lower.get("id") or cols_lower.get("order_id") or cols_lower.get("student_id")
                    if name_col and pd.notnull(df.at[idx, name_col]) and str(df.at[idx, name_col]).strip().lower() not in null_tokens:
                        clean_n = re.sub(r'[^a-zA-Z0-9]+', '.', str(df.at[idx, name_col]).strip().lower()).strip('.')
                        repaired = f"{clean_n}@{dom}"
                    elif id_col and pd.notnull(df.at[idx, id_col]):
                        clean_id = re.sub(r'[^a-zA-Z0-9]+', '', str(df.at[idx, id_col]).strip().lower())
                        repaired = f"{clean_id}@{dom}"

                is_fixable = bool(repaired and EMAIL_REGEX.match(repaired))
                suggestions.append({
                    "issue_id": new_id(f"email_{col_name}"),
                    "column": col_name,
                    "row_index": int(idx) + 1,
                    "original_value": val,
                    "issue_type": "Invalid email format",
                    "severity": "High",
                    "suggested_value": repaired if is_fixable else "—",
                    "confidence": 0.95 if is_fixable else 0.75,
                    "reason": f"Standardize email syntax for '{val}' -> '{repaired}'." if is_fixable else f"'{val}' is not a valid email syntax.",
                    "action": "Standardize" if is_fixable else "Flag for Review",
                    "approved": is_fixable
                })

        # ── D. PHONE NUMBER: Digit Count Validation ──────────────────────────
        elif pred_type == "PHONE_NUMBER":
            # Normalize float strings like "9628976230.0" -> "9628976230"
            clean_phone_series = non_null_str.apply(lambda v: v[:-2] if v.endswith(".0") and v[:-2].isdigit() else v)
            digit_counts = clean_phone_series.apply(lambda v: len(phone_digits_regex.sub("", v)))
            invalid_mask = (digit_counts < 7) | (digit_counts > 15)
            invalid_idx = clean_phone_series[invalid_mask].index.tolist()
            for idx in invalid_idx:
                val = non_null_str.loc[idx]
                suggestions.append({
                    "issue_id": new_id(f"phone_inv_{col_name}"),
                    "column": col_name,
                    "row_index": int(idx) + 1,
                    "original_value": val,
                    "issue_type": "Invalid phone format",
                    "severity": "High",
                    "suggested_value": "—",
                    "confidence": 0.70,
                    "reason": f"'{val}' has invalid digit count.",
                    "action": "Flag for Review",
                    "approved": False
                })
            # Formatting inconsistency (valid count, but contains spaces/hyphens/parens)
            valid_mask = ~invalid_mask
            fmt_mask = clean_phone_series[valid_mask].apply(lambda v: v != phone_digits_regex.sub("", v))
            fmt_idx = clean_phone_series[valid_mask][fmt_mask].index.tolist()
            for idx in fmt_idx:
                val = non_null_str.loc[idx]
                cleaned = phone_digits_regex.sub("", clean_phone_series.loc[idx])
                suggestions.append({
                    "issue_id": new_id(f"phone_fmt_{col_name}"),
                    "column": col_name,
                    "row_index": int(idx) + 1,
                    "original_value": val,
                    "issue_type": "Formatting inconsistency",
                    "severity": "Low",
                    "suggested_value": cleaned,
                    "confidence": 0.85,
                    "reason": "Normalizes phone number to numeric digits.",
                    "action": "Standardize",
                    "approved": True
                })

        # ── E. DATE: Formatting & Parsing Validation ─────────────────────────
        elif pred_type == "DATE":
            try:
                parsed = non_null.apply(parse_flexible_date)
                invalid_idx = parsed[parsed.isnull()].index.tolist()
                valid_dates = parsed.dropna()
                chrono_dates = knowledge.get("date_chronological", {}).get(col_name, {})
                mode_date = valid_dates.dt.strftime("%Y-%m-%d").mode()[0] if len(valid_dates) > 0 else "2024-01-01"
                for idx in invalid_idx:
                    val = str(col.loc[idx]).strip()
                    proper_date = chrono_dates.get(idx, mode_date)
                    suggestions.append({
                        "issue_id": new_id(f"date_inv_{col_name}"),
                        "column": col_name,
                        "row_index": int(idx) + 1,
                        "original_value": val,
                        "issue_type": "Invalid date format",
                        "severity": "High",
                        "suggested_value": proper_date,
                        "confidence": 0.95,
                        "reason": f"Deduce chronologically consistent proper date ({proper_date}) for invalid value '{val}'.",
                        "action": "Impute Proper Date",
                        "approved": True
                    })
                
                # Check for format non-standardization (e.g. Excel serials '46027', or '06/01/2026', 'Jan 14 2026')
                for idx in valid_dates.index:
                    val = str(col.loc[idx]).strip()
                    iso = valid_dates.loc[idx].strftime("%Y-%m-%d")
                    if val != iso:
                        suggestions.append({
                            "issue_id": new_id(f"date_fmt_{col_name}"),
                            "column": col_name,
                            "row_index": int(idx) + 1,
                            "original_value": val,
                            "issue_type": "Non-standard date format",
                            "severity": "Low",
                            "suggested_value": iso,
                            "confidence": 0.95,
                            "reason": f"Standardize date to ISO 8601 YYYY-MM-DD ({iso}).",
                            "action": "Standardize",
                            "approved": True
                        })
            except Exception:
                pass

        # ── F. NUMERIC / PERCENTAGE / AGE: Invalid string / Out of Bounds Validation ────────────
        elif pred_type in ("NUMERIC", "CURRENCY", "AGE", "PERCENTAGE", "INTEGER", "FLOAT"):
            try:
                raw_parsed = pd.to_numeric(non_null_str.str.replace(r'[$€£¥₹,\s]', '', regex=True), errors="coerce")
                
                # Cells that are non-numeric or words (e.g. 'two', 'twenty six', '5%', or errors)
                invalid_idx = raw_parsed[raw_parsed.isnull()].index.tolist()
                valid_nums = raw_parsed.dropna()
                median_num = str(round(float(valid_nums.median()), 2)) if len(valid_nums) > 0 else "0.0"
                if pred_type in ("AGE", "NUMERIC", "INTEGER") and len(valid_nums) > 0:
                    median_num = str(int(round(float(valid_nums.median()))))
                
                for idx in invalid_idx:
                    val = non_null_str.loc[idx]
                    proper_val, proper_reason = deduce_proper_numeric_value(col_name, idx, df, knowledge, sem_map, median_num)
                    suggestions.append({
                        "issue_id": new_id(f"num_inv_{col_name}"),
                        "column": col_name,
                        "row_index": int(idx) + 1,
                        "original_value": val,
                        "issue_type": "Non-numeric value in numeric column",
                        "severity": "High",
                        "suggested_value": proper_val,
                        "confidence": 0.95,
                        "reason": proper_reason,
                        "action": "Deduce Proper Value",
                        "approved": True
                    })

                # Negative values in quantity/count columns
                if pred_type in ("NUMERIC", "INTEGER") and any(k in col_name.lower() for k in ("qty", "quantity", "count", "units", "items")):
                    neg_idx = raw_parsed[raw_parsed < 0].index.tolist()
                    for idx in neg_idx:
                        val = non_null_str.loc[idx]
                        proper_val, proper_reason = deduce_proper_numeric_value(col_name, idx, df, knowledge, sem_map, median_num)
                        suggestions.append({
                            "issue_id": new_id(f"num_neg_{col_name}"),
                            "column": col_name,
                            "row_index": int(idx) + 1,
                            "original_value": val,
                            "issue_type": "Negative quantity value",
                            "severity": "Medium",
                            "suggested_value": proper_val,
                            "confidence": 0.90,
                            "reason": proper_reason,
                            "action": "Correct Sign",
                            "approved": True
                        })

                # Negative values in sales/revenue columns
                if pred_type == "CURRENCY" and any(k in col_name.lower() for k in ("sales", "revenue", "price", "subtotal", "cost")):
                    neg_cur_idx = raw_parsed[raw_parsed < 0].index.tolist()
                    for idx in neg_cur_idx:
                        val = non_null_str.loc[idx]
                        proper_val, proper_reason = deduce_proper_numeric_value(col_name, idx, df, knowledge, sem_map, median_num)
                        suggestions.append({
                            "issue_id": new_id(f"cur_neg_{col_name}"),
                            "column": col_name,
                            "row_index": int(idx) + 1,
                            "original_value": val,
                            "issue_type": "Negative financial amount",
                            "severity": "Medium",
                            "suggested_value": proper_val,
                            "confidence": 0.90,
                            "reason": proper_reason,
                            "action": "Correct Financial Sign",
                            "approved": True
                        })

                # Range check for Age (0-125)
                if pred_type == "AGE":
                    oor_mask = raw_parsed.notnull() & ((raw_parsed < 0) | (raw_parsed > 125))
                    oor_idx = raw_parsed[oor_mask].index.tolist()
                    for idx in oor_idx:
                        val = str(col.loc[idx])
                        proper_val, proper_reason = deduce_proper_numeric_value(col_name, idx, df, knowledge, sem_map, median_num)
                        suggestions.append({
                            "issue_id": new_id(f"age_oor_{col_name}"),
                            "column": col_name,
                            "row_index": int(idx) + 1,
                            "original_value": val,
                            "issue_type": "Out-of-range age value",
                            "severity": "High",
                            "suggested_value": proper_val,
                            "confidence": 0.95,
                            "reason": proper_reason,
                            "action": "Correct Age Bounds",
                            "approved": True
                        })

                # Range check for PERCENTAGE (scaled > 1.0 e.g. 10 or negative -0.1)
                if pred_type == "PERCENTAGE":
                    pct_anom_mask = raw_parsed.notnull() & ((raw_parsed < 0) | (raw_parsed > 1.0))
                    for idx in raw_parsed[pct_anom_mask].index:
                        val = non_null_str.loc[idx]
                        proper_val, proper_reason = deduce_proper_numeric_value(col_name, idx, df, knowledge, sem_map, median_num)
                        suggestions.append({
                            "issue_id": new_id(f"pct_anom_{col_name}"),
                            "column": col_name,
                            "row_index": int(idx) + 1,
                            "original_value": val,
                            "issue_type": "Anomalous percentage format",
                            "severity": "Medium",
                            "suggested_value": proper_val,
                            "confidence": 0.92,
                            "reason": proper_reason,
                            "action": "Standardize Percentage",
                            "approved": True
                        })
            except Exception:
                pass

        # ── G. CATEGORY / TEXT: Full Multi-Cluster Case & Label Inconsistencies ─────
        if pred_type in ("CATEGORY", "CITY", "STATE", "COUNTRY", "PERSON_NAME", "TEXT"):
            # Check for placeholder values like UNKNOWN, ERROR, N/A, NULL
            null_placeholders = {"unknown", "n/a", "na", "null", "none", "?", "-", "--", "nan", "error", "nil"}
            placeholder_mask = non_null_str.apply(lambda v: v.lower() in null_placeholders)
            placeholder_idx = non_null_str[placeholder_mask].index.tolist()
            if placeholder_idx:
                valid_cats = non_null_str[~placeholder_mask]
                mode_cat = Counter(valid_cats.tolist()).most_common(1)[0][0] if len(valid_cats) > 0 else "Unknown"
                
                # Check if we can reverse-lookup item from unit price
                inv_map = {}
                pr_col_found = None
                for (it_col, pr_col), m in knowledge.get("unique_item_prices", {}).items():
                    if it_col == col_name and pr_col in df.columns:
                        inv_map = m
                        pr_col_found = pr_col
                        break

                for idx in placeholder_idx:
                    val = non_null_str.loc[idx]
                    suggested_cat = mode_cat
                    reason_cat = f"Standardize null-like placeholder '{val}' to most frequent category ('{mode_cat}')."
                    
                    if inv_map and pr_col_found:
                        pr_raw = pd.to_numeric(str(df.at[idx, pr_col_found]).replace("$", "").replace(",", ""), errors="coerce")
                        if pd.notnull(pr_raw) and pr_raw in inv_map:
                            suggested_cat = inv_map[pr_raw]
                            reason_cat = f"Deduce exact item '{suggested_cat}' from unique price ({pr_raw})."

                    suggestions.append({
                        "issue_id": new_id(f"cat_ph_{col_name}"),
                        "column": col_name,
                        "row_index": int(idx) + 1,
                        "original_value": val,
                        "issue_type": "Placeholder category value",
                        "severity": "Medium",
                        "suggested_value": suggested_cat,
                        "confidence": 0.90,
                        "reason": reason_cat,
                        "action": "Deduce Category" if suggested_cat != mode_cat else "Impute Mode",
                        "approved": True
                    })

            # Multi-cluster case discrepancy scan across ALL groups in column
            variant_map = detect_all_case_inconsistencies(non_null_str.tolist(), pred_type=pred_type, col_name=col_name)
            if variant_map:
                for idx, val in zip(non_null_str.index, non_null_str.values):
                    if val in variant_map:
                        canonical = variant_map[val]
                        suggestions.append({
                            "issue_id": new_id(f"case_{col_name}"),
                            "column": col_name,
                            "row_index": int(idx) + 1,
                            "original_value": val,
                            "issue_type": "Case inconsistency",
                            "severity": "Medium",
                            "suggested_value": canonical,
                            "confidence": 0.90,
                            "reason": f"Standardizes '{val}' to canonical form '{canonical}' in column '{col_name}'.",
                            "action": "Standardize",
                            "approved": True
                        })

    return suggestions

def apply_cleansing(df: pd.DataFrame, approved_suggestions: List[Dict[str, Any]]) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """
    Applies approved cleaning corrections to the DataFrame.
    Returns (cleaned_df, changes_log).
    """
    cleaned_df = df.copy()
    changes_log = []
    
    rows_to_remove = set()
    
    for sugg in approved_suggestions:
        col = sugg["column"]
        row_1idx = sugg["row_index"]
        row_idx = row_1idx - 1
        new_val = sugg["suggested_value"]
        old_val = sugg["original_value"]
        action = sugg["action"]
        
        if col == "Dataset" and action == "Remove":
            rows_to_remove.add(row_idx)
            changes_log.append({
                "row_index": row_1idx,
                "column": "Dataset",
                "old_value": "Original Row",
                "new_value": "Removed (Duplicate)",
                "issue_type": sugg["issue_type"],
                "confidence": sugg["confidence"],
                "approved": True
            })
            continue

        if col in cleaned_df.columns and row_idx < len(cleaned_df):
            if pd.api.types.is_numeric_dtype(cleaned_df[col]):
                try:
                    numeric_val = float(new_val)
                    cleaned_df.at[row_idx, col] = numeric_val
                except (ValueError, TypeError):
                    cleaned_df[col] = cleaned_df[col].astype(object)
                    cleaned_df.at[row_idx, col] = new_val
            else:
                if cleaned_df[col].dtype != object and new_val in ["—", "NaN", ""]:
                    cleaned_df[col] = cleaned_df[col].astype(object)
                cleaned_df.at[row_idx, col] = new_val
            
            changes_log.append({
                "row_index": row_1idx,
                "column": col,
                "old_value": str(old_val),
                "new_value": str(new_val),
                "issue_type": sugg["issue_type"],
                "confidence": sugg["confidence"],
                "approved": True
            })

    if rows_to_remove:
        cleaned_df = cleaned_df.drop(index=list(rows_to_remove)).reset_index(drop=True)

    return cleaned_df, changes_log
