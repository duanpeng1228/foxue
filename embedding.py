# embedding.py
from models import bge_model

def embed_query(text: str):
    return bge_model.encode(
        text,
        normalize_embeddings=True,
        show_progress_bar=False
    )
