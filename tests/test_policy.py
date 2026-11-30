"""The policy quotes shown under each check are word for word from the PDF page they cite."""

import re
import unicodedata
from functools import cache
from pathlib import Path

from fastapi.testclient import TestClient
from pypdf import PdfReader

import config
from app import app

ROOT = Path(__file__).resolve().parents[1]


def normalize(text: str) -> str:
    """Letters and digits only: PDF text breaks lines and spacing (as scripts/document_extraction.py)."""
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKC", text).lower())


@cache
def pages(doc: str) -> list[str]:
    (pdf,) = (ROOT / "case_details" / "documents").glob(f"{doc}_*.pdf")
    return [normalize(p.extract_text() or "") for p in PdfReader(pdf).pages]


def test_every_quote_is_on_its_page():
    for check, quotes in config.POLICY_QUOTES.items():
        for doc, page, section, quote in quotes:
            text = pages(doc)[page - 1]
            assert normalize(quote) in text, f"{check}: quote not on Doc {doc} p.{page}"
            assert normalize(section) in text, (
                f"{check}: section '{section}' not on Doc {doc} p.{page}"
            )


def test_document_titles_are_on_page_one():
    for doc, title in config.POLICY_DOCS.items():
        for part in filter(
            None, re.split(r" \(|\)$", title)
        ):  # title, and the code in brackets
            assert normalize(part) in pages(doc)[0], f"Doc {doc}: '{part}' not on p.1"


def test_quotes_are_keyed_by_real_check_names():
    code = "".join(p.read_text() for p in (ROOT / "agent").glob("*.py"))
    names = set(re.findall(r'_r\(\s*"(\w+)"', code))
    assert set(config.POLICY_QUOTES) <= names


def test_policy_api():
    p = TestClient(app).get("/api/policy").json()
    assert (
        p["quantity"][0]["section"] == "5.5 Quantity limit"
        and p["quantity"][0]["page"] == 3
        and p["quantity"][0]["doc_title"].startswith("Trade Terms")
    )
