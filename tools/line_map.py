"""Build an interactive line map (driven path for each lap) for one gt7-datalogger session export.

Usage:
  uv run --isolated --no-project --managed-python python -I tools/line_map.py <session_dir> <config.json> <out.html>

<session_dir> is a gt7-datalogger-session export folder (session.json, analysis.json, laps/).
<config.json> chooses the laps to colour and the close-up panels; see AGENTS.md.
"""
import bisect
import glob
import json
import os
import sys


def fmt(ms):
    m, s = divmod(ms / 1000, 60)
    return f"{int(m)}:{s:06.3f}"


def wheels_off(code):
    code = int(code)
    return sum(1 for k in range(4) if (code >> (4 * k)) & 0xF == 4)


def main(src, cfg_path, out):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    a = json.load(open(os.path.join(src, "analysis.json"), encoding="utf-8"))
    ref_n = a["reference"]["number"]

    laps = {}
    for p in sorted(glob.glob(os.path.join(src, "laps", "lap-*.json"))):
        L = json.load(open(p, encoding="utf-8"))["lap"]
        S = L["samples"]
        idx = range(0, len(S["dist"]), 3)  # 20 Hz is plenty for a map
        laps[L["number"]] = dict(
            time=L["time_ms"],
            x=[round(S["pos_x"][i], 2) for i in idx],
            y=[round(S["pos_z"][i], 2) for i in idx],
            d=[round(S["dist"][i], 1) for i in idx],
            v=[round(S["speed"][i], 1) for i in idx],
            thr=[round(S["throttle"][i]) for i in idx],
            brk=[round(S["brake"][i]) for i in idx],
            off=[wheels_off(S["surface"][i]) for i in idx],
        )

    # Colour slots: reference lap first, then up to two more; the rest are grey "other laps".
    highlight = [ref_n] + [n for n in cfg.get("highlight", []) if n != ref_n and n in laps]
    highlight = highlight[:3]
    meta = []
    for n in highlight + sorted(n for n in laps if n not in highlight):
        slot = highlight.index(n) + 1 if n in highlight else 0
        name = f"Lap {n}: " + ("best, " if n == ref_n else "") + fmt(laps[n]["time"])
        meta.append(dict(n=n, name=name, slot=slot))

    # Corner apexes and road-edge ticks, placed on the reference lap's path.
    R = laps[ref_n]

    def at(dist):
        return max(1, min(bisect.bisect_left(R["d"], dist), len(R["d"]) - 4))

    ref_lap = next(l for l in a["laps"] if l["number"] == ref_n)
    corners = []
    for c, C in zip(a["corners"], ref_lap["corners"]):
        i0, i1 = at(c["entry_m"]), at(c["exit_m"])
        h1 = (R["x"][i0 + 3] - R["x"][i0], R["y"][i0 + 3] - R["y"][i0])
        h2 = (R["x"][i1] - R["x"][i1 - 3], R["y"][i1] - R["y"][i1 - 3])
        sgn = 1 if h1[0] * h2[1] - h1[1] * h2[0] > 0 else -1  # which side is the inside
        ticks = []
        for key, dm in (("entry", c["entry_m"]), ("apex", c["apex_m"]), ("exit", c["exit_m"])):
            e = C.get("edges", {}).get(key)
            if not e:
                continue
            i = at(dm)
            hx, hy = R["x"][i + 1] - R["x"][i - 1], R["y"][i + 1] - R["y"][i - 1]
            m = (hx * hx + hy * hy) ** 0.5 or 1
            nx, ny = -hy / m * sgn, hx / m * sgn
            ticks.append([round(R["x"][i] + nx * e["inside_m"], 2), round(R["y"][i] + ny * e["inside_m"], 2),
                          round(R["x"][i] - nx * e["outside_m"], 2), round(R["y"][i] - ny * e["outside_m"], 2)])
        ia = at(c["apex_m"])
        corners.append(dict(n=c["n"], apex=[R["x"][ia], R["y"][ia]], apex_m=c["apex_m"], ticks=ticks))

    data = dict(ref=ref_n, meta=meta, laps=laps, corners=corners,
                title=cfg["title"], subtitle=cfg.get("subtitle", ""), panels=cfg.get("panels", []),
                table=cfg.get("table"), source=cfg.get("source", src))
    tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "line_map_template.html"), encoding="utf-8").read()
    html = tpl.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("<title></title>", "<title>" + cfg["title"].replace("<", "&lt;") + "</title>")
    open(out, "w", encoding="utf-8").write(html)
    print(f"wrote {out} ({len(html)//1024} KB), {len(laps)} laps, reference lap {ref_n}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
