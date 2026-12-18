# Developer notes

Everything needed to build and maintain this project: the folder layout, line maps, the replay app internals and the scripts in `tools/`. The user guide is in the [README](../README.md).

## Folder layout
```
gt7-sessions/
├── AGENTS.md          ← standing instructions (loaded every prompt)
├── README.md          ← this file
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
├── .claude/skills/gt7-lap-compare/  ← skill: compare two laps into one replay-app file
│   ├── SKILL.md                      ← self-contained; upload it to ChatGPT/Copilot with two lap files
│   └── compare_laps.py               ← measure / pack (also embedded in SKILL.md)
├── tools/
│   ├── line_map.py                   ← builds the line map from a session export
│   └── line_map_template.html        ← page template used by line_map.py
├── replay/            ← map replay app (index.html)
└── sessions/          ← session reviews, line maps and replay-app files
    ├── <date>_<Circuit>_<Car>_session-NN.md          ← review
    ├── <date>_<Circuit>_<Car>_session-NN_lines.json  ← line map config
    ├── <date>_<Circuit>_<Car>_session-NN_lines.html  ← line map
    └── <date>_<Circuit>_<Car>_lap-NN-vs-NN_comparison.json  ← replay-app comparison file
```

## Line map
A line map draws the driven path of every lap from `pos_x`/`pos_z`, with close-ups of the corners the key findings discuss. It needs lap samples, so build it only from a `gt7-datalogger-session` export. Skip it for an analysis-only export, and say so in the review's **Data notes**.

1. Write `sessions/<name>_lines.json`:
   - `title`, `subtitle`, and `source` (the raw folder).
   - `highlight`: up to 2 lap numbers to colour besides the reference lap, which always gets colour 1. Choose the laps the findings compare (the best example of a fix, an incident lap). Other laps are drawn grey. Never add more colours: 3 is the limit for overlapping lines.
   - `panels`: one per key finding, in finding order. Each has `lo`/`hi` (distance range in m), `corners` (corner numbers whose road-edge ticks to draw), `title` (corner and distance range), and `caption` (one line naming the better lap first, per the Style rule). Optionally add `ann` (`[lap, distance_m, label]` markers, for example an off-track or a snap) and `pad` (m).
   - `table` (optional): `caption`, `head` and `rows`, giving the `line.*_m` figures for the panel corners. This is the accessible table view.
2. Run:
   `uv run --isolated --no-project --managed-python python -I tools/line_map.py raw/<Circuit>_<Car>/gt7-session-NN sessions/<name>_lines.json sessions/<name>_lines.html`
3. Look at it before linking it. Screenshot it with headless Edge (`msedge.exe --headless=new --window-size=1200,1900 --screenshot=<png> file:///<html>`) and check that labels don't collide and that each close-up shows what its caption claims. Every card has its own legend, which moves to the emptiest corner, so check it doesn't cover a line.
4. If the map contradicts a finding (for example a lap that `edges` says was tight is visibly wide), check the numbers and correct the review. `line.*_m` and the positions outrank `edges`.

