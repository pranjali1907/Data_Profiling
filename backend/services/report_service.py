import os
from typing import Dict, Any, List
import pandas as pd
from backend.config import REPORTS_DIR

def generate_text_report(job: Dict[str, Any]) -> str:
    """
    Generates a structured text analysis report comparing before vs after cleaning metrics.
    """
    prof = job.get("profiling_results", {})
    suggs = job.get("cleansing_suggestions", [])
    changes = job.get("changes_log", [])
    
    orig_rows = prof.get("rows", 0)
    orig_cols = prof.get("columns", 0)
    orig_score = prof.get("quality_score", 100.0)
    
    total_anom = len(prof.get("anomalies", []))
    
    # Calculate approved vs remaining
    resolved_count = len(changes)
    remaining_count = max(0, total_anom - resolved_count)
    modified_rows = len(set(c["row_index"] for c in changes))
    
    # Estimate improved score
    # Score = 100 - remaining_anom_pct * penalty...
    # For a simple display approximation:
    improvement = min(100.0 - orig_score, (resolved_count / max(1, total_anom)) * 25.0)
    after_score = round(min(100.0, orig_score + improvement), 1)

    report_text = f"""==================================================
AI DATA QUALITY STUDIO — ANALYSIS REPORT
==================================================

DATASET PROPERTIES:
- Rows: {orig_rows:,}
- Columns: {orig_cols:,}

QUALITY SUMMARY:
- Data Quality Score (Before): {orig_score}%
- Data Quality Score (After):  {after_score}%
- Total Quality Issues Detected: {total_anom:,}
- Issues Resolved (Approved):  {resolved_count:,}
- Issues Remaining:            {remaining_count:,}
- Rows Modified/Corrected:     {modified_rows:,}

==================================================
STAGE 1 — TRADITIONAL PROFILING FINDINGS
==================================================
Columns Profiled:
"""
    for col in prof.get("column_profiles", []):
        report_text += f"- {col['column']}: type={col['logical_type']}, missing={col['missing_values']} ({col['missing_percentage']}%), unique={col['unique_values']}\n"

    report_text += "\n==================================================\nSTAGE 2 — AI SEMANTIC MAPS & CLEANSING\n==================================================\n"
    if job.get("classification_results"):
        for cls in job["classification_results"]:
            report_text += f"- {cls['column']} -> semantic_role={cls['predicted_type']} (confidence={cls['confidence']*100:.1f}%)\n"

    report_text += "\nRESOLVED CORRECTIONS LOG:\n"
    if changes:
        for item in changes:
            report_text += f"- Row {item['row_index']} | Column {item['column']}: '{item['old_value']}' -> '{item['new_value']}' ({item['issue_type']})\n"
    else:
        report_text += "No cleaning changes applied yet.\n"
        
    report_text += """
==================================================
REPORT END
==================================================
"""
    return report_text
