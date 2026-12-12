# CLAUDE.md: GT7 Session Analysis

## Purpose
This folder tracks my Gran Turismo 7 driving across practice sessions, to see whether I'm improving and what to work on next. Each session is analysed from telemetry recorded by **gt7-datalogger** (https://github.com/jbhoorasingh/gt7-datalogger), which runs on my home server.

Your job is to:
1. Turn a new session export (JSON) into a session review document.
2. Compare sessions to find trends, recurring mistakes and progress against earlier targets.
3. Keep `progress.md` up to date.

## Folder layout
```
gt7-sessions/
├── CLAUDE.md          ← this file
├── progress.md        ← one row per session; the cross-session summary
├── raw/               ← exports from the app, never edited, one subfolder per circuit and car
│   ├── Gilles-Villeneuve_SF19/
│   │   ├── gt7-session-6-analysis.json   ← analysis export (single file)
│   │   └── gt7-lap-22.json               ← single-lap export (samples)
│   └── Lago-Maggiore_TT-Cup/
│       └── gt7-session-18/               ← session export (folder)
│           ├── session.json
│           ├── analysis.json
│           └── laps/lap-001-63.json …
├── tools/
│   ├── line_map.py                   ← builds the line map from a session export
│   └── line_map_template.html        ← page template used by line_map.py
└── sessions/          ← one review document per session
    ├── 2026-12-11_Gilles-Villeneuve_SF19_session-06.md
    ├── 2026-12-12_Lago-Maggiore_TT-Cup_session-18.md
    ├── 2026-12-12_Lago-Maggiore_TT-Cup_session-18_lines.json   ← line map config
    └── 2026-12-12_Lago-Maggiore_TT-Cup_session-18_lines.html   ← line map
```

**Naming:** `YYYY-MM-DD_<Circuit>_<Car>_session-NN.md`. Use short names without spaces or apostrophes (for example `Gilles-Villeneuve`, `SF19`), and take the session number from `session.id` in the JSON.

## Where the data comes from
gt7-datalogger produces three export formats. Identify each file by its `"format"` field, not by its file name, and handle whichever one you're given.

