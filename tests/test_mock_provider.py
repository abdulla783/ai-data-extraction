from pathlib import Path

from app.llm.mock_provider import MockLLMProvider
from app.models import DocumentType
from app.services import column_mapper
from app.services.file_parser import parse_file

provider = MockLLMProvider()
SAMPLE_DIR = Path(__file__).parent.parent / "sample_data"


def test_price_list_csv_column_mapping():
    content = (SAMPLE_DIR / "price_list_sample.csv").read_bytes()
    parsed = parse_file("price_list_sample.csv", content)

    records = column_mapper.extract_records(DocumentType.price_list, parsed.headers, parsed.rows)

    assert len(records) == 8
    first = records[0]
    assert first["item_name"] == "Architectural Shingles"
    assert first["supplier"] == "ABC Roofing Supply"
    assert first["unit_price"] == 38.50


def test_quote_csv_column_mapping():
    content = (SAMPLE_DIR / "quote_sample.csv").read_bytes()
    parsed = parse_file("quote_sample.csv", content)

    records = column_mapper.extract_records(DocumentType.quote, parsed.headers, parsed.rows)

    assert len(records) == 4
    first = records[0]
    assert first["customer_name"] == "Karen Lindqvist"
    assert first["line_total"] == 13500


def test_price_list_pdf_extraction_via_mock_llm():
    content = (SAMPLE_DIR / "price_list_sample.pdf").read_bytes()
    parsed = parse_file("price_list_sample.pdf", content)

    records = provider.extract_records(DocumentType.price_list, parsed.text)

    assert len(records) == 5
    assert records[0]["item_name"] == "Architectural Shingles"
    assert records[0]["unit_price"] == 38.50
    assert records[0]["supplier"] == "ABC Roofing Supply"
