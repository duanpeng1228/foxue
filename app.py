import json

from fastapi import FastAPI, Path
from db import get_conn
from embedding import embed_query
from retrieval import retrieve_top_k
from rerank import rerank
from rag import build_prompt, get_recent_messages, format_history
from llm import call_llm
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from auth import hash_password, verify_password
from jwt_utils import create_token
from fastapi import HTTPException
from fastapi import Depends
from deps import get_current_user

app = FastAPI(title="佛学 RAG 系统")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ====== 关键：定义 Body ======
class RagRequest(BaseModel):
    query: str
    session_id: int
class LoginReq(BaseModel):
    username: str
    password: str

class UpdateSessionRequest(BaseModel):
    title: str

class EditMessageRequest(BaseModel):
    new_content: str

@app.post("/rag")
def rag_query(
    req: RagRequest,
    user_id: int = Depends(get_current_user)
):
    query = req.query
    session_id = req.session_id  # 确保从请求体中获取 session_id

    conn = get_conn()
    cursor = conn.cursor()

    try:
        # ========= 保存用户提问 =========
        cursor.execute(
            "INSERT INTO messages (user_id, session_id, role, content) VALUES (%s, %s, %s, %s)",
            (user_id, session_id, "user", query)
        )
        conn.commit()

        user_message_id = cursor.lastrowid  # 获取用户消息的 ID

        # ========= 获取历史上下文 =========
        history = get_recent_messages(cursor, user_id, session_id)
        history_text = format_history(history)

        # ========= 原 RAG 流程 =========
        query_vec = embed_query(query)
        rough = retrieve_top_k(cursor, query_vec, k=30)
        reranked = rerank(query, rough)[:5]

        # 每条 doc 带编号方便前端显示
        docs = []
        for idx, (_, _, _, oid, _) in enumerate(reranked, 1):
            cursor.execute("SELECT content FROM original_texts WHERE id=%s", (oid,))
            row = cursor.fetchone()
            if row:
                docs.append({
                    "ref": idx,
                    "content": row[0]
                })

        # 构建 prompt 并调用 LLM
        prompt = build_prompt(query, [d['content'] for d in docs], history_text=history_text)
        llm_raw = call_llm(prompt)
        result = json.loads(llm_raw)
        answer = result.get("answer", "（后端未返回答案）")
        used_refs = result.get("used_refs", [])

        # 只保留被使用的参考资料
        used_docs = [
            docs[i - 1] for i in used_refs
            if 1 <= i <= len(docs)
        ]
        references_json = json.dumps(used_docs, ensure_ascii=False)

        # ========= 保存 AI 回复 =========
        cursor.execute(
            "INSERT INTO messages (user_id, session_id, role, content, `references`) VALUES (%s, %s, %s, %s, %s)",
            (user_id, session_id, "assistant", answer, references_json)
        )
        conn.commit()

        assistant_message_id = cursor.lastrowid  # 获取 AI 回复消息的 ID

        # ========= 返回给前端 =========
        return {
            "answer": answer,
            "references": used_docs,
            "user_message_id": user_message_id,  # 返回用户消息的 ID
            "assistant_message_id": assistant_message_id,  # 返回 AI 回复消息的 ID
        }

    finally:
        cursor.close()
        conn.close()



@app.post("/register")
def register(req: LoginReq):
    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
            (req.username, hash_password(req.password))
        )
        conn.commit()
        return {"ok": True}
    except Exception:
        raise HTTPException(status_code=400, detail="用户名已存在")
    finally:
        cur.close()
        conn.close()

@app.post("/login")
def login(req: LoginReq):
    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "SELECT id, password_hash FROM users WHERE username=%s",
        (req.username,)
    )
    row = cur.fetchone()

    cur.close()
    conn.close()

    if not row:
        raise HTTPException(status_code=401, detail="用户不存在")

    user_id, password_hash = row

    if not verify_password(req.password, password_hash):
        raise HTTPException(status_code=401, detail="密码错误")

    token = create_token(user_id)

    return {
        "access_token": token,
        "token_type": "bearer"
    }
# 获取会话信息
@app.get("/messages")
def get_messages(session_id: int, user_id: int = Depends(get_current_user)):
    conn = get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id, role, content, `references` FROM messages WHERE user_id=%s AND session_id=%s ORDER BY id",
            (user_id, session_id)
        )
        rows = cursor.fetchall()
        return [
            {
                "id": r[0],
                "role": r[1],
                "content": r[2],
                "references": json.loads(r[3]) if r[3] else []
            } for r in rows
        ]
    finally:
        cursor.close()
        conn.close()


#新建会话
@app.post("/sessions")
def create_session(user_id: int = Depends(get_current_user), title: str = "新会话"):
    conn = get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO sessions (user_id, title) VALUES (%s, %s)", (user_id, title))
        conn.commit()
        session_id = cursor.lastrowid
        return {"session_id": session_id, "title": title}
    finally:
        cursor.close()
        conn.close()
