from io import BytesIO

from pypdf import PdfWriter

from app.models.enums import ExtractionStatus
from app.services.text_extraction import DeterministicTextExtractor, UnavailableOCRProvider


def test_utf8_text_is_extracted_deterministically():
    result = DeterministicTextExtractor().extract(
        "certificate.txt", "ISO certificate valid until 2027-04-30".encode()
    )

    assert result.status == ExtractionStatus.EXTRACTED
    assert result.method == "utf-8"
    assert "2027-04-30" in result.text


def test_latin1_text_uses_deterministic_fallback():
    result = DeterministicTextExtractor().extract("supplier.txt", "Café supplier".encode("latin-1"))

    assert result.status == ExtractionStatus.FALLBACK_USED
    assert result.method == "latin-1-fallback"
    assert result.text == "Café supplier"


def test_pdf_without_embedded_text_is_flagged_for_manual_review_without_ocr():
    output = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(output)

    result = DeterministicTextExtractor().extract("scanned-certificate.pdf", output.getvalue())

    assert result.status == ExtractionStatus.FALLBACK_USED
    assert result.text is None
    assert result.method == "pypdf-no-ocr"
    assert "OCR is not enabled" in result.message


def test_malformed_pdf_fails_closed():
    result = DeterministicTextExtractor().extract("broken.pdf", b"not a pdf")

    assert result.status == ExtractionStatus.FAILED
    assert result.text is None


def test_ocr_placeholder_does_not_invent_text():
    assert UnavailableOCRProvider().extract_image_text("scan.png", b"image") is None
