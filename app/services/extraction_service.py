from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.llm import get_llm_provider
from app.models import Document, DocumentStatus, DocumentType, PriceListItem, QuoteLineItem, SourceFormat
from app.schemas import ExtractedPriceItem, ExtractedQuoteItem
from app.services import column_mapper
from app.services.file_parser import parse_file

MAX_RECORDS_PER_DOCUMENT = 500


def _raw_records(document_type: DocumentType, parsed) -> list[dict]:
    if parsed.source_format in (SourceFormat.csv, SourceFormat.xlsx):
        # Already-structured data: mapped deterministically, no LLM call involved.
        return column_mapper.extract_records(document_type, parsed.headers, parsed.rows)

    # PDF: unstructured text, genuinely needs the LLM.
    provider = get_llm_provider()
    return provider.extract_records(document_type, parsed.text)


def process_upload(
    db: Session, filename: str, content: bytes, document_type: DocumentType
) -> Document:
    parsed = parse_file(filename, content)

    document = Document(
        filename=filename,
        document_type=document_type,
        source_format=parsed.source_format,
        status=DocumentStatus.processed,
        items_extracted=0,
    )
    db.add(document)
    db.flush()

    try:
        raw_records = _raw_records(document_type, parsed)
    except Exception as exc:  # LLM/network failures shouldn't crash the upload
        document.status = DocumentStatus.failed
        document.error_message = str(exc)
        db.commit()
        db.refresh(document)
        return document

    truncated = len(raw_records) > MAX_RECORDS_PER_DOCUMENT
    raw_records = raw_records[:MAX_RECORDS_PER_DOCUMENT]

    valid_count = 0
    for raw in raw_records:
        if not isinstance(raw, dict):
            continue
        if document_type == DocumentType.price_list:
            try:
                item = ExtractedPriceItem(**raw)
            except ValidationError:
                continue
            db.add(PriceListItem(document_id=document.id, **item.model_dump()))
        else:
            try:
                item = ExtractedQuoteItem(**raw)
            except ValidationError:
                continue
            db.add(QuoteLineItem(document_id=document.id, **item.model_dump()))
        valid_count += 1

    document.items_extracted = valid_count
    if valid_count == 0:
        document.status = DocumentStatus.failed
        document.error_message = document.error_message or "No valid records could be extracted."
    elif truncated:
        document.error_message = f"Extraction capped at {MAX_RECORDS_PER_DOCUMENT} records; the file had more."

    db.commit()
    db.refresh(document)
    return document
