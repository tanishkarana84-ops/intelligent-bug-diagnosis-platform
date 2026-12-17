import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
from agents.defect_analytics import (
    init_milestone4_db,
    save_analysis,
    get_analytics_rows,
    approve_and_index_resolution,
    get_knowledge_base_stats
)
import pandas as pd
from agents.root_cause_agent import analyze_root_cause
from agents.duplicate_detection_agent import detect_duplicates
from agents.remediation_agent import generate_remediation
import streamlit as st
import io
from pathlib import Path
from pypdf import PdfReader

from backend.database import init_db, save_bug, get_all_bugs
from rag.embedder import generate_embeddings
from rag.vector_store import VectorStore
from agents.orchestrator import orchestrate_bug


# Initialize database
init_db()
init_milestone4_db()


# Page configuration
st.set_page_config(
    page_title="Intelligent Bug Diagnosis",
    page_icon="🐞",
    layout="wide"
)


# Load FAISS knowledge base only once
@st.cache_resource
def load_vector_database():

    vector_dir = (
        Path(__file__).resolve().parent.parent
        / "database"
        / "vector_store"
    )

    store = VectorStore()
    store.load(vector_dir)

    return store


# Application title
st.title("🐞 Intelligent Bug Diagnosis Platform")

st.write(
    "Submit software bugs and error logs "
    "for intelligent diagnosis and fix recommendations."
)

st.divider()


# ---------------------------------------
# BUG SUBMISSION MODULE
# ---------------------------------------

st.header("Submit a Bug Report")

bug_title = st.text_input(
    "Bug Title",
    placeholder="Example: TypeError in login module"
)

bug_description = st.text_area(
    "Describe the bug or paste the error log",
    placeholder="Paste your bug description or stack trace here...",
    height=200
)

uploaded_file = st.file_uploader(
    "Upload Bug Report",
    type=["txt", "log", "pdf"]
)


# ---------------------------------------
# EXTRACT FILE CONTENT
# ---------------------------------------

def extract_file_content(file):

    if file is None:
        return ""

    file_bytes = file.read()

    if file.name.lower().endswith(".pdf"):

        reader = PdfReader(io.BytesIO(file_bytes))

        content = ""

        for page in reader.pages:
            content += page.extract_text() or ""

        return content

    return file_bytes.decode("utf-8", errors="replace")


# ---------------------------------------
# RETRIEVE SIMILAR HISTORICAL BUGS
# ---------------------------------------

def retrieve_similar_bugs(title, description):

    query = title + " " + description

    query_embedding = generate_embeddings([query])

    store = load_vector_database()

    results = store.search(
        query_embedding,
        k=5
    )

    return results


# ---------------------------------------
# SUBMIT BUG REPORT
# ---------------------------------------

