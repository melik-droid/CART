"""Builds the public copy of the demo: the same pages, playing back one recorded real run.

    python -m cart.udp.site [site/public]

The agents and the model cannot run on a static host. site/recording.json holds every event the
page received in a real run (simple_talk.json, ModernBERT large on a Mac). Record it again when the
talk or the events change. Deploy: see site/wrangler.jsonc.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from .web import HERE

SITE = Path(__file__).resolve().parents[3] / "site"
PAGES = {"web_page.html": "index.html", "web_details.html": "details.html"}
LIVE, RECORDED = '<html lang="tr">', '<html lang="tr" data-recorded>'


def build(out: Path, recording: Path = SITE / "recording.json") -> None:
    out.mkdir(parents=True, exist_ok=True)
    for source, name in PAGES.items():
        page = (HERE / source).read_text(encoding="utf-8")
        if page.count(LIVE) != 1:
            raise ValueError(f"{source}: cannot mark the page as a recording")
        page = page.replace(LIVE, RECORDED).replace("canlı demo</title>", "demo</title>")
        (out / name).write_text(page, encoding="utf-8")
    shutil.copy(HERE / "web_demo.js", out / "demo.js")
    shutil.copy(recording, out / "recording.json")


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else SITE / "public")
