import io

import pandas as pd
import pdfplumber

from app.models import SourceFormat


class ParsedFile:
    """Normalizes CSV/Excel into (headers, rows) or PDF into raw text."""

    def __init__(self, source_format: SourceFormat, headers: list[str] | None, rows: list[dict], text: str):
        self.source_format = source_format
        self.headers = headers
        self.rows = rows
        self.text = text


def detect_format(filename: str) -> SourceFormat:
    lower = filename.lower()
    if lower.endswith(".csv"):
        return SourceFormat.csv
    if lower.endswith(".xlsx") or lower.endswith(".xls"):
        return SourceFormat.xlsx
    if lower.endswith(".pdf"):
        return SourceFormat.pdf
    raise ValueError(f"Unsupported file type: {filename}")


def parse_file(filename: str, content: bytes) -> ParsedFile:
    source_format = detect_format(filename)

    if source_format in (SourceFormat.csv, SourceFormat.xlsx):
        buffer = io.BytesIO(content)
        df = pd.read_csv(buffer) if source_format == SourceFormat.csv else pd.read_excel(buffer)
        df = df.dropna(how="all")
        headers = [str(c) for c in df.columns]
        rows = df.to_dict(orient="records")
        preview_text = df.head(20).to_csv(index=False)
        return ParsedFile(source_format, headers, rows, preview_text)

    if source_format == SourceFormat.pdf:
        text_parts = []
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                text_parts.append(page_text)
        return ParsedFile(source_format, None, [], "\n".join(text_parts))

    raise ValueError(f"Unsupported file type: {filename}")
