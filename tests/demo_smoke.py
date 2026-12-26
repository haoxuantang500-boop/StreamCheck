"""Exercise the exact Pages artifact under a project subpath before deployment."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from playwright.sync_api import Page, Route, expect, sync_playwright

from demo.build import URL
from streamcheck.reports import catalog

SITE = Path("artifacts/site")


def exercise(page: Page) -> None:
    errors: list[str] = []
    unexpected: list[str] = []

    def serve(route: Route) -> None:
        if route.request.resource_type == "document" and route.request.url == URL:
            route.fulfill(path=SITE / "index.html", content_type="text/html")
        else:
            unexpected.append(route.request.url)
            route.abort()

    page.route("**/*", serve)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    # Test both outcomes without touching the developer's system clipboard.
    page.add_init_script("""Object.defineProperty(navigator, 'clipboard', {value: {
        async writeText(s) {
            if (window.blockCopy) throw new Error('Clipboard unavailable');
            window.copied = s;
        }
    }});""")
    page.set_default_timeout(5000)
    page.goto(URL)
    el = page.locator
    expect(el("#mode")).to_have_text("Interactive demo")
    expect(el("#repository")).to_have_attribute(
        "href", "https://github.com/haoxuantang500-boop/StreamCheck"
    )
    expect(el("#import")).to_be_hidden()
    expect(el("#configure")).to_be_hidden()
    expect(el("#name")).to_have_text("Parallel weather calls")
    expect(el(".demo-context")).to_contain_text("Known failure reproduced")
    expect(el(".case-item")).to_have_count(len(catalog()))
    data = json.loads(el("#archive").text_content() or "{}")
    assert all(
        row["id"] == spec["id"] for row, spec in zip(data["entries"], catalog(), strict=True)
    )
    assert len(data["experiment"]) == 114
    assert (SITE / "preview.png").is_file()
    assert sorted(p.name for p in SITE.iterdir()) == ["index.html", "preview.png"]

    def reopen(fragment: str) -> None:
        el("#share").click()
        link = page.evaluate("window.copied")
        assert link == URL + "#" + fragment, link
        page.goto(link)
        page.reload()
        expect(el("#share")).to_be_visible()

    el(".original-call").click()
    reopen("sglang-parallel?tab=source&origin=0")
    expect(el("mark")).to_contain_text("Chicago")
    expect(el("mark")).not_to_contain_text("London")
    el('[data-entry="chat-split-value"]').click()
    el(".trace-value").click()
    el("#traceNext").click()
    reopen("chat-split-value?tab=source&trace=0.1")
    expect(el("#traceJump")).to_have_text("Chunk #20")
    el("#traceJump").click()
    reopen("chat-split-value?chunk=20&tab=source")
    expect(el("#current")).to_have_text("20")

    el('[data-entry="vllm-truncated"]').click()
    el("#experiment").click()
    el("#splits").click()
    el('[data-experiment="48"]').click()
    reopen("xlam/cuts/48")
    expect(el("#current")).to_have_text("02")
    expect(el("#diagnosis")).to_contain_text("INVALID_ARGUMENTS")
    el("#experiment").click()
    el("#widths").click()
    el('[data-experiment="0"]').click()
    reopen("xlam/chars/1")
    expect(el("#badge")).to_have_text("Passed")

    el('[data-entry="single-callback"]').click()
    for cut in (65, 66):
        el("#scanResults").click()
        el("#splitInput").fill(str(cut))
        el("#replaySplit").click()
        reopen(f"single-callback/split/{cut}")
        expect(el("#badge")).to_have_text("Passed" if cut == 66 else "Known failure demo")
    el('[data-entry="kernel-145"]').click()
    el("#peers").click()
    el(".peer").last.click()
    expect(el("#name")).to_have_text("Separate calls · 1.46")
    expect(page).to_have_url(URL + "#kernel-146")
    page.go_back()
    expect(el("#name")).to_have_text("Merged calls · 1.45")
    page.go_forward()
    expect(el("#name")).to_have_text("Separate calls · 1.46")
    el("#export").click()
    expect(el("#exportHtml")).to_be_hidden()
    with page.expect_download() as dl:
        el("#exportCase").click()
    case = json.loads(dl.value.path().read_text())
    assert case["recording"]["version"] == "1.46.0"
    assert "route" not in case and "publicDemo" not in case

    page.evaluate("window.blockCopy = true")
    el("#share").click()
    expect(el("#replayUrl")).to_have_value(URL + "#kernel-146")
    page.keyboard.press("Escape")
    page.goto(URL + "#no-such-case?chunk=1")
    expect(el("#name")).to_have_text("Parallel weather calls")
    expect(el("#current")).to_have_text("25")
    expect(el("#toast")).to_contain_text("Unknown replay")
    for w in (320, 375, 390, 653, 701, 960, 961, 1200, 1440):
        page.set_viewport_size({"width": w, "height": 830})
        assert el("body, header, main, .title-row, .tabs, .demo-context").evaluate_all(
            "nodes => nodes.every(node => node.scrollWidth <= node.clientWidth + 1)"
        ), w
        expect(el("#share")).to_be_visible()
        expect(el("#repository")).to_be_visible()
    # All links in the published quick start must resolve to a real route.
    links = re.findall(re.escape(URL) + r"#([^)\s\"<>]+)", Path("README.md").read_text())
    assert links
    for link in links:
        page.goto(URL + "#" + link.replace("&amp;", "&"))
        page.reload()
        route = link.split("?")[0]
        active = next(
            (t["entry"]["id"] for t in data["experiment"] if t["entry"]["route"] == route),
            route.split("/")[0],
        )
        expect(el(".case-item.active")).to_have_attribute("data-entry", active)
        expect(el("#toast")).to_be_hidden()
    assert not unexpected, unexpected
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel=os.getenv("STREAMCHECK_BROWSER") or None)
        exercise(browser.new_page(viewport={"width": 1440, "height": 900}))
        browser.close()
    print(
        "Public demo passed. Deep links, history, downloads, keyboard and responsive layout verified."
    )
