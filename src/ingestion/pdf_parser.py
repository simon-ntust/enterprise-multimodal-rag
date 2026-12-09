from pathlib import Path
from typing import Callable
from pypdf import PdfReader

from src.models import DocType, DocumentChunk


def parse_pdf(
    file_path: Path,
    file_hash: str,
    department: str,
    acl_groups: list[str],
    vlm_caption_fn: Callable[[bytes, int], str] | None = None,
) -> list[DocumentChunk]:
    reader = PdfReader(str(file_path))
    chunks: list[DocumentChunk] = []

    for page_idx, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        captions: list[str] = []

        for img_idx, img in enumerate(getattr(page, "images", []), start=1):
            if vlm_caption_fn is not None:
                captions.append(vlm_caption_fn(img.data, page_idx))
            else:
                captions.append(f"[Embedded image #{img_idx} on page {page_idx}: {img.name}]")

        combined = "\n\n".join(p for p in [text, *captions] if p)
        if not combined:
            continue

        chunks.append(
            DocumentChunk(
                chunk_id=f"{file_hash[:12]}_p{page_idx}",
                source_file=file_path.name,
                file_hash=file_hash,
                doc_type=DocType.PDF,
                department=department,
                acl_groups=acl_groups,
                heading_path=f"{file_path.name} > Page {page_idx}",
                content=combined,
            )
        )

    return chunks