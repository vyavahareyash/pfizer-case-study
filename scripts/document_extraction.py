"""Extract rules, beliefs, facts, client questions and terms from the case PDFs with Gemini.

Every item must quote its page verbatim; items whose quote is not found on that page
are flagged UNVERIFIED so nothing invented reaches the Fact Book unnoticed.

Run from the repository root with:
    python scripts/document_extraction.py            # all documents
    python scripts/document_extraction.py 04         # only files starting with 04
"""

import json
import os
import re
import sys
import time
import unicodedata
import warnings
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel
from pypdf import PdfReader

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = REPO_ROOT / "case_details" / "documents"

# What each document is mainly for, per Reader's Guide §02 and §04.
DOC_FOCUS = {
    "01": "facts about the network and portfolio, the data dictionary, and the CFO's request and hypothesis",
    "02": "every rule with a number in it (windows, caps, margins, thresholds, approvals)",
    "03": "every rule with a number in it (timelines, RSL, service levels, penalties, approvals)",
    "04": "what each stakeholder believes and the evidence they gave",
    "05": "what each sender claims, complains about or asks for, with batch/invoice/quantity details",
    "06": "scorecard numbers and trends, and decisions or action items from the minutes",
}

SYSTEM_PROMPT = (
    "You are a discovery analyst on an Indian pharma trade-channel engagement (Project Sankalp). "
    "Extract items from the document into the schema. Be exhaustive: one item per distinct "
    "claim, number, rule, gap or term, not one per person or section. A 3-page document usually "
    "yields 30 to 60 items. Raise questions wherever people contradict each other or a number is "
    "asserted without evidence. Kinds: "
    "rule = a policy/contract rule, ideally with a number; "
    "belief = something a named person claims or believes (owner = that person and role); "
    "fact = a stated number or fact about the business; "
    "question = something only the client can answer, raised by gaps or contradictions in the text; "
    "term = an abbreviation or trade term a newcomer would not know. "
    "For every item, 'quote' MUST be copied verbatim from the given page (one sentence or table row, "
    "max 40 words) and 'page' must be the page it is on. Never paraphrase inside 'quote'. "
    "List pages that are noise (town halls, sustainability, boilerplate) in noise_pages."
)


class Item(BaseModel):
    kind: Literal["rule", "belief", "fact", "question", "term"]
    statement: str
    owner: str
    page: int
    quote: str


class Extraction(BaseModel):
    summary: str
    items: list[Item]
    noise_pages: list[int]


def read_pages(pdf_path: Path) -> list[str]:
    return [page.extract_text() or "" for page in PdfReader(pdf_path).pages]


def normalize(text: str) -> str:
    """Compare on letters and digits only: PDF text breaks lines, ligatures and spacing."""
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKC", text).lower())


def quote_found(quote: str, pages: list[str], page: int) -> bool:
    return (
        1 <= page <= len(pages)
        and bool(normalize(quote))
        and normalize(quote) in normalize(pages[page - 1])
    )


def extract(pdf_path: Path, client: genai.Client, model_name: str) -> dict:
    pages = read_pages(pdf_path)
    body = "\n\n".join(f"=== PAGE {i} ===\n{text}" for i, text in enumerate(pages, 1))
    focus = DOC_FOCUS.get(pdf_path.name[:2], "all kinds")
    response = client.models.generate_content(
        model=model_name,
        contents=f"Document: {pdf_path.name}\nFocus mostly on: {focus}\n\n{body}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=Extraction,
            temperature=0.1,
        ),
    )
    if not response.text:
        raise RuntimeError(f"Empty model response for {pdf_path.name}.")
    data = json.loads(response.text)
    for item in data["items"]:
        item["verified"] = quote_found(item["quote"], pages, item["page"])
    return data


def to_markdown(name: str, data: dict) -> str:
    lines = [f"# Extraction: {name}", "", data["summary"], ""]
    if data["noise_pages"]:
        lines += [f"Noise pages: {', '.join(map(str, data['noise_pages']))}", ""]
    for kind in ["rule", "belief", "fact", "question", "term"]:
        items = [i for i in data["items"] if i["kind"] == kind and i["verified"]]
        if items:
            lines += [
                f"## {kind.title()}s",
                "",
                "| Statement | Owner | Page | Quote |",
                "|---|---|---|---|",
            ]
            lines += [
                f'| {i["statement"]} | {i["owner"]} | p.{i["page"]} | "{i["quote"].strip(chr(34))}" |'.replace(
                    "\n", " "
                )
                for i in items
            ]
            lines.append("")
    unverified = [i for i in data["items"] if not i["verified"]]
    if unverified:
        lines += [
            "## UNVERIFIED (quote not found on the cited page; check before use)",
            "",
        ]
        lines += [
            f'- [{i["kind"]}] {i["statement"]} (p.{i["page"]}: "{i["quote"]}")'
            for i in unverified
        ]
    return "\n".join(lines).replace("\n\n\n", "\n\n").strip() + "\n"


def main() -> None:
    warnings.filterwarnings("ignore", category=UserWarning, module="google.genai")
    load_dotenv(REPO_ROOT / ".env")
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not set. Please add it to the repository .env file."
        )
    model_name = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
    client = genai.Client(api_key=api_key)

    prefix = sys.argv[1] if len(sys.argv) > 1 else ""
    for pdf_path in sorted(DOCS_DIR.glob(f"{prefix}*.pdf")):
        for attempt in range(3):
            try:
                data = extract(pdf_path, client, model_name)
                break
            except Exception as error:
                if attempt == 2:
                    raise RuntimeError(
                        f"Failed to extract {pdf_path.name} after 3 attempts."
                    ) from error
                print(
                    f"{pdf_path.name}: attempt {attempt + 1} failed ({error}), retrying"
                )
                time.sleep(5 * (attempt + 1))
        stem = pdf_path.with_suffix("")
        Path(f"{stem}.extract.json").write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        Path(f"{stem}.extract.md").write_text(
            to_markdown(pdf_path.name, data), encoding="utf-8"
        )
        verified = sum(i["verified"] for i in data["items"])
        print(
            f"{pdf_path.name}: {verified}/{len(data['items'])} items verified -> {stem.name}.extract.md"
        )


if __name__ == "__main__":
    main()
