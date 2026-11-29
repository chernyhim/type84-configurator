import pytest

from pathlib import Path

from keyboard_re.models.state import DeviceState
from keyboard_re.profile_manager import ProfileManager
from keyboard_re.profile_library import ProfileLibrary, app_root


@pytest.fixture
def lib(tmp_path):
    return ProfileLibrary(tmp_path / "profiles")


_CAPTURE = Path(__file__).resolve().parents[2] / "captures" / "experiments" / "read_01_initial_load.json"


def make(name="Working Profile"):
    state = DeviceState.load_json(_CAPTURE)
    return ProfileManager().create_profile_from_state(state, profile_id=1, name=name)


def test_missing_directory_lists_empty(lib):
    assert lib.list() == []


def test_create_and_list_sorted(lib):
    lib.create("Typing", make())
    lib.create("OSU", make())
    assert [e.name for e in lib.list()] == ["OSU", "Typing"]
    assert lib.path_for("OSU").name == "OSU.json"


def test_cyrillic_and_spaces_kept(lib):
    entry = lib.create("Игры и чат", make())
    assert entry.name == "Игры и чат"
    assert lib.load("Игры и чат").profile_id == 1


def test_illegal_filename_chars_replaced(lib):
    entry = lib.create('a/b:c*?', make())
    assert entry.name == "a_b_c__"
    assert entry.path.exists()


def test_empty_name_rejected(lib):
    with pytest.raises(ValueError):
        lib.create("   ", make())


def test_create_onto_existing_raises(lib):
    lib.create("OSU", make())
    with pytest.raises(FileExistsError):
        lib.create("OSU", make())


def test_save_overwrites(lib):
    lib.create("OSU", make("old"))
    lib.save("OSU", make("new"))
    assert lib.load("OSU").name == "new"


def test_rename(lib):
    lib.create("OSU", make())
    entry = lib.rename("OSU", "osu!")
    assert entry.name == "osu!"
    assert [e.name for e in lib.list()] == ["osu!"]


def test_rename_onto_existing_raises(lib):
    lib.create("A", make())
    lib.create("B", make())
    with pytest.raises(FileExistsError):
        lib.rename("A", "B")


def test_delete(lib):
    lib.create("A", make())
    lib.delete("A")
    assert lib.list() == []


def test_broken_json_skipped(lib):
    lib.create("Good", make())
    (lib.directory / "Broken.json").write_text("{nope", encoding="utf-8")
    assert [e.name for e in lib.list()] == ["Good"]


def test_app_root_is_repo_in_dev():
    assert (app_root() / "pyproject.toml").exists()
