"""
Headless profile application: `kb-re apply-profile <profile.json> [--result <file>]`.

Used by Phone Deck to switch keyboard profiles without the GUI. Same chain as the GUI's
connect + apply (ui/controller.py), with confirmation given up-front because the user
already chose the profile (or a rule they enabled did). Only changed subsystems are
written and the write is verified by readback (applicator.apply_profile).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, List

from keyboard_re.applicator import apply_profile
from keyboard_re.device_lock import DeviceLock, is_configurator_running
from keyboard_re.models.state import Profile, collect_device_state
from keyboard_re.protocol.executor import ExecutionStatus

EXIT_CODES = {
    "applied": 0,
    "unchanged": 0,
    "not_found": 2,
    "busy": 3,
    "bad_profile": 4,
    "write_failed": 5,
    "error": 1,
}

BUSY_MESSAGE = "Закройте конфигуратор клавиатуры или отключите его от клавиатуры"
NOT_FOUND_MESSAGE = "Клавиатура не найдена — подключена ли она?"


class MissingHidapi(RuntimeError):
    pass


@dataclass
class ApplyOutcome:
    status: str
    message: str
    profile: str
    changed: List[str] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        return EXIT_CODES.get(self.status, 1)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


def _native_transport() -> Any:
    from keyboard_re.transport import native_hid

    if native_hid.hid is None:
        raise MissingHidapi("не установлена библиотека hidapi (pip install hidapi)")
    return native_hid.NativeHidTransport()


def apply_profile_file(
    path: Path,
    *,
    transport_factory: Callable[[], Any] = _native_transport,
    lock_factory: Callable[[], DeviceLock] = DeviceLock,
    configurator_running: Callable[[], bool] = is_configurator_running,
    collect: Callable[[Any], Any] = collect_device_state,
    apply: Callable[..., Any] = apply_profile,
) -> ApplyOutcome:
    path = Path(path)
    name = path.stem

    def outcome(status: str, message: str, changed: List[str] | None = None) -> ApplyOutcome:
        return ApplyOutcome(status, message, name, changed or [])

    try:
        profile = Profile.load_json(path)
    except Exception as e:  # missing file, bad JSON, not a profile
        return outcome("bad_profile", f"Профиль «{name}» не читается: {e}")

    if configurator_running():
        return outcome("busy", BUSY_MESSAGE)

    lock = lock_factory()
    if not lock.try_acquire():
        return outcome("busy", BUSY_MESSAGE)

    transport = None
    try:
        try:
            transport = transport_factory()
        except MissingHidapi as e:
            return outcome("error", f"Ошибка: {e}")
        try:
            transport.open()
        except Exception:
            return outcome("not_found", NOT_FOUND_MESSAGE)

        state = collect(transport)
        result = apply(
            transport,
            profile,
            confirm_callback=lambda summary: True,
            current_state=state,
        )
        changed = _changed_subsystems(result)
        if result.status == ExecutionStatus.SUCCESS:
            return outcome("applied", f"Профиль «{name}» применён", changed)
        if result.status == ExecutionStatus.NO_CHANGES:
            return outcome("unchanged", f"Профиль «{name}» уже стоит")
        if result.status == ExecutionStatus.FAILED:
            return outcome("write_failed", f"Запись профиля «{name}» не удалась: {result.error}", changed)
        return outcome("error", f"Ошибка: {result.error or result.status}")
    except Exception as e:
        return outcome("error", f"Ошибка: {e}")
    finally:
        if transport is not None:
            try:
                transport.close()
            except Exception:
                pass
        lock.release()


def _changed_subsystems(result: Any) -> List[str]:
    """ProfileDiff.changed_subsystems (a property). Bookkeeping only: never turns a finished write into an error."""
    try:
        diff = getattr(result, "diff", None)
        return list(diff.changed_subsystems) if diff is not None else []
    except Exception:
        return []


def cmd_apply_profile(args: Any) -> int:
    import keyboard_re.headless as self_module  # looked up at call time so tests can patch it

    out = self_module.apply_profile_file(Path(args.profile))
    if args.result:
        Path(args.result).write_text(out.to_json(), encoding="utf-8")
    try:
        print(out.message)
    except UnicodeEncodeError:
        print(out.message.encode("ascii", "replace").decode("ascii"))
    return out.exit_code
