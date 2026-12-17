
from pathlib import Path

from rag.embedder import generate_embeddings
from rag.vector_store import VectorStore


def analyze_root_cause(title, description, triage_result, log_result, top_k=5):

    try:
        query = f"""
        Title: {title}
        Description: {description}
        Severity: {triage_result.get('severity', 'Unknown')}
        Component: {triage_result.get('component', 'Unknown')}
        Exception: {log_result.get('exception_type', 'Unknown')}
        Error: {log_result.get('error_message', 'Unknown')}
        Failure point: {log_result.get('failure_point', {})}
        Code path: {log_result.get('code_path', [])}
        """

        vector_dir = (
            Path(__file__).resolve().parent.parent
            / "database" / "vector_store"
        )

        store = VectorStore()
        store.load(vector_dir)

        query_embedding = generate_embeddings([query])
        matches = store.search(query_embedding, k=top_k)

        if not matches:
            return {
                "status": "Insufficient Evidence",
                "hypotheses": [],
                "confidence": 0.0,
                "evidence": []
            }

        evidence = []
        hypotheses = []

        for bug in matches:
            bug_title = bug.get("title", "Untitled historical bug")
            bug_text = bug.get("text", "")
            component = bug.get("component", "Unknown")

            resolution = (
                bug.get("resolution")
                or bug.get("fix")
                or bug.get("resolution_summary")
                or "No historical resolution available"
            )

            evidence.append({
                "historical_title": bug_title,
                "description": bug_text,
                "component": component,
                "severity": bug.get("severity", "Unknown"),
                "distance": bug.get("distance"),
                "resolution": resolution
            })

            # Build a hypothesis using the actual submitted error context.
            error = log_result.get("error_message", "")
            exception = log_result.get("exception_type", "")

            if exception and exception != "Unknown":
                hypothesis = (
                    f"The failure may involve {exception}"
                    + (f": {error}" if error else "")
                    + f". A related historical defect is: {bug_title}."
                )
            else:
                hypothesis = (
                    f"The issue may be related to the failure pattern "
                    f"described in historical defect: {bug_title}."
                )

            hypotheses.append({
                "hypothesis": hypothesis,
                "supporting_bug": bug_title,
                "reasoning": (
                    "This is a hypothesis based on the submitted bug "
                    "context and a semantically retrieved historical defect. "
                    "It is not a confirmed root cause."
                )
            })

        best_distance = matches[0].get("distance")
        confidence = 0.0

        if isinstance(best_distance, (int, float)):
            confidence = round(1 / (1 + max(best_distance, 0)), 2)

        return {
            "status": "Evidence Retrieved",
            "hypotheses": hypotheses[:3],
            "confidence": confidence,
            "evidence": evidence
        }

    except Exception as e:
        return {
            "status": "Analysis Failed",
            "hypotheses": [],
            "confidence": 0.0,
            "evidence": [],
            "error": str(e)
        }
