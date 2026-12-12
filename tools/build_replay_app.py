"""Build replay/index.html: the GT7 lap-replay app with the circuits registered in tools/tracks.json
and the car models from tools/ref/car_*.json embedded.

Usage:
  uv run --isolated --no-project --managed-python python -I tools/build_replay_app.py

Register a circuit first with tools/geo_fit.py; regenerate the cars with tools/make_car_models.py.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
reg = json.load(open(os.path.join(HERE, "tracks.json"), encoding="utf-8"))
models = {name: json.load(open(os.path.join(HERE, "ref", f"car_{name}.json"), encoding="utf-8"))
          for name in ("formula", "gt")}

tpl = open(os.path.join(HERE, "replay_app_template.html"), encoding="utf-8").read()
html = (tpl.replace("/*__TRACKS__*/null", json.dumps(reg, separators=(",", ":")))
           .replace("/*__MODELS__*/null", json.dumps(models, separators=(",", ":"))))
os.makedirs(os.path.join(ROOT, "replay"), exist_ok=True)
out = os.path.join(ROOT, "replay", "index.html")
open(out, "w", encoding="utf-8").write(html)
print(f"wrote {out}: {', '.join(t['name'] for t in reg['tracks'])}; cars "
      + ", ".join(f"{k} {v['size']}" for k, v in models.items()))
