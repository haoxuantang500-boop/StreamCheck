"""Real-browser acceptance smoke test. Run from repo with python -m tests.ui_smoke."""

from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

from streamcheck import Case, analyze
from streamcheck.model import compact
from streamcheck.reports import example, html_report, verify_corpus
from streamcheck.server import create_server
from tests.events import chat, sse, tool


def exercise(page: Page, url: str, tmp: Path) -> None:
    page.set_default_timeout(5000)
    page.goto(url)
    el = page.locator
    expect(el("html")).to_have_attribute("lang", "en")
    expect(el("#name")).to_have_text("Parallel weather calls")
    expect(el("#badge")).to_have_text("Known failure demo")
    expect(el(".case-item.active .demo-tag")).to_have_text("Demo")
    expect(el(".demo-context")).to_contain_text("Demo · Known failure reproduced")
    expect(el(".demo-context")).to_contain_text("the missing tool call in this SGLang recording")
    expect(el("#diagnosis")).to_contain_text("Missing tool call #1")
    expect(el("#diagnosis")).to_contain_text("chunk 24")
    expect(el("#diagnosis")).to_contain_text("chunk 25")
    expect(el("#diagnosis")).to_contain_text("Chicago")
    el("#help").click()
    expect(el("#dialogTitle")).to_have_text("User guide")
    page.keyboard.press("Escape")
    expect(el(".call-row")).to_have_count(2)
    expect(el("#diagnosis")).to_contain_text("MISSING_CALL")
    expect(el("#bars .bar")).to_have_count(25)
    assert el("aside").bounding_box()["x"] == 0
    assert el("main").bounding_box()["x"] >= 200
    el(".original-call").click()
    expect(el("mark")).to_contain_text("Chicago")
    expect(el("mark")).not_to_contain_text("London")
    el('[data-entry="kernel-145"]').click()
    expect(el(".demo-context")).to_have_count(1)
    expect(el(".diagnosis")).to_have_count(3)
    el("#peers").click()
    expect(el(".peer")).to_have_count(2)
    el(".peer").last.click()
    expect(el("#badge")).to_contain_text("Passed")
    expect(el(".demo-context")).to_have_count(0)
    el("#search").fill("vllm")
    expect(el(".case-item")).to_have_count(2)
    el('[data-filter="failed"]').click()
    expect(el(".case-item")).to_have_count(1)
    el(".case-item").first.click()
    expect(el("#diagnosis")).to_contain_text("INVALID_ARGUMENTS")
    el("#experiment").click()
    expect(el(".cell")).to_have_count(57)
    expect(el(".cell.ok")).to_have_count(9)
    expect(el("#experimentStats")).to_contain_text("48 failed")
    el("#splits").click()
    expect(el(".cell.ok")).to_have_count(0)
    el('[data-experiment="48"]').click()
    expect(el("#current")).to_have_text("02")
    expect(el(".demo-context")).to_contain_text("vLLM recording")
    expect(el("#diagnosis")).to_contain_text("INVALID_ARGUMENTS")
    el("#experiment").click()
    el("#widths").click()
    el('[data-experiment="0"]').click()
    expect(el("#badge")).to_contain_text("Passed")
    el("#search").fill("")
    el('[data-filter="all"]').click()
    el('[data-entry="sglang-weather"]').click()
    el("#back").click()
    expect(el("#current")).to_have_text("24")
    expect(el("#diagnosis")).to_contain_text("Waiting")
    expect(el(".demo-context")).to_have_count(0)
    el("#next").click()
    expect(el(".demo-context")).to_have_count(1)
    el("#play").click()
    expect(el("#play")).to_have_attribute("aria-label", "Pause")
    el("#play").click()
    el("#chart").focus()
    page.keyboard.press("End")
    expect(el("#current")).to_have_text("25")
    el("#chunkInfo").click()
    expect(el("#dialogBody")).to_contain_text("5d")
    el("#prevChunk").click()
    expect(el("#dialogTitle")).to_contain_text("24")
    page.keyboard.press("Escape")
    el("#next").click()
    el(".call-row").last.click()
    expect(el(".expand-row")).to_contain_text("上海")
    el("#tab-events").click()
    expect(el(".event")).to_have_count(4)
    el(".event").first.click()
    expect(el("#current")).to_have_text("08")
    el("#tab-source").click()
    expect(el("mark")).to_have_count(1)
    el("#tab-compare").click()
    el("#export").click()
    with page.expect_download() as dl:
        el("#exportCase").click()
    case_path = tmp / "download.case.json"
    dl.value.save_as(case_path)
    result = analyze(Case.read(case_path))
    assert result.signature == (("MISSING_CALL", 0, 1, None),)
    assert result.plan.ends == example("sglang-weather").plan().ends
    el("#matrix").click()
    expect(el("[data-plan]")).to_have_count(6)
    for width in (320, 390, 768, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        assert el("#matrixList, [data-plan], [data-plan] > span").evaluate_all(
            "(cells) => cells.every(cell => cell.scrollWidth <= cell.clientWidth + 1)"
        ), width
    el('[data-plan="4"]').click()
    expect(el("#badge")).to_contain_text("Passed")
    expect(el("#current")).to_have_text("129")
    el("[data-entry='single-callback']").click()
    el("#configure").click()
    el("#shrink").click()
    expect(el("#chunks")).to_contain_text("01")
    expect(el("#diagnosis")).to_contain_text("MISSING_CALL")
    el("#configure").click()
    el("#strategy").select_option("chars")
    el("#width").fill("1")
    el("#apply").click()
    expect(el("#badge")).to_contain_text("Passed")
    el("#import").click()
    el("#file").set_input_files(case_path)
    expect(el("#caseName")).to_have_value("download.case.json")
    el("#run").click()
    expect(el("#diagnosis")).to_contain_text("MISSING_CALL")
    expect(el("#badge")).to_have_text("Missing call")
    expect(el(".demo-context, .case-item.active .demo-tag")).to_have_count(0)
    assert not page.title().startswith("Demo")
    el("#import").click()
    el("#raw").fill('{"name":"echo","arguments":{},"id":"stream"}')
    el("#expect").fill('[{"name":"echo","arguments":{},"id":"full"}]')
    el("#ignoreIds").check()
    el("#run").click()
    expect(el("#badge")).to_contain_text("Passed")
    el("#configure").click()
    expect(el("#ignoreIds")).to_be_checked()
    el("#ignoreIds").uncheck()
    el("#apply").click()
    expect(el("#diagnosis")).to_contain_text("ID_MISMATCH")
    el("#import").click()
    el("#caseName").fill("Numeric precision")
    precision = '{"name":"f","arguments":{"float":1.0,"integer":9007199254740993}}'
    el("#raw").fill(precision)
    el("#expect").fill("[" + precision + "]")
    el("#run").click()
    expect(el("#detail")).to_contain_text("9007199254740993")
    expect(el("#detail")).to_contain_text("1.0")
    el("#export").click()
    with page.expect_download() as dl:
        el("#exportCase").click()
    precision_case = tmp / "precision.case.json"
    dl.value.save_as(precision_case)
    assert analyze(Case.read(precision_case)).ok
    el("#import").click()
    el("#caseName").fill("Custom A")
    el("#raw").fill('{"name":"f","arguments":{"x":true}}')
    el("#expect").fill('[{"name":"f","arguments":{"x":1}}]')
    el("#run").click()
    expect(el("#diagnosis")).to_contain_text("ARGUMENT_TYPE")
    el("#import").click()
    el("#caseName").fill("Custom B")
    el("#raw").fill('{"name":"f","arguments":{"x":true}}')
    el("#expect").fill('{"x":1,"x":2}')
    el("#run").click()
    expect(el("#dialogError")).to_contain_text("duplicate JSON key")
    el("#sample").click()
    el("#run").click()
    expect(el("#badge")).to_contain_text("Passed")
    el("#export").click()
    with page.expect_download() as dl:
        el("#exportHtml").click()
    saved = tmp / "report.html"
    dl.value.save_as(saved)
    page.goto(saved.as_uri())
    expect(el("#name")).to_contain_text("Weather sample")
    expect(el("html")).to_have_attribute("lang", "en")
    expect(el("#import")).to_be_hidden()
    expect(el("#mode")).to_have_text("Offline report")
    el("#tab-source").click()
    expect(el(".source-view")).to_contain_text("Chicago")


def trace_field(page: Page) -> None:
    el = page.locator
    expect(el(".trace-value")).to_contain_text("3 fragments")
    el(".trace-value").click()
    expect(el(".trace-summary")).to_contain_text("/items/0/sku")
    expect(el("mark")).to_have_count(3)
    expect(el(".bar.traced")).to_have_count(3)
    expect(el("#traceJump")).to_have_text("Chunk #7")
    el("#traceNext").click()
    expect(el('mark[aria-current="true"]')).to_have_text("14")
    expect(el("#traceJump")).to_have_text("Chunk #20")
    el("#traceNext").click()
    expect(el("#traceNext")).to_be_disabled()
    expect(el("#traceJump")).to_have_text("Chunk #25")
    for width in (320, 390, 701, 980, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        assert el("main, .trace-header, .trace-controls").evaluate_all(
            "(els) => els.every(e => e.clientWidth + 1 >= e.scrollWidth)"
        ), width
    el("#traceBack").click()
    el("#traceJump").click()
    expect(el("#current")).to_have_text("20")
    expect(el(".bar.traced")).to_have_count(0)
    expect(el(".trace-controls")).to_have_count(0)


def scan_and_trace(page: Page, url: str, tmp: Path) -> None:
    page.goto(url)
    el = page.locator
    el('[data-entry="chat-split-value"]').click()
    expect(el(".demo-context")).to_contain_text("synthetic example")
    trace_field(page)
    el('[data-entry="responses-identity"]').click()
    expect(el("#diagnosis")).to_contain_text("ITEM_MISMATCH")
    expect(el("#diagnosis")).to_contain_text('Expected "call_A", received "call_B".')
    el('[data-entry="sglang-weather"]').click()
    el("#matrix").click()
    el("#scanSplits").click()
    expect(el(".scan-info")).to_contain_text("reference parser")
    el("#splitInput").fill("62")
    expect(el("#splitTicks")).to_contain_text("Inside a UTF-8 character")
    expect(el("#splitContext")).to_contain_text("e5")
    el("#cancel").click()
    el('[data-entry="single-callback"]').click()
    expect(el(".demo-context")).to_contain_text("fault simulation")
    el("#matrix").click()
    el("#scanSplits").click()
    expect(el("#scanBands button")).to_have_count(3)
    expect(el("#scanDelta")).to_contain_text("54 splits changed")
    expect(el("#splitInput")).to_have_value("66")
    el("#splitInput").fill("121")
    expect(el("#replaySplit")).to_be_disabled()
    el("#splitInput").fill("65")
    expect(el("#selectedVerdict")).to_contain_text("Missing call")
    el("#splitRange").press("ArrowRight")
    expect(el("#selectedVerdict")).to_contain_text("Passed")
    for width in (320, 360, 701, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        assert el("#dialogBody, #scanBands, .scan-bands button").evaluate_all(
            "(els) => els.every(e => e.clientWidth + 1 >= e.scrollWidth)"
        ), width
    with page.expect_download() as dl:
        el("#saveScan").click()
    saved = tmp / "scan.html"
    dl.value.save_as(saved)
    el("#replaySplit").click()
    expect(el("#badge")).to_contain_text("Passed")
    expect(el("#current")).to_have_text("02")
    page.goto(saved.as_uri())
    expect(el(".case-item")).to_have_count(1)
    el("#scanResults").click()
    expect(el("#saveScan")).to_have_count(0)
    el('[data-band="1"]').click()
    el("#replaySplit").click()
    expect(el("#badge")).to_contain_text("Passed")
    el("#scanResults").click()
    el("#wholeScan").click()
    expect(el("#badge")).to_contain_text("Missing call")
    expect(el("#current")).to_have_text("01")


def export_demo(page: Page, url: str, tmp: Path) -> None:
    page.goto(url)
    el = page.locator
    el("#export").click()
    with page.expect_download() as dl:
        el("#exportHtml").click()
    saved = tmp / "demo.html"
    dl.value.save_as(saved)
    page.goto(saved.as_uri())
    expect(el("#badge")).to_have_text("Known failure demo")
    expect(el(".case-item")).to_have_count(1)
    for width in (320, 653, 961, 1440):
        page.set_viewport_size({"width": width, "height": 770})
        el("#diagnosis").scroll_into_view_if_needed()
        expect(el(".demo-context")).to_be_in_viewport(ratio=1)
        expect(el(".diag-title")).to_contain_text("Missing tool call #1 · Chicago")
        assert el(".demo-context, .demo-result, .diag-copy, #badge, .case-text small").evaluate_all(
            "(els) => els.every(e => e.scrollWidth <= e.clientWidth + 1)"
        ), width
    el(".original-call").click()
    expect(el("mark")).to_contain_text("Chicago")


def long_trace(page: Page, tmp: Path) -> None:
    value = compact({"q": "x" * 76})
    case = sse(
        *(chat(tool(name="echo" if i == 0 else None, args=ch)) for i, ch in enumerate(value)),
        "[DONE]",
        expected=[{"name": "echo", "arguments": {"q": 1}}],
    )
    saved = tmp / "long-trace.html"
    saved.write_text(html_report([analyze(case)]), encoding="utf-8")
    page.goto(saved.as_uri())
    el = page.locator
    expect(el(".trace-value")).to_contain_text("78 fragments")
    el(".trace-value").click()
    expect(el(".source-view mark")).to_have_count(64)
    el("#traceIndex").fill("64")
    el("#traceIndex").press("Enter")
    expect(el("#traceIndex")).to_have_value("64")
    el("#traceNext").click()
    expect(el("#traceIndex")).to_have_value("65")
    expect(el(".source-view mark")).to_have_count(14)
    expect(el("mark[aria-current]")).to_have_text("x")
    el("#traceBack").click()
    expect(el("#traceIndex")).to_have_value("64")
    el("#traceIndex").fill("78")
    el("#traceIndex").press("Enter")
    expect(el("#traceNext")).to_be_disabled()
    expect(el("mark[aria-current]")).to_have_text(r"\"")


def check_archive(page: Page, tmp: Path) -> None:
    files = tmp / "all.html"
    results, errors = verify_corpus()
    assert not errors
    malicious = "</script><img src=x onerror=window.injection=1>"
    item = Case(
        json.dumps([{"name": malicious, "arguments": {"x": malicious}}]).encode(), malicious
    )
    files.write_text(html_report([*results, analyze(item)], demo=True), encoding="utf-8")
    requests = []
    page.on("request", lambda req: requests.append(req.url) if req.url.startswith("http") else None)
    page.goto(files.as_uri())
    expect(page.locator(".case-item")).to_have_count(len(results) + 1)
    expect(page.locator(".demo-tag")).to_have_count(sum(not result.ok for result in results))
    page.locator("#search").fill("onerror")
    page.locator(".case-item").click()
    expect(page.locator("#name")).to_have_text(malicious)
    assert page.locator("img").count() == 0
    page.locator("#search").fill("")
    page.get_by_text("Split argument value", exact=True).first.click()
    trace_field(page)
    page.get_by_text("Dropped second call", exact=True).first.click()
    page.locator("#scanResults").click()
    page.locator("#replaySplit").click()
    expect(page.locator("#badge")).to_contain_text("Passed")
    expect(page.locator(".demo-context")).to_have_count(0)
    page.locator("#scanResults").click()
    page.locator("#wholeScan").click()
    expect(page.locator(".demo-context")).to_contain_text("fault simulation")
    page.locator('[data-entry="run-0"]').click()
    for width in (1440, 1280, 1000, 820, 390, 360):
        page.set_viewport_size({"width": width, "height": 850})
        page.locator("#chart").wait_for()
        assert page.locator("main").evaluate("e => e.scrollWidth <= e.clientWidth + 1"), width
        assert page.locator("body").evaluate("e => e.scrollWidth <= innerWidth + 1"), width
        if width <= 960:
            page.locator("#menu").click()
            page.locator('[data-entry="run-1"]').click()
            expect(page.locator("#name")).to_have_text("Truncated arguments")
            page.locator("#menu").click()
            page.locator('[data-entry="run-0"]').click()
    assert not requests, requests


def main() -> None:
    with create_server() as server, tempfile.TemporaryDirectory() as folder:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    channel=os.getenv("STREAMCHECK_BROWSER") or None, headless=True
                )
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                url = f"http://127.0.0.1:{server.server_port}/"
                exercise(page, url, Path(folder))
                scan_and_trace(page, url, Path(folder))
                export_demo(page, url, Path(folder))
                long_trace(page, Path(folder))
                check_archive(page, Path(folder))
                browser.close()
                assert not errors, errors
                print(
                    "Browser smoke passed, including import, replay, export, offline and responsive views."
                )
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
