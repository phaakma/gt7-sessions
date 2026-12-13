# GT7 lap replay

Replay your Gran Turismo 7 laps on a real map, race them against each other as ghost cars, and see where the time went.

**[Open the app](https://phaakma.github.io/gt7-sessions/)**: it runs in the browser, with nothing to install. It needs an internet connection for the map imagery.

## Where the data comes from

The lap files are recorded by **[gt7-datalogger](https://github.com/jbhoorasingh/gt7-datalogger)** by jbhoorasingh, which captures GT7's live telemetry at 60 times a second. All credit for the recording goes to that project. This repo only reads its exports, so see its own page to set it up.

## Try it with a sample

1. Open the app.
2. Press **Samples**.
3. Pick a file. Comparison files load two laps at once, with the analysis already written.

The sample list reads the `sessions/` folder of this repo, so new samples appear as soon as they're pushed.

## Load your own laps

- **Single laps:** export lap JSON files from gt7-datalogger, then press **Load laps…** or drag the files onto the map. You can load up to three laps at a time.
- **Laps with analysis:** this repo includes a skill, [gt7-lap-compare](.claude/skills/gt7-lap-compare/SKILL.md), that compares two exported lap files and writes one comparison JSON file the app can load. Ask Claude Code to compare two laps with it. You can also upload `SKILL.md` and the two lap files to ChatGPT or Copilot, provided the agent can run code. Load the result like any other lap file.
- **Reset** removes every lap and starts again.

The app recognises the circuit from the lap itself. Laps from a circuit it doesn't know yet are rejected.

## Using the app

### Laps and ghost cars

- The first lap loaded is the **main lap**. Its car is yellow and its line is coloured by speed.
- Other laps on the same circuit run alongside as ghost cars, each in its own colour. Lap names are shown in matching coloured pills throughout the app, so the text doubles as a legend.
- The panel at the top left compares the cars side by side: the gap to the main lap, speed, gear, rpm, and throttle and brake.
- In the lap list, **Main** makes a lap the main lap, **Hide** hides it and **×** removes it.

### Play, pause and skip

![Playback controls](docs/images/play-controls.png)

From left to right: back to the start, back 5 s, back 1 s, **play/pause**, forward 1 s, forward 5 s. Drag the slider to jump anywhere in the lap, and use the drop-down to change the playback speed (0.25× to 8×).

Keyboard shortcuts:

| Key | Action |
|---|---|
| Space | Play or pause |
| ← / → | Back or forward 1 s |
| Shift + ← / → | Back or forward 5 s |
| Home | Back to the start |

Click a corner label on the map to jump to that corner.

### Offset a ghost car

![Offset bar](docs/images/offset-bar.png)

Each ghost lap has an offset bar, so you can line cars up, for example to compare two laps from the same corner. **Back** and **Forward** move the car by the step in the box (in seconds, 1 by default), and **Actual** puts it back where it really was. The current offset is shown above the bar. The main lap is never offset.

### 2D and 3D

The app starts on a **2D map**. Press **3D scene** to drive the lap over 3D terrain, with the car drawn to scale. Pick a camera from the list: drone chase, chase cam, side view (left or right), bird's eye or free camera. Drag or scroll to move the camera, and it keeps following the car from the new position. **Reset** puts the camera back. In 2D, tick **Follow main car** to keep the map centred on the car. **Zoom to circuit** shows the whole track.

### Turn layers on and off

![Layer toggles](docs/images/layer-toggles.png)

- **Lap lines:** the path each car drove.
- **Events:** lockups, wheelspin, kerb strikes and bottoming out, marked where they happened.
- **Corners:** the corner labels.
- **Analysis:** only shown for files that carry analysis, such as comparison files. It starts off. Tick it to colour the track sections where time was lost and show a bookmark bar along the bottom. A bookmark jumps to that section and opens its commentary. **Summary** lists every section by time lost.

### Settings

The cog at the top right sets the theme (System, Light or Dark) and the colour palette. Your choice is remembered in the browser.

## Where the tracks are

- **Real circuits**, such as Circuit Gilles-Villeneuve, are fitted to their actual location, so the lap lines sit on the real track in the imagery.
- **Fictional GT7 circuits**, such as Autodrome Lago Maggiore, have no real location. They're drawn at true scale, on open water somewhere convenient in the country they're supposedly set in (Lago Maggiore sits on Lake Maggiore in Italy). The imagery and terrain under them mean nothing, and the 3D car runs flat on the water.

## Session reviews

Alongside the app, this repo tracks one driver's practice sessions, with progress over time in [progress.md](progress.md).

## For developers

Building the app, adding circuits, line maps and the other scripts are covered in [docs/development.md](docs/development.md).
