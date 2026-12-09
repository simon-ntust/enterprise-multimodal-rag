from pathlib import Path
from pptx import Presentation

from src.models import DocType, DocumentChunk


def parse_pptx(
    file_path: Path,
    file_hash: str,
    department: str,
    acl_groups: list[str],
) -> list[DocumentChunk]:
    prs = Presentation(str(file_path))
    chunks: list[DocumentChunk] = []

    for idx, slide in enumerate(prs.slides, start=1):
        title = slide.shapes.title.text.strip() if slide.shapes.title else ""
        lines: list[str] = []

        for shape in slide.shapes:
            if shape.has_text_frame:
                txt = shape.text_frame.text.strip()
                if txt and txt != title:
                    lines.append(txt)
            elif shape.has_table:
                rows = [" | ".join(c.text.strip() for c in r.cells) for r in shape.table.rows]
                lines.append("\n".join(rows))

        notes = ""
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()

        parts = [p for p in [f"Slide {idx}: {title}" if title else "", "\n".join(lines), f"Notes: {notes}" if notes else ""] if p]
        if not parts:
            continue

        chunks.append(
            DocumentChunk(
                chunk_id=f"{file_hash[:12]}_slide{idx}",
                source_file=file_path.name,
                file_hash=file_hash,
                doc_type=DocType.PPTX,
                department=department,
                acl_groups=acl_groups,
                heading_path=f"{file_path.name} > Slide {idx}",
                content="\n\n".join(parts),
            )
        )

    return chunks