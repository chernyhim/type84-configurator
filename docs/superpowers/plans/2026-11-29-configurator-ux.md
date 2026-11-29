# Configurator UX Overhaul Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the Type 84 configurator readable (real per-key state on the canvas, explained settings, RU/EN), manage profiles in-app, and ship a standalone exe.

**Architecture:** Evolve the existing CustomTkinter UI. New small modules (`ui/i18n.py`, `ui/help.py`, `ui/overlay.py`, `profile_library.py`, `ui/views/profiles_panel.py`) feed the existing views; `AppController` stays the single source of state.

**Tech Stack:** Python 3.9+, CustomTkinter, hidapi, Pillow, PyInstaller.

**Spec:** `docs/superpowers/specs/2026-11-29-configurator-ux-design.md`

## Global Constraints
- No writes to the keyboard outside `AppController.apply_changes` / `headless.apply_profile_file`.
- Profile JSON format unchanged; `kb-re apply-profile <file>` keeps working.
- Profiles live in `<app root>/profiles` (repo root in dev, exe folder when frozen).
- Every user-visible string goes through `t()`; RU and EN both complete.
- Full suite `python -m pytest -q tests` stays green after each task.

## Review Focus
- Profile names with spaces / Cyrillic / characters illegal in Windows filenames → sanitized, still listed with the typed name.
- Rename/create onto an existing name → refused with a message, never overwrites silently.
- Language switch while there are unapplied edits → edits survive (controller not recreated).
- Remap overlay for keys whose L1 record is `function_type 0x02, scancode 0` (firmware default) → shows factory label, not "None".
- Profiles folder missing or a broken JSON inside → panel lists the rest, no crash.

---

### Task 1: i18n core
**Files:** Create `src/keyboard_re/ui/i18n.py`; Test `tests/unit/test_i18n.py`
**Interfaces — Produces:** `t(text: str, **fmt) -> str` (English source string is the key; returns RU translation when language is `"ru"`, falls back to the key), `get_language() -> str`, `set_language(lang: str) -> None` (persists), `settings_path() -> Path` (`%APPDATA%/Type84Configurator/settings.json`, overridable by env `TYPE84_SETTINGS_DIR`), `RU: dict[str, str]`.
- [ ] Tests: `t("Apply Changes")=="Apply Changes"` in en; after `set_language("ru")` → `"Применить"`; unknown key returns itself; `t("{n} modified", n=3)` formats; language persists across `_reload()`; missing or unreadable settings file → default `"ru"`.
- [ ] Implement; run tests; commit.

### Task 2: help tooltips
**Files:** Create `src/keyboard_re/ui/help.py`; Test `tests/unit/test_help.py`
**Interfaces — Produces:** `HELP: dict[str, str]` (topic id → English help text, translated via `t`), `help_icon(parent, topic: str) -> ctk.CTkLabel` ("?" label with hover tooltip), `Tooltip(widget, text_fn: Callable[[], str])`, `tab_description(tab_id: str) -> str`.
- Topics at least: actuation, rt_enable, rt_press, rt_release, dks_points, dks_matrix, remap_layer, remap_disable, rgb_effect, rgb_color_mode, rgb_brightness, rgb_speed, per_key, polling_rate, stability, auto_calibration, game_mode, fn_switch, sleep, debounce, deadzones, os_mode, macros; tab ids rgb_global, per_key_rgb, remap, hall, dks, macros, settings, visualizer.
- [ ] Tests: every topic and tab id has non-empty EN text and an RU translation in `i18n.RU`; `help_icon` creates a widget with text "?".
- [ ] Implement; run; commit.

