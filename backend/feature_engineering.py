import pandas as pd
import numpy as np
import re

def extract_features(column_name, col_data):
    """
    Extracts a 25-dimensional feature vector for a column based on name keywords and values.
    """
    col_name_lower = str(column_name).lower()
    
    # 1. COLUMN NAME FEATURES (9 features)
    has_id = 1.0 if any(k in col_name_lower for k in ["id", "key", "code", "sku", "pk", "uuid"]) else 0.0
    has_email = 1.0 if any(k in col_name_lower for k in ["email", "mail"]) else 0.0
    has_phone = 1.0 if any(k in col_name_lower for k in ["phone", "mobile", "tel", "contact", "cell", "fax"]) else 0.0
    has_date = 1.0 if any(k in col_name_lower for k in ["date", "dob", "time", "year", "month", "day", "created", "updated", "birth", "timestamp"]) else 0.0
    has_price = 1.0 if any(k in col_name_lower for k in ["price", "amount", "salary", "cost", "fee", "tax", "total", "revenue", "sum", "rate", "bal", "pay", "gross", "income", "sales", "budget"]) else 0.0
    has_name = 1.0 if any(k in col_name_lower for k in ["name", "user", "contact", "person", "first", "last", "director", "actor", "author", "manager", "client"]) else 0.0
    has_category = 1.0 if any(k in col_name_lower for k in ["category", "type", "class", "dept", "status", "state", "group", "genre", "country", "city", "region"]) else 0.0
    has_desc = 1.0 if any(k in col_name_lower for k in ["desc", "comment", "note", "text", "summary", "detail", "review", "title", "subject", "headline", "address"]) else 0.0
    has_numeric = 1.0 if any(k in col_name_lower for k in ["val", "qty", "count", "score", "reading", "num", "temp", "speed", "weight", "height", "age"]) else 0.0

    # 2. COLUMN VALUE FEATURES (16 features)
    non_null = col_data.dropna()
    total_non_null = len(non_null)
    
    if total_non_null == 0:
        return np.zeros(25)

    str_vals = non_null.astype(str).str.strip()
    
    # Uniqueness
    unique_ratio = non_null.nunique() / total_non_null if total_non_null > 0 else 0.0
    
    # Numeric Parsing
    parsed_numeric = pd.to_numeric(non_null, errors="coerce")
    numeric_count = parsed_numeric.notnull().sum()
    numeric_ratio = float(numeric_count) / total_non_null if total_non_null > 0 else 0.0
    
    # Integer vs Float
    try:
        is_int = parsed_numeric.dropna().apply(lambda x: float(x).is_integer())
        int_ratio = float(is_int.sum()) / total_non_null if total_non_null > 0 else 0.0
    except Exception:
        int_ratio = 0.0
    float_ratio = max(0.0, numeric_ratio - int_ratio)
    
    # Lengths of values
    lens = str_vals.str.len()
    mean_len = float(lens.mean())
    std_len = float(lens.std()) if len(lens) > 1 else 0.0
    max_len = float(lens.max())
    min_len = float(lens.min())
    
    # String pattern ratios
    at_ratio = float(str_vals.str.contains("@", regex=False).sum()) / total_non_null
    
    def count_digits(s):
        return sum(c.isdigit() for c in s)
    
    digit_ratio = float(str_vals.apply(count_digits).sum()) / (str_vals.str.len().sum() + 1)
    
    def count_alpha(s):
        return sum(c.isalpha() for c in s)
        
    alpha_ratio = float(str_vals.apply(count_alpha).sum()) / (str_vals.str.len().sum() + 1)
    
    # Spaces
    space_ratio = float(str_vals.apply(lambda s: s.count(" ")).sum()) / (str_vals.str.len().sum() + 1)
    
    # Date formatting hints (dashes/slashes)
    dash_ratio = float(str_vals.apply(lambda s: s.count("-") + s.count("/")).sum()) / (str_vals.str.len().sum() + 1)
    
    # Case ratios
    capitalized_ratio = float(str_vals.apply(lambda s: len(s) > 0 and s[0].isupper()).sum()) / total_non_null
    uppercase_ratio = float(str_vals.apply(lambda s: s.isupper()).sum()) / total_non_null
    lowercase_ratio = float(str_vals.apply(lambda s: s.islower()).sum()) / total_non_null

    features = [
        has_id, has_email, has_phone, has_date, has_price, has_name, has_category, has_desc, has_numeric,
        numeric_ratio, int_ratio, float_ratio, space_ratio, mean_len, std_len, max_len, min_len,
        unique_ratio, alpha_ratio, digit_ratio, at_ratio, dash_ratio, capitalized_ratio, uppercase_ratio, lowercase_ratio
    ]
    
    # Fill any NaNs with 0.0
    return np.array([0.0 if np.isnan(x) or np.isinf(x) else float(x) for x in features])