from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"
MODEL = SentenceTransformer(MODEL_NAME)

print(f"Embedder loaded: {MODEL_NAME}")


def embed(text: str) -> list[float]:
    return MODEL.encode(text, normalize_embeddings=True).tolist()


if __name__ == "__main__":
    result = embed("test academic message")
    assert isinstance(result, list)
    assert len(result) == 384
    print(f"Embedder OK — vector dim: {len(result)}")
