# retrieval.py
import pickle
import numpy as np

def retrieve_top_k(cursor, query_vec, k=20):
    """
    从 summaries 表中检索与 query_vec 最相似的前 k 条记录
    兼容 embedding 存为 bytes 或被错误存为 str 的情况
    """
    cursor.execute("SELECT id, original_id, summary_text, embedding FROM summaries")
    hits = []

    for sid, oid, stext, emb_blob in cursor.fetchall():
        # 如果是 str，可能是老数据被错误存成 str，用 latin1 编码还原 bytes
        if isinstance(emb_blob, str):
            emb_blob = emb_blob.encode("latin1")

        try:
            vec = pickle.loads(emb_blob)
        except Exception as e:
            print(f"[WARNING] Unpickle failed for id={sid}: {e}")
            continue

        score = float(np.dot(query_vec, vec))
        hits.append((score, sid, oid, stext))

    # 按得分降序排序，返回前 k 条
    hits.sort(key=lambda x: x[0], reverse=True)
    return hits[:k]
