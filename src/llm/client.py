import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


def get_llm_client() -> tuple[OpenAI, str]:
    api_key = os.getenv("LLM_API_KEY", "ollama")
    base_url = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1/")
    model = os.getenv("LLM_MODEL", "qwen3:8b")
    return OpenAI(api_key=api_key, base_url=base_url), model


def ask_llm(system_prompt: str, user_prompt: str) -> str:
    client, model = get_llm_client()
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.0,
    )
    return (resp.choices[0].message.content or "").strip()