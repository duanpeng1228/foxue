# models.py
from sentence_transformers import  CrossEncoder
from config import  RERANKER_MODEL_PATH, DEVICE
from sentence_transformers import SentenceTransformer, models

BGE_MODEL_PATH = r"C:\tempfile\models\bge-large-zh-v1.5"

# Transformer + Pooling 组合
word_embedding_model = models.Transformer(
    BGE_MODEL_PATH,
    max_seq_length=512
)
pooling_model = models.Pooling(
    word_embedding_model.get_word_embedding_dimension(),
    pooling_mode_mean_tokens=True
)
bge_model = SentenceTransformer(
    modules=[word_embedding_model, pooling_model],
    device="cpu"
)

# reranker
reranker = CrossEncoder(
    RERANKER_MODEL_PATH,
    device=DEVICE
)