# 获取所有会话
@app.get("/sessions")
def list_sessions(user_id: int = Depends(get_current_user)):
    conn = get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, title, created_at FROM sessions WHERE user_id=%s ORDER BY created_at DESC", (user_id,))
        rows = cursor.fetchall()
        return [{"session_id": r[0], "title": r[1], "created_at": r[2]} for r in rows]
    finally:
        cursor.close()
        conn.close()

# 删除会话
@app.delete("/sessions/{session_id}")
def delete_session(
    session_id: int = Path(..., description="要删除的会话ID"),
    user_id: int = Depends(get_current_user)
):
    conn = get_conn()
    cursor = conn.cursor()
    try:
        # 先删除该会话下的消息
        cursor.execute(
            "DELETE FROM messages WHERE session_id=%s AND user_id=%s",
            (session_id, user_id)
        )
        # 再删除会话本身
        cursor.execute(
            "DELETE FROM sessions WHERE id=%s AND user_id=%s",
            (session_id, user_id)
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="会话不存在或无权限删除")
        return {"ok": True, "deleted_session_id": session_id}
    finally:
        cursor.close()
        conn.close()

@app.put("/sessions/{session_id}")
def update_session(session_id: int, req: UpdateSessionRequest, user_id: int = Depends(get_current_user)):
    conn = get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE sessions SET title=%s WHERE id=%s AND user_id=%s",
            (req.title, session_id, user_id)
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="会话不存在")
        conn.commit()
        return {"message": "修改成功"}
    finally:
        cursor.close()
        conn.close()

@app.put("/messages/{message_id}/edit")
def edit_message_and_regenerate(
    message_id: int,
    req: EditMessageRequest,
    user_id: int = Depends(get_current_user)
):
    conn = get_conn()
    cursor = conn.cursor(dictionary=True)

    try:
        # 1. 查这条消息，确认归属 & session
        cursor.execute("""
            SELECT id, session_id, role
            FROM messages
            WHERE id=%s AND user_id=%s
        """, (message_id, user_id))
        msg = cursor.fetchone()

        if not msg:
            raise HTTPException(404, "消息不存在")

        if msg["role"] != "user":
            raise HTTPException(400, "只能编辑用户消息")

        session_id = msg["session_id"]

        # 2. 更新该条消息内容
        cursor.execute("""
            UPDATE messages
            SET content=%s
            WHERE id=%s
        """, (req.new_content, message_id))

        # 3. 删除该消息之后的所有消息
        cursor.execute("""
            DELETE FROM messages
            WHERE session_id=%s
              AND user_id=%s
              AND id > %s
        """, (session_id, user_id, message_id))

        conn.commit()

        # 4. 重新构造上下文（只取 message_id 之前的）
        cursor.execute("""
            SELECT role, content
            FROM messages
            WHERE session_id=%s AND user_id=%s
            ORDER BY id
        """, (session_id, user_id))
        history = cursor.fetchall()

        history_text = format_history(history)

        # 5. 重新走 RAG
        query = req.new_content
        query_vec = embed_query(query)
        rough = retrieve_top_k(cursor, query_vec, k=30)
        reranked = rerank(query, rough)[:5]

        docs = []
        for idx, (_, _, _, oid, _) in enumerate(reranked, 1):
            cursor.execute(
                "SELECT content FROM original_texts WHERE id=%s",
                (oid,)
            )
            row = cursor.fetchone()
            if row:
                docs.append({"ref": idx, "content": row["content"]})

        # 构建新的 prompt
        prompt = build_prompt(
            query,
            [d["content"] for d in docs],
            history_text=history_text
        )

        # 调用 LLM 获取答案
        llm_raw = call_llm(prompt)
        result = json.loads(llm_raw)

        answer = result["answer"]
        used_refs = result["used_refs"]

        # 获取并整理被使用的参考资料
        used_docs = [
            docs[i - 1] for i in used_refs
            if 1 <= i <= len(docs)
        ]

        # 6. 保存新的 assistant 回复
        cursor.execute("""
            INSERT INTO messages (user_id, session_id, role, content, `references`)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            user_id,
            session_id,
            "assistant",
            answer,
            json.dumps(used_docs, ensure_ascii=False)
        ))

        conn.commit()
        assistant_message_id = cursor.lastrowid  # 获取新的 AI 回复消息 ID

        # 返回新的答案、参考资料以及消息 ID
        return {
            "answer": answer,
            "references": used_docs,
            "user_message_id": message_id,  # 返回编辑的用户消息的 ID
            "assistant_message_id": assistant_message_id,  # 返回新的 AI 回复消息的 ID
        }

    finally:
        cursor.close()
        conn.close()
