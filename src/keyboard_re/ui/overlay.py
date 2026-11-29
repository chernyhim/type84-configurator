"""
What the keyboard picture shows on each key for the active tab.

The canvas used to show only the factory label plus tiny badges for *unapplied*
edits, so after Apply a remapped keyboard looked untouched. `key_overlay()` returns
the real state of a key — current binding, actuation depth, DKS — independent of
whether it is already written; `pending` marks what is not written yet.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Dict, Optional, Tuple

from keyboard_re.protocol.keymap import KeyRemapRecord
from keyboard_re.ui.layout_data import KEY_BY_SWITCH_SLOT, KeyDefinition

if TYPE_CHECKING:  # pragma: no cover
    from keyboard_re.ui.controller import AppController


@dataclass(frozen=True)
class KeyOverlay:
    main: str
    sub: str = ""
    fill: Optional[str] = None
    badge: str = ""
    crossed: bool = False
    pending: bool = False


_SHORT = {
    "Escape": "Esc", "Backspace": "Back", "PrintScreen": "Prt", "ScrollLock": "ScrLk",
    "Insert": "Ins", "Delete": "Del", "PageUp": "PgUp", "PageDown": "PgDn",
    "CapsLock": "Caps", "LShift": "Shift", "RShift": "Shift", "LCtrl": "Ctrl", "RCtrl": "Ctrl",
    "LAlt": "Alt", "RAlt": "Alt", "LGui": "Win", "RGui": "Win", "Application/Menu": "Menu",
    "UpArrow": "↑", "DownArrow": "↓", "LeftArrow": "←", "RightArrow": "→",
    "NumLock": "Num", "KPSlash": "Num /", "KPAsterisk": "Num *", "KPMinus": "Num -",
    "KPPlus": "Num +", "KPEnter": "Num ↵", "KPDot": "Num .", "NonUSBackslash": "\\",
}

# Fn-layer hardware functions (record type 0x0D). Only codes confirmed in
# docs/KEYMAP_PROTOCOL.md get a name; the rest are shown by code.
_HW_FUNCTIONS = {0x0D: "LED+", 0x0E: "LED−", 0x0F: "LED spd", 0x10: "LED mode"}

# Hall actuation colour scale: shallow (sensitive) = light, deep (stiff) = dark.
_SCALE_LIGHT = (0x7D, 0xD3, 0xFC)
_SCALE_DARK = (0x1E, 0x3A, 0x8A)
_SCALE_MIN_MM, _SCALE_MAX_MM = 0.1, 4.0


def short_binding_name(name: str) -> str:
    if name in _SHORT:
        return _SHORT[name]
    if name.startswith("KP") and len(name) == 3:
        return f"Num {name[2]}"
    if len(name) == 2 and not name.isalnum():
        return f"{name[0]} {name[1]}"
    if len(name) == 2 and name[0].isdigit():
        return f"{name[0]} {name[1]}"
    return name


def record_label(rec: KeyRemapRecord) -> str:
    if rec.is_empty:
        return "OFF"
    if rec.is_dks:
        return f"DKS {rec.dks_slot_index}"
    if rec.page_type == 0x0D:
        code = rec.special or rec.scancode
        return _HW_FUNCTIONS.get(code, f"Fn·{code:02X}")
    if rec.page_type == 0x03:
        return "Media"
    return short_binding_name(rec.hid_name)


def actuation_colour(mm: float) -> str:
    f = (min(max(mm, _SCALE_MIN_MM), _SCALE_MAX_MM) - _SCALE_MIN_MM) / (_SCALE_MAX_MM - _SCALE_MIN_MM)
    r, g, b = (round(a + (c - a) * f) for a, c in zip(_SCALE_LIGHT, _SCALE_DARK))
    return f"#{r:02X}{g:02X}{b:02X}"


@lru_cache(maxsize=4)
def factory_keymaps(capture_path: str) -> Tuple[Dict[int, bytes], Dict[int, bytes]]:
    """Factory L1 / Fn-layer records per remap slot, from the bundled factory capture."""
    from keyboard_re.models.state import DeviceState

    try:
        state = DeviceState.load_json(Path(capture_path))
    except Exception:
        return {}, {}
    l1 = {s: r.to_bytes() for s, r in state.remap_l1.slots.items()} if state.remap_l1 else {}
    l2 = {s: r.to_bytes() for s, r in state.remap_l2.slots.items()} if state.remap_l2 else {}
    return l1, l2


def _remap_overlay(ctl: "AppController", k: KeyDefinition) -> KeyOverlay:
    layer = ctl.active_remap_layer
    table = None
    if ctl.working_profile is not None:
        table = ctl.working_profile.remap_l2 if layer == 2 else ctl.working_profile.remap
    rec = table.slots.get(k.remap_slot) if table is not None else None
    pending = ctl.is_key_remapped(k.switch_slot, layer=layer)
    if rec is None:
        return KeyOverlay(main=k.label, pending=pending)

    l1, l2 = factory_keymaps(str(ctl.default_capture_path))
    factory = (l2 if layer == 2 else l1).get(k.remap_slot)
    is_factory = factory is not None and factory == rec.to_bytes()
    # A key that sends its own factory L1 key (e.g. Shift on the Fn layer) is shown plainly.
    if l1.get(k.remap_slot) == rec.to_bytes():
        return KeyOverlay(main=k.label, pending=pending)
    # L1 "firmware default" record (02 00 00 00) means the key's own factory function.
    firmware_default = layer == 1 and rec.page_type == 0x02 and rec.scancode == 0 and not rec.is_empty

    if layer == 1 and (is_factory or firmware_default):
        return KeyOverlay(main=k.label, pending=pending)
    if layer == 2 and rec.is_empty:
        # Empty Fn-layer slot: the key keeps its firmware behaviour on Fn.
        return KeyOverlay(main=k.label, pending=pending)

    main = record_label(rec)
    if layer == 1 and rec.is_empty:
        return KeyOverlay(main="OFF", sub=k.label, crossed=True, pending=pending)
    sub = k.label if main != k.label else ""
    return KeyOverlay(main=main, sub=sub, pending=pending)


def _hall_overlay(ctl: "AppController", k: KeyDefinition) -> KeyOverlay:
    info = ctl.get_hall_info(k.switch_slot)
    if info is None:
        return KeyOverlay(main=k.label)
    if info.is_rt_enabled:
        badge = f"RT {info.rt_press_mm:.2f}"
    else:
        badge = f"{info.actuation_mm:.2f}"
    return KeyOverlay(
        main=k.label,
        badge=badge,
        fill=actuation_colour(info.actuation_mm),
        pending=ctl.is_key_hall_modified(k.switch_slot),
    )


def key_overlay(ctl: "AppController", switch_slot: int) -> KeyOverlay:
    k = KEY_BY_SWITCH_SLOT.get(switch_slot)
    if k is None:
        return KeyOverlay(main="")
    tab = ctl.active_tab
    if tab == "remap":
        return _remap_overlay(ctl, k)
    if tab == "hall":
        return _hall_overlay(ctl, k)
    if tab in ("dks", "macros"):
        if ctl.is_key_dks(switch_slot):
            return KeyOverlay(main=k.label, badge="DKS", pending=ctl.is_key_dks_modified(switch_slot))
        return KeyOverlay(main=k.label)
    return KeyOverlay(main=k.label)
