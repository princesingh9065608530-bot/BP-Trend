"""Streamlit UI for AI-Based Blood Pressure Trend Analysis."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analysis import (
    add_moving_averages,
    analyze_trend_direction,
    build_daily_averages,
    compute_summary_stats,
    enrich_bp_features,
)
from src.data_handler import (
    DataValidationError,
    append_manual_reading,
    generate_sample_data,
    load_bp_csv,
)
from src.insights import generate_insights
from src.models import (
    AHA_CATEGORIES,
    CATEGORY_COLORS,
    classify_dataframe,
    detect_anomalies,
    forecast_next_7_days,
)
from src.report_generator import export_analysis_pdf, export_readings_csv


st.set_page_config(
    page_title="AI Blood Pressure Trend Analysis",
    page_icon="❤️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _init_session_state() -> None:
    if "bp_df" not in st.session_state:
        st.session_state.bp_df = generate_sample_data(
            days=90, seed=42, scenario="Gradual Rise + Evening Spikes"
        )
        st.session_state.data_source_label = "Demo Sample (Gradual Rise + Evening Spikes)"
        st.session_state.upload_warnings = []


def _render_bp_trend_chart(df: pd.DataFrame, ma_window: int) -> go.Figure:
    fig = go.Figure()

    # AHA reference lines for quick clinical context
    fig.add_hline(y=120, line_dash="dot", line_color="rgba(46,139,87,0.35)", annotation_text="Normal <120")
    fig.add_hline(y=130, line_dash="dot", line_color="rgba(230,126,34,0.40)", annotation_text="Stage 1 (130)")
    fig.add_hline(y=140, line_dash="dot", line_color="rgba(192,57,43,0.40)", annotation_text="Stage 2 (140)")
    fig.add_hline(y=80, line_dash="dot", line_color="rgba(52,152,219,0.30)", annotation_text="DBP 80")

    fig.add_trace(
        go.Scatter(
            x=df["timestamp"],
            y=df["systolic"],
            mode="lines+markers",
            name="Systolic (mmHg)",
            line=dict(color="rgba(214, 69, 65, 0.38)", width=1.5),
            marker=dict(size=5, color="rgba(214, 69, 65, 0.65)"),
            hovertemplate="%{x|%b %d, %Y %H:%M}<br>Systolic: %{y} mmHg<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["timestamp"],
            y=df["sys_ma"],
            mode="lines",
            name=f"Systolic {ma_window}-pt Moving Avg",
            line=dict(color="#C0392B", width=3),
            hovertemplate="%{x|%b %d, %Y %H:%M}<br>Systolic MA: %{y} mmHg<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["timestamp"],
            y=df["diastolic"],
            mode="lines+markers",
            name="Diastolic (mmHg)",
            line=dict(color="rgba(41, 128, 185, 0.38)", width=1.5),
            marker=dict(size=5, color="rgba(41, 128, 185, 0.65)"),
            hovertemplate="%{x|%b %d, %Y %H:%M}<br>Diastolic: %{y} mmHg<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["timestamp"],
            y=df["dia_ma"],
            mode="lines",
            name=f"Diastolic {ma_window}-pt Moving Avg",
            line=dict(color="#1F618D", width=3),
            hovertemplate="%{x|%b %d, %Y %H:%M}<br>Diastolic MA: %{y} mmHg<extra></extra>",
        )
    )

    anomalies = df[df["is_anomaly"]]
    if not anomalies.empty:
        fig.add_trace(
            go.Scatter(
                x=anomalies["timestamp"],
                y=anomalies["systolic"],
                mode="markers",
                name="Flagged Anomaly (Systolic)",
                marker=dict(
                    symbol="diamond",
                    size=11,
                    color="#F1C40F",
                    line=dict(color="#7D3C98", width=2),
                ),
                text=anomalies["anomaly_reason"],
                hovertemplate="%{x|%b %d, %Y %H:%M}<br>Systolic: %{y} mmHg<br>%{text}<extra></extra>",
            )
        )

    fig.update_layout(
        title="Systolic & Diastolic Blood Pressure Trend Over Time",
        xaxis_title="Date & Time",
        yaxis_title="Blood Pressure (mmHg)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        height=440,
        margin=dict(l=20, r=20, t=65, b=20),
    )
    return fig


def _render_pulse_chart(df: pd.DataFrame, ma_window: int) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["timestamp"],
            y=df["pulse"],
            mode="lines+markers",
            name="Pulse (bpm)",
            line=dict(color="rgba(142, 68, 173, 0.35)", width=1.5),
            marker=dict(size=5, color="rgba(142, 68, 173, 0.65)"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["timestamp"],
            y=df["pulse_ma"],
            mode="lines",
            name=f"Pulse {ma_window}-pt Moving Avg",
            line=dict(color="#8E44AD", width=3),
        )
    )
    fig.update_layout(
        title="Pulse / Heart Rate Trend",
        xaxis_title="Date & Time",
        yaxis_title="Pulse (bpm)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        height=310,
        margin=dict(l=20, r=20, t=55, b=20),
    )
    return fig


def _render_forecast_chart(df: pd.DataFrame, forecast_df: pd.DataFrame) -> go.Figure:
    daily = build_daily_averages(df).tail(28)
    fig = go.Figure()

    # Historical daily averages
    fig.add_trace(
        go.Scatter(
            x=daily["date"],
            y=daily["systolic"],
            mode="lines+markers",
            name="Historical Daily Avg Systolic",
            line=dict(color="#C0392B", width=2),
            marker=dict(size=6),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["date"],
            y=daily["diastolic"],
            mode="lines+markers",
            name="Historical Daily Avg Diastolic",
            line=dict(color="#1F618D", width=2),
            marker=dict(size=6),
        )
    )

    # Connect last historical point to forecast smoothly
    last_date = daily["date"].iloc[-1]
    last_sys = daily["systolic"].iloc[-1]
    last_dia = daily["diastolic"].iloc[-1]

    f_dates = pd.concat([pd.Series([last_date]), forecast_df["date"]], ignore_index=True)
    f_sys = pd.concat([pd.Series([last_sys]), forecast_df["pred_systolic"]], ignore_index=True)
    f_dia = pd.concat([pd.Series([last_dia]), forecast_df["pred_diastolic"]], ignore_index=True)

    # Systolic uncertainty band
    fig.add_trace(
        go.Scatter(
            x=pd.concat([forecast_df["date"], forecast_df["date"][::-1]]),
            y=pd.concat([forecast_df["sys_upper"], forecast_df["sys_lower"][::-1]]),
            fill="toself",
            fillcolor="rgba(192, 57, 43, 0.14)",
            line=dict(color="rgba(255,255,255,0)"),
            hoverinfo="skip",
            name="Systolic 90% Interval",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=f_dates,
            y=f_sys,
            mode="lines+markers",
            name="7-Day Forecast Systolic",
            line=dict(color="#E74C3C", width=2.5, dash="dash"),
            marker=dict(size=7, symbol="circle-open"),
        )
    )

    # Diastolic uncertainty band
    fig.add_trace(
        go.Scatter(
            x=pd.concat([forecast_df["date"], forecast_df["date"][::-1]]),
            y=pd.concat([forecast_df["dia_upper"], forecast_df["dia_lower"][::-1]]),
            fill="toself",
            fillcolor="rgba(31, 97, 141, 0.14)",
            line=dict(color="rgba(255,255,255,0)"),
            hoverinfo="skip",
            name="Diastolic 90% Interval",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=f_dates,
            y=f_dia,
            mode="lines+markers",
            name="7-Day Forecast Diastolic",
            line=dict(color="#2980B9", width=2.5, dash="dash"),
            marker=dict(size=7, symbol="circle-open"),
        )
    )

    fig.update_layout(
        title="Recent Daily Averages & 7-Day Forecast (Ridge Regression)",
        xaxis_title="Date",
        yaxis_title="Blood Pressure (mmHg)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        height=430,
        margin=dict(l=20, r=20, t=65, b=20),
    )
    return fig


def main() -> None:
    _init_session_state()

    # -------------------- Sidebar --------------------
    with st.sidebar:
        st.header("Data & Settings")
        source_mode = st.radio(
            "Choose Data Source",
            ["Demo Sample Data", "Upload CSV File"],
            index=0,
        )

        if source_mode == "Demo Sample Data":
            scenario = st.selectbox(
                "Sample Scenario",
                [
                    "Gradual Rise + Evening Spikes",
                    "Stable / Well-Controlled",
                    "With Hypertensive Crisis Alert",
                ],
            )
            sample_days = st.slider("History Length (days)", min_value=21, max_value=120, value=90, step=7)
            if st.button("Load / Regenerate Sample Data", width="stretch"):
                st.session_state.bp_df = generate_sample_data(days=sample_days, seed=42, scenario=scenario)
                st.session_state.data_source_label = f"Demo Sample ({scenario}, {sample_days}d)"
                st.session_state.upload_warnings = []
                st.success("Sample data loaded.")
        else:
            uploaded = st.file_uploader("Upload Blood Pressure CSV", type=["csv"])
            st.caption(
                "Expected columns: `timestamp` (or `date` + `time`), `systolic`, `diastolic`, `pulse`, optional `notes`."
            )
            if uploaded is not None:
                file_sig = f"{uploaded.name}:{uploaded.size}"
                if st.session_state.get("last_uploaded_sig") != file_sig:
                    try:
                        res = load_bp_csv(uploaded.getvalue())
                        st.session_state.bp_df = res.dataframe
                        st.session_state.data_source_label = f"Uploaded CSV ({uploaded.name})"
                        st.session_state.upload_warnings = res.warnings
                        st.session_state.last_uploaded_sig = file_sig
                        st.success(f"Loaded {len(res.dataframe)} valid readings from {uploaded.name}.")
                    except DataValidationError as exc:
                        st.error(f"CSV Error: {exc}")

        if st.session_state.get("upload_warnings"):
            with st.expander("CSV Cleaning Notices", expanded=True):
                for w in st.session_state.upload_warnings:
                    st.warning(w)

        st.divider()

        # Manual Reading Entry Form
        with st.expander("Add Reading Manually", expanded=False):
            with st.form("manual_reading_form", clear_on_submit=True):
                m_date = st.date_input("Date", value=datetime.now().date())
                m_time = st.time_input("Time", value=datetime.now().time().replace(second=0, microsecond=0))
                col_s, col_d = st.columns(2)
                m_sys = col_s.number_input("Systolic", min_value=50, max_value=300, value=122, step=1)
                m_dia = col_d.number_input("Diastolic", min_value=30, max_value=200, value=79, step=1)
                m_pulse = st.number_input("Pulse (bpm)", min_value=30, max_value=240, value=72, step=1)
                m_notes = st.text_input("Notes (optional)", placeholder="e.g., After morning walk")
                submitted = st.form_submit_button("Add Reading", width="stretch")
                if submitted:
                    ts = datetime.combine(m_date, m_time)
                    try:
                        st.session_state.bp_df = append_manual_reading(
                            st.session_state.bp_df, ts, int(m_sys), int(m_dia), int(m_pulse), m_notes
                        )
                        st.success(f"Added {int(m_sys)}/{int(m_dia)} mmHg (pulse {int(m_pulse)}).")
                    except DataValidationError as exc:
                        st.error(str(exc))

        st.divider()
        st.subheader("Analysis Settings")
        date_window = st.selectbox("Time Range", ["All Data", "Last 30 Days", "Last 14 Days"])
        ma_window = st.slider("Moving Average Window (readings)", min_value=3, max_value=21, value=7)
        contamination = st.slider(
            "Anomaly Sensitivity (Isolation Forest)",
            min_value=0.02,
            max_value=0.15,
            value=0.06,
            step=0.01,
            help="Expected proportion of unusual readings for Isolation Forest.",
        )
        z_threshold = st.slider(
            "Z-Score Threshold",
            min_value=1.8,
            max_value=3.2,
            value=2.2,
            step=0.1,
            help="Standard deviations from your personal mean to flag a reading.",
        )

        st.divider()
        st.caption(
            "Educational Project Notice: Not a medical device. Always consult a qualified healthcare professional."
        )

    # -------------------- Main Header & Disclaimer --------------------
    st.title("AI-Based Blood Pressure Trend Analysis")
    st.caption(f"Active Dataset: **{st.session_state.data_source_label}**")

    st.info(
        "**Medical Disclaimer:** This application is an **educational student project** designed to demonstrate "
        "time-series analysis and machine learning concepts. It is **not a medical device** and is **not a substitute "
        "for professional medical advice, diagnosis, or treatment**."
    )

    raw_df = st.session_state.bp_df.copy()
    if raw_df.empty:
        st.warning("No readings available. Use the sidebar to upload a CSV, add a reading, or load sample data.")
        return

    # Optional time-range filter
    raw_df["timestamp"] = pd.to_datetime(raw_df["timestamp"])
    max_ts = raw_df["timestamp"].max()
    if date_window == "Last 30 Days":
        filtered_df = raw_df[raw_df["timestamp"] >= (max_ts - pd.Timedelta(days=30))].copy()
    elif date_window == "Last 14 Days":
        filtered_df = raw_df[raw_df["timestamp"] >= (max_ts - pd.Timedelta(days=14))].copy()
    else:
        filtered_df = raw_df

    if filtered_df.empty:
        st.warning("No readings fall within the selected time window.")
        return

    # Run analytical & ML pipeline
    enriched = enrich_bp_features(filtered_df)
    enriched = add_moving_averages(enriched, window=ma_window)
    enriched = classify_dataframe(enriched)
    enriched = detect_anomalies(enriched, contamination=contamination, z_threshold=z_threshold)

    stats = compute_summary_stats(enriched)
    trend = analyze_trend_direction(enriched)
    forecast = forecast_next_7_days(enriched, horizon_days=7)
    insights = generate_insights(enriched, stats, trend, forecast)

    # -------------------- Clinical Safety Banners --------------------
    if insights.has_crisis and insights.crisis_message:
        st.error(insights.crisis_message, icon="🚨")
    elif insights.elevated_warning:
        st.warning(insights.elevated_warning, icon="⚠️")

    # -------------------- Top KPI Cards --------------------
    c1, c2, c3, c4, c5 = st.columns(5)
    sys_delta_str = (
        f"{trend.recent_sys_delta:+.1f} mmHg recent" if trend.recent_sys_delta is not None else None
    )
    c1.metric(
        "Average BP",
        f"{stats['systolic']['mean']:.0f}/{stats['diastolic']['mean']:.0f} mmHg",
        delta=sys_delta_str,
        delta_color="inverse",
    )
    c2.metric(
        "Overall Trend",
        trend.direction,
        delta=f"{trend.systolic_slope_per_week:+.1f} mmHg/wk",
        delta_color="inverse",
    )
    c3.metric(
        "Average Pulse",
        f"{stats['pulse']['mean']:.0f} bpm",
        delta=f"Range {stats['pulse']['min']}-{stats['pulse']['max']}",
        delta_color="off",
    )
    c4.metric(
        "Systolic Variability",
        f"SD {stats['systolic']['std']:.1f}",
        delta=f"MAP {stats['mean_map']:.0f} mmHg",
        delta_color="off",
    )
    anomaly_count = int(enriched["is_anomaly"].sum())
    c5.metric(
        "Unusual Readings",
        f"{anomaly_count} of {stats['count']}",
        delta=f"{100.0 * anomaly_count / stats['count']:.1f}% flagged",
        delta_color="off",
    )

    # -------------------- Plain-English AI Summary --------------------
    with st.container(border=True):
        st.subheader("Plain-English Summary & Insights")
        st.markdown(f"**{insights.summary_headline}**")
        for bullet in insights.bullets:
            st.markdown(f"- {bullet}")

    # -------------------- Dashboard Tabs --------------------
    tab_trends, tab_ai, tab_forecast, tab_data = st.tabs(
        [
            "Trend Charts & Stats",
            "AHA Classification & Anomalies",
            "7-Day Forecast & Model Info",
            "Readings Log & Reports",
        ]
    )

    with tab_trends:
        st.plotly_chart(_render_bp_trend_chart(enriched, ma_window), width="stretch")
        st.plotly_chart(_render_pulse_chart(enriched, ma_window), width="stretch")

        st.subheader("Summary Statistics & Morning vs. Evening Comparison")
        col_stats, col_tod = st.columns([1.3, 1.0])

        with col_stats:
            stats_table = pd.DataFrame(
                [
                    {
                        "Metric": "Systolic (mmHg)",
                        "Mean": stats["systolic"]["mean"],
                        "Median": stats["systolic"]["median"],
                        "Min": stats["systolic"]["min"],
                        "Max": stats["systolic"]["max"],
                        "Std Dev": stats["systolic"]["std"],
                        "CV (%)": stats["systolic"]["cv_pct"],
                    },
                    {
                        "Metric": "Diastolic (mmHg)",
                        "Mean": stats["diastolic"]["mean"],
                        "Median": stats["diastolic"]["median"],
                        "Min": stats["diastolic"]["min"],
                        "Max": stats["diastolic"]["max"],
                        "Std Dev": stats["diastolic"]["std"],
                        "CV (%)": stats["diastolic"]["cv_pct"],
                    },
                    {
                        "Metric": "Pulse (bpm)",
                        "Mean": stats["pulse"]["mean"],
                        "Median": stats["pulse"]["median"],
                        "Min": stats["pulse"]["min"],
                        "Max": stats["pulse"]["max"],
                        "Std Dev": stats["pulse"]["std"],
                        "CV (%)": stats["pulse"]["cv_pct"],
                    },
                ]
            )
            st.dataframe(stats_table, width="stretch", hide_index=True)

        with col_tod:
            tod_summary = (
                enriched.groupby("time_of_day", as_index=False)
                .agg(
                    Readings=("systolic", "count"),
                    Avg_Systolic=("systolic", "mean"),
                    Avg_Diastolic=("diastolic", "mean"),
                    Avg_Pulse=("pulse", "mean"),
                )
                .round(1)
            )
            st.dataframe(tod_summary, width="stretch", hide_index=True)
            st.caption(
                f"Mean Pulse Pressure: **{stats['mean_pulse_pressure']:.1f} mmHg** | "
                f"Mean Arterial Pressure (MAP): **{stats['mean_map']:.1f} mmHg**"
            )

    with tab_ai:
        col_cat, col_ref = st.columns([1.4, 1.0])
        with col_cat:
            st.subheader("AHA/ACC Category Distribution")
            counts = enriched["bp_category"].value_counts()
            cat_df = pd.DataFrame(
                {
                    "Category": list(AHA_CATEGORIES),
                    "Count": [int(counts.get(cat, 0)) for cat in AHA_CATEGORIES],
                }
            )
            cat_df["Percentage"] = (cat_df["Count"] / len(enriched) * 100.0).round(1)

            bar_fig = go.Figure(
                go.Bar(
                    x=cat_df["Category"],
                    y=cat_df["Count"],
                    marker_color=[CATEGORY_COLORS[c] for c in cat_df["Category"]],
                    text=[f"{cnt} ({pct}%)" for cnt, pct in zip(cat_df["Count"], cat_df["Percentage"])],
                    textposition="outside",
                )
            )
            bar_fig.update_layout(
                yaxis_title="Number of Readings",
                height=340,
                margin=dict(l=20, r=20, t=25, b=20),
            )
            st.plotly_chart(bar_fig, width="stretch")

        with col_ref:
            st.subheader("2017 AHA/ACC Reference Table")
            ref_df = pd.DataFrame(
                [
                    ("Normal", "< 120", "and", "< 80"),
                    ("Elevated", "120 - 129", "and", "< 80"),
                    ("Hypertension Stage 1", "130 - 139", "or", "80 - 89"),
                    ("Hypertension Stage 2", ">= 140", "or", ">= 90"),
                    ("Hypertensive Crisis", "> 180", "and/or", "> 120"),
                ],
                columns=["Category", "Systolic (mmHg)", "Rule", "Diastolic (mmHg)"],
            )
            st.dataframe(ref_df, width="stretch", hide_index=True)

        st.subheader("Detected Anomalies (Isolation Forest + Z-Score)")
        anom_df = enriched[enriched["is_anomaly"]].sort_values("timestamp", ascending=False)
        if anom_df.empty:
            st.success("No unusual readings were flagged under the current sensitivity settings.")
        else:
            display_anom = anom_df[
                [
                    "timestamp",
                    "systolic",
                    "diastolic",
                    "pulse",
                    "time_of_day",
                    "bp_category",
                    "anomaly_reason",
                    "notes",
                ]
            ].copy()
            display_anom["timestamp"] = display_anom["timestamp"].dt.strftime("%Y-%m-%d %H:%M")
            st.dataframe(display_anom, width="stretch", hide_index=True)

    with tab_forecast:
        st.subheader("7-Day Blood Pressure Forecast")
        if forecast is None:
            st.info(
                "At least **3 separate days** of readings are needed to train the 7-day forecasting model."
            )
        else:
            st.plotly_chart(_render_forecast_chart(enriched, forecast.forecast_df), width="stretch")
            st.caption(forecast.model_note)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Systolic MAE (fit)", f"{forecast.sys_mae} mmHg")
            m2.metric("Systolic RMSE (fit)", f"{forecast.sys_rmse} mmHg")
            m3.metric("Diastolic MAE (fit)", f"{forecast.dia_mae} mmHg")
            m4.metric("Diastolic RMSE (fit)", f"{forecast.dia_rmse} mmHg")

            pretty_forecast = forecast.forecast_df.copy()
            pretty_forecast["date"] = pd.to_datetime(pretty_forecast["date"]).dt.strftime("%Y-%m-%d (%a)")
            pretty_forecast = pretty_forecast.rename(
                columns={
                    "date": "Date",
                    "pred_systolic": "Pred Systolic",
                    "sys_lower": "Sys Low (90%)",
                    "sys_upper": "Sys High (90%)",
                    "pred_diastolic": "Pred Diastolic",
                    "dia_lower": "Dia Low (90%)",
                    "dia_upper": "Dia High (90%)",
                    "pred_pulse": "Pred Pulse",
                }
            )
            st.dataframe(pretty_forecast, width="stretch", hide_index=True)

        with st.expander("How the AI/ML Models Work (Viva Explanation)"):
            st.markdown(
                """
                - **AHA/ACC Classification (Rule-Based):** Uses standard 2017 ACC/AHA blood pressure thresholds. Rules are deterministic and clinically transparent rather than a black-box classifier.
                - **Anomaly Detection (Isolation Forest + Z-Score):**
                  - *Isolation Forest* evaluates `[systolic, diastolic, pulse, pulse_pressure]` together to catch unusual multi-vital combinations (e.g., high systolic paired with high pulse or unusually wide pulse pressure).
                  - *Z-Score* measures how far each single reading deviates from your personal mean, generating plain-English explanations (e.g., `Systolic z=+2.6`).
                - **7-Day Forecast (Ridge Regression):** Uses L2-regularized linear regression on daily averages with elapsed days plus cyclic day-of-week (`sin`/`cos`) features. Compared to ARIMA or Prophet, Ridge Regression stays stable, fast, and explainable on small or irregularly spaced personal logs (14-90 days).
                """
            )

    with tab_data:
        st.subheader("Download Reports")
        dl_col1, dl_col2 = st.columns(2)

        csv_bytes = export_readings_csv(enriched)
        dl_col1.download_button(
            label="Download Analyzed Data (CSV)",
            data=csv_bytes,
            file_name="bp_trend_analysis.csv",
            mime="text/csv",
            width="stretch",
        )

        pdf_bytes = export_analysis_pdf(enriched, stats, trend, insights, forecast)
        dl_col2.download_button(
            label="Download Full Summary Report (PDF)",
            data=pdf_bytes,
            file_name="bp_trend_report.pdf",
            mime="application/pdf",
            width="stretch",
        )

        st.subheader("All Logged Readings")
        log_view = enriched[
            [
                "timestamp",
                "systolic",
                "diastolic",
                "pulse",
                "pulse_pressure",
                "time_of_day",
                "bp_category",
                "is_anomaly",
                "anomaly_reason",
                "notes",
            ]
        ].sort_values("timestamp", ascending=False)
        st.dataframe(log_view, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
