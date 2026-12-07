import io
import json
import os
import re
import time
import pandas as pd
import streamlit as st
from google import genai
from assets.charts import ChartLibrary
from engine.query_processor import LogicEngine

# Page Config
st.set_page_config(page_title="Text to Visual", page_icon="📊", layout="wide")

MODEL_OPTIONS = [
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
]

# Custom CSS for Premium Look
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background-color: #0e0e0e;
        color: white;
    }

    .main {
        background: radial-gradient(circle at top left, #6c63ff22, transparent 40%),
                    radial-gradient(circle at bottom right, #1a1a2e, #0e0e0e);
    }

    .stTextInput > div > div > input {
        background-color: #1c1c2e !important;
        color: white !important;
        border: 1px solid #6c63ff !important;
        border-radius: 20px !important;
        padding: 10px 20px !important;
    }

    .stButton > button {
        background: linear-gradient(135deg, #6c63ff, #48cfad) !important;
        color: white !important;
        border-radius: 30px !important;
        border: none !important;
        padding: 10px 30px !important;
        font-weight: 600 !important;
        text-transform: uppercase;
        letter-spacing: 1px;
        transition: all 0.3s ease;
    }

    .stButton > button:hover {
        transform: scale(1.05);
        box-shadow: 0 0 20px #6c63ff66;
    }

    .metric-card {
        background: #1c1c2e;
        padding: 16px 20px;
        border-radius: 15px;
        border-left: 5px solid #6c63ff;
        margin-bottom: 16px;
    }

    .metric-label {
        font-size: 0.8rem;
        color: #a0a0c0;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    .metric-value {
        font-size: 1.6rem;
        font-weight: 800;
        color: #ffffff;
        margin-top: 4px;
    }

    .insights-box {
        background: #1c1c2e;
        padding: 16px 20px;
        border-radius: 15px;
        border-left: 5px solid #48cfad;
        margin: 12px 0 18px 0;
    }

    h1, h2, h3 {
        color: white !important;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load_dataset(file_bytes: bytes, file_name: str) -> pd.DataFrame:
    """Load CSV or Excel bytes into a DataFrame with Streamlit caching."""
    buffer = io.BytesIO(file_bytes)
    if file_name.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(buffer)
    return pd.read_csv(buffer)


def render_metric_card(label: str, value: str) -> None:
    """Render a styled KPI metric card."""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _is_transient_error(error_text: str) -> bool:
    """Return True for temporary overload or rate-limit API errors."""
    markers = ("503", "UNAVAILABLE", "high demand", "429", "RESOURCE_EXHAUSTED")
    lower = error_text.lower()
    return any(m.lower() in lower for m in markers)


def call_gemini(prompt: str) -> str:
    """Send a prompt to Gemini with retry and automatic fallback on 503/overload."""
    api_key = st.session_state.get("api_key") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return json.dumps({
            "error": "Missing API Key. Please provide it in the sidebar."
        })

    selected = st.session_state.get("model_name", MODEL_OPTIONS[0])
    candidates = [selected] + [m for m in MODEL_OPTIONS if m != selected]
    client = genai.Client(api_key=api_key)
    last_error = ""

    for idx, model_name in enumerate(candidates):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt
            )
            return response.text
        except Exception as e:
            last_error = str(e)
            if not _is_transient_error(last_error):
                return json.dumps({"error": last_error})
            if idx == 0:
                time.sleep(1.0)

    return json.dumps({
        "error": f"All Gemini models are temporarily busy. Please try again in a moment. ({last_error})"
    })


def safe_filename(title: str) -> str:
    """Convert a chart title into a safe CSV filename."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", title.strip()).strip("_").lower()
    return f"{cleaned or 'filtered_data'}.csv"


def init_session_state() -> None:
    """Initialize required Streamlit session state keys."""
    if "history" not in st.session_state:
        st.session_state.history = []
    if "active_index" not in st.session_state:
        st.session_state.active_index = None
    if "file_signature" not in st.session_state:
        st.session_state.file_signature = None


init_session_state()

# Sidebar
with st.sidebar:
    st.markdown("## 📊 Text to Visual")
    st.markdown("---")
    st.markdown("### 🔑 API & Model")
    api_key_input = st.text_input(
        "Google Gemini API Key",
        type="password",
        placeholder="Paste your API key here"
    )
    if api_key_input:
        st.session_state.api_key = api_key_input
        st.success("API Key saved!")

    st.session_state.model_name = st.selectbox(
        "Gemini Model",
        options=MODEL_OPTIONS,
        index=0,
        help="Switch models if needed for speed, capability, or quota."
    )

    st.markdown("---")
    st.markdown("### 📁 Upload Data")
    uploaded_file = st.file_uploader(
        "Upload a CSV or Excel file",
        type=["csv", "xlsx", "xls"]
    )

    if uploaded_file:
        signature = f"{uploaded_file.name}:{uploaded_file.size}"
        if st.session_state.file_signature != signature:
            try:
                df = load_dataset(uploaded_file.getvalue(), uploaded_file.name)
                st.session_state.df = df
                st.session_state.engine = LogicEngine(df)
                st.session_state.file_signature = signature
                st.session_state.history = []
                st.session_state.active_index = None
            except ImportError:
                st.error("Excel support requires `openpyxl`. Run `pip install -r requirements.txt`.")
            except Exception as e:
                st.error(f"Failed to read file: {str(e)}")

        if "df" in st.session_state:
            df = st.session_state.df
            st.success(f"✅ Loaded **{len(df):,}** rows from `{uploaded_file.name}`")
            with st.expander("🗂️ Columns Detected", expanded=True):
                for col in df.columns:
                    st.markdown(f"- `{col}` *({df[col].dtype})*")
    else:
        if st.session_state.file_signature is not None:
            for key in ("df", "engine", "file_signature"):
                st.session_state.pop(key, None)
            st.session_state.history = []
            st.session_state.active_index = None
        st.info("Upload a CSV or Excel file to begin exploration.")

    if st.session_state.history:
        st.markdown("---")
        st.markdown("### 🕘 Query History")
        for idx in range(len(st.session_state.history) - 1, -1, -1):
            item = st.session_state.history[idx]
            label = item["query"]
            if len(label) > 36:
                label = label[:33] + "..."
            if st.button(f"{idx + 1}. {label}", key=f"history_{idx}", use_container_width=True):
                st.session_state.active_index = idx
        if st.button("Clear History", key="clear_history", use_container_width=True):
            st.session_state.history = []
            st.session_state.active_index = None
            st.rerun()

# Main Layout
st.title("📊 Text to Visual")
st.subheader("Ask questions in plain English. Get instant charts and insights.")

if "df" in st.session_state:
    df = st.session_state.df
    numeric_cols = len(df.select_dtypes(include="number").columns)
    missing_cells = int(df.isna().sum().sum())

    kpi_cols = st.columns(4)
    with kpi_cols[0]:
        render_metric_card("Total Rows", f"{len(df):,}")
    with kpi_cols[1]:
        render_metric_card("Total Columns", f"{len(df.columns):,}")
    with kpi_cols[2]:
        render_metric_card("Numeric Columns", f"{numeric_cols:,}")
    with kpi_cols[3]:
        render_metric_card("Missing Values", f"{missing_cells:,}")

    col1, col2 = st.columns([1, 3])

    with col1:
        st.markdown("### 🔍 Ask a Question")
        query = st.text_input(
            "What do you want to explore?",
            placeholder="e.g. Top 10 products by revenue",
            key="query_input"
        )
        submit = st.button("Generate Visualization", use_container_width=True)

        st.markdown("---")
        st.markdown("### 📋 Dataset Preview")
        if st.checkbox("Show Raw Data (first 10 rows)"):
            st.dataframe(df.head(10), use_container_width=True)

    with col2:
        if submit and query:
            with st.spinner("Analyzing with Gemini..."):
                plan = st.session_state.engine.process_query(query, call_gemini)

                if isinstance(plan, dict) and "error" in plan:
                    st.error(plan["error"])
                else:
                    try:
                        result_df = st.session_state.engine.execute_logic(plan)
                        insights = st.session_state.engine.generate_insights(
                            query, result_df, call_gemini
                        )
                        st.session_state.history.append({
                            "query": query,
                            "plan": plan,
                            "result_df": result_df,
                            "insights": insights,
                        })
                        st.session_state.active_index = len(st.session_state.history) - 1
                    except Exception as e:
                        st.error(f"Logic Error: {str(e)}")

        active_idx = st.session_state.active_index
        if active_idx is not None and 0 <= active_idx < len(st.session_state.history):
            entry = st.session_state.history[active_idx]
            plan = entry["plan"]
            result_df = entry["result_df"]
            insights = entry.get("insights", "")

            chart_type = plan.get("chart_type", "bar")
            x = plan.get("x")
            y = plan.get("y")
            z = plan.get("z")
            title = plan.get("title", "Generated Visual")

            st.markdown(f"### {title}")
            try:
                fig = ChartLibrary.create_chart(chart_type, result_df, x, y, title, z=z)
                st.plotly_chart(fig, use_container_width=True)
            except Exception as e:
                st.error(f"Chart Rendering Error: {str(e)}")

            if insights:
                st.markdown("#### 💡 Key Insights")
                with st.container(border=True):
                    st.markdown(insights)

            with st.expander("📋 Filtered Data & CSV Export"):
                st.caption(f"Showing {len(result_df):,} rows × {len(result_df.columns)} columns")
                st.dataframe(result_df, use_container_width=True)
                csv_bytes = result_df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="⬇️ Download Result as CSV",
                    data=csv_bytes,
                    file_name=safe_filename(title),
                    mime="text/csv",
                )

            with st.expander("🔧 Technical Details"):
                st.markdown(f"**Chart Type:** `{chart_type}` | **X:** `{x}` | **Y:** `{y}`" + (f" | **Z:** `{z}`" if z else ""))
                st.code(plan["pandas_code"], language="python")
        elif not (submit and query):
            st.info("👋 Upload a dataset and enter a query to generate a visualization.")
else:
    st.warning("👈 Upload a CSV or Excel file in the sidebar to start exploring.")

st.markdown("""
<div style='text-align: center; color: #444; padding: 20px; margin-top: 40px;'>
    Built by Saksham Pratap
</div>
""", unsafe_allow_html=True)
