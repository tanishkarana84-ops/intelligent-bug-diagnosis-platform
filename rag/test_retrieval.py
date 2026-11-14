
from pathlib import Path

from rag.embedder import generate_embeddings
from rag.vector_store import VectorStore


BASE_DIR = Path(__file__).resolve().parent.parent
VECTOR_DIR = BASE_DIR / "database" / "vector_store"


# Load the saved FAISS knowledge base
store = VectorStore()
store.load(VECTOR_DIR)

print("Knowledge base loaded successfully!")

# Example of a newly submitted bug
new_bug = """
The application crashes when a user tries to log in.
The login page shows a database connection error.
"""

# Convert the new bug into an embedding
query_embedding = generate_embeddings([new_bug])

# Find the five most similar historical bugs
results = store.search(query_embedding, k=5)

print("\nSimilar historical bug reports:\n")

for i, result in enumerate(results, start=1):

    print(f"\nResult {i}")
    print("Title:", result["title"])
    print("Source:", result["source"])
    print("Description:", result["text"])
    print("Distance:", result["distance"])
    print("-" * 50)
