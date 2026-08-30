"""Regenerates sample_data/price_list_sample.pdf — a demo supplier price sheet
in the simple 'Label: value | Label: value' line format the mock LLM provider
parses (a real LLM handles arbitrary PDF layouts; the mock needs a fixed shape
to stay deterministic and free)."""

from pathlib import Path

from fpdf import FPDF

LINES = [
    "Item: Architectural Shingles | Category: Roofing | Unit: per bundle | Price: $38.50 | Supplier: ABC Roofing Supply",
    "Item: Standing Seam Metal Panel | Category: Roofing | Unit: per sqft | Price: $6.75 | Supplier: Northland Metal Co",
    "Item: Vinyl Siding Panel | Category: Siding | Unit: per sqft | Price: $3.20 | Supplier: Fargo Building Supply",
    "Item: Vinyl Double-Hung Window | Category: Windows | Unit: per unit | Price: $285.00 | Supplier: Prairie Window Wholesale",
    "Item: Ice and Water Shield | Category: Roofing | Unit: per roll | Price: $72.00 | Supplier: ABC Roofing Supply",
]


def generate():
    pdf = FPDF(format="A4")
    pdf.set_margins(15, 15, 15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    pdf.write(10, "Contractor Supply Co. - Price Sheet")
    pdf.ln(12)
    pdf.set_font("Helvetica", size=9)
    for line in LINES:
        pdf.write(6, line)
        pdf.ln(8)
    out_path = Path(__file__).parent / "price_list_sample.pdf"
    pdf.output(str(out_path))
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    generate()
