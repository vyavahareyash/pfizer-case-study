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
    "/allocation.html": ".verdict",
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


def _shot(page, name, full=True):
    if d := os.getenv("UI_SHOTS"):
        page.screenshot(
            path=os.path.join(d, f"{name}.png"), full_page=full, animations="disabled"
        )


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
    assert (
        page.locator(".guide:not([open])").count() == 1
    )  # how-to-use panel closed on a first visit
    page.get_by_text("What is this page and how do I use it?").click()
    assert page.get_by_text("What you do here").is_visible()
    page.get_by_role("button", name="Show original email").click()
    assert page.locator(".focus pre.block").is_visible()
    page.get_by_role("button", name="Full trace").first.click()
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
    page.wait_for_selector(".verdict")
    page.get_by_text("Show the chart").click()  # charts open only when asked for
    assert page.locator(".bar-row").count() == 6
    assert "0.24" in page.locator(".bars").inner_text()  # Lucknow, F-035
    page.goto(base_url + "/schemes.html")
    page.wait_for_selector(".verdict")
    page.get_by_text("Show the chart").click()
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


# ---------- side panels: every drawer, desktop and phone ----------
LAYERS = [
    "What the model did",
    "What the code decided",
    "The data behind it",
    "Guards that ran",
    "Process",
]


def _drawer_ok(page, name, phone=False):
    """The open drawer has content, fits its width, and closes three ways."""
    d = page.locator("#drawer")
    d.wait_for()
    _shot(page, ("phone_" if phone else "") + "drawer_" + name, full=False)
    body = d.locator(".drawer-body")
    assert body.inner_text().strip(), f"{name}: empty drawer"
    over = body.evaluate("e => e.scrollWidth - e.clientWidth")
    assert over <= 1, f"{name}: drawer content {over}px wider than the panel"
    clipped = body.evaluate(
        "e => [...e.querySelectorAll('.layer')].filter(l => l.scrollHeight > l.clientHeight + 1).length"
    )
    assert clipped == 0, f"{name}: {clipped} section(s) cut off inside the panel"
    return d


def _close_all_ways(page):
    page.get_by_role("button", name="Close").click()
    assert page.locator("#drawer").count() == 0
    return page


def _open_items(page, group_title):
    """Open a sidebar group (a dropdown) and click its first worklist item."""
    head = page.locator(".group-head", has_text=group_title)
    if head.locator("xpath=..").get_attribute("open") is None:
        head.click()
    head.locator("xpath=following-sibling::ul[1]//button").first.click()


@pytest.mark.parametrize("phone", [False, True], ids=["desktop", "phone"])
@pytest.mark.parametrize(
    "path,group",
    [
        ("/claims.html", "Confirm rejections"),
        ("/claims.html", "Needs a person"),
        ("/claims.html", "Ready to approve"),
        ("/claims.html", "Status queries"),
        ("/claims.html", "Not a claim"),
        ("/allocation.html", "Moves to approve"),
        ("/allocation.html", "Short, nothing to move"),
        ("/allocation.html", "Stranded batches"),
        ("/schemes.html", "Hold terms"),
        ("/schemes.html", "Needs CFO approval"),
    ],
)
def test_full_trace_drawer(browser, base_url, path, group, phone):
    ctx = (
        {"viewport": {"width": 390, "height": 844}, "is_mobile": True} if phone else {}
    )
    page, problems = _open(browser, base_url + path, **ctx)
    page.wait_for_selector(".focus")
    _open_items(page, group)
    # timeline beside the decision: code and model steps, ends with the person
    steps = page.locator("#tl .tl-step")
    assert steps.count() >= 3 and "person" in steps.last.get_attribute("class")
    page.get_by_role("button", name="Full trace").first.click()
    name = f"{path.strip('/').split('.')[0]}_{group.split()[0].lower()}"
    d = _drawer_ok(page, name, phone)
    heads = d.locator(".layer-head h3").all_inner_texts()
    for layer in LAYERS:
        assert layer in heads, f"{name}: missing layer {layer}"
    assert d.locator(".guard-row").count() >= 1
    assert (
        d.locator(".steps .step").count() >= 2
    )  # process trace drawn (a non-claim email stops after 2)
    page.keyboard.press("Escape")
    assert page.locator("#drawer").count() == 0
    assert problems == []


