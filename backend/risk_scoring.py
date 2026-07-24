"""
AI-Driven Risk Scoring for evidence/activity log events.

Replaces the old rule-based engine with live predictions from the 
unsupervised Isolation Forest model. 
"""

import json
import sys
import importlib.util
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

RISK_BANDS = [
    (0, 25, "Low"),
    (25, 50, "Medium"),
    (50, 75, "High"),
    (75, 101, "Critical"),
]

def _band(score: float) -> str:
    for low, high, name in RISK_BANDS:
        if low <= score < high:
            return name
    return "Critical"

# Dynamically import feature_engineering so we can use it to build features for inference
FEAT_ENG_PATH = Path(__file__).resolve().parent.parent / "scripts" / "02_feature_engineering.py"
spec = importlib.util.spec_from_file_location("feat_eng", FEAT_ENG_PATH)
feat_eng = importlib.util.module_from_spec(spec)
spec.loader.exec_module(feat_eng)
engineer_features = feat_eng.engineer_features

def score_events(df: pd.DataFrame) -> pd.DataFrame:
    """Return df with an AI-generated Risk_Score (0-100), Risk_Tier, and overwritten Label."""
    df = df.copy()

    # 1. Feature Engineering
    features_df = engineer_features(df)
    
    # 2. Load Model and Feature Columns
    models_dir = Path(__file__).resolve().parent / "models"
    model = joblib.load(models_dir / "isolation_forest.joblib")
    with open(models_dir / "feature_columns.json", "r") as f:
        cols = json.load(f)
        
    # Ensure missing columns are filled with 0 (e.g. unseen IPs or days)
    for col in cols:
        if col not in features_df.columns:
            features_df[col] = 0
            
    X = features_df[cols]
    
    # 3. Predict Anomaly Scores (Lower is more anomalous)
    scores = model.decision_function(X)
    is_anomaly = model.predict(X) == -1
    
    # 4. Scale to 0-100 Risk Score
    min_score = scores.min()
    max_score = scores.max()
    
    if max_score == min_score:
        normalized = np.zeros_like(scores)
    else:
        normalized = (max_score - scores) / (max_score - min_score)
        
    risk_score = normalized * 100
    
    df["Risk_Score"] = risk_score.round(1)
    df["Risk_Tier"] = df["Risk_Score"].apply(_band)
    
    # 5. Overwrite Dashboard Label
    df["Label"] = np.where(is_anomaly, "Suspicious", "Normal")
    
    return df

def user_risk_summary(scored_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate per-user risk: mean/max score, event count, suspicious count."""
    summary = (
        scored_df.groupby("User_ID")
        .agg(
            Event_Count=("User_ID", "size"),
            Avg_Risk_Score=("Risk_Score", "mean"),
            Max_Risk_Score=("Risk_Score", "max"),
            Suspicious_Count=("Label", lambda s: (s == "Suspicious").sum()),
        )
        .reset_index()
    )
    summary["Avg_Risk_Score"] = summary["Avg_Risk_Score"].round(1)
    summary["Risk_Tier"] = summary["Avg_Risk_Score"].apply(_band)
    return summary.sort_values("Avg_Risk_Score", ascending=False).reset_index(drop=True)
