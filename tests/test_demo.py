"""The public site must only contain replayable, verified bundled examples."""

import json
import re

import pytest

from demo import build
from streamcheck.reports import catalog, demo_data, html_report, verify_corpus


def payload(html):
    item = re.search(r'<script id="archive" type="application/json">(.+?)</script>', html)
    assert item
    return json.loads(item[1])


def test_public_routes_are_unique_and_retain_the_offline_diagnoses():
    results, errors = verify_corpus()
    assert not errors
    hosted = payload(build.page())
    offline = payload(html_report(results, demo=True))
    assert hosted["publicDemo"] and "publicDemo" not in offline
    ids = [item["id"] for item in catalog()]
    assert [row["id"] for row in hosted["entries"]] == ids
    assert [row["report"] for row in hosted["entries"]] == [
        row["report"] for row in offline["entries"]
    ]
    routes = set(ids)
    for run in hosted["experiment"]:
        routes.add(run["entry"]["route"])
    for item in hosted["entries"]:
        for trial in item.get("scan", {}).get("trials", []):
            routes.add(trial["route"])
    assert len(routes) == len(ids) + 114 + 121
    assert {"sglang-parallel", "xlam/cuts/48", "single-callback/split/66", "kernel-145"} <= routes
    assert all(re.fullmatch(r"[a-z0-9/-]+", path) for path in routes)
    assert "publicDemo" not in demo_data(results, builtin=True)


def test_unexpected_diagnosis_stops_publication(monkeypatch, tmp_path):
    monkeypatch.setattr(build, "verify_corpus", lambda: ([], {0: "changed"}))
    with pytest.raises(ValueError, match="changed"):
        build.build(tmp_path)
    assert not list(tmp_path.iterdir())
