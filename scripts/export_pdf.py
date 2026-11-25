#!/usr/bin/env python3
"""Print an HTML deliverable (docs/*.html) to an A4 PDF next to it, with page numbers.

    uv run --with playwright python scripts/export_pdf.py docs/discovery_note.html
    uv run --with playwright python scripts/export_pdf.py docs/discovery_note.html --png   # also page-1 screenshot

Uses headless Chromium (`uv run --with playwright playwright install chromium` once). Page size and margins come
from the page's own @page CSS (docs/note.css).
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

FOOTER = (
    '<div style="width:100%;font:9px Inter,sans-serif;color:#85847e;padding:0 14mm;display:flex;'
    'justify-content:space-between"><span class="title"></span>'
    '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'
)


def main(html: Path, png: bool) -> None:
    pdf = html.with_suffix(".pdf")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 900, "height": 1200})
        page.goto(html.resolve().as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        if png:
            page.screenshot(path=str(html.with_suffix(".png")), full_page=True)
        # Fixed-page layouts (the 2-page submission notes) draw their own footer; flowing pages get ours.
        own_footer = page.locator(".pagefoot").count() > 0
        page.pdf(
            path=str(pdf),
            prefer_css_page_size=True,
            print_background=True,
            display_header_footer=not own_footer,
            header_template="<span></span>",
            footer_template=FOOTER,
        )
        browser.close()
    print(pdf)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), "--png" in sys.argv)
