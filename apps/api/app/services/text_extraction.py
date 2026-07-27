from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Protocol

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.models.enums import ExtractionStatus


TEXT_EXTENSIONS = {".txt", ".md", ".csv"}
PDF_EXTENSION = ".pdf"
SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | {PDF_EXTENSION}


@dataclass(frozen=True)
class ExtractionResult:
    text: str | None
    status: ExtractionStatus
    method: str
    message: str


class TextExtractor(Protocol):
    def extract(self, filename: str, content: bytes) -> ExtractionResult:
        """Extract only text supported by the supplied document bytes."""


class OCRProvider(Protocol):
    def extract_image_text(self, filename: str, content: bytes) -> str | None:
        """Future OCR integration point. Phase 2 never calls this automatically."""


class UnavailableOCRProvider:
    def extract_image_text(self, filename: str, content: bytes) -> str | None:
        del filename, content
        return None


class DeterministicTextExtractor:
    def extract(self, filename: str, content: bytes) -> ExtractionResult:
        extension = Path(filename).suffix.lower()
        if extension in TEXT_EXTENSIONS:
            return self._extract_text(content)
        if extension == PDF_EXTENSION:
            return self._extract_pdf(content)
        return ExtractionResult(
            text=None,
            status=ExtractionStatus.FAILED,
            method="unsupported",
            message=f"Unsupported document extension: {extension or 'none'}.",
        )

    @staticmethod
    def _extract_text(content: bytes) -> ExtractionResult:
        try:
            text = content.decode("utf-8-sig")
            status = ExtractionStatus.EXTRACTED
            method = "utf-8"
            message = "Text extracted deterministically using UTF-8."
        except UnicodeDecodeError:
            text = content.decode("latin-1")
            status = ExtractionStatus.FALLBACK_USED
            method = "latin-1-fallback"
            message = "UTF-8 decoding failed; deterministic Latin-1 fallback was used."

        normalized = text.replace("\x00", "").strip()
        if not normalized:
            return ExtractionResult(
                text=None,
                status=ExtractionStatus.FALLBACK_USED,
                method=method,
                message="The document was readable but contained no extractable text.",
            )
        return ExtractionResult(text=normalized, status=status, method=method, message=message)

    @staticmethod
    def _extract_pdf(content: bytes) -> ExtractionResult:
        try:
            reader = PdfReader(BytesIO(content))
            pages = [(page.extract_text() or "").strip() for page in reader.pages]
        except (PdfReadError, OSError, ValueError) as exc:
            return ExtractionResult(
                text=None,
                status=ExtractionStatus.FAILED,
                method="pypdf",
                message=f"PDF parsing failed: {type(exc).__name__}.",
            )

        text = "\n\n".join(page for page in pages if page).strip()
        if not text:
            return ExtractionResult(
                text=None,
                status=ExtractionStatus.FALLBACK_USED,
                method="pypdf-no-ocr",
                message="No embedded PDF text was found; OCR is not enabled in Phase 2.",
            )
        return ExtractionResult(
            text=text,
            status=ExtractionStatus.EXTRACTED,
            method="pypdf",
            message="Embedded PDF text extracted deterministically.",
        )
