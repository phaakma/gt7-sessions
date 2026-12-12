"""Build replay/index.html: the GT7 lap-replay app with the circuits registered in tools/tracks.json.

Usage:
  uv run --isolated --no-project --managed-python python -I tools/build_replay_app.py

Register a circuit first with tools/geo_fit.py. Then rebuild with this script.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

reg = json.load(open(os.path.join(HERE, "tracks.json"), encoding="utf-8"))
tpl = open(os.path.join(HERE, "replay_app_template.html"), encoding="utf-8").read()
html = tpl.replace("/*__TRACKS__*/null", json.dumps(reg, separators=(",", ":")))
os.makedirs(os.path.join(ROOT, "replay"), exist_ok=True)
out = os.path.join(ROOT, "replay", "index.html")
open(out, "w", encoding="utf-8").write(html)
print(f"wrote {out}: {', '.join(t['name'] for t in reg['tracks'])}")