if st.button("Submit Bug Report", type="primary"):

    uploaded_content = extract_file_content(uploaded_file)

    final_description = bug_description.strip()

    if not final_description:
        final_description = uploaded_content.strip()

    if not final_description:

        st.error(
            "Please enter a bug description or upload a file."
        )

    else:

        title = bug_title.strip() or "Untitled Bug"

        file_name = (
            uploaded_file.name if uploaded_file else None
        )

        # ---------------------------------------
        # SAVE BUG IN SQLITE
        # ---------------------------------------

        bug_id = save_bug(
            title,
            final_description,
            file_name
        )

        st.success("Bug report saved successfully!")

        st.write("**Bug ID:**", bug_id)
        st.write("**Bug Title:**", title)

        st.text_area(
            "Submitted Bug Content",
            value=final_description,
            height=200,
            disabled=True
        )

        # ---------------------------------------
        # MULTI-AGENT ORCHESTRATION
        # ---------------------------------------

        st.divider()

        st.header("Multi-Agent Bug Analysis")

        with st.spinner(
            "Running Triage and Log Analysis Agents..."
        ):

            agent_results = orchestrate_bug(
                title,
                final_description,
                uploaded_content
            )
            # ---------------------------------------
            # MILESTONE 3 AGENT EXECUTION
            # ---------------------------------------

            triage_result = agent_results.get("triage") or {}
            log_result = agent_results.get("log_analysis") or {}

            # Root Cause Agent
            root_cause_result = analyze_root_cause(
                title,
                final_description,
                triage_result,
                log_result
            )

            # Duplicate Detection Agent
            duplicate_result = detect_duplicates(
                title,
                final_description
            )

            # Remediation Agent
            remediation_result = generate_remediation(
                title,
                final_description,
                triage_result,
                log_result,
                root_cause_result,
                duplicate_result
            )

        # ---------------------------------------
        # TRIAGE AGENT RESULTS
        # ---------------------------------------

        st.subheader("1. Bug Triage Analysis")

        if agent_results["triage"]:

            triage = agent_results["triage"]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Severity",
                triage["severity"]
            )

            col2.metric(
                "Priority",
                triage["priority"]
            )

            col3.metric(
                "Component",
                triage["component"]
            )

            st.write(
                "**Confidence Score:**",
                f'{triage["confidence"] * 100:.0f}%'
            )

            st.write("**Reasoning:**")
            st.write(triage["reasoning"])

        else:

            st.warning(
                "Triage Agent could not complete analysis."
            )

        # ---------------------------------------
        # LOG ANALYSIS AGENT RESULTS
        # ---------------------------------------

        st.subheader("2. Log Analysis")

        if agent_results["log_analysis"]:

            log_result = agent_results["log_analysis"]

            st.write(
                "**Exception Type:**",
                log_result["exception_type"]
            )

            st.write(
                "**Error Message:**",
                log_result["error_message"]
            )

            st.write("**Failure Point:**")

            st.json(log_result["failure_point"])

            st.write("**Code Path:**")

            st.json(log_result["code_path"])

            st.write(
                "**Confidence Score:**",
                f'{log_result["confidence"] * 100:.0f}%'
            )

            st.write(
                "**Analysis Status:**",
                log_result["status"]
            )

        else:

            st.warning(
                "Log Analysis Agent could not complete analysis."
            )
        # ---------------------------------------
        # ROOT CAUSE FINDINGS
        # ---------------------------------------

        st.divider()
        st.header("3. Root Cause Analysis")

        st.write("**Status:**", root_cause_result.get("status"))

        st.write(
            "**Confidence Score:**",
            f'{root_cause_result.get("confidence", 0) * 100:.0f}%'
        )

        for i, hypothesis in enumerate(
            root_cause_result.get("hypotheses", []),
            start=1
        ):
            with st.expander(f"Root Cause Hypothesis {i}"):

                st.write(hypothesis.get("hypothesis"))
                st.write("**Supporting historical bug:**",
                        hypothesis.get("supporting_bug"))
                st.write("**Reasoning:**",
                        hypothesis.get("reasoning"))

        st.write("**Retrieved Historical Evidence:**")

        for i, evidence in enumerate(
            root_cause_result.get("evidence", []),
            start=1
        ):
            with st.expander(f"Historical Evidence {i}"):

                st.write("**Title:**", evidence.get("historical_title"))
                st.write("**Description:**", evidence.get("description"))
                st.write("**Component:**", evidence.get("component"))
                st.write("**Severity:**", evidence.get("severity"))
                st.write("**Historical Resolution:**",
                        evidence.get("resolution"))


        # ---------------------------------------
        # DUPLICATE DETECTION FINDINGS
        # ---------------------------------------

        st.divider()
        st.header("4. Duplicate Detection")

        st.write(
            "**Duplicate Status:**",
            duplicate_result.get("status")
        )

        st.write(
            "**Best Similarity Score:**",
            duplicate_result.get("best_similarity")
        )

        st.caption(duplicate_result.get("message", ""))

        matches = duplicate_result.get("matches", [])

        if matches:

            for i, match in enumerate(matches, start=1):

                with st.expander(
                    f'Match {i}: {match.get("title", "Unknown")}'
                ):

                    st.write("**Source:**", match.get("source"))
                    st.write("**Bug ID:**", match.get("bug_id"))
                    st.write("**Description:**", match.get("description"))
                    st.write("**Component:**", match.get("component"))
                    st.write("**Severity:**", match.get("severity"))

                    st.write(
                        "**Similarity Score:**",
                        match.get("similarity_score")
                    )

                    st.write(
                        "**Historical Resolution:**",
                        match.get("resolution")
                    )

                    st.write(
                        "**Why this match was retrieved:**",
                        match.get("explanation")
                    )

        else:

            st.info("No matching bug reports were retrieved.")


        # ---------------------------------------
        # REMEDIATION FINDINGS
        # ---------------------------------------

        st.divider()
        st.header("5. Recommended Fixes")

        st.write("**Status:**", remediation_result.get("status"))

        recommendations = remediation_result.get(
            "recommendations", []
        )

        for i, recommendation in enumerate(
            recommendations,
            start=1
        ):

            with st.expander(f"Recommended Fix {i}", expanded=True):

                st.write("**Recommendation:**",
                        recommendation.get("fix"))

                st.write("**Supporting Basis:**",
                        recommendation.get("basis"))

                st.write(
                    "**Confidence Score:**",
                    f'{recommendation.get("confidence", 0) * 100:.0f}%'
                )

                st.write("**Implementation Steps:**")

                for step in recommendation.get("steps", []):
                    st.write("- " + step)


        # ---------------------------------------
        # COMPLETE STRUCTURED REPORT
        # ---------------------------------------

        st.divider()
        st.header("Complete Bug Diagnosis Report")

        complete_report = {
            "bug_id": bug_id,
            "title": title,
            "triage": triage_result,
            "log_analysis": log_result,
            "root_cause": root_cause_result,
            "duplicate_detection": duplicate_result,
            "remediation": remediation_result
        }

        st.json(complete_report)
        # Save analysis results for Milestone 4 analytics
        try:
            save_analysis(
                bug_id,
                triage_result,
                log_result,
                root_cause_result,
                duplicate_result,
                remediation_result
            )

            st.success("Analysis saved for defect analytics.")

        except Exception as e:
            st.warning(f"Could not save analysis: {e}")
        # ---------------------------------------
        # COMMON BUG CONTEXT
        # ---------------------------------------

        st.subheader("3. Combined Bug Context")

        st.json(agent_results["bug_context"])

        st.write(
            "**Orchestration Status:**",
            agent_results["status"]
        )

        if agent_results["errors"]:

            st.warning(
                "Some agents encountered errors:"
            )

            for error in agent_results["errors"]:
                st.write(error)

        # ---------------------------------------
        # SIMILAR HISTORICAL BUG RETRIEVAL
        # ---------------------------------------

        st.divider()

        st.header("Similar Historical Bug Reports")

        try:

            with st.spinner(
                "Searching historical bug reports..."
            ):

                results = retrieve_similar_bugs(
                    title,
                    final_description
                )

            if results:

                st.success(
                    f"Found {len(results)} similar historical bug reports!"
                )

                for i, result in enumerate(
                    results,
                    start=1
                ):

                    with st.expander(
                        f"Match {i}: {result.get('title', 'Untitled')}"
                    ):

                        st.write(
                            "**Source:**",
                            result.get("source", "Unknown")
                        )

                        st.write(
                            "**Product:**",
                            result.get("product", "")
                        )

                        st.write(
                            "**Component:**",
                            result.get("component", "")
                        )

                        st.write(
                            "**Severity:**",
                            result.get("severity", "")
                        )

                        st.write(
                            "**Priority:**",
                            result.get("priority", "")
                        )

                        st.write(
                            "**Status:**",
                            result.get("status", "")
                        )

                        st.write(
                            "**Historical Bug Description:**"
                        )

                        st.write(
                            result.get("text", "")
                        )

                        st.write(
                            "**FAISS Distance:**",
                            round(
                                result.get("distance", 0),
                                4
                            )
                        )

            else:

                st.warning(
                    "No similar historical bugs were found."
                )

        except Exception as e:

            st.error(
                f"Historical bug search failed: {e}"
            )

        st.info(
            "Bug report and agent analysis completed."
        )


