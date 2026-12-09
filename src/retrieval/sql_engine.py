import re
import sqlite3
from typing import Any

from src.models import UserContext


class SafeSQLEngine:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def _allowed_tables(self, user: UserContext) -> set[str]:
        rows = self.conn.execute("SELECT table_name, acl_groups FROM _table_acl").fetchall()
        allowed: set[str] = set()
        for table_name, acl_str in rows:
            acls = {g.strip() for g in acl_str.split(",") if g.strip()}
            if "public" in acls or (set(user.roles) & acls):
                allowed.add(table_name)
        return allowed

    def execute_readonly(self, sql: str, user: UserContext) -> list[dict[str, Any]]:
        cleaned = sql.strip().rstrip(";")
        if not cleaned.lower().startswith("select"):
            raise PermissionError("Only SELECT queries are allowed.")

        tables = re.findall(r"(?:from|join)\s+([a-zA-Z0-9_]+)", cleaned, re.IGNORECASE)
        allowed = self._allowed_tables(user)
        for tbl in tables:
            if tbl not in allowed:
                raise PermissionError(f"Access denied to table '{tbl}' for '{user.user_id}'.")

        cur = self.conn.execute(cleaned)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]