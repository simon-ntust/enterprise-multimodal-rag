import hashlib
import sqlite3
from pathlib import Path

from src.ingestion.docx_parser import parse_docx
from src.ingestion.excel_loader import load_excel_to_sql
from src.ingestion.pdf_parser import parse_pdf
from src.ingestion.pptx_parser import parse_pptx
from src.models import DocumentChunk, TableSchema


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


class IngestionPipeline:
    def __init__(self, sql_conn: sqlite3.Connection) -> None:
        self.sql_conn = sql_conn
        self.processed_hashes: dict[str, str] = {}
        self.table_schemas: dict[str, TableSchema] = {}

    def ingest_file(
        self,
        file_path: Path,
        department: str,
        acl_groups: list[str],
    ) -> list[DocumentChunk]:
        file_hash = compute_sha256(file_path)
        if self.processed_hashes.get(str(file_path)) == file_hash:
            return []  # Unchanged file: skip

        ext = file_path.suffix.lower()
        if ext == ".pdf":
            chunks = parse_pdf(file_path, file_hash, department, acl_groups)
        elif ext == ".docx":
            chunks = parse_docx(file_path, file_hash, department, acl_groups)
        elif ext == ".pptx":
            chunks = parse_pptx(file_path, file_hash, department, acl_groups)
        elif ext in {".xlsx", ".xls"}:
            schemas, chunks = load_excel_to_sql(
                file_path, file_hash, department, acl_groups, self.sql_conn
            )
            for s in schemas:
                self.table_schemas[s.table_name] = s
        else:
            raise ValueError(f"Unsupported file type: {ext}")

        self.processed_hashes[str(file_path)] = file_hash
        return chunks