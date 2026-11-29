"""Headless `kb-re apply-profile`, used by Phone Deck to switch profiles without the GUI."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List, Optional

import pytest

from keyboard_re import headless
from keyboard_re.cli import main
from keyboard_re.device_lock import DeviceLock
from keyboard_re.headless import EXIT_CODES, ApplyOutcome, apply_profile_file
from keyboard_re.protocol.executor import ExecutionStatus

ROOT = Path(__file__).resolve().parents[1]


class FakeTransport:
    def __init__(self, fail_open: bool = False) -> None:
        self.fail_open = fail_open
        self.opened = False
        self.closed = False

    def open(self) -> None:
        if self.fail_open:
            raise RuntimeError("Target HID interface not found (VID=0x0C45)")
        self.opened = True

    def close(self) -> None:
        self.closed = True


@dataclass
class FakeDiff:
    """Mirrors ProfileDiff: changed_subsystems is a property."""
    names: List[str] = field(default_factory=list)

    @property
    def changed_subsystems(self) -> List[str]:
        return self.names


def test_fake_diff_matches_real_profile_diff() -> None:
    from keyboard_re.profile_manager import ProfileDiff

    assert isinstance(ProfileDiff.__dict__["changed_subsystems"], property)
    assert isinstance(FakeDiff.__dict__["changed_subsystems"], property)


@dataclass
class FakeResult:
    status: ExecutionStatus
    diff: Optional[FakeDiff] = None
    error: Optional[str] = None


@pytest.fixture
def profile_path(tmp_path: Path) -> Path:
    dst = tmp_path / "OSU.json"
    shutil.copy(ROOT / "profiles" / "OSU.json", dst)
    return dst


@pytest.fixture
def lock_path(tmp_path: Path) -> Path:
    return tmp_path / "device.lock"


def run(path: Path, lock_path: Path, *, transport: Optional[FakeTransport] = None,
        configurator: bool = False, result: Any = None, apply_raises: Optional[Exception] = None,
        calls: Optional[dict] = None) -> ApplyOutcome:
    transport = transport or FakeTransport()
    calls = calls if calls is not None else {}

    def fake_apply(tr: Any, profile: Any, **kwargs: Any) -> Any:
        calls["confirm"] = kwargs["confirm_callback"](None)
        calls["current_state"] = kwargs.get("current_state")
        if apply_raises:
            raise apply_raises
        return result

    return apply_profile_file(
        path,
        transport_factory=lambda: transport,
        lock_factory=lambda: DeviceLock(lock_path),
        configurator_running=lambda: configurator,
        collect=lambda tr: "STATE",
        apply=fake_apply,
    )


def lock_is_free(lock_path: Path) -> bool:
    other = DeviceLock(lock_path)
    ok = other.try_acquire()
    other.release()
    return ok


def test_missing_file_is_bad_profile(tmp_path: Path, lock_path: Path) -> None:
    t = FakeTransport()
    out = run(tmp_path / "Нет.json", lock_path, transport=t)
    assert out.status == "bad_profile"
    assert out.exit_code == 4
    assert out.profile == "Нет"
    assert out.message.startswith("Профиль «Нет» не читается: ")
    assert not t.opened


def test_invalid_json_is_bad_profile(tmp_path: Path, lock_path: Path) -> None:
    bad = tmp_path / "Bad.json"
    bad.write_text("{ not json", encoding="utf-8")
    out = run(bad, lock_path)
    assert out.status == "bad_profile"
    assert out.exit_code == 4


def test_configurator_running_is_busy(profile_path: Path, lock_path: Path) -> None:
    t = FakeTransport()
    out = run(profile_path, lock_path, transport=t, configurator=True)
    assert out.status == "busy"
    assert out.exit_code == 3
    assert out.message == "Закройте конфигуратор клавиатуры или отключите его от клавиатуры"
    assert not t.opened


def test_lock_held_is_busy(profile_path: Path, lock_path: Path) -> None:
    holder = DeviceLock(lock_path)
    assert holder.try_acquire()
    try:
        t = FakeTransport()
        out = run(profile_path, lock_path, transport=t)
    finally:
        holder.release()
    assert out.status == "busy"
    assert out.exit_code == 3
    assert not t.opened


def test_open_failure_is_not_found(profile_path: Path, lock_path: Path) -> None:
    out = run(profile_path, lock_path, transport=FakeTransport(fail_open=True))
    assert out.status == "not_found"
    assert out.exit_code == 2
    assert out.message == "Клавиатура не найдена — подключена ли она?"
    assert lock_is_free(lock_path)


def test_success_is_applied_with_changed(profile_path: Path, lock_path: Path) -> None:
    t = FakeTransport()
    calls: dict = {}
    out = run(profile_path, lock_path, transport=t, calls=calls,
              result=FakeResult(ExecutionStatus.SUCCESS, FakeDiff(["hall"])))
    assert out.status == "applied"
    assert out.exit_code == 0
    assert out.profile == "OSU"
    assert out.changed == ["hall"]
    assert out.message == "Профиль «OSU» применён"
    assert calls == {"confirm": True, "current_state": "STATE"}
    assert t.closed
    assert lock_is_free(lock_path)


def test_no_changes_is_unchanged(profile_path: Path, lock_path: Path) -> None:
    out = run(profile_path, lock_path, result=FakeResult(ExecutionStatus.NO_CHANGES, FakeDiff([])))
    assert out.status == "unchanged"
    assert out.exit_code == 0
    assert out.message == "Профиль «OSU» уже стоит"


def test_failed_is_write_failed_and_closes_transport(profile_path: Path, lock_path: Path) -> None:
    t = FakeTransport()
    out = run(profile_path, lock_path, transport=t,
              result=FakeResult(ExecutionStatus.FAILED, None, "readback mismatch"))
    assert out.status == "write_failed"
    assert out.exit_code == 5
    assert out.message == "Запись профиля «OSU» не удалась: readback mismatch"
    assert t.closed
    assert lock_is_free(lock_path)


def test_aborted_is_error(profile_path: Path, lock_path: Path) -> None:
    out = run(profile_path, lock_path, result=FakeResult(ExecutionStatus.ABORTED, None, "rejected"))
    assert out.status == "error"
    assert out.exit_code == 1


def test_apply_exception_is_error_and_closes_transport(profile_path: Path, lock_path: Path) -> None:
    t = FakeTransport()
    out = run(profile_path, lock_path, transport=t, apply_raises=RuntimeError("boom"))
    assert out.status == "error"
    assert out.exit_code == 1
    assert out.message == "Ошибка: boom"
    assert t.closed
    assert lock_is_free(lock_path)


def test_exit_codes_table() -> None:
    assert EXIT_CODES == {"applied": 0, "unchanged": 0, "not_found": 2, "busy": 3,
                          "bad_profile": 4, "write_failed": 5, "error": 1}


def test_cli_writes_utf8_result_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict = {}

    def fake(path: Path) -> ApplyOutcome:
        seen["path"] = path
        return ApplyOutcome("applied", "Профиль «ОСУ» применён", "ОСУ", ["hall"])

    monkeypatch.setattr(headless, "apply_profile_file", fake)
    out = tmp_path / "результат.json"
    code = main(["apply-profile", str(tmp_path / "ОСУ.json"), "--result", str(out)])
    assert code == 0
    assert seen["path"] == tmp_path / "ОСУ.json"
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data == {"status": "applied", "message": "Профиль «ОСУ» применён", "profile": "ОСУ", "changed": ["hall"]}


def test_cli_returns_outcome_exit_code(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(headless, "apply_profile_file",
                        lambda path: ApplyOutcome("busy", "занято", "OSU", []))
    assert main(["apply-profile", str(tmp_path / "OSU.json")]) == 3
