import numpy as np

from app.ingestion.embedder import (
    embed_documents,
    embed_query,
    get_embeddings_dimensions,
    load_embedding_model,
)


def main() -> None:
    model = load_embedding_model()

    # 1. Embedding dimension is 384
    dim = get_embeddings_dimensions(model)
    assert dim == 384, f"Expected dimension 384, got {dim}"
    print(f"[PASS] Embedding dimension is {dim}")

    # 2. Output shape is (number_of_texts, 384)
    texts = [
        "Sentinel RAG enforces role-based access control on internal documents.",
        "GitLab handbook documents engineering and security practices.",
        "Embeddings map text chunks into dense 384-dimensional vectors.",
    ]
    doc_embeddings = embed_documents(texts, model)
    assert doc_embeddings.shape == (len(texts), 384), f"Unexpected shape: {doc_embeddings.shape}"
    print(f"[PASS] Document embeddings shape is {doc_embeddings.shape}")

    # 3. Query embedding shape is (384,)
    query = "How does Sentinel RAG handle access control?"
    query_embedding = embed_query(query, model)
    assert query_embedding.shape == (384,), f"Unexpected query shape: {query_embedding.shape}"
    print(f"[PASS] Query embedding shape is {query_embedding.shape}")

    # 4. Normalized embeddings have an L2 norm close to 1
    doc_norms = np.linalg.norm(doc_embeddings, axis=1)
    query_norm = float(np.linalg.norm(query_embedding))
    assert np.allclose(doc_norms, 1.0, atol=1e-5), f"Unexpected doc norms: {doc_norms}"
    assert np.isclose(query_norm, 1.0, atol=1e-5), f"Unexpected query norm: {query_norm}"
    print(f"[PASS] Normalized L2 norms close to 1 (docs={doc_norms.round(6).tolist()}, query={query_norm:.6f})")


if __name__ == "__main__":
    main()