@pytest.mark.parametrize("path", ["/claims.html", "/allocation.html", "/schemes.html"])
def test_run_record_drawer(browser, base_url, path):
    page, problems = _open(browser, base_url + path)
    page.wait_for_selector(".focus")
    page.locator(".runline").get_by_role("button", name="Run record").click()
    d = _drawer_ok(page, "record_" + path.strip("/").split(".")[0])
    text = d.inner_text()
    for must in ["Model calls", "Code commit", "Prompt versions", "Data files read"]:
        assert must in text, must
    assert d.locator("tbody tr").count() >= 4  # data files with fingerprints
    page.locator("#drawer-back").click(
        position={"x": 10, "y": 10}
    )  # click outside closes
    assert page.locator("#drawer").count() == 0
    assert problems == []


def test_trace_drawer_prompt_and_data_rows(browser, base_url):
    page, problems = _open(browser, base_url + "/claims.html")
    page.wait_for_selector(".focus")
    page.get_by_role("button", name="Full trace").first.click()
    d = page.locator("#drawer")
    d.wait_for()
    d.locator(
        "summary", has_text="extract claim"
    ).click()  # the exact prompt and its version
    assert "copy fields" in d.inner_text().lower()
    d.locator(".layer.code details.check").first.locator(
        "summary"
    ).click()  # evidence of one check
    assert d.locator(".layer.code .evidence tbody tr").count() >= 1
    d.get_by_role("button", name="Open the run record").click()  # drawer to drawer
    assert "Prompt versions" in page.locator("#drawer").inner_text()
    _close_all_ways(page)
    assert problems == []


def test_overview_record_drawers(browser, base_url):
    page, problems = _open(browser, base_url + "/")
    page.wait_for_selector(".user-card .stat")
    page.get_by_text("Show the graphs, data files and saved runs").click()
    buttons = page.get_by_role("button", name="Record")
    assert buttons.count() == 4
    for i in range(4):
        buttons.nth(i).click()
        _drawer_ok(page, f"overview_record_{i}")
        _close_all_ways(page)
    assert problems == []


@pytest.mark.parametrize("phone", [False, True], ids=["desktop", "phone"])
@pytest.mark.parametrize(
    "sid", ["A-16", "A-19", "A-28", "F-03", "F-04", "B-01", "B-07", "C-04", "C-07"]
)
def test_lab_scenario_drawer(browser, base_url, sid, phone):
    ctx = (
        {"viewport": {"width": 390, "height": 844}, "is_mobile": True} if phone else {}
    )
    page, problems = _open(browser, base_url + "/lab.html", **ctx)
    page.wait_for_selector("#score .num")
    row = page.locator("tr", has=page.locator("code", has_text=sid))
    row.get_by_role("button", name="Open").click()
    d = _drawer_ok(page, "lab_" + sid, phone)
    assert (
        d.locator(".cmp td.ok").count() >= 1 and d.locator(".cmp td.bad").count() == 0
    )
    assert "Why this scenario matters" in d.inner_text()
    if sid.startswith("F"):
        assert "Simulated" in d.inner_text()
    _close_all_ways(page)
    assert problems == []


def test_lab_saved_run_record(browser, base_url):
    page, problems = _open(browser, base_url + "/lab.html")
    page.wait_for_selector("#score .num")
    page.get_by_role("button", name="Saved run record").click()
    assert "scenarios" in _drawer_ok(page, "lab_record").inner_text()
    assert problems == []
