# GT7 Progress Log

One row per session, newest at the bottom. Full reviews are in `sessions/`; raw exports are in `raw/`.
Compare rows only for the same circuit, layout and car.

| Date | Session | Circuit | Car | Best | Median | Std dev | Laps ≤1 s | Spins | Off-tracks | Focus corner notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-11 | 6 | Gilles-Villeneuve | SF19 | 1:22.562 | 1:26.410 | 4.94 s | 2 | 2 | 3 | T1 brake ~106 m before apex on best lap (late braking caused both spins); T7 min 140.5 km/h; T14 loss range 0.24–1.42 s |
| 2026-12-12 | 10 | Lake Louise Short Track (Reverse) | Jimny XC '18 | 1:25.896 | 1:29.786 (counting 1:27.841) | 4.41 s (counting 2.75 s) | 1 | 0 | 3 | T5 min 112.4 km/h / 4.548 s / spread 1.411 s; T6 min 98.8 km/h / 4.847 s / spread 1.622 s; T7 min 74.0 km/h / 7.085 s / spread 0.955 s. 3-lap race; see session-10_v2 review |
| 2026-12-12 | 16 | Lago Maggiore (Full Course) | Audi TT Cup '16 | 2:14.408 | n/a (only lap 61 exported) | n/a | n/a | 0 | 0 (T6 exit: two wheels off, 121.8 → 95.7 km/h, ~2 s) | T17 min 125.5 km/h; T14 min 138.1 km/h; T6 min 95.1 km/h after kerb strike. Single-lap export, no corner times. Compared against reference lap 68 (2:06.392); see lap-61-vs-ref-lap-68 review |
| 2026-12-12 | 18 | Lago Maggiore (Full Course) | Audi TT Cup '16 | 2:15.332 | 2:18.724 (counting 2:17.654) | 7.04 s (counting 2.23 s) | 1 | 0 (2 big moments, T14 exit) | 2 | T14 min 130.2 km/h / 3.767 s / spread 0.159 s; T13 approach best 6.046 s (10.3–10.6 s on incident laps); T17 min 138.8 km/h / 3.523 s / spread 0.792 s; T6 min 145.6 km/h / 3.288 s / spread 0.234 s. 4-lap race vs humans, P9/12, BoP on |

## Car comparison notes

Use these notes when the same circuit is driven in a different car. Compare absolute values only (lap times, minimum speeds, corner times), never `*_vs_ref`.

### Lago Maggiore (Full Course): Audi TT Cup '16 (Gr.4, FF), session 18 baseline
- **Conditions:** 4-lap race against human drivers, Balance of Performance **on** (confirmed by driver), tune not recorded. Finished P9/12.
- **Pace:** best 2:15.332 (lap 3). *Inference:* lap 4 had about 2:14.4 pace before its T14 off-track (0.98 s up on lap 3 outside the incident).
- **FF traits seen:**
  - Little traction trouble: wheelspin 0–0.5% of each lap, no traction-control activity.
  - The front tyres carried the load: 101–114 °C peak at the front against 69–83 °C at the rear.
  - Every lockup was a front wheel, at T2, T4 and T17. They cost little time.
- **Losses were technique, not car (assessed 2026-12-12):**
  - T14 exit: lifting at the apex with lock still going on caused both off-tracks (~11 s).
  - T17: heavy, long braking on lap 3 against lap 4 (0.9 s).
  - T6: inside exit kerb on lap 3 (~1.0 s).
  - *Inference:* an FR car would be more prone to the snap seen when rejoining at T14, not less.
- **Decision:** stay in the TT Cup until the session 18 targets are met (0 off-tracks, T17 minimum of 135 km/h or more, under 2:14.5). Then run 8 or more practice laps in an FR Gr.4 car with BoP on.
- **What to compare in the FR session:** best, median and spread of lap times; laps within 1 s of best; off-tracks and big moments; T14 minimum speed, corner time and T13 approach time; T17 minimum speed and corner time; T6 minimum speed and corner time; wheelspin %; front and rear tyre temperatures; lockup count and location.
- **Caveat:** session 18 was a race and the comparison session will be practice. Traffic affected laps 2 and 4 of session 18, so compare best lap and per-corner bests more than median and spread.