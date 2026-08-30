"""
Deterministic header-based extraction for already-structured CSV/Excel input.

Tabular data doesn't need a probabilistic model to tell it which column is
the price — that's a guess an LLM can get wrong (or silently drop rows on if
a file is larger than what fits in a prompt). Column names are matched
against keyword heuristics instead, and every row is processed, not just a
sample. The LLM is reserved for `pdf_extractor.py`, where the input really is
unstructured and needs real language understanding.
"""

from app.models import DocumentType

PRICE_COLUMN_PATTERNS = {
    "item_name": ["item", "product", "name", "description"],
    "category": ["category", "type"],
    "unit_type": ["unit", "uom"],
    "unit_price": ["price", "cost", "rate"],
    "supplier": ["supplier", "vendor", "manufacturer"],
}

QUOTE_COLUMN_PATTERNS = {
    "customer_name": ["customer", "client"],
    "description": ["description", "item", "service"],
    "quantity": ["qty", "quantity"],
    "unit_cost": ["unit cost", "unit price", "rate"],
    "labor_cost": ["labor", "labour"],
    "material_cost": ["material"],
    "line_total": ["total", "amount"],
}


def _map_columns(headers: list[str], patterns: dict[str, list[str]]) -> dict[str, str]:
    mapping = {}
    lower_headers = {h: h.lower() for h in headers}
    for target, keywords in patterns.items():
        for header, lower in lower_headers.items():
            if any(keyword in lower for keyword in keywords):
                mapping[target] = header
                break
    return mapping


def _to_float(value, default=0.0) -> float:
    try:
        cleaned = str(value).replace("$", "").replace(",", "").strip()
        return float(cleaned)
    except (TypeError, ValueError):
        return default


def extract_records(document_type: DocumentType, headers: list[str], rows: list[dict]) -> list[dict]:
    patterns = PRICE_COLUMN_PATTERNS if document_type == DocumentType.price_list else QUOTE_COLUMN_PATTERNS
    mapping = _map_columns(headers, patterns)

    records = []
    for row in rows:
        if document_type == DocumentType.price_list:
            if "item_name" not in mapping or "unit_price" not in mapping:
                continue
            records.append(
                {
                    "item_name": str(row.get(mapping["item_name"], "")).strip(),
                    "category": str(row[mapping["category"]]).strip() if "category" in mapping else None,
                    "unit_type": str(row[mapping["unit_type"]]).strip() if "unit_type" in mapping else None,
                    "unit_price": _to_float(row.get(mapping["unit_price"])),
                    "supplier": str(row[mapping["supplier"]]).strip() if "supplier" in mapping else None,
                }
            )
        else:
            if "description" not in mapping:
                continue
            records.append(
                {
                    "customer_name": str(row[mapping["customer_name"]]).strip()
                    if "customer_name" in mapping
                    else None,
                    "description": str(row.get(mapping["description"], "")).strip(),
                    "quantity": _to_float(row.get(mapping.get("quantity")), default=1),
                    "unit_cost": _to_float(row.get(mapping.get("unit_cost"))),
                    "labor_cost": _to_float(row.get(mapping.get("labor_cost"))),
                    "material_cost": _to_float(row.get(mapping.get("material_cost"))),
                    "line_total": _to_float(row.get(mapping.get("line_total"))),
                }
            )
    return records
