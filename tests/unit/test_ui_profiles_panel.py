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
    ctl.set_rgb_brightness(5)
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
