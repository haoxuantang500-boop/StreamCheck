"""Loopback-only, stateless inspector. Inputs cannot specify code or filesystem paths."""

from __future__ import annotations

import contextlib
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from . import __version__
from .chunks import DEFAULT_MATRIX
from .engine import analyze, minimize
from .model import MAX_FILE, Case, Obj, loads, normalize, obj, string
from .reports import STATIC, dataset, entry, html_report, verify_corpus
from .sweep import scan, summarize

ASSETS = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
}
MAX_WEB_INPUT = 512 * 1024


def _json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode()


def _case(request: Obj) -> Case:
    if "caseText" in request:
        text = string(request["caseText"], "caseText").removeprefix("\ufeff")
        case = Case.from_dict(loads(text))
    else:
        case = Case.from_dict(obj(request.get("case"), "case"))
    if "expectedText" in request:
        case.expected = normalize(loads(string(request["expectedText"], "expectedText")))
    if len(case.data) > MAX_WEB_INPUT:
        raise ValueError("The browser accepts inputs up to 512 KiB. For larger files, use the CLI.")
    return case


def process(path: str, request: Obj) -> bytes:
    case = _case(request)
    options = obj(request.get("options", case.reproduction), "options")
    flags: Obj = {
        "ignore_ids": options.get("ignore_ids") is True,
        "require_baseline": options.get("require_baseline") is True,
    }
    if path == "/api/sweep" or (path == "/api/html" and request.get("scan") is True):
        if case.expected and len(_json(case.expected)) > 64 * 1024:
            raise ValueError(
                "The browser split scan accepts baselines up to 64 KiB. Use the CLI for larger baselines."
            )
        if path == "/api/sweep":
            return _json(summarize(scan(case, **flags)))
        # Each offline trial contains a standalone replay. Limit amplification
        # of user-supplied baselines or notes before building a report in memory.
        if len(_json(case.as_dict())) * len(case.data) > MAX_FILE:
            raise ValueError(
                "The offline scan would repeat too much case data. Export it from the CLI."
            )
        return html_report(list(scan(case, trace=True, **flags)), sweep=True).encode("utf-8")
    if path == "/api/matrix":
        if case.recording is not None:
            raise ValueError(
                "Recordings have fixed chunk boundaries. Switch to the reference parser first."
            )
        return _json(
            {
                "runs": [
                    analyze(case, spec, trace=False, **flags).report(trace=False)
                    for spec in DEFAULT_MATRIX
                ]
            }
        )
    result = analyze(case, **flags)
    if path == "/api/html":
        if "exampleId" in request:
            # A standalone export retains the label only if dataset() can
            # verify it against the bundled recording or example.
            case._example_id = string(request["exampleId"], "example ID")
        return html_report([result]).encode("utf-8")
    if path == "/api/minimize":
        if len(case.data) > 64 * 1024:
            raise ValueError("The browser can minimize inputs up to 64 KiB")
        best, trials = minimize(result, budget=36)
        return _json({"entry": entry(best, "custom"), "trials": trials})
    return _json(entry(result, "custom"))


class Handler(BaseHTTPRequestHandler):
    server_version = "StreamCheck/" + __version__
    sys_version = ""
    corpus = b""
    workers = threading.BoundedSemaphore(4)

    def setup(self) -> None:
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, format: str, *args: Any) -> None:
        # Do not log traffic or case contents.
        return

    def _send(
        self, status: int, content: bytes, mime: str = "application/json", download: bool = False
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; form-action 'none'",
        )
        if download:
            self.send_header(
                "Content-Disposition", 'attachment; filename="streamcheck-report.html"'
            )
        self.end_headers()
        self.wfile.write(content)

    def _local(self) -> bool:
        port = self.connection.getsockname()[1]
        host = self.headers.get("Host", "")
        if host not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return False
        return self.headers.get("Origin") in (None, f"http://{host}")

    def do_GET(self) -> None:
        if not self._local():
            self._send(403, b"{}")
            return
        if self.path == "/api/corpus":
            self._send(200, self.corpus)
        elif self.path in ASSETS:
            name, mime = ASSETS[self.path]
            self._send(200, (STATIC / name).read_bytes(), mime)
        else:
            self._send(404, b"{}")

    def do_POST(self) -> None:
        if not self._local():
            self._send(403, b"{}")
            return
        if self.path not in (
            "/api/analyze",
            "/api/matrix",
            "/api/minimize",
            "/api/html",
            "/api/sweep",
        ):
            self._send(404, b"{}")
            return
        if self.headers.get_content_type() != "application/json":
            self._send(415, b'{"error":"application/json required"}')
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_FILE:
            self._send(413, b'{"error":"invalid body size"}')
            return
        if not self.workers.acquire(blocking=False):
            self._send(429, b'{"error":"server busy"}')
            return
        try:
            raw = self.rfile.read(length)
            request = obj(loads(raw.decode("utf-8")), "request")
            payload = process(self.path, request)
        except (ValueError, RecursionError, OverflowError) as exc:
            self._send(400, _json({"error": str(exc)[:500]}))
            return
        finally:
            self.workers.release()
        html = self.path == "/api/html"
        self._send(200, payload, "text/html" if html else "application/json", html)


def create_server(port: int = 0) -> ThreadingHTTPServer:
    if not 0 <= port <= 65535:
        raise ValueError("invalid port")
    results, errors = verify_corpus()
    if errors:
        raise ValueError("corpus verification failed: " + "; ".join(errors.values()))
    Handler.corpus = _json(dataset(results, builtin=True))
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(port: int, open_browser: bool = False) -> None:
    with create_server(port) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(
            f"StreamCheck {__version__}  ·  {url}\nLocal replay is ready. Press Ctrl+C to stop the server.",
            flush=True,
        )
        if open_browser:
            webbrowser.open(url)
        with contextlib.suppress(KeyboardInterrupt):
            server.serve_forever()
