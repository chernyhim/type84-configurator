"""
Exclusive access to the keyboard between the GUI configurator and headless
`kb-re apply-profile` (used by Phone Deck).

The lock is a one-byte region lock on a file (msvcrt.locking). Windows drops it
when the holding process dies, so a crash never leaves a stale lock behind.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import IO, Callable, Optional, Set, Union

try:
    import msvcrt
except ImportError:  # pragma: no cover - non-Windows
    msvcrt = None  # type: ignore[assignment]

CONFIGURATOR_EXE = "type84-configurator.exe"


class DeviceBusy(RuntimeError):
    """Another process (GUI or headless apply) holds the keyboard."""


def default_lock_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    folder = Path(base) / "keyboard-re"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "device.lock"


class DeviceLock:
    def __init__(self, path: Optional[Union[str, Path]] = None) -> None:
        self.path = Path(path) if path is not None else default_lock_path()
        self._file: Optional[IO[bytes]] = None

    @property
    def held(self) -> bool:
        return self._file is not None

    def try_acquire(self) -> bool:
        if self._file is not None:
            return True
        self.path.parent.mkdir(parents=True, exist_ok=True)
        f = open(self.path, "a+b")
        try:
            f.seek(0, os.SEEK_END)
            if f.tell() == 0:
                f.write(b"\0")
                f.flush()
            f.seek(0)
            if msvcrt is not None:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            f.close()
            return False
        self._file = f
        return True

    def release(self) -> None:
        f = self._file
        if f is None:
            return
        self._file = None
        try:
            f.seek(0)
            if msvcrt is not None:
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        finally:
            f.close()

    def __enter__(self) -> "DeviceLock":
        if not self.try_acquire():
            raise DeviceBusy(f"keyboard is in use (lock {self.path})")
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()


def _tasklist() -> str:
    return subprocess.run(
        ["tasklist", "/FI", f"IMAGENAME eq {CONFIGURATOR_EXE}", "/FO", "CSV", "/NH"],
        capture_output=True,
        text=True,
        errors="replace",  # tasklist writes the OEM codepage; the name we look for is ASCII
        timeout=10,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).stdout


def _own_pids() -> Set[int]:
    pids = {os.getpid()}
    try:
        pids.add(os.getppid())  # one-file exe: the bootloader parent has our image name too
    except (AttributeError, OSError):
        pass
    return pids


def _running_pids(out: str) -> Set[int]:
    """PIDs of configurator processes; a line with no parsable PID counts as a foreign one."""
    pids: Set[int] = set()
    for line in out.splitlines():
        if CONFIGURATOR_EXE not in line.lower():
            continue
        fields = [f.strip().strip('"') for f in (line.split('","') if '","' in line else line.split())]
        pid = next((int(f) for f in fields[1:] if f.isdigit()), -1)
        pids.add(pid)
    return pids


def is_configurator_running(
    tasklist: Callable[[], str] = _tasklist,
    own_pids: Optional[Set[int]] = None,
) -> bool:
    """True if the packaged GUI (type84-configurator.exe) is running; it predates the lock.

    The exe's own headless `apply-profile` runs under the same image name, so our own
    process (and its one-file bootloader parent) is not counted.
    """
    try:
        out = tasklist()
    except (OSError, subprocess.SubprocessError, ValueError):  # ValueError covers UnicodeDecodeError
        return False
    mine = _own_pids() if own_pids is None else own_pids
    return bool(_running_pids(out or "") - mine)
