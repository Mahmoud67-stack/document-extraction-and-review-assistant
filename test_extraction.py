import tempfile
import unittest
from pathlib import Path

from extract import baseline, checked, evaluate
from fixtures import generate
from mock_adapter import candidate
from validation import Evidence


class ExtractionTests(unittest.TestCase):
    def test_pdf_fixture_comparison_and_review_queue(self):
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent) / "fixture"
            labels = generate(root)
            metrics = evaluate(root, labels, {"baseline": baseline, "mock": candidate})
        self.assertEqual(metrics["baseline"]["field_exact_match"]["total"], 1)
        self.assertEqual(metrics["baseline"]["review_rate"], 1 / 3)
        self.assertEqual(metrics["mock"]["review_rate"], 2 / 3)
        self.assertEqual(metrics["baseline"]["review_queue"][0]["file"], "INV-003.pdf")

    def test_substring_and_repeated_field_cannot_pass_validation(self):
        pages = ["Invoice: INV-123\nDate: 2026-01-01\nTotal: 10.00\nItem: 2 5.00 10.00"]

        def fake(data):
            fields, items = baseline(data)
            fields["invoice_id"] = ("INV-12", Evidence(1, 1, "Invoice: INV-123"))
            return fields, items

        self.assertTrue(checked(pages, fake)["review"])
        self.assertTrue(checked([pages[0] + "\nTotal: 1.00"], baseline)["review"])
