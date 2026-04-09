"""Extract text and images from rule PDFs using unstructured."""

import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

IMAGE_OUTPUT_DIR = Path(os.getenv("SCRAPER_IMAGE_DIR", "data/images"))


@dataclass
class ExtractedChunk:
    content: str
    page_number: int | None = None
    section_title: str | None = None
    image_path: str | None = None


def extract_from_pdf(pdf_path: str) -> list[ExtractedChunk]:
    """Extract text chunks and images from a PDF file.

    Uses unstructured.io to keep images tied to the relevant text.
    """
    from unstructured.partition.pdf import partition_pdf

    IMAGE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    elements = partition_pdf(
        filename=pdf_path,
        strategy="hi_res",
        extract_images_in_pdf=True,
        extract_image_block_output_dir=str(IMAGE_OUTPUT_DIR),
        infer_table_structure=True,
        include_page_breaks=True,
    )

    chunks: list[ExtractedChunk] = []
    current_section: str | None = None
    current_page: int | None = None
    buffer: list[str] = []

    for el in elements:
        meta = el.metadata
        page = getattr(meta, "page_number", None)

        if el.category == "Title":
            if buffer:
                chunks.append(ExtractedChunk(
                    content="\n".join(buffer),
                    page_number=current_page,
                    section_title=current_section,
                ))
                buffer = []
            current_section = str(el)
            current_page = page

        elif el.category == "Image":
            image_path = getattr(meta, "image_path", None)
            if image_path:
                chunks.append(ExtractedChunk(
                    content=f"[Image: See figure in section '{current_section or 'N/A'}']",
                    page_number=page,
                    section_title=current_section,
                    image_path=image_path,
                ))

        elif el.category in ("NarrativeText", "ListItem", "Table", "UncategorizedText"):
            if page and page != current_page and buffer:
                chunks.append(ExtractedChunk(
                    content="\n".join(buffer),
                    page_number=current_page,
                    section_title=current_section,
                ))
                buffer = []
                current_page = page
            elif page:
                current_page = page
            buffer.append(str(el))

    if buffer:
        chunks.append(ExtractedChunk(
            content="\n".join(buffer),
            page_number=current_page,
            section_title=current_section,
        ))

    logger.info("Extracted %d chunks from %s", len(chunks), pdf_path)
    return chunks
