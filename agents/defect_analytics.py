
import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from backend.database import DB_PATH, get_all_bugs
from rag.embedder import generate_embeddings
from rag.vector_store import VectorStore

BASE_DIR = Path(__file__).resolve().parent.parent
VECTOR_DIR = BASE_DIR / "database" / "vector_store"


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def init_milestone4_db():
    """Create M4 tables without changing the existing bugs table."""
    with _connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS bug_analysis (
                bug_id INTEGER PRIMARY KEY,
                triage_json TEXT,
                log_json TEXT,
                root_cause_json TEXT,
                duplicate_json TEXT,
                remediation_json TEXT,
                severity TEXT,
                priority TEXT,
                component TEXT,
                exception_type TEXT,
                root_cause_summary TEXT,
                duplicate_status TEXT,
                analyzed_at TEXT NOT NULL,
                FOREIGN KEY (bug_id) REFERENCES bugs(bug_id)
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS approved_resolutions (
                approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
                bug_id INTEGER NOT NULL UNIQUE,
                fingerprint TEXT NOT NULL UNIQUE,
                component TEXT NOT NULL,
                severity TEXT NOT NULL,
                root_cause TEXT NOT NULL,
                resolution TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'user-approved',
                approved_at TEXT NOT NULL,
                FOREIGN KEY (bug_id) REFERENCES bugs(bug_id)
            )
        """)
        con.commit()


def _json(value):
    return json.dumps(
        value if value is not None else {},
        ensure_ascii=False,
        default=str
    )


def _root_cause_summary(root_result):
    hypotheses = (root_result or {}).get("hypotheses") or []

    if not hypotheses:
        return "Not identified"

    first = hypotheses[0] or {}

    return str(
        first.get("hypothesis")
        or first.get("reasoning")
        or "Not identified"
    )


def save_analysis(
    bug_id,
    triage,
    log_result,
    root_cause,
    duplicate,
    remediation
):
    """Save agent outputs for analytics."""

    triage = triage or {}
    log_result = log_result or {}
    root_cause = root_cause or {}
    duplicate = duplicate or {}
    remediation = remediation or {}

    with _connect() as con:

        con.execute("""
            INSERT INTO bug_analysis (
                bug_id,
                triage_json,
                log_json,
                root_cause_json,
                duplicate_json,
                remediation_json,
                severity,
                priority,
                component,
                exception_type,
                root_cause_summary,
                duplicate_status,
                analyzed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(bug_id) DO UPDATE SET
                triage_json=excluded.triage_json,
                log_json=excluded.log_json,
                root_cause_json=excluded.root_cause_json,
                duplicate_json=excluded.duplicate_json,
                remediation_json=excluded.remediation_json,
                severity=excluded.severity,
                priority=excluded.priority,
                component=excluded.component,
                exception_type=excluded.exception_type,
                root_cause_summary=excluded.root_cause_summary,
                duplicate_status=excluded.duplicate_status,
                analyzed_at=excluded.analyzed_at
        """, (
            int(bug_id),
            _json(triage),
            _json(log_result),
            _json(root_cause),
            _json(duplicate),
            _json(remediation),
            triage.get("severity", "Unknown"),
            triage.get("priority", "Unknown"),
            triage.get("component", "Unknown"),
            log_result.get("exception_type", "Not detected"),
            _root_cause_summary(root_cause),
            duplicate.get("status", "Not assessed"),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        con.commit()


def get_analytics_rows():
    """Get submitted bugs and their saved analysis."""

    with _connect() as con:

        con.row_factory = sqlite3.Row

        rows = con.execute("""
            SELECT
                b.bug_id,
                b.title,
                b.description,
                b.file_name,
                b.created_at,
                a.severity,
                a.priority,
                a.component,
                a.exception_type,
                a.root_cause_summary,
                a.duplicate_status,
                a.analyzed_at,
                r.root_cause AS approved_root_cause,
                r.resolution,
                r.approved_at

            FROM bugs b

            LEFT JOIN bug_analysis a
                ON b.bug_id = a.bug_id

            LEFT JOIN approved_resolutions r
                ON b.bug_id = r.bug_id

            ORDER BY b.bug_id DESC
        """).fetchall()

    return [dict(row) for row in rows]


def approve_and_index_resolution(
    bug_id,
    root_cause,
    resolution,
    confirmed
):
    """
    Add only manually verified fixes to the FAISS knowledge base.
    """

    root_cause = (root_cause or "").strip()
    resolution = (resolution or "").strip()

    if not confirmed:
        return False, "Please confirm that the fix has been verified."

    if not root_cause or not resolution:
        return False, "Root cause and confirmed resolution are required."

    bugs = {
        int(row[0]): row
        for row in get_all_bugs()
    }

    bug_id = int(bug_id)

    if bug_id not in bugs:
        return False, "Selected bug report was not found."

    _, title, description, _, _ = bugs[bug_id]

    text_to_embed = (
        f"Bug title: {title}\n"
        f"Bug description: {description}\n"
        f"Confirmed root cause: {root_cause}\n"
        f"Verified resolution: {resolution}"
    )

    fingerprint = hashlib.sha256(
        (
            str(title).strip().lower() + "|"
            + str(description).strip().lower() + "|"
            + root_cause.lower() + "|"
            + resolution.lower()
        ).encode("utf-8")
    ).hexdigest()

    with _connect() as con:

        existing = con.execute("""
            SELECT bug_id
            FROM approved_resolutions
            WHERE bug_id=? OR fingerprint=?
        """, (bug_id, fingerprint)).fetchone()

        if existing:
            return False, (
                "This bug or an identical approved resolution "
                "is already in the knowledge base."
            )

        analysis = con.execute("""
            SELECT severity, component
            FROM bug_analysis
            WHERE bug_id=?
        """, (bug_id,)).fetchone()

    severity = (
        analysis[0] if analysis and analysis[0]
        else "Unknown"
    )

    component = (
        analysis[1] if analysis and analysis[1]
        else "Unknown"
    )

    try:
        VECTOR_DIR.mkdir(parents=True, exist_ok=True)

        index_path = VECTOR_DIR / "bugs.index"
        metadata_path = VECTOR_DIR / "metadata.pkl"

        store = VectorStore()

        if index_path.exists() and metadata_path.exists():
            store.load(VECTOR_DIR)

        embedding = generate_embeddings([text_to_embed])

        metadata = [{
            "title": title,
            "text": text_to_embed,
            "description": description,
            "source": "approved-submitted-bug",
            "product": "User-submitted",
            "component": component,
            "severity": severity,
            "priority": "Verified",
            "status": "Resolved",
            "bug_id": bug_id,
            "root_cause": root_cause,
            "resolution": resolution,
            "approved_at": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        }]

        store.add(embedding, metadata)
        store.save(VECTOR_DIR)

    except Exception as exc:
        return False, f"FAISS update failed: {exc}"

    with _connect() as con:

        con.execute("""
            INSERT INTO approved_resolutions (
                bug_id,
                fingerprint,
                component,
                severity,
                root_cause,
                resolution,
                source,
                approved_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'user-approved', ?)
        """, (
            bug_id,
            fingerprint,
            component,
            severity,
            root_cause,
            resolution,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        con.commit()

    return True, (
        "Verified resolution approved and added "
        "to the FAISS knowledge base."
    )


def get_knowledge_base_stats():

    with _connect() as con:

        submitted = con.execute(
            "SELECT COUNT(*) FROM bugs"
        ).fetchone()[0]

        approved = con.execute(
            "SELECT COUNT(*) FROM approved_resolutions"
        ).fetchone()[0]

    index_path = VECTOR_DIR / "bugs.index"

    if index_path.exists():

        try:
            store = VectorStore()
            store.load(VECTOR_DIR)

            faiss_total = (
                int(store.index.ntotal)
                if store.index is not None
                else 0
            )

        except Exception:
            faiss_total = "Could not read index"

    else:
        faiss_total = 0

    return {
        "submitted_bugs": int(submitted),
        "approved_resolutions": int(approved),
        "faiss_vectors": faiss_total
    }