# ---------------------------------------
# PREVIOUSLY SUBMITTED BUGS
# ---------------------------------------

st.divider()

st.header("Previously Submitted Bugs")

saved_bugs = get_all_bugs()

if saved_bugs:

    st.write(
        "Total saved bug reports:",
        len(saved_bugs)
    )

    for bug in saved_bugs:

        bug_id, title, description, file_name, created_at = bug

        with st.expander(
            f"Bug #{bug_id}: {title}"
        ):

            st.write("**Description:**")

            st.text(description)

            st.write(
                "**Uploaded file:**",
                file_name or "No file uploaded"
            )

            st.write(
                "**Submitted at:**",
                created_at
            )

else:

    st.info(
        "No bug reports have been saved yet."
    )

# =======================================
# MILESTONE 4: DEFECT PATTERN ANALYTICS
# =======================================

st.divider()
st.header("6. Defect Pattern Analytics")

analytics_rows = get_analytics_rows()

if analytics_rows:

    analytics_df = pd.DataFrame(analytics_rows)

    analytics_df["created_at"] = pd.to_datetime(
        analytics_df["created_at"],
        errors="coerce"
    )

    st.caption(
        "Analytics are based on submitted bug reports stored in SQLite."
    )

    # Filters
    f1, f2, f3, f4 = st.columns(4)

    component_options = ["All"] + sorted(
        str(x) for x in analytics_df["component"].dropna().unique()
        if str(x).strip() and str(x) != "Unknown"
    )

    severity_options = ["All"] + sorted(
        str(x) for x in analytics_df["severity"].dropna().unique()
        if str(x).strip() and str(x) != "Unknown"
    )

    priority_options = ["All"] + sorted(
        str(x) for x in analytics_df["priority"].dropna().unique()
        if str(x).strip() and str(x) != "Unknown"
    )

    exception_options = ["All"] + sorted(
        str(x) for x in analytics_df["exception_type"].dropna().unique()
        if str(x).strip()
        and str(x) not in ("Unknown", "Not detected")
    )

    selected_component = f1.selectbox(
        "Filter by component",
        component_options
    )

    selected_severity = f2.selectbox(
        "Filter by severity",
        severity_options
    )

    selected_priority = f3.selectbox(
        "Filter by priority",
        priority_options
    )

    selected_exception = f4.selectbox(
        "Filter by exception",
        exception_options
    )

    # Date filter
    date_col1, date_col2 = st.columns(2)

    valid_dates = analytics_df["created_at"].dropna()

    if not valid_dates.empty:

        min_date = valid_dates.min().date()
        max_date = valid_dates.max().date()

        start_date = date_col1.date_input(
            "From date",
            value=min_date
        )

        end_date = date_col2.date_input(
            "To date",
            value=max_date
        )

    else:
        start_date = None
        end_date = None

    # Apply filters
    filtered = analytics_df.copy()

    if selected_component != "All":
        filtered = filtered[
            filtered["component"] == selected_component
        ]

    if selected_severity != "All":
        filtered = filtered[
            filtered["severity"] == selected_severity
        ]

    if selected_priority != "All":
        filtered = filtered[
            filtered["priority"] == selected_priority
        ]

    if selected_exception != "All":
        filtered = filtered[
            filtered["exception_type"] == selected_exception
        ]

    if start_date and end_date:

        if start_date > end_date:
            st.warning("Start date cannot be after end date.")
            filtered = filtered.iloc[0:0]

        else:
            filtered = filtered[
                filtered["created_at"].dt.date.between(
                    start_date,
                    end_date
                )
            ]

    # Summary metrics
    m1, m2, m3 = st.columns(3)

    m1.metric(
        "Submitted bugs",
        len(filtered)
    )

    m2.metric(
        "Analyzed reports",
        int(filtered["analyzed_at"].notna().sum())
    )

    m3.metric(
        "Approved fixes",
        int(filtered["resolution"].notna().sum())
    )

    # Severity chart
    chart1, chart2 = st.columns(2)

    with chart1:

        st.subheader("Bug frequency by severity")

        severity_counts = (
            filtered["severity"]
            .fillna("Not analyzed")
            .value_counts()
        )

        if not severity_counts.empty:
            st.bar_chart(severity_counts)

    # Component chart
    with chart2:

        st.subheader("Component distribution")

        component_counts = (
            filtered["component"]
            .fillna("Not analyzed")
            .value_counts()
        )

        if not component_counts.empty:
            st.bar_chart(component_counts)

    # Priority and exception charts
    chart3, chart4 = st.columns(2)

    with chart3:

        st.subheader("Priority distribution")

        priority_counts = (
            filtered["priority"]
            .fillna("Not analyzed")
            .value_counts()
        )

        if not priority_counts.empty:
            st.bar_chart(priority_counts)

    with chart4:

        st.subheader("Common exception types")

        exception_counts = (
            filtered["exception_type"]
            .fillna("Not detected")
            .value_counts()
        )

        if not exception_counts.empty:
            st.bar_chart(exception_counts)

    # Root cause chart
    st.subheader("Common root-cause hypotheses")

    root_counts = (
        filtered["root_cause_summary"]
        .fillna("Not identified")
        .replace("", "Not identified")
        .value_counts()
        .head(10)
    )

    if not root_counts.empty:
        st.bar_chart(root_counts)

    # Time trend
    st.subheader("Bug submission trend")

    trend = filtered.dropna(
        subset=["created_at"]
    ).copy()

    if not trend.empty:

        trend["submission_date"] = (
            trend["created_at"].dt.date.astype(str)
        )

        daily = (
            trend.groupby("submission_date")
            .size()
            .rename("bugs")
        )

        st.line_chart(daily)

    # Data table
    st.subheader("Filtered defect records")

    visible_columns = [
        "bug_id",
        "title",
        "created_at",
        "severity",
        "priority",
        "component",
        "exception_type",
        "root_cause_summary",
        "duplicate_status",
        "resolution"
    ]

    st.dataframe(
        filtered[visible_columns],
        use_container_width=True
    )

