"""
Sidebar with the user's named profiles (files in <app root>/profiles).

Click a profile to load it for editing (changes show as "unsaved" until applied),
"Apply" loads and writes it to the keyboard through the usual confirm dialog.
"""

from __future__ import annotations

from tkinter import messagebox
from typing import Callable, Dict, Optional

import customtkinter as ctk

from keyboard_re.ui.controller import AppController
from keyboard_re.ui.help import Tooltip
from keyboard_re.ui.i18n import t

ACTIVE_FG = ("#bfdbfe", "#1e3a8a")
IDLE_FG = ("#e4e4e7", "#27272a")


class ProfilesPanel(ctk.CTkFrame):
    WIDTH = 250

    def __init__(
        self,
        master,
        controller: AppController,
        on_apply: Callable[[str], None],
        on_import: Callable[[], None],
        on_export: Callable[[], None],
        on_error: Callable[[str, str], None],
        **kwargs,
    ) -> None:
        super().__init__(master, width=self.WIDTH, corner_radius=0, fg_color=("#f4f4f5", "#1c1c1f"), **kwargs)
        self.controller = controller
        self._on_apply = on_apply
        self._on_error = on_error
        self.selected_name: Optional[str] = None
        self._rows: Dict[str, ctk.CTkButton] = {}
        self.confirm: Callable[[str, str], bool] = lambda title, msg: messagebox.askyesno(title, msg, parent=self)

        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(self, text=t("Profiles"), font=ctk.CTkFont(size=14, weight="bold"), anchor="w").grid(
            row=0, column=0, padx=12, pady=(12, 4), sticky="ew"
        )

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list_frame.grid(row=1, column=0, padx=6, pady=0, sticky="nsew")
        self.list_frame.grid_columnconfigure(0, weight=1)

        self.empty_label = ctk.CTkLabel(
            self.list_frame,
            text=t("No profiles yet.\nPress “New” to save the current settings."),
            text_color=("#71717a", "#a1a1aa"),
            justify="left",
            wraplength=200,
        )

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=2, column=0, padx=10, pady=(6, 4), sticky="ew")
        actions.grid_columnconfigure((0, 1), weight=1)

        self.apply_btn = ctk.CTkButton(
            actions, text=t("Apply to keyboard"), height=32, fg_color="#2563eb", hover_color="#1d4ed8",
            command=self._apply_selected,
        )
        self.apply_btn.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        Tooltip(self.apply_btn, lambda: t("Load the selected profile and write it to the keyboard (you will see what changes first)."))

        self.new_btn = self._small(actions, t("New"), self._new, 1, 0)
        Tooltip(self.new_btn, lambda: t("Save the current settings as a new profile."))
        self.save_btn = self._small(actions, t("Save"), self._save, 1, 1)
        Tooltip(self.save_btn, lambda: t("Overwrite the selected profile with the current settings."))
        self.rename_btn = self._small(actions, t("Rename"), self._rename, 2, 0)
        self.delete_btn = self._small(actions, t("Delete"), self._delete, 2, 1, danger=True)

        files = ctk.CTkFrame(self, fg_color="transparent")
        files.grid(row=3, column=0, padx=10, pady=(0, 10), sticky="ew")
        files.grid_columnconfigure((0, 1), weight=1)
        self.load_profile_btn = ctk.CTkButton(
            files, text=t("Import..."), height=24, fg_color="transparent", border_width=1,
            text_color=("#3f3f46", "#a1a1aa"), command=on_import,
        )
        self.load_profile_btn.grid(row=0, column=0, sticky="ew", padx=(0, 3))
        self.save_profile_btn = ctk.CTkButton(
            files, text=t("Export..."), height=24, fg_color="transparent", border_width=1,
            text_color=("#3f3f46", "#a1a1aa"), command=on_export,
        )
        self.save_profile_btn.grid(row=0, column=1, sticky="ew", padx=(3, 0))

        self.refresh()

    def _small(self, parent, text, cmd, row, col, danger=False) -> ctk.CTkButton:
        btn = ctk.CTkButton(
            parent, text=text, height=28, command=cmd,
            fg_color=("#fecaca", "#7f1d1d") if danger else ("#d4d4d8", "#3f3f46"),
            hover_color=("#fca5a5", "#991b1b") if danger else ("#a1a1aa", "#52525b"),
            text_color=("#18181b", "#f4f4f5"),
            font=ctk.CTkFont(size=12),
        )
        btn.grid(row=row, column=col, sticky="ew", padx=(0 if col == 0 else 3, 3 if col == 0 else 0), pady=2)
        return btn

    # ------------------------------------------------------------------ list
    def refresh(self) -> None:
        for btn in self._rows.values():
            btn.destroy()
        self._rows.clear()
        entries = self.controller.profile_library.list()
        if self.controller.active_profile_name and self.selected_name is None:
            self.selected_name = self.controller.active_profile_name
        names = [e.name for e in entries]
        if self.selected_name not in names:
            self.selected_name = None
        if not entries:
            self.empty_label.grid(row=0, column=0, padx=6, pady=6, sticky="w")
        else:
            self.empty_label.grid_forget()
        for i, entry in enumerate(entries):
            btn = ctk.CTkButton(
                self.list_frame, text=entry.name, anchor="w", height=30,
                text_color=("#18181b", "#f4f4f5"),
                command=lambda n=entry.name: self.select(n),
            )
            btn.grid(row=i, column=0, sticky="ew", pady=2)
            self._rows[entry.name] = btn
        self._update_states()

    def _update_states(self) -> None:
        if self.selected_name is None and self.controller.active_profile_name in self._rows:
            self.selected_name = self.controller.active_profile_name
        connected = self.controller.is_connected
        for name, btn in self._rows.items():
            active = name == self.controller.active_profile_name
            selected = name == self.selected_name
            label = f"● {name}" if active else name
            btn.configure(text=label, fg_color=ACTIVE_FG if selected else IDLE_FG, hover_color=("#93c5fd", "#1d4ed8"))
        has_sel = self.selected_name is not None
        state = lambda ok: "normal" if ok else "disabled"  # noqa: E731
        self.apply_btn.configure(state=state(connected and has_sel))
        self.new_btn.configure(state=state(connected))
        self.save_btn.configure(state=state(connected and has_sel))
        self.rename_btn.configure(state=state(has_sel))
        self.delete_btn.configure(state=state(has_sel))
        self.save_profile_btn.configure(state=state(connected))
        self.load_profile_btn.configure(state=state(connected))

    def update_display(self) -> None:
        names = {e.name for e in self.controller.profile_library.list()}
        if names != set(self._rows):
            self.refresh()
        else:
            self._update_states()

    # --------------------------------------------------------------- actions
    def select(self, name: str) -> None:
        if name == self.controller.active_profile_name:
            self.selected_name = name  # already open: keep the edits on screen
            self._update_states()
            return
        if self.controller.is_connected and self.controller.has_unsaved_edits() and not self.confirm(
            t("Unsaved changes"),
            t("Your changes will be lost. Open “{name}” anyway?", name=name),
        ):
            return
        self.selected_name = name
        if self.controller.is_connected:
            try:
                self.controller.load_named_profile(name)
            except Exception as ex:
                self._on_error(t("Could not open profile"), str(ex))
        self._update_states()

    def _apply_selected(self) -> None:
        if self.selected_name:
            self._on_apply(self.selected_name)

    def _ask_name(self, title: str, initial: str = "") -> Optional[str]:
        dialog = ctk.CTkInputDialog(text=t("Profile name:"), title=title)
        if initial:
            try:
                dialog._entry.insert(0, initial)  # CTkInputDialog has no public initial value
            except Exception:
                pass
        name = dialog.get_input()
        return name.strip() if name and name.strip() else None

    def create_profile(self, name: str) -> None:
        try:
            self.controller.save_named_profile(name, create=True)
        except FileExistsError:
            self._on_error(t("Profile exists"), t("A profile named “{name}” already exists.", name=name))
            return
        except Exception as ex:
            self._on_error(t("Could not save profile"), str(ex))
            return
        self.selected_name = self.controller.active_profile_name
        self.refresh()

    def rename_profile(self, old: str, new: str) -> None:
        try:
            self.controller.rename_named_profile(old, new)
        except FileExistsError:
            self._on_error(t("Profile exists"), t("A profile named “{name}” already exists.", name=new))
            return
        except Exception as ex:
            self._on_error(t("Could not rename profile"), str(ex))
            return
        self.selected_name = self.controller.profile_library.path_for(new).stem
        self.refresh()

    def delete_profile(self, name: str) -> None:
        self.controller.delete_named_profile(name)
        self.selected_name = None
        self.refresh()

    def _new(self) -> None:
        name = self._ask_name(t("New profile"))
        if name:
            self.create_profile(name)

    def _save(self) -> None:
        if not self.selected_name:
            return
        if not messagebox.askyesno(
            t("Save profile"),
            t("Overwrite “{name}” with the current settings?", name=self.selected_name),
            parent=self,
        ):
            return
        try:
            self.controller.save_named_profile(self.selected_name, create=False)
        except Exception as ex:
            self._on_error(t("Could not save profile"), str(ex))
        self.refresh()

    def _rename(self) -> None:
        if not self.selected_name:
            return
        new = self._ask_name(t("Rename profile"), self.selected_name)
        if new and new != self.selected_name:
            self.rename_profile(self.selected_name, new)

    def _delete(self) -> None:
        if not self.selected_name:
            return
        if messagebox.askyesno(
            t("Delete profile"),
            t("Delete profile “{name}”? The file will be removed.", name=self.selected_name),
            icon="warning",
            parent=self,
        ):
            self.delete_profile(self.selected_name)
