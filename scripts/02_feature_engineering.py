"""
Feature engineering for the cybercrime forensic dataset.

Input:  data/processed/cybercrime_forensic_dataset_clean.csv
Output: data/processed/cybercrime_forensic_dataset_features.csv

Builds numeric/categorical features consumed by the ML models in
scripts/03_train_models.py: per-event signals plus per-user rollups
(prior activity volume, prior suspicious rate) computed causally
(only using events at or before the current timestamp) to avoid leakage.
"""

import numpy as np
import pandas as pd

IN_PATH = "data/processed/cybercrime_forensic_dataset_clean.csv"
OUT_PATH = "data/processed/cybercrime_forensic_dataset_features.csv"

SENSITIVE_PATH_KEYWORDS = ("secret", "confidential", "password", "backup")


def load_clean(path: str = IN_PATH) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["Timestamp"])


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values("Timestamp").reset_index(drop=True).copy()

    df["Is_Off_Hours"] = df["Hour"].apply(lambda h: 1 if (h >= 22 or h < 6) else 0)
    df["Is_Weekend"] = df["DayOfWeek"].isin(["Saturday", "Sunday"]).astype(int)
    df["Is_High_Login_Attempts"] = (df["Login_Attempts"] >= 7).astype(int)
    df["Is_Failed_Action"] = (df["Action"] == "Failed").astype(int)

    resource_lower = df["Resource_Accessed"].astype(str).str.lower()
    df["Is_Sensitive_Resource"] = resource_lower.str.contains(
        "|".join(SENSITIVE_PATH_KEYWORDS)
    ).astype(int)

    # One-hot encode Activity_Type (small, fixed cardinality)
    activity_dummies = pd.get_dummies(df["Activity_Type"], prefix="Activity")
    df = pd.concat([df, activity_dummies.astype(int)], axis=1)

    # Per-user rolling stats computed causally (expanding window, shifted by
    # one so a user's Nth event only sees events 1..N-1, not itself)
    df["User_Prior_Event_Count"] = df.groupby("User_ID").cumcount()
    prior_suspicious = (
        df.assign(_is_susp=(df["Label"] == "Suspicious").astype(int))
        .groupby("User_ID")["_is_susp"]
        .apply(lambda s: s.shift().expanding().sum())
        .reset_index(level=0, drop=True)
    )
    df["User_Prior_Suspicious_Count"] = prior_suspicious.fillna(0)
    df["User_Prior_Suspicious_Rate"] = (
        df["User_Prior_Suspicious_Count"] / df["User_Prior_Event_Count"].replace(0, np.nan)
    ).fillna(0)

    df["Label_Binary"] = (df["Label"] == "Suspicious").astype(int)

    return df


def main() -> None:
    df = load_clean()
    featured = engineer_features(df)
    featured.to_csv(OUT_PATH, index=False)
    print(f"Engineered features for {len(featured)} rows, {featured.shape[1]} columns")
    print(f"Saved to {OUT_PATH}")


if __name__ == "__main__":
    main()