else:

    st.info(
        "Submit and analyze bug reports to populate analytics."
    )


# =======================================
# MILESTONE 4: KNOWLEDGE BASE GROWTH
# =======================================

st.divider()
st.header("7. Knowledge Base Growth")

stats = get_knowledge_base_stats()

k1, k2, k3 = st.columns(3)

k1.metric(
    "Submitted bugs",
    stats["submitted_bugs"]
)

k2.metric(
    "Approved resolved bugs",
    stats["approved_resolutions"]
)

k3.metric(
    "FAISS vectors",
    stats["faiss_vectors"]
)

st.write(
    "Only manually verified fixes should be approved. "
    "AI-generated recommendations are not automatically confirmed fixes."
)

all_saved = get_all_bugs()

if all_saved:

    bug_options = {
        f"#{row[0]} — {row[1]}": row[0]
        for row in all_saved
    }

    with st.form("approve_resolution_form"):

        selected_bug_label = st.selectbox(
            "Select a bug with a verified fix",
            list(bug_options.keys())
        )

        confirmed_root_cause = st.text_area(
            "Confirmed root cause",
            placeholder="Enter the root cause established after debugging."
        )

        confirmed_resolution = st.text_area(
            "Verified resolution / fix",
            placeholder="Enter the fix that was implemented and tested."
        )

        verified_checkbox = st.checkbox(
            "I confirm that this resolution has been implemented and verified."
        )

        approve_clicked = st.form_submit_button(
            "Approve and add to knowledge base"
        )

    if approve_clicked:

        ok, message = approve_and_index_resolution(
            bug_options[selected_bug_label],
            confirmed_root_cause,
            confirmed_resolution,
            verified_checkbox
        )

        if ok:

            st.success(message)

            # Clear cached FAISS store so next search reloads it
            st.cache_resource.clear()

            st.rerun()

        else:

            st.error(message)

else:

    st.info(
        "Submit at least one bug report before approving a resolution."
    )

