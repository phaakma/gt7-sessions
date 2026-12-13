---
name: gt7-lap-compare
description: Compare two Gran Turismo 7 laps recorded by gt7-datalogger (two gt7-datalogger-lap JSON files) and produce one gt7-lap-comparison JSON file holding both laps plus the analysis (sections, points of interest, commentary) that the GT7 replay app draws on the track as polygons, markers and bookmarks. Use when asked to compare, analyse or annotate two laps, or to build a comparison file for the replay app.
---

# GT7 lap comparison

You are given two lap files exported by gt7-datalogger (https://github.com/jbhoorasingh/gt7-datalogger): **my lap** (the one to improve) and a **reference lap** (usually faster). You produce:

1. **`<name>_comparison.json`**: a `gt7-lap-comparison` file holding both lap documents unchanged plus an `annotations` block. The replay app loads it in one go: my lap becomes the main car with the analysis drawn on its path, and the reference lap becomes the shadow car.
2. A short written summary in your reply: the gap, the three biggest losses, and the next actions.

If the user doesn't say which lap is theirs, take the slower one as **my lap** and say so.

## You must use code execution

Each lap file is about 2 MB, with 60 Hz samples, and the output is about 3.5 MB. **Never type sample data or the output file by hand.** Load the files and write the output with Python (ChatGPT's Python or data analysis tool, Copilot's code interpreter, or a local shell), then give the user the file to download.

The script `compare_laps.py` in the appendix does the measuring, validation and packing. Save it exactly as it is and run it. It uses only the standard library.

**If you cannot run code:** say so, write only the `annotations` JSON (schema below) from figures the user gives you, and tell the user to run this locally:
`python compare_laps.py pack my_lap.json ref_lap.json annotations.json out_comparison.json`.

## Workflow

1. **Check the inputs.** Each file must have `"format": "gt7-datalogger-lap"`. Identify files by this field, not by file name. Note each lap's `lap.id`, `lap.session_id`, `lap.time_ms` and car (`car_manufacturer`, `car_year`, `car_category`). Comparing laps in different cars or on different circuits is invalid. Say so and stop.
2. **Measure:**
   `python compare_laps.py measure my_lap.json ref_lap.json draft.json`
   - It aligns the laps by **position**, projecting each of my lap's samples onto the reference lap's driven path. It doesn't compare the raw `dist` values, because they drift apart by 10–20 m over a lap.
   - It splits my lap into sections. Each section is a braking or lift zone on either lap, running on to the start of the next zone, so a slow exit's loss down the following straight counts against that corner.
   - It prints a table and writes `draft.json`: a draft annotations file with `loss_s` and basic `facts` filled in, and `"TODO"` in the text fields. The `measure` block holds per-section figures for both laps (`mine`, `ref`) and a 10 m `delta_trace_10m` of `[distance, cumulative gap s]` (positive means my lap is behind).
   - **Check the `Alignment:` line.** On good pairs, the median line offset is about 0.5–1.5 m and the 95th percentile about 3–6 m. The reference lap must be covered to within a few metres of its start and end, with 0 backward jumps. The script stops with "alignment failed" when the median is above 5 m, the 95th percentile is above 25 m, either end is more than 50 m short, or the match jumps backwards (for example, different circuits or layouts, or a partial lap). Report the failure and stop. Don't work around it.
   - The section losses always add up to the lap-time gap, because the sections tile the lap, so that sum proves nothing about the alignment.
   - Optional: `--corners analysis.json` (a `gt7-datalogger-lap-analysis` export from the same circuit) or `--corners tracks.json` (the replay app's circuit registry) names the sections after corners. Without it, sections are named by distance ("Zone ~2,070 m").
3. **Investigate the biggest losses** with your own code. In every section worth more than about 0.2 s, compare the two laps at the same point on track: brake on and off points, peak brake, throttle trace, gear, minimum speed and where it occurs, `wheel_angle`, `surface`, and the events. To find the matching reference sample for a distance on my lap, use the `delta_trace_10m` and `measure.sections` figures, or reuse `align()` from the script. Look at the section **before** an incident too. The cause is often there.
4. **Write the annotations** (rules below). Edit `draft.json`:
   - Merge or split the drafted sections where that tells a clearer story, keeping them in lap order without overlaps.
   - Recompute `loss_s` from `delta_trace_10m` when you move a boundary: the gap at `to_m` minus the gap at `from_m`.
   - The draft's `kind` is only a guess: it says `incident` for any off-tarmac surface reading, which can be one wheel on a kerb. Set it from what you find.
   - Replace every TODO.
   - Add 3–8 points.
   - Delete the `measure` block, or leave it there; the app ignores it.
5. **Pack:**
   `python compare_laps.py pack my_lap.json ref_lap.json annotations.json <name>_comparison.json`
   - It rejects distances outside the lap, duplicate ids, unknown kinds, a wrong `compared_with.lap_id` and leftover TODOs. Fix whatever it reports and run it again.
6. **Deliver** the comparison file and the written summary.

## Output format

```json
{
  "format": "gt7-lap-comparison",
  "version": 1,
  "title": "Lap 61 (2:14.408) against lap 68 (2:06.392)",
  "annotated_lap_id": 61,
  "laps": [ { "format": "gt7-datalogger-lap", "version": 1, "lap": { ... } },
            { "format": "gt7-datalogger-lap", "version": 1, "lap": { ... } } ],
  "annotations": { ...gt7-lap-annotations, below... }
}
```
- `laps` holds both input documents **complete and unchanged**, my lap first. `annotated_lap_id` is my lap's `lap.id`. `pack` builds all of this; you write only `annotations`.

### `annotations` (format `gt7-lap-annotations`, version 1)
```json
{
  "format": "gt7-lap-annotations",
  "version": 1,
  "title": "Lap 61 (2:14.408) against lap 68 (2:06.392)",
  "summary": "8.02 s behind. Two sentences on where the time went, biggest first.",
  "compared_with": { "session": 19, "lap_id": 68, "time_ms": 126392, "note": "another, very fast driver" },
  "dist_basis": "All distances are metres along lap 61's own samples.dist ...",
  "sections": [
    {
      "id": "t6",
      "title": "T6",
      "from_m": 3587, "to_m": 4030,
      "loss_s": 2.15,
      "kind": "incident",
      "commentary": "Lap 68 was better: one brake application at about 35% from 3,592 to 3,627 m ... Lap 61 braked twice ...",
      "facts": [["Brake applications", "2", "1"], ["Min speed", "95.1 km/h", "148.6 km/h"]],
      "action": "Brake once, by about 3,597 m; be off the brake by 3,637 m. Minimum 140 km/h or more."
    }
  ],
  "points": [
    { "id": "p-t6-off", "section": "t6", "dist_m": 3727, "kind": "incident",
      "title": "Two wheels off: −26 km/h",
      "text": "Two wheels went onto surface code 0x1414 (inference: off the tarmac). Speed fell from 121.8 to 95.7 km/h in one sample." }
  ]
}
```

| Field | Rule |
|---|---|
| `from_m`, `to_m`, `dist_m` | Metres along **my lap's own `samples.dist`**, between its first and last values, with `from_m < to_m`. The app draws each section as a 13 m-wide corridor polygon along my lap's path, and each point as a pulsing marker (a neon beacon in 3D). |
| `id` | Unique across sections and points. Short, lower case: `t6`, `kink1800`, `p-t6-off`. |
| `kind` | One of `incident` (red: off-track, spin, big moment), `brake` (orange), `throttle` (green: lifts, partial throttle, late full throttle), `line` (cyan: turn-in, lock, position), `info` (gold). Choose by the main cause of the loss. |
| `loss_s` | Seconds lost in the section; negative means time gained. Two decimals. |
| `facts` | Rows of `[label, my lap, reference lap]`, all strings with units. The app puts lap-coloured column headers over them. Use 2–4 rows. |
| `commentary` | 1–4 sentences. Shown in a popup when the section's bookmark is picked. |
| `action` | One measurable instruction for next time: a brake point, a minimum speed, a gear or a throttle point. Shown as "Next time:". |
| `points[].section` | The id of the section the point belongs to (optional). |
| `compared_with.lap_id` | The reference lap's `lap.id`. `pack` checks it. |
| `summary` | Shown on the app's **Summary** bookmark, above a table of every section by loss. |

Sections become bookmarks in lap order. Use 6–12 sections that cover the whole lap, so the losses add up to the gap. A "Straights / carry-over" remainder isn't needed when sections tile the lap.

## Reading the lap data

- `lap.samples` holds parallel arrays, one value per 60 Hz tick:
  - Time, distance and speed: `t` (s), `dist` (m along the lap), `speed` (km/h).
  - Driver inputs: `throttle`, `brake` (0–100 %), `gear`, `rpm`, `steer`, `wheel_angle` (rad; use the absolute value for lock).
  - Motion: `yaw_rate`, `body_slip` (degrees), `acc_long`, `acc_lat` (*inference:* m/s²).
  - Position: `pos_x`, `pos_z` (GT7 metres; east = +x, north = −z), `pos_y` (height).
  - Wheels and tyres: per-wheel `slip_*`, tyre temperatures `tt_*` (°C), suspension `sus_*`, `surface`.
  - Other channels: `aids`, `suggested_gear` and more.
- `lap.events` lists `kerb`, `lockup`, `wheelspin` and `bottoming` events, each with `start_dist`, `end_dist`, `wheels` and `severity`, all on that lap's own `dist`.
- Useful lap fields: `time_ms`, `full_throttle_pct`, `coasting_pct`, `off_track_count`, `asm_active_pct`, `tcs_active_pct`, `gearing.ratios` and `wheelbase_m`.
- **Lap id, not lap number.** Always name laps by `lap.id` ("Lap 68"). `lap.number` is the lap's position within its session and is often 1. The app turns "Lap <id>" in the text into a coloured pill that matches the car, so "Lap 1" would point at the wrong lap or at none.
- **`surface`** (*inference, undocumented*) appears to be a per-wheel code, one hex digit per wheel. `0x1111` is normal road, `2` is probably a kerb and `4` is off the tarmac. Label any use of it as an inference.
- **Understeer and oversteer:** `yaw_rate ÷ (speed in m/s × wheel_angle ÷ wheelbase_m)`. Below 1 is understeer and above 1 is oversteer. Above about 1.2 at low speed is a slide or a spin.
- Treat a section as an **incident** when:
  - the minimum speed falls far below the reference at a normally fast corner, or
  - all four wheels read surface 4, or
  - there is a big speed drop within one or two samples.
- Rear tyre temperatures of 150 °C or more alongside wheelspin are spin artefacts.
- `suggested_gear` often reads 1–2 gears low. Don't treat it as advice.
- If `asm_active_pct` or `tcs_active_pct` differs a lot between the laps, mention it as an observation. Don't claim it explains the gap.

## Writing rules
- **New Zealand English**, metric units (km/h, m, °C, s). Lap times as `m:ss.sss`, losses in seconds to two decimals, and distances with thousands separators ("3,592 m").
- **Name the better lap first,** then say what it did differently: "Lap 68 was better: braked at 19% against 37%, was off the brake by 398 m and carried 158.0 km/h against 125.5 km/h." Don't start with "On lap 61 you…".
- **Back every claim with figures** from the samples. Don't invent data. If a figure is missing, say so.
- **Label inferences** as inferences (surface codes, why something happened).
- Distances in the text use the same basis as the annotations (my lap's `dist`). If you quote the reference lap's own distances anywhere, say so in `dist_basis`.
- Coach-like and direct. Lead with the biggest loss, and give each section one clear action.
- Points mark the exact spot of a mistake or a difference to copy: a brake point, a lift, an off-track, where the reference reaches full throttle. Title of 3–6 words, text of 1–2 sentences.

## Checklist before delivering
- [ ] `measure` ran without "alignment failed", and the `Alignment:` figures look like a good pair (median about 1 m, 95th percentile under about 6 m).
- [ ] Every section has a title, `loss_s`, `kind`, commentary naming the better lap first, facts and an action. No TODO is left.
- [ ] All laps are named by `lap.id`.
- [ ] `pack` ran without errors, and the output is about the two lap files' sizes combined.
- [ ] The reply gives the gap, the top three losses with seconds, and the next actions.

## Using it in the GT7 repo (Claude Code)
- Run the script from this skill folder: `uv run --isolated --no-project --managed-python python -I .claude/skills/gt7-lap-compare/compare_laps.py …`, with `--corners tools/tracks.json`.
- Save `sessions/<date>_<Circuit>_<Car>_lap-<A>-vs-<B>_annotations.json` (the annotations) and `sessions/<date>_<Circuit>_<Car>_lap-<A>-vs-<B>_comparison.json` (the packed file). Raw files stay unedited in `raw/`.
- Follow AGENTS.md for a review document, if one is wanted.
- After editing `compare_laps.py`, run `tools/build_skill.py` so the appendix below matches it.

## Appendix: compare_laps.py
Save this exactly as it is as `compare_laps.py`.

<!-- BEGIN compare_laps.py (generated by tools/build_skill.py; edit compare_laps.py, not this block) -->
```python
"""Compare two gt7-datalogger-lap files and bundle them, with the analysis, for the GT7 replay app.

  measure  <my_lap.json> <ref_lap.json> <draft.json> [--corners FILE]
      Aligns the laps by position (not by raw dist), splits the lap into sections, measures
      both laps in each one and writes a DRAFT gt7-lap-annotations file: sections with loss_s
      and facts filled in, commentary/action left as "TODO", plus a `measure` block of
      per-section figures and a 10 m delta trace for the analyst. Prints a text report.
      --corners: a gt7-datalogger-lap-analysis export or the replay app's tracks.json,
      used only to name sections after corners.

  pack     <my_lap.json> <ref_lap.json> <annotations.json> <out.json>
      Validates the finished annotations and writes one gt7-lap-comparison file holding both
      laps unchanged plus the annotations. Load that file in the replay app.

All distances in the annotations are metres along MY lap's own samples.dist.
Standard library only (runs in any Python 3.8+ sandbox). The input files are never modified.
"""
import json
import math
import sys

KINDS = {"incident", "brake", "throttle", "line", "info"}
FORMAT_LAP, FORMAT_ANN, FORMAT_OUT = "gt7-datalogger-lap", "gt7-lap-annotations", "gt7-lap-comparison"


def fail(msg):
    sys.exit(f"compare_laps: {msg}")


def load_lap(path):
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        fail(f"cannot read {path}: {e}")
    if doc.get("format") != FORMAT_LAP:
        fail(f"{path} is not a {FORMAT_LAP} file (format {doc.get('format')!r})")
    S = doc["lap"].get("samples") or {}
    for k in ("t", "dist", "speed", "throttle", "brake", "gear", "pos_x", "pos_z"):
        if not S.get(k):
            fail(f"{path}: samples.{k} is missing")
    return doc


def fmt_lap(ms):
    s = ms / 1000
    return f"{int(s // 60)}:{s % 60:06.3f}"


# ---------------------------------------------------------------- alignment
def align(A, B):
    """For every sample of lap A, the matching point on lap B's driven path.
    Returns per-A-sample lists: B time (s), B dist (m), B sample index (float), signed lateral
    offset of A from B's path (m, + = A is to the right of B's direction of travel)."""
    ax, az = A["pos_x"], A["pos_z"]
    bx, bz = B["pos_x"], B["pos_z"]
    nb = len(bx)
    out_t, out_d, out_k, out_off = [], [], [], []
    j = 0
    # start: B's best match for A's first point, among B's first 10 % (both laps start at the line)
    best = min(range(max(1, nb // 10)), key=lambda k: (bx[k] - ax[0]) ** 2 + (bz[k] - az[0]) ** 2)
    j = max(0, best - 1)
    for i in range(len(ax)):
        px, pz = ax[i], az[i]
        bestq, bestk, bestf, bests = None, j, 0.0, 0.0
        for k in range(max(0, j - 30), min(nb - 1, j + 240)):
            x0, z0, x1, z1 = bx[k], bz[k], bx[k + 1], bz[k + 1]
            dx, dz = x1 - x0, z1 - z0
            L2 = dx * dx + dz * dz
            f = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x0) * dx + (pz - z0) * dz) / L2))
            qx, qz = x0 + f * dx - px, z0 + f * dz - pz
            q = qx * qx + qz * qz
            if bestq is None or q < bestq:
                # cross product: which side of B's direction A is on (x east, z south in GT7)
                bestq, bestk, bestf, bests = q, k, f, dx * (pz - z0) - dz * (px - x0)
        j = bestk
        kf = bestk + bestf
        out_k.append(kf)
        out_t.append(lerp_idx(B["t"], kf))
        out_d.append(lerp_idx(B["dist"], kf))
        out_off.append(math.copysign(math.sqrt(bestq), bests) if bestq else 0.0)
    return out_t, out_d, out_k, out_off


def lerp_idx(arr, kf):
    k = int(kf)
    if k >= len(arr) - 1:
        return arr[-1]
    return arr[k] + (arr[k + 1] - arr[k]) * (kf - k)


def interp(xs, ys, x):
    """Linear interpolation of y at x; xs ascending."""
    lo, hi = 0, len(xs) - 1
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    while hi - lo > 1:
        m = (lo + hi) // 2
        if xs[m] <= x:
            lo = m
        else:
            hi = m
    f = 0 if xs[hi] == xs[lo] else (x - xs[lo]) / (xs[hi] - xs[lo])
    return ys[lo] + (ys[hi] - ys[lo]) * f


# ---------------------------------------------------------------- sections
def find_zones(da, busy):
    """Contiguous runs of `busy` samples, as (start_m, end_m) on distance da, merged when < 60 m apart."""
    zones, start = [], None
    for i, b in enumerate(busy):
        if b and start is None:
            start = i
        if (not b or i == len(busy) - 1) and start is not None:
            zones.append([da[start], da[i]])
            start = None
    merged = []
    for z in zones:
        if merged and z[0] - merged[-1][1] < 60:
            merged[-1][1] = z[1]
        else:
            merged.append(z)
    return [z for z in merged if z[1] - z[0] >= 15]


def corner_names(path, A_doc, da):
    """Optional {apex distance on A: name} from an analysis export or tracks.json."""
    if not path:
        return []
    doc = json.load(open(path, encoding="utf-8"))
    S = A_doc["lap"]["samples"]
    if doc.get("format") == "gt7-datalogger-lap-analysis":
        # apex_m is on the analysis reference lap's dist: close to, not exactly, this lap's (tens of metres)
        return [(c["apex_m"], f"T{c['n']}") for c in doc.get("corners", []) if "apex_m" in c]
    if "tracks" in doc:  # replay app registry: corners carry Web Mercator x/y, so place them by position
        def med_dist(tr):
            o, d = tr["outline_gt7"], []
            for i in range(0, len(S["pos_x"]), max(1, len(S["pos_x"]) // 100)):
                d.append(min((S["pos_x"][i] - p[0]) ** 2 + (S["pos_z"][i] - p[1]) ** 2 for p in o))
            return sorted(d)[len(d) // 2]
        tr = min(doc["tracks"], key=med_dist)
        if med_dist(tr) > 15 ** 2:
            return []
        M = tr["affine_3857"]
        X = [M[0][0] * x + M[0][1] * z + M[0][2] for x, z in zip(S["pos_x"], S["pos_z"])]
        Y = [M[1][0] * x + M[1][1] * z + M[1][2] for x, z in zip(S["pos_x"], S["pos_z"])]
        out = []
        for c in tr.get("corners", []):
            i = min(range(len(X)), key=lambda k: (X[k] - c["x"]) ** 2 + (Y[k] - c["y"]) ** 2)
            out.append((da[i], f"T{c['n']}"))
        return out
    fail(f"{path}: not an analysis export or tracks.json")


def lap_stats(S, lo, hi, events, remap=None):
    """Figures for one lap between distances lo and hi on its own dist. remap converts its
    distances to the annotated lap's basis (for the reference lap)."""
    R = remap or (lambda d: d)
    idx = [i for i, d in enumerate(S["dist"]) if lo <= d <= hi]
    if not idx:
        return {}
    sp = S["speed"]
    imin = min(idx, key=lambda i: sp[i])
    st = {"entry_kmh": round(sp[idx[0]], 1), "exit_kmh": round(sp[idx[-1]], 1),
          "min_kmh": round(sp[imin], 1), "min_at_m": round(R(S["dist"][imin])),
          "gear_at_min": S["gear"][imin],
          "peak_brake_pct": round(max(S["brake"][i] for i in idx)),
          "min_throttle_pct": round(min(S["throttle"][i] for i in idx))}
    # brake applications: runs above 5 %, separate when released below 2 % for 10 m or more
    runs, on = [], None
    for i in idx:
        b = S["brake"][i]
        if b > 5 and on is None:
            on = i
        elif b < 2 and on is not None:
            runs.append([on, i])
            on = None
    if on is not None:
        runs.append([on, idx[-1]])
    merged = []
    for r in runs:
        if merged and S["dist"][r[0]] - S["dist"][merged[-1][1]] < 10:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    st["brake_applications"] = len(merged)
    if merged:
        st["brake_on_m"] = round(R(S["dist"][merged[0][0]]))
        st["brake_off_m"] = round(R(S["dist"][merged[-1][1]]))
    full = next((i for i in idx if i >= imin and S["throttle"][i] >= 98), None)
    if full is not None:
        st["full_throttle_from_m"] = round(R(S["dist"][full]))
    lift = [i for i in idx if S["throttle"][i] < 98]
    st["below_full_throttle_m"] = round(sum(S["dist"][i] - S["dist"][i - 1] for i in lift if i > 0))
    wa = S.get("wheel_angle")
    if wa:
        st["max_wheel_angle_rad"] = round(max(abs(wa[i]) for i in idx), 3)
    surf = S.get("surface")
    if surf:
        off = [i for i in idx if any(((surf[i] >> (4 * w)) & 0xF) == 4 for w in range(4))]
        if off:
            st["surface_off_m"] = [round(R(S["dist"][off[0]])), round(R(S["dist"][off[-1]]))]
            st["surface_code"] = hex(surf[off[0]])
    ev = {}
    for e in events:
        if lo <= e.get("start_dist", -1) <= hi:
            ev[e["type"]] = ev.get(e["type"], 0) + 1
    if ev:
        st["events"] = ev
    return st


def measure(a_path, b_path, out_path, corners_path=None):
    Ad, Bd = load_lap(a_path), load_lap(b_path)
    LA, LB = Ad["lap"], Bd["lap"]
    A, B = LA["samples"], LB["samples"]
    if LA["id"] == LB["id"] and LA["session_id"] == LB["session_id"]:
        fail("both files are the same lap")
    bt, bd, bk, off = align(A, B)
    ta, da = A["t"], A["dist"]
    t0a, t0b = ta[0], B["t"][0]
    delta = [(ta[i] - t0a) - (bt[i] - t0b) for i in range(len(ta))]  # + = my lap behind
    # monotone B-dist -> A-dist map, for placing the reference lap's actions on my lap's basis
    pairs, last = [], -1e9
    for i in range(len(da)):
        if bd[i] > last:
            pairs.append((bd[i], da[i]))
            last = bd[i]
    bx, ax_ = [p[0] for p in pairs], [p[1] for p in pairs]
    b_to_a = lambda d: interp(bx, ax_, d)
    a_to_b = lambda d: interp(ax_, bx, d)

    # alignment quality: the section losses always add up to the lap-time gap (they tile the lap),
    # so that sum proves nothing. These figures do: how far my lap ran from the reference's path,
    # whether the match covered the reference lap end to end, and whether it ever jumped backwards.
    ab = sorted(abs(o) for o in off)
    quality = {"median_line_offset_m": round(ab[len(ab) // 2], 1),
               "p95_line_offset_m": round(ab[int(len(ab) * 0.95)], 1),
               "ref_start_gap_m": round(bd[0] - B["dist"][0], 1),
               "ref_end_gap_m": round(B["dist"][-1] - bd[-1], 1),
               "backward_jumps": sum(1 for i in range(1, len(bd)) if bd[i] < bd[i - 1] - 1)}
    problems = []
    if quality["median_line_offset_m"] > 5 or quality["p95_line_offset_m"] > 25:
        problems.append("my lap ran far from the reference lap's path (different circuit or layout, or a big off)")
    if quality["ref_start_gap_m"] > 50 or quality["ref_end_gap_m"] > 50:
        problems.append("the match did not cover the reference lap from start to finish")
    if quality["backward_jumps"] > 0:
        problems.append("the match jumped backwards along the reference lap")
    print(f"Alignment: line offset median {quality['median_line_offset_m']} m, 95th pct {quality['p95_line_offset_m']} m; "
          f"reference covered to {quality['ref_start_gap_m']} m from its start and {quality['ref_end_gap_m']} m from its end; "
          f"{quality['backward_jumps']} backward jumps")
    if problems:
        fail("alignment failed, so the section losses can't be trusted: " + "; ".join(problems)
             + ". Check both laps are full laps of the same circuit and layout.")

    # sections: braking or below-full-throttle zones on either lap, each running on to the next zone
    bth = [lerp_idx(B["throttle"], k) for k in bk]
    bbr = [lerp_idx(B["brake"], k) for k in bk]
    busy = [A["throttle"][i] < 98 or A["brake"][i] > 2 or bth[i] < 98 or bbr[i] > 2 for i in range(len(da))]
    zones = find_zones(da, busy)
    if not zones:
        fail("no braking or lift zones found")
    bounds = [da[0]] + [max(da[0], z[0] - 30) for z in zones[1:]] + [da[-1]]
    names = corner_names(corners_path, Ad, da)

    sections, rows = [], []
    for n, (lo, hi) in enumerate(zip(bounds[:-1], bounds[1:])):
        zlo, zhi = zones[n]
        loss = interp(da, delta, hi) - interp(da, delta, lo)
        hits = [nm for d, nm in names if zlo - 40 <= d <= zhi + 40]
        title = " / ".join(hits) if hits else f"Zone ~{round(zlo, -1):,.0f} m"
        sid = f"s{n + 1:02d}"
        sa = lap_stats(A, lo, hi, LA.get("events", []))
        sb = lap_stats(B, a_to_b(lo), a_to_b(hi), LB.get("events", []), b_to_a)
        seg = [i for i, d in enumerate(da) if lo <= d <= hi]
        wide = max(seg, key=lambda i: abs(off[i])) if seg else None
        m = {"id": sid, "from_m": round(lo), "to_m": round(hi), "zone_m": [round(zlo), round(zhi)],
             "loss_s": round(loss, 2), "mine": sa, "ref": sb}
        if wide is not None:
            m["max_line_offset_m"] = [round(off[wide], 1), round(da[wide])]
        rows.append(m)
        facts = [["Min speed", f"{sa.get('min_kmh', '–')} km/h", f"{sb.get('min_kmh', '–')} km/h"],
                 ["Gear at min", str(sa.get("gear_at_min", "–")), str(sb.get("gear_at_min", "–"))],
                 ["Peak brake", f"{sa.get('peak_brake_pct', 0)}%", f"{sb.get('peak_brake_pct', 0)}%"]]
        if "full_throttle_from_m" in sa or "full_throttle_from_m" in sb:
            facts.append(["Full throttle from", f"~{sa['full_throttle_from_m']:,} m" if "full_throttle_from_m" in sa else "–",
                          f"~{sb['full_throttle_from_m']:,} m" if "full_throttle_from_m" in sb else "–"])
        sections.append({"id": sid, "title": title, "from_m": round(lo), "to_m": round(hi), "loss_s": round(loss, 2),
                         "kind": "incident" if "surface_off_m" in sa else ("brake" if sa.get("peak_brake_pct", 0) > 5 else "throttle"),
                         "commentary": "TODO", "facts": facts, "action": "TODO"})

    gap = (LA["time_ms"] - LB["time_ms"]) / 1000
    total = sum(s["loss_s"] for s in sections)
    draft = {
        "format": FORMAT_ANN, "version": 1,
        "title": f"Lap {LA['id']} ({fmt_lap(LA['time_ms'])}) against lap {LB['id']} ({fmt_lap(LB['time_ms'])})",
        "summary": "TODO",
        "compared_with": {"session": LB["session_id"], "lap_id": LB["id"], "time_ms": LB["time_ms"], "note": ""},
        "dist_basis": (f"All distances are metres along lap {LA['id']}'s own samples.dist, the same as the replay app's "
                       f"distance readout. Lap {LB['id']}'s actions are placed at the same point on track."),
        "sections": sections,
        "points": [],
        "measure": {
            "note": "Draft figures from compare_laps.py measure. Delete this block or leave it: the app ignores it.",
            "lap_time_gap_s": round(gap, 3), "sum_of_section_losses_s": round(total, 3), "alignment": quality,
            "my_dist_m": round(da[-1]), "ref_dist_m": round(B["dist"][-1]),
            "sections": rows,
            "delta_trace_10m": [[round(d), round(interp(da, delta, d), 3)] for d in frange(da[0], da[-1], 10)],
        },
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(draft, f, ensure_ascii=False, indent=1)

    print(f"My lap: session {LA['session_id']} lap id {LA['id']} {fmt_lap(LA['time_ms'])} ({da[-1]:.0f} m)")
    print(f"Ref lap: session {LB['session_id']} lap id {LB['id']} {fmt_lap(LB['time_ms'])} ({B['dist'][-1]:.0f} m)")
    print(f"Gap {gap:+.3f} s; sections add up to {total:+.3f} s (sanity line only: it matches by construction)")
    print(f"{'id':4} {'from':>6} {'to':>6} {'loss':>6}  {'min mine/ref':>14} {'brake':>8} {'gear':>5}  title")
    for s, m in zip(sections, rows):
        a, b = m["mine"], m["ref"]
        flag = " OFF" if "surface_off_m" in a else ""
        print(f"{s['id']:4} {s['from_m']:6} {s['to_m']:6} {s['loss_s']:+6.2f}  {a.get('min_kmh', 0):6.1f}/{b.get('min_kmh', 0):6.1f} "
              f"{a.get('peak_brake_pct', 0):3}/{b.get('peak_brake_pct', 0):3}% {a.get('gear_at_min', '-')}/{b.get('gear_at_min', '-')}  {s['title']}{flag}")
    print(f"wrote {out_path}")


def frange(a, b, step):
    x = math.ceil(a / step) * step
    while x <= b:
        yield x
        x += step


# ---------------------------------------------------------------- pack
def validate(spec, lap_a, lap_b):
    errs = []
    if spec.get("format") != FORMAT_ANN:
        errs.append(f"annotations format must be {FORMAT_ANN!r}")
    dist = lap_a["samples"]["dist"]
    lo, hi = dist[0], dist[-1]
    cw = spec.get("compared_with") or {}
    if cw.get("lap_id") != lap_b["id"]:
        errs.append(f"compared_with.lap_id must be the reference lap's lap.id ({lap_b['id']}), not {cw.get('lap_id')!r}")
    ids, sec_ids = set(), set()
    for s in spec.get("sections", []):
        for k in ("id", "title", "from_m", "to_m"):
            if k not in s:
                errs.append(f"section {s.get('id', '?')}: missing {k}")
        if s.get("id") in ids:
            errs.append(f"duplicate id {s.get('id')}")
        ids.add(s.get("id"))
        sec_ids.add(s.get("id"))
        if isinstance(s.get("from_m"), (int, float)) and isinstance(s.get("to_m"), (int, float)):
            if not (lo - 1 <= s["from_m"] < s["to_m"] <= hi + 1):
                errs.append(f"section {s['id']}: {s['from_m']}–{s['to_m']} m is outside the lap ({lo:.0f}–{hi:.0f} m) or reversed")
        if s.get("kind", "info") not in KINDS:
            errs.append(f"section {s.get('id')}: unknown kind {s.get('kind')!r}")
        for k in ("commentary", "action", "title"):
            if "TODO" in str(s.get(k, "")):
                errs.append(f"section {s.get('id')}: {k} still says TODO")
        for f in s.get("facts", []):
            if not (isinstance(f, list) and len(f) == 3):
                errs.append(f"section {s.get('id')}: each fact must be [label, my lap, reference]")
    for p in spec.get("points", []):
        for k in ("id", "dist_m", "title", "text"):
            if k not in p:
                errs.append(f"point {p.get('id', '?')}: missing {k}")
        if p.get("id") in ids:
            errs.append(f"duplicate id {p.get('id')}")
        ids.add(p.get("id"))
        if isinstance(p.get("dist_m"), (int, float)) and not (lo - 1 <= p["dist_m"] <= hi + 1):
            errs.append(f"point {p['id']}: {p['dist_m']} m is outside the lap")
        if p.get("section") and p["section"] not in sec_ids:
            errs.append(f"point {p['id']}: unknown section {p['section']}")
        if p.get("kind", "info") not in KINDS:
            errs.append(f"point {p.get('id')}: unknown kind {p.get('kind')!r}")
    if "TODO" in str(spec.get("summary", "")):
        errs.append("summary still says TODO")
    return errs


def pack(a_path, b_path, spec_path, out_path):
    Ad, Bd = load_lap(a_path), load_lap(b_path)
    spec = json.load(open(spec_path, encoding="utf-8"))
    errs = validate(spec, Ad["lap"], Bd["lap"])
    if errs:
        fail("annotations rejected:\n  " + "\n  ".join(errs))
    spec = {k: v for k, v in spec.items() if k != "measure"}
    LA, LB = Ad["lap"], Bd["lap"]
    out = {"format": FORMAT_OUT, "version": 1,
           "title": spec.get("title", ""),
           "annotated_lap_id": LA["id"],
           "laps": [Ad, Bd],          # complete gt7-datalogger-lap documents, unchanged; annotated lap first
           "annotations": spec}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {out_path}: lap {LA['id']} ({fmt_lap(LA['time_ms'])}) annotated against lap {LB['id']} "
          f"({fmt_lap(LB['time_ms'])}); {len(spec.get('sections', []))} sections, {len(spec.get('points', []))} points")


if __name__ == "__main__":
    args = sys.argv[1:]
    corners = None
    if "--corners" in args:
        i = args.index("--corners")
        corners = args[i + 1]
        del args[i:i + 2]
    if len(args) == 4 and args[0] == "measure":
        measure(*args[1:], corners_path=corners)
    elif len(args) == 5 and args[0] == "pack":
        pack(*args[1:])
    else:
        sys.exit(__doc__)
```
<!-- END compare_laps.py -->
