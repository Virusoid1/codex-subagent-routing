"""Offline rendering of the synthetic routing demo with a fresh browser context."""

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from routing_eval import demo, html

playwright = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as runtime:
        channel = os.environ.get("ROUTING_TEST_CHANNEL")
        if channel not in (None, "msedge", "chrome"):
            raise ValueError("Use a supported local Chromium channel")
        try:
            instance = runtime.chromium.launch(headless=True, channel=channel)
        except playwright.Error as exc:
            if "Executable doesn't exist" in str(exc):
                pytest.skip("Install Chromium or select a local browser channel")
            raise
        yield instance
        instance.close()


@pytest.mark.parametrize("width", [1280, 375])
def test_five_views_and_keyboard(browser, tmp_path, width):
    sample = demo()
    summary = json.loads(sample["summary.json"])
    path = tmp_path / "report.html"
    path.write_text(sample["report.html"], encoding="utf8")
    with browser.new_context(
        offline=True, viewport={"width": width, "height": 900}
    ) as context:
        page = context.new_page()
        errors = []
        requests = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: requests.append(request.url))
        page.goto(path.as_uri())
        assert page.viewport_size and page.viewport_size["width"] == width
        assert (
            page.locator(".big").first.text_content()
            == f"{summary['policies']['Balanced']['accepted']} / 12"
        )
        page.get_by_label("Policy").select_option("Efficiency")
        assert (
            page.locator(".big").first.text_content()
            == f"{summary['policies']['Efficiency']['accepted']} / 12"
        )
        for idx in [1, 2, 3, 4, 0]:
            page.locator("nav button").nth(idx).press("Enter")
            assert (
                page.locator("nav button").nth(idx).get_attribute("aria-pressed")
                == "true"
            )
            assert page.locator("body").evaluate(
                "(b)=>b.scrollWidth<=window.innerWidth"
            )
            if idx == 1:
                assert "924" in page.locator("#content").inner_text()
                assert page.locator(".chart circle").count() == 5
                labels = page.locator(".chart [data-policy]").evaluate_all(
                    "(nodes)=>nodes.map(n=>n.getBBox()).map(b=>[b.y,b.y+b.height])"
                )
                assert len(labels) == 5
                intervals = sorted(labels)
                assert all(a[1] < b[0] for a, b in zip(intervals, intervals[1:]))
            if idx == 2:
                assert page.locator(".cell").count() == 36
                assert "B02-T-correction" in page.locator("#detail").inner_text()
                page.locator('[data-id="A02-H"]').press("Enter")
                assert "Rejected" in page.locator("#detail").inner_text()
            if idx == 3:
                assert "unresolved" in page.locator("#content").inner_text()
            if idx == 4:
                assert "lost a success" in page.locator("#content").inner_text()
        assert not errors
        assert all(url.startswith("file:") for url in requests)


def test_incomplete_and_untrusted_data(browser, tmp_path):
    payload = json.loads(demo(incomplete=True)["summary.json"])
    payload["families"]["A02"] = "</script><img src=x onerror=alert(1)>"
    path = tmp_path / "report.html"
    path.write_text(html(payload), encoding="utf8")
    with browser.new_context(offline=True) as context:
        page = context.new_page()
        page.goto(path.as_uri())
        assert "disputed" in page.locator("#warning").inner_text()
        assert page.locator(".big").nth(2).inner_text() == "Unknown"
        page.get_by_text("Rule review").click()
        assert "<img" in page.locator("#content").inner_text()
        assert not page.locator("img").count()
        path.write_text(
            html(payload).replace('id="data">', 'id="data">{invalid'), encoding="utf8"
        )
        page.reload()
        assert "could not be read" in page.locator("#content").inner_text()
