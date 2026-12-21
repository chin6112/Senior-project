import os
import pandas as pd
import streamlit as st
from dq.service import ValidationService
from dq.store import connect, history
from dq.logging_config import configure_logging, get_logger, PerformanceLogger
from dq.monitoring import get_monitor
import time

# Initialize monitoring and logging
configure_logging(
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    log_file=os.getenv("LOG_FILE", "logs/app.log"),
    json_format=True,
)

monitor = get_monitor()
logger = get_logger("streamlit_app")
perf_logger = PerformanceLogger("streamlit_app")


RULE_LABELS = {
    "missing_id": "Missing order_id",
    "duplicate_id": "Duplicate order_id",
    "invalid_date": "Invalid order_date",
    "invalid_amount": "Missing, invalid, or negative amount",
}

MAX_DISPLAY_ROWS = 2000

STATUS_COLORS = {
    "PASS": "🟢",
    "WARN": "🟡",
    "FAIL": "🔴",
}


st.set_page_config(
    page_title="Order CSV Quality Monitor",
    page_icon=":bar_chart:",
    layout="wide"
)
st.title("Order CSV Quality Monitor")

tab1, tab2, tab3 = st.tabs(["Validate", "History", "Evaluation"])

with tab1:
    st.write("Upload any CSV. Order files (order_id, order_date, amount) use the fixed rules; other files are profiled and checked with rules inferred from their content.")

    uploaded_file = st.file_uploader("Upload CSV", type="csv")
    if uploaded_file is None:
        st.info("Choose a CSV file to begin.")
    else:
        start_time = time.time()
        service = ValidationService()
        
        try:
            monitor.add_breadcrumb(
                message="File validation started",
                category="file_upload",
                filename=uploaded_file.name,
                size_bytes=uploaded_file.size,
            )
            
            result = service.process_file(uploaded_file.getvalue(), uploaded_file.name)
            service.close()

            if not result["success"]:
                st.error(result["error"])
                duration_ms = (time.time() - start_time) * 1000
                perf_logger.log_file_processing(
                    filename=uploaded_file.name,
                    rows=0,
                    duration_ms=duration_ms,
                    status="failed",
                    error=result["error"],
                )
                logger.error(
                    f"File validation failed: {result['error']}",
                    filename=uploaded_file.name,
                )
            else:
                data = result["data"]
                status = data["status"]
                failures = data["failures"]
                
                duration_ms = (time.time() - start_time) * 1000
                perf_logger.log_file_processing(
                    filename=uploaded_file.name,
                    rows=data["rows_checked"],
                    duration_ms=duration_ms,
                    status="success",
                )
                logger.info(
                    f"File validation complete",
                    filename=uploaded_file.name,
                    rows=data["rows_checked"],
                    status=status,
                    duration_ms=round(duration_ms, 2),
                )

                st.subheader(f"{STATUS_COLORS.get(status, '❓')} Status: {status}")
                if data["dataset"] == "generic":
                    st.caption("Not an orders file: rules were inferred from the file's own columns.")
                    with st.expander("Column profile and inferred rules", expanded=True):
                        st.dataframe(data["profile"], hide_index=True, use_container_width=True)

                first, second, third = st.columns(3)
                first.metric("Rows checked", data["rows_checked"])
                second.metric("Rows with issues", data["rows_failed"])
                third.metric("Critical failures", data["critical_count"])

                if failures.empty:
                    st.success("All rows passed the checks.")
                else:
                    if status == "FAIL":
                        st.error("❌ File contains critical issues. Review and fix before processing.")
                    elif status == "WARN":
                        st.warning("⚠️ File has issues. Review the details below.")

                    st.subheader("Failures by rule")
                    rule_counts = failures.groupby("rule").size().sort_values(ascending=False)
                    st.bar_chart(rule_counts)

                    st.subheader("Rows to review")
                    display_failures = failures.copy()
                    display_failures["rule"] = display_failures["rule"].map(RULE_LABELS).fillna(display_failures["rule"])
                    st.dataframe(
                        display_failures.sort_values(["csv_row", "rule"]).head(MAX_DISPLAY_ROWS),
                        hide_index=True,
                        use_container_width=True
                    )
                    if len(display_failures) > MAX_DISPLAY_ROWS:
                        st.caption(f"Showing first {MAX_DISPLAY_ROWS:,} of {len(display_failures):,} failures; download the report for all.")

                    st.download_button(
                        "Download failure report",
                        data=failures.to_csv(index=False).encode("utf-8"),
                        file_name="order_quality_failures.csv",
                        mime="text/csv",
                    )

                st.caption("CSV row numbers count the header as row 1; quoted multiline records may shift physical line numbers.")
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            monitor.capture_exception(
                e,
                filename=uploaded_file.name,
                operation="file_validation",
            )
            perf_logger.log_file_processing(
                filename=uploaded_file.name,
                rows=0,
                duration_ms=duration_ms,
                status="error",
                error=str(e),
            )
            logger.error(
                f"Exception during file validation: {str(e)}",
                filename=uploaded_file.name,
                error_type=type(e).__name__,
            )
            st.error(f"An error occurred: {str(e)}")
            if service:
                service.close()

