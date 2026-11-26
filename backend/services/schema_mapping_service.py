from typing import List, Dict, Any, Optional
from backend.models.analysis import TargetSchemaTemplate, TargetSchemaField, SchemaMappingItem

TARGET_SCHEMAS: Dict[str, TargetSchemaTemplate] = {
    "native": TargetSchemaTemplate(
        schema_id="native",
        schema_name="Universal Native Schema (Auto-Detected)",
        description="Dynamic schema automatically generated from uploaded dataset columns and AI semantic roles.",
        fields=[]
    ),
    "enterprise_customer": TargetSchemaTemplate(
        schema_id="enterprise_customer",
        schema_name="Snowflake / PostgreSQL Customer DW Schema",
        description="Enterprise Data Warehouse normalized customer master table layout.",
        fields=[
            TargetSchemaField(field_name="CUSTOMER_ID", display_name="Customer Key ID", data_type="Identifier", is_required=True, is_unique=True, description="Unique primary key"),
            TargetSchemaField(field_name="FULL_NAME", display_name="Customer Full Name", data_type="String", is_required=True, description="Full individual name"),
            TargetSchemaField(field_name="EMAIL_ADDRESS", display_name="Email Address", data_type="Email", is_required=True, description="Unique email address"),
            TargetSchemaField(field_name="MOBILE_PHONE", display_name="Mobile Phone", data_type="Phone", is_required=False, description="Cell/mobile number"),
            TargetSchemaField(field_name="AGE_YEARS", display_name="Age (Years)", data_type="Integer", is_required=False, description="Customer age in years"),
            TargetSchemaField(field_name="GENDER_CODE", display_name="Gender Code", data_type="String", is_required=False, description="Categorical code"),
            TargetSchemaField(field_name="CITY_NAME", display_name="City Name", data_type="City", is_required=False, description="Residence city"),
            TargetSchemaField(field_name="REGISTRATION_DATE", display_name="Registration Date", data_type="Date", is_required=False, description="Account creation date"),
            TargetSchemaField(field_name="SALARY_AMOUNT", display_name="Salary / Income Amount", data_type="Currency", is_required=False, description="Salary or annual income")
        ]
    ),
    "salesforce_contact": TargetSchemaTemplate(
        schema_id="salesforce_contact",
        schema_name="Salesforce CRM Contact Schema",
        description="Standard Salesforce Contact object layout with strict CRM validation rules.",
        fields=[
            TargetSchemaField(field_name="Id", display_name="Contact ID", data_type="Identifier", is_required=True, is_unique=True, description="System primary key ID"),
            TargetSchemaField(field_name="FirstName", display_name="First Name", data_type="String", is_required=False, description="Contact given name"),
            TargetSchemaField(field_name="LastName", display_name="Last Name", data_type="String", is_required=True, description="Contact surname / family name"),
            TargetSchemaField(field_name="Email", display_name="Email Address", data_type="Email", is_required=True, description="Primary email address"),
            TargetSchemaField(field_name="Phone", display_name="Phone Number", data_type="Phone", is_required=False, description="Main contact telephone"),
            TargetSchemaField(field_name="MailingCity", display_name="Mailing City", data_type="City", is_required=False, description="City address"),
            TargetSchemaField(field_name="CreatedDate", display_name="Registration Date", data_type="Date", is_required=False, description="Date record created"),
            TargetSchemaField(field_name="AnnualRevenue", display_name="Annual Salary / Revenue", data_type="Currency", is_required=False, description="Financial monetary amount")
        ]
    ),
    "hubspot_contact": TargetSchemaTemplate(
        schema_id="hubspot_contact",
        schema_name="HubSpot CRM Contact Schema",
        description="Standard HubSpot CRM API contact property layout.",
        fields=[
            TargetSchemaField(field_name="hs_object_id", display_name="Object ID", data_type="Identifier", is_required=True, is_unique=True, description="HubSpot record ID"),
            TargetSchemaField(field_name="firstname", display_name="First Name", data_type="String", is_required=False, description="Contact first name"),
            TargetSchemaField(field_name="lastname", display_name="Last Name", data_type="String", is_required=False, description="Contact last name"),
            TargetSchemaField(field_name="email", display_name="Email", data_type="Email", is_required=True, description="Contact email address"),
            TargetSchemaField(field_name="phone", display_name="Phone", data_type="Phone", is_required=False, description="Contact phone"),
            TargetSchemaField(field_name="city", display_name="City", data_type="City", is_required=False, description="City property"),
            TargetSchemaField(field_name="createdate", display_name="Create Date", data_type="Date", is_required=False, description="Timestamp created")
        ]
    )
}

def get_target_schema_templates() -> List[Dict[str, Any]]:
    """
    Returns pre-built target schema templates.
    """
    return [template.dict() for template in TARGET_SCHEMAS.values()]

