"""Evidence and invoice arithmetic validation for extraction candidates."""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

CENT = Decimal("0.01")
FIELDS = ("invoice_id", "date", "total")
PREFIXES = {"invoice_id": "Invoice:", "date": "Date:", "total": "Total:"}


@dataclass(frozen=True)
class Evidence:
    page: int
    line: int
    text: str


def currency(text):
    try:
        amount = Decimal(text)
        if not amount.is_finite() or not Decimal(0) <= amount <= Decimal("1000000000"):
            raise ValueError("amount must be finite and nonnegative")
        if amount != amount.quantize(CENT):
            raise ValueError("amount must be exact to cents")
        return amount.quantize(CENT)
    except (InvalidOperation, TypeError) as exc:
        raise ValueError("invalid currency amount") from exc


def evidence_matches(evidence, pages):
    if type(evidence.page) is not int or not 1 <= evidence.page <= len(pages):
        return False
    lines = pages[evidence.page - 1].splitlines()
    return (
        type(evidence.line) is int
        and 1 <= evidence.line <= len(lines)
        and lines[evidence.line - 1].strip() == evidence.text
    )


def review_invoice(fields, items, pages):
    reasons = []
    for name in FIELDS:
        record = fields.get(name)
        if record is None or not evidence_matches(record[1], pages):
            reasons.append(f"{name}: missing or unsupported evidence")
        elif not record[1].text.startswith(PREFIXES[name]) or (
            record[1].text.removeprefix(PREFIXES[name]).strip() != record[0]
        ):
            reasons.append(f"{name}: value absent from evidence")
    if reasons:
        return reasons
    try:
        if not re.fullmatch(r"[A-Za-z0-9-]{1,64}", fields["invoice_id"][0]):
            reasons.append("invoice_id: invalid identifier")
        if date.fromisoformat(fields["date"][0]).isoformat() != fields["date"][0]:
            reasons.append("date: expected ISO calendar date")
        total = currency(fields["total"][0])
        if not items:
            return [*reasons, "no line items found"]
        subtotal = Decimal(0)
        seen = set()
        for quantity, unit, line, evidence in items:
            if type(quantity) is not int or not 1 <= quantity <= 100000:
                raise ValueError("invalid quantity")
            if not evidence_matches(evidence, pages):
                reasons.append("line item missing source evidence")
            elif not evidence.text.startswith("Item:") or evidence.text[5:].split() != [
                str(quantity),
                unit,
                line,
            ]:
                reasons.append("line item values do not match source evidence")
            seen.add((evidence.page, evidence.line))
            extended = currency(line)
            if quantity * currency(unit) != extended:
                reasons.append("line item math mismatch")
            subtotal += extended
        if subtotal != total:
            reasons.append("invoice total mismatch")
        source_items = {
            (page, number)
            for page, text in enumerate(pages, 1)
            for number, line in enumerate(text.splitlines(), 1)
            if line.strip().startswith("Item:")
        }
        if source_items != seen or len(items) != len(seen):
            reasons.append("missing or duplicate line items")
    except ValueError as exc:
        reasons.append(str(exc))
    return reasons
