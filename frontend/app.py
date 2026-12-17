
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
