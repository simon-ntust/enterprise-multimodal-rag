from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class DocType(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    PPTX = "pptx"
    XLSX = "xlsx"


class UserContext(BaseModel):
    user_id: str
    department: str
    roles: list[str]  # Checked against acl_groups before search


class DocumentChunk(BaseModel):
    chunk_id: str
    source_file: str
    file_hash: str    # SHA-256 hash to skip unchanged files
    doc_type: DocType
    department: str
    acl_groups: list[str]  # Who is allowed to see this chunk
    heading_path: str = ""
    content: str


class TableSchema(BaseModel):
    table_name: str
    source_file: str
    sheet_name: str
    acl_groups: list[str]
    columns: list[str]
    sample_rows: list[dict[str, Any]] = Field(default_factory=list)