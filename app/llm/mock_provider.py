"""
Deterministic stand-in for a real LLM call, used only for PDF text (CSV/Excel
never reaches an LLM provider — see app.services.column_mapper). Expects a
simple "Label: value | Label: value" line format matching
sample_data/price_list_sample.pdf, since robustly extracting fields from
arbitrary PDF layouts is exactly the part a real LLM call is meant to
replace — this mock only needs to prove the pipeline end to end without
spending on API calls.
"""

import re

from app.llm.base import LLMProvider
from app.models import DocumentType

PDF_LINE_RE = re.compile(r"([A-Za-z ]+):\s*([^|]+?)\s*(?:\||$)")


def _to_float(value, default=0.0) -> float:
    try:
        cleaned = str(value).replace("$", "").replace(",", "").strip()
        return float(cleaned)
    except (TypeError, ValueError):
        return default


def _parse_pdf_lines(text: str) -> list[dict[str, str]]:
    records = []
    for line in text.splitlines():
        if ":" not in line:
            continue
        fields = {}
        for match in PDF_LINE_RE.finditer(line):
            label = match.group(1).strip().lower()
            value = match.group(2).strip()
            fields[label] = value
        if fields:
            records.append(fields)
    return records


class MockLLMProvider(LLMProvider):
    def extract_records(self, document_type: DocumentType, text: str) -> list[dict]:
        raw_records = _parse_pdf_lines(text)
        records = []
        for raw in raw_records:
            if document_type == DocumentType.price_list:
                if "item" not in raw or "price" not in raw:
                    continue
                records.append(
                    {
                        "item_name": raw.get("item", ""),
                        "category": raw.get("category"),
                        "unit_type": raw.get("unit"),
                        "unit_price": _to_float(raw.get("price")),
                        "supplier": raw.get("supplier"),
                    }
                )
            else:
                if "description" not in raw:
                    continue
                records.append(
                    {
                        "customer_name": raw.get("customer"),
                        "description": raw.get("description", ""),
                        "quantity": _to_float(raw.get("qty"), default=1),
                        "unit_cost": _to_float(raw.get("unit cost")),
                        "labor_cost": _to_float(raw.get("labor")),
                        "material_cost": _to_float(raw.get("material")),
                        "line_total": _to_float(raw.get("total")),
                    }
                )
        return records
