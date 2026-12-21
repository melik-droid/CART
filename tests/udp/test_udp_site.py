import json

from cart.udp.agent import conversation
from cart.udp.site import SITE, build


def test_site_is_the_demo_marked_as_a_recording(tmp_path):
    build(tmp_path)
    assert {p.name for p in tmp_path.iterdir()} == {"index.html", "details.html", "demo.js", "recording.json"}
    for name in ("index.html", "details.html"):
        assert '<html lang="tr" data-recorded>' in (tmp_path / name).read_text(encoding="utf-8")


def test_recording_is_of_the_current_talk():
    events = json.loads((SITE / "recording.json").read_text(encoding="utf-8"))
    ready = [e for e in events if e["type"] == "ready"]
    assert ["".join(e["pieces"]) for e in ready] == conversation("simple")
    assert sum(e["type"] == "deliver" for e in events) == len(ready)
