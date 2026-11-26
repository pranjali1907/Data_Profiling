import os
import pickle
import json
import logging
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score
import feature_engineering

logger = logging.getLogger(__name__)

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "semantic_classifier.pkl")
TRAIN_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "semantic_training.csv")
EVAL_PATH = os.path.join(os.path.dirname(__file__), "..", "results", "model_evaluation.json")

_cached_model = None

def deterministic_override(col_name, col_data):
    """
    Deterministic rule-based type overrides. 
    Helps prevent false classifications for highly distinct columns.
    """
    col_name_lower = str(col_name).lower()
    non_null = col_data.dropna()
    total = len(non_null)
    
    if total == 0:
        return None

    # Check 1: Email (If >= 50% values contain @ and name has email/mail)
    at_pct = float(non_null.astype(str).str.contains("@", regex=False).sum()) / total
    if at_pct >= 0.50 or any(k in col_name_lower for k in ["email", "mail_address"]):
        if at_pct >= 0.30:
            return "Email"

    # Check 2: Phone (If >= 50% match phone digit-count length)
    def is_phone_val(v):
        cleaned = "".join(c for c in str(v) if c.isdigit())
        return 7 <= len(cleaned) <= 15
    
    phone_pct = float(sum(is_phone_val(v) for v in non_null)) / total
    if phone_pct >= 0.50 and any(k in col_name_lower for k in ["phone", "mobile", "tel", "contact", "cell"]):
        return "Phone"

    # Check 3: Date (If it parses as date and name implies date/time)
    if any(k in col_name_lower for k in ["date", "dob", "created", "updated", "timestamp"]):
        try:
            parsed = pd.to_datetime(non_null, errors="coerce", format="mixed")
            if parsed.notnull().sum() / total >= 0.50:
                return "Date"
        except Exception:
            pass

    return None

def load_or_train_model(force_retrain=False):
    global _cached_model
    
    if _cached_model is not None and not force_retrain:
        return _cached_model

    # Ensure directories exist
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    os.makedirs(os.path.dirname(EVAL_PATH), exist_ok=True)

    if os.path.exists(MODEL_PATH) and not force_retrain:
        try:
            with open(MODEL_PATH, "rb") as f:
                _cached_model = pickle.load(f)
                logger.info("Loaded cached semantic classifier model.")
                return _cached_model
        except Exception as e:
            logger.warning(f"Failed to load cached model: {e}. Retraining...")

    logger.info("Training new semantic classifier...")
    if not os.path.exists(TRAIN_DATA_PATH):
        raise FileNotFoundError(f"Training data not found at {TRAIN_DATA_PATH}")

    df_train = pd.read_csv(TRAIN_DATA_PATH)
    
    X = []
    y = []
    
    for idx, row in df_train.iterrows():
        col_name = row["column_name"]
        label = row["label"]
        samples_str = str(row["sample_values"])
        
        # Recreate column data from sample values comma-separated string
        samples = [s.strip() for s in samples_str.split(",") if s.strip()]
        col_data = pd.Series(samples)
        
        features = feature_engineering.extract_features(col_name, col_data)
        X.append(features)
        y.append(label)

    X = np.array(X)
    y = np.array(y)

    # Train Random Forest
    clf = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=10)
    clf.fit(X, y)

    # Evaluation report
    y_pred = clf.predict(X)
    accuracy = accuracy_score(y, y_pred)
    
    report = classification_report(y, y_pred, output_dict=True)
    
    eval_results = {
        "accuracy": accuracy,
        "classification_report": report
    }
    
    with open(EVAL_PATH, "w") as f:
        json.dump(eval_results, f, indent=4)
        
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(clf, f)

    _cached_model = clf
    logger.info(f"Model trained with accuracy: {accuracy:.4f} and saved.")
    return clf

def predict_column_type(col_name, col_data):
    # 1. Deterministic Rule Override
    override = deterministic_override(col_name, col_data)
    if override is not None:
        return {
            "predicted_type": override,
            "confidence": 1.0,
            "status": "Rule-Based",
            "raw_prediction": override
        }

    # 2. ML Prediction
    model = load_or_train_model()
    features = feature_engineering.extract_features(col_name, col_data).reshape(1, -1)
    
    classes = model.classes_
    probs = model.predict_proba(features)[0]
    
    max_idx = np.argmax(probs)
    predicted_type = classes[max_idx]
    confidence = float(probs[max_idx])

    if confidence < 0.60:
        return {
            "predicted_type": "Needs Review",
            "confidence": confidence,
            "status": "Needs Review",
            "raw_prediction": predicted_type
        }
        
    return {
        "predicted_type": predicted_type,
        "confidence": confidence,
        "status": "ML-Classified",
        "raw_prediction": predicted_type
    }