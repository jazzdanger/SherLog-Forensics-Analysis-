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
HIGH_RISK_ACTIVITIES = {"USB_Insert", "Remote_Login", "File_Deletion"}
COMMON_EXTENSIONS = {"docx", "doc", "pdf", "csv", "txt", "xls", "xlsx", "log", "json", "xml"}


def load_clean(path: str = IN_PATH) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["Timestamp"])


def _get_path_level1(resource: str) -> str:
    resource = str(resource or "").strip("/")
    if not resource:
        return "unknown"
    return resource.split("/")[0].lower()


def _get_extension(resource: str) -> str:
    resource = str(resource or "")
    name = resource.split("/")[-1]
    if "." in name:
        ext = name.rsplit(".", 1)[1].lower()
        return ext if ext in COMMON_EXTENSIONS else "other"
    return "none"


def _get_ip_prefix(ip: str) -> str:
    ip = str(ip or "")
    if ip.startswith("10."):
        return "Internal_10"
    elif ip.startswith("172."):
        return "Internal_172"
    elif ip.startswith("192.168."):
        return "Internal_192"
    elif ip:
        return "External"
    return "unknown"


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
    df["Is_High_Risk_Activity"] = df["Activity_Type"].isin(HIGH_RISK_ACTIVITIES).astype(int)

    df["Hour_Sin"] = np.sin(2 * np.pi * df["Hour"] / 24)
    df["Hour_Cos"] = np.cos(2 * np.pi * df["Hour"] / 24)

    df["Resource_Level1"] = df["Resource_Accessed"].apply(_get_path_level1)
    df["Resource_Extension"] = df["Resource_Accessed"].apply(_get_extension)
    df["IP_Prefix"] = df["IP_Address"].apply(_get_ip_prefix)

    df["Time_Since_Last_Event_Sec"] = (
        df.groupby("User_ID")["Timestamp"]
        .diff()
        .dt.total_seconds()
        .fillna(0)
    )

    dummies = pd.get_dummies(
        df[
            ["Activity_Type", "Action", "DayOfWeek", "Resource_Level1", "Resource_Extension", "IP_Prefix"]
        ],
        prefix=["Activity", "Action", "Day", "ResRoot", "ResExt", "IP"],
        dtype=int,
    )
    df = pd.concat([df, dummies], axis=1)

    df["User_Prior_Event_Count"] = df.groupby("User_ID").cumcount()
    df["User_Prior_Login_Attempts_Mean"] = df.groupby("User_ID")["Login_Attempts"].transform(
        lambda s: s.shift().expanding().mean()
    ).fillna(0)
    df["User_Prior_File_Size_Mean"] = df.groupby("User_ID")["File_Size"].transform(
        lambda s: s.shift().expanding().mean()
    ).fillna(0)
    df["User_Prior_Off_Hours_Rate"] = df.groupby("User_ID")["Is_Off_Hours"].transform(
        lambda s: s.shift().expanding().mean()
    ).fillna(0)
    df["User_Prior_Failed_Action_Rate"] = df.groupby("User_ID")["Is_Failed_Action"].transform(
        lambda s: s.shift().expanding().mean()
    ).fillna(0)
    df["User_Prior_Sensitive_Resource_Rate"] = df.groupby("User_ID")["Is_Sensitive_Resource"].transform(
        lambda s: s.shift().expanding().mean()
    ).fillna(0)
    df["User_Prior_High_Risk_Activity_Rate"] = df.groupby("User_ID")["Is_High_Risk_Activity"].transform(
        lambda s: s.shift().expanding().mean()
    ).fillna(0)

    def _prior_nunique(series: pd.Series) -> pd.Series:
        seen = set()
        counts = []
        for item in series.shift():
            if pd.isna(item):
                counts.append(len(seen))
            else:
                seen.add(item)
                counts.append(len(seen))
        return pd.Series(counts, index=series.index)

    df["User_Prior_Unique_IP_Count"] = (
        df.groupby("User_ID")["IP_Address"].apply(_prior_nunique).reset_index(level=0, drop=True).astype(int)
    )
    df["User_Prior_Distinct_Activity_Count"] = (
        df.groupby("User_ID")["Activity_Type"].apply(_prior_nunique).reset_index(level=0, drop=True).astype(int)
    )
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
