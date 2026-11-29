from keyboard_re import launcher


def test_apply_profile_goes_to_cli(monkeypatch):
    seen = {}
    monkeypatch.setattr(launcher, "_run_cli", lambda argv: seen.setdefault("cli", argv) and 5)
    monkeypatch.setattr(launcher, "_run_gui", lambda argv: seen.setdefault("gui", argv))
    code = launcher.main(["apply-profile", "OSU.json", "--result", "r.json"])
    assert seen == {"cli": ["apply-profile", "OSU.json", "--result", "r.json"]}
    assert code == 5


def test_relative_profile_name_resolves_in_profiles_folder(monkeypatch, tmp_path):
    (tmp_path / "OSU.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("TYPE84_PROFILES_DIR", str(tmp_path))
    monkeypatch.chdir(tmp_path.parent)
    seen = {}
    monkeypatch.setattr(launcher, "_run_cli", lambda argv: seen.setdefault("cli", argv) and 0)
    launcher.main(["apply-profile", "OSU"])
    assert seen["cli"] == ["apply-profile", str(tmp_path / "OSU.json")]


def test_no_arguments_opens_gui(monkeypatch):
    seen = {}
    monkeypatch.setattr(launcher, "_run_cli", lambda argv: seen.setdefault("cli", argv))
    monkeypatch.setattr(launcher, "_run_gui", lambda argv: seen.setdefault("gui", argv) or 0)
    assert launcher.main([]) == 0
    assert seen == {"gui": []}


def test_mock_flag_opens_gui(monkeypatch):
    seen = {}
    monkeypatch.setattr(launcher, "_run_gui", lambda argv: seen.setdefault("gui", argv) or 0)
    launcher.main(["--mock"])
    assert seen == {"gui": ["--mock"]}


def test_missing_full_path_is_not_swapped_for_same_named_profile(monkeypatch, tmp_path):
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    (profiles / "osu.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("TYPE84_PROFILES_DIR", str(profiles))
    stale = str(tmp_path / "deck" / "osu.json")
    seen = {}
    monkeypatch.setattr(launcher, "_run_cli", lambda argv: seen.setdefault("cli", argv) and 0)
    launcher.main(["apply-profile", stale])
    assert seen["cli"] == ["apply-profile", stale]
