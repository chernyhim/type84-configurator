"""Device lock shared by the GUI and the headless apply-profile command."""

from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from keyboard_re.device_lock import DeviceBusy, DeviceLock, is_configurator_running


def test_second_lock_on_same_file_fails(tmp_path: Path) -> None:
    p = tmp_path / "device.lock"
    a = DeviceLock(p)
    assert a.try_acquire()
    try:
        assert not DeviceLock(p).try_acquire()
    finally:
        a.release()


def test_release_frees_lock(tmp_path: Path) -> None:
    p = tmp_path / "device.lock"
    a = DeviceLock(p)
    assert a.try_acquire()
    a.release()
    b = DeviceLock(p)
    assert b.try_acquire()
    b.release()


def test_release_without_acquire_is_harmless(tmp_path: Path) -> None:
    DeviceLock(tmp_path / "device.lock").release()


def test_context_manager_raises_busy(tmp_path: Path) -> None:
    p = tmp_path / "device.lock"
    a = DeviceLock(p)
    assert a.try_acquire()
    try:
        with pytest.raises(DeviceBusy):
            with DeviceLock(p):
                pass
    finally:
        a.release()


def test_context_manager_releases_on_exit(tmp_path: Path) -> None:
    p = tmp_path / "device.lock"
    with DeviceLock(p):
        pass
    b = DeviceLock(p)
    assert b.try_acquire()
    b.release()


def test_lock_held_by_other_process(tmp_path: Path) -> None:
    p = tmp_path / "device.lock"
    src = Path(__file__).resolve().parents[1] / "src"
    code = textwrap.dedent(
        f"""
        import sys, time
        sys.path.insert(0, {str(src)!r})
        from keyboard_re.device_lock import DeviceLock
        lock = DeviceLock({str(p)!r})
        assert lock.try_acquire()
        print("ok", flush=True)
        time.sleep(30)
        """
    )
    proc = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    try:
        assert proc.stdout is not None
        assert proc.stdout.readline().strip() == "ok"
        assert not DeviceLock(p).try_acquire()
    finally:
        proc.kill()
        proc.wait()
    b = DeviceLock(p)
    assert b.try_acquire()
    b.release()


def test_configurator_running_detects_name() -> None:
    assert is_configurator_running(lambda: "type84-configurator.exe      1234 Console    1   80,000 K")
    assert is_configurator_running(lambda: "TYPE84-CONFIGURATOR.EXE 1 Console")
    assert not is_configurator_running(lambda: "INFO: No tasks are running which match the specified criteria.")


def test_configurator_check_failure_counts_as_not_running() -> None:
    def broken() -> str:
        raise OSError("tasklist missing")

    assert not is_configurator_running(broken)


def test_gui_connect_fails_when_lock_held(tmp_path: Path) -> None:
    from keyboard_re.protocol.transport import MockHidTransport
    from keyboard_re.ui.controller import AppController

    p = tmp_path / "device.lock"
    holder = DeviceLock(p)
    assert holder.try_acquire()
    try:
        transport = MockHidTransport()
        c = AppController(device_lock_factory=lambda: DeviceLock(p))
        assert not c.connect(custom_transport=transport)
        assert "занята" in c.connection_status_text
    finally:
        holder.release()


def test_gui_disconnect_releases_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import keyboard_re.ui.controller as controller_mod
    from keyboard_re.models.state import DeviceState
    from keyboard_re.protocol.transport import MockHidTransport

    capture = Path(__file__).resolve().parents[1] / "captures" / "experiments" / "read_01_initial_load.json"
    state = DeviceState.load_json(capture)
    monkeypatch.setattr(controller_mod, "collect_device_state", lambda transport: state)
    p = tmp_path / "device.lock"
    c = controller_mod.AppController(device_lock_factory=lambda: DeviceLock(p))
    assert c.connect(custom_transport=MockHidTransport())
    assert not DeviceLock(p).try_acquire()
    c.disconnect()
    other = DeviceLock(p)
    assert other.try_acquire()
    other.release()


def test_configurator_check_decode_error_counts_as_not_running() -> None:
    def garbled() -> str:
        raise UnicodeDecodeError("cp1251", b"\x98", 0, 1, "undefined")

    assert not is_configurator_running(garbled)


def test_configurator_check_ignores_own_exe_processes() -> None:
    # Headless apply-profile runs inside type84-configurator.exe itself (one-file build =
    # bootloader parent + child). Seeing only ourselves must not count as "GUI running".
    own = '"type84-configurator.exe","100","Console","1","80,000 K"\n"type84-configurator.exe","101","Console","1","9,000 K"\n'
    assert not is_configurator_running(lambda: own, own_pids={100, 101})
    other = own + '"type84-configurator.exe","555","Console","1","90,000 K"\n'
    assert is_configurator_running(lambda: other, own_pids={100, 101})
