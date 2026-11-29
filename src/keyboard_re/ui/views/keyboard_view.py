"""
Interactive 75% Keyboard Canvas View for IO by Red Square Type 84.

Renders 84 physical keys on an interactive Tkinter Canvas.
Supports mouse selection of keys with visual highlight.
"""

from __future__ import annotations

import tkinter as tk
from typing import Dict, Optional, Tuple
import customtkinter as ctk

from keyboard_re.ui.i18n import t

from keyboard_re.protocol.keymap import HID_USAGE_NAMES
from keyboard_re.protocol.rgb import EFFECT_CUSTOM
from keyboard_re.ui.controller import AppController
from keyboard_re.ui.layout_data import (
    KEY_BY_LED_SLOT,
    KEY_BY_SWITCH_SLOT,
    TYPE84_LAYOUT,
    KeyDefinition,
)



def _contrast_text(hex_color: str) -> str:
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#000000" if 0.299 * r + 0.587 * g + 0.114 * b > 130 else "#ffffff"


def _muted(text_color: str) -> str:
    return "#3f3f46" if text_color.lower() == "#000000" else "#a1a1aa"


def _fit_font(text: str, key_width: float, base: float) -> int:
    """Largest font (<= base) at which `text` fits in the key (approx. 0.62em per char)."""
    size = base
    if text:
        size = min(base, (key_width - 6) / (0.62 * max(1, len(text))))
    return max(6, int(round(size)))


def _format_remap_badge(name: str) -> str:
    """Format key binding into a compact badge string (<= 6 chars)."""
    short_forms = {
        "Left Ctrl": "Ctrl",
        "Right Ctrl": "Ctrl",
        "L-Ctrl": "Ctrl",
        "R-Ctrl": "Ctrl",
        "Left Shift": "Shft",
        "Right Shift": "Shft",
        "L-Shift": "Shft",
        "R-Shift": "Shft",
        "Left Alt": "Alt",
        "Right Alt": "Alt",
        "L-Alt": "Alt",
        "R-Alt": "Alt",
        "Left Win (GUI)": "Win",
        "Right Win (GUI)": "Win",
        "L-Win": "Win",
        "R-Win": "Win",
        "CapsLock": "Caps",
        "Caps Lock": "Caps",
        "Backspace": "Back",
        "Space": "Spc",
        "Spacebar": "Spc",
        "PageUp": "PgUp",
        "PageDown": "PgDn",
        "Page Up": "PgUp",
        "Page Down": "PgDn",
        "PrintScreen": "Prt",
        "Print Screen": "Prt",
        "ScrollLock": "Scr",
        "Scroll Lock": "Scr",
        "Delete": "Del",
        "Insert": "Ins",
        "NumLock": "Num",
        "KP Enter": "Ent",
        "KPEnter": "Ent",
        "KP /": "KP/",
        "KP *": "KP*",
        "KP -": "KP-",
        "KP +": "KP+",
        "KP .": "KP.",
    }
    cleaned = short_forms.get(name, name)
    if cleaned.startswith("↑"):
        cleaned = "↑"
    elif cleaned.startswith("↓"):
        cleaned = "↓"
    elif cleaned.startswith("←"):
        cleaned = "←"
    elif cleaned.startswith("→"):
        cleaned = "→"
    elif len(cleaned) > 5:
        cleaned = cleaned[:4]
    return f"→ {cleaned}"


