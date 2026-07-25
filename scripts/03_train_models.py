"""
Trains and evaluates the ForensiChain AI risk model:

1. Isolation Forest (unsupervised) - flags anomalous events based purely
   on statistical outliers in the engineered features.

Input:  data/processed/cybercrime_forensic_dataset_features.csv
Output: backend/models/isolation_forest.joblib
        backend/models/feature_columns.json
        reports/threat_report.csv
        reports/figures/15_anomaly_scores.png
"""

import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

IN_PATH = "data/processed/cybercrime_forensic_dataset_features.csv"
MODEL_DIR = Path("backend/models")
FIG_DIR = Path("reports/figures")
REPORT_PATH = Path("reports/threat_report.csv")

BLUE = "#2a78d6"

def load_features(path: str = IN_PATH) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["Timestamp"])

def train_isolation_forest(X, contamination: float = 0.05):
    iso = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=42,
        n_jobs=-1,
    )
    iso.fit(X)
    return iso

def plot_anomaly_scores(scores, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(scores, bins=50, color=BLUE, edgecolor="white")
    ax.set_title("Isolation Forest — Anomaly Scores (Lower = More Anomalous)", loc="left")
    ax.set_xlabel("Anomaly Score")
    ax.set_ylabel("Count")
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()

def main() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    df = load_features()
    numeric_df = df.select_dtypes(include=[np.number]).copy()
    numeric_df = numeric_df.drop(columns=[col for col in ["Label_Binary", "User_ID"] if col in numeric_df.columns])
    feature_columns = [col for col in numeric_df.columns if col != "Label_Binary"]
    
    X = numeric_df[feature_columns]

    # Train unsupervised model on the entire dataset
    contamination = 0.17 # Assume 5% of events are anomalies
    iso_model = train_isolation_forest(X, contamination=contamination)

    # Predict anomalies
    anomaly_scores = iso_model.decision_function(X)
    is_anomaly = iso_model.predict(X) == -1

    # Plot scores
    plot_anomaly_scores(anomaly_scores, FIG_DIR / "15_anomaly_scores.png")

    # Add scores back to original dataframe for reporting
    df["Anomaly_Score"] = anomaly_scores
    df["Is_Anomaly"] = is_anomaly

    # Generate Threat Report (top 5% anomalies sorted by score)
    threats = df[df["Is_Anomaly"]].sort_values("Anomaly_Score")
    threats.to_csv(REPORT_PATH, index=False)

    # Save model and features
    joblib.dump(iso_model, MODEL_DIR / "isolation_forest.joblib")
    with open(MODEL_DIR / "feature_columns.json", "w") as f:
        json.dump(feature_columns, f, indent=2)

    print(f"Trained Isolation Forest on {len(X)} events.")
    print(f"Flagged {len(threats)} highly anomalous events.")
    print(f"Model saved to {MODEL_DIR}/")
    print(f"Threat report saved to {REPORT_PATH}")

if __name__ == "__main__":
    main()
