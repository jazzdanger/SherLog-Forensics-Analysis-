"""
Cleans the raw Kaggle cybercrime forensic dataset and writes a processed CSV.

Input:  data/raw/cybercrime_forensic_dataset.csv
Output: data/processed/cybercrime_forensic_dataset_clean.csv
"""

import pandas as pd

RAW_PATH = "data/raw/cybercrime_forensic_dataset.csv"
OUT_PATH = "data/processed/cybercrime_forensic_dataset_clean.csv"


def load_raw(path: str = RAW_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["Timestamp"] = pd.to_datetime(df["Timestamp"])

    # NaNs here are structural, not missing data: Anomaly_Type is only set for
    # Suspicious rows, and File_Name/File_Size/Action only apply to certain
    # Activity_Types. Fill with explicit sentinels instead of dropping rows.
    # Plain "None"/"N/A" strings round-trip as NaN through read_csv's default
    # na_values, so use sentinels that survive a CSV write/read cycle.
    df["Anomaly_Type"] = df["Anomaly_Type"].fillna("No_Anomaly")
    df["File_Name"] = df["File_Name"].fillna("Not_Applicable")
    df["Action"] = df["Action"].fillna("Not_Applicable")
    df["Login_Attempts"] = df["Login_Attempts"].fillna(0).astype(int)
    df["File_Size"] = df["File_Size"].fillna(0.0)

    df = df.drop_duplicates()

    df["Label"] = df["Label"].astype("category")
    df["Activity_Type"] = df["Activity_Type"].astype("category")
    df["Anomaly_Type"] = df["Anomaly_Type"].astype("category")

    df["Hour"] = df["Timestamp"].dt.hour
    df["DayOfWeek"] = df["Timestamp"].dt.day_name()
    df["Date"] = df["Timestamp"].dt.date

    return df.sort_values("Timestamp").reset_index(drop=True)


def main() -> None:
    df = load_raw()
    clean_df = clean(df)
    clean_df.to_csv(OUT_PATH, index=False)
    print(f"Cleaned {len(df)} -> {len(clean_df)} rows")
    print(f"Saved to {OUT_PATH}")


if __name__ == "__main__":
    main()
