"""Write a small synthetic PDF corpus and its source-of-truth labels."""

import argparse
import json
from pathlib import Path

from reportlab.pdfgen import canvas

CASES = (
    ("INV-001", "2026-01-01", "10.00", ("2 5.00 10.00",)),
    ("INV-002", "2026-01-02", "16.00", ("2 5.00 10.00", "3 2.00 6.00")),
    ("INV-003", "2026-01-03", "15.00", ("2 5.00 10.00",)),
)


def generate(root):
    root.mkdir()
    labels = {}
    for invoice, date, total, items in CASES:
        filename = invoice + ".pdf"
        document = canvas.Canvas(str(root / filename), invariant=True)
        lines = [f"Invoice: {invoice}", f"Date: {date}", f"Total: {total}"]
        lines.extend(f"Item: {item}" for item in items)
        for index, line in enumerate(lines):
            document.drawString(72, 760 - index * 22, line)
        document.save()
        labels[filename] = {"invoice_id": invoice, "date": date, "total": total}
    (root / "labels.json").write_text(json.dumps(labels, indent=2) + "\n", encoding="utf-8")
    return labels


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    generate(args.output)
