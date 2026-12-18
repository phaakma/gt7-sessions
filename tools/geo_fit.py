"""Register a real-world circuit for the lap-replay app.

Fits a GT7 lap's local (pos_x, pos_z) path to the circuit's OpenStreetMap centreline
(similarity transform: rotation, uniform scale, translation, optional mirror), then saves a
registry entry in tools/tracks.json:
  - affine_3857: GT7 (pos_x, pos_z) -> Web Mercator metres, used directly by the app
  - outline: the lap's GT7 path every ~15 m, used to recognise which track a loaded lap is on
  - corners: apex positions from an analysis export (optional)
Then run tools/build_replay_app.py to rebuild replay/index.html.

Usage:
  uv run --isolated --no-project --managed-python --with numpy --with scipy --with pyproj \
      python -I tools/geo_fit.py <lap.json> <osm.json> <osm_way_id> <track_name> <utm_epsg> \
      [--analysis analysis.json] [--layout "Full Course"]

<osm_way_id> is one closed way, or a comma-separated list of ways in driving order that join
end to end into the loop (OSM often splits a circuit into named segments). Each way is reversed
if needed to join the previous one.

Example (Gilles-Villeneuve, UTM 18N):
  ... tools/geo_fit.py raw/Gilles-Villeneuve_SF19/gt7-lap-22.json tools/ref/gilles-villeneuve_osm.json 136717490 \
      "Circuit Gilles-Villeneuve" 32618 --analysis raw/Gilles-Villeneuve_SF19/gt7-session-6-analysis.json
"""
import json
import os
import sys

import numpy as np
from pyproj import Transformer
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))


def resample_closed(p, n):
    """Resample a closed polyline to n points evenly spaced by arc length."""
    q = np.vstack([p, p[:1]])
    seg = np.hypot(*np.diff(q, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.column_stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])]), s[-1]


def umeyama(src, dst):
    """Least-squares similarity src -> dst (proper rotation only). Returns c, R, t."""
    ms, md = src.mean(0), dst.mean(0)
    a, b = src - ms, dst - md
    U, D, Vt = np.linalg.svd(b.T @ a / len(src))
    S = np.eye(2)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[1, 1] = -1
    R = U @ S @ Vt
    c = (D * np.diag(S)).sum() / a.var(0).sum()
    return c, R, md - c * R @ ms


