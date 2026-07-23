"""
ForensiChain AI - Digital Evidence Chain of Custody Dashboard

Streamlit frontend over the cybercrime forensic activity log dataset.
Run with: streamlit run frontend/main.py
"""

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parent.parent))
from backend.risk_scoring import score_events, user_risk_summary
from backend.custody_ledger import (
    get_custody_trail,
    list_evidence,
    register_evidence,
    verify_and_log_access,
)

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "cybercrime_forensic_dataset_clean.csv"

RISK_TIER_COLORS = {
    "Low": "#0ca30c",
    "Medium": "#eda100",
    "High": "#eb6834",
    "Critical": "#d03b3b",
}
LABEL_COLORS = {"Normal": "#2a78d6", "Suspicious": "#e34948"}

st.set_page_config(
    page_title="ForensiChain AI",
    page_icon=":lock:",
    layout="wide",
)


@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=["Timestamp"])
    df["Date"] = pd.to_datetime(df["Date"])
    return score_events(df)


def render_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("Filters")

    date_min, date_max = df["Date"].min().date(), df["Date"].max().date()
    date_range = st.sidebar.date_input(
        "Date range", value=(date_min, date_max), min_value=date_min, max_value=date_max,
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start, end = date_range
    else:
        start, end = date_min, date_max

    activity_options = sorted(df["Activity_Type"].unique())
    activities = st.sidebar.multiselect("Activity type", activity_options, default=activity_options)

    label_options = sorted(df["Label"].unique())
    labels = st.sidebar.multiselect("Label", label_options, default=label_options)

    tier_options = ["Low", "Medium", "High", "Critical"]
    tiers = st.sidebar.multiselect("Risk tier", tier_options, default=tier_options)

    user_search = st.sidebar.text_input("Filter by User ID (exact)", value="")

    mask = (
        (df["Date"].dt.date >= start)
        & (df["Date"].dt.date <= end)
        & (df["Activity_Type"].isin(activities))
        & (df["Label"].isin(labels))
        & (df["Risk_Tier"].isin(tiers))
    )
    filtered = df[mask]
    if user_search.strip():
        try:
            uid = int(user_search.strip())
            filtered = filtered[filtered["User_ID"] == uid]
        except ValueError:
            st.sidebar.warning("User ID must be numeric.")

    st.sidebar.caption(f"{len(filtered):,} of {len(df):,} events match filters")
    return filtered


def render_overview(df: pd.DataFrame) -> None:
    st.subheader("Evidence Log Overview")
    total = len(df)
    suspicious = int((df["Label"] == "Suspicious").sum())
    suspicious_pct = round(suspicious / total * 100, 1) if total else 0.0
    critical = int((df["Risk_Tier"] == "Critical").sum())
    unique_users = df["User_ID"].nunique()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total events", f"{total:,}")
    c2.metric("Suspicious events", f"{suspicious:,}", f"{suspicious_pct}% of total")
    c3.metric("Critical risk events", f"{critical:,}")
    c4.metric("Distinct users", f"{unique_users:,}")


def render_charts(df: pd.DataFrame) -> None:
    left, right = st.columns(2)

    with left:
        label_counts = df["Label"].value_counts().reset_index()
        label_counts.columns = ["Label", "Count"]
        fig = px.bar(
            label_counts, x="Label", y="Count", color="Label",
            color_discrete_map=LABEL_COLORS, title="Normal vs. Suspicious",
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        tier_counts = df["Risk_Tier"].value_counts().reindex(
            ["Low", "Medium", "High", "Critical"]
        ).fillna(0).reset_index()
        tier_counts.columns = ["Risk_Tier", "Count"]
        fig = px.bar(
            tier_counts, x="Risk_Tier", y="Count", color="Risk_Tier",
            color_discrete_map=RISK_TIER_COLORS, title="Events by Risk Tier",
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    left2, right2 = st.columns(2)

    with left2:
        hourly = df.groupby("Hour").size().reindex(range(24), fill_value=0).reset_index()
        hourly.columns = ["Hour", "Count"]
        fig = px.line(hourly, x="Hour", y="Count", markers=True, title="Event Volume by Hour")
        fig.update_traces(line_color="#2a78d6")
        st.plotly_chart(fig, use_container_width=True)

    with right2:
        activity_rate = (
            df.groupby("Activity_Type")["Label"]
            .apply(lambda s: (s == "Suspicious").mean() * 100 if len(s) else 0)
            .sort_values()
            .reset_index()
        )
        activity_rate.columns = ["Activity_Type", "Suspicious_Rate"]
        fig = px.bar(
            activity_rate, x="Suspicious_Rate", y="Activity_Type", orientation="h",
            title="Suspicious Rate by Activity Type", color_discrete_sequence=["#4a3aa7"],
        )
        st.plotly_chart(fig, use_container_width=True)


def render_risk_leaderboard(df: pd.DataFrame) -> None:
    st.subheader("User Risk Leaderboard")
    st.caption("Per-user aggregate risk, computed live from filtered events.")
    if df.empty:
        st.info("No events match the current filters.")
        return
    summary = user_risk_summary(df)
    st.dataframe(
        summary.head(25).style.background_gradient(
            subset=["Avg_Risk_Score"], cmap="Reds"
        ),
        use_container_width=True,
    )


def render_chain_of_custody(df: pd.DataFrame) -> None:
    st.subheader("Chain of Custody — Evidence Event Log")
    st.caption(
        "Each row represents one logged access/interaction with digital evidence, "
        "ordered chronologically, with an AI-computed risk score."
    )
    if df.empty:
        st.info("No events match the current filters.")
        return

    display_cols = [
        "Timestamp", "User_ID", "IP_Address", "Activity_Type", "Action",
        "Resource_Accessed", "Anomaly_Type", "Label", "Risk_Score", "Risk_Tier",
    ]
    st.dataframe(
        df[display_cols].sort_values("Timestamp", ascending=False),
        use_container_width=True,
        height=400,
    )

    csv = df[display_cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download filtered log as CSV (forensic report)",
        data=csv,
        file_name="forensichain_evidence_log.csv",
        mime="text/csv",
    )


def render_event_lookup(df: pd.DataFrame) -> None:
    st.subheader("Single-User Investigation View")
    users = sorted(df["User_ID"].unique())
    if not users:
        st.info("No users match the current filters.")
        return
    selected_user = st.selectbox("Select User ID", users)
    user_events = df[df["User_ID"] == selected_user].sort_values("Timestamp")

    c1, c2, c3 = st.columns(3)
    c1.metric("Total events", len(user_events))
    c2.metric("Suspicious events", int((user_events["Label"] == "Suspicious").sum()))
    c3.metric("Avg risk score", round(user_events["Risk_Score"].mean(), 1))

    fig = px.scatter(
        user_events, x="Timestamp", y="Risk_Score", color="Risk_Tier",
        color_discrete_map=RISK_TIER_COLORS, hover_data=["Activity_Type", "Resource_Accessed"],
        title=f"Risk score timeline — User {selected_user}",
    )
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        user_events[["Timestamp", "Activity_Type", "Action", "Resource_Accessed",
                      "Anomaly_Type", "Label", "Risk_Score", "Risk_Tier"]],
        use_container_width=True,
    )


def render_evidence_ledger() -> None:
    st.subheader("Evidence Registration & Integrity Verification")
    st.caption(
        "Upload a file to register it as evidence. A SHA-256 hash is computed on ingest "
        "and stored in the local custody ledger (data/custody_ledger.db). Re-uploading the "
        "same file later re-hashes it and flags any mismatch as tampering."
    )

    with st.form("register_evidence_form"):
        uploaded = st.file_uploader("Evidence file", type=None)
        investigator = st.text_input("Investigator name", value="")
        description = st.text_area("Description / notes", value="")
        submitted = st.form_submit_button("Register evidence")

        if submitted:
            if uploaded is None:
                st.warning("Choose a file to upload first.")
            elif not investigator.strip():
                st.warning("Investigator name is required for the custody record.")
            else:
                data = uploaded.getvalue()
                record = register_evidence(
                    file_name=uploaded.name,
                    data=data,
                    investigator=investigator.strip(),
                    description=description.strip(),
                )
                st.success(f"Registered {record.evidence_id} — {record.file_name}")
                st.code(record.sha256_hash, language=None)

    st.divider()
    st.subheader("Registered Evidence")
    evidence = list_evidence()
    if not evidence:
        st.info("No evidence registered yet.")
        return
    st.dataframe(pd.DataFrame(evidence), use_container_width=True)

    st.divider()
    st.subheader("Re-verify Evidence Integrity")
    st.caption("Re-upload a file for an existing evidence ID to check whether its hash still matches the original.")
    evidence_ids = [e["evidence_id"] for e in evidence]
    col1, col2 = st.columns(2)
    with col1:
        selected_id = st.selectbox("Evidence ID", evidence_ids)
        verify_actor = st.text_input("Your name", value="", key="verify_actor")
    with col2:
        recheck_file = st.file_uploader("Re-upload file to verify", type=None, key="recheck")
        verify_remarks = st.text_input("Remarks", value="", key="verify_remarks")

    if st.button("Verify integrity"):
        if recheck_file is None:
            st.warning("Upload the file to re-verify.")
        elif not verify_actor.strip():
            st.warning("Enter your name for the custody log.")
        else:
            match = verify_and_log_access(
                selected_id, recheck_file.getvalue(), actor=verify_actor.strip(),
                remarks=verify_remarks.strip(),
            )
            if match:
                st.success("Hash matches — evidence integrity confirmed.")
            else:
                st.error("HASH MISMATCH — evidence may have been tampered with or corrupted.")

    st.divider()
    st.subheader("Custody Trail")
    trail_id = st.selectbox("View custody trail for", evidence_ids, key="trail_select")
    trail = get_custody_trail(trail_id)
    if trail:
        trail_df = pd.DataFrame(trail)
        trail_df["hash_match"] = trail_df["hash_match"].map({1: "OK", 0: "MISMATCH"})
        st.dataframe(trail_df, use_container_width=True)
    else:
        st.info("No custody events yet for this evidence ID.")


def render_model_evaluation() -> None:
    st.subheader("AI Risk Model Evaluation")
    eval_path = Path(__file__).resolve().parent.parent / "reports" / "model_evaluation.json"
    if not eval_path.exists():
        st.info("Run `python scripts/03_train_models.py` from the project root to generate model evaluation results.")
        return

    with open(eval_path) as f:
        evaluation = json.load(f)

    rf = evaluation["random_forest"]
    iso = evaluation["isolation_forest"]

    st.warning(
        "**Finding**: the trained Random Forest scores ROC AUC "
        f"{rf['roc_auc']:.3f} on held-out data — statistically no better than random "
        "guessing (0.5). Engineered features show near-zero correlation with the label "
        "in this dataset, so `Label`/`Anomaly_Type` appear to be assigned independently "
        "of the logged event fields rather than from a learnable pattern. "
        "Full writeup: `reports/model_evaluation.md`."
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("RF Precision", rf["precision"])
    c2.metric("RF Recall", rf["recall"])
    c3.metric("RF F1", rf["f1"])
    c4.metric("RF ROC AUC", rf["roc_auc"])

    st.caption(
        f"Isolation Forest (unsupervised): precision {iso['precision']}, recall {iso['recall']}, "
        f"F1 {iso['f1']} — agrees with the Random Forest's predictions only "
        f"{iso['agreement_with_rf_pct']}% of the time."
    )

    fig_dir = Path(__file__).resolve().parent.parent / "reports" / "figures"
    cols = st.columns(3)
    for col, fname, caption in zip(
        cols,
        ["12_confusion_matrix.png", "13_feature_importance.png", "14_roc_curve.png"],
        ["Confusion matrix", "Feature importance", "ROC curve"],
    ):
        path = fig_dir / fname
        if path.exists():
            col.image(str(path), caption=caption, use_container_width=True)

    st.info(
        "Because no model here can be trusted for real risk decisions on this dataset, "
        "the dashboard's Risk Score/Risk Tier (Overview, Leaderboard, Chain of Custody tabs) "
        "uses a transparent rule-based scorer (`backend/risk_scoring.py`) instead — every "
        "score can be explained by which rule fired, which matters for evidence that may "
        "end up in court."
    )


def main() -> None:
    st.title("ForensiChain AI")
    st.caption("Digital Evidence Chain of Custody Management System — activity log dashboard")

    if not DATA_PATH.exists():
        st.error(
            f"Processed dataset not found at {DATA_PATH}. "
            "Run `python scripts/01_data_cleaning.py` from the project root first."
        )
        st.stop()

    df = load_data()
    filtered = render_sidebar_filters(df)

    (tab_overview, tab_leaderboard, tab_coc, tab_investigate,
     tab_evidence, tab_model) = st.tabs(
        ["Overview", "Risk Leaderboard", "Chain of Custody Log", "Investigate User",
         "Evidence & Hashing", "AI Model Evaluation"]
    )

    with tab_overview:
        render_overview(filtered)
        render_charts(filtered)

    with tab_leaderboard:
        render_risk_leaderboard(filtered)

    with tab_coc:
        render_chain_of_custody(filtered)

    with tab_evidence:
        render_evidence_ledger()

    with tab_model:
        render_model_evaluation()

    with tab_investigate:
        render_event_lookup(filtered)


if __name__ == "__main__":
    main()
