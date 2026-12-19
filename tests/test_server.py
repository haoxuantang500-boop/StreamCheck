import json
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
