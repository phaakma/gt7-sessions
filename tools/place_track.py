"""Register a GT7 original (fictional) circuit for the lap-replay app at an arbitrary place.

Real circuits are fitted to OpenStreetMap with geo_fit.py. Circuits that don't exist are placed
instead: true scale, the same orientation convention as the fitted circuits (east = +pos_x,
north = -pos_z, so corners turn the right way), centred on a chosen point: in or near the circuit's themed home
region where there's open water (Lago Maggiore sits on Lake Maggiore), otherwise Lake Taupo,
the default. Writes the same registry entry as geo_fit.py, with
"placement": "arbitrary" and no "fit", into tools/tracks.json.
Then run tools/build_replay_app.py to rebuild replay/index.html.

Usage:
  uv run --isolated --no-project --managed-python --with numpy --with pyproj \
      python -I tools/place_track.py <lap.json> <track_name> [--analysis analysis.json] \
      [--layout "..."] [--at LAT,LON] [--rotate DEG]

  --at      centre of the circuit's bounding box, WGS84 degrees (default -38.80,175.93, Lake Taupo)
  --rotate  extra clockwise rotation in degrees (default 0)
  The UTM zone is taken from --at. Give each fictional circuit its own --at so they don't overlap.

Example (Lago Maggiore):
  ... tools/place_track.py raw/Lago-Maggiore_TT-Cup/gt7-lap-64.json "Autodrome Lago Maggiore" \
      --analysis raw/Lago-Maggiore_TT-Cup/gt7-session-18/analysis.json --layout "Full Course" --at 46.00,8.69
"""
import json
import math
import os
import sys

import numpy as np
from pyproj import Transformer

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_AT = (-38.80, 175.93)  # open water in Lake Taupo, clear of Motutaiko Island and an imagery seam to the west


def resample_closed(p, n):
    """Resample a closed polyline to n points evenly spaced by arc length."""
    q = np.vstack([p, p[:1]])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.column_stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])]), s[-1]


def main(argv):
    opts = {}
    for flag in ("--analysis", "--layout", "--at", "--rotate"):
        if flag in argv:
            i = argv.index(flag)
            opts[flag] = argv[i + 1]
            del argv[i:i + 2]
    lap_path, name = argv[:2]
    lat, lon = (map(float, opts["--at"].split(",")) if "--at" in opts else DEFAULT_AT)
    rot = float(opts.get("--rotate", 0))
    zone = int((lon + 180) // 6) + 1
    epsg = (32700 if lat < 0 else 32600) + zone

    L = json.load(open(lap_path, encoding="utf-8"))["lap"]
    S = L["samples"]
    gt = np.column_stack([S["pos_x"], S["pos_z"]])

    # GT7 -> local east/north metres (same handedness as the fitted circuits), rotated clockwise.
    mid = (gt.min(0) + gt.max(0)) / 2
    th = math.radians(rot)
    R = np.array([[math.cos(th), math.sin(th)], [-math.sin(th), math.cos(th)]])
    cx, cy = Transformer.from_crs(4326, epsg, always_xy=True).transform(lon, lat)
    utm_to_wm = Transformer.from_crs(epsg, 3857, always_xy=True)

    def gt_to_wm(xz):
        en = ((xz - mid) * [1, -1]) @ R.T + [cx, cy]
        return np.column_stack(utm_to_wm.transform(en[:, 0], en[:, 1]))

    # One affine GT7 -> Web Mercator over the track (+200 m), as geo_fit.py does.
    lo, hi = gt.min(0) - 200, gt.max(0) + 200
    gx, gz = np.meshgrid(np.linspace(lo[0], hi[0], 30), np.linspace(lo[1], hi[1], 30))
    grid = np.column_stack([gx.ravel(), gz.ravel()])
    wm = gt_to_wm(grid)
    X = np.column_stack([grid, np.ones(len(grid))])
    A, *_ = np.linalg.lstsq(X, wm, rcond=None)
    resid = np.hypot(*(X @ A - wm).T) * math.cos(math.radians(lat))
    print(f"centre {lat:.5f},{lon:.5f} (EPSG:{epsg}), rotation {rot} deg; "
          f"affine max residual {resid.max():.3f} m")

    q, _ = resample_closed(gt, int(np.hypot(*np.diff(gt, axis=0).T).sum() / 15))
    corners = []
    if "--analysis" in opts:
        a = json.load(open(opts["--analysis"], encoding="utf-8"))
        for cn in a["corners"]:
            k = min(int(np.searchsorted(S["dist"], cn["apex_m"])), len(S["dist"]) - 1)
            x, y = gt_to_wm(gt[k:k + 1])[0]
            corners.append({"n": cn["n"], "name": cn.get("name", f"Turn {cn['n']}"), "dir": cn.get("direction"),
                            "entry_m": cn["entry_m"], "apex_m": cn["apex_m"], "exit_m": cn["exit_m"],
                            "x": round(float(x), 2), "y": round(float(y), 2)})

    wm_path = gt_to_wm(gt[::30])
    out = os.path.join(HERE, "tracks.json")
    reg = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {"tracks": []}
    entry = {
        "name": name, "layout": opts.get("--layout", ""),
        "lap_length_m": round(float(S["dist"][-1]), 1),
        "affine_3857": [[round(float(v), 9) for v in row] for row in A.T],
        "extent_3857": [round(float(v), 1) for v in (*wm_path.min(0), *wm_path.max(0))],
        "outline_gt7": np.round(q, 1).tolist(), "corners": corners,
        "placement": "arbitrary",
        "similarity": {"utm_epsg": epsg, "mirror_x": False, "scale": 1.0, "rotation_deg": rot,
                       "centre_wgs84": [lat, lon], "lap_file": os.path.basename(lap_path)},
        "source": "",
    }
    reg["tracks"] = [tr for tr in reg["tracks"]
                     if (tr["name"], tr["layout"]) != (name, entry["layout"])] + [entry]
    json.dump(reg, open(out, "w", encoding="utf-8"), indent=1)
    print(f"saved {name} to {out} ({len(entry['outline_gt7'])} outline points, {len(corners)} corners)")


if __name__ == "__main__":
    main(sys.argv[1:])
