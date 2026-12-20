import json
import re
import threading
from http.client import HTTPConnection

import pytest

from streamcheck.reports import catalog, example
from streamcheck.server import create_server, process


@pytest.fixture(scope="module")
def server():
    with create_server() as local:
        thread = threading.Thread(target=local.serve_forever, daemon=True)
        thread.start()
        try:
            yield local
        finally:
            local.shutdown()
            thread.join()


def request(server, path, method="GET", body=None, **headers):
    connection = HTTPConnection(*server.server_address, timeout=5)
    connection.request(method, path, body=body, headers=headers)
    response = connection.getresponse()
    data = response.read()
    connection.close()
    return response, data


def test_local_assets(server):
    assert server.server_address[0] == "127.0.0.1"
    for path in ("/", "/app.js", "/style.css", "/api/corpus"):
        response, data = request(server, path)
        assert response.status == 200
        assert "no-store" in response.headers["Cache-Control"]
        assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
        assert len(data) > 100
    assert len(json.loads(data)["entries"]) == len(catalog())
    assert request(server, "/../pyproject.toml")[0].status == 404


def test_demo_status_describes_the_example_without_changing_the_verdict(server):
    data = json.loads(request(server, "/api/corpus")[1])
    for row, spec in zip(data["entries"], catalog(), strict=True):
        assert row.get("demo") == (spec["category"] if spec["codes"] else None)
        assert row["report"]["ok"] == (not spec["codes"])
        assert "demo" not in row["case"] and "demo" not in row["report"]
    for trial in data["experiment"]:
        row = trial["entry"]
        assert row.get("demo") == (None if row["report"]["ok"] else "recorded")


def test_demo_export_requires_the_original_case_and_an_explicit_reference(server):
    def export(item, **extra):
        text = process("/api/html", {"case": item, **extra}).decode()
        payload = re.search(
            r'<script id="archive" type="application/json">(.+?)</script>', text, re.S
        )
        assert payload
        return json.loads(payload[1])["entries"][0]

    corpus = json.loads(request(server, "/api/corpus")[1])
    example_row = corpus["entries"][0]
    original, key = example_row["case"], example_row["id"]
    assert export(original, exampleId=key)["demo"] == "recorded"
    assert "demo" not in export(original)
    assert "demo" not in export(original, exampleId="unknown")
    # Same name, recording and error code. A different baseline is a new check.
    modified = export(
        original,
        exampleId=key,
        expectedText=json.dumps(
            [
                {"name": "get_weather", "arguments": {"city": "London"}},
                {"name": "get_weather", "arguments": {"city": "Paris"}},
            ]
        ),
    )
    assert modified["report"]["findings"][0]["code"] == "MISSING_CALL"
    assert "demo" not in modified
    trial = next(t["entry"] for t in corpus["experiment"] if not t["entry"]["report"]["ok"])
    assert export(trial["case"], exampleId=trial["id"])["demo"] == "recorded"
    assert "demo" not in export(trial["case"], exampleId="experiment-0")


def test_import_cannot_claim_a_demo_label():
    item = example("chat-missing").as_dict()
    item["source"] = {"category": "fixture", "demo": True, "exampleId": "chat-missing"}
    data = json.loads(process("/api/analyze", {"case": item}))
    assert not data["report"]["ok"]
    assert "demo" not in data
    for key in ("demo", "_example_id"):
        with pytest.raises(ValueError, match="unknown case fields"):
            process("/api/analyze", {"case": {**item, key: "chat-missing"}})


def test_server_guards_and_bad_inputs(server):
    assert request(server, "/", Host="other.invalid")[0].status == 403
    assert request(server, "/api/analyze", "POST", Origin="https://invalid")[0].status == 403
    assert request(server, "/api/analyze", "POST", body="{}")[0].status == 415
    headers = {"Content-Type": "application/json"}
    assert request(server, "/api/script", "POST", body="{}", **headers)[0].status == 404
    assert request(server, "/api/analyze", "POST", body="", **headers)[0].status == 413
    for data in (
        b"{",
        b"null",
        b"{}",
        b"\x80",
        b'{"case":{"schema":"streamcheck/1","input":"a","script":"abc.py"}}',
    ):
        assert request(server, "/api/analyze", "POST", body=data, **headers)[0].status == 400


def test_server_exercises_roundtrip(server):
    raw = {"case": example("single-callback").as_dict()}
    for path in ("analyze", "matrix", "minimize", "html"):
        response, body = request(
            server, "/api/" + path, "POST", json.dumps(raw), **{"Content-Type": "application/json"}
        )
        assert response.status == 200
        if path == "html":
            assert "attachment" in response.headers["Content-Disposition"]
            assert b"MISSING_CALL" in body
        elif path == "matrix":
            assert len(json.loads(body)["runs"]) == 6
        elif path == "minimize":
            assert json.loads(body)["entry"]["report"]["chunks"] == 1
        else:
            assert json.loads(body)["report"]["findings"][0]["code"] == "MISSING_CALL"


def test_explicit_expected_text_and_pinned_limits():
    item = example("chat-missing").as_dict()
    data = json.loads(process("/api/analyze", {"case": item, "expectedText": "[]"}))
    assert data["report"]["findings"][0]["code"] == "EXTRA_CALL"
    with pytest.raises(ValueError):
        process("/api/matrix", {"case": example("sglang-weather").as_dict()})
    with pytest.raises(ValueError):
        process(
            "/api/analyze", {"case": {"schema": "streamcheck/1", "input": "a" * (512 * 1024 + 1)}}
        )


def test_case_file_import_does_not_normalize_duplicate_keys():
    raw = '{"schema":"streamcheck/1","input":"[]","input":"x"}'
    with pytest.raises(ValueError, match="duplicate JSON key"):
        process("/api/analyze", {"caseText": raw})
    assert json.loads(
        process("/api/analyze", {"caseText": '\ufeff{"schema":"streamcheck/1","input":"[]"}'})
    )["report"]["ok"]


def test_ui_option_overrides_and_round_trip():
    case = {
        "schema": "streamcheck/1",
        "input": '{"name":"f","id":"actual","arguments":{}}',
        "expected": [{"name": "f", "id": "expected", "arguments": {}}],
    }
    strict = json.loads(process("/api/analyze", {"case": case}))
    assert strict["report"]["findings"][0]["code"] == "ID_MISMATCH"
    checked = json.loads(process("/api/analyze", {"case": case, "options": {"ignore_ids": True}}))
    assert checked["report"]["ok"]
    assert checked["case"]["reproduction"]["ignore_ids"]
    assert json.loads(process("/api/analyze", {"case": checked["case"]}))["report"]["ok"]
    stream = example("chat-missing").as_dict()
    del stream["expected"]
    required = json.loads(
        process("/api/analyze", {"case": stream, "options": {"require_baseline": True}})
    )
    assert required["report"]["findings"][-1]["code"] == "BASELINE_REQUIRED"
