"""Optional Chromium checks against offline, synthetic reports."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from subagent_usage import render
import test_subagent_usage as fixtures
from test_subagent_usage import context, response, run, write
from usage_data import make_report

playwright = pytest.importorskip(
    "playwright.sync_api", reason="Optional browser tests require playwright"
)
home = fixtures.home


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as runtime:
        try:
            instance = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            if "Executable doesn't exist" in str(exc):
                pytest.skip(
                    "Run python -m playwright install chromium for browser tests"
                )
            raise
        yield instance
        instance.close()


@pytest.fixture
def chart(home, tmp_path, browser):
    write(
        home,
        "root",
        [
            context(model="gpt-6-astra", effort="ultra"),
            response(thread="root", rid="root"),
        ],
    )
    write(
        home,
        "child",
        [
            context(model="gpt-6-sol", effort="high"),
            response(rid="a"),
            context(turn="next", model="gpt-6-sol", effort="medium"),
            response(turn="next", rid="b", tokens=200),
        ],
    )
    report = make_report(run(home), scope="all")
    path = tmp_path / "chart.html"
    path.write_text(render(report, "html"), encoding="utf-8")
    with browser.new_context(
        offline=True, accept_downloads=True, viewport={"width": 1280, "height": 1000}
    ) as session:
        page = session.new_page()
        errors, remote_requests = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "request",
            lambda request: (
                remote_requests.append(request.url)
                if request.url.startswith(("http:", "https:"))
                else None
            ),
        )
        page.goto(path.as_uri())
        page.locator("rect.segment").first.wait_for()
        yield page, report, path
        assert errors == []
        assert remote_requests == []


def heights(page):
    return page.locator("#usage-chart g[data-role]").evaluate_all(
        "groups => groups.map(g => [...g.querySelectorAll('rect')].reduce((sum, r) => sum + Number(r.getAttribute('height')), 0))"
    )


def test_counts_tokens_and_effort_toggle_preserve_real_heights(chart):
    page, _, _ = chart
    assert page.locator('g[data-role="root"] .segment').count() == 1
    assert page.locator('g[data-role="child"] .segment').count() == 2
    main, child = heights(page)
    assert child / main == pytest.approx(3)
    assert "3×" in page.locator("#comparison").inner_text()
    page.get_by_label("Show reasoning effort").check()
    assert page.locator('g[data-role="child"] .segment').count() == 3
    assert heights(page) == pytest.approx([main, child])
    page.get_by_label("Show reasoning effort").uncheck()
    assert page.locator('g[data-role="child"] .segment').count() == 2
    page.get_by_label("Measure").select_option("tokens")
    main, child = heights(page)
    assert child / main == pytest.approx(5)
    page.get_by_label("Measure").select_option("total-tokens")
    main, child = heights(page)
    assert child / main == pytest.approx(430 / 110)
    segment = page.locator('g[data-role="child"] rect[data-model="gpt-6-sol"]')
    segment.focus()
    assert "320 tokens" in page.locator("#segment-info").inner_text()
    assert "74.4%" in page.locator("#segment-info").inner_text()


def test_mobile_layout_and_svg_download(chart):
    page, _, _ = chart
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_function(
        "Number(document.querySelector('#usage-chart').getAttribute('viewBox').split(' ')[2]) < 400"
    )
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert page.locator('g[data-role="root"]').is_visible()
    assert page.locator('g[data-role="child"]').is_visible()
    with page.expect_download() as capture:
        page.get_by_role("button", name="Save chart as SVG").click()
    download = capture.value
    text = Path(download.path()).read_text(encoding="utf-8")
    assert "<svg" in text and "Main agents" in text and "gpt-6-sol" in text


def test_partial_unknown_and_explicit_scope_are_not_measured_zero(chart):
    page, report, path = chart
    report["coverage"]["status"] = "partial"
    report["by_model"].append(
        {**report["by_model"][0], "role": "unknown", "responses": 7}
    )
    path.write_text(render(report, "html"), encoding="utf-8")
    page.reload()
    assert "Partial data" in page.locator("#coverage").inner_text()
    assert "7 responses" in page.locator("#unclassified").inner_text()
    report["filters"]["scope"] = "child"
    report["by_model"] = [r for r in report["by_model"] if r["role"] == "child"]
    path.write_text(render(report, "html"), encoding="utf-8")
    page.reload()
    assert "Not included" in page.locator("#usage-chart").text_content()
    assert page.locator('[data-total-label="root"]').count() == 0


def test_empty_and_untrusted_labels_render_without_execution(chart):
    page, report, path = chart
    attack = "</script><script>window.INJECTED=true</script>"
    report["by_model"][0]["context_model"] = attack
    path.write_text(render(report, "html"), encoding="utf-8")
    page.reload()
    assert page.evaluate("window.INJECTED === undefined")
    assert attack in page.locator("#breakdown").inner_text()
    report["by_model"] = []
    report["by_role"] = []
    path.write_text(render(report, "html"), encoding="utf-8")
    page.reload()
    assert "No recorded usage" in page.locator("#breakdown").inner_text()
    assert page.locator("rect.segment").count() == 0


def test_unreadable_embedded_data_is_reported_not_a_blank_chart(chart):
    page, report, path = chart
    text = path.read_text(encoding="utf-8")
    marker = 'type="application/json">'
    start = text.index(marker) + len(marker)
    end = text.index("</script>", start)
    path.write_text(text[:start] + "{not json" + text[end:], encoding="utf-8")
    page.reload()
    coverage = page.locator("#coverage")
    assert "could not be read" in coverage.inner_text()
    assert "partial" in (coverage.get_attribute("class") or "")
    assert page.locator("rect.segment").count() == 0
    assert page.locator("#save-svg").is_disabled()
