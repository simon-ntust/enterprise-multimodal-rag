import re
from typing import Any

from src.llm.client import ask_llm
from src.models import DocumentChunk


def _clean_output(raw: str) -> str:
    return re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()


def answer_from_chunks(question: str, chunks: list[DocumentChunk]) -> str:
    if not chunks:
        return "I couldn't find any authorized documents matching your question."
    context = "\n\n".join(
        f"[{c.source_file} | {c.heading_path}]\n{c.content}" for c in chunks
    )
    system = (
        "Answer the user's question using ONLY the provided context. "
        "Always cite the source file in brackets like [filename]. "
        "If the context doesn't contain the answer, say you don't know."
    )
    return _clean_output(ask_llm(system, f"Context:\n{context}\n\nQuestion: {question}"))


def answer_from_sql(question: str, sql: str, rows: list[dict[str, Any]]) -> str:
    system = (
        "Answer the user's question concisely using ONLY the SQL query result below. "
        "Do not invent any numbers."
    )
    user = f"Question: {question}\nSQL executed: {sql}\nResult rows: {rows}"
    return _clean_output(ask_llm(system, user))