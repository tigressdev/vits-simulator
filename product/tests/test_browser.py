"""The interface in a real browser, on two telephones and a desk. Run with: pytest product/tests/test_browser.py -m e2e

Uses an installed Edge or Chrome, or Playwright's own Chromium. With SHOTS=folder it also keeps the pictures.
"""
import os
import threading
from pathlib import Path
from wsgiref.simple_server import make_server

import pytest

from product.__main__ import Quiet, Server
from product.api import game as G
from product.api.server import App
from product.localisation import words as W

from .conftest import INTERNAL, KEY, PORTUGUESE, finish
from .test_game import snapshot_of

sync = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.e2e
SHOTS = os.environ.get("SHOTS", "")


@pytest.fixture(scope="module")
def browser():
    with sync.sync_playwright() as p:
        for channel in ("msedge", "chrome", None):
            try:
                b = p.chromium.launch(channel=channel)
                break
            except sync.Error:
                continue
        else:
            pytest.skip("no browser here")
        yield b
        b.close()


@pytest.fixture
def house(tmp_path):
    app = App(KEY, tmp_path)
    server = make_server("127.0.0.1", 0, app, Server, Quiet)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield app, f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


def put(app, slot, w, meta):
    app.desk.store.write(slot, None, w, meta, G.card(w, meta))


class Page:
    def __init__(self, browser, url, width, height):
        self.context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=2 if width < 700 else 1, has_touch=width < 700, reduced_motion="reduce")
        self.page, self.url, self.errors, self.width = self.context.new_page(), url, [], width
        self.page.set_default_timeout(8000)
        self.page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))

    def enter(self):
        self.page.goto(self.url)
        status = self.page.evaluate("k => fetch('/api/session', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({key: k})}).then(r => r.status)", KEY)
        assert status == 200
        self.page.reload()

    def open(self, where, wait="main, .sheetpage"):
        self.page.evaluate("h => { location.hash = h }", where)
        self.page.wait_for_load_state("networkidle")
        self.page.wait_for_selector(wait)

    def check(self, name, full=False):
        """Nothing cut off, nothing untranslated, nothing broken."""
        page = self.page
        page.wait_for_timeout(150)
        assert page.evaluate("document.documentElement.scrollWidth") <= self.width, name
        text = page.inner_text("body")
        assert not PORTUGUESE.search(text) and not INTERNAL.search(text) and "undefined" not in text and "[object" not in text, (name, PORTUGUESE.findall(text)[:3], INTERNAL.findall(text)[:3])
        assert not page.evaluate("[...document.images].filter(i => i.complete && !i.naturalWidth).map(i => i.src)"), name
        small = page.evaluate("[...document.querySelectorAll('button, a.btn, .tabs a')].filter(b => b.offsetParent && !b.closest('.mini') && !b.classList.contains('link') && b.getBoundingClientRect().height < 40).map(b => b.textContent.slice(0, 30))")
        assert not small, (name, small)
        assert self.errors == [], (name, self.errors)
        if SHOTS:
            Path(SHOTS).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=f"{SHOTS}/{name}-{'mobile' if self.width < 700 else 'desktop'}.jpg", type="jpeg", quality=74, full_page=full)


SIZES = [(375, 667), (390, 844), (1280, 860)]


@pytest.mark.parametrize("size", SIZES, ids=lambda s: str(s[0]))
def test_from_the_door_to_a_decision(browser, house, size):
    app, url = house
    p = Page(browser, url, *size)
    page = p.page
    page.goto(url)
    p.check("01-welcome")
    assert "Last night the queen left Port-Lune on the last train." in page.inner_text("body")
    page.get_by_text("Begin a new life").click()
    page.fill("#key", KEY)
    page.keyboard.press("Enter")
    page.wait_for_selector(".castgrid")
    assert page.locator(".crest").count() == 5
    p.check("02-character-selection", full=True)
    page.locator(".casting", has_text="Eva").click()
    page.get_by_role("button", name="The workers’ charter").click()
    page.get_by_role("button", name="Begin as Eva").click()
    page.wait_for_selector(".game")
    p.check("03-eva-life")
    page.locator(".step").click()
    page.wait_for_selector(".when b:has-text('07:00')")
    page.locator(".act:visible").first.click()
    page.wait_for_selector(".outcome, .letter")
    p.check("03-eva-outcome")
    page.reload()
    page.wait_for_selector(".game")
    assert "06:00" not in page.inner_text(".when")
    assert p.errors == []


@pytest.mark.parametrize("size", SIZES[1:], ids=lambda s: str(s[0]))
def test_every_screen(browser, house, week, size):
    app, url = house
    put(app, 1, *week)
    put(app, 2, *snapshot_of("vit.iris", "autonomous", minutes=2880))
    w, meta = snapshot_of("vit.eva", "hybrid", scenario="council", minutes=1440)
    while not w.pending:
        G.command(w, meta, {"type": "advance", "minutes": 60})
    put(app, 3, w, meta)
    p = Page(browser, url, *size)
    p.enter()
    for where, name, full in [("person/vit.beatriz", "04-beatrice-profile", False), ("house/casa.valenca", "06-household-album", True), ("person/vit.raul", "07-relationship", True), ("republic", "09-republic", True), ("gazette", "10-gazette", True), ("summary", "11-weekly-summary", True), ("ties", "12-ties", False), ("houses", "13-houses", False), ("switch", "14-switch", False), ("life", "15-life", True)]:
        p.open(f"#/play/1/{where}")
        p.check(name, full)
    p.open("#/play/2/memories")
    p.check("05-iris-memories")
    p.open("#/play/3/life")
    p.page.wait_for_selector(".letter .option")        # it opens by itself
    p.check("08-player-decision")
    p.page.locator(".letter .option:not([disabled])").first.click()
    p.page.wait_for_selector(".outcome")
    for where, name in [("lab", "16-author-lab"), ("lab/person/vit.eva", "17-author-person"), ("lab/pair/vit.beatriz/vit.davi", "18-author-pair")]:
        p.open(f"#/play/1/{where}")
        p.check(name, True)
    for where, name in [("#/saves", "19-saved-games"), ("#/archive", "20-archive")]:
        p.open(where)
        p.check(name, True)