def main(argv):
    opts = {}
    for flag in ("--analysis", "--layout"):
        if flag in argv:
            i = argv.index(flag)
            opts[flag] = argv[i + 1]
            del argv[i:i + 2]
    lap_path, osm_path, way_id, name, epsg = argv[:5]
    epsg = int(epsg)

    L = json.load(open(lap_path, encoding="utf-8"))["lap"]
    S = L["samples"]
    gt = np.column_stack([S["pos_x"], S["pos_z"]])

    osm = json.load(open(osm_path, encoding="utf-8"))
    ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}
    way_ids = [int(w) for w in way_id.split(",")]
    pts = []
    for n, wid in enumerate(way_ids):
        g = [(p["lon"], p["lat"]) for p in ways[wid]["geometry"]]
        if pts:
            if np.hypot(*np.subtract(g[-1], pts[-1])) < np.hypot(*np.subtract(g[0], pts[-1])):
                g = g[::-1]
            if np.hypot(*np.subtract(g[0], pts[-1])) > 1e-6:
                sys.exit(f"way {wid} does not join way {way_ids[n - 1]}")
            g = g[1:]
        elif len(way_ids) > 1:
            nxt = [(p["lon"], p["lat"]) for p in ways[way_ids[1]]["geometry"]]
            if min(np.hypot(*np.subtract(g[0], q)) for q in (nxt[0], nxt[-1])) < \
                    min(np.hypot(*np.subtract(g[-1], q)) for q in (nxt[0], nxt[-1])):
                g = g[::-1]
        pts += g
    to_utm = Transformer.from_crs(4326, epsg, always_xy=True)
    ox, oy = to_utm.transform([q[0] for q in pts], [q[1] for q in pts])
    ref = np.column_stack([ox, oy])
    if np.allclose(ref[0], ref[-1]):
        ref = ref[:-1]

    N = 800
    ref_r, ref_len = resample_closed(ref, N)
    dense, _ = resample_closed(ref, int(ref_len))  # ~1 m spacing for nearest-point search
    tree = cKDTree(dense)

    # Coarse search: mirror x direction x start offset, matched by arc length.
    best = None
    for mirror in (False, True):
        g = gt * ([-1, 1] if mirror else [1, 1])
        g_r, _ = resample_closed(g, N)
        for rev in (False, True):
            r = ref_r[::-1] if rev else ref_r
            for k in range(0, N, 2):
                dst = np.roll(r, -k, axis=0)
                c, R, t = umeyama(g_r, dst)
                rms = np.sqrt(((g_r @ (c * R).T + t - dst) ** 2).sum(1).mean())
                if best is None or rms < best[0]:
                    best = (rms, mirror, c, R, t)
    rms0, mirror, c, R, t = best
    print(f"coarse: mirror={mirror} scale={c:.4f} rms={rms0:.1f} m")

    # ICP refine: driven line vs nearest point on the centreline.
    flip = np.array([-1, 1]) if mirror else np.array([1, 1])
    g = gt[::3] * flip
    for _ in range(40):
        _, i = tree.query(g @ (c * R).T + t)
        c, R, t = umeyama(g, dense[i])
    d, _ = tree.query(g @ (c * R).T + t)
    rot = float(np.degrees(np.arctan2(R[1, 0], R[0, 0])))
    fit = {"lap_file": os.path.basename(lap_path), "osm_way": way_ids[0] if len(way_ids) == 1 else way_ids,
           "rms_m": round(float(np.sqrt((d ** 2).mean())), 2),
           "p95_m": round(float(np.percentile(d, 95)), 2), "max_m": round(float(d.max()), 2)}
    print(f"ICP: scale={c:.4f} rotation={rot:.2f} deg  distance to centreline: "
          f"rms={fit['rms_m']} m, p95={fit['p95_m']} m, max={fit['max_m']} m")

    # GT7 -> UTM -> Web Mercator, approximated by one affine over the track (checked below).
    utm_to_wm = Transformer.from_crs(epsg, 3857, always_xy=True)

    def gt_to_wm(xz):
        u = (xz * flip) @ (c * R).T + t
        return np.column_stack(utm_to_wm.transform(u[:, 0], u[:, 1]))

    lo, hi = gt.min(0) - 200, gt.max(0) + 200
    gx, gz = np.meshgrid(np.linspace(lo[0], hi[0], 30), np.linspace(lo[1], hi[1], 30))
    grid = np.column_stack([gx.ravel(), gz.ravel()])
    wm = gt_to_wm(grid)
    X = np.column_stack([grid, np.ones(len(grid))])
    A, *_ = np.linalg.lstsq(X, wm, rcond=None)  # 3x2
    # Residual in ground metres (Web Mercator metres / scale factor 1/cos(lat)).
    lat = np.radians(np.degrees(2 * np.arctan(np.exp(wm[:, 1].mean() / 6378137)) - np.pi / 2))
    resid = np.hypot(*(X @ A - wm).T) * np.cos(lat)
    print(f"affine to EPSG:3857: max residual {resid.max():.3f} m over the track extent + 200 m")

    # Outline for track recognition: GT7 path every ~15 m.
    q, length = resample_closed(gt, int(np.hypot(*np.diff(gt, axis=0).T).sum() / 15))
    outline = np.round(q, 1).tolist()

    corners = []
    if "--analysis" in opts:
        a = json.load(open(opts["--analysis"], encoding="utf-8"))
        for cn in a["corners"]:
            k = min(int(np.searchsorted(S["dist"], cn["apex_m"])), len(S["dist"]) - 1)
            x, y = gt_to_wm(gt[k:k + 1])[0]
            corners.append({"n": cn["n"], "name": cn["name"], "dir": cn.get("direction"),
                            "entry_m": cn["entry_m"], "apex_m": cn["apex_m"], "exit_m": cn["exit_m"],
                            "x": round(float(x), 2), "y": round(float(y), 2)})

    wm_path = gt_to_wm(gt[::30])
    out = os.path.join(HERE, "tracks.json")
    reg = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {"tracks": []}
    entry = {
        "name": name, "layout": opts.get("--layout", ""),
        "lap_length_m": round(float(S["dist"][-1]), 1),
        "affine_3857": [[round(float(v), 9) for v in row] for row in A.T],  # [[a,b,c],[d,e,f]]
        "extent_3857": [round(float(v), 1) for v in (*wm_path.min(0), *wm_path.max(0))],
        "outline_gt7": outline, "corners": corners,
        "similarity": {"utm_epsg": epsg, "mirror_x": bool(mirror), "scale": round(float(c), 5),
                       "rotation_deg": round(rot, 3)},
        "fit": fit,
        "source": "Track geometry © OpenStreetMap contributors (ODbL)",
    }
    reg["tracks"] = [tr for tr in reg["tracks"]
                     if (tr["name"], tr["layout"]) != (name, entry["layout"])] + [entry]
    json.dump(reg, open(out, "w", encoding="utf-8"), indent=1)
    print(f"saved {name} to {out} ({len(outline)} outline points, {len(corners)} corners)")


if __name__ == "__main__":
    main(sys.argv[1:])
