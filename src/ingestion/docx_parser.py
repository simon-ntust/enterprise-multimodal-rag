from pathlib import Path
from docx import Document

from src.models import DocType, DocumentChunk


def parse_docx(
    file_path: Path,
    file_hash: str,
    department: str,
    acl_groups: list[str],
) -> list[DocumentChunk]:
    doc = Document(str(file_path))
    chunks: list[DocumentChunk] = []
    heading_stack: dict[int, str] = {}
    buffer: list[str] = []

    def flush() -> None:
        body = "\n".join(buffer).strip()
        if not body:
            return
        path = " > ".join(heading_stack[k] for k in sorted(heading_stack)) or file_path.name
        chunks.append(
            DocumentChunk(
                chunk_id=f"{file_hash[:12]}_s{len(chunks) + 1}",
                source_file=file_path.name,
                file_hash=file_hash,
                doc_type=DocType.DOCX,
                department=department,
                acl_groups=acl_groups,
                heading_path=path,
                content=f"[{path}]\n{body}",
            )
        )
        buffer.clear()

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style = (para.style.name or "") if para.style else ""
        if style.startswith("Heading"):
            flush()
            try:
                level = int(style.replace("Heading", "").strip())
            except ValueError:
                level = 1
            heading_stack[level] = text
            for deeper in [k for k in heading_stack if k > level]:
                del heading_stack[deeper]
        else:
            buffer.append(text)

    flush()
    return chunks