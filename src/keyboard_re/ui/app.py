"""
Top-level Application Window for IO by Red Square Type 84 Configurator.
"""

from __future__ import annotations

import sys
from typing import Optional
import customtkinter as ctk

from keyboard_re.ui.controller import AppController
from keyboard_re.ui.i18n import set_language
from keyboard_re.ui.views.main_window import MainWindow


class KeyboardApp(ctk.CTk):
    """Root CustomTkinter application window."""

    def __init__(
        self,
        controller: Optional[AppController] = None,
        auto_connect_mock: bool = False,
    ) -> None:
        super().__init__()

        # Appearance setup
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("IO Type 84 Configurator")
        self.geometry("1180x820")
        self.minsize(860, 560)

        # Controller & View
        self.controller = controller or AppController()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.main_window = self._make_main_window()

        self.protocol("WM_DELETE_WINDOW", self._on_closing)

        if auto_connect_mock:
            self.controller.connect(use_mock=True)

    def _make_main_window(self) -> MainWindow:
        window = MainWindow(self, controller=self.controller, on_language_change=self.change_language)
        window.grid(row=0, column=0, sticky="nsew")
        return window

    def change_language(self, lang: str) -> None:
        set_language(lang)
        self.rebuild_ui()

    def rebuild_ui(self) -> None:
        """Recreate every widget (e.g. after a language switch); controller state is kept."""
        tab = self.main_window.current_tab_id()
        self.main_window.cleanup()
        self.main_window.destroy()
        self.main_window = self._make_main_window()
        self.main_window.select_tab(tab)

    def _on_closing(self) -> None:
        """Handle window close event with safe view and hardware cleanup."""
        try:
            self.main_window.cleanup()
        except Exception:
            pass
        try:
            self.controller.disconnect()
        except Exception:
            pass
        self.destroy()

    def run(self) -> None:
        """Start GUI main event loop."""
        self.mainloop()


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint for GUI launch."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="type84-gui",
        description="Safe GUI configurator for IO by Red Square Type 84 Magnetic Black keyboard.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="type84-gui 1.0.0-rc1 (CB-1/CB-3/RGB-Global verified)",
    )
    parser.add_argument("--mock", action="store_true", help="Launch GUI with mock device pre-connected")
    args = parser.parse_args(argv)

    app = KeyboardApp(auto_connect_mock=args.mock)
    app.run()


if __name__ == "__main__":
    main()
