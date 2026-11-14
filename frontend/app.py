
import streamlit as st
from pypdf import PdfReader
import io
from pathlib import Path

from backend.database import init_db, save_bug, get_all_bugs
from rag.embedder import generate_embeddings
from rag.vector_store import VectorStore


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


st.title("🐞 Intelligent Bug Diagnosis Platform")

st.write(
    "Submit software bugs and error logs "
    "for intelligent diagnosis and fix recommendations."
)

st.divider()


# Bug submission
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


# Extract uploaded file content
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


# Retrieve similar historical bugs
def retrieve_similar_bugs(title, description):

    query = title + " " + description

    query_embedding = generate_embeddings([query])

    store = load_vector_database()

    results = store.search(
        query_embedding,
        k=5
    )

    return results


# Submit bug
if st.button("Submit Bug Report", type="primary"):

    uploaded_content = extract_file_content(uploaded_file)

    final_description = bug_description.strip()

    if not final_description:
        final_description = uploaded_content.strip()

    if not final_description:

        st.error("Please enter a bug description or upload a file.")

    else:

        title = bug_title.strip() or "Untitled Bug"

        file_name = uploaded_file.name if uploaded_file else None

        # Save bug in SQLite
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

        # Search historical knowledge base
        st.divider()
        st.header("Similar Historical Bug Reports")

        try:

            with st.spinner("Searching historical bug reports..."):

                results = retrieve_similar_bugs(
                    title,
                    final_description
                )

            if results:

                st.success(
                    f"Found {len(results)} similar historical bug reports!"
                )

                for i, result in enumerate(results, start=1):

                    with st.expander(
                        f"Match {i}: {result.get('title', 'Untitled')}"
                    ):

                        st.write("**Source:**", result.get("source", "Unknown"))
                        st.write("**Product:**", result.get("product", ""))
                        st.write("**Component:**", result.get("component", ""))
                        st.write("**Severity:**", result.get("severity", ""))
                        st.write("**Priority:**", result.get("priority", ""))
                        st.write("**Status:**", result.get("status", ""))

                        st.write("**Historical Bug Description:**")
                        st.write(result.get("text", ""))

                        st.write(
                            "**FAISS Distance:**",
                            round(result.get("distance", 0), 4)
                        )

            else:

                st.warning("No similar historical bugs were found.")

        except Exception as e:

            st.error(f"Historical bug search failed: {e}")

        st.info("Bug report is stored in the database.")


# Display saved bug history
st.divider()

st.header("Previously Submitted Bugs")

saved_bugs = get_all_bugs()

if saved_bugs:

    st.write("Total saved bug reports:", len(saved_bugs))

    for bug in saved_bugs:

        bug_id, title, description, file_name, created_at = bug

        with st.expander(f"Bug #{bug_id}: {title}"):

            st.write("**Description:**")
            st.text(description)

            st.write("**Uploaded file:**", file_name or "No file uploaded")
            st.write("**Submitted at:**", created_at)

else:

    st.info("No bug reports have been saved yet.")
