import re
from pathlib import Path
from uuid import uuid4

from app.services.document_validation import DOCUMENT_LABELS
from app.services.text_extraction import SUPPORTED_EXTENSIONS


MAX_DOCUMENT_BYTES = 2 * 1024 * 1024
ALLOWED_DOCUMENT_TYPES = set(DOCUMENT_LABELS)
ALLOWED_CONTENT_TYPES = {
    "application/octet-stream",
    "application/pdf",
    "text/csv",
    "text/markdown",
    "text/plain",
}


def validate_document_type(document_type: str) -> str:
    normalized = document_type.strip().lower()
    if normalized not in ALLOWED_DOCUMENT_TYPES:
        raise ValueError(f"Unsupported document type: {document_type}.")
    return normalized


def safe_filename(filename: str | None) -> str:
    if not filename:
        raise ValueError("A filename is required.")
    if Path(filename).name != filename:
        raise ValueError("Filename must not contain a path.")
    sanitized = re.sub(r"[^A-Za-z0-9._-]+", "-", filename).strip(".-")
    if not sanitized:
        raise ValueError("Filename contains no usable characters.")
    if Path(sanitized).suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Only .txt, .md, .csv, and .pdf documents are supported.")
    return sanitized[:255]


def validate_content_type(content_type: str | None) -> None:
    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise ValueError(f"Unsupported content type: {content_type}.")


def demo_source_uri(supplier_id: int, filename: str) -> str:
    return f"demo-upload://supplier/{supplier_id}/{uuid4().hex}/{filename}"