## Map replay on World Imagery
- Real circuits are fitted to their real location. Of the circuits driven so far, **Circuit Gilles-Villeneuve** and **Brands Hatch** are real.
- GT7 originals (Lago Maggiore, the Lake Louise layout) have no real location. Place them at true scale on open water with `tools/place_track.py`, and never fit them to OpenStreetMap. Site each one in or near its themed home region where there's room (Lago Maggiore on Lake Maggiore, Italy). Use Lake Taupō (the script's default) for circuits with no obvious home. The imagery and elevation under a placed circuit mean nothing, and the 3D car runs flat on the water surface, not on GT7's `pos_y` height.
- **Hosted copy:** GitHub Pages serves the app at https://phaakma.github.io/gt7-sessions/ (deployed by `.github/workflows/pages.yml` on each push to `main` that changes `replay/`). Try it with `sessions/2026-12-13_Lago-Maggiore_TT-Cup_lap-127-vs-68_comparison.json`.
- **The app:** `replay/index.html` uses the ArcGIS Maps SDK for JavaScript with World Imagery. Its **Load laps** button (or dropping several files on the map at once) reads `gt7-datalogger-lap` files in the browser. It holds at most three laps; extra files are skipped with a message, and there is deliberately no folder load. **Reset**, next to **Load laps**, removes every lap and returns the app to its start-up state (2D map, all circuits in view).
  - **Samples** lists the loadable `.json` files in this repo's `sessions/` folder (read through the GitHub API, so a pushed file appears without a redeploy) and loads the one picked. `_lines.json` and `_annotations.json` files are left out.
  - The **Settings** cog sets the theme (System, the default, follows the OS; or Light or Dark) and the colour palette (A. Cobalt, the default; B. Violet; C. Graphite; D. Coral). Choices are saved in the browser's localStorage. The main lap stays yellow and the car and analysis colours are the same in every palette. Add `?theme=light` or `?palette=violet` to the URL to override for one visit.
  - It recognises the circuit by comparing the lap's GT7 coordinates with each registered circuit's outline, then zooms to it.
  - Laps on the same circuit replay together as shadow cars, synced by lap time, with a gap to the main lap at the same distance.
  - Each shadow lap in the lap list has an offset bar: **Back** and **Forward** shift the car by the step in the box (seconds, default 1), **Actual** returns it to zero. The offset is shown above the bar. It moves the car, the gap readout and the playback end; the main lap is never offset.
  - **Lap colours:** the main lap's car is always yellow, and its line is coloured by speed. Each shadow lap gets the first free colour from the palette (cyan, pink, lime and so on) for its car and line. Every mention of a lap in the app is a pill in that lap's colour, so the text works as a legend. That covers the lap list, the comparison headers, the load messages, the bookmark header, and "Lap NN" in analysis popups and commentary. The pills repaint when the main lap changes. A "Lap NN" whose lap isn't loaded gets a grey outline pill. Labels drawn on the map itself stay plain text.
  - A panel floating on the left compares the visible laps side by side, main lap in the first column: gap to the main lap at the same distance (red behind, light blue ahead), km/h, gear, rpm, and throttle and brake bars. The right-hand panel keeps loading, playback, the lap list and layer options.
  - Laps on unregistered circuits are rejected.
  - **3D scene:** drapes the lap lines, events and corner labels over World Imagery on World Elevation, and draws each car as a model scaled to the lap's `wheelbase_m`: open-wheel for Super Formula and similar cars, closed-body otherwise.
    - Camera presets: drone chase, chase cam 1 m behind the car, side view (left or right) and bird's eye.
    - Dragging, scrolling or keyboard navigation moves the camera, and it keeps following from the new position.
  - It opens from disk and needs internet access for the SDK, imagery and elevation.
- **Analysis on the track:** a lap file can carry an `annotations` block, a sibling of `lap` with `"format": "gt7-lap-annotations"`. The app then draws the analysis on that lap's path, in 2D and 3D, once the **Analysis** checkbox is ticked (it starts off, and Reset turns it off again):
  - Each **section** (`id`, `title`, `from_m`, `to_m`, `loss_s`, `kind`, `commentary`, `facts` as `[label, this lap, reference]` rows, `action`) becomes a corridor polygon coloured by `kind` and a bookmark in the bar along the bottom.
  - A bookmark moves the replay to the section start, frames the section (in 3D, looking along the direction of travel) and opens the commentary in a popup docked under the comparison panel. The **Summary** bookmark lists every section by loss.
  - A bookmark or **Zoom to circuit** stops following the car. **Play** picks it up again with the camera preset (3D) or **Follow** setting (2D) in use before, unless you've chosen a camera since.
  - Each **point** (`id`, `section`, `dist_m`, `kind`, `title`, `text`) gets a pulsing marker in 2D. In 3D it gets a neon beacon (beam, bobbing orb, ground ripple) drawn by the render node, with a clickable label at the orb.
  - `kind` is `incident` (red), `brake` (orange), `throttle` (green), `line` (cyan) or `info` (gold).
  - All distances are metres along the annotated lap's own `samples.dist`. Text can quote distances on another basis if `dist_basis` says so.
  - **To make one:** write `sessions/<name>_annotations.json`, then run
    `uv run --isolated --no-project --managed-python python -I tools/annotate_lap.py raw/<Circuit>_<Car>/<lap>.json sessions/<name>_annotations.json sessions/<name>_annotated.json`.
    It checks the distances and ids and writes an annotated copy; the raw lap is never edited. Load the `_annotated.json` file in the app.
