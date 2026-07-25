"""
Quick model evaluation script — checks how well the Isolation Forest
predictions align with the new behavioral labels.
"""
import json
import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.metrics import (
    classification_report, roc_auc_score,
    confusion_matrix, average_precision_score
)

FEATURES_PATH = Path("data/processed/cybercrime_forensic_dataset_features.csv")
MODEL_DIR     = Path("backend/models")

df = pd.read_csv(FEATURES_PATH)

# Load model + feature columns
model = joblib.load(MODEL_DIR / "isolation_forest.joblib")
with open(MODEL_DIR / "feature_columns.json") as f:
    cols = json.load(f)

# True labels (from new behavioral relabeling)
y_true = (df["Label_Binary"]).values  # 1 = Suspicious

# Ensure all feature cols exist
for col in cols:
    if col not in df.columns:
        df[col] = 0
X = df[cols]

# Model predictions
scores     = model.decision_function(X)   # lower = more anomalous
y_pred_raw = model.predict(X)             # -1 = anomaly, 1 = normal
y_pred     = (y_pred_raw == -1).astype(int)

# Invert scores for AUC (higher = more suspicious)
scores_inverted = -scores

print("=" * 55)
print("  ISOLATION FOREST — MODEL EVALUATION REPORT")
print("=" * 55)

print(f"\nDataset: {len(df):,} events")
print(f"Suspicious (true): {y_true.sum():,} ({y_true.mean()*100:.1f}%)")
print(f"Flagged by model:  {y_pred.sum():,} ({y_pred.mean()*100:.1f}%)")

print("\n--- Classification Report ---")
print(classification_report(y_true, y_pred, target_names=["Normal", "Suspicious"]))

print("--- Confusion Matrix ---")
cm = confusion_matrix(y_true, y_pred)
tn, fp, fn, tp = cm.ravel()
print(f"  True Negatives  (correctly Normal):     {tn:>5,}")
print(f"  False Positives (wrongly flagged):       {fp:>5,}")
print(f"  False Negatives (missed threats):        {fn:>5,}")
print(f"  True Positives  (correctly Suspicious):  {tp:>5,}")

precision = tp / (tp + fp) if (tp + fp) > 0 else 0
recall    = tp / (tp + fn) if (tp + fn) > 0 else 0
f1        = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

print("\n--- Key Metrics ---")
print(f"  ROC AUC Score:        {roc_auc_score(y_true, scores_inverted):.4f}  (0.5=random, 1.0=perfect)")
print(f"  Avg Precision (AP):   {average_precision_score(y_true, scores_inverted):.4f}")
print(f"  Precision:            {precision:.4f}  (of flagged events, how many are real threats?)")
print(f"  Recall:               {recall:.4f}  (of real threats, how many did we catch?)")
print(f"  F1 Score:             {f1:.4f}")

print("\n--- Score Distribution ---")
sus_scores  = scores_inverted[y_true == 1]
norm_scores = scores_inverted[y_true == 0]
print(f"  Suspicious events — avg score: {sus_scores.mean():.4f}  (higher = model agrees)")
print(f"  Normal events     — avg score: {norm_scores.mean():.4f}  (should be lower)")
print(f"  Score separation:              {sus_scores.mean() - norm_scores.mean():.4f}")

print("\n--- Verdict ---")
auc = roc_auc_score(y_true, scores_inverted)
if auc >= 0.80:
    print("  EXCELLENT — Model is working very well.")
elif auc >= 0.70:
    print("  GOOD — Model is working well, minor tuning possible.")
elif auc >= 0.60:
    print("  FAIR — Model has some signal but could be improved.")
else:
    print("  POOR — Model is close to random. Needs attention.")
print("=" * 55)
