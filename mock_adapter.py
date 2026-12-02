"""An intentionally conservative example adapter for testing the comparison path."""

from extract import baseline


def candidate(pages):
    fields, items = baseline(pages)
    if len(items) > 1:
        fields.pop("total", None)
    return fields, items
