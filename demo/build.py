"""Build the public replay from the verified, bundled examples only."""

from __future__ import annotations

import base64
import hashlib
import shutil
from pathlib import Path

from streamcheck.reports import STATIC, demo_data, render_archive, verify_corpus

URL = "https://haoxuantang500-boop.github.io/StreamCheck/"
TITLE = "StreamCheck · Interactive tool call debugger"
DESCRIPTION = (
    "Replay two parallel weather calls and see why only one reached the client. "
    "Compare SGLang, vLLM and Semantic Kernel recordings directly in your browser."
)


def page() -> str:
    results, errors = verify_corpus()
    if errors:
        raise ValueError(f"Unexpected diagnoses in the case library: {errors}")
    data = demo_data(results, builtin=True)
    data["publicDemo"] = True
    for run in data["experiment"]:
        run["entry"]["route"] = "xlam/" + run["spec"].replace(":", "/")
    for entry in data["entries"]:
        for offset, trial in enumerate(entry.get("scan", {}).get("trials", [])):
            trial["route"] = f"{entry['id']}/split/{offset}"

    # Only the bundled script may execute. Playback never contacts a model or API.
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    meta = f"""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{digest}'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
  <meta name="description" content="{DESCRIPTION}">
  <link rel="canonical" href="{URL}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="StreamCheck">
  <meta property="og:title" content="{TITLE}">
  <meta property="og:description" content="{DESCRIPTION}">
  <meta property="og:url" content="{URL}">
  <meta property="og:image" content="{URL}preview.png">
  <meta property="og:image:alt" content="StreamCheck identifies the missing Chicago call in an SGLang recording.">
  <meta name="twitter:card" content="summary_large_image">
  <title>{TITLE}</title>"""
    html = render_archive(data)
    start = html.index("<title>")
    end = html.index("</title>", start) + len("</title>")
    return html[:start] + meta + html[end:]


def build(folder: Path) -> None:
    html = page()
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(html, encoding="utf-8", newline="\n")
    shutil.copyfile(Path(__file__).with_name("preview.png"), folder / "preview.png")


if __name__ == "__main__":
    build(Path("artifacts/site"))
