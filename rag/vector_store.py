
import faiss
import numpy as np
import pickle
from pathlib import Path


class VectorStore:

    def __init__(self):
        self.index = None
        self.metadata = []

    def add(self, embeddings, metadata):

        embeddings = np.asarray(
            embeddings,
            dtype="float32"
        )

        if self.index is None:
            dimension = embeddings.shape[1]
            self.index = faiss.IndexFlatL2(dimension)

        self.index.add(embeddings)
        self.metadata.extend(metadata)

    def search(self, query_embedding, k=5):

        if self.index is None or self.index.ntotal == 0:
            return []

        query_embedding = np.asarray(
            query_embedding,
            dtype="float32"
        ).reshape(1, -1)

        k = min(k, self.index.ntotal)

        distances, indices = self.index.search(
            query_embedding, k
        )

        results = []

        for distance, index in zip(distances[0], indices[0]):

            if index != -1:
                result = self.metadata[index].copy()
                result["distance"] = float(distance)
                results.append(result)

        return results

    def save(self, folder):

        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)

        faiss.write_index(
            self.index,
            str(folder / "bugs.index")
        )

        with open(folder / "metadata.pkl", "wb") as file:
            pickle.dump(self.metadata, file)

    def load(self, folder):

        folder = Path(folder)

        self.index = faiss.read_index(
            str(folder / "bugs.index")
        )

        with open(folder / "metadata.pkl", "rb") as file:
            self.metadata = pickle.load(file)
