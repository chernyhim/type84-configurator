# IO by Red Square Type 84 Magnetic Black — Toolkit & Configurator

Open-source reverse-engineering toolkit and safe graphical configurator for the **IO by Red Square Type 84 Magnetic Black** magnetic keyboard (USB VID `0x0C45`, PID `0x80D6`).

This application completely replaces the proprietary vendor software, providing a transparent, secure, and extensible interface for configuring analog Hall effect sensors, RGB lighting, key layouts, DKS, macros, and system settings.

---

## Key Features

* **Interactive GUI Configurator**:
  * Visual representation of 84 physical keyboard keys.
  * Sleek dark theme interface (CustomTkinter).
  * 7 specialized configuration tabs:
    1. **RGB Global** — 26 verified lighting effects, speed, brightness, directions, and color palettes.
    2. **Per-Key RGB** — Per-key LED palette customization, marquee drag-selection, multi-key group coloring.
    3. **Key Remap (L1/L2)** — Key remapping for Base Layer (L1) and Fn Layer (L2) with hardware-level protection for system keys (`Fn`, `F1..F12`).
    4. **Hall / Rapid Trigger** — Actuation point tuning (0.10–4.00 mm) and Rapid Trigger press/release sensitivity (0.02–2.50 mm).
    5. **DKS (Dynamic Keystrokes)** — 4 stroke threshold points (Make 1/2, Break 1/2) with independent state matrices (Tap / Hold).
    6. **Macros** — Visual macro editor with configurable delays and press/release sequences.
    7. **Settings** — Polling rate (up to 8000 Hz), Windows key lock (Game Mode), Stability Mode, sleep timer.
* **Profile Management**:
  * Save configurations to human-readable JSON files (`Save Profile...`).
  * Load profiles from disk (`Load Profile...`) with automatic diff computation against hardware state.
  * **`Discard Changes`** button for instant rollback of unapplied edits to the current hardware configuration.
* **Simulation Mode (Mock Mode)**:
  * Full GUI functionality in offline mode without hardware connected (`--mock`).
* **Analytical CLI (`kb-re`)**:
  * Parse, assemble, validate, and diff binary and JSON memory captures.
  * Inspect verified lighting catalog (`kb-re rgb-catalog`).
  * Generate dry-run write plans without touching hardware (`kb-re plan`).

---

## ⚠️ Hardware Safety Warning

> [!WARNING]
> Clicking **Apply Changes** sends configuration commands to the keyboard microcontroller over the USB HID Vendor protocol.
> * Prior to any physical write, a **preflight confirmation dialog (Dry-Run Plan)** is displayed, listing affected subsystems, opcodes, packet counts, and exact byte mutations.
> * Always verify the change summary before clicking **Confirm & Apply**.
> * The keyboard is safeguarded by an integrated `SafetyFilteredTransport`: writes are restricted strictly to verified memory ranges. Protected keys (`Fn`) are blocked from accidental erasure.
> * Following every write transaction, an automatic read-back audit is executed. If unexpected mutations are detected, execution halts immediately.

---

## System Requirements

* **OS**: Windows 10 / 11 (for direct USB HID communication via the Windows HID API).
  *(Mock Mode is supported on any operating system, including Linux and macOS).*
* **Python**: 3.9 or newer.
* **Dependencies**: `customtkinter`, `hidapi`, `pillow`, `opencv-python` (Visualizer), `setuptools`.

---

## Installation

Clone the repository and install the project in editable mode:

```bash
git clone https://github.com/your-repo/keyboard-re.git
cd keyboard-re
pip install -e .
```

---

## Running the Application

### 1. Launch Configurator (GUI)

Via console entrypoint:
```bash
type84-gui
```

Or via CLI command:
```bash
kb-re gui
```

### 2. Safe Mock Mode (No Hardware Required)

For UI exploration, offline profile preparation, or development:
```bash
type84-gui --mock
```
or
```bash
kb-re gui --mock
```

---

## Working with Profiles

1. **Connection**: click **`Connect USB`** for the keyboard, or **`Demo mode`** to explore without hardware.
2. **Interface language**: the **RU / EN** switch in the header (remembered between runs).
3. **Reading the keyboard picture**: it shows the real state of every key for the open tab —
   *Key Remap*: big = what the key sends now, small = factory key, crossed = disabled (L1 / Fn layer);
   *Hall*: actuation depth in mm on each key (light = sensitive, dark = stiff), `RT` = Rapid Trigger;
   *DKS*: keys with DKS. A dashed amber outline means the change is not written to the keyboard yet.
   Every setting has a **?** with a plain-language explanation.
4. **Profiles sidebar** (files in the `profiles` folder next to the app):
   * **New** — save the current settings as a profile; **Save** — overwrite the selected one;
   * click a profile to open it for editing, **Apply to keyboard** to write it (you see the changes first);
   * **Rename / Delete**; **Import... / Export...** for JSON files elsewhere on disk.
5. **Applying**: **`Apply Changes`** shows the dry-run plan, then writes and verifies by readback.
   **`Discard Changes`** returns to what the keyboard has.

### Phone Deck / Stream Deck

Apply a profile without opening the window (same safety pipeline, exit code + optional JSON result):

```powershell
type84-configurator.exe apply-profile OSU --result result.json
```

A bare name is looked up in the `profiles` folder next to the exe; a full path also works.
With the Python package installed: `kb-re apply-profile profiles/OSU.json`.
Exit codes: 0 applied / already set, 2 keyboard not found, 3 busy (configurator open), 4 bad profile, 5 write failed.

### Building the exe

```powershell
pip install pyinstaller
python -m PyInstaller --noconfirm type84-configurator.spec
```

The result is `dist/type84-configurator.exe`; put a `profiles` folder next to it.

---

## Command-Line Interface (`kb-re`)

The CLI offers utilities for diagnostics, analysis, and verification:

```bash
# General CLI help
kb-re --help

# Launch graphical interface
kb-re gui [--mock]

# View verified RGB effects catalog
kb-re rgb-catalog

# Build dry-run write plan for actuation point modification
kb-re plan --key W --actuation 1.20

# Inspect saved state capture
kb-re inspect captures/experiments/read_01_initial_load.json --section all

# Byte-level diff between two captures
kb-re diff dump1.bin dump2.bin
```

---

## Testing

Run the automated test suite:
```bash
python -m pytest -v
```

Run UI smoke tests:
```bash
python scratch/smoke_test_remap_ui.py
python scratch/smoke_test_hall_ui.py
python scratch/smoke_test_dks_ui.py
python scratch/smoke_test_settings_ui.py
```

---

## License

This project is distributed for research and personal hardware configuration purposes.
