import os

import chromadb

import config
from embedder import embed

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SEEDS_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "seeds"))
CHROMA_PATH = os.path.join(BASE_DIR, "chroma_store")
COLLECTION_NAME = "courses"


def seed_courses() -> int:
    client = chromadb.PersistentClient(path=CHROMA_PATH)

    try:
        client.delete_collection(name=COLLECTION_NAME)
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    total_chunks = 0

    for root, _, files in os.walk(SEEDS_DIR):
        for filename in sorted(files):
            if not filename.endswith(".txt"):
                continue

            course = os.path.splitext(filename)[0].upper()
            if course not in config.COURSE_CODES:
                print(f"Warning: skipping {filename}; {course} is not in COURSE_CODES")
                continue

            path = os.path.join(root, filename)
            with open(path, "r", encoding="utf-8") as seed_file:
                chunks = [
                    line.strip()
                    for line in seed_file.readlines()
                    if line.strip()
                ]

            ids = [f"{course}-{index}" for index, _ in enumerate(chunks)]
            embeddings = [embed(chunk) for chunk in chunks]
            metadatas = [{"course": course} for _ in chunks]

            if chunks:
                collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    metadatas=metadatas,
                    documents=chunks,
                )

            total_chunks += len(chunks)
            print(f"Seeded {course}: {len(chunks)} chunks")

    print(f"Total chunks seeded: {total_chunks}")
    return total_chunks


if __name__ == "__main__":
    seed_courses()
