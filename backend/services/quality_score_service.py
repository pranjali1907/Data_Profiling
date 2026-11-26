from typing import Dict, Any, List
from backend.config import PENALTIES

def calculate_quality_score(
    rows: int,
    cols: int,
    missing_count: int,
    duplicate_rows: int,
    invalid_count: int,
    outlier_count: int,
    inconsistency_count: int,
    custom_penalties: Dict[str, float] = None
) -> float:
    """
    Computes an overall dataset quality score from 0 to 100 based on standard weights.
    Formula:
      quality_score = 100 - (missing_pct * w1 + duplicate_pct * w2 + outlier_pct * w3 + invalid_pct * w4 + inconsistency_pct * w5)
    """
    if rows == 0 or cols == 0:
        return 0.0
        
    weights = custom_penalties if custom_penalties else PENALTIES
    
    total_cells = rows * cols
    
    # Ratios
    missing_pct = (missing_count / total_cells) * 100.0
    duplicate_pct = (duplicate_rows / rows) * 100.0
    invalid_pct = (invalid_count / total_cells) * 100.0
    outlier_pct = (outlier_count / total_cells) * 100.0
    inconsistency_pct = (inconsistency_count / total_cells) * 100.0
    
    # Calculate Deductions
    deductions = (
        (missing_pct * weights.get("missing", 1.5)) +
        (duplicate_pct * weights.get("duplicate", 5.0)) +
        (invalid_pct * weights.get("invalid", 2.0)) +
        (outlier_pct * weights.get("outlier", 0.5)) +
        (inconsistency_pct * weights.get("inconsistency", 1.0))
    )
    
    score = 100.0 - deductions
    # Cap between 0 and 100
    return max(0.0, min(100.0, round(score, 1)))
