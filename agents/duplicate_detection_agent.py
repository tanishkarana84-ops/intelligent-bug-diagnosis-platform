
from pathlib import Path
import numpy as np

from rag.embedder import generate_embeddings
from rag.vector_store import VectorStore
from backend.database import get_all_bugs


# Configurable heuristic threshold.
# Similarity scores are not calibrated probabilities.
DUPLICATE_THRESHOLD = 0.70
RELATED_THRESHOLD = 0.45


def cosine_similarity(a, b):
    a = np.asarray(a).flatten()
    b = np.asarray(b).flatten()

    denominator = np.linalg.norm(a) * np.linalg.norm(b)

    if denominator == 0:
        return 0.0

    return float(np.dot(a, b) / denominator)


def detect_duplicates(title, description, top_k=5):

    try:
        query = f"{title} {description}"
        query_embedding = generate_embeddings([query])[0]

        matches = []

        # Search historical knowledge base
        vector_dir = (
            Path(__file__).resolve().parent.parent
            / "database" / "vector_store"
        )

        store = VectorStore()
        store.load(vector_dir)

        historical_results = store.search(
            generate_embeddings([query]),
            k=top_k
        )

        for bug in historical_results:

            distance = bug.get("distance")
            similarity = None

            if isinstance(distance, (int, float)):
                # Relative distance-based score, not calibrated probability.
                similarity = 1 / (1 + max(distance, 0))

            matches.append({
                "source": "Historical Knowledge Base",
                "bug_id": bug.get("id", "Not available"),
                "title": bug.get("title", "Untitled"),
                "description": bug.get("text", ""),
                "component": bug.get("component", "Unknown"),
                "severity": bug.get("severity", "Unknown"),
                "resolution": (
                    bug.get("resolution")
                    or bug.get("fix")
                    or bug.get("resolution_summary")
                    or "No historical resolution available"
                ),
                "similarity_score": similarity,
                "distance": distance
            })

        # Compare with previously submitted SQLite bugs
        saved_bugs = get_all_bugs()

        previous_reports = []

        for bug in saved_bugs:
            bug_id, old_title, old_description, file_name, created_at = bug

            if old_title == title and old_description == description:
                continue

            previous_reports.append({
                "id": bug_id,
                "title": old_title,
                "description": old_description or ""
            })

        if previous_reports:

            old_texts = [
                f"{item['title']} {item['description']}"
                for item in previous_reports
            ]

            old_embeddings = generate_embeddings(old_texts)

            for item, embedding in zip(previous_reports, old_embeddings):

                score = cosine_similarity(
                    query_embedding,
                    embedding
                )

                matches.append({
                    "source": "Previously Submitted Bugs",
                    "bug_id": item["id"],
                    "title": item["title"],
                    "description": item["description"],
                    "component": "Not available",
                    "severity": "Not available",
                    "resolution": "No resolution recorded",
                    "similarity_score": round(score, 4),
                    "distance": None
                })

        matches.sort(
            key=lambda x: x["similarity_score"] or 0,
            reverse=True
        )

        matches = matches[:top_k]

        best_score = (
            matches[0]["similarity_score"]
            if matches else 0
        ) or 0

        if best_score >= DUPLICATE_THRESHOLD:
            status = "Potential Duplicate"
        elif best_score >= RELATED_THRESHOLD:
            status = "Related Issue"
        else:
            status = "New / Unmatched Issue"

        for match in matches:
            match["explanation"] = (
                "Ranked using semantic similarity between the submitted "
                "report and this existing bug. Verify manually before "
                "marking it as a duplicate."
            )

        return {
            "status": status,
            "threshold": DUPLICATE_THRESHOLD,
            "matches": matches,
            "best_similarity": round(best_score, 4),
            "message": (
                "Similarity is a ranking signal, not proof that two "
                "bugs are duplicates."
            )
        }

    except Exception as e:
        return {
            "status": "Analysis Failed",
            "matches": [],
            "best_similarity": 0.0,
            "error": str(e)
        }
