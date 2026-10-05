"""Turn an uploaded CV into plain text."""

from io import BytesIO

from interview_practice.backend.features.interview_setup.setup import InputLimits


class CVReadError(ValueError):
    pass


def read_cv_pdf(data: bytes, limits: InputLimits = InputLimits()) -> str:
    if len(data) > limits.cv_file_bytes:
        raise CVReadError(
            f"The CV file is too large ({len(data) / 1_048_576:.1f} MB; "
            f"the limit is {limits.cv_file_bytes / 1_048_576:.0f} MB)."
        )
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except (PdfReadError, ValueError) as error:
        raise CVReadError("The CV could not be read as a PDF.") from error
    if not text:
        raise CVReadError("No text found in the PDF (is it a scanned image?). Paste the text instead.")
    return text
