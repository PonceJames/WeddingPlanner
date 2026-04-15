import re

import fitz  # PyMuPDF
import pdfplumber

# Matches prices like: $1,234.56  |  1234  |  1,500.00  |  $ 500
PRICE_PATTERN = re.compile(
    r"\$?\s*([\d]{1,3}(?:,\d{3})*(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)"
)


def _clean_price(raw: str) -> float | None:
    """Strip $, commas, whitespace and return float, or None if invalid."""
    cleaned = raw.replace(",", "").replace("$", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return None


def _extract_via_tables(pdf_path: str) -> list[dict]:
    """
    Use pdfplumber to extract structured tables.
    Treats the rightmost populated cell in each row as the price candidate
    and everything before it as the item name.
    """
    results = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if not row or len(row) < 2:
                        continue
                    non_empty = [c for c in row if c and c.strip()]
                    if len(non_empty) < 2:
                        continue
                    *name_parts, price_cell = non_empty
                    cost = _clean_price(price_cell)
                    if cost is None or cost <= 0:
                        continue
                    item_name = " ".join(name_parts).strip()
                    if not item_name:
                        continue
                    results.append({"item": item_name, "cost": cost})
    return results


def _extract_via_text(pdf_path: str) -> list[dict]:
    """
    Fallback: use PyMuPDF to extract raw text line by line and apply
    regex to find prices. The last numeric match on each line is the price;
    the rest of the line becomes the item name.
    """
    results = []
    doc = fitz.open(pdf_path)
    for page in doc:
        for line in page.get_text().splitlines():
            line = line.strip()
            if not line:
                continue
            matches = PRICE_PATTERN.findall(line)
            if not matches:
                continue
            raw_price = matches[-1]
            cost = _clean_price(raw_price)
            if cost is None or cost <= 0:
                continue
            # Remove all price tokens from the line to isolate the item name
            item_name = PRICE_PATTERN.sub("", line).strip(" -:$|,")
            if not item_name:
                continue
            results.append({"item": item_name, "cost": cost})
    doc.close()
    return results


def parse_pdf(pdf_path: str) -> list[dict]:
    """
    Master parser: tries table extraction first, falls back to text parsing.
    Returns list of {"item": str, "cost": float} dicts.
    Raises ValueError if no cost items are found.
    """
    items = _extract_via_tables(pdf_path)
    if not items:
        items = _extract_via_text(pdf_path)
    if not items:
        raise ValueError(
            "No cost items found. Make sure the PDF contains item names "
            "and numeric prices. Scanned image PDFs are not supported."
        )
    return items
