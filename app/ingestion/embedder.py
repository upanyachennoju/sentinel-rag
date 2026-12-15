import numpy as np
from sentence_transformers import SentenceTransformer

def load_embedding_model(model_name: str = "BAAI/bge-small-en-v1.5", device: str | None = None):
    model = SentenceTransformer(model_name, device=device)
    return model

def embed_documents(text: list[str], model: SentenceTransformer, batch_size: int = 32, normalize_embeddings: bool = True):
    embeddings = model.encode(text, batch_size=batch_size, normalize_embeddings=normalize_embeddings, convert_to_numpy=True)
    return embeddings

def embed_query(query: str, model: SentenceTransformer, normalize_embeddings: bool = True) -> np.ndarray:
    query_embeddings = model.encode(query, normalize_embeddings=normalize_embeddings, convert_to_numpy=True)
    return query_embeddings

def get_embeddings_dimensions(model: SentenceTransformer) -> int:
    return model.get_sentence_embedding_dimension()