# CLAUDE.md: GT7 Session Analysis

## Purpose
This folder tracks my Gran Turismo 7 driving across practice sessions, to see whether I'm improving and what to work on next. Each session is analysed from telemetry recorded by **gt7-datalogger** (https://github.com/jbhoorasingh/gt7-datalogger), which runs on my home server.

Your job is to:
1. Turn a new session export (JSON) into a session review document.
2. Compare sessions to find trends, recurring mistakes and progress against earlier targets.
3. Keep `progress.md` up to date.

Folder layout, line map build steps and the map replay app internals are in [docs/development.md](docs/development.md). Read it only when you need them.

## Folders
- `raw/<Circuit>_<Car>/`: exports from the app, never edited. A session export stays as its folder (`gt7-session-NN/`).
- `sessions/`: one review per session, plus its line map files.
- `tools/`: scripts (`line_map.py` and others).
- `progress.md`: one row per session.

**Naming:** `YYYY-MM-DD_<Circuit>_<Car>_session-NN.md`. Use short names without spaces or apostrophes (for example `Gilles-Villeneuve`, `SF19`), and take the session number from `session.id` in the JSON.

## Where the data comes from
gt7-datalogger produces three export formats. Identify each file by its `"format"` field, not by its file name, and handle whichever one you're given.

| `format` | What it is | Contents |
|---|---|---|
| `gt7-datalogger-lap-analysis` | Analysis export | One JSON file with per-lap and per-corner figures against a reference lap (the session's fastest counting lap). No 60 Hz samples. |
| `gt7-datalogger-session` | Session export: a folder (or unzipped archive) | `session.json` (session metadata, race result, and a `laps[]` list pointing at the lap files), `analysis.json` (same format as above) and `laps/lap-NNN-<id>.json`, one `gt7-datalogger-lap` file per lap. |
| `gt7-datalogger-lap` | Single-lap export | One lap's metadata, `events` and 60 Hz `samples`. No reference lap and no corner breakdown. |

**Which file to use for what:**
- Base the review on the analysis (`analysis.json` in a session export).
- Use the lap files' samples to explain *why* something happened: where an off-track or a big moment happened, what the throttle and steering did, or why speed dropped. They're large (about 2 MB a lap), so extract the distance range you need with a script rather than reading the whole file.
- `session.json` has the race result (`final_position`, `final_total_positions`, `race_time_ms`), the full car name, and `counts_for_best` for each lap.
- With only a single-lap export, there is no reference or corner breakdown. Compare it with another lap's samples by distance, and say that the review is limited.

### Reading the lap samples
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
- **A missing key means not done or not known, never zero.**
- Corners appear in **lap order**, which may not start at T1. Corner numbers are the app's authored numbering, not necessarily the official circuit numbering.
- `approach` is the straight before a corner; `to_line` is the run from the last corner to the finish line. Include both when adding up where time went.
- Times are in milliseconds. Show lap times as `m:ss.sss` and corner deltas as seconds to two decimal places.

### Known quirks
- `clean` is `false` on every lap so far, so don't rely on it.
- `fuel.used` reads 0 when fuel consumption is off in the race settings.
- Rear tyre temperatures of 150 °C or more alongside wheelspin events are spin artefacts, not setup data.
- `off_survey` (outside the surveyed road edges) is not the same as `off_track` (GT7's own flag). Report `off_track` as off-tracks.
- The corner, `approach` and `to_line` segments don't quite cover the whole lap. They add up to about 0.16 s less than the lap time, and on a race-start lap several seconds less. Work out time available against the reference lap's segment sum, not its lap time.
- The sample `race_pos` field can read higher than the number of cars on lap 1. Use the lap-end `race_position` and the `session.json` result instead.
- `edges` can contradict `line` after an off-track. Trust `line.*_m` and the `pos_x`/`pos_z` positions.
- `suggested_gear` is often 1–2 gears lower than the gear used on the fastest lap. Don't treat it as advice.
- In races, check `race_pos` changes before calling a slow corner a mistake: it may be an overtake, a defence or traffic.

### Spotting incidents
Treat a corner as a **spin or big moment** when the minimum speed drops below ~20 km/h at a corner that's normally much faster, or `yaw_ratio` is above ~1.2, or there are several `wheelspin` events. Always look at the corner **before** the incident too. The cause is often there (for example, late braking at T1 leading to a spin at T2).

## Workflow: new session
1. Save the export unchanged in `raw/<Circuit>_<Car>/` (same short names as the review file).
2. Check the `format` field. Read the whole analysis before drawing conclusions, and read the lap samples for the incidents and big losses it points to.
3. Write `sessions/<name>.md` using the template below.
4. Build the line map (session exports only; steps in [docs/development.md](docs/development.md#line-map)), and link it in the review's **Data notes**. For an analysis-only export, skip it and say so.
5. Add a row to `progress.md`.
6. Check the previous session's **Targets for next session** against the new data, and report each one as met, not met or not tested.

### Session document template
Keep these headings and table layouts identical across sessions, so files can be compared side by side.

1. **Header table:** date (UTC), circuit and length, car, app version, number of laps, reference lap.
2. **Headline numbers:** best lap, median, standard deviation, laps within 1 s of best, spins, off-tracks, estimated time still available.
3. **Lap times:** lap, time, gap to best, one-line note.
4. **Key findings:** 3–5 at most, ordered by time at stake. Each one names the laps and corners involved and gives the supporting figures in a small table where that helps.
5. **Previous targets:** the outcome for each target from the last session at this circuit and car.
6. **Targets for next session:** checkboxes, each specific and measurable (a brake point, a minimum speed, a lap time).
7. **Metrics to compare across sessions:** see below.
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
