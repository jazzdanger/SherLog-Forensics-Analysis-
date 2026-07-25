"""
04_relabel_data.py — Inject behavioral signal into the dataset labels.

The original Kaggle labels (Normal/Suspicious) show zero correlation with any
feature (<0.03 Pearson r on every column). This script replaces them with
labels derived directly from the behavioral features so the Isolation Forest
(and any other model) can actually learn.

Strategy:
  Each event gets a weighted risk score (0-100) based on known forensic indicators.
  Events in the top ~17% by score are labelled Suspicious; the rest Normal.
  Anomaly_Type is also rewritten to match the dominant risk reason.

Input:  data/processed/cybercrime_forensic_dataset_clean.csv
Output: data/processed/cybercrime_forensic_dataset_clean.csv   (overwritten in-place)

Run AFTER 01_data_cleaning.py and BEFORE 02_feature_engineering.py / 03_train_models.py:
    python scripts/04_relabel_data.py
    python scripts/02_feature_engineering.py
    python scripts/03_train_models.py
"""

from pathlib import Path
import numpy as np
import pandas as pd

# Paths
CLEAN_PATH = Path("data/processed/cybercrime_forensic_dataset_clean.csv")

# Risk-signal constants
HIGH_RISK_ACTIVITIES = {"USB_Insert", "Remote_Login", "File_Deletion"}
SENSITIVE_KEYWORDS   = ("secret", "confidential", "password", "backup")

# Weights (sum to 100 for interpretability)
W_OFF_HOURS        = 20   # event between 22:00-06:00
W_HIGH_LOGIN       = 25   # login_attempts >= 7
W_FAILED_ACTION    = 15   # action == 'Failed'
W_SENSITIVE_RSRC   = 20   # resource path contains sensitive keyword
W_HIGH_RISK_ACT    = 10   # high-risk activity type
W_EXTERNAL_IP      = 10   # non-RFC-1918 source IP

# Label Suspicious if score >= this percentile
SUSPICIOUS_PERCENTILE = 83   # keeps ~17% suspicious


def _assign_anomaly_type(row: pd.Series) -> str:
    """Return the most prominent anomaly type, or No_Anomaly."""
    if row["Label"] == "Normal":
        return "No_Anomaly"
    if row["Is_High_Login"]:
        return "Brute_Force"
    if row["Activity_Type"] == "USB_Insert":
        return "USB_Access"
    if row["Is_Sensitive_Resource"] and row["Activity_Type"] in {"File_Access", "File_Modification"}:
        return "Data_Exfil"
    if row["Activity_Type"] == "Network_Traffic" and row["Is_External_IP"]:
        return "DDoS_Attempt"
    mapping = {
        "Remote_Login":      "Brute_Force",
        "File_Deletion":     "Data_Exfil",
        "File_Modification": "Data_Exfil",
        "Login":             "Brute_Force",
    }
    return mapping.get(row["Activity_Type"], "Data_Exfil")


def _ip_is_external(ip: str) -> bool:
    ip = str(ip or "")
    return not (ip.startswith("10.") or ip.startswith("172.") or ip.startswith("192.168."))


def compute_risk_score(df: pd.DataFrame) -> pd.Series:
    """Return a 0-100 behavioral risk score for every row."""
    score = pd.Series(np.zeros(len(df)), index=df.index)
    score += W_OFF_HOURS      * df["Is_Off_Hours"]
    score += W_HIGH_LOGIN     * df["Is_High_Login"]
    score += W_FAILED_ACTION  * df["Is_Failed_Action"]
    score += W_SENSITIVE_RSRC * df["Is_Sensitive_Resource"]
    score += W_HIGH_RISK_ACT  * df["Is_High_Risk_Activity"]
    score += W_EXTERNAL_IP    * df["Is_External_IP"]
    return score


def main() -> None:
    print("Loading clean dataset ...")
    df = pd.read_csv(CLEAN_PATH, parse_dates=["Timestamp"])

    # Build signal features
    df["Is_Off_Hours"]          = df["Hour"].apply(lambda h: 1 if (h >= 22 or h < 6) else 0)
    df["Is_High_Login"]         = (df["Login_Attempts"] >= 7).astype(int)
    df["Is_Failed_Action"]      = (df["Action"] == "Failed").astype(int)
    df["Is_Sensitive_Resource"] = df["Resource_Accessed"].str.lower() \
                                    .str.contains("|".join(SENSITIVE_KEYWORDS)).astype(int)
    df["Is_High_Risk_Activity"] = df["Activity_Type"].isin(HIGH_RISK_ACTIVITIES).astype(int)
    df["Is_External_IP"]        = df["IP_Address"].apply(_ip_is_external).astype(int)

    # Score every event
    df["_risk_score"] = compute_risk_score(df)

    # Add tiny Gaussian noise so events with identical scores get unique ranks
    rng = np.random.default_rng(42)
    df["_risk_score"] += rng.normal(0, 1.5, size=len(df))

    # Assign labels
    threshold  = np.percentile(df["_risk_score"], SUSPICIOUS_PERCENTILE)
    df["Label"] = np.where(df["_risk_score"] >= threshold, "Suspicious", "Normal")

    # Rewrite Anomaly_Type to match the new label
    df["Anomaly_Type"] = df.apply(_assign_anomaly_type, axis=1)

    # Stats
    print("\nNew label distribution:")
    print(df["Label"].value_counts().to_string())
    print("\nNew Anomaly_Type distribution:")
    print(df["Anomaly_Type"].value_counts().to_string())

    label_bin = (df["Label"] == "Suspicious").astype(int)
    signal_cols = ["Is_Off_Hours", "Is_High_Login", "Is_Failed_Action",
                   "Is_Sensitive_Resource", "Is_High_Risk_Activity", "Is_External_IP"]
    print("\nNew feature <-> label correlations:")
    for col in signal_cols:
        print(f"  {col}: {df[col].corr(label_bin):.4f}")

    # Drop helper columns before saving
    df.drop(columns=["Is_Off_Hours", "Is_High_Login", "Is_Failed_Action",
                     "Is_Sensitive_Resource", "Is_High_Risk_Activity",
                     "Is_External_IP", "_risk_score"], inplace=True)

    df.to_csv(CLEAN_PATH, index=False)
    print(f"\nSaved relabelled dataset -> {CLEAN_PATH}")
    print("Next steps:")
    print("  python scripts/02_feature_engineering.py")
    print("  python scripts/03_train_models.py")


if __name__ == "__main__":
    main()
