# Document Extraction and Review Assistant

Extract fields and line items from text-layer invoices, verify exact source lines and
decimal arithmetic, and generate a local review queue for unsupported or inconsistent
values. Evidence uses one-based page and extracted-text line numbers.

```powershell
python -m pip install -r requirements.txt
python -m unittest -v
python fixtures.py --output synthetic-invoices
python extract.py --fixtures synthetic-invoices --adapter mock_adapter:candidate --output report.json
```

The baseline expects labeled lines such as `Invoice: INV-001`, `Date: 2026-01-01`,
`Total: 10.00` and `Item: 2 5.00 10.00`. The demo has no taxes, discounts or OCR.
One of the synthetic invoices intentionally has inconsistent arithmetic.

An optional trusted local adapter receives a tuple of page texts and returns the same
field and item structures as the baseline. The CLI imports the module you name, so
use only code you trust. The included mock demonstrates the adapter contract and runs
without credentials or a model. The report compares field exact match and review rate
over the same invoices. These synthetic measures do not establish real invoice accuracy.

Keep private documents, model credentials and generated review reports out of Git.