| `format` | What it is | Contents |
|---|---|---|
| `gt7-datalogger-lap-analysis` | Analysis export (**Sessions → select session → Export analysis**) | One JSON file with per-lap and per-corner figures against a reference lap (the session's fastest counting lap). No 60 Hz samples. |
| `gt7-datalogger-session` | Session export: a folder (or unzipped archive) | `session.json` (session metadata, race result, and a `laps[]` list pointing at the lap files), `analysis.json` (the same `gt7-datalogger-lap-analysis` format as above) and `laps/lap-NNN-<id>.json`, one `gt7-datalogger-lap` file per lap. |
| `gt7-datalogger-lap` | Single-lap export | One lap's metadata, `events` and 60 Hz `samples`. No reference lap and no corner breakdown. |

**Which file to use for what:**
- Base the review on the analysis (`analysis.json` in a session export). Everything under **Reading the analysis JSON** applies to it.
- Use the lap files' samples to explain *why* something happened: where an off-track or a big moment happened, what the throttle and steering did, or why speed dropped. They're large (about 2 MB a lap), so extract the distance range you need with a script rather than reading the whole file.
- `session.json` has the race result (`final_position`, `final_total_positions`, `race_time_ms`), the full car name, and `counts_for_best` for each lap.
- With only a single-lap export, there is no reference or corner breakdown. Compare it with another lap's samples by distance, and say that the review is limited.

### Reading the lap samples (`gt7-datalogger-lap`)
- `lap.samples` is a set of parallel arrays, one value per 60 Hz tick: `t`, `dist` (m along the lap), `speed` (km/h), `throttle`, `brake` (%), `gear`, `rpm`, `steer`, `wheel_angle` (rad), `yaw_rate`, `body_slip` (degrees), `acc_long`, `acc_lat`, `pos_x`/`pos_y`/`pos_z`, per-wheel `slip_*`, tyre temperatures `tt_*`, suspension `sus_*`, `surface`, `race_pos`, `suggested_gear` and more.
- `lap.events` lists each lockup, wheelspin, kerb and bottoming event with `start_dist`, `end_dist`, `wheels` and `severity`. Map them to corners using the corner `entry_m`/`apex_m`/`exit_m` distances in the analysis.
- Line up laps by `dist`, not by `t`.
- Analysis `yaw_ratio` exists only for corners, not approaches. For an incident on an approach, calculate it from the samples: `yaw_rate ÷ (speed in m/s × wheel_angle ÷ wheelbase_m)`.
- *Inference, not documented:* `surface` looks like a per-wheel code, one hex digit per wheel. `0x1111` (4369) is normal road, `2` is probably a kerb and `4` is off the tarmac, so `0x4444` (17476) means all four wheels off. Label any reading of it as an inference.

### Reading the analysis JSON
The file's `conventions` block is authoritative. Read it every time. The key points:

- **`time_vs_ref`: positive means time lost**; negative means time gained against the reference lap.
- **`*_vs_ref` speed: positive means faster** than the reference.
- **`on_vs_ref` (brake point): positive means later** on the road, i.e. braking later.
- **`from_apex_m`:** negative is before the apex, positive is after it.
- **`line.*_m`:** positive is tighter (towards the inside), negative is wider.
- **`yaw_ratio`:** below 1 is understeer, above 1 is oversteer. Values above ~1.2 at low speed usually mean a spin or a big slide.
- **A missing key means not done or not known, never zero.** Don't treat absent values as 0.
- Corners appear in **lap order**, which may not start at T1. Corner numbers are the app's authored numbering, not necessarily the official circuit numbering.
- `approach` is the straight before a corner; `to_line` is the run from the last corner to the finish line. Include both when adding up where time went.
- Times are in milliseconds. Show lap times as `m:ss.sss` and corner deltas as seconds to two decimal places.

### Known quirks
- `clean` is `false` on every lap so far, so don't rely on it.
- `fuel.used` reads 0 when fuel consumption is off in the race settings.
- Rear tyre temperatures of 150 °C or more alongside wheelspin events are spin artefacts, not setup data.
- `off_survey` (outside the surveyed road edges) is not the same as `off_track` (GT7's own flag). Report `off_track` as off-tracks.
- The corner, `approach` and `to_line` segments don't quite cover the whole lap. They add up to about 0.16 s less than the lap time, and on a race-start lap several seconds less. Work out time available against the reference lap's segment sum, not its lap time.
- The sample `race_pos` field can read higher than the number of cars on lap 1 (for example 14 in a 12-car race). Use the lap-end `race_position` and the `session.json` result instead.
- `edges` can contradict `line` after an off-track. Trust `line.*_m` and the `pos_x`/`pos_z` positions.
- `suggested_gear` is often 1–2 gears lower than the gear used on the fastest lap. Don't treat it as advice.
- In races, check `race_pos` changes before calling a slow corner a mistake: it may be an overtake, a defence or traffic.

### Spotting incidents
Treat a corner as a **spin or big moment** when the minimum speed drops below ~20 km/h at a corner that's normally much faster, or `yaw_ratio` is above ~1.2, or there are several `wheelspin` events. Always look at the corner **before** the incident too. The cause is often there (for example, late braking at T1 leading to a spin at T2).

## Workflow: new session
1. Save the export unchanged in `raw/<Circuit>_<Car>/` (same short names as the review file, for example `raw/Lago-Maggiore_TT-Cup/`). Keep a session export as its folder (`raw/<Circuit>_<Car>/gt7-session-NN/`).
2. Check the `format` field. Read the whole analysis before drawing conclusions, and read the lap samples for the incidents and big losses it points to.
3. Write `sessions/<name>.md` using the template below.
4. Build the line map (session exports only; see **Line map** below), and link it in the review's **Data notes**.
5. Add a row to `progress.md`.
6. Check the previous session's **Targets for next session** against the new data, and report each one as met, not met or not tested.

### Line map
A line map draws the driven path of every lap from `pos_x`/`pos_z`, with close-ups of the corners the key findings discuss. It needs lap samples, so build it only from a `gt7-datalogger-session` export. Skip it for an analysis-only export, and say so in **Data notes**.

1. Write `sessions/<name>_lines.json`. Use `sessions/2026-12-12_Lago-Maggiore_TT-Cup_session-18_lines.json` as the example:
   - `title`, `subtitle`, and `source` (the raw folder).
   - `highlight`: up to 2 lap numbers to colour besides the reference lap, which always gets colour 1. Choose the laps the findings compare (the best example of a fix, an incident lap). Other laps are drawn grey. Never add more colours: 3 is the limit for overlapping lines.
   - `panels`: one per key finding, in finding order. Each has `lo`/`hi` (distance range in m), `corners` (corner numbers whose road-edge ticks to draw), `title` (corner and distance range), and `caption` (one line naming the better lap first, per the Style rule). Optionally add `ann` (`[lap, distance_m, label]` markers, for example an off-track or a snap) and `pad` (m).
   - `table` (optional): `caption`, `head` and `rows`, giving the `line.*_m` figures for the panel corners. This is the accessible table view.
2. Run:
   `uv run --isolated --no-project --managed-python python -I tools/line_map.py raw/<Circuit>_<Car>/gt7-session-NN sessions/<name>_lines.json sessions/<name>_lines.html`
3. Look at it before linking it. Screenshot it with headless Edge (`msedge.exe --headless=new --window-size=1200,1900 --screenshot=<png> file:///<html>`) and check that labels don't collide and that each close-up shows what its caption claims. Every card has its own legend, which moves to the emptiest corner, so check it doesn't cover a line.
4. If the map contradicts a finding (for example a lap that `edges` says was tight is visibly wide), check the numbers and correct the review. `line.*_m` and the positions outrank `edges`.

### Session document template
Keep these headings and table layouts identical across sessions, so files can be compared side by side.

1. **Header table:** date (UTC), circuit and length, car, app version, number of laps, reference lap.
2. **Headline numbers:** best lap, median, standard deviation, laps within 1 s of best, spins, off-tracks, estimated time still available.
3. **Lap times:** lap, time, gap to best, one-line note.
4. **Key findings:** 3–5 at most, ordered by time at stake. Each one names the laps and corners involved and gives the supporting figures in a small table where that helps.
5. **Previous targets:** the outcome for each target from the last session at this circuit and car.
6. **Targets for next session:** checkboxes, each specific and measurable (a brake point, a minimum speed, a lap time).
7. **Metrics to compare across sessions:** see the list below.
8. **Data notes:** quirks, assumptions and the source file name.

### Standard metrics (record in every session)
- Best lap, median lap, standard deviation
- Laps within 1 s of best
- Spins / off-tracks
- For each **focus corner** carried over from earlier sessions: best minimum speed, best corner time, and the spread of corner times across laps

## Workflow: comparing sessions
- **Only compare like with like:** same circuit, layout and car. Note anything that differs, such as tyres or tuning, if it's recorded.
- **Compare absolute values, not `*_vs_ref`.** Each session has its own reference lap, so deltas aren't comparable between sessions. Use `time_ms`, minimum speed, brake point distance (`on_from_apex_m`) and similar.
- **Look for:**
  - Trends in best, median and spread. A falling median and spread with a flat best lap still counts as progress.
  - Recurring mistakes at the same corner.
  - Whether a gain found in one session (for example, later braking at T7) became the norm in the next.
  - Corners that have stopped improving and need a different approach.
- **Estimated time available:** add up the best time at each corner across laps (excluding laps where that corner led to an incident), and compare it with the best lap. Always say this overstates the gain, because neighbouring corners and straights interact.

## Map replay on World Imagery
- Real circuits are fitted to their real location. Of the circuits driven so far, only **Circuit Gilles-Villeneuve** is real.
- GT7 originals (Lago Maggiore, the Lake Louise layout) have no real location. Place them at true scale on open water with `tools/place_track.py`, and never fit them to OpenStreetMap. Site each one in or near its themed home region where there's room (Lago Maggiore on Lake Maggiore, Italy). Use Lake Taupō (the script's default) for circuits with no obvious home. The imagery and elevation under a placed circuit mean nothing, and the 3D car runs flat on the water surface, not on GT7's `pos_y` height.
- **The app:** `replay/index.html` uses the ArcGIS Maps SDK for JavaScript with World Imagery. Its **Load laps** button (or dropping several files on the map at once) reads `gt7-datalogger-lap` files in the browser. It holds at most three laps; extra files are skipped with a message, and there is deliberately no folder load. **Reset**, next to **Load laps**, removes every lap and returns the app to its start-up state (2D map, all circuits in view).
  - It recognises the circuit by comparing the lap's GT7 coordinates with each registered circuit's outline, then zooms to it.
  - Laps on the same circuit replay together as shadow cars, synced by lap time, with a gap to the main lap at the same distance.
  - Each shadow lap in the lap list has an offset bar: **Back** and **Forward** shift the car by the step in the box (seconds, default 1), **Actual** returns it to zero. The offset is shown above the bar. It moves the car, the gap readout and the playback end; the main lap is never offset.
  - A panel floating on the left compares the visible laps side by side, main lap in the first column: gap to the main lap at the same distance (red behind, light blue ahead), km/h, gear, rpm, and throttle and brake bars. The right-hand panel keeps loading, playback, the lap list and layer options.
  - Laps on unregistered circuits are rejected.
  - **3D scene:** drapes the lap lines, events and corner labels over World Imagery on World Elevation, and draws each car as a model scaled to the lap's `wheelbase_m`: open-wheel for Super Formula and similar cars, closed-body otherwise.
    - Camera presets: drone chase, chase cam 1 m behind the car, side view (left or right) and bird's eye.
    - Dragging, scrolling or keyboard navigation moves the camera, and it keeps following from the new position.
  - It opens from disk and needs internet access for the SDK, imagery and elevation.
- **Car models:** `tools/make_car_models.py` writes each model twice, as `tools/ref/car_<name>.glb` and `tools/ref/car_<name>.json` (flat vertex arrays). `build_replay_app.py` embeds the `.json` arrays, and rebuilding the app is needed after either changes.
  - The app draws the cars itself, in a `RenderNode` inside the scene's render pass and from the same snapshot that sets the camera. That keeps the car and camera in step; layer graphics lag the camera and made the car surge back and forth.
  - Car height and pitch come from a smoothed World Elevation profile, queried once per lap.
- **Testing the 3D scene headless:** use real waiting time, not Edge's `--virtual-time-budget`. With virtual time, the imagery and elevation tiles never load.
- **Registered so far** (in `tools/tracks.json`; don't refit or move them for new sessions):
  - Gilles-Villeneuve: GT7 x-axis mirrored, scale 1.001, 3.0 m RMS from the centreline.
  - Autodrome Lago Maggiore (Full Course): GT7 original, placed from lap 64 (session 18) centred on 46.00, 8.69 on Lake Maggiore, between Oggebbio and Porto Valtravaglia (`"placement": "arbitrary"`, no `fit`).
- **To add a GT7 original circuit:** run `tools/place_track.py` with a lap, the circuit name, `--layout`, `--analysis` for corner labels, and `--at LAT,LON` for its home region. Keep it on open water about 1 km or more from the shore and islands, and clear of other placed circuits. Check the spot on World Imagery first, and use `--rotate` if the water is too narrow. Then run `tools/build_replay_app.py`, and check that the corner directions in the app match the analysis. Placement keeps GT7's handedness (east = +`pos_x`, north = −`pos_z`), the same as the fitted circuits.
- **To add a real circuit** (for example Mount Panorama):
  1. Download its `highway=raceway` way from OpenStreetMap (Overpass) to `tools/ref/<circuit>_osm.json`.
  2. Run `tools/geo_fit.py` with a lap from that circuit, the way id, the circuit name, the UTM EPSG code (Mount Panorama is UTM 55S, 32755) and `--analysis` for corner labels.
  3. Run `tools/build_replay_app.py`.
  4. Check that the fit's scale is close to 1 and the RMS is a few metres.
- **Running the tools:** use `uv run --isolated --no-project --managed-python --with numpy --with scipy --with pyproj` for `geo_fit.py`, and `--with numpy --with pyproj` for `place_track.py`. `build_replay_app.py` needs no extra packages.

## progress.md format
```markdown
| Date | Session | Circuit | Car | Best | Median | Std dev | Laps ≤1 s | Spins | Off-tracks | Focus corner notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-11 | 6 | Gilles-Villeneuve | SF19 | 1:22.562 | 1:26.410 | 4.94 s | 2 | 2 | 3 | T7 min 140.5 km/h; T14 loss range 0.24–1.42 s |
```

## Style
- New Zealand English, metric units (km/h, m, °C).
- Separate what the data shows from interpretation, and label inferences as inferences.
- Back every claim with lap and corner numbers and the figures.
- Be direct and coach-like. Lead with the biggest time loss, keep it concise, and give a clear next action.
- Don't invent data. If a field is missing or a comparison isn't valid, say so.
- When comparing laps, say which lap was better before you describe what it did differently, so the reader knows straight away which technique to copy. For example, write "Lap 4 was better: braked more lightly (42% against 55%), was off the brake before the apex and carried 138.8 km/h against 119.3 km/h on lap 3", not "On lap 4 you braked more lightly…".