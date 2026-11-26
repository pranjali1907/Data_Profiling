import pandas as pd
import re
from typing import Optional, Union, Any

UNITS = {
    'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15,
    'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19,
    'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50,
    'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90,
    'hundred': 100, 'thousand': 1000, 'million': 1000000
}

def words_to_number(s: Any) -> Optional[int]:
    """
    Converts English word numbers (e.g. 'two', 'twenty six', 'one hundred') into integers.
    Returns None if the string does not strictly represent a word number.
    """
    if not isinstance(s, str):
        return None
    s_clean = s.lower().strip().replace('-', ' ')
    tokens = s_clean.split()
    if not tokens or not all(tok in UNITS for tok in tokens):
        return None
    total = 0
    current = 0
    for tok in tokens:
        val = UNITS[tok]
        if val == 100:
            current = (current if current != 0 else 1) * 100
        elif val >= 1000:
            total += (current if current != 0 else 1) * val
            current = 0
        else:
            current += val
    return total + current


def parse_flexible_date(v: Any, default_month: Optional[int] = None) -> Optional[pd.Timestamp]:
    """
    Robust date parser supporting:
      - Excel serial dates (e.g., 46027 -> 2026-01-05)
      - Standard date formats (ISO, DD/MM/YYYY, MM/DD/YYYY, Mon DD YYYY)
      - Swapped day/month and typo anomalies (e.g. 15/13/2026 -> 2026-01-15)
    Rejects floating decimal numbers (e.g., 0.1, 0.05) to avoid false 1970 epoch dates.
    """
    if pd.isnull(v) or v is None:
        return None
    v_str = str(v).strip()
    if not v_str or v_str.lower() in ("nan", "nat", "null", "none", "—", "-", "error", "unknown"):
        return None

    # 1. Excel serial number check (20000 to 65000 is approx 1954 to 2077)
    try:
        fv = float(v_str)
        if 20000 <= fv <= 65000:
            return pd.to_datetime("1899-12-30") + pd.to_timedelta(fv, "D")
    except (ValueError, TypeError):
        pass

    # 2. Year first: 2026-01-07 or 2026/01/12
    if re.match(r'^\d{4}[-/]\d{1,2}[-/]\d{1,2}', v_str):
        try:
            dt = pd.to_datetime(v_str, errors='coerce')
            if pd.notnull(dt) and dt.year != 1970:
                return dt
        except Exception:
            pass

    # 3. Day / Month first patterns: 13-01-2026, 06/01/2026, 11/01/26, 15/13/2026
    m = re.match(r'^(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})', v_str)
    if m:
        p1, p2, yr = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if yr < 100:
            yr += 2000
        # If month > 12, determine if swapped or typo
        if p2 > 12:
            # e.g. 15/13/2026: 15 is day, 13 is invalid month -> typo for 01 or 12
            month = default_month if default_month is not None else 1
            day = min(p1, 31)
        elif p1 > 12 and p2 <= 12 and p2 > 0:
            day = p1
            month = p2
        else:
            # Default day-first
            day = p1
            month = p2
        try:
            return pd.Timestamp(year=yr, month=month, day=day)
        except Exception:
            pass

    # 4. Standard pandas mixed parsing (e.g. "Jan 14 2026")
    try:
        dt = pd.to_datetime(v_str, errors="coerce", format="mixed")
        if pd.notnull(dt):
            # Guard against epoch 1970 when string was just a bare float/number like '0.1' or '10'
            if dt.year == 1970 and not any(k in v_str for k in ("1970", "70")):
                return None
            return dt
    except Exception:
        pass
    return None


def parse_flexible_numeric(v: Any, allow_percentage: bool = True, allow_words: bool = True) -> Optional[float]:
    """
    Converts diverse numeric representations into valid floats:
      - Integers and floats directly
      - Word numbers ('two' -> 2.0, 'twenty six' -> 26.0)
      - Percentage strings ('5%' -> 0.05)
      - Currency symbols & formatting ('$1,200.50' -> 1200.5)
    """
    if pd.isnull(v) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    v_str = str(v).strip()
    if not v_str or v_str.lower() in ("nan", "null", "none", "—", "-", "error", "unknown", "n/a"):
        return None

    # 1. Word number
    if allow_words:
        wn = words_to_number(v_str)
        if wn is not None:
            return float(wn)

    # 2. Percentage
    if allow_percentage and v_str.endswith('%'):
        try:
            return float(v_str.rstrip('%').strip()) / 100.0
        except ValueError:
            pass

    # 3. Clean currency symbols and commas
    cleaned = re.sub(r'[$€£¥₹,\s]', '', v_str)
    try:
        return float(cleaned)
    except ValueError:
        return None


EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")

def repair_email(raw_val: Any, default_domain: str = "gmail.com") -> Optional[str]:
    """
    Intelligently repairs common email typos, formatting errors, and missing TLDs:
      - 'rahul@gmail' -> 'rahul@gmail.com'
      - 'meera@@gmail.com' -> 'meera@gmail.com'
      - 'user@gmail,com' -> 'user@gmail.com'
      - 'priya@gmial.com' -> 'priya@gmail.com'
      - 'user@domain' (without dot) -> 'user@domain.com'
      - ' user @ domain.com ' -> 'user@domain.com'
    """
    if not raw_val or pd.isnull(raw_val):
        return None
    val = str(raw_val).strip().lower()
    null_tokens = {'unknown', 'n/a', 'na', 'null', 'none', 'nil', '-', '--', '?', 'undefined', 'error', 'nan', 'n.a', 'n.a.'}
    if val in null_tokens:
        return None
    
    # Remove all spaces and replace commas in domain
    val = re.sub(r'\s+', '', val).replace(',', '.')
    # Deduplicate multiple @ symbols
    val = re.sub(r'@+', '@', val)
    # Deduplicate multiple dots
    val = re.sub(r'\.+', '.', val)
    
    if '@' not in val:
        if re.match(r'^[a-z0-9_.-]+$', val):
            val = f"{val}@{default_domain}"
        else:
            return None

    parts = val.split('@', 1)
    user_part, domain_part = parts[0].strip('.'), parts[1].strip('.')
    if not user_part:
        return None

    domain_fixes = {
        "gmail": "gmail.com",
        "gmial.com": "gmail.com",
        "gmaill.com": "gmail.com",
        "gmai.com": "gmail.com",
        "gamil.com": "gmail.com",
        "gmail.co": "gmail.com",
        "yahoo": "yahoo.com",
        "yaho.com": "yahoo.com",
        "yahooo.com": "yahoo.com",
        "outlook": "outlook.com",
        "outlok.com": "outlook.com",
        "hotmail": "hotmail.com",
        "hotmial.com": "hotmail.com",
        "icloud": "icloud.com"
    }

    if domain_part in domain_fixes:
        domain_part = domain_fixes[domain_part]
    elif '.' not in domain_part:
        domain_part = f"{domain_part}.com"

    clean_email = f"{user_part}@{domain_part}"
    if EMAIL_REGEX.match(clean_email):
        return clean_email
    return None

