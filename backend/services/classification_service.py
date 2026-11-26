import pandas as pd
from typing import List, Dict, Any
from backend.services.ai_service import classify_dataset_batch

def run_stage2_classification(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Runs Single-Pass Batch AI semantic role identification on all columns of the dataset.
    Works universally across ANY domain dataset (Healthcare, Finance, E-Commerce, Sensors, HR, etc.).
    """
    batch_results = classify_dataset_batch(df)
    semantic_mappings = []
    
    for col_name in df.columns:
        res = batch_results.get(col_name, {
            "predicted_type": "TEXT",
            "confidence": 0.50,
            "reason": "Default fallback",
            "suggested_action": "Review column values"
        })
        
        status = "ML-Classified"
        if res.get("confidence", 0.0) == 1.0 or "regex" in res.get("reason", "").lower():
            status = "Rule-Based"
        if res.get("confidence", 0.0) < 0.60:
            status = "Needs Review"
            
        semantic_mappings.append({
            "column": col_name,
            "predicted_type": res.get("predicted_type", "TEXT"),
            "confidence": res.get("confidence", 0.50),
            "status": status,
            "raw_prediction": res.get("predicted_type", "TEXT"),
            "reason": res.get("reason", ""),
            "suggested_action": res.get("suggested_action", "")
        })
        
    return semantic_mappings
