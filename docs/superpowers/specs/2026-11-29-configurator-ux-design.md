# Configurator UX overhaul — design

## Why
The configurator works but is hard to read: the drawn keyboard never shows what is
actually on a key (remaps/Hall values appear only as tiny badges for *unapplied*
edits), settings carry no explanation, profiles need Windows Explorer, and there is
no standalone `.exe`. The user configures the keyboard offline and from Phone Deck
(`kb-re apply-profile <file>`), so both paths must keep working.

## Goals
1. Keyboard canvas shows the real state of every key for the active tab:
   - Remap: big label = what the key sends now on the shown layer, small label = factory key;
     disabled keys crossed out; L1/Fn switch above the canvas.
   - Hall: actuation mm on every key, colour scale (light = sensitive … dark = stiff),
     RT marker on keys with Rapid Trigger.
   - Per-key RGB: key filled with its colour (as today).
   - DKS: marker on keys with DKS.
   - Unapplied edits get a dashed/accent outline so "written" vs "pending" is visible.
2. Every tab has a 1–2 line description; every control has a "?" tooltip in plain words.
3. RU / EN interface with a toggle in the header, remembered between runs.
4. Profile sidebar: list of profiles in `profiles/`, Create (from current state),
   Apply, Rename, Delete, Save-over; no file dialogs needed (import/export stay as extras).
5. Visual fixes: Visualizer arrow glyphs and truncated labels, RT slider "—" value and
   range label, more room for the tabs.
6. One-file `.exe` that runs the GUI and also `apply-profile` for Phone Deck.

## Non-goals
- No protocol changes, no new hardware features.
- No change to the profile JSON format.

## Anti-goals
- Anything that writes to the keyboard without the existing confirm + readback pipeline.
- Breaking `kb-re apply-profile` or moving profiles away from where Phone Deck finds them.

## Approaches
- **Evolve the existing CustomTkinter UI (chosen).** All logic, tests and safety
  pipeline already live there; changes are local to views/controller.
- Rewrite in Qt/web UI: prettier ceiling, but discards ~40k lines of tested code and
  adds heavy deps to an offline exe. Rejected.

## Decisions (builder's calls, stated to the user)
- i18n: `keyboard_re/ui/i18n.py` with `t(key)` and RU/EN dicts; language switch rebuilds
  the main window (controller and its state survive). Setting stored in
  `%APPDATA%/Type84Configurator/settings.json` (falls back silently).
- Profiles dir: `<app root>/profiles` — the repo root in dev, the folder of the exe when
  frozen. Display name = file stem (same as headless output). Rename = file rename.
- Factory key for the remap overlay = the key's own label from the layout
  (TYPE84_LAYOUT), not the device baseline.
- Exe: PyInstaller one-file, windowed; `exe apply-profile X.json [--result f]` dispatches
  to the CLI so Phone Deck can call the exe directly.