with tab2:
    st.subheader("Monitoring History")
    db = connect()
    hist = history(db)
    db.close()

    if hist.empty:
        st.info("No validation runs yet. Upload a CSV in the Validate tab to start tracking history.")
    else:
        st.write(f"Total runs: {len(hist)}")

        col1, col2 = st.columns(2)
        with col1:
            latest = hist.iloc[0]
            st.metric(
                "Latest pass rate",
                f"{latest['pass_rate']:.1%}",
                f"{int(latest['rows_failed'])} rows with issues"
            )
        with col2:
            avg_pass_rate = hist["pass_rate"].mean()
            st.metric("Average pass rate", f"{avg_pass_rate:.1%}")

        hist_display = hist.copy()
        hist_display["run_at"] = pd.to_datetime(hist_display["run_at"]).dt.strftime("%Y-%m-%d %H:%M:%S")
        hist_display["pass_rate"] = hist_display["pass_rate"].apply(lambda x: f"{x:.1%}")
        st.subheader("Run history")
        st.dataframe(hist_display, hide_index=True, use_container_width=True)

        st.subheader("Pass rate trend")
        hist_trend = hist.copy()
        hist_trend["run_at"] = pd.to_datetime(hist_trend["run_at"])
        hist_trend = hist_trend.sort_values("run_at")
        st.line_chart(
            hist_trend.set_index("run_at")[["pass_rate"]],
            use_container_width=True,
            height=400
        )

with tab3:
    st.subheader("Rule Evaluation Metrics")
    st.write("""
    These metrics measure how accurately our validation rules detect data quality issues
    against a labeled test dataset with 200 known orders.
    """)

    try:
        from evaluate import get_evaluation_summary
        summary = get_evaluation_summary()

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(
                "Macro Precision",
                f"{summary['macro_precision']:.1%}",
                help="Average % of detected issues that are actually issues"
            )
        with col2:
            st.metric(
                "Macro Recall",
                f"{summary['macro_recall']:.1%}",
                help="Average % of real issues that we successfully detect"
            )
        with col3:
            st.metric(
                "Macro F1-Score",
                f"{summary['macro_f1']:.1%}",
                help="Harmonic mean of precision and recall"
            )

        st.subheader("Per-Rule Breakdown")
        results_df = summary["results"][["expected", "detected", "tp", "fp", "fn", "precision", "recall", "f1"]]
        st.dataframe(results_df.round(3), use_container_width=True)

        st.subheader("Interpretation")
        if summary["macro_f1"] > 0.8:
            st.success("✅ Validation rules are highly accurate")
        elif summary["macro_f1"] > 0.6:
            st.warning("⚠️ Validation rules are reasonably accurate but have room for improvement")
        else:
            st.error("❌ Validation rules need refinement")

        st.write("""
        **Precision**: Of all issues we flag, how many are real?
        - High precision = few false alarms
        - Low precision = we're catching noise

        **Recall**: Of all real issues, how many do we catch?
        - High recall = we find most problems
        - Low recall = we miss some problems

        **F1-Score**: Balance between precision and recall
        """)

    except ImportError:
        st.error("Evaluation module not available. Please ensure evaluate.py is in the project root.")
