import pytest

from app.llm.json_repair import parse_records


def test_parses_well_formed_json():
    raw = '{"records": [{"item_name": "Shingles", "unit_price": 38.5}]}'
    assert parse_records(raw) == [{"item_name": "Shingles", "unit_price": 38.5}]


def test_repairs_missing_closing_brace():
    raw = '{"records": [{"item_name": "Shingles", "unit_price": 38.5}]'
    assert parse_records(raw) == [{"item_name": "Shingles", "unit_price": 38.5}]


def test_repairs_stray_trailing_backslash():
    raw = '{"records": [{"item_name": "Shingles", "unit_price": 38.5}]}\\'
    assert parse_records(raw) == [{"item_name": "Shingles", "unit_price": 38.5}]


def test_trims_back_to_last_complete_object():
    raw = '{"records": [{"item_name": "Shingles", "unit_price": 38.5}, {"item_name": "Panel", "unit_pr'
    assert parse_records(raw) == [{"item_name": "Shingles", "unit_price": 38.5}]


def test_raises_when_unparseable():
    with pytest.raises(ValueError):
        parse_records("not json at all")
