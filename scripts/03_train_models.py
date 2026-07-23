"""
Trains and evaluates the ForensiChain AI risk models:

1. Random Forest classifier (supervised) - predicts Suspicious vs Normal
   from engineered features, using class weighting to handle the ~5:1
   imbalance rather than accuracy alone.
2. Isolation Forest (unsupervised) - flags anomalous events without
   relying on the Label column, as a cross-check against the supervised
   model and a fallback for unlabeled/future data.

Input:  data/processed/cybercrime_forensic_dataset_features.csv
Output: backend/models/random_forest.joblib
        backend/models/isolation_forest.joblib
        backend/models/feature_columns.json
        reports/model_evaluation.json
        reports/figures/12_confusion_matrix.png
        reports/figures/13_feature_importance.png
        reports/figures/14_roc_curve.png
"""

import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    RocCurveDisplay,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

IN_PATH = "data/processed/cybercrime_forensic_dataset_features.csv"
MODEL_DIR = Path("backend/models")
FIG_DIR = Path("reports/figures")
EVAL_PATH = Path("reports/model_evaluation.json")

FEATURE_COLUMNS = [
    "Hour", "Login_Attempts", "File_Size",
    "Is_Off_Hours", "Is_Weekend", "Is_High_Login_Attempts",
    "Is_Failed_Action", "Is_Sensitive_Resource",
    "Activity_File_Access", "Activity_File_Deletion", "Activity_File_Modification",
    "Activity_Login", "Activity_Network_Traffic", "Activity_Remote_Login", "Activity_USB_Insert",
    "User_Prior_Event_Count", "User_Prior_Suspicious_Count", "User_Prior_Suspicious_Rate",
]

BLUE = "#2a78d6"
RED = "#e34948"


def load_features(path: str = IN_PATH) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["Timestamp"])


def train_random_forest(X_train, X_test, y_train, y_test):
    clf = RandomForestClassifier(
        n_estimators=200,
        max_depth=8,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    y_proba = clf.predict_proba(X_test)[:, 1]

    metrics = {
        "precision": round(precision_score(y_test, y_pred), 4),
        "recall": round(recall_score(y_test, y_pred), 4),
        "f1": round(f1_score(y_test, y_pred), 4),
        "roc_auc": round(roc_auc_score(y_test, y_proba), 4),
        "classification_report": classification_report(y_test, y_pred, output_dict=True),
    }
    return clf, y_pred, y_proba, metrics


def train_isolation_forest(X_train, contamination: float):
    iso = IsolationForest(
        n_estimators=150,
        contamination=contamination,
        random_state=42,
        n_jobs=-1,
    )
    iso.fit(X_train)
    return iso


def plot_confusion_matrix(y_test, y_pred, path: Path) -> None:
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    fig, ax = plt.subplots(figsize=(5, 5))
    disp = ConfusionMatrixDisplay(cm, display_labels=["Normal", "Suspicious"])
    disp.plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title("Random Forest — Confusion Matrix", loc="left")
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()


def plot_feature_importance(clf, feature_names, path: Path) -> None:
    importances = pd.Series(clf.feature_importances_, index=feature_names).sort_values()
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(importances.index, importances.values, color=BLUE)
    ax.set_title("Random Forest — Feature Importance", loc="left")
    ax.set_xlabel("Importance")
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()


def plot_roc_curve(y_test, y_proba, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    # NEW CODE
    RocCurveDisplay.from_predictions(y_test, y_proba, ax=ax)
    ax.plot([0, 1], [0, 1], 'k--', label='Random')
    ax.legend() 
    ax.plot([0, 1], [0, 1], linestyle="--", color="#898781", linewidth=1)
    ax.set_title("Random Forest — ROC Curve", loc="left")
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()


def main() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    df = load_features()
    X = df[FEATURE_COLUMNS]
    y = df["Label_Binary"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    rf_model, y_pred, y_proba, rf_metrics = train_random_forest(X_train, X_test, y_train, y_test)
    plot_confusion_matrix(y_test, y_pred, FIG_DIR / "12_confusion_matrix.png")
    plot_feature_importance(rf_model, FEATURE_COLUMNS, FIG_DIR / "13_feature_importance.png")
    plot_roc_curve(y_test, y_proba, FIG_DIR / "14_roc_curve.png")

    contamination = float(y_train.mean())
    iso_model = train_isolation_forest(X_train, contamination=contamination)

    iso_pred_test = iso_model.predict(X_test)
    iso_flagged = (iso_pred_test == -1).astype(int)
    iso_metrics = {
        "contamination_used": round(contamination, 4),
        "precision": round(precision_score(y_test, iso_flagged), 4),
        "recall": round(recall_score(y_test, iso_flagged), 4),
        "f1": round(f1_score(y_test, iso_flagged), 4),
        "agreement_with_rf_pct": round(float((iso_flagged == y_pred).mean() * 100), 2),
    }

    joblib.dump(rf_model, MODEL_DIR / "random_forest.joblib")
    joblib.dump(iso_model, MODEL_DIR / "isolation_forest.joblib")
    with open(MODEL_DIR / "feature_columns.json", "w") as f:
        json.dump(FEATURE_COLUMNS, f, indent=2)

    evaluation = {
        "n_train": len(X_train),
        "n_test": len(X_test),
        "class_balance_test": {
            "Normal": int((y_test == 0).sum()),
            "Suspicious": int((y_test == 1).sum()),
        },
        "random_forest": rf_metrics,
        "isolation_forest": iso_metrics,
    }
    with open(EVAL_PATH, "w") as f:
        json.dump(evaluation, f, indent=2)

    print("Random Forest:", {k: v for k, v in rf_metrics.items() if k != "classification_report"})
    print("Isolation Forest:", iso_metrics)
    print(f"Models saved to {MODEL_DIR}/")
    print(f"Evaluation saved to {EVAL_PATH}")


if __name__ == "__main__":
    main()
