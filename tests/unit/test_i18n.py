import json

import pytest

from keyboard_re.ui import i18n


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    monkeypatch.setenv("TYPE84_SETTINGS_DIR", str(tmp_path))
    i18n._reload()
    yield tmp_path
    i18n._reload()


def test_first_run_defaults_to_russian():
    assert i18n.get_language() == "ru"


def test_english_returns_source_text():
    i18n.set_language("en")
    assert i18n.t("Apply Changes") == "Apply Changes"


def test_russian_translation():
    i18n.set_language("ru")
    assert i18n.t("Apply Changes") == "Применить"


def test_unknown_key_falls_back_to_itself():
    i18n.set_language("ru")
    assert i18n.t("No such string 123") == "No such string 123"


def test_format_arguments():
    i18n.set_language("en")
    assert i18n.t("{n} modified", n=3) == "3 modified"
    i18n.set_language("ru")
    assert i18n.t("{n} modified", n=3) == "изменено: 3"


def test_language_persists(isolated_settings):
    i18n.set_language("en")
    i18n._reload()
    assert i18n.get_language() == "en"
    data = json.loads((isolated_settings / "settings.json").read_text(encoding="utf-8"))
    assert data["language"] == "en"


def test_unreadable_settings_falls_back(isolated_settings):
    (isolated_settings / "settings.json").write_text("{not json", encoding="utf-8")
    i18n._reload()
    assert i18n.get_language() == "ru"


def test_rejects_unknown_language():
    with pytest.raises(ValueError):
        i18n.set_language("de")
