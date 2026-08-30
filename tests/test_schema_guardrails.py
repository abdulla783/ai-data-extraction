import pytest
from pydantic import ValidationError

from app.schemas import ExtractedPriceItem, ExtractedQuoteItem


def test_negative_unit_price_rejected():
    with pytest.raises(ValidationError):
        ExtractedPriceItem(item_name="Shingles", unit_price=-10)


def test_unreasonably_large_unit_price_rejected():
    with pytest.raises(ValidationError):
        ExtractedPriceItem(item_name="Shingles", unit_price=10_000_000)


def test_blank_item_name_rejected():
    with pytest.raises(ValidationError):
        ExtractedPriceItem(item_name="   ", unit_price=10)


def test_negative_quote_costs_rejected():
    with pytest.raises(ValidationError):
        ExtractedQuoteItem(description="Roof repair", labor_cost=-500)


def test_valid_price_item_accepted():
    item = ExtractedPriceItem(item_name="Shingles", unit_price=38.5, supplier="ABC")
    assert item.unit_price == 38.5
