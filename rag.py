# rag.py

def build_prompt(query, docs,history_text=""):
    """
    构建 LLM 提示词，docs 是原文列表（字符串）。
    自动生成资料编号 [资料1], [资料2]...
    """
    # 构造参考资料文本
    refs_text = "\n\n".join(
        f"[资料{idx + 1}] {d}" for idx, d in enumerate(docs)
    )

    prompt = f"""
你是佛学问答助手。请根据以下资料回答用户的问题，回答内容尽量严格按照参考资料中的内容回答。

【对话上下文】
{history_text}

用户问题：
{query}

参考资料：
{refs_text}

【回答规范】
- 仅当参考资料对回答有实际帮助时才使用
- 每一个使用了资料的结论性陈述，必须用 [资料n] 标注
- 不得编造资料编号
- 如果资料没有被使用，可以不引用任何资料
- 尽量严格按照参考资料中的内容回答。
【输出格式（必须严格遵守）】
请输出一个 JSON：
{{
  "answer": "你的回答正文",
  "used_refs": [1, 3]   // 实际使用到的资料编号；如果没有则 []
}}
"""
    return prompt


def get_recent_messages(cursor, user_id, limit=6):
    cursor.execute(
        """
        SELECT role, content
        FROM messages
        WHERE user_id = %s
        ORDER BY id DESC
        LIMIT %s
        """,
        (user_id, limit)
    )
    rows = cursor.fetchall()
    return list(reversed(rows))  # 时间正序

def format_history(history):
    lines = []
    for role, content in history:
        if role == "user":
            lines.append(f"用户：{content}")
        else:
            lines.append(f"助手：{content}")
    return "\n".join(lines)