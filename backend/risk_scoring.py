"""
Lightweight, explainable risk scoring for evidence/activity log events.

This is a rule-based scorer (not a trained model) that turns each event's
own fields into a 0-100 risk score plus a risk tier. It's intended as the
first pass of the ForensiChain AI risk engine — transparent and auditable,
which matters for evidence that may end up in court.
"""

import pandas as pd

HIGH_RISK_ACTIVITIES = {"USB_Insert", "Remote_Login", "File_Deletion"}
SENSITIVE_PATH_KEYWORDS = ("secret", "confidential", "password", "backup")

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


def score_events(df: pd.DataFrame) -> pd.DataFrame:
    """Return df with an added Risk_Score (0-100) and Risk_Tier column."""
    df = df.copy()
    score = pd.Series(0.0, index=df.index)

    # Anomaly already flagged
    score += (df["Anomaly_Type"] != "No_Anomaly").astype(float) * 40

    # Off-hours activity (22:00-05:59)
    score += df["Hour"].apply(lambda h: 15 if (h >= 22 or h < 6) else 0)

    # High-risk activity type
    score += df["Activity_Type"].isin(HIGH_RISK_ACTIVITIES).astype(float) * 15

    # Elevated login attempts
    score += (df["Login_Attempts"] >= 7).astype(float) * 20

    # Sensitive resource path
    resource_lower = df["Resource_Accessed"].astype(str).str.lower()
    score += resource_lower.str.contains("|".join(SENSITIVE_PATH_KEYWORDS)).astype(float) * 10

    # Failed action
    score += (df["Action"] == "Failed").astype(float) * 10

    score = score.clip(upper=100)
    df["Risk_Score"] = score.round(1)
    df["Risk_Tier"] = df["Risk_Score"].apply(_band)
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
