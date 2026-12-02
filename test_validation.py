import unittest

from validation import Evidence, review_invoice


class InvoiceValidationTests(unittest.TestCase):
    def test_evidence_and_arithmetic(self):
        pages = ["Invoice: INV-001\nDate: 2026-01-01\nTotal: 10.00\nItem: 2 5.00 10.00"]
        fields = {
            "invoice_id": ("INV-001", Evidence(1, 1, "Invoice: INV-001")),
            "date": ("2026-01-01", Evidence(1, 2, "Date: 2026-01-01")),
            "total": ("10.00", Evidence(1, 3, "Total: 10.00")),
        }
        items = [(2, "5.00", "10.00", Evidence(1, 4, "Item: 2 5.00 10.00"))]
        self.assertEqual(review_invoice(fields, items, pages), [])
        self.assertIn(
            "line item math mismatch", review_invoice(fields, [(3, *items[0][1:])], pages)
        )

    def test_fabricated_evidence_is_sent_to_review(self):
        reasons = review_invoice({"total": ("10", Evidence(1, 1, "Total: 10"))}, [], ["Other"])
        self.assertIn("total: missing or unsupported evidence", reasons)