- **Lap comparison files:** a `gt7-lap-comparison` file holds two complete lap documents (`laps[]`, annotated lap first), `annotated_lap_id` and one `annotations` block (the format above, with distances along the annotated lap). The app loads both laps from the one file: the annotated lap becomes the main lap with the analysis, and the other becomes its shadow. It needs two free lap slots and loads nothing if it doesn't have them.
  - **To make one:** use the `gt7-lap-compare` skill ([SKILL.md](../.claude/skills/gt7-lap-compare/SKILL.md)). Its `compare_laps.py measure` aligns the two laps by position and drafts the sections with losses and facts. You or the agent then write the commentary, and `compare_laps.py pack` validates it and writes the file. Example: `sessions/2026-12-13_Lago-Maggiore_TT-Cup_lap-127-vs-68_comparison.json`.
  - **Other agents:** upload `SKILL.md` and the two lap files to ChatGPT or Copilot. The script is embedded in SKILL.md, and the agent needs code execution to run it. After editing `compare_laps.py`, run `tools/build_skill.py` to refresh the embedded copy.
- **Car models:** `tools/make_car_models.py` writes each model twice, as `tools/ref/car_<name>.glb` and `tools/ref/car_<name>.json` (flat vertex arrays). `build_replay_app.py` embeds the `.json` arrays, and rebuilding the app is needed after either changes.
  - The app draws the cars itself, in a `RenderNode` inside the scene's render pass and from the same snapshot that sets the camera. That keeps the car and camera in step; layer graphics lag the camera and made the car surge back and forth.
  - Car height and pitch come from a smoothed World Elevation profile, queried once per lap.
- **Testing the 3D scene headless:** use real waiting time, not Edge's `--virtual-time-budget`. With virtual time, the imagery and elevation tiles never load.
- **Registered so far** (in `tools/tracks.json`; don't refit or move them for new sessions):
  - Gilles-Villeneuve: GT7 x-axis mirrored, scale 1.001, 3.0 m RMS from the centreline.
  - Brands Hatch (Grand Prix Circuit): fitted from lap 174 to 25 chained OSM ways, GT7 x-axis mirrored, scale 0.998, 2.7 m RMS. No corner labels yet, because there is no analysis export.
  - Autodrome Lago Maggiore (Full Course): GT7 original, placed from lap 64 (session 18) centred on 46.00, 8.69 on Lake Maggiore, between Oggebbio and Porto Valtravaglia (`"placement": "arbitrary"`, no `fit`).
- **To add a GT7 original circuit:** run `tools/place_track.py` with a lap, the circuit name, `--layout`, `--analysis` for corner labels, and `--at LAT,LON` for its home region. Keep it on open water about 1 km or more from the shore and islands, and clear of other placed circuits. Check the spot on World Imagery first, and use `--rotate` if the water is too narrow. Then run `tools/build_replay_app.py`, and check that the corner directions in the app match the analysis. Placement keeps GT7's handedness (east = +`pos_x`, north = −`pos_z`), the same as the fitted circuits.
- **To add a real circuit** (for example Mount Panorama):
  1. Download its `highway=raceway` way from OpenStreetMap (Overpass) to `tools/ref/<circuit>_osm.json`.
  2. Run `tools/geo_fit.py` with a lap from that circuit, the way id (or, if OSM splits the loop into segments, a comma-separated list of way ids in driving order; `fit.osm_way` in `tracks.json` holds the Brands Hatch list), the circuit name, the UTM EPSG code (Mount Panorama is UTM 55S, 32755) and `--analysis` for corner labels.
  3. Run `tools/build_replay_app.py`.
  4. Check that the fit's scale is close to 1 and the RMS is a few metres.
- **Running the tools:** use `uv run --isolated --no-project --managed-python --with numpy --with scipy --with pyproj` for `geo_fit.py`, and `--with numpy --with pyproj` for `place_track.py`. `build_replay_app.py` needs no extra packages.
