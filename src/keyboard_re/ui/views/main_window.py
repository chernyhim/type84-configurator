"""
Main Window View for IO by Red Square Type 84 Configurator.

Layout:
- Header: title, connection buttons, RU/EN switch
- Left: named profiles sidebar
- Right: keyboard picture, description of the current tab, settings tabs
- Bottom: status bar with Apply / Discard
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Optional

import customtkinter as ctk

from keyboard_re.ui.controller import AppController
from keyboard_re.ui.help import attach_help, tab_description
from keyboard_re.ui.i18n import get_language, t
from keyboard_re.ui.views.dialogs import ConfirmationDialog, ErrorDialog
from keyboard_re.ui.views.dks_view import DKSView
from keyboard_re.ui.views.hall_view import HallView
from keyboard_re.ui.views.keyboard_view import KeyboardView
from keyboard_re.ui.views.macros_view import MacrosView
from keyboard_re.ui.views.per_key_rgb_view import PerKeyRGBView
from keyboard_re.ui.views.profiles_panel import ProfilesPanel
from keyboard_re.ui.views.remap_view import KeyRemapView
from keyboard_re.ui.views.rgb_global_view import RGBGlobalView
from keyboard_re.ui.views.settings_view import SettingsView
from keyboard_re.ui.views.status_bar import StatusBarView
from keyboard_re.ui.views.visualizer_view import VisualizerView

# (internal id, English tab title, view class, attribute name). Ids never depend on language.
TABS = [
    ("rgb_global", "RGB Global", RGBGlobalView, "rgb_view"),
    ("per_key_rgb", "Per-Key RGB", PerKeyRGBView, "per_key_view"),
    ("remap", "Key Remap (L1/L2)", KeyRemapView, "remap_view"),
    ("hall", "Hall / Rapid Trigger", HallView, "hall_view"),
    ("dks", "DKS", DKSView, "dks_view"),
    ("macros", "Macros", MacrosView, "macros_view"),
    ("settings", "Settings", SettingsView, "settings_view"),
    ("visualizer", "Visualizer", VisualizerView, "visualizer_view"),
]


class MainWindow(ctk.CTkFrame):
    """Root application frame hosting all views and workflow dialogs."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        controller: AppController,
        on_language_change: Optional[Callable[[str], None]] = None,
        **kwargs,
    ) -> None:
        super().__init__(master, corner_radius=0, fg_color="transparent", **kwargs)
        self.controller = controller
        self._on_language_change = on_language_change

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_sidebar()
        self._build_content()
        self._build_status_bar()

        self.bind("<Configure>", self._on_window_configure)
        self.controller.subscribe(self._on_controller_update)
        self._on_controller_update()

    # ------------------------------------------------------------------ build
    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, height=50, corner_radius=0, fg_color=("#e4e4e7", "#18181b"))
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(header, text="IO Type 84", font=ctk.CTkFont(size=15, weight="bold")).grid(
            row=0, column=0, padx=15, pady=10, sticky="w"
        )

        btn_box = ctk.CTkFrame(header, fg_color="transparent")
        btn_box.grid(row=0, column=1, padx=15, pady=8, sticky="e")

        self.connect_btn = ctk.CTkButton(btn_box, text=t("Connect USB"), width=120, command=self._on_connect_physical)
        self.connect_btn.grid(row=0, column=0, padx=(0, 6))
        self.mock_btn = ctk.CTkButton(
            btn_box, text=t("Demo mode"), width=110, fg_color="#0284c7", hover_color="#0369a1",
            command=self._on_connect_mock,
        )
        self.mock_btn.grid(row=0, column=1, padx=(0, 6))
        self.disconnect_btn = ctk.CTkButton(
            btn_box, text=t("Disconnect"), width=100, fg_color="#3f3f46", hover_color="#52525b",
            command=self._on_disconnect, state="disabled",
        )
        self.disconnect_btn.grid(row=0, column=2, padx=(0, 14))

        self.lang_switch = ctk.CTkSegmentedButton(
            btn_box, values=["RU", "EN"], width=90, command=self._on_language_selected
        )
        self.lang_switch.set(get_language().upper())
        self.lang_switch.grid(row=0, column=3)

    def _build_sidebar(self) -> None:
        self.profiles_panel = ProfilesPanel(
            self,
            controller=self.controller,
            on_apply=self._on_apply_named_profile,
            on_import=self._on_load_profile,
            on_export=self._on_save_profile,
            on_error=lambda title, msg: ErrorDialog(self, title_text=title, message=msg),
        )
        self.profiles_panel.grid(row=1, column=0, sticky="nsw")
        # Kept for callers/tests that address the file import/export buttons directly.
        self.save_profile_btn = self.profiles_panel.save_profile_btn
        self.load_profile_btn = self.profiles_panel.load_profile_btn

    def _build_content(self) -> None:
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=1, sticky="nsew")
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(2, weight=1)
        self.content = content

        self.keyboard_view = KeyboardView(content, controller=self.controller)
        self.keyboard_view.grid(row=0, column=0, padx=12, pady=(10, 4), sticky="ew")

        self.tab_description = ctk.CTkLabel(
            content, text="", anchor="w", justify="left", text_color=("#52525b", "#a1a1aa"),
            font=ctk.CTkFont(size=12),
        )
        self.tab_description.grid(row=1, column=0, padx=18, pady=(2, 0), sticky="ew")
        content.bind("<Configure>", lambda e: self.tab_description.configure(wraplength=max(200, e.width - 40)))

        self.tabview = ctk.CTkTabview(content, corner_radius=8, command=self._on_tab_changed)
        self.tabview.grid(row=2, column=0, padx=12, pady=(0, 6), sticky="nsew")

        self.tab_scroll_frames: dict[str, ctk.CTkScrollableFrame] = {}
        self._tab_ids: dict[str, str] = {}
        self.help_icons: dict[str, list] = {}
        for tab_id, title_en, view_cls, attr in TABS:
            title = t(title_en)
            self._tab_ids[title] = tab_id
            self.tabview.add(title)
            scroll = ctk.CTkScrollableFrame(self.tabview.tab(title), fg_color="transparent")
            scroll.pack(fill="both", expand=True, padx=2, pady=2)
            self.tab_scroll_frames[title] = scroll
            view = view_cls(scroll, controller=self.controller)
            view.pack(fill="both", expand=True)
            setattr(self, attr, view)
            self.help_icons[tab_id] = attach_help(view, tab_id)

        self.select_tab("rgb_global")

    def _build_status_bar(self) -> None:
        self.status_bar = StatusBarView(
            self,
            controller=self.controller,
            on_apply_clicked=self._on_apply_clicked,
            on_discard_clicked=self._on_discard_clicked,
        )
        self.status_bar.grid(row=2, column=0, columnspan=2, sticky="ew")

    # ------------------------------------------------------------------ tabs
    def tab_title(self, tab_id: str) -> str:
        return next(title for title, tid in self._tab_ids.items() if tid == tab_id)

    def current_tab_id(self) -> str:
        return self._tab_ids.get(self.tabview.get(), "rgb_global")

    def select_tab(self, tab_id: str) -> None:
        self.tabview.set(self.tab_title(tab_id))
        self._on_tab_changed()

    # --------------------------------------------------------------- actions
    def _on_language_selected(self, value: str) -> None:
        lang = value.lower()
        if lang != get_language() and self._on_language_change:
            self._on_language_change(lang)

    def _on_connect_physical(self) -> None:
        self.connect_btn.configure(text=t("Connecting..."), state="disabled")
        self.mock_btn.configure(state="disabled")
        self.update_idletasks()
        try:
            success = self.controller.connect(use_mock=False)
        except Exception as ex:
            success = False
            error = t("Connection error: {error}", error=ex)
        else:
            error = t("Could not connect to the keyboard. Check the USB cable, or try demo mode.")
        self.connect_btn.configure(text=t("Connect USB"))
        if not success:
            self.connect_btn.configure(state="normal")
            self.mock_btn.configure(state="normal")
            detail = self.controller.connection_status_text
            if detail and detail not in ("Disconnected",):
                error = f"{error}\n\n{detail}"
            ErrorDialog(self, title_text=t("Connection failed"), message=error)
        else:
            self.connect_btn.configure(state="disabled")
            self.mock_btn.configure(state="disabled")
            self.disconnect_btn.configure(state="normal")

    def _on_connect_mock(self) -> None:
        self.controller.connect(use_mock=True)

    def _on_disconnect(self) -> None:
        if hasattr(self, "visualizer_view"):
            self.visualizer_view.on_device_disconnected()
        self.controller.disconnect()

    def _on_apply_named_profile(self, name: str) -> None:
        if name == self.controller.active_profile_name:
            # Already open: apply exactly what is on screen (including edits).
            if self.controller.is_dirty:
                self._on_apply_clicked()
            return
        if self.controller.has_unsaved_edits() and not self.profiles_panel.confirm(
            t("Unsaved changes"),
            t("Your changes will be lost. Open “{name}” anyway?", name=name),
        ):
            return
        try:
            self.controller.load_named_profile(name)
        except Exception as ex:
            ErrorDialog(self, title_text=t("Could not open profile"), message=str(ex))
            return
        if not self.controller.is_dirty:
            ErrorDialog(
                self,
                title_text=t("Nothing to apply"),
                message=t("The keyboard already has profile “{name}”.", name=name),
            )
            return
        self._on_apply_clicked()

    def _on_apply_clicked(self) -> None:
        """Open ConfirmationDialog with dry-run write plan."""
        summary = self.controller.get_confirmation_summary()
        if not summary:
            return
        ConfirmationDialog(
            master=self,
            summary=summary,
            diff=self.controller.last_diff,
            on_confirm=self._execute_apply,
        )

    def _execute_apply(self, confirmed: bool) -> None:
        if not confirmed:
            return
        result = self.controller.apply_changes(confirmed=True)
        if not result.is_success:
            ErrorDialog(
                self,
                title_text=t("Apply failed"),
                message=result.error or t("Unknown error while writing to the keyboard."),
            )

    def _on_save_profile(self) -> None:
        """Export current working profile to a JSON file anywhere on disk."""
        if not self.controller.working_profile:
            return
        from tkinter import filedialog

        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            initialfile=f"{self.controller.active_profile_name or 'profile'}.json",
            filetypes=[(t("Profile JSON"), "*.json"), (t("All files"), "*.*")],
            title=t("Export profile"),
        )
        if path:
            try:
                self.controller.save_profile_to_disk(path)
            except Exception as ex:
                ErrorDialog(self, title_text=t("Export failed"), message=str(ex))

    def _on_load_profile(self) -> None:
        """Import a profile JSON from anywhere on disk into the working profile."""
        from tkinter import filedialog

        path = filedialog.askopenfilename(
            filetypes=[(t("Profile JSON"), "*.json"), (t("All files"), "*.*")],
            title=t("Import profile"),
        )
        if path:
            try:
                self.controller.load_profile_from_disk(path)
                self.controller.active_profile_name = None
                self.controller._notify()
            except Exception as ex:
                ErrorDialog(self, title_text=t("Import failed"), message=str(ex))

    def _on_discard_clicked(self) -> None:
        self.controller.discard_all_changes()

    # ------------------------------------------------------------- refresh
    def _on_controller_update(self) -> None:
        connected = self.controller.is_connected
        self.connect_btn.configure(state="disabled" if connected else "normal")
        self.mock_btn.configure(state="disabled" if connected else "normal")
        self.disconnect_btn.configure(state="normal" if connected else "disabled")

        self.profiles_panel.update_display()
        self.keyboard_view.update_display()
        for _tid, _title, _cls, attr in TABS:
            view = getattr(self, attr, None)
            if view is not None:
                view.update_display()
        self.status_bar.update_display()

    def _on_tab_changed(self) -> None:
        prev_tab = self.controller.active_tab
        active_id = self.current_tab_id()
        self.controller.set_active_tab(active_id)
        self.tab_description.configure(text=tab_description(active_id))
        self.keyboard_view.update_display()
        for tid, _title, _cls, attr in TABS:
            if tid in ("rgb_global", "visualizer"):
                continue
            view = getattr(self, attr, None)
            if view is not None:
                view.update_display()
        if hasattr(self, "visualizer_view"):
            if prev_tab == "visualizer" and active_id != "visualizer":
                self.visualizer_view.on_tab_deselected()
            elif active_id == "visualizer":
                self.visualizer_view.on_tab_selected()

    def cleanup(self) -> None:
        """Stop background work and detach from the controller before destroy."""
        try:
            self.controller.unsubscribe(self._on_controller_update)
            # RemapView subscribes itself; drop it so a rebuilt UI leaves no dead callbacks.
            if hasattr(self, "remap_view"):
                self.controller.unsubscribe(self.remap_view.update_display)
        except Exception:
            pass
        if hasattr(self, "visualizer_view"):
            self.visualizer_view.cleanup()

    # -------------------------------------------------------------- layout
    def _on_window_configure(self, event: tk.Event) -> None:
        if event.widget != self:
            return
        if event.width < 100 or event.height < 100:
            return
        self._adapt_keyboard_scale(event.width, event.height)

    def _adapt_keyboard_scale(self, window_width: int, window_height: int) -> None:
        """
        Keyboard picture fits the content width (window minus sidebar) and never takes
        more than ~30% of the window height.
        """
        if not hasattr(self, "keyboard_view"):
            return
        content_width = window_width - ProfilesPanel.WIDTH
        u_from_w = (content_width - 84.0) / 17.5
        u_from_h = (max(180.0, window_height * 0.30) - 20.0) / 6.0
        clamped_u = max(26.0, min(46.0, min(u_from_w, u_from_h)))
        self.keyboard_view.set_u_size(clamped_u)
