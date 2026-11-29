import customtkinter as ctk
import pytest

from keyboard_re.ui import help as uihelp
from keyboard_re.ui import i18n

TOPICS = [
    "actuation", "rt_enable", "rt_press", "rt_release", "dks_points", "dks_matrix",
    "remap_layer", "remap_disable", "rgb_effect", "rgb_color_mode", "rgb_brightness",
    "rgb_speed", "per_key", "polling_rate", "stability", "auto_calibration", "game_mode",
    "fn_switch", "sleep", "debounce", "deadzones", "os_mode", "macros",
]
TABS = ["rgb_global", "per_key_rgb", "remap", "hall", "dks", "macros", "settings", "visualizer"]


@pytest.mark.parametrize("topic", TOPICS)
def test_every_topic_has_english_and_russian_text(topic):
    text = uihelp.HELP[topic]
    assert text.strip()
    assert i18n.RU.get(text, "").strip(), f"no RU translation for help topic {topic}"


@pytest.mark.parametrize("tab", TABS)
def test_every_tab_has_description_in_both_languages(tab):
    i18n.set_language("en")
    en = uihelp.tab_description(tab)
    i18n.set_language("ru")
    ru = uihelp.tab_description(tab)
    assert en.strip() and ru.strip() and en != ru


def test_help_icon_is_question_mark():
    root = ctk.CTk()
    root.withdraw()
    try:
        icon = uihelp.help_icon(root, "actuation")
        assert icon.cget("text") == "?"
    finally:
        root.destroy()


def test_help_icon_unknown_topic_raises():
    with pytest.raises(KeyError):
        uihelp.help_icon(None, "nope")


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_every_help_anchor_found_in_its_tab(lang):
    from keyboard_re.ui.app import KeyboardApp

    i18n.set_language(lang)
    app = KeyboardApp(auto_connect_mock=True)
    app.withdraw()
    try:
        mw = app.main_window
        for tab_id, anchors in uihelp.HELP_ANCHORS.items():
            attached = mw.help_icons.get(tab_id, [])
            assert len(attached) == len(anchors), f"{tab_id}: found {len(attached)} of {len(anchors)}"
    finally:
        app._on_closing()
