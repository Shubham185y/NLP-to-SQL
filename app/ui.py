import html
import inspect
import os
import warnings
from typing import Any, cast

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from pandas.api.types import is_datetime64_any_dtype, is_numeric_dtype

# ---------------------------------------------------------
# 0. CONSTANTS & COMPAT
# ---------------------------------------------------------
DEFAULT_API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000/query",
)
SAMPLE_PROMPTS = [
    "Total spending by category",
    "Monthly transaction volume trend",
    "Top 5 merchants by revenue",
    "Average transaction amount by account type",
    "Total number of transactions by status",
    "Top 10 merchants by transaction count",
    "Average transaction amount by category",
    "Show the 10 largest transactions",
    "Total transaction amount by merchant country",
    "Show the 10 most recent transactions",
]
PALETTE = ["#60A5FA", "#A78BFA", "#F472B6", "#34D399", "#FBBF24", "#F87171", "#22D3EE"]
TIME_HINTS = ("date", "month", "day", "week", "year", "quarter", "time")
MAX_BARS = 30
MAX_PIE_SLICES = 8

# Streamlit renamed use_container_width -> width="stretch". Support both.
# Typed as dict[str, Any] so Pylance doesn't try to match it against Streamlit's overloads.
STRETCH: dict[str, Any]
if "width" in inspect.signature(st.button).parameters:
    STRETCH = {"width": "stretch"}
else:
    STRETCH = {"use_container_width": True}

# ---------------------------------------------------------
# 1. PAGE CONFIG & CSS
# ---------------------------------------------------------
st.set_page_config(
    page_title="NL→SQL Analytics Copilot",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="auto",  # collapses itself on phones
)

