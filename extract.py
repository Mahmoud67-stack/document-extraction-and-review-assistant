"""Extract and compare evidence-linked invoice predictions."""

import argparse
import importlib
import json
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from validation import FIELDS, PREFIXES, Evidence, review_invoice


def pages_from(path):
    if not 0 < path.stat().st_size <= 5_000_000:
        raise ValueError("PDF must be at most 5 MB")
    with path.open("rb") as handle:
        reader = PdfReader(handle)
        if reader.is_encrypted or not 1 <= len(reader.pages) <= 10:
            raise ValueError("expected 1 to 10 unencrypted pages")
        pages = [page.extract_text() or "" for page in reader.pages]
    if not any(text.strip() for text in pages) or sum(map(len, pages)) > 200_000:
        raise ValueError("expected extractable PDF text within the size limit")
    return pages


def baseline(pages):
    fields = {}
    items = []
    for page, data in enumerate(pages, 1):
        for line_number, raw in enumerate(data.splitlines(), 1):
            text = raw.strip()
            evidence = Evidence(page, line_number, text)
            for name, prefix in PREFIXES.items():
                if text.startswith(prefix) and name not in fields:
                    fields[name] = (text.removeprefix(prefix).strip(), evidence)
            if text.startswith("Item:"):
                parts = text[5:].split()
                if len(parts) == 3 and parts[0].isascii() and parts[0].isdigit():
                    items.append((int(parts[0]), parts[1], parts[2], evidence))
    return fields, items


def checked(pages, provider):
    try:
        fields, items = provider(tuple(pages))
        reasons = review_invoice(fields, items, pages)
        for name, prefix in PREFIXES.items():
            count = sum(row.strip().startswith(prefix) for p in pages for row in p.splitlines())
            if count != 1:
                reasons.append(f"{name}: expected one labeled value")
        return {
            "fields": {
                key: {"value": value, "page": ev.page, "line": ev.line}
                for key in FIELDS
                if key in fields
                for value, ev in [fields[key]]
            },
            "review": bool(reasons),
            "reasons": reasons,
        }
    except (ValueError, TypeError, AttributeError, KeyError, IndexError) as exc:
        return {"fields": {}, "review": True, "reasons": [type(exc).__name__]}


def evaluate(root, labels, adapters):
    if not labels:
        raise ValueError("manifest is empty")
    output = {}
    for name, adapter in adapters.items():
        correct = {field: 0 for field in FIELDS}
        review = []
        for filename, expected in sorted(labels.items()):
            if Path(filename).name != filename or not filename.endswith(".pdf"):
                raise ValueError("manifest entries must name local PDF files")
            path = root / filename
            if path.resolve().parent != root.resolve():
                raise ValueError("PDF path leaves fixture directory")
            try:
                result = checked(pages_from(path), adapter)
            except (ValueError, OSError, PdfReadError) as exc:
                result = {"fields": {}, "review": True, "reasons": [type(exc).__name__]}
            if result["review"]:
                review.append({"file": filename, **result})
            for field in FIELDS:
                correct[field] += result["fields"].get(field, {}).get("value") == expected[field]
        output[name] = {
            "field_exact_match": {field: n / len(labels) for field, n in correct.items()},
            "review_rate": len(review) / len(labels),
            "review_queue": review,
        }
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--adapter", help="Trusted local Python adapter as module:callable")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    adapters = {"baseline": baseline}
    if args.adapter:
        module, separator, attribute = args.adapter.partition(":")
        if not separator or not module or not attribute:
            parser.error("--adapter must be module:callable")
        adapters["candidate"] = getattr(importlib.import_module(module), attribute)
    labels = json.loads((args.fixtures / "labels.json").read_text(encoding="utf-8"))
    args.output.write_text(
        json.dumps(evaluate(args.fixtures, labels, adapters), indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
