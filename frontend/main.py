"""
SherLog - Premium Forensic Dashboard
Permanent Sidebar - No Toggle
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

# ==================== PATHS ====================
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "cybercrime_forensic_dataset_clean.csv"

# ==================== COLORS ====================
RISK_TIER_COLORS = {
    "Low": "#00d2ff",
    "Medium": "#ff9a56",
    "High": "#ff6b6b",
    "Critical": "#ff0055",
}
LABEL_COLORS = {"Normal": "#00d2ff", "Suspicious": "#ff0055"}

# ==================== PAGE CONFIG ====================
st.set_page_config(
    page_title="SherLog",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",  # Start expanded
)

# ==================== CUSTOM CSS ====================
st.markdown("""
<style>
    /* ===== PERMANENT SIDEBAR - NO TOGGLE ===== */
    
    /* 1. REMOVE THE TOGGLE BUTTON COMPLETELY */
    button[kind="header"] {
        display: none !important;
    }
    
    /* 2. REMOVE COLLAPSE ARROW */
    .st-emotion-cache-1cypcdb {
        display: none !important;
    }
    
    /* 3. SIDEBAR - ALWAYS VISIBLE */
    section[data-testid="stSidebar"] {
        display: flex !important;
        visibility: visible !important;
        opacity: 1 !important;
        min-width: 320px !important;
        width: 320px !important;
        transform: none !important;
        margin-left: 0 !important;
        background: rgba(11, 14, 23, 0.98) !important;
        backdrop-filter: blur(20px);
        border-right: 1px solid rgba(255,255,255,0.05) !important;
        position: relative !important;
        flex-shrink: 0 !important;
    }
    
    /* 4. PREVENT ANY COLLAPSE ANIMATION */
    .st-emotion-cache-16idsys {
        transform: none !important;
        transition: none !important;
    }
    
    /* 5. MAIN CONTENT - STAY BESIDE SIDEBAR */
    .main > div {
        padding-left: 1rem !important;
        margin-left: 0 !important;
        max-width: 100% !important;
    }
    
    /* 6. ENSURE SIDEBAR CONTENT IS VISIBLE */
    .st-emotion-cache-1d391kg {
        display: block !important;
        visibility: visible !important;
        opacity: 1 !important;
    }
    
    /* ===== GLOBAL ===== */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    * {
        font-family: 'Inter', sans-serif;
    }
    
    .stApp {
        background: #0b0e17;
        background-image: 
            radial-gradient(ellipse at 10% 20%, rgba(0, 210, 255, 0.03) 0%, transparent 50%),
            radial-gradient(ellipse at 90% 80%, rgba(255, 0, 85, 0.03) 0%, transparent 50%);
    }
    
    /* Hide default elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* ===== SIDEBAR STYLES ===== */
    .sidebar-logo {
        text-align: center;
        padding: 1.5rem 0 2rem 0;
        border-bottom: 1px solid rgba(255,255,255,0.05);
        margin-bottom: 1.5rem;
    }
    
    .sidebar-logo .icon {
        font-size: 2.5rem;
        display: block;
        margin-bottom: 0.5rem;
    }
    
    .sidebar-logo .title {
        font-size: 1.4rem;
        font-weight: 700;
        color: #ffffff;
        letter-spacing: -0.02em;
    }
    
    .sidebar-logo .subtitle {
        font-size: 0.7rem;
        color: rgba(255,255,255,0.3);
        letter-spacing: 0.15em;
        text-transform: uppercase;
        margin-top: 0.25rem;
    }
    
    .sidebar-stats {
        background: rgba(255,255,255,0.03);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 12px;
        padding: 1rem;
        text-align: center;
        margin-top: 1rem;
    }
    
    .sidebar-stats .number {
        font-size: 2rem;
        font-weight: 700;
        color: #ffffff;
        line-height: 1.2;
    }
    
    .sidebar-stats .label {
        font-size: 0.7rem;
        color: rgba(255,255,255,0.3);
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }
    
    .sidebar-stats .total {
        font-size: 0.7rem;
        color: rgba(255,255,255,0.2);
        margin-top: 0.25rem;
    }
    
    /* ===== HEADERS ===== */
    .main-header {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 0.25rem;
    }
    
    .main-header .title {
        font-size: 2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #00d2ff 0%, #3a7bd5 50%, #ff0055 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    .main-header .badge {
        background: rgba(255,0,85,0.15);
        color: #ff0055;
        font-size: 0.65rem;
        font-weight: 600;
        padding: 0.2rem 0.6rem;
        border-radius: 20px;
        border: 1px solid rgba(255,0,85,0.2);
        letter-spacing: 0.05em;
    }
    
    .main-subtitle {
        color: rgba(255,255,255,0.3);
        font-size: 0.9rem;
        margin-bottom: 2rem;
    }
    
    /* ===== METRIC CARDS ===== */
    div[data-testid="column"] {
        background: rgba(255,255,255,0.03);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 16px;
        padding: 1.25rem 1.5rem;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    div[data-testid="column"]:hover {
        transform: translateY(-4px);
        border-color: rgba(255,255,255,0.1);
        background: rgba(255,255,255,0.05);
        box-shadow: 0 20px 60px rgba(0,0,0,0.3);
    }
    
    /* ===== TABS ===== */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.25rem;
        background: rgba(255,255,255,0.02);
        border-radius: 12px;
        border: 1px solid rgba(255,255,255,0.05);
        padding: 0.35rem;
        margin-bottom: 2rem;
    }
    
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px !important;
        padding: 0.5rem 1.25rem !important;
        background: transparent !important;
        color: rgba(255,255,255,0.4) !important;
        font-weight: 500 !important;
        font-size: 0.85rem !important;
        transition: all 0.3s ease !important;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(255,255,255,0.05) !important;
        color: rgba(255,255,255,0.8) !important;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, rgba(0, 210, 255, 0.15), rgba(255, 0, 85, 0.15)) !important;
        color: #ffffff !important;
        border: 1px solid rgba(255,255,255,0.08) !important;
    }
    
    /* ===== DATA FRAME ===== */
    .stDataFrame {
        background: rgba(255,255,255,0.02) !important;
        border-radius: 12px !important;
        border: 1px solid rgba(255,255,255,0.05) !important;
        overflow: hidden !important;
    }
    
    .stDataFrame thead tr th {
        background: rgba(255,255,255,0.03) !important;
        color: rgba(255,255,255,0.6) !important;
        font-weight: 600 !important;
        padding: 0.75rem 1rem !important;
        border-bottom: 1px solid rgba(255,255,255,0.05) !important;
        font-size: 0.75rem !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
    }
    
    .stDataFrame tbody tr {
        border-bottom: 1px solid rgba(255,255,255,0.02) !important;
    }
    
    .stDataFrame tbody tr:hover {
        background: rgba(255,255,255,0.03) !important;
    }
    
    .stDataFrame tbody td {
        color: rgba(255,255,255,0.7) !important;
        padding: 0.6rem 1rem !important;
        font-size: 0.85rem !important;
    }
    
    /* ===== BUTTONS ===== */
    .stButton button {
        background: linear-gradient(135deg, rgba(0, 210, 255, 0.15), rgba(255, 0, 85, 0.15)) !important;
        color: #ffffff !important;
        border: 1px solid rgba(255,255,255,0.08) !important;
        border-radius: 10px !important;
        padding: 0.5rem 1.5rem !important;
        font-weight: 500 !important;
        font-size: 0.85rem !important;
        transition: all 0.3s ease !important;
    }
    
    .stButton button:hover {
        transform: translateY(-2px);
        border-color: rgba(0, 210, 255, 0.3) !important;
        box-shadow: 0 8px 30px rgba(0, 210, 255, 0.15) !important;
        background: linear-gradient(135deg, rgba(0, 210, 255, 0.2), rgba(255, 0, 85, 0.2)) !important;
    }
    
    .stDownloadButton button {
        background: linear-gradient(135deg, rgba(0, 210, 255, 0.1), rgba(0, 210, 255, 0.05)) !important;
        border-color: rgba(0, 210, 255, 0.15) !important;
    }
    
    .stDownloadButton button:hover {
        border-color: rgba(0, 210, 255, 0.3) !important;
        box-shadow: 0 8px 30px rgba(0, 210, 255, 0.1) !important;
    }
    
    /* ===== FORM ELEMENTS ===== */
    .stSelectbox div[data-baseweb="select"] {
        background: rgba(255,255,255,0.03) !important;
        border-radius: 10px !important;
        border: 1px solid rgba(255,255,255,0.06) !important;
    }
    
    .stSelectbox div[data-baseweb="select"]:hover {
        border-color: rgba(255,255,255,0.12) !important;
    }
    
    .stMultiSelect div[data-baseweb="select"] {
        background: rgba(255,255,255,0.03) !important;
        border-radius: 10px !important;
        border: 1px solid rgba(255,255,255,0.06) !important;
    }
    
    .stTextInput input {
        background: rgba(255,255,255,0.03) !important;
        border-radius: 10px !important;
        border: 1px solid rgba(255,255,255,0.06) !important;
        color: #ffffff !important;
        padding: 0.6rem 1rem !important;
    }
    
    .stTextInput input:focus {
        border-color: rgba(0, 210, 255, 0.3) !important;
        box-shadow: 0 0 0 3px rgba(0, 210, 255, 0.05) !important;
    }
    
    .stTextInput input::placeholder {
        color: rgba(255,255,255,0.2) !important;
    }
    
    /* ===== FILE UPLOADER ===== */
    .stFileUploader {
        background: rgba(255,255,255,0.02) !important;
        border: 2px dashed rgba(255,255,255,0.06) !important;
        border-radius: 12px !important;
        padding: 2.5rem !important;
        transition: all 0.3s ease !important;
    }
    
    .stFileUploader:hover {
        border-color: rgba(0, 210, 255, 0.2) !important;
        background: rgba(255,255,255,0.04) !important;
    }
    
    /* ===== ALERTS ===== */
    .stAlert {
        border-radius: 12px !important;
        border: 1px solid !important;
        backdrop-filter: blur(10px) !important;
    }
    
    .stInfo {
        background: rgba(0, 210, 255, 0.05) !important;
        border-color: rgba(0, 210, 255, 0.1) !important;
        color: rgba(255,255,255,0.7) !important;
    }
    
    .stSuccess {
        background: rgba(0, 210, 255, 0.05) !important;
        border-color: rgba(0, 210, 255, 0.1) !important;
        color: rgba(255,255,255,0.7) !important;
    }
    
    .stWarning {
        background: rgba(255, 154, 86, 0.05) !important;
        border-color: rgba(255, 154, 86, 0.1) !important;
        color: rgba(255,255,255,0.7) !important;
    }
    
    .stError {
        background: rgba(255, 0, 85, 0.05) !important;
        border-color: rgba(255, 0, 85, 0.1) !important;
        color: rgba(255,255,255,0.7) !important;
    }
    
    /* ===== SUBHEADERS ===== */
    .stSubheader {
        color: #ffffff !important;
        font-weight: 600 !important;
        font-size: 1.1rem !important;
        letter-spacing: -0.02em !important;
        margin-bottom: 1rem !important;
    }
    
    /* ===== CAPTIONS ===== */
    .stCaption {
        color: rgba(255,255,255,0.3) !important;
        font-size: 0.8rem !important;
    }
    
    /* ===== DIVIDER ===== */
    hr {
        border: none !important;
        height: 1px !important;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.05), transparent) !important;
        margin: 2rem 0 !important;
    }
    
    /* ===== CODE ===== */
    .stCodeBlock {
        background: rgba(255,255,255,0.03) !important;
        border-radius: 10px !important;
        border: 1px solid rgba(255,255,255,0.05) !important;
        color: rgba(255,255,255,0.6) !important;
    }
    
    /* ===== CHECKBOX ===== */
    .stCheckbox label {
        color: rgba(255,255,255,0.6) !important;
    }
    
    /* ===== DATE INPUT ===== */
    .stDateInput input {
        background: rgba(255,255,255,0.03) !important;
        border-radius: 10px !important;
        border: 1px solid rgba(255,255,255,0.06) !important;
        color: #ffffff !important;
    }