st.markdown(
    """
    <style>
        .hero-title {
            font-size: clamp(1.8rem, 5vw, 2.7rem);
            font-weight: 800;
            line-height: 1.15;
            background: linear-gradient(90deg, #60A5FA, #A78BFA, #F472B6);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.3rem;
        }
        .hero-subtitle {
            font-size: clamp(.95rem, 2.4vw, 1.08rem);
            opacity: 0.75;
            margin-bottom: 1.2rem;
            max-width: 60ch;
        }

        /* KPI cards: a grid that wraps by itself, so no tiny columns on phones */
        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 12px;
            margin: .6rem 0 1rem 0;
        }
        .kpi {
            background: rgba(128,128,128,.08);
            border: 1px solid rgba(128,128,128,.2);
            border-left: 4px solid #60A5FA;
            border-radius: 12px;
            padding: 12px 16px;
        }
        .kpi.violet { border-left-color: #A78BFA; }
        .kpi.pink   { border-left-color: #F472B6; }
        .kpi.green  { border-left-color: #34D399; }
        .kpi .label { font-size: .8rem; opacity: .7; }
        .kpi .value { font-size: clamp(1.3rem, 4vw, 1.8rem); font-weight: 700; line-height: 1.25; word-break: break-word; }

        .asked { opacity: .8; margin: 1.2rem 0 .2rem 0; word-break: break-word; }
        .asked b { opacity: 1; }

        .empty {
            border: 1px dashed rgba(128,128,128,.4);
            border-radius: 14px;
            padding: 2rem 1.2rem;
            text-align: center;
            opacity: .85;
            margin-top: 1.2rem;
        }

        /* Touch-friendly controls */
        .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
            border-radius: 10px;
            font-weight: 600;
            min-height: 2.75rem;
            transition: transform .12s ease, box-shadow .12s ease;
        }
        .stButton > button:hover, .stFormSubmitButton > button:hover { transform: translateY(-1px); }
        .stTextInput input { font-size: 1rem; padding: 12px 14px; }

        /* Visible keyboard focus */
        button:focus-visible, input:focus-visible { outline: 2px solid #A78BFA !important; outline-offset: 2px; }

        /* Tabs scroll sideways instead of overflowing */
        .stTabs [data-baseweb="tab-list"] { overflow-x: auto; scrollbar-width: none; }

        footer { visibility: hidden; }

        @media (max-width: 640px) {
            .block-container { padding: 1rem .8rem 3rem !important; }
            .stTabs [data-baseweb="tab"] { padding: .5rem .7rem; }
        }
        @media (prefers-reduced-motion: reduce) {
            * { transition: none !important; }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 2. SESSION STATE
# ---------------------------------------------------------
st.session_state.setdefault("history", [])
st.session_state.setdefault("question", "")
st.session_state.setdefault("last_response", None)
st.session_state.setdefault("last_question", "")
st.session_state.setdefault("error", None)
st.session_state.setdefault("result_id", 0)
st.session_state.setdefault("sample_pick", None)


def request_run():
    st.session_state.run_requested = True


def use_question(q: str):
    """Fill the box and run immediately (used by history items)."""
    st.session_state.question = q
    st.session_state.run_requested = True


def pick_sample():
    q = st.session_state.sample_pick
    st.session_state.sample_pick = None
    if q:
        use_question(q)


def clear_history():
    st.session_state.history = []
    st.session_state.last_response = None
    st.session_state.error = None


# ---------------------------------------------------------
# 3. HELPERS
# ---------------------------------------------------------
def pretty(name: str) -> str:
    return str(name).replace("_", " ").strip().capitalize()


def is_time_name(name: str) -> bool:
    return any(h in str(name).lower() for h in TIME_HINTS)


def is_id_name(name: str) -> bool:
    n = str(name).lower()
    return n == "id" or n.endswith("_id")


def plotly_template() -> str:
    try:
        return "plotly_dark" if st.context.theme.type == "dark" else "plotly_white"
    except (AttributeError, RuntimeError):
        return "plotly_dark"


def prepare_df(rows) -> pd.DataFrame:
    df = pd.DataFrame(rows)

    # Numbers that arrive as strings (e.g. Decimals) become numeric, ids stay as-is.
    for col in df.columns:
        if is_id_name(col) or df.empty:
            continue
        converted = cast(pd.Series, pd.to_numeric(df[col], errors="coerce"))
        if converted.notna().all():
            df[col] = converted

    # Parse date-like text columns. Numeric ones (month = 1..12) are left alone.
    for col in df.columns:
        if is_time_name(col) and not is_numeric_dtype(df[col]) and not df.empty:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                parsed = pd.to_datetime(df[col], errors="coerce")
            if parsed.notna().all():
                df[col] = parsed
    return df


def call_api(api_url: str, question: str) -> dict:
    try:
        response = requests.post(api_url, json={"question": question}, timeout=60)
    except requests.exceptions.ConnectionError:
        return {
            "error": f"Can't reach the backend at {api_url}. Start it (for example with uvicorn) and try again."
        }
    except requests.exceptions.Timeout:
        return {
            "error": "The backend took longer than 60 seconds. Try a narrower question."
        }
    except requests.exceptions.RequestException as exc:
        return {"error": f"Request failed: {exc}"}

    if response.status_code != 200:
        try:
            detail = response.json().get("detail", "Something went wrong.")
        except ValueError:
            detail = response.text or "Something went wrong."
        return {"error": f"API error ({response.status_code}): {detail}"}

    try:
        return {"data": response.json()}
    except ValueError:
        return {"error": "The backend returned something that isn't valid JSON."}


def kpi_card(label: str, value, tone: str = "") -> str:
    return (
        f'<div class="kpi {tone}"><div class="label">{html.escape(str(label))}</div>'
        f'<div class="value">{html.escape(str(value))}</div></div>'
    )


def format_seconds(value) -> str:
    try:
        return f"{float(value):.2f}s"
    except (TypeError, ValueError):
        return "n/a"


def group_small_slices(
    d: pd.DataFrame, names: str, values: str, keep: int
) -> pd.DataFrame:
    d = cast(pd.DataFrame, d.groupby(names, as_index=False)[values].sum()).sort_values(
        values, ascending=False
    )
    if len(d) > keep:
        other = d[values].iloc[keep - 1 :].sum()
        d = pd.concat(
            [d.head(keep - 1), pd.DataFrame({names: ["Other"], values: [other]})],
            ignore_index=True,
        )
    return d


# ---------------------------------------------------------
# 4. CHART
# ---------------------------------------------------------
def render_chart(df: pd.DataFrame, rid: int):
    numeric_cols = [
        c for c in df.select_dtypes(include="number").columns if not is_id_name(c)
    ]
    # A numeric "month" or "year" is an axis, not a measure
    measures = [c for c in numeric_cols if not is_time_name(c)] or numeric_cols
    time_cols = [
        c for c in df.columns if is_datetime64_any_dtype(df[c]) or is_time_name(c)
    ]
    cat_cols = [
        c
        for c in df.columns
        if not is_numeric_dtype(df[c]) and not is_datetime64_any_dtype(df[c])
    ]

    if df.empty:
        st.info(
            "The query ran but returned no rows. Try widening the date range or removing a filter."
        )
        return
    if not measures:
        st.info(
            "This result has no numeric column to chart. Check the Data Explorer tab."
        )
        return

    # One row = a headline number, not a chart
    if len(df) == 1:
        cards = "".join(
            kpi_card(
                pretty(c),
                (
                    f"{df[c].iloc[0]:,.2f}"
                    if isinstance(df[c].iloc[0], float)
                    else f"{df[c].iloc[0]:,}"
                ),
                ["", "violet", "pink", "green"][i % 4],
            )
            for i, c in enumerate(measures[:4])
        )
        st.markdown(f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)
        return

    # Smart defaults
    chart_options = ["Bar", "Line", "Area", "Pie", "Scatter", "Histogram"]
    if time_cols:
        default_chart, default_x = "Line", time_cols[0]
    elif cat_cols:
        default_chart = "Pie" if len(df) <= MAX_PIE_SLICES else "Bar"
        default_x = cat_cols[0]
    else:
        default_chart, default_x = "Histogram", measures[0]
    default_y = next((m for m in measures if m != default_x), measures[0])

    all_cols = df.columns.tolist()
    with st.expander("Chart options", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        chart_type = cast(
            str,
            c1.selectbox(
                "Chart type",
                chart_options,
                index=chart_options.index(default_chart),
                key=f"ct_{rid}",
            ),
        )
        x_col = cast(
            str,
            c2.selectbox(
                "X-axis / category",
                all_cols,
                index=all_cols.index(default_x),
                key=f"x_{rid}",
            ),
        )
        y_col = cast(
            str,
            c3.selectbox(
                "Value", measures, index=measures.index(default_y), key=f"y_{rid}"
            ),
        )
        group_options = ["None"] + [c for c in cat_cols if c != x_col]
        group_col = cast(
            str,
            c4.selectbox(
                "Split by",
                group_options,
                key=f"g_{rid}",
                disabled=chart_type in ("Pie", "Histogram") or len(group_options) == 1,
                help="Draw one series per value of this column.",
            ),
        )
    color = (
        None if group_col == "None" or chart_type in ("Pie", "Histogram") else group_col
    )

    plot_df = df.copy()
    note = None
    x_is_ordered = is_datetime64_any_dtype(plot_df[x_col]) or is_numeric_dtype(
        plot_df[x_col]
    )

    common: dict[str, Any] = {
        "template": plotly_template(),
        "color_discrete_sequence": PALETTE,
    }

    if chart_type == "Line":
        if x_is_ordered:
            plot_df = plot_df.sort_values(x_col)
        fig = px.line(
            plot_df,
            x=x_col,
            y=y_col,
            color=color,
            markers=len(plot_df) <= 60,
            title=f"{pretty(y_col)} over {pretty(x_col)}",
            **common,
        )
    elif chart_type == "Area":
        if x_is_ordered:
            plot_df = plot_df.sort_values(x_col)
        fig = px.area(
            plot_df,
            x=x_col,
            y=y_col,
            color=color,
            title=f"{pretty(y_col)} trend over {pretty(x_col)}",
            **common,
        )
    elif chart_type == "Bar":
        if not x_is_ordered and color is None:
            plot_df = plot_df.sort_values(y_col, ascending=False)
            if len(plot_df) > MAX_BARS:
                note = f"Showing the top {MAX_BARS} of {len(plot_df)} categories. The Data Explorer tab has all rows."
                plot_df = plot_df.head(MAX_BARS)
        elif x_is_ordered:
            plot_df = plot_df.sort_values(x_col)
        fig = px.bar(
            plot_df,
            x=x_col,
            y=y_col,
            color=color,
            barmode="group",
            title=f"{pretty(y_col)} by {pretty(x_col)}",
            **common,
        )
    elif chart_type == "Pie":
        pie_df = group_small_slices(plot_df, x_col, y_col, MAX_PIE_SLICES)
        if (pie_df[y_col] < 0).any():
            st.info(
                "A pie can't show negative values. Switch to Bar to see this result."
            )
            return
        if len(plot_df) > MAX_PIE_SLICES:
            note = (
                "Smaller categories are grouped into 'Other' to keep the pie readable."
            )
        fig = px.pie(
            pie_df,
            names=x_col,
            values=y_col,
            hole=0.5,
            title=f"{pretty(y_col)} split by {pretty(x_col)}",
            **common,
        )
        fig.update_traces(textposition="inside", textinfo="percent", sort=False)
    elif chart_type == "Scatter":
        fig = px.scatter(
            plot_df,
            x=x_col,
            y=y_col,
            color=color,
            title=f"{pretty(y_col)} vs {pretty(x_col)}",
            **common,
        )
    else:
        fig = px.histogram(
            plot_df,
            x=x_col,
            nbins=30,
            title=f"Distribution of {pretty(x_col)}",
            **common,
        )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=460,
        margin={"l": 10, "r": 10, "t": 55, "b": 10},
        legend={
            "orientation": "h",
            "yanchor": "top",
            "y": -0.18,
            "x": 0,
            "title_text": "",
        },
        title={"font": {"size": 17}, "x": 0.01},
        hovermode="x unified" if chart_type in ("Line", "Area") else "closest",
    )
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True, tickformat=",")

    st.plotly_chart(
        fig,
        config={"displaylogo": False, "responsive": True, "displayModeBar": "hover"},
        **STRETCH,
    )
    if note:
        st.caption(note)


# ---------------------------------------------------------
# 5. SIDEBAR
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("### ⚡ Copilot Controls")
    api_url = st.text_input(
        "Backend API endpoint",
        value=DEFAULT_API_URL,
        help="Your FastAPI/Flask NL-to-SQL endpoint",
    )

    st.divider()
    st.markdown("### 🕒 Recent queries")
    if not st.session_state.history:
        st.caption("Questions you run will appear here.")
    else:
        for i, item in enumerate(st.session_state.history):
            label = item if len(item) <= 34 else item[:32] + "…"
            st.button(
                f"↪ {label}",
                key=f"hist_{i}",
                help=item,
                on_click=use_question,
                args=(item,),
                **STRETCH,
            )
        st.button("🗑️ Clear history", on_click=clear_history, **STRETCH)

# ---------------------------------------------------------
# 6. HEADER, SAMPLES, QUESTION FORM
# ---------------------------------------------------------
st.markdown(
    '<div class="hero-title">NL→SQL Analytics Copilot</div>', unsafe_allow_html=True
)
st.markdown(
    '<div class="hero-subtitle">Turn plain English questions into SQL, tables and charts in one step.</div>',
    unsafe_allow_html=True,
)

st.caption("Try a sample question")
st.pills(
    "Sample questions",
    SAMPLE_PROMPTS,
    selection_mode="single",
    key="sample_pick",
    on_change=pick_sample,
    label_visibility="collapsed",
)

# A form means Enter submits, and typing doesn't rerun the app on every blur
with st.form("ask", border=False):
    search_col, btn_col = st.columns([5, 1], vertical_alignment="bottom")
    with search_col:
        st.text_input(
            "Ask a question",
            key="question",
            placeholder="e.g. Show me total spend per month in 2026",
            label_visibility="collapsed",
        )
    with btn_col:
        st.form_submit_button(
            "✨ Analyze", type="primary", on_click=request_run, **STRETCH
        )

# ---------------------------------------------------------
# 7. RUN THE QUERY
# ---------------------------------------------------------
if st.session_state.pop("run_requested", False):
    question = st.session_state.question.strip()
    if not question:
        st.session_state.error = (
            "warning",
            "Type a question first, or pick a sample above.",
        )
    else:
        with st.status(
            "Translating your question to SQL and fetching the data…", expanded=False
        ) as status:
            outcome = call_api(api_url, question)
            if "error" in outcome:
                status.update(label="Couldn't get results", state="error")
            else:
                status.update(label="Done", state="complete")

        if "error" in outcome:
            st.session_state.last_response = None
            st.session_state.error = ("error", outcome["error"])
        else:
            st.session_state.error = None
            st.session_state.last_response = outcome["data"]
            st.session_state.last_question = question
            st.session_state.result_id += 1
            history = [question] + [
                h for h in st.session_state.history if h != question
            ]
            st.session_state.history = history[:10]
            st.rerun()  # refreshes the sidebar history

if st.session_state.error:
    level, message = st.session_state.error
    (st.warning if level == "warning" else st.error)(message)

# ---------------------------------------------------------
# 8. RESULTS
# ---------------------------------------------------------
data = st.session_state.last_response
if data:
    df = prepare_df(data.get("results", []))
    rid = st.session_state.result_id

    head_col, rerun_col = st.columns([5, 1], vertical_alignment="center")
    head_col.markdown(
        f'<div class="asked">Results for <b>{html.escape(st.session_state.last_question)}</b></div>',
        unsafe_allow_html=True,
    )
    rerun_col.button(
        "↻ Re-run",
        on_click=use_question,
        args=(st.session_state.last_question,),
        **STRETCH,
    )

    cards = "".join(
        [
            kpi_card("Rows returned", f"{data.get('row_count', len(df)):,}"),
            kpi_card("Columns", len(df.columns), "violet"),
            kpi_card(
                "Processing time", format_seconds(data.get("processing_time")), "pink"
            ),
        ]
    )
    st.markdown(f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)

    tab_chart, tab_data, tab_sql = st.tabs(
        ["📊 Visualization", "📋 Data Explorer", "🧾 Generated SQL"]
    )

    with tab_chart:
        render_chart(df, rid)

    with tab_data:
        if df.empty:
            st.info("No rows to show.")
        else:
            needle = st.text_input(
                "Filter rows",
                key=f"filter_{rid}",
                placeholder="Type to filter any column",
                label_visibility="collapsed",
            )
            shown = df
            if needle.strip():
                mask = (
                    df.astype(str)
                    .apply(
                        lambda col: col.str.contains(
                            needle.strip(), case=False, regex=False
                        )
                    )
                    .any(axis=1)
                )
                shown = df[mask]
            st.caption(f"Showing {len(shown):,} of {len(df):,} rows")
            st.dataframe(shown, hide_index=True, **STRETCH)
            st.download_button(
                "⬇️ Download as CSV",
                shown.to_csv(index=False).encode("utf-8"),
                file_name="query_results.csv",
                mime="text/csv",
            )

    with tab_sql:
        st.code(data.get("sql", ""), language="sql")
        st.caption(
            "The model writes this query. Skim it before relying on the numbers."
        )

elif not st.session_state.error:
    st.markdown(
        '<div class="empty"><b>Your answer shows up here</b><br>'
        "Pick a sample above or type your own question and press Enter.</div>",
        unsafe_allow_html=True,
    )
