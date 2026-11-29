import ast
import string
from pathlib import Path

import customtkinter as ctk
import pytest

from keyboard_re.ui import help as _help  # noqa: F401  registers help translations
from keyboard_re.ui import i18n

UI_DIR = Path(__file__).resolve().parents[2] / "src" / "keyboard_re" / "ui"


def ui_keys():
    keys = set()
    for p in UI_DIR.rglob("*.py"):
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "t"
                    and node.args and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                keys.add(node.args[0].value)
    return keys


def fields(template):
    return {name for _, name, _, _ in string.Formatter().parse(template) if name}


def test_every_ui_string_has_russian_translation():
    missing = sorted(k for k in ui_keys() if k not in i18n.RU)
    assert missing == []


def test_russian_templates_use_only_known_placeholders():
    bad = {k: v for k, v in i18n.RU.items() if not fields(v) <= fields(k)}
    assert bad == {}


def test_main_window_builds_in_russian(monkeypatch):
    from keyboard_re.ui.app import KeyboardApp

    i18n.set_language("ru")
    app = KeyboardApp(auto_connect_mock=True)
    app.withdraw()
    try:
        mw = app.main_window
        assert mw.status_bar.apply_btn.cget("text") == "Применить"
        assert mw.connect_btn.cget("text") == "Подключить USB"
        for tab_id in ("rgb_global", "per_key_rgb", "remap", "hall", "dks", "macros", "settings", "visualizer"):
            mw.select_tab(tab_id)
            app.update_idletasks()
        app.controller.set_rgb_brightness(1)  # exercises formatted status text
        app.update_idletasks()
    finally:
        app._on_closing()
