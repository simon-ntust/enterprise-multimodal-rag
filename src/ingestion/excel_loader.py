import re
import sqlite3
from pathlib import Path
import pandas as pd

from src.models import DocType, DocumentChunk, TableSchema


def _clean_name(name: str) -> str:
    cleaned = re.sub(r"[^0-9a-zA-Z_\u4e00-\u9fff]+", "_", name.strip()).strip("_").lower()
    return cleaned or "table"


def load_excel_to_sql(
    file_path: Path,
    file_hash: str,
    department: str,
    acl_groups: list[str],
    conn: sqlite3.Connection,
) -> tuple[list[TableSchema], list[DocumentChunk]]:
    excel = pd.ExcelFile(file_path)
    schemas: list[TableSchema] = []
    schema_chunks: list[DocumentChunk] = []

    conn.execute(
        "CREATE TABLE IF NOT EXISTS _table_acl (table_name TEXT PRIMARY KEY, acl_groups TEXT)"
    )

    for sheet in excel.sheet_names:
        df = excel.parse(sheet)
        if df.empty:
            continue

        df.columns = [_clean_name(str(c)) for c in df.columns]
        table_name = f"{_clean_name(file_path.stem)}_{_clean_name(sheet)}"

        # 1. Load raw rows into SQL
        df.to_sql(table_name, conn, if_exists="replace", index=False)
        conn.execute(
            "INSERT OR REPLACE INTO _table_acl (table_name, acl_groups) VALUES (?, ?)",
            (table_name, ",".join(acl_groups)),
        )
        conn.commit()

        # 2. Save schema + 3 sample rows (NOT all rows)
        sample_rows = df.head(3).to_dict(orient="records")
        schemas.append(
            TableSchema(
                table_name=table_name,
                source_file=file_path.name,
                sheet_name=sheet,
                acl_groups=acl_groups,
                columns=list(df.columns),
                sample_rows=sample_rows,
            )
        )
        schema_chunks.append(
            DocumentChunk(
                chunk_id=f"{file_hash[:12]}_{table_name}",
                source_file=file_path.name,
                file_hash=file_hash,
                doc_type=DocType.XLSX,
                department=department,
                acl_groups=acl_groups,
                heading_path=f"{file_path.name} > {sheet}",
                content=f"Table {table_name} | Columns: {list(df.columns)} | Sample: {sample_rows}",
            )
        )

    return schemas, schema_chunks