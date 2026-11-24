"""Browser tests: every screen in headless Chrome, failing on what DevTools would show (console errors, uncaught
exceptions, failed requests), plus the main clicks and the phone layout. Uses saved runs only: no model calls.

    uv run --with playwright --with uvicorn --with pytest --with httpx pytest tests/test_ui.py -q
    UI_SHOTS=/some/dir ...   also saves a screenshot of each screen (desktop and phone)

Skipped when Playwright or Chrome is missing, so the normal `pytest -q` is unaffected.
"""

import os
import socket
import threading
import time

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
uvicorn = pytest.importorskip("uvicorn")

from app import app

PAGES = ["/", "/claims.html", "/allocation.html", "/schemes.html", "/lab.html"]
READY = {  # an element that only exists once the page has drawn its data
    "/": ".user-card .stat",
    "/claims.html": ".verdict",
    "/allocation.html": ".bar-row",
    "/schemes.html": ".verdict",
    "/lab.html": "#score .num",
}
IGNORE = ("fonts.googleapis.com", "fonts.gstatic.com")  # offline font fallback is fine


@pytest.fixture(scope="module")
def base_url():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.1)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome", headless=True)
        except Exception as err:  # noqa: BLE001 — no Chrome on this machine
            pytest.skip(f"Chrome not available: {err}")
        yield b
        b.close()


def _open(browser, url, **ctx):
    """New page that records DevTools-style problems; returns (page, problems)."""
    page = browser.new_context(**ctx).new_page()
    problems = []
    page.on(
        "console", lambda m: m.type == "error" and problems.append(f"console: {m.text}")
    )
    page.on("pageerror", lambda e: problems.append(f"exception: {e}"))
    page.on(
        "response",
        lambda r: (
            r.status >= 400
            and not r.url.endswith("favicon.ico")
            and problems.append(f"{r.status} {r.url}")
        ),
    )
    page.on(
        "requestfailed",
        lambda r: (
            not any(d in r.url for d in IGNORE) and problems.append(f"failed: {r.url}")
        ),
    )
    page.goto(url)
    return page, problems


def _shot(page, name):
    if d := os.getenv("UI_SHOTS"):
        page.screenshot(path=os.path.join(d, f"{name}.png"), full_page=True)


@pytest.mark.parametrize("path", PAGES)
def test_screen_loads_clean(browser, base_url, path):
    page, problems = _open(browser, base_url + path)
    page.wait_for_selector(READY[path], timeout=20_000)
    page.wait_for_load_state("networkidle")
    _shot(page, "desktop" + path.replace("/", "_").replace(".html", ""))
    assert problems == []
    assert page.locator(".topbar .nav a.active").count() == 1


@pytest.mark.parametrize("path", PAGES)
def test_phone_layout_has_no_sideways_scroll(browser, base_url, path):
    page, problems = _open(
        browser, base_url + path, viewport={"width": 390, "height": 844}, is_mobile=True
    )
    page.wait_for_selector(READY[path], timeout=20_000)
    _shot(page, "phone" + path.replace("/", "_").replace(".html", ""))
    overflow = page.evaluate(
        "document.documentElement.scrollWidth - document.documentElement.clientWidth"
    )
    assert overflow <= 1, f"page is {overflow}px wider than the phone"
    assert problems == []


def test_claims_why_drawer_and_decision(browser, base_url):
    page, problems = _open(browser, base_url + "/claims.html")
    page.wait_for_selector(".verdict")
    assert (
        page.locator(".group-head h3")
        .first.inner_text()
        .startswith("Confirm rejections")
    )
    page.get_by_role("button", name="Why? See the trace").first.click()
    drawer = page.locator("#drawer")
    drawer.wait_for()
    assert (
        drawer.locator(".layer.model").count() == 1
        and drawer.locator(".layer.guard").count() == 1
    )
    assert drawer.locator(".layer.data tbody tr").count() > 0  # source rows shown
    drawer.get_by_role("button", name="Close").click()
    page.get_by_role("button", name="Confirm rejection").click()
    assert "Confirm rejection" in page.locator(".audit").inner_text()
    page.reload()  # kept in this browser
    page.wait_for_selector(".audit")
    page.get_by_role("button", name="Undo").click()
    assert problems == []


def test_allocation_and_schemes_show_the_fact_book_numbers(browser, base_url):
    page, problems = _open(browser, base_url + "/allocation.html")
    page.wait_for_selector(".bar-row")
    assert page.locator(".bar-row").count() == 6
    assert "0.24" in page.locator(".bars").inner_text()  # Lucknow, F-035
    page.goto(base_url + "/schemes.html")
    page.wait_for_selector(".verdict")
    assert "7.08%" in page.locator(".bars").inner_text()  # F-027
    assert problems == []


def test_lab_score_and_live_run(browser, base_url):
    page, problems = _open(browser, base_url + "/lab.html")
    page.wait_for_selector("#score .num")
    assert page.locator("#score .num").inner_text() == "53 / 53"
    page.get_by_label("Select B-06").check()  # code-only scenario: no model call
    page.get_by_role("button", name="Run selected").click()
    page.wait_for_selector("text=Ran 1 scenario live.", timeout=30_000)
    row = page.locator("tr", has=page.locator("code", has_text="B-06"))
    assert row.locator(".status").inner_text() == "PASS"
    row.get_by_role("button", name="Open").click()
    assert page.locator("#drawer .cmp td.ok").count() >= 2  # expected vs actual
    assert problems == []
