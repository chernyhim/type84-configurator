import customtkinter as ctk
import pytest

from keyboard_re.profile_library import ProfileLibrary
from keyboard_re.ui.app import KeyboardApp
from keyboard_re.ui.controller import AppController
from keyboard_re.ui.i18n import get_language
from keyboard_re.ui.views.profiles_panel import ProfilesPanel


@pytest.fixture
def root():
    r = ctk.CTk()
    r.withdraw()
    yield r
    r.destroy()


@pytest.fixture
def ctl(tmp_path):
    c = AppController(profile_library=ProfileLibrary(tmp_path))
    assert c.connect(use_mock=True)
    yield c
    c.disconnect()


def make_panel(root, ctl, errors):
    return ProfilesPanel(
        root, controller=ctl, on_apply=lambda n: None, on_import=lambda: None,
        on_export=lambda: None, on_error=lambda title, msg: errors.append(title),
    )


def test_new_profile_creates_file_and_lists_it(root, ctl):
    errors = []
    panel = make_panel(root, ctl, errors)
    panel.create_profile("Игры")
    assert ctl.profile_library.exists("Игры")
    assert list(panel._rows) == ["Игры"]
    assert ctl.active_profile_name == "Игры"
    assert errors == []


def test_duplicate_name_reports_error(root, ctl):
    errors = []
    panel = make_panel(root, ctl, errors)
    panel.create_profile("A")
    panel.create_profile("A")
    assert len(errors) == 1


def test_select_loads_profile_into_working_copy(root, ctl):
    panel = make_panel(root, ctl, [])
    ctl.set_rgb_brightness(1)
    panel.create_profile("Dim")
    ctl.discard_all_changes()
    panel.create_profile("Bright")
    ctl.set_rgb_brightness(5)
    panel.confirm = lambda title, msg: True
    panel.select("Dim")
    assert ctl.working_profile.rgb_global.brightness == 1
    assert ctl.active_profile_name == "Dim"


def test_rename_and_delete(root, ctl):
    panel = make_panel(root, ctl, [])
    panel.create_profile("Old")
    panel.rename_profile("Old", "New")
    assert list(panel._rows) == ["New"] and ctl.active_profile_name == "New"
    panel.delete_profile("New")
    assert list(panel._rows) == [] and ctl.active_profile_name is None


def test_language_switch_keeps_unsaved_edits(monkeypatch):
    app = KeyboardApp(auto_connect_mock=True)
    app.withdraw()
    try:
        ctl = app.controller
        ctl.set_rgb_brightness(2)
        working = ctl.working_profile
        app.main_window.select_tab("hall")
        app.change_language("ru")
        assert get_language() == "ru"
        assert ctl.working_profile is working and ctl.is_dirty
        assert app.main_window.current_tab_id() == "hall"
        assert app.main_window.connect_btn.cget("text") != "Connect USB"
    finally:
        app._on_closing()


def test_active_profile_is_preselected(root, ctl):
    panel = make_panel(root, ctl, [])
    panel.create_profile("A")
    panel.selected_name = None
    ctl.load_named_profile("A")
    panel.update_display()
    assert panel.selected_name == "A"
    assert panel.apply_btn.cget("state") == "normal"


def test_language_switch_does_not_leak_listeners():
    app = KeyboardApp(auto_connect_mock=True)
    app.withdraw()
    try:
        before = len(app.controller._listeners)
        app.change_language("ru")
        app.change_language("en")
        assert len(app.controller._listeners) == before
    finally:
        app._on_closing()


def test_switching_profile_with_unsaved_edits_asks_first(root, ctl):
    panel = make_panel(root, ctl, [])
    panel.create_profile("A")
    panel.create_profile("B")
    ctl.load_named_profile("A")
    ctl.set_rgb_brightness(1 if ctl.working_profile.rgb_global.brightness != 1 else 2)
    edited = ctl.working_profile
    asked = []
    panel.confirm = lambda title, msg: asked.append(msg) or False
    panel.select("B")
    assert asked and ctl.working_profile is edited and ctl.active_profile_name == "A"
    panel.confirm = lambda title, msg: True
    panel.select("B")
    assert ctl.active_profile_name == "B"


def test_reclicking_active_profile_keeps_edits(root, ctl):
    panel = make_panel(root, ctl, [])
    panel.create_profile("A")
    ctl.set_rgb_brightness(1 if ctl.working_profile.rgb_global.brightness != 1 else 2)
    edited = ctl.working_profile
    panel.confirm = lambda title, msg: pytest.fail("must not ask")
    panel.select("A")
    assert ctl.working_profile is edited


def test_apply_active_profile_applies_what_is_on_screen(monkeypatch):
    import keyboard_re.ui.views.main_window as mw_mod

    app = KeyboardApp(auto_connect_mock=True, controller=AppController(profile_library=ProfileLibrary(
        __import__("pathlib").Path(__import__("tempfile").mkdtemp()))))
    app.withdraw()
    try:
        ctl = app.controller
        ctl.save_named_profile("A", create=True)
        ctl.set_rgb_brightness(1 if ctl.working_profile.rgb_global.brightness != 1 else 2)
        edited = ctl.working_profile
        opened = []
        monkeypatch.setattr(mw_mod, "ConfirmationDialog", lambda **kw: opened.append(kw))
        app.main_window._on_apply_named_profile("A")
        assert ctl.working_profile is edited and opened
    finally:
        app._on_closing()
