from abc import ABC, abstractmethod

from app.models import DocumentType


class LLMProvider(ABC):
    @abstractmethod
    def extract_records(self, document_type: DocumentType, text: str) -> list[dict]:
        """Extract structured records (matching ExtractedPriceItem or ExtractedQuoteItem
        fields, depending on document_type) from unstructured document text — used for
        PDFs only. Structured CSV/Excel input is handled deterministically by
        app.services.column_mapper instead, without going through an LLM at all."""
