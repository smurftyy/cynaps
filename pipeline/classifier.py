import os

import chromadb

try:
    from . import config
    from .gemma import classify_with_gemma
except ImportError:
    import config
    from gemma import classify_with_gemma

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHROMA_PATH = os.path.join(BASE_DIR, "chroma_store")
COLLECTION_NAME = "courses"

client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = None


def _get_collection():
    global collection

    if collection is None:
        try:
            collection = client.get_collection(name=COLLECTION_NAME)
        except Exception as error:
            raise RuntimeError("Run seeder.py first") from error

    return collection


def _embed(message: str) -> list[float]:
    try:
        from .embedder import embed
    except ImportError:
        from embedder import embed

    return embed(message)


def classify(message: str) -> tuple[str, float]:
    try:
        message_embedding = _embed(message)
        courses = _get_collection()
        results = courses.query(
            query_embeddings=[message_embedding],
            n_results=1,
        )

        metadatas = results.get("metadatas") or []
        distances = results.get("distances") or []

        if not metadatas or not metadatas[0]:
            course = classify_with_gemma(message)
            return course, 0.0

        distance = distances[0][0]
        similarity = 1 - (distance / 2)
        course = metadatas[0][0]["course"]

        if similarity >= config.SIMILARITY_THRESHOLD:
            return course, similarity

        gemma_result = classify_with_gemma(message)
        return gemma_result, similarity
    except Exception as error:
        print(f"Classifier error: {error}")
        course = classify_with_gemma(message)
        return course, 0.0


if __name__ == "__main__":
    sample_messages = [
        "Please revise binary search trees, heaps, and graph traversal before the test.",
        "The ER diagram assignment should include normalization up to third normal form.",
    ]

    for sample in sample_messages:
        course, confidence = classify(sample)
        print(f"{sample} -> {course} ({confidence:.3f})")
