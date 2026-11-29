"""
Named profiles on disk, managed from the GUI without file dialogs.

One profile = one `<name>.json` in `<app root>/profiles`. The file stem is the name
the user sees and the name Phone Deck passes to `apply-profile`, so renaming a
profile renames its file.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from keyboard_re.models.state import Profile

_ILLEGAL = '<>:"/\\|?*'


def app_root() -> Path:
    """Folder of the exe when frozen, otherwise the repository root."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def default_profiles_dir() -> Path:
    override = os.environ.get("TYPE84_PROFILES_DIR")
    return Path(override) if override else app_root() / "profiles"


def clean_name(name: str) -> str:
    cleaned = "".join("_" if (c in _ILLEGAL or ord(c) < 32) else c for c in name).strip().rstrip(".")
    if not cleaned:
        raise ValueError("Profile name is empty")
    return cleaned


@dataclass(frozen=True)
class ProfileEntry:
    name: str
    path: Path
    mtime: float


class ProfileLibrary:
    def __init__(self, directory: Optional[Path] = None) -> None:
        self.directory = Path(directory) if directory is not None else default_profiles_dir()

    def path_for(self, name: str) -> Path:
        return self.directory / f"{clean_name(name)}.json"

    def _entry(self, path: Path) -> ProfileEntry:
        return ProfileEntry(path.stem, path, path.stat().st_mtime)

    def list(self) -> List[ProfileEntry]:
        if not self.directory.is_dir():
            return []
        entries = []
        for path in self.directory.glob("*.json"):
            try:
                Profile.load_json(path)
            except Exception:
                continue  # not a profile (or broken): never list it, never crash
            entries.append(self._entry(path))
        return sorted(entries, key=lambda e: e.name.casefold())

    def exists(self, name: str) -> bool:
        return self.path_for(name).is_file()

    def load(self, name: str) -> Profile:
        return Profile.load_json(self.path_for(name))

    def create(self, name: str, profile: Profile) -> ProfileEntry:
        path = self.path_for(name)
        if path.exists():
            raise FileExistsError(path.stem)
        return self._write(path, profile)

    def save(self, name: str, profile: Profile) -> ProfileEntry:
        return self._write(self.path_for(name), profile)

    def rename(self, old: str, new: str) -> ProfileEntry:
        src, dst = self.path_for(old), self.path_for(new)
        if not src.is_file():
            raise FileNotFoundError(old)
        if dst.exists() and dst.resolve() != src.resolve():
            raise FileExistsError(dst.stem)
        src.rename(dst)
        return self._entry(dst)

    def delete(self, name: str) -> None:
        self.path_for(name).unlink(missing_ok=True)

    def _write(self, path: Path, profile: Profile) -> ProfileEntry:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        profile.save_json(tmp)
        os.replace(tmp, path)  # never leave a half-written profile for Phone Deck
        return self._entry(path)
