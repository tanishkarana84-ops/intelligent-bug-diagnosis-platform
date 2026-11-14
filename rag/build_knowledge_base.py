
from pathlib import Path

from rag.chunker import chunk_text
from rag.embedder import generate_embeddings
from rag.vector_store import VectorStore
from rag.knowledge_base import load_bug_reports


BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "datasets"
VECTOR_DIR = BASE_DIR / "database" / "vector_store"

BATCH_SIZE = 32


def build_knowledge_base():

    print("Loading historical bug reports...", flush=True)

    bug_reports = load_bug_reports(DATASET_DIR)

    total_reports = len(bug_reports)
    print(f"Total bug reports: {total_reports}", flush=True)

    vector_store = VectorStore()

    text_batch = []
    metadata_batch = []

    total_chunks = 0
    total_batches = 0

    for i, bug in enumerate(bug_reports, start=1):

        title = bug["title"]
        description = bug["description"]

        text = title + " " + description

        chunks = chunk_text(text)

        for chunk in chunks:

            if not chunk.strip():
                continue

            text_batch.append(chunk)

            metadata_batch.append({
                "title": title,
                "source": bug["source"],
                "text": chunk,
                "product": bug["product"],
                "component": bug["component"],
                "severity": bug["severity"],
                "priority": bug["priority"],
                "status": bug["status"]
            })

            total_chunks += 1

            if len(text_batch) >= BATCH_SIZE:

                embeddings = generate_embeddings(text_batch)

                vector_store.add(
                    embeddings,
                    metadata_batch
                )

                total_batches += 1

                text_batch = []
                metadata_batch = []

                if total_batches % 50 == 0:
                    print(
                        f"Processed {i}/{total_reports} reports | "
                        f"{total_chunks} chunks | "
                        f"{total_batches} batches",
                        flush=True
                    )

        if i % 1000 == 0:
            print(
                f"Reading reports: {i}/{total_reports}",
                flush=True
            )

    # Process remaining chunks
    if text_batch:

        embeddings = generate_embeddings(text_batch)

        vector_store.add(
            embeddings,
            metadata_batch
        )

    if vector_store.index is None:
        print("No usable bug reports found.")
        return

    print("Saving FAISS index...", flush=True)

    vector_store.save(VECTOR_DIR)

    print("\nKnowledge base created successfully!", flush=True)
    print("Total reports:", total_reports)
    print("Total indexed chunks:", len(vector_store.metadata))


if __name__ == "__main__":
    build_knowledge_base()
