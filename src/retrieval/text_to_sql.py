import re
from typing import Any

from src.llm.client import ask_llm
from src.models import TableSchema, UserContext
from src.retrieval.sql_engine import SafeSQLEngine


def _strip_sql_fences(raw: str) -> str:
    cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    cleaned = re.sub(r"^```(?:sql)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE).strip()
    return cleaned


def run_text_to_sql(
    question: str,
    schemas: list[TableSchema],
    sql_engine: SafeSQLEngine,
    user: UserContext,
    max_retries: int = 2,
) -> tuple[str, list[dict[str, Any]]]:
    # 1. RBAC: Only show schemas the user is allowed to query
    allowed_schemas = [
        s for s in schemas
        if "public" in s.acl_groups or (set(user.roles) & set(s.acl_groups))
    ]
    if not allowed_schemas:
        raise PermissionError(f"No authorized SQL tables available for '{user.user_id}'.")

    schema_text = "\n\n".join(
        f"Table: {s.table_name}\nColumns: {s.columns}\nSample rows: {s.sample_rows}"
        for s in allowed_schemas
    )

    system_prompt = (
        "You are a SQLite expert. Write ONE valid SQLite SELECT query to answer the question. "
        "Return ONLY the raw SQL query—no markdown, no explanation."
    )
    user_prompt = f"Available tables:\n{schema_text}\n\nQuestion: {question}"

    last_error = ""
    sql = ""
    for attempt in range(max_retries + 1):
        prompt = user_prompt if attempt == 0 else (
            f"{user_prompt}\n\nPrevious SQL failed:\n{sql}\nError: {last_error}\nFix the SQL:"
        )
        sql = _strip_sql_fences(ask_llm(system_prompt, prompt))
        try:
            rows = sql_engine.execute_readonly(sql, user)
            return sql, rows
        except PermissionError:
            raise
        except Exception as exc:
            last_error = str(exc)

    raise RuntimeError(f"SQL failed after {max_retries + 1} attempts. Last error: {last_error}")