"""
Single entry point of the standalone exe.

    type84-configurator.exe                       -> configurator window
    type84-configurator.exe --mock                -> window in demo mode
    type84-configurator.exe apply-profile OSU     -> apply profiles/OSU.json without a window
    type84-configurator.exe apply-profile C:\\x.json --result r.json

`apply-profile` with a bare name (or a name without .json) is looked up in the
profiles folder next to the exe, so Phone Deck buttons can just say the name.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional

CLI_COMMANDS = {"apply-profile"}


def _resolve_profile_arg(argv: List[str]) -> List[str]:
    if len(argv) < 2 or argv[1].startswith("-"):
        return argv
    given = Path(argv[1])
    if given.is_file() or given.parent != Path("."):
        return argv  # an explicit path is used as given, even if it no longer exists
    from keyboard_re.profile_library import ProfileLibrary

    try:
        candidate = ProfileLibrary().path_for(given.stem if given.suffix.lower() == ".json" else argv[1])
    except ValueError:
        return argv
    if candidate.is_file():
        return [argv[0], str(candidate), *argv[2:]]
    return argv


def _run_cli(argv: List[str]) -> int:
    from keyboard_re.cli import main as cli_main

    return cli_main(argv)


def _run_gui(argv: List[str]) -> int:
    from keyboard_re.ui.app import main as gui_main

    gui_main(argv)
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in CLI_COMMANDS:
        return _run_cli(_resolve_profile_arg(argv))
    return _run_gui(argv)


if __name__ == "__main__":
    sys.exit(main())
