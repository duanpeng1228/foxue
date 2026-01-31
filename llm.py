# llm.py
from openai import OpenAI

client = OpenAI(
    api_key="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",
    base_url="https://openrouter.ai/api/v1"
)

def call_llm(prompt: str) -> str:
    resp = client.chat.completions.create(
        model="openai/gpt-4o-mini",  # 推荐：便宜、快、中文够用
        messages=[
            {
                "role": "system",
                "content": "你是一位严谨的佛学助理，回答必须严格基于提供的资料，不可编造。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.3
    )
    return resp.choices[0].message.content.strip()