def score_column_field_match(col_name: str, pred_type: str, field: TargetSchemaField) -> float:
    """
    Intelligently scores the affinity between a source dataset column and a target schema field.
    Handles semantic roles, names, identifiers, locations, currencies, and dates safely.
    """
    col_clean = col_name.lower().replace("_", " ").replace("-", " ").strip()
    col_words = set(col_clean.split())
    col_raw = col_name.lower().replace("_", "").replace("-", "")
    
    field_clean = field.field_name.lower().replace("_", " ").replace("-", " ").strip()
    field_words = set(field_clean.split())
    field_raw = field.field_name.lower().replace("_", "").replace("-", "")
    
    # Negative constraints (prevent misattributions like Name -> CITY_NAME or Year -> AGE_YEARS)
    if pred_type == "PERSON_NAME" and any(w in field_words for w in ["city", "country", "company", "account", "state"]):
        return 0.0
    if pred_type == "CITY" and any(w in field_words for w in ["full", "last", "first", "person", "contact"]):
        return 0.0
    if col_clean in ["year", "academic year", "grade", "branch"] and "age" in field_words:
        return 0.0
    if col_clean in ["marks", "mark", "score", "scores", "gpa"] and any(w in field_raw for w in ["salary", "revenue", "income", "amount"]):
        return 0.0
    if pred_type == "IDENTIFIER" and not (field.is_unique or field.data_type == "Identifier"):
        return 0.0
        
    score = 0.0
    
    # 1. Exact raw match (case insensitive)
    if col_raw == field_raw:
        return 1.0
        
    # 2. Exact word intersection (e.g. "email" in "email address", "phone" in "mobile phone")
    if col_words and col_words.issubset(field_words):
        score = max(score, 0.92)
    elif field_words and field_words.issubset(col_words):
        score = max(score, 0.92)
        
    # 3. Semantic Type Alignments
    if pred_type == "EMAIL" and field.data_type == "Email":
        score = max(score, 0.98 if any(w in col_words for w in ["email", "mail"]) else 0.92)
    elif pred_type == "PHONE_NUMBER" and field.data_type == "Phone":
        score = max(score, 0.98 if any(w in col_words for w in ["phone", "mobile", "cell", "tel"]) else 0.92)
    elif pred_type == "IDENTIFIER" and (field.is_unique or field.data_type == "Identifier"):
        if any(w in col_words for w in ["id", "key", "no", "number", "code", "transaction", "student", "customer", "contact"]):
            score = max(score, 0.98)
        else:
            score = max(score, 0.85)
    elif pred_type == "PERSON_NAME" and field.data_type == "String":
        if any(w in field_raw for w in ["name", "full", "last", "first"]):
            if "last" in field_raw and "last" in col_words:
                score = max(score, 0.98)
            elif "first" in field_raw and "first" in col_words:
                score = max(score, 0.98)
            elif "full" in field_raw:
                score = max(score, 0.95)
            elif field.is_required and ("last" in field_raw or "name" in field_raw):
                score = max(score, 0.94)
            elif any(w in field_raw for w in ["last", "first", "name"]):
                score = max(score, 0.90)
    elif pred_type == "CITY" and (field.data_type == "City" or "city" in field_words or "mailingcity" in field_raw):
        score = max(score, 0.95)
    elif pred_type == "DATE" and field.data_type == "Date":
        score = max(score, 0.92 if any(w in col_words for w in ["date", "time", "created", "registered"]) else 0.85)
    elif pred_type in ("CURRENCY", "NUMERIC") and (field.data_type == "Currency" or any(w in field_words for w in ["salary", "revenue", "amount", "total", "spent", "price"])):
        if any(w in col_words for w in ["salary", "revenue", "price", "total", "spent", "amount", "income", "cost"]):
            score = max(score, 0.95)
        elif field.data_type == "Currency":
            score = max(score, 0.85)
    elif pred_type == "AGE" and ("age" in field_words or field.field_name in ["AGE_YEARS", "age"]):
        score = max(score, 0.95)

    return score

def generate_automated_schema_mapping(
    source_columns: List[str], 
    classifications: List[Dict[str, Any]], 
    target_schema_id: str = "native"
) -> List[Dict[str, Any]]:
    """
    Automated AI Column Mapping engine based on Stage 2 semantic predictions.
    Maps source dataset columns to target schema fields.
    """
    if target_schema_id == "native":
        # Native mode: Map every column 1:1 to normalized target field
        mappings = []
        for col in source_columns:
            target_field_name = col.upper().replace(" ", "_")
            mappings.append({
                "source_column": col,
                "target_field": target_field_name,
                "confidence": 1.0,
                "status": "Auto-Mapped",
                "transformation_rule": "Direct Copy & Format"
            })
        return mappings

    target_schema = TARGET_SCHEMAS.get(target_schema_id, TARGET_SCHEMAS["enterprise_customer"])
    cls_map = {c["column"]: c.get("predicted_type", "TEXT") for c in classifications}
    
    # Score all pairs (col, field)
    pair_scores = []
    for col in source_columns:
        pred_type = cls_map.get(col, "TEXT")
        for field in target_schema.fields:
            score = score_column_field_match(col, pred_type, field)
            if score >= 0.70:
                pair_scores.append((score, col, field.field_name))
                
    # Sort pairs by score descending (greedy optimal assignment)
    pair_scores.sort(key=lambda x: x[0], reverse=True)
    
    assigned_cols = {}
    used_target_fields = set()
    
    for score, col, target_field in pair_scores:
        if col not in assigned_cols and target_field not in used_target_fields:
            assigned_cols[col] = (target_field, score)
            used_target_fields.add(target_field)
            
    mappings = []
    for col in source_columns:
        if col in assigned_cols:
            tgt_field, score = assigned_cols[col]
            mappings.append({
                "source_column": col,
                "target_field": tgt_field,
                "confidence": round(score, 2),
                "status": "Auto-Mapped",
                "transformation_rule": "Direct Copy & Format"
            })
        else:
            mappings.append({
                "source_column": col,
                "target_field": None,
                "confidence": 0.0,
                "status": "Unmapped",
                "transformation_rule": "Ignore Column"
            })
            
    return mappings