</style>
""", unsafe_allow_html=True)

# ==================== DATA LOADING ====================
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=["Timestamp"])
    df["Date"] = pd.to_datetime(df["Date"])
    return score_events(df)

# ==================== SIDEBAR ====================
def render_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.markdown("""
    <div class="sidebar-logo">
        <span class="icon">⚡</span>
        <div class="title">SherLog</div>
        <div class="subtitle">Forensic Intelligence</div>
    </div>
    """, unsafe_allow_html=True)
    
    st.sidebar.markdown("###")
    
    date_min, date_max = df["Date"].min().date(), df["Date"].max().date()
    date_range = st.sidebar.date_input(
        "📅 Date Range",
        value=(date_min, date_max),
        min_value=date_min,
        max_value=date_max,
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start, end = date_range
    else:
        start, end = date_min, date_max

    activity_options = sorted(df["Activity_Type"].unique())
    activities = st.sidebar.multiselect(
        "🔄 Activity",
        activity_options,
        default=activity_options,
    )

    label_options = sorted(df["Label"].unique())
    labels = st.sidebar.multiselect(
        "🏷️ Label",
        label_options,
        default=label_options,
    )

    tier_options = ["Low", "Medium", "High", "Critical"]
    tiers = st.sidebar.multiselect(
        "⚠️ Risk Tier",
        tier_options,
        default=tier_options,
    )

    user_search = st.sidebar.text_input(
        "🔍 User ID",
        value="",
        placeholder="Enter numeric ID...",
    )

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
            st.sidebar.warning("⚠️ Please enter a valid numeric ID.")

    st.sidebar.markdown("---")
    
    st.sidebar.markdown(f"""
    <div class="sidebar-stats">
        <div class="number">{len(filtered):,}</div>
        <div class="label">Matching Events</div>
        <div class="total">of {len(df):,} total</div>
    </div>
    """, unsafe_allow_html=True)
    
    return filtered

# ==================== QUICK SEARCH ====================
# ==================== MAIN PAGE SEARCH ====================
def render_main_search(df: pd.DataFrame) -> pd.DataFrame:
    """Search bar on main page with results display"""
    
    st.markdown("### 🔍 Search Evidence")
    st.caption("Search across all event data - User IDs, IP addresses, activities, resources, and more")
    
    # Search bar in a nice container
    with st.container():
        col1, col2 = st.columns([5, 1])
        
        with col1:
            search_term = st.text_input(
                "🔎",
                placeholder="Search by: User ID, IP Address, Activity Type, Resource, Action...",
                key="main_search",
                label_visibility="collapsed",
            )
    
    # If search term exists, filter data
    if search_term and len(search_term.strip()) > 0:
        search_term = search_term.strip()
        
        # Search across multiple columns
        mask = (
            df['User_ID'].astype(str).str.contains(search_term, case=False, na=False) |
            df['IP_Address'].astype(str).str.contains(search_term, case=False, na=False) |
            df['Resource_Accessed'].astype(str).str.contains(search_term, case=False, na=False) |
            df['Activity_Type'].astype(str).str.contains(search_term, case=False, na=False) |
            df['Action'].astype(str).str.contains(search_term, case=False, na=False) |
            df['Anomaly_Type'].astype(str).str.contains(search_term, case=False, na=False) |
            df['Risk_Tier'].astype(str).str.contains(search_term, case=False, na=False) |
            df['Label'].astype(str).str.contains(search_term, case=False, na=False)
        )
        filtered = df[mask]
        
        # Show search results summary
        st.markdown("---")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📊 Matching Events", len(filtered))
        with col2:
            if len(filtered) > 0:
                unique_users = filtered['User_ID'].nunique()
                st.metric("👤 Unique Users", unique_users)
        with col3:
            if len(filtered) > 0:
                suspicious = len(filtered[filtered['Label'] == 'Suspicious'])
                st.metric("🚨 Suspicious Events", suspicious)
        
        # Show results table if found
        if len(filtered) > 0:
            st.markdown("---")
            st.markdown(f"#### 📋 Results ({len(filtered):,} events)")
            st.dataframe(
                filtered[['Timestamp', 'User_ID', 'IP_Address', 'Activity_Type', 
                         'Action', 'Risk_Score', 'Risk_Tier', 'Label']],
                use_container_width=True,
                height=400
            )
            
            # Download results
            csv = filtered.to_csv(index=False).encode('utf-8')
            st.download_button(
                "⬇️ Download Search Results (CSV)",
                data=csv,
                file_name=f"search_results_{search_term}.csv",
                mime="text/csv",
            )
        else:
            st.warning(f"❌ No results found for '{search_term}'")
        
        return filtered
    
    
    return df


# ==================== OVERVIEW ====================
def render_overview(df: pd.DataFrame) -> None:
    st.markdown("### 📊 Dashboard Overview")
    
    total = len(df)
    suspicious = int((df["Label"] == "Suspicious").sum())
    suspicious_pct = round(suspicious / total * 100, 1) if total else 0.0
    critical = int((df["Risk_Tier"] == "Critical").sum())
    unique_users = df["User_ID"].nunique()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Events", f"{total:,}")
    col2.metric("Suspicious", f"{suspicious:,}", f"{suspicious_pct}%")
    col3.metric("Critical Risk", f"{critical:,}")
    col4.metric("Unique Users", f"{unique_users:,}")

def render_charts(df: pd.DataFrame) -> None:
    col1, col2 = st.columns(2)

    with col1:
        label_counts = df["Label"].value_counts().reset_index()
        label_counts.columns = ["Label", "Count"]
        fig = px.bar(
            label_counts,
            x="Label",
            y="Count",
            color="Label",
            color_discrete_map=LABEL_COLORS,
            title="Normal vs. Suspicious",
            template="plotly_dark",
        )
        fig.update_layout(
            showlegend=False,
            plot_bgcolor="rgba(255,255,255,0.02)",
            paper_bgcolor="rgba(255,255,255,0)",
            font=dict(color="rgba(255,255,255,0.6)"),
            height=350,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        tier_counts = df["Risk_Tier"].value_counts().reindex(
            ["Low", "Medium", "High", "Critical"]
        ).fillna(0).reset_index()
        tier_counts.columns = ["Risk_Tier", "Count"]
        fig = px.bar(
            tier_counts,
            x="Risk_Tier",
            y="Count",
            color="Risk_Tier",
            color_discrete_map=RISK_TIER_COLORS,
            title="Events by Risk Tier",
            template="plotly_dark",
        )
        fig.update_layout(
            showlegend=False,
            plot_bgcolor="rgba(255,255,255,0.02)",
            paper_bgcolor="rgba(255,255,255,0)",
            font=dict(color="rgba(255,255,255,0.6)"),
            height=350,
        )
        st.plotly_chart(fig, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        hourly = df.groupby("Hour").size().reindex(range(24), fill_value=0).reset_index()
        hourly.columns = ["Hour", "Count"]
        fig = px.line(
            hourly,
            x="Hour",
            y="Count",
            markers=True,
            title="Event Volume by Hour",
            template="plotly_dark",
        )
        fig.update_traces(line_color="#00d2ff", marker_color="#00d2ff")
        fig.update_layout(
            plot_bgcolor="rgba(255,255,255,0.02)",
            paper_bgcolor="rgba(255,255,255,0)",
            font=dict(color="rgba(255,255,255,0.6)"),
            height=350,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col4:
        activity_rate = (
            df.groupby("Activity_Type")["Label"]
            .apply(lambda s: (s == "Suspicious").mean() * 100 if len(s) else 0)
            .sort_values()
            .reset_index()
        )
        activity_rate.columns = ["Activity_Type", "Suspicious_Rate"]
        fig = px.bar(
            activity_rate,
            x="Suspicious_Rate",
            y="Activity_Type",
            orientation="h",
            title="Suspicious Rate by Activity",
            color_discrete_sequence=["#ff0055"],
            template="plotly_dark",
        )
        fig.update_layout(
            plot_bgcolor="rgba(255,255,255,0.02)",
            paper_bgcolor="rgba(255,255,255,0)",
            font=dict(color="rgba(255,255,255,0.6)"),
            height=350,
            xaxis_title="Suspicious Rate (%)",
        )
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.markdown("### 🗺️ Advanced Analytics")
    col5, col6 = st.columns(2)
    
    with col5:
        fig_sun = px.sunburst(
            df, 
            path=["Risk_Tier", "Activity_Type", "Action"],
            color="Risk_Tier",
            color_discrete_map=RISK_TIER_COLORS,
            title="Threat Drill-down (Risk → Activity → Action)",
            template="plotly_dark"
        )
        fig_sun.update_layout(
            plot_bgcolor="rgba(255,255,255,0.02)",
            paper_bgcolor="rgba(255,255,255,0)",
            font=dict(color="rgba(255,255,255,0.6)"),
            height=400,
        )
        st.plotly_chart(fig_sun, use_container_width=True)
        
    with col6:
        if not df.empty:
            heatmap_data = df.groupby(["DayOfWeek", "Hour"])["Risk_Score"].mean().reset_index()
            day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            
            fig_heat = px.density_heatmap(
                heatmap_data, 
                x="Hour", 
                y="DayOfWeek", 
                z="Risk_Score", 
                histfunc="avg",
                category_orders={"DayOfWeek": day_order},
                color_continuous_scale="Inferno",
                title="Average Risk by Day & Hour",
                template="plotly_dark"
            )
            fig_heat.update_layout(
                plot_bgcolor="rgba(255,255,255,0.02)",
                paper_bgcolor="rgba(255,255,255,0)",
                font=dict(color="rgba(255,255,255,0.6)"),
                height=400,
                coloraxis_showscale=False
            )
            st.plotly_chart(fig_heat, use_container_width=True)

# ==================== RISK LEADERBOARD ====================
def render_risk_leaderboard(df: pd.DataFrame) -> None:
    st.markdown("### 🏆 User Risk Leaderboard")
    st.caption("Per-user aggregate risk scores based on filtered events.")
    
    if df.empty:
        st.info("No events match the current filters.")
        return
    
    summary = user_risk_summary(df)
    st.dataframe(
        summary.head(25).style.background_gradient(
            subset=["Avg_Risk_Score"], cmap="Reds"
        ),
        use_container_width=True,
        height=400,
    )

# ==================== CHAIN OF CUSTODY ====================
def render_chain_of_custody(df: pd.DataFrame) -> None:
    st.markdown("### 📜 Chain of Custody")
    st.caption("Chronological record of evidence access with risk scores.")
    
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
        "⬇️ Download Report (CSV)",
        data=csv,
        file_name="sherlog_evidence_log.csv",
        mime="text/csv",
    )

# ==================== INVESTIGATE USER ====================
def render_event_lookup(df: pd.DataFrame) -> None:
    st.markdown("### 🔎 Investigate User")
    
    users = sorted(df["User_ID"].unique())
    if not users:
        st.info("No users match the current filters.")
        return
    
    selected_user = st.selectbox("Select User ID", users)
    user_events = df[df["User_ID"] == selected_user].sort_values("Timestamp")

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Events", len(user_events))
    col2.metric("Suspicious", int((user_events["Label"] == "Suspicious").sum()))
    col3.metric("Avg Risk Score", round(user_events["Risk_Score"].mean(), 1))

    fig = px.scatter(
        user_events,
        x="Timestamp",
        y="Risk_Score",
        color="Risk_Tier",
        color_discrete_map=RISK_TIER_COLORS,
        hover_data=["Activity_Type", "Resource_Accessed"],
        title=f"Risk Timeline — User {selected_user}",
        template="plotly_dark",
    )
    fig.update_layout(
        plot_bgcolor="rgba(255,255,255,0.02)",
        paper_bgcolor="rgba(255,255,255,0)",
        font=dict(color="rgba(255,255,255,0.6)"),
        height=400,
    )
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        user_events[[
            "Timestamp", "Activity_Type", "Action", "Resource_Accessed",
            "Anomaly_Type", "Label", "Risk_Score", "Risk_Tier"
        ]],
        use_container_width=True,
        height=300,
    )

# ==================== EVIDENCE LEDGER ====================
def render_evidence_ledger() -> None:
    st.markdown("### 🔐 Evidence Registration")
    st.caption("Register files with SHA-256 hashing and verify integrity.")

    with st.form("register_evidence_form"):
        uploaded = st.file_uploader("Upload Evidence File", type=None)
        investigator = st.text_input("Investigator Name", placeholder="Enter your name...")
        description = st.text_area("Description", placeholder="Describe the evidence...")
        submitted = st.form_submit_button("🔒 Register Evidence")

        if submitted:
            if uploaded is None:
                st.warning("Please select a file.")
            elif not investigator.strip():
                st.warning("Investigator name is required.")
            else:
                data = uploaded.getvalue()
                record = register_evidence(
                    file_name=uploaded.name,
                    data=data,
                    investigator=investigator.strip(),
                    description=description.strip(),
                )
                st.success(f"✅ Registered: {record.evidence_id}")
                st.code(record.sha256_hash, language="text")

    st.divider()
    
    st.markdown("### 📋 Registered Evidence")
    evidence = list_evidence()
    if not evidence:
        st.info("No evidence registered yet.")
        return
    st.dataframe(pd.DataFrame(evidence), use_container_width=True)

    st.divider()
    
    st.markdown("### 🔍 Verify Evidence")
    evidence_ids = [e["evidence_id"] for e in evidence]
    
    col1, col2 = st.columns(2)
    with col1:
        selected_id = st.selectbox("Evidence ID", evidence_ids)
        verify_actor = st.text_input("Your Name", key="verify_actor", placeholder="Enter your name...")
    with col2:
        recheck_file = st.file_uploader("Re-upload File", type=None, key="recheck")
        verify_remarks = st.text_input("Remarks", key="verify_remarks", placeholder="Any notes...")

    if st.button("🔐 Verify Integrity"):
        if recheck_file is None:
            st.warning("Please upload the file.")
        elif not verify_actor.strip():
            st.warning("Please enter your name.")
        else:
            match = verify_and_log_access(
                selected_id,
                recheck_file.getvalue(),
                actor=verify_actor.strip(),
                remarks=verify_remarks.strip(),
            )
            if match:
                st.success("✅ Hash matches — integrity confirmed.")
            else:
                st.error("❌ Hash mismatch — tampering detected.")

    st.divider()
    
    st.markdown("### 📜 Custody Trail")
    trail_id = st.selectbox("View Trail For", evidence_ids, key="trail_select")
    trail = get_custody_trail(trail_id)
    
    if trail:
        trail_df = pd.DataFrame(trail)
        trail_df["hash_match"] = trail_df["hash_match"].map({1: "✅ OK", 0: "❌ Mismatch"})
        st.dataframe(trail_df, use_container_width=True)
    else:
        st.info("No custody events for this evidence.")

# ==================== MODEL EVALUATION ====================
def render_image_with_fallback(col, path: Path, title: str) -> None:
    """Render an image or show a safe fallback message if Streamlit cannot display it."""
    if not path.exists():
        col.info(f"{title} image is not available yet.")
        return

    try:
        col.image(str(path), caption=title)
    except Exception as exc:
        col.warning(f"Unable to render {title}: {exc}")
        col.caption(f"Saved at {path}")


def render_model_evaluation(df: pd.DataFrame) -> None:
    st.markdown("### 🤖 AI Threat Engine")
    
    report_path = Path(__file__).resolve().parent.parent / "reports" / "threat_report.csv"
    if not report_path.exists():
        st.info("Run `python scripts/03_train_models.py` to generate the AI threat report.")
        return

    threats = pd.read_csv(report_path)

    st.success(
        "**⚡ Active Engine**: The dashboard is powered by an unsupervised Isolation Forest model. "
        "It dynamically scores all events to find statistical outliers in user behavior, completely replacing the old rule-based system."
    )

    col1, col2 = st.columns(2)
    col1.metric("Total Flagged Anomalies", f"{len(threats):,}")
    
    max_anomaly = threats["Anomaly_Score"].min() if not threats.empty else 0
    col2.metric("Most Extreme Anomaly Score", f"{max_anomaly:.3f}")

    st.markdown("#### Anomaly Score Distribution")
    st.caption("Lower scores indicate a higher probability of the event being an anomaly.")
    
    fig_dir = Path(__file__).resolve().parent.parent / "reports" / "figures"
    path = fig_dir / "15_anomaly_scores.png"
    
    if path.exists():
        st.image(str(path), caption="Isolation Forest Anomaly Scores")
    else:
        st.warning("Anomaly score distribution chart not found.")

    st.markdown("---")
    st.markdown("#### AI Threat Profile (Radar)")
    st.caption("Comparing the average behavior of Anomalous vs Normal events.")
    
    radar_cols = ["Login_Attempts", "File_Size", "Hour"]
    if not df.empty and set(radar_cols).issubset(df.columns):
        df_radar = df.copy()
        for col in radar_cols:
            max_val = df_radar[col].max()
            if max_val > 0:
                df_radar[col] = df_radar[col] / max_val
                
        profile = df_radar.groupby("Label")[radar_cols].mean().reset_index()
        profile_melt = profile.melt(id_vars=["Label"], var_name="Feature", value_name="Avg Score")
        
        fig_radar = px.line_polar(
            profile_melt, 
            r="Avg Score", 
            theta="Feature", 
            color="Label",
            line_close=True,
            color_discrete_map={"Normal": "#00d2ff", "Suspicious": "#ff0055"},
            template="plotly_dark",
        )
        fig_radar.update_layout(
            plot_bgcolor="rgba(255,255,255,0.02)",
            paper_bgcolor="rgba(255,255,255,0)",
            font=dict(color="rgba(255,255,255,0.6)"),
            height=400,
        )
        st.plotly_chart(fig_radar, use_container_width=True)

# ==================== 3D VISUALIZATIONS ====================
def render_3d_risk_visualization(df: pd.DataFrame) -> None:
    """Interactive 3D scatter plot of risk events"""
    
    st.markdown("### 🎯 Risk Visualization")
    st.caption("Explore suspicious events in 3D space - rotate, zoom, and hover for details")
    
    if df.empty:
        st.info("No events match the current filters.")
        return
    
    # Sample data if too large for performance
    if len(df) > 5000:
        df_plot = df.sample(5000, random_state=42)
    else:
        df_plot = df
    
    # Create 3D scatter plot
    fig = px.scatter_3d(
        df_plot,
        x="Hour",
        y="Risk_Score",
        z="User_ID",
        color="Risk_Tier",
        color_discrete_map=RISK_TIER_COLORS,
        hover_data=["Activity_Type", "Action", "Resource_Accessed", "Label", "Timestamp"],
        title="🧊 Risk Events in 3D Space",
        template="plotly_dark",
        opacity=0.7,
        size="Risk_Score",
        size_max=8,
        symbol="Label",
        symbol_map={"Normal": "circle", "Suspicious": "diamond"},
    )
    
    fig.update_layout(
        scene=dict(
            xaxis_title="<b>Hour of Day</b>",
            yaxis_title="<b>Risk Score</b>",
            zaxis_title="<b>User ID</b>",
            xaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            yaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            zaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            camera=dict(
                eye=dict(x=1.5, y=1.5, z=1.5),
                center=dict(x=0, y=0, z=0),
            ),
        ),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="rgba(255,255,255,0.6)"),
        height=550,
        legend=dict(
            x=1.05,
            y=0.5,
            font=dict(color="rgba(255,255,255,0.6)"),
            bgcolor="rgba(0,0,0,0.5)",
        ),
        margin=dict(l=0, r=0, t=40, b=0),
    )
    
    fig.update_traces(
        marker=dict(line=dict(width=1, color="rgba(255,255,255,0.1)")),
        selector=dict(mode="markers")
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Add insights
    with st.expander("📊 3D View Insights"):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(
                "Peak Risk Hour",
                f"{df_plot.loc[df_plot['Risk_Score'].idxmax(), 'Hour']}:00" if not df_plot.empty else "N/A"
            )
        with col2:
            high_risk_count = len(df_plot[df_plot['Risk_Score'] > 70])
            st.metric("High Risk Events (>70)", f"{high_risk_count:,}")
        with col3:
            st.metric(
                "Max Risk Score",
                f"{df_plot['Risk_Score'].max():.1f}" if not df_plot.empty else "N/A"
            )

def render_3d_attack_timeline(df: pd.DataFrame) -> None:
    """3D attack timeline visualization"""
    
    st.markdown("### ⏱️Attack Timeline")
    st.caption("Track suspicious events across time, risk score, and user activity")
    
    if df.empty:
        st.info("No events match the current filters.")
        return
    
    # Sample data if too large
    if len(df) > 5000:
        df_plot = df.sample(5000, random_state=42)
    else:
        df_plot = df
    
    # Prepare data - create day and week features
    df_plot = df_plot.copy()
    df_plot['Day'] = df_plot['Date'].dt.day
    df_plot['Week'] = df_plot['Date'].dt.isocalendar().week
    df_plot['Is_Suspicious'] = (df_plot['Label'] == 'Suspicious').astype(str)
    
    # Create 3D timeline plot
    fig = px.scatter_3d(
        df_plot,
        x='Day',
        y='Risk_Score',
        z='Hour',
        color='Risk_Tier',
        color_discrete_map=RISK_TIER_COLORS,
        symbol='Label',
        symbol_map={'Normal': 'circle', 'Suspicious': 'diamond'},
        hover_data=['Activity_Type', 'Action', 'User_ID', 'Resource_Accessed', 'Timestamp'],
        title="📈 Attack Timeline - Suspicious Events Over Time",
        template="plotly_dark",
        size='Risk_Score',
        size_max=8,
        opacity=0.7,
    )
    
    # Highlight suspicious events
    fig.update_traces(
        marker=dict(
            line=dict(width=1, color="rgba(255,255,255,0.1)")
        ),
        selector=dict(mode="markers")
    )
    
    fig.update_layout(
        scene=dict(
            xaxis_title="<b>Day of Month</b>",
            yaxis_title="<b>Risk Score</b>",
            zaxis_title="<b>Hour of Day</b>",
            xaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            yaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            zaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            camera=dict(
                eye=dict(x=1.8, y=1.8, z=1.2),
                center=dict(x=0, y=0, z=0),
            ),
        ),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="rgba(255,255,255,0.6)"),
        height=550,
        legend=dict(
            x=1.05,
            y=0.5,
            font=dict(color="rgba(255,255,255,0.6)"),
            bgcolor="rgba(0,0,0,0.5)",
        ),
        margin=dict(l=0, r=0, t=40, b=0),
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Add timeline insights
    with st.expander("📊 Timeline Insights"):
        col1, col2, col3 = st.columns(3)
        with col1:
            suspicious_count = len(df_plot[df_plot['Label'] == 'Suspicious'])
            st.metric("Total Suspicious Events", f"{suspicious_count:,}")
        with col2:
            if not df_plot.empty:
                peak_day = df_plot.loc[df_plot['Risk_Score'].idxmax(), 'Day']
                st.metric("Peak Risk Day", f"Day {peak_day}")
        with col3:
            avg_risk = df_plot['Risk_Score'].mean() if not df_plot.empty else 0
            st.metric("Average Risk Score", f"{avg_risk:.1f}")
            
            # ==================== 3D VISUALIZATIONS (WITH UNIQUE KEYS) ====================

def render_3d_risk_visualization_single(df: pd.DataFrame, key_prefix: str = "risk") -> None:
    """Interactive 3D scatter plot of risk events with unique key"""
    
    st.markdown("### 🎯Risk Visualization")
    st.caption("Explore suspicious events in 3D space - rotate, zoom, and hover for details")
    
    if df.empty:
        st.info("No events match the current filters.")
        return
    
    # Sample data if too large for performance
    if len(df) > 5000:
        df_plot = df.sample(5000, random_state=42)
    else:
        df_plot = df
    
    # Create 3D scatter plot
    fig = px.scatter_3d(
        df_plot,
        x="Hour",
        y="Risk_Score",
        z="User_ID",
        color="Risk_Tier",
        color_discrete_map=RISK_TIER_COLORS,
        hover_data=["Activity_Type", "Action", "Resource_Accessed", "Label", "Timestamp"],
        title="🧊 Risk Events in 3D Space",
        template="plotly_dark",
        opacity=0.7,
        size="Risk_Score",
        size_max=8,
        symbol="Label",
        symbol_map={"Normal": "circle", "Suspicious": "diamond"},
    )
    
    fig.update_layout(
        scene=dict(
            xaxis_title="<b>Hour of Day</b>",
            yaxis_title="<b>Risk Score</b>",
            zaxis_title="<b>User ID</b>",
            xaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            yaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            zaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            camera=dict(
                eye=dict(x=1.5, y=1.5, z=1.5),
                center=dict(x=0, y=0, z=0),
            ),
        ),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="rgba(255,255,255,0.6)"),
        height=550,
        legend=dict(
            x=1.05,
            y=0.5,
            font=dict(color="rgba(255,255,255,0.6)"),
            bgcolor="rgba(0,0,0,0.5)",
        ),
        margin=dict(l=0, r=0, t=40, b=0),
    )
    
    fig.update_traces(
        marker=dict(line=dict(width=1, color="rgba(255,255,255,0.1)")),
        selector=dict(mode="markers")
    )
    
    # ✅ ADD UNIQUE KEY HERE
    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_risk_3d")
    
    # Add insights
    with st.expander("📊 3D View Insights"):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(
                "Peak Risk Hour",
                f"{df_plot.loc[df_plot['Risk_Score'].idxmax(), 'Hour']}:00" if not df_plot.empty else "N/A"
            )
        with col2:
            high_risk_count = len(df_plot[df_plot['Risk_Score'] > 70])
            st.metric("High Risk Events (>70)", f"{high_risk_count:,}")
        with col3:
            st.metric(
                "Max Risk Score",
                f"{df_plot['Risk_Score'].max():.1f}" if not df_plot.empty else "N/A"
            )


def render_3d_attack_timeline_single(df: pd.DataFrame, key_prefix: str = "attack") -> None:
    """3D attack timeline visualization with unique key"""
    
    st.markdown("### ⏱️Attack Timeline")
    st.caption("Track suspicious events across time, risk score, and user activity")
    
    if df.empty:
        st.info("No events match the current filters.")
        return
    
    # Sample data if too large
    if len(df) > 5000:
        df_plot = df.sample(5000, random_state=42)
    else:
        df_plot = df
    
    # Prepare data - create day and week features
    df_plot = df_plot.copy()
    df_plot['Day'] = df_plot['Date'].dt.day
    df_plot['Week'] = df_plot['Date'].dt.isocalendar().week
    df_plot['Is_Suspicious'] = (df_plot['Label'] == 'Suspicious').astype(str)
    
    # Create 3D timeline plot
    fig = px.scatter_3d(
        df_plot,
        x='Day',
        y='Risk_Score',
        z='Hour',
        color='Risk_Tier',
        color_discrete_map=RISK_TIER_COLORS,
        symbol='Label',
        symbol_map={'Normal': 'circle', 'Suspicious': 'diamond'},
        hover_data=['Activity_Type', 'Action', 'User_ID', 'Resource_Accessed', 'Timestamp'],
        title="📈 Attack Timeline - Suspicious Events Over Time",
        template="plotly_dark",
        size='Risk_Score',
        size_max=8,
        opacity=0.7,
    )
    
    fig.update_traces(
        marker=dict(
            line=dict(width=1, color="rgba(255,255,255,0.1)")
        ),
        selector=dict(mode="markers")
    )
    
    fig.update_layout(
        scene=dict(
            xaxis_title="<b>Day of Month</b>",
            yaxis_title="<b>Risk Score</b>",
            zaxis_title="<b>Hour of Day</b>",
            xaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            yaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            zaxis=dict(
                color="rgba(255,255,255,0.5)",
                gridcolor="rgba(255,255,255,0.05)",
                backgroundcolor="rgba(0,0,0,0)",
            ),
            camera=dict(
                eye=dict(x=1.8, y=1.8, z=1.2),
                center=dict(x=0, y=0, z=0),
            ),
        ),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="rgba(255,255,255,0.6)"),
        height=550,
        legend=dict(
            x=1.05,
            y=0.5,
            font=dict(color="rgba(255,255,255,0.6)"),
            bgcolor="rgba(0,0,0,0.5)",
        ),
        margin=dict(l=0, r=0, t=40, b=0),
    )
    
    # ✅ ADD UNIQUE KEY HERE
    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_attack_3d")
    
    # Add timeline insights
    with st.expander("📊 Timeline Insights"):
        col1, col2, col3 = st.columns(3)
        with col1:
            suspicious_count = len(df_plot[df_plot['Label'] == 'Suspicious'])
            st.metric("Total Suspicious Events", f"{suspicious_count:,}")
        with col2:
            if not df_plot.empty:
                peak_day = df_plot.loc[df_plot['Risk_Score'].idxmax(), 'Day']
                st.metric("Peak Risk Day", f"Day {peak_day}")
        with col3:
            avg_risk = df_plot['Risk_Score'].mean() if not df_plot.empty else 0
            st.metric("Average Risk Score", f"{avg_risk:.1f}")

def render_3d_combined_view(df: pd.DataFrame) -> None:
    """Combined 3D view with both visualizations side by side"""
    
    st.markdown("### 🧊 3D Forensic Analysis")
    st.caption("Comprehensive 3D view of evidence patterns and attack timelines")
    
    if df.empty:
        st.info("No events match the current filters.")
        return
    
    # Tabs within 3D view - Each tab gets its own function call
    tab1, tab2 = st.tabs([
        "🎯 Risk Map",
        "⏱️ Attack Timeline"
    ])
    
    with tab1:
        render_3d_risk_visualization_single(df, key_prefix="risk_tab1")
    
    with tab2:
        render_3d_attack_timeline_single(df, key_prefix="attack_tab2")
    
            
# ==================== MAIN ====================
def main() -> None:
    st.markdown("""
    <div class="main-header">
        <span class="title">⚡ SherLog</span>
        <span class="badge">FORENSIC v1.0</span>
    </div>
    <div class="main-subtitle">Digital Evidence Chain of Custody Management System</div>
    """, unsafe_allow_html=True)

    if not DATA_PATH.exists():
        st.error(
            f"Dataset not found at {DATA_PATH}. "
            "Run `python scripts/01_data_cleaning.py` first."
        )
        st.stop()

    df = load_data()
    filtered = render_sidebar_filters(df)

    tabs = st.tabs([
        "📊 Overview",
        "🏆 Leaderboard",
        "📜 Custody",
        "🔎 Investigate",
        "🔐 Evidence",
        "🤖 AI",
        "🧊 3D View"
    ])

    with tabs[0]:
        filtered = render_main_search(filtered)  # ← ADD THIS LINE
        
        st.markdown("---")
        render_overview(filtered)
        render_charts(filtered)


    with tabs[1]:
        render_risk_leaderboard(filtered)

    with tabs[2]:
        render_chain_of_custody(filtered)

    with tabs[3]:
        render_event_lookup(filtered)

    with tabs[4]:
        render_evidence_ledger()

    with tabs[5]:
        render_model_evaluation(filtered)
        
    with tabs[6]:  # 3D View tab
         render_3d_combined_view(filtered)

if __name__ == "__main__":
    main()