class KeyboardView(ctk.CTkFrame):
    """Interactive visual representation of the 75% Type 84 keyboard layout."""

    # Visual configuration constants
    U_SIZE = 40.0        # Default pixels per standard 1u key
    KEY_PADDING = 2.5    # Gap between key caps
    CANVAS_MARGIN = 10.0 # Margin around keyboard plate

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        controller: AppController,
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color=("#f4f4f5", "#18181b"), corner_radius=8, **kwargs)
        self.controller = controller
        self.u_size: float = float(self.U_SIZE)

        # Calculate canvas dimensions based on layout bounds
        self.max_u_x = max(k.x + k.width for k in TYPE84_LAYOUT)
        self.max_u_y = max(k.y + k.height for k in TYPE84_LAYOUT)
        self.canvas_width = int(self.max_u_x * self.u_size + 2 * self.CANVAS_MARGIN)
        self.canvas_height = int(self.max_u_y * self.u_size + 2 * self.CANVAS_MARGIN)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Tkinter Canvas for lightweight, fast rendering (centered)
        self.canvas = tk.Canvas(
            self,
            width=self.canvas_width,
            height=self.canvas_height,
            bg="#09090b",
            highlightthickness=1,
            highlightbackground="#27272a",
        )
        self.canvas.grid(row=0, column=0, padx=10, pady=(6, 2))

        # Info bar container for selected key details and Deselect All button
        self.info_bar = ctk.CTkFrame(self, fg_color="transparent")
        self.info_bar.grid(row=1, column=0, padx=10, pady=(2, 8), sticky="ew")
        self.info_bar.grid_columnconfigure(0, weight=1)

        self.selection_label = ctk.CTkLabel(
            self.info_bar,
            text=t("Click a key on the keyboard layout to inspect identity"),
            font=ctk.CTkFont(size=12),
            text_color="#a1a1aa",
            anchor="w",
        )
        self.selection_label.grid(row=0, column=0, sticky="w")

        self.deselect_btn = ctk.CTkButton(
            self.info_bar,
            text=t("Deselect All"),
            width=90,
            height=26,
            font=ctk.CTkFont(size=11),
            fg_color="#334155",
            hover_color="#475569",
            command=self._on_deselect_all,
        )
        self.deselect_btn.grid(row=0, column=1, sticky="e")

        # Track drawn items for hit testing
        self._key_boxes: Dict[KeyDefinition, Tuple[float, float, float, float]] = {}

        # Drag selection state
        self._drag_start_x: float = 0.0
        self._drag_start_y: float = 0.0
        self._is_dragging: bool = False
        self._drag_shift: bool = False
        self.DRAG_THRESHOLD: float = 5.0

        self.canvas.bind("<ButtonPress-1>", self._on_canvas_press)
        self.canvas.bind("<B1-Motion>", self._on_canvas_motion)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)
        self.render_layout()

    def set_u_size(self, new_u_size: float) -> bool:
        """
        Dynamically scale keyboard canvas size.
        Returns True if size changed and canvas was re-rendered.
        """
        clamped = max(26.0, min(48.0, float(new_u_size)))
        if abs(self.u_size - clamped) < 0.5:
            return False

        self.u_size = clamped
        self.canvas_width = int(self.max_u_x * self.u_size + 2 * self.CANVAS_MARGIN)
        self.canvas_height = int(self.max_u_y * self.u_size + 2 * self.CANVAS_MARGIN)
        self.canvas.configure(width=self.canvas_width, height=self.canvas_height)
        self.render_layout()
        return True

    def render_layout(self) -> None:
        """Render all 84 physical keys on the canvas with Per-Key RGB support."""
        self.canvas.delete("all")
        self._key_boxes.clear()

        matrix = self.controller.get_active_rgb_matrix()
        show_per_key = (
            self.controller.active_tab == "per_key_rgb"
            or (
                self.controller.working_profile
                and self.controller.working_profile.rgb_global
                and self.controller.working_profile.rgb_global.effect == EFFECT_CUSTOM
            )
        )

        for k in TYPE84_LAYOUT:
            x1 = self.CANVAS_MARGIN + k.x * self.u_size + self.KEY_PADDING
            y1 = self.CANVAS_MARGIN + k.y * self.u_size + self.KEY_PADDING
            x2 = x1 + k.width * self.u_size - 2 * self.KEY_PADDING
            y2 = y1 + k.height * self.u_size - 2 * self.KEY_PADDING

            self._key_boxes[k] = (x1, y1, x2, y2)

            is_selected = (
                k.led_slot in self.controller.selected_led_slots
                or k.switch_slot == self.controller.selected_key_slot
            )

            # Determine key fill and text colors
            key_rgb: Optional[Tuple[int, int, int]] = None
            if show_per_key and matrix is not None:
                key_rgb = matrix.get_led(k.led_slot)

            if key_rgb is not None and key_rgb != (0, 0, 0):
                r, g, b = key_rgb
                fill_color = f"#{r:02X}{g:02X}{b:02X}"
                # Perceptual luminance contrast formula
                lum = 0.299 * r + 0.587 * g + 0.114 * b
                text_color = "#000000" if lum > 130 else "#ffffff"
            else:
                fill_color = "#1e293b" if is_selected else "#27272a"
                text_color = "#38bdf8" if is_selected else "#f4f4f5"

            ov = self.controller.get_key_overlay(k.switch_slot)
            if ov.fill and key_rgb is None:
                fill_color = ov.fill
                text_color = _contrast_text(ov.fill)
            if ov.crossed:
                fill_color = "#2a1215"
                text_color = "#fca5a5"

            if is_selected:
                outline_color, outline_width, dash = "#38bdf8", 3, ()
            elif ov.pending:
                outline_color, outline_width, dash = "#f59e0b", 2, (4, 2)
            else:
                outline_color, outline_width, dash = "#3f3f46", 1, ()

            self.canvas.create_rectangle(
                x1, y1, x2, y2,
                fill=fill_color,
                outline=outline_color,
                width=outline_width,
                dash=dash,
                tags=("key", f"led_{k.led_slot}", f"switch_{k.switch_slot}"),
            )

            cx = (x1 + x2) / 2.0
            cy = (y1 + y2) / 2.0
            key_w = x2 - x1
            key_h = y2 - y1
            scale = self.u_size / 40.0

            if ov.sub:
                self.canvas.create_text(
                    x1 + 3, y1 + 2,
                    text=ov.sub,
                    anchor="nw",
                    fill=_muted(text_color),
                    font=("Segoe UI", max(6, int(round(6.5 * scale)))),
                    tags=("sub_label", f"switch_{k.switch_slot}"),
                )
                cy += 3 * scale

            if ov.badge:
                self.canvas.create_text(
                    cx, y2 - 3,
                    text=ov.badge,
                    anchor="s",
                    fill=text_color,
                    font=("Segoe UI", max(6, int(round(6.5 * scale))), "bold"),
                    tags=("badge", f"switch_{k.switch_slot}"),
                )
                cy -= 4 * scale

            main_size = _fit_font(ov.main, key_w, base=(9 if ov.sub else 8) * scale)
            self.canvas.create_text(
                cx, cy,
                text=ov.main,
                fill=text_color,
                font=("Segoe UI", main_size, "bold"),
                tags=("label", f"led_{k.led_slot}"),
            )

            if ov.crossed:
                self.canvas.create_line(
                    x1 + 3, y2 - 3, x2 - 3, y1 + 3,
                    fill="#ef4444", width=2,
                    tags=("crossed", f"switch_{k.switch_slot}"),
                )

        self._update_selection_info()

    def _on_deselect_all(self) -> None:
        """Deselect all keys."""
        self.controller.deselect_all_leds()
        self.render_layout()

    def _on_canvas_press(self, event: tk.Event) -> None:
        """Record drag start coordinates and modifiers."""
        self._drag_start_x = float(event.x)
        self._drag_start_y = float(event.y)
        self._is_dragging = False
        self._drag_shift = bool(event.state & 0x0001)

    def _on_canvas_motion(self, event: tk.Event) -> None:
        """Draw marquee selection rectangle when dragging beyond threshold."""
        dx = abs(event.x - self._drag_start_x)
        dy = abs(event.y - self._drag_start_y)
        if dx >= self.DRAG_THRESHOLD or dy >= self.DRAG_THRESHOLD:
            self._is_dragging = True
            self.canvas.delete("selection_marquee")
            self.canvas.create_rectangle(
                self._drag_start_x,
                self._drag_start_y,
                event.x,
                event.y,
                dash=(4, 3),
                outline="#38bdf8",
                width=1,
                tags="selection_marquee",
            )

    def _on_canvas_release(self, event: tk.Event) -> None:
        """Complete drag selection or handle single-key click."""
        self.canvas.delete("selection_marquee")
        is_shift = self._drag_shift or bool(event.state & 0x0001)

        if self._is_dragging:
            rx1 = min(self._drag_start_x, float(event.x))
            ry1 = min(self._drag_start_y, float(event.y))
            rx2 = max(self._drag_start_x, float(event.x))
            ry2 = max(self._drag_start_y, float(event.y))

            intersected_slots: set[int] = set()
            for k_def, (kx1, ky1, kx2, ky2) in self._key_boxes.items():
                if not (rx2 < kx1 or rx1 > kx2 or ry2 < ky1 or ry1 > ky2):
                    intersected_slots.add(k_def.led_slot)

            if intersected_slots:
                if is_shift:
                    self.controller.add_leds_to_selection(intersected_slots)
                else:
                    self.controller.set_led_selection(intersected_slots)
        else:
            cx = float(event.x)
            cy = float(event.y)
            clicked_key: Optional[KeyDefinition] = None
            for k_def, (kx1, ky1, kx2, ky2) in self._key_boxes.items():
                if kx1 <= cx <= kx2 and ky1 <= cy <= ky2:
                    clicked_key = k_def
                    break

            if clicked_key is not None:
                if is_shift:
                    self.controller.select_led(clicked_key.led_slot, multi=True)
                else:
                    self.controller.select_led(clicked_key.led_slot, multi=False, toggle=False)
            # When clicking in empty space/margin: do not deselect!

        self._is_dragging = False
        self.render_layout()

    def _update_selection_info(self) -> None:
        """Update information label and Deselect button for the currently selected key(s)."""
        sel_leds = self.controller.selected_led_slots
        matrix = self.controller.get_active_rgb_matrix()

        self.deselect_btn.configure(state="normal" if sel_leds else "disabled")

        if len(sel_leds) == 1:
            slot = next(iter(sel_leds))
            k = KEY_BY_LED_SLOT.get(slot)
            if k:
                if self.controller.active_tab == "remap":
                    info = self.controller.get_key_remap_info(k.switch_slot)
                    cur_binding = info.current_name if info else "Default"
                    self.selection_label.configure(
                        text=t("Selected Key: '{label}' ({key_id})  |  Switch: {switch_slot} (0x{switch_slot2:02X})  |  Remap Slot: {remap_slot} (0x{remap_slot2:02X})  |  Binding: {cur_binding}", label=k.label, key_id=k.key_id, switch_slot=k.switch_slot, switch_slot2=k.switch_slot, remap_slot=k.remap_slot, remap_slot2=k.remap_slot, cur_binding=cur_binding),
                        text_color="#f4f4f5",
                    )
                elif self.controller.active_tab == "hall":
                    h_info = self.controller.get_hall_info(k.switch_slot)
                    if h_info:
                        rt_str = f"RT: {h_info.rt_press_mm:.2f}/{h_info.rt_release_mm:.2f} mm" if h_info.is_rt_enabled else "RT: OFF"
                        mod_str = " | [Modified]" if h_info.is_modified else ""
                        self.selection_label.configure(
                            text=t("Selected Key: '{label}' ({key_id})  |  Switch: {switch_slot}  |  Actuation: {actuation_mm:.2f} mm  |  {rt_str}{mod_str}", label=k.label, key_id=k.key_id, switch_slot=k.switch_slot, actuation_mm=h_info.actuation_mm, rt_str=rt_str, mod_str=mod_str),
                            text_color="#f4f4f5",
                        )
                    else:
                        self.selection_label.configure(
                            text=t("Selected Key: '{label}' ({key_id})  |  Switch: {switch_slot}", label=k.label, key_id=k.key_id, switch_slot=k.switch_slot),
                            text_color="#f4f4f5",
                        )
                elif self.controller.active_tab in ("dks", "macros"):
                    d_info = self.controller.get_dks_info(k.switch_slot)
                    if d_info and d_info.is_active:
                        act_names = [HID_USAGE_NAMES.get(a, f"Key_{a}") for a in d_info.actions if a != 0]
                        act_disp = ", ".join(act_names) if act_names else "None"
                        mod_str = " | [Modified]" if d_info.is_modified else ""
                        self.selection_label.configure(
                            text=t("Selected Key: '{label}' ({key_id})  |  DKS Slot: #{dks_slot_index}  |  Actions: [{act_disp}]  |  Down: {make_value_1_mm:.1f}/{make_value_2_mm:.1f} mm{mod_str}", label=k.label, key_id=k.key_id, dks_slot_index=d_info.dks_slot_index, act_disp=act_disp, make_value_1_mm=d_info.make_value_1_mm, make_value_2_mm=d_info.make_value_2_mm, mod_str=mod_str),
                            text_color="#06b6d4",
                        )
                    else:
                        self.selection_label.configure(
                            text=t("Selected Key: '{label}' ({key_id})  |  DKS: Inactive  |  Configure DKS in panel below", label=k.label, key_id=k.key_id),
                            text_color="#f4f4f5",
                        )
                else:
                    color = matrix.get_led(slot) if matrix else (0, 0, 0)
                    hex_c = f"#{color[0]:02X}{color[1]:02X}{color[2]:02X}"
                    self.selection_label.configure(
                        text=t("Selected Key: '{label}' ({key_id})  |  LED Slot: {led_slot} (0x{led_slot2:02X})  |  Switch Slot: {switch_slot} (0x{switch_slot2:02X})  |  Color: {hex_c}", label=k.label, key_id=k.key_id, led_slot=k.led_slot, led_slot2=k.led_slot, switch_slot=k.switch_slot, switch_slot2=k.switch_slot, hex_c=hex_c),
                        text_color="#f4f4f5",
                    )
            else:
                self.selection_label.configure(
                    text=t("Selected LED Slot: {slot}", slot=slot),
                    text_color="#f4f4f5",
                )
        elif len(sel_leds) > 1:
            if self.controller.active_tab == "hall":
                m_info = self.controller.get_multi_hall_info()
                act_str = f"{m_info.actuation_mm:.2f} mm" if not m_info.has_mixed_actuation else "Mixed"
                rt_str = "Mixed" if m_info.has_mixed_rt else ("ON" if m_info.is_rt_enabled else "OFF")
                mod_str = " | [Modified]" if m_info.is_any_modified else ""
                disp_labels = ", ".join(m_info.key_labels[:8])
                more_str = f" ... (+{m_info.count - 8} more)" if m_info.count > 8 else ""
                self.selection_label.configure(
                    text=t("Selected: {count} keys ({disp_labels}{more_str})  |  Actuation: {act_str}  |  RT: {rt_str}{mod_str}  |  Click 'Apply to Selected'", count=m_info.count, disp_labels=disp_labels, more_str=more_str, act_str=act_str, rt_str=rt_str, mod_str=mod_str),
                    text_color="#c084fc",
                )
            else:
                labels = [
                    KEY_BY_LED_SLOT[s].label
                    for s in sorted(sel_leds)
                    if s in KEY_BY_LED_SLOT
                ]
                count = len(sel_leds)
                disp_labels = ", ".join(labels[:8])
                more_str = f" ... (+{count - 8} more)" if count > 8 else ""
                self.selection_label.configure(
                    text=t("Selected: {count} keys ({disp_labels}{more_str})  |  Click color or 'Apply to Selected'", count=count, disp_labels=disp_labels, more_str=more_str),
                    text_color="#38bdf8",
                )
        else:
            if self.controller.active_tab == "remap":
                self.selection_label.configure(
                    text=t("Click key on keyboard canvas to inspect and edit Remap Layer 1 binding"),
                    text_color="#a1a1aa",
                )
            elif self.controller.active_tab == "hall":
                self.selection_label.configure(
                    text=t("Click key to select  |  Drag box to multi-select  |  Shift to add  |  Configure Hall / RT sliders below"),
                    text_color="#a1a1aa",
                )
            elif self.controller.active_tab in ("dks", "macros"):
                self.selection_label.configure(
                    text=t("Click key on keyboard canvas to inspect and configure Dynamic Keystroke (DKS) below"),
                    text_color="#a1a1aa",
                )
            else:
                self.selection_label.configure(
                    text=t("Click key to select  |  Drag box to multi-select  |  Shift to add  |  Paint in Per-Key RGB tab"),
                    text_color="#a1a1aa",
                )

    def update_display(self) -> None:
        """Re-render layout reflecting new selection or state."""
        self.render_layout()
