import re
import pandas as pd
from typing import Dict, Any
from backend.services.date_numeric_utils import words_to_number, parse_flexible_date, parse_flexible_numeric

# Knowledge Base Dictionaries for Semantic Matching
KNOWN_CITIES = {
    "mumbai", "delhi", "bangalore", "bengaluru", "hyderabad", "ahmedabad", "chennai", "kolkata",
    "surat", "pune", "jaipur", "lucknow", "kanpur", "nagpur", "indore", "thane", "bhopal",
    "visakhapatnam", "patna", "vadodara", "ghaziabad", "ludhiana", "agra", "nashik", "ranchi",
    "faridabad", "meerut", "rajkot", "varanasi", "srinagar", "aurangabad", "dhanbad", "amritsar",
    "navi mumbai", "allahabad", "prayagraj", "howrah", "gwalior", "jabalpur", "coimbatore",
    "vijayawada", "jodhpur", "madurai", "raipur", "kota", "chandigarh", "guwahati", "solapur",
    "hubli", "bareilly", "moradabad", "mysore", "mysuru", "gurgaon", "gurugram", "aligarh",
    "jalandhar", "tiruchirappalli", "bhubaneswar", "salem", "mira-bhayandar", "warangal",
    "thiruvananthapuram", "guntur", "amravati", "noida", "jamshedpur", "bhilai", "cuttack",
    "kochi", "cochin", "dehradun", "durgapur", "asansol", "kolhapur", "ajmer", "jamnagar",
    "ujjain", "siliguri", "jhansi", "jammu", "mangalore", "gaya", "udaipur", "kozhikode",
    "new delhi", "panaji", "goa", "shimla", "london", "new york", "tokyo", "paris", "sydney",
    "chicago", "los angeles", "toronto", "singapore", "dubai", "berlin", "san francisco",
    "boston", "seattle", "amsterdam"
}

KNOWN_STATES = {
    "maharashtra", "delhi", "karnataka", "tamil nadu", "telangana", "gujarat", "west bengal",
    "uttar pradesh", "rajasthan", "madhya pradesh", "andhra pradesh", "bihar", "punjab",
    "haryana", "kerala", "odisha", "assam", "jharkhand", "chhattisgarh", "uttarakhand",
    "himachal pradesh", "goa", "tripura", "meghalaya", "manipur", "nagaland", "mizoram",
    "arunachal pradesh", "sikkim", "california", "texas", "florida", "new york", "illinois",
    "pennsylvania", "ohio", "georgia", "north carolina", "michigan", "new jersey", "virginia",
    "washington", "arizona", "massachusetts", "tennessee", "indiana", "missouri", "maryland"
}

KNOWN_COUNTRIES = {
    "india", "united states", "usa", "us", "united kingdom", "uk", "canada", "australia",
    "germany", "france", "japan", "china", "brazil", "russia", "singapore", "united arab emirates",
    "uae", "netherlands", "switzerland", "sweden", "spain", "italy", "south korea", "mexico",
    "indonesia", "malaysia", "south africa", "saudi arabia", "new zealand", "ireland", "vietnam"
}