def test_every_profile_and_album_in_the_browser(browser, house, week):
    app, url = house
    put(app, 1, *week)
    p = Page(browser, url, 375, 667)
    p.enter()
    for k in [*W.PEOPLE, *W.HOUSES]:
        p.open(f"#/play/1/{'person' if k.startswith('vit') else 'house'}/{k}")
        p.page.wait_for_selector(f"main h1:has-text('{W.PEOPLE.get(k) or W.HOUSES[k]}')")
        p.check("profile")
        if k.startswith("vit") and k != "vit.eva":                  # the way to this person is there without scrolling
            box = p.page.get_by_role("button", name=f"Interact with {W.PEOPLE[k]}", exact=True).bounding_box()
            assert box and box["y"] >= 60 and box["y"] + box["height"] <= 667 - 62, (k, box)


def until(page, what):
    for _ in range(80):                        # the page forbids evaluated strings, so the waiting happens here
        if what():
            return
        page.wait_for_timeout(100)
    raise AssertionError("it did not happen")


@pytest.mark.parametrize("size", SIZES, ids=lambda s: str(s[0]))
def test_reaching_a_stranger_the_queue_and_the_city(browser, house, size):
    """Béatrice and Eva have never met. From Eva's page to a request, without waiting for an event."""
    app, url = house
    w, meta = snapshot_of("vit.beatriz", "hybrid", minutes=600)
    put(app, 1, w, meta)
    p = Page(browser, url, *size)
    page = p.page
    p.enter()
    p.open("#/play/1/person/vit.eva")
    p.check("21-profile-with-interact")
    page.get_by_role("button", name="Interact with Eva", exact=True).click()
    page.wait_for_selector(".ways")
    p.check("22-ways-to-meet-eva", True)
    assert "never met" in page.inner_text(".hero") and page.locator(".menu details").count() >= 12
    page.locator(".menu summary", has_text="Professional").click()
    assert "Requires an introduction" in page.locator(".menu details", has_text="Professional").inner_text()
    page.locator(".ways .option", has_text="Ask somebody").click()
    page.wait_for_selector(".sheet .option")
    p.check("23-who-could-introduce-them")
    page.locator(".sheet .option").first.click()
    page.wait_for_selector(".outcome, .letter")
    p.check("24-first-answer", True)
    p.open("#/play/1/city", ".map")
    p.check("25-city", True)
    for n in range(3):
        page.locator(".plus").nth(n).click()
        until(page, lambda: page.locator(".queue ol li").count() > n)
    p.open("#/play/1/life", ".queue")
    p.check("26-queue", True)
    names = lambda: page.locator(".queue ol li b").all_inner_texts()
    before = names()
    page.locator(".tool[aria-label^=Earlier]").last.click()
    until(page, lambda: names() != before)
    assert sorted(names()) == sorted(before)
    page.locator(".tool[aria-label^=Cancel]").last.click()
    until(page, lambda: len(names()) == len(before) - 1)
    page.get_by_role("button", name="See it through").first.click()
    until(page, lambda: len(names()) < len(before) - 1 or page.locator(".letter").count())
    p.check("27-queue-carried", True)


def test_the_menu_of_somebody_known(browser, house):
    from .test_agency import E, met
    app, url = house
    put(app, 1, *met())
    p = Page(browser, url, 390, 844)
    p.enter()
    p.open(f"#/play/1/interact/{E}", ".menu")
    for name in ("Social", "Romantic", "Professional"):
        p.page.locator(".menu summary", has_text=name).click()
        p.check(f"28-menu-{name.lower()}")
        part = p.page.locator(".menu details", has=p.page.locator("summary", has_text=name))
        part.scroll_into_view_if_needed()
        assert part.locator(".state").count() > 0
    p.check("29-menu-open", True)


def test_play_runs_and_another_window_is_noticed(browser, house):
    app, url = house
    put(app, 1, *snapshot_of("vit.eva", "autonomous"))
    p = Page(browser, url, 390, 844)
    p.enter()
    p.open("#/play/1/life", ".game")
    p.page.locator(".go").click()
    p.page.wait_for_selector(".when b:has-text('06:30')")
    p.page.locator(".go").click()
    p.page.wait_for_selector(".go[aria-label=Play]")
    with app.desk.lock:
        rev, w, meta = app.desk.store.read(1)
        app.desk.store.write(1, rev, w, meta, G.card(w, meta))
    p.page.locator(".step").click()
    p.page.wait_for_selector("#toast.on")
    assert "another window" in p.page.inner_text("#toast")
    p.page.locator(".step").click()
    p.page.wait_for_selector(".when b:has-text('07:30')")


def test_works_without_a_mouse(browser, house):
    _, url = house
    p = Page(browser, url, 1280, 860)
    p.page.goto(url)
    p.page.get_by_text("Begin a new life").focus()
    p.page.keyboard.press("Enter")
    p.page.wait_for_selector("#key")
    p.page.keyboard.type(KEY)
    p.page.keyboard.press("Enter")
    p.page.wait_for_selector(".castgrid")
    unnamed = p.page.evaluate("[...document.querySelectorAll('button, a, input')].filter(x => !(x.textContent.trim() || x.getAttribute('aria-label') || x.labels?.length)).length")
    assert unnamed == 0
