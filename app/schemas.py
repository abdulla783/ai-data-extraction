from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import DocumentStatus, DocumentType, SourceFormat

MAX_TEXT_FIELD_LENGTH = 200


class ExtractedPriceItem(BaseModel):
    item_name: str = Field(min_length=1, max_length=MAX_TEXT_FIELD_LENGTH)
    category: str | None = Field(default=None, max_length=MAX_TEXT_FIELD_LENGTH)
    unit_type: str | None = Field(default=None, max_length=MAX_TEXT_FIELD_LENGTH)
    unit_price: float = Field(ge=0, le=1_000_000)
    supplier: str | None = Field(default=None, max_length=MAX_TEXT_FIELD_LENGTH)

    @field_validator("item_name", "category", "unit_type", "supplier", mode="before")
    @classmethod
    def _blank_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value


class ExtractedQuoteItem(BaseModel):
    customer_name: str | None = Field(default=None, max_length=MAX_TEXT_FIELD_LENGTH)
    description: str = Field(min_length=1, max_length=500)
    quantity: float = Field(default=1, ge=0, le=1_000_000)
    unit_cost: float = Field(default=0, ge=0, le=1_000_000)
    labor_cost: float = Field(default=0, ge=0, le=1_000_000)
    material_cost: float = Field(default=0, ge=0, le=1_000_000)
    line_total: float = Field(default=0, ge=0, le=1_000_000)

    @field_validator("customer_name", "description", mode="before")
    @classmethod
    def _blank_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    document_type: DocumentType
    source_format: SourceFormat
    status: DocumentStatus
    error_message: str | None
    items_extracted: int
    created_at: datetime


class PriceListItemOut(ExtractedPriceItem):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int


class QuoteLineItemOut(ExtractedQuoteItem):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int


class UploadResult(BaseModel):
    document: DocumentOut
    price_items: list[PriceListItemOut] = []
    quote_items: list[QuoteLineItemOut] = []
