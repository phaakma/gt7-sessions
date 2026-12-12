"""Write an annotated copy of a gt7-datalogger-lap file: the lap unchanged, plus an `annotations`
block (format gt7-lap-annotations) that the replay app draws on the track.

Usage:
  uv run --isolated --no-project --managed-python python -I tools/annotate_lap.py <lap.json> <annotations.json> <out.json>

The raw lap is never modified (raw/ is read-only). Section from_m/to_m and point dist_m are metres
along the lap's own samples.dist. Writing to an existing output replaces its annotations.
"""
import json
import sys

KINDS = {"incident", "brake", "throttle", "line", "info"}


def fail(msg):
    sys.exit(f"annotate_lap: {msg}")


def main(lap_path, spec_path, out_path):
    doc = json.load(open(lap_path, encoding="utf-8"))
    if doc.get("format") != "gt7-datalogger-lap":
        fail(f"{lap_path} is not a gt7-datalogger-lap file ({doc.get('format')})")
    spec = json.load(open(spec_path, encoding="utf-8"))
    if spec.get("format") != "gt7-lap-annotations":
        fail(f"{spec_path} is not a gt7-lap-annotations file")

    dist = doc["lap"]["samples"]["dist"]
    lo, hi = dist[0], dist[-1]
    ids = set()
    for s in spec.get("sections", []):
        if s["id"] in ids:
            fail(f"duplicate id {s['id']}")
        ids.add(s["id"])
        if not (lo - 1 <= s["from_m"] < s["to_m"] <= hi + 1):
            fail(f"section {s['id']}: {s['from_m']}–{s['to_m']} m is outside the lap ({lo:.0f}–{hi:.0f} m)")
        if s.get("kind", "info") not in KINDS:
            fail(f"section {s['id']}: unknown kind {s['kind']}")
    for p in spec.get("points", []):
        if p["id"] in ids:
            fail(f"duplicate id {p['id']}")
        ids.add(p["id"])
        if not (lo - 1 <= p["dist_m"] <= hi + 1):
            fail(f"point {p['id']}: {p['dist_m']} m is outside the lap")
        if p.get("section") and p["section"] not in {s["id"] for s in spec["sections"]}:
            fail(f"point {p['id']}: unknown section {p['section']}")
        if p.get("kind", "info") not in KINDS:
            fail(f"point {p['id']}: unknown kind {p['kind']}")

    doc["annotations"] = spec
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    lap = doc["lap"]
    print(f"wrote {out_path}: session {lap['session_id']} lap {lap['id']}, "
          f"{len(spec.get('sections', []))} sections, {len(spec.get('points', []))} points")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
