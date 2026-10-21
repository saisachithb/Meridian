from io import BytesIO
from pathlib import Path
from typing import TypedDict

from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}


class UnsupportedDocumentTypeError(ValueError):
    pass


class DocumentProcessingResult(TypedDict):
    filename: str
    file_type: str
    extracted_text: str | None
    status: str


def process_document(filename: str, contents: bytes) -> DocumentProcessingResult:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedDocumentTypeError(
            "Unsupported file type. Upload a PDF, JPG, JPEG, or PNG file."
        )

    if extension == ".pdf":
        reader = PdfReader(BytesIO(contents))
        extracted_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return {
            "filename": filename,
            "file_type": extension[1:],
            "extracted_text": extracted_text,
            "status": "PROCESSED",
        }

    return {
        "filename": filename,
        "file_type": extension[1:],
        "extracted_text": None,
        "status": "OCR_NOT_CONFIGURED",
    }