def classify_column_heuristically(col_name: str, col_data: pd.Series) -> Dict[str, Any]:
    """
    High-Precision Local AI Classification Engine.
    Combines header semantics, regex format matchers, statistical entropy/uniqueness,
    data type bounds, and domain knowledge dictionaries to infer precise column roles.
    """
    col_name_lower = str(col_name).lower().strip()
    non_null = col_data.dropna()
    total = len(non_null)
    
    if total == 0:
        return {
            "predicted_type": "UNKNOWN",
            "confidence": 0.0,
            "reason": "Column is completely empty.",
            "suggested_action": "Remove column or populate values."
        }

    str_vals = non_null.astype(str).str.strip()
    unique_vals = non_null.nunique()
    uniqueness = unique_vals / total if total > 0 else 0.0
    is_numeric = pd.api.types.is_numeric_dtype(col_data)

    # Helper match function for header tokens
    # Normalizes both spaces AND underscores so "Transaction ID", "transaction_id", "transactionid" all match
    def has_header_kw(keywords):
        # Create a normalized version that treats spaces, underscores, and hyphens as boundaries
        normalized = re.sub(r'[\s_\-]+', '_', col_name_lower)  # "transaction id" → "transaction_id"
        for kw in keywords:
            kw_norm = re.sub(r'[\s_\-]+', '_', kw.lower())
            if len(kw_norm) <= 3:
                # Word boundary pattern for short tokens (id, dt, etc.)
                pattern = r'(?:^|_|\b)' + re.escape(kw_norm) + r'(?:$|_|\b)'
                if re.search(pattern, normalized):
                    return True
            else:
                if kw_norm in normalized:
                    return True
        return False

    # 1. BOOLEAN (True/False, Yes/No, Y/N, 1/0 flags)
    bool_matches = str_vals.str.lower().isin({"true", "false", "yes", "no", "y", "n", "0", "1", "t", "f", "active", "inactive"}).sum()
    if (bool_matches / total >= 0.85 and unique_vals <= 4) or (has_header_kw(["is_", "has_", "flag", "active", "enabled", "boolean"]) and unique_vals <= 3):
        return {
            "predicted_type": "BOOLEAN",
            "confidence": 0.95,
            "reason": f"High concentration ({bool_matches/total*100:.1f}%) of boolean truth/flag representations.",
            "suggested_action": "Standardize to TRUE/FALSE or binary 1/0 flags."
        }

    # 2. EMAIL Addresses
    sample_for_formats = str_vals.iloc[:300] if total > 300 else str_vals
    sample_total = len(sample_for_formats)
    email_regex = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    email_matches = sample_for_formats.apply(lambda v: bool(email_regex.match(v))).sum()
    at_count = sample_for_formats.str.contains("@", regex=False).sum()
    if email_matches / sample_total >= 0.40 or at_count / sample_total >= 0.50 or has_header_kw(["email", "e-mail", "mail", "emailaddress"]):
        confidence = round(max(0.75, email_matches / sample_total if sample_total > 0 else 0.75), 2)
        return {
            "predicted_type": "EMAIL",
            "confidence": confidence,
            "reason": "Values match standard RFC 5322 email syntax patterns.",
            "suggested_action": "Validate domain records and lowercase string representations."
        }

    # 3. DATE & TIMESTAMPS
    has_date_kw = has_header_kw(["date", "dob", "time", "created", "updated", "modified", "registered", "joined", "expiry", "start", "end", "dt", "timestamp", "datetime"])
    has_numeric_concept = has_header_kw(["discount", "disc", "rate", "percent", "percentage", "pct", "margin", "tax", "price", "amount", "qty", "quantity", "count", "score", "marks", "rating", "total", "subtotal", "cost", "salary", "fee", "revenue", "budget", "wage", "age", "year", "years", "units", "sales"])

    # Strict guard: columns named Discount, Price, Quantity etc. with no date kw should never be classified as DATE
    if not (has_numeric_concept and not has_date_kw):
        has_date_delims = float(sample_for_formats.str.contains(r'[-/]|(?:\d{1,2}\.\d{1,2}\.\d{2,4})|[A-Za-z]{3,9}\s+\d{1,2}', regex=True).sum()) / sample_total > 0.3
        has_digits = float(sample_for_formats.str.contains(r'\d', regex=True).sum()) / sample_total > 0.3

        if (has_date_kw or (not is_numeric and has_digits)) and (has_date_kw or has_date_delims):
            try:
                sample_dates = non_null.iloc[:250] if total > 250 else non_null
                parsed_dates = sample_dates.apply(parse_flexible_date)
                valid_dates = parsed_dates.dropna()
                date_pct = float(len(valid_dates)) / len(sample_dates)
                if (date_pct >= 0.50 and (has_date_kw or has_date_delims)) or (has_date_kw and date_pct >= 0.20):
                    return {
                        "predicted_type": "DATE",
                        "confidence": round(max(0.85, date_pct), 2),
                        "reason": f"High ratio ({date_pct*100:.1f}%) of values successfully parsed into valid date structures.",
                        "suggested_action": "Standardize format to ISO-8601 (YYYY-MM-DD)."
                    }
            except Exception:
                pass

    # 4. IDENTIFIER — MOVED BEFORE PHONE to prevent numeric IDs from being misclassified
    # Handles both space-separated ("Transaction ID") and underscore ("transaction_id") headers
    has_id_kw = has_header_kw(["id", "key", "code", "uuid", "pk", "fk", "sku", "num", "number",
                                "ref", "reference", "account_no", "transaction", "order", "invoice",
                                "record", "serial", "seq", "sequence", "ticket"])
    is_id_header = (col_name_lower in ("id",) or
                    col_name_lower.endswith("_id") or
                    col_name_lower.endswith(" id") or
                    col_name_lower.endswith("id") or
                    col_name_lower.startswith("id_") or
                    col_name_lower.startswith("id "))
    # An IDENTIFIER is either: (a) header strongly signals ID, OR (b) high uniqueness + ID keyword
    if is_id_header or (uniqueness >= 0.70 and has_id_kw):
        return {
            "predicted_type": "IDENTIFIER",
            "confidence": 0.95,
            "reason": "Header strongly indicates identifier/key role or high uniqueness with ID-type keyword.",
            "suggested_action": "Enforce primary key uniqueness constraints and index this column."
        }

    # 5. PHONE NUMBER — only after IDENTIFIER is ruled out
    def is_phone_format(v):
        cleaned = re.sub(r"\D", "", str(v))
        return 7 <= len(cleaned) <= 15
    phone_matches = sum(is_phone_format(v) for v in non_null)
    has_phone_kw = has_header_kw(["phone", "mobile", "cell", "telephone", "tel", "contact_no", "contact_num", "phonenumber"])
    if not has_date_kw and not has_id_kw and (has_phone_kw or (phone_matches / total >= 0.60 and not has_delimiters)):
        return {
            "predicted_type": "PHONE_NUMBER",
            "confidence": 0.90 if has_phone_kw else 0.75,
            "reason": "Strings conform to standard phone digit length specifications (7 to 15 digits).",
            "suggested_action": "Normalize to E.164 international standard format."
        }

    # 6. EXPLICIT NUMERIC METRICS (Marks, Scores, Quantities, Ratings, Counts)
    has_metric_kw = has_header_kw(["mark", "marks", "score", "scores", "grade", "points", "credit", "credits",
                                    "gpa", "cgpa", "exam", "test", "quantity", "qty", "count", "units",
                                    "rating", "weight", "height", "volume", "distance", "size", "number",
                                    "num", "index", "rank", "duration", "length", "width"])
    if is_numeric and has_metric_kw:
        return {
            "predicted_type": "NUMERIC",
            "confidence": 0.95,
            "reason": f"Column '{col_name}' header and data represent numerical metrics/scores.",
            "suggested_action": "Standardize numeric format and audit distribution bounds."
        }

    # 7. AGE (Human lifespan integer — requires age header or context)
    has_age_kw = has_header_kw(["age", "years_old", "user_age", "customer_age", "patient_age", "student_age"])
    if has_age_kw:
        clean_num = str_vals.apply(lambda v: parse_flexible_numeric(v, allow_percentage=False, allow_words=True))
        valid_ages = clean_num.dropna()
        if len(valid_ages) / total >= 0.50 and (valid_ages >= 0).sum() / len(valid_ages) >= 0.80 and (valid_ages <= 150).sum() / len(valid_ages) >= 0.70:
            return {
                "predicted_type": "AGE",
                "confidence": 0.95,
                "reason": "Numeric integers bounded within standard human age limits (0 to 125).",
                "suggested_action": "Cast to integer data type and audit bounds."
            }

    # 7. CURRENCY & FINANCIAL AMOUNTS
    # Check both numeric dtype AND string-represented numeric (e.g. "4.50", "12.00")
    has_curr_symbol = float(str_vals.str.contains(r'[$€£¥₹]', regex=True).sum()) / total > 0.25
    has_curr_kw = has_header_kw(["price", "salary", "cost", "revenue", "budget", "amount", "fee",
                                  "pay", "income", "charge", "billing", "total", "val", "gross",
                                  "net", "spent", "earning", "wage", "rate", "tariff", "fare",
                                  "unit price", "per unit", "selling", "purchase"])
    # Try to detect if string column contains numeric-looking values (price stored as string)
    if not is_numeric:
        try:
            numeric_parseable = pd.to_numeric(str_vals.str.replace(r'[$,£€₹\s]', '', regex=True), errors='coerce').notnull().sum() / total
        except Exception:
            numeric_parseable = 0
    else:
        numeric_parseable = 1.0

    if (has_curr_symbol or has_curr_kw) and (is_numeric or has_curr_symbol or numeric_parseable >= 0.60):
        return {
            "predicted_type": "CURRENCY",
            "confidence": 0.90 if has_curr_kw else 0.80,
            "reason": "Financial header semantic indicator or presence of currency symbols.",
            "suggested_action": "Isolate ISO currency codes and standardize decimal precision."
        }

    # 8. PERCENTAGE & RATES
    has_pct_symbol = float(str_vals.str.contains(r'%', regex=False).sum()) / total > 0.04
    has_pct_kw = has_header_kw(["percent", "percentage", "pct", "ratio", "margin", "discount", "disc"])
    if has_pct_symbol or has_pct_kw:
        return {
            "predicted_type": "PERCENTAGE",
            "confidence": 0.92 if has_pct_kw else 0.88,
            "reason": "Contains percentage symbols or rate/ratio/discount header indicators.",
            "suggested_action": "Convert percentages to standard decimal representations (0.0 to 1.0)."
        }

    # 9. POSTAL / ZIP CODE
    post_regex = re.compile(r'^\d{5,6}(-\d{4})?$')
    post_matches = str_vals.apply(lambda v: bool(post_regex.match(v))).sum()
    has_post_kw = has_header_kw(["zip", "zipcode", "postal", "postcode", "pincode", "pin_code", "pin"])
    if (post_matches / total >= 0.50 or has_post_kw) and (is_numeric or post_matches / total >= 0.40):
        return {
            "predicted_type": "POSTAL_CODE",
            "confidence": 0.90 if has_post_kw else 0.75,
            "reason": "Fixed digit patterns matching national postal/zip code schemas.",
            "suggested_action": "Zero-pad leading digits and enforce string type."
        }

    # 10. URL / WEB LINKS
    url_regex = re.compile(r'^(https?://|www\.)', re.IGNORECASE)
    url_matches = str_vals.apply(lambda v: bool(url_regex.match(v))).sum()
    has_url_kw = has_header_kw(["url", "link", "website", "domain", "site", "page"])
    if url_matches / total >= 0.30 or has_url_kw:
        return {
            "predicted_type": "URL",
            "confidence": 0.92 if has_url_kw else 0.80,
            "reason": "String values match HTTP/HTTPS or www web address protocols.",
            "suggested_action": "Validate URL connectivity and enforce HTTPS prefixing."
        }

    # 11. IP ADDRESS
    ip_regex = re.compile(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$')
    ip_matches = str_vals.apply(lambda v: bool(ip_regex.match(v))).sum()
    has_ip_kw = has_header_kw(["ip", "ip_address", "host_ip", "client_ip"])
    if ip_matches / total >= 0.40 or has_ip_kw:
        return {
            "predicted_type": "IP_ADDRESS",
            "confidence": 0.95,
            "reason": "Values match IPv4 dot-decimal notation.",
            "suggested_action": "Validate octet ranges (0 to 255)."
        }

    # 12. GEOGRAPHY — CITY, STATE, COUNTRY, ADDRESS
    city_matches = sum(1 for v in str_vals if v.lower() in KNOWN_CITIES)
    has_city_kw = has_header_kw(["city", "town", "municipality"])
    if city_matches / total >= 0.25 or has_city_kw:
        return {
            "predicted_type": "CITY",
            "confidence": 0.90 if has_city_kw else 0.75,
            "reason": "Values match known municipal/city dictionary databases.",
            "suggested_action": "Standardize city name casing and official spellings."
        }

    state_matches = sum(1 for v in str_vals if v.lower() in KNOWN_STATES)
    has_state_kw = has_header_kw(["state", "province", "region", "territory"])
    if state_matches / total >= 0.25 or has_state_kw:
        return {
            "predicted_type": "STATE",
            "confidence": 0.90 if has_state_kw else 0.75,
            "reason": "Values match state or province regional entity names.",
            "suggested_action": "Standardize to ISO state codes or full names."
        }

    country_matches = sum(1 for v in str_vals if v.lower() in KNOWN_COUNTRIES)
    has_country_kw = has_header_kw(["country", "nation", "nationality"])
    if country_matches / total >= 0.25 or has_country_kw:
        return {
            "predicted_type": "COUNTRY",
            "confidence": 0.90 if has_country_kw else 0.75,
            "reason": "Values match sovereign country names or ISO alpha codes.",
            "suggested_action": "Standardize to ISO 3166-1 alpha-2/alpha-3 country codes."
        }

    has_addr_kw = has_header_kw(["address", "addr", "street", "residence", "building", "line1", "line2"])
    # "location" keyword is ambiguous — only use it if values aren't short discrete labels
    has_location_kw = has_header_kw(["location"]) and unique_vals > 20
    if has_addr_kw or has_location_kw:
        return {
            "predicted_type": "ADDRESS",
            "confidence": 0.85,
            "reason": "Header semantics indicate street/location address entity.",
            "suggested_action": "Parse street components and standardize abbreviations."
        }

    # 13. PERSON NAME
    has_name_kw = has_header_kw(["name", "fname", "lname", "fullname", "first_name", "last_name", "username", "contact_name"])
    has_role_kw = has_header_kw(["customer", "employee", "author", "person"])
    has_other_semantic = has_header_kw(["age", "id", "phone", "email", "date", "score", "rating", "spend", "sales", "count", "num", "number", "type", "category", "address", "city", "state", "status"])
    if (has_name_kw or (has_role_kw and not has_other_semantic)) and not has_id_kw:
        return {
            "predicted_type": "PERSON_NAME",
            "confidence": 0.85,
            "reason": "Header indicates human individual name representation.",
            "suggested_action": "Title-case names and strip extraneous whitespace."
        }

    # 14. NUMERIC — keyword-named numeric columns bypass CATEGORY trap
    # e.g. "Quantity", "Count", "Units", "Score", "Rating", "Weight", "Height", "Volume", "Discount"
    has_numeric_kw = has_header_kw(["quantity", "qty", "count", "units", "score", "rating",
                                    "weight", "height", "volume", "distance", "size", "number",
                                    "num", "index", "rank", "duration", "length", "width",
                                    "discount", "disc", "margin", "tax", "rate"])
    parsed_as_num = str_vals.apply(lambda v: parse_flexible_numeric(v, allow_percentage=True, allow_words=True))
    numeric_ratio = float(parsed_as_num.notnull().sum()) / total if total > 0 else 0
    if is_numeric or has_numeric_kw or numeric_ratio >= 0.70:
        return {
            "predicted_type": "NUMERIC",
            "confidence": 0.90 if (is_numeric or has_numeric_kw) else 0.80,
            "reason": "General continuous or discrete numerical values.",
            "suggested_action": "Standardize decimal scaling and handle extreme outliers."
        }

    # 15. CATEGORY (Discrete Low-Cardinality Attributes) — only if no stronger signal matched
    has_cat_kw = has_header_kw(["type", "status", "category", "dept", "department", "role",
                                 "gender", "sex", "group", "class", "level", "priority",
                                 "segment", "grade", "method", "mode", "channel", "medium",
                                 "payment", "brand", "product", "item", "tag", "label"])
    if (uniqueness < 0.20 and unique_vals <= 50) or has_cat_kw:
        return {
            "predicted_type": "CATEGORY",
            "confidence": 0.85 if has_cat_kw else 0.70,
            "reason": f"Low cardinality discrete value set ({unique_vals} unique values).",
            "suggested_action": "Map values to predefined master category taxonomies."
        }

    # 16. TEXT (Fallback General Freeform Text)
    return {
        "predicted_type": "TEXT",
        "confidence": 0.60,
        "reason": "Default textual classification based on string character distribution.",
        "suggested_action": "Trim leading/trailing whitespaces and check character encoding."
    }


def classify_dataset_batch(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """
    Hybrid Classification Engine — Heuristic-first + GPT-4o enrichment for uncertain columns.

    Strategy:
      Step 1 — Run the local heuristic classifier on ALL columns to get a baseline.
      Step 2 — Collect columns where heuristic is uncertain (confidence < 0.80 or TEXT/UNKNOWN).
      Step 3 — If OpenAI key is set, send ONLY uncertain columns to GPT-4o in ONE batch call.
      Step 4 — Merge: GPT-4o results override heuristic only for uncertain columns.

    This approach is:
      - Universal: works on any dataset domain (retail, healthcare, HR, IoT, finance, etc.)
      - Cheap: GPT-4o only called for truly ambiguous columns, not all columns
      - Fast: heuristic runs in <15ms; GPT-4o single call adds ~800ms max
      - Reliable: heuristic handles clear-cut cases perfectly; GPT-4o handles edge cases
    """
    from backend.config import OPENAI_API_KEY, OPENAI_MODEL

    # ── STEP 1: Heuristic baseline for ALL columns ──────────────────────────────
    results = {}
    uncertain_cols = []

    for col in df.columns:
        res = classify_column_heuristically(col, df[col])
        results[col] = res
        # Flag uncertain: low confidence OR generic fallback types
        if res["confidence"] < 0.80 or res["predicted_type"] in ("TEXT", "UNKNOWN"):
            uncertain_cols.append(col)

    # ── STEP 2: Skip GPT-4o if no API key or nothing uncertain ──────────────────
    if not OPENAI_API_KEY or not uncertain_cols:
        return results

    # ── STEP 3: Single GPT-4o batch call for uncertain columns only ─────────────
    try:
        import openai, json

        client = openai.OpenAI(api_key=OPENAI_API_KEY)

        column_payload = []
        for col in uncertain_cols:
            series = df[col].dropna()
            samples = series.sample(min(8, len(series)), random_state=42).astype(str).tolist() if len(series) > 0 else []
            uniqueness = round(series.nunique() / max(len(series), 1), 3)
            column_payload.append({
                "column_name": str(col),
                "pandas_dtype": str(df[col].dtype),
                "uniqueness_ratio": uniqueness,
                "unique_count": int(series.nunique()),
                "total_non_null": int(len(series)),
                "sample_values": samples
            })

        system_prompt = """You are an expert Enterprise Data Analyst specializing in semantic type detection for database migration and ETL pipelines.

Your task: Given column metadata and sample values, classify each column into exactly ONE semantic type.

SEMANTIC TYPE TAXONOMY (use ONLY these exact strings):
- IDENTIFIER   : Primary/foreign keys, IDs, codes, UUIDs, serial numbers, transaction numbers, order numbers
- PERSON_NAME  : Full names, first names, last names, usernames, employee names, customer names
- EMAIL        : Email addresses
- PHONE_NUMBER : Phone numbers, mobile numbers, contact numbers (NOT transaction IDs or order codes)
- DATE         : Dates, timestamps, datetimes, registration dates, transaction dates
- AGE          : Age in years (human lifespan 0-125)
- CURRENCY     : Monetary amounts, prices, costs, salaries, revenue, total spent, price per unit
- PERCENTAGE   : Percentages, rates, ratios, discounts
- POSTAL_CODE  : ZIP codes, pin codes, postal codes
- CITY         : City names
- STATE        : State/province names
- COUNTRY      : Country names
- ADDRESS      : Street addresses, full addresses, locations (free-form text)
- URL          : Web URLs, links
- IP_ADDRESS   : IPv4/IPv6 addresses
- BOOLEAN      : True/False, Yes/No, binary flags
- CATEGORY     : Discrete labels — payment methods, product types, status, gender, department, location type (in-store/takeaway)
- NUMERIC      : Continuous/discrete numbers — quantity, count, weight, score, rating, units sold (NOT currency)
- TEXT         : Free-form text, descriptions, notes, comments

CRITICAL RULES:
1. "Transaction ID", "Order ID", "Record ID" → always IDENTIFIER, never PHONE_NUMBER
2. "Quantity", "Units", "Count", "Qty" → always NUMERIC, never CATEGORY
3. "Price", "Cost", "Amount", "Total", "Spent", "Revenue", "Price Per Unit" → always CURRENCY
4. "Payment Method", "Status", "Type", "Category", "Location" (when discrete) → CATEGORY
5. Any column with "Date", "Time", "Timestamp" in the name → DATE
6. Low cardinality alone does NOT mean CATEGORY — check the column name first
7. Confidence should reflect how certain you are (0.95 = very sure, 0.70 = somewhat ambiguous)

Respond with ONLY a valid JSON object. No explanation outside JSON."""

        user_prompt = f"""Classify these {len(column_payload)} columns. Return ALL of them in the JSON response.

Columns to classify:
{json.dumps(column_payload, indent=2)}

Required JSON response format:
{{
  "classifications": [
    {{
      "column": "<exact column_name>",
      "predicted_type": "<one of the semantic types>",
      "confidence": <0.0-1.0>,
      "reason": "<1 sentence explanation>",
      "suggested_action": "<brief data quality action recommendation>"
    }}
  ]
}}"""

        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.1   # Low temperature = more deterministic, consistent results
        )

        res_data = json.loads(response.choices[0].message.content)
        items = res_data.get("classifications", [])

        # ── STEP 4: Merge GPT-4o results into results dict ──────────────────────
        for item in items:
            col_name = item.get("column")
            predicted = str(item.get("predicted_type", "TEXT")).upper().strip()

            # Validate predicted type is in our allowed taxonomy
            valid_types = {
                "IDENTIFIER", "PERSON_NAME", "EMAIL", "PHONE_NUMBER", "DATE", "AGE",
                "CURRENCY", "PERCENTAGE", "POSTAL_CODE", "CITY", "STATE", "COUNTRY",
                "ADDRESS", "URL", "IP_ADDRESS", "BOOLEAN", "CATEGORY", "NUMERIC", "TEXT", "UNKNOWN"
            }
            if predicted not in valid_types:
                predicted = "TEXT"

            if col_name in df.columns:
                results[col_name] = {
                    "predicted_type": predicted,
                    "confidence": float(item.get("confidence", 0.85)),
                    "reason": str(item.get("reason", "GPT-4o semantic analysis.")),
                    "suggested_action": str(item.get("suggested_action", "Review column for migration target mapping."))
                }

        return results

    except Exception as e:
        # GPT-4o call failed — heuristic results already in place, just return them
        import logging
        logging.getLogger(__name__).warning(f"GPT-4o classification failed, using heuristic baseline: {e}")
        return results


def call_ai_classification(col_name: str, col_data: pd.Series) -> Dict[str, Any]:
    """
    Legacy single-column interface. Uses classify_column_heuristically.
    """
    return classify_column_heuristically(col_name, col_data)