### Task 3: per-key overlay model
**Files:** Create `src/keyboard_re/ui/overlay.py`; Modify `src/keyboard_re/ui/controller.py` (add method); Test `tests/unit/test_overlay.py`
**Interfaces — Produces:** `@dataclass KeyOverlay(main: str, sub: str = "", fill: str | None = None, badge: str = "", crossed: bool = False, pending: bool = False)`; `AppController.get_key_overlay(switch_slot: int) -> KeyOverlay`.
- remap tab: `main` = current binding short name on active layer (factory label when record is default/firmware-default), `sub` = factory label when different, `crossed` when unbound, `pending` = `is_key_remapped`.
- hall tab: `main` = label, `badge` = actuation `"1.20"`, `fill` from scale 0.1 mm (#38bdf8) → 4.0 mm (#1e3a8a), RT keys badge prefixed `"RT "`; `pending` = `is_key_hall_modified`.
- dks tab: badge `"DKS"` when `is_key_dks`; other tabs: label only.
- [ ] Tests (mock controller): after binding A→B on L1 overlay(A).main=="B", sub=="A", pending; after apply pending False but main still "B"; unbind → crossed; hall actuation 0.40 → badge "0.40" and fill differs from 2.00; firmware-default record shows factory label.
- [ ] Implement; run; commit.

### Task 4: canvas renders overlay
**Files:** Modify `src/keyboard_re/ui/views/keyboard_view.py` (`render_layout`)
- Draw `sub` small at top-left, `main` big centred (font fitted to key width), `badge` bottom, `fill` as key fill (per-key RGB keeps priority), `crossed` → red diagonal, `pending` → dashed amber outline (`dash=(3,2)`).
- [ ] Update `tests/unit/test_ui_*` expectations that assert old badge tags; screenshot check via scratch script for remap + hall tabs; commit.

### Task 5: profile library
**Files:** Create `src/keyboard_re/profile_library.py`; Test `tests/unit/test_profile_library.py`
**Interfaces — Produces:** `app_root() -> Path`; `class ProfileLibrary(directory: Path | None = None)` with `list() -> list[ProfileEntry]` (`ProfileEntry(name: str, path: Path, mtime: float)`, sorted by name, broken JSON skipped), `create(name: str, profile: Profile) -> ProfileEntry`, `save(name: str, profile: Profile) -> ProfileEntry` (overwrite existing), `rename(old: str, new: str) -> ProfileEntry`, `delete(name: str) -> None`, `load(name: str) -> Profile`, `path_for(name) -> Path`. Name = file stem; illegal chars `<>:"/\|?*` replaced by `_`; `create`/`rename` onto existing raise `FileExistsError`.
- [ ] Tests cover each method plus Review Focus names (Cyrillic, spaces, illegal chars, duplicate, missing dir, broken file).
- [ ] Implement; run; commit.

### Task 6: profiles panel + main window layout + language switch
**Files:** Create `src/keyboard_re/ui/views/profiles_panel.py`; Modify `main_window.py`, `app.py`, `controller.py` (`active_profile_name: str | None`, `load_named_profile(name)`, `save_named_profile(name)`), `status_bar.py`; Test `tests/unit/test_ui_profiles_panel.py`
- Layout: header (title, connection buttons, RU/EN segmented toggle) / left sidebar 220 px (profile list; buttons New, Save, Apply, Rename, Delete; Import/Export file as small links) / right: keyboard + tab description line + tabs / status bar.
- Selecting a profile loads it into working profile (diff shown); "Apply" = load + existing confirm dialog. Active profile name shown in status bar.
- Language toggle → `set_language`, then `KeyboardApp.rebuild_ui()` destroys and recreates `MainWindow` with the same controller and selected tab.
- [ ] Tests: panel lists library entries; New creates file from working profile; Rename/Delete go through library; rebuild keeps `controller.working_profile` identity and dirty state.
- [ ] Implement; run; commit.

### Task 7: translate & explain every view
**Files:** Modify all `src/keyboard_re/ui/views/*.py`, `dialogs.py`; extend `i18n.RU`
- Wrap every literal in `t()`; add `help_icon` next to each control listed in Task 2 topics; tab names via `t`; keep internal tab ids language-independent (map by index, not by label).
- [ ] Test `tests/unit/test_i18n_coverage.py`: build MainWindow under `ru`, walk all CTkLabel/CTkButton texts, assert none is in a known-English list (`Apply Changes`, `Discard Changes`, `Connect USB`, `Rapid Trigger`… taken from EN keys whose RU differs).
- [ ] Screenshots in both languages; commit.

### Task 8: visual fixes
**Files:** Modify `src/keyboard_re/visualizer/preview.py`, `hall_view.py`
- Preview: TrueType `segoeui.ttf` (fallback `seguisym.ttf`, then PIL default) sized to key; use `_format_remap_badge`-style short labels instead of `label[:4]`.
- [ ] Test: preview render of arrows key uses a non-default font when available; commit.

### Task 9: exe + docs
**Files:** Modify `run_gui.py`, `type84-configurator.spec`, `README.md`, `CHANGELOG.md`
- `run_gui.py`: if `sys.argv[1] == "apply-profile"` → `keyboard_re.cli.main(sys.argv[1:])` and exit with its code; otherwise GUI. Spec: include `profiles/` handling via `app_root()`, icon optional, `console=False`.
- [ ] Build `pyinstaller type84-configurator.spec`; run `dist/type84-configurator.exe` (GUI opens) and `dist/type84-configurator.exe apply-profile profiles/X.json --result r.json` against mock-free path only when the user OKs a real write; otherwise verify `--help`-level dispatch. README: profiles panel, language, Phone Deck command for exe. Commit.
