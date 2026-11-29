"""Pytest configuration and environment initialization."""

import os
import sys

# Ensure Tkinter can find Tcl/Tk libraries on Windows when running under Python 3.14
if sys.platform == "win32":
    tcl_candidate = os.path.normpath(os.path.join(sys.prefix, "tcl", "tcl8.6"))
    tk_candidate = os.path.normpath(os.path.join(sys.prefix, "tcl", "tk8.6"))
    if os.path.isdir(tcl_candidate):
        os.environ["TCL_LIBRARY"] = tcl_candidate
    if os.path.isdir(tk_candidate):
        os.environ["TK_LIBRARY"] = tk_candidate

# UI tests assert English labels; never touch the real user settings file.
import tempfile

os.environ["TYPE84_SETTINGS_DIR"] = tempfile.mkdtemp(prefix="type84-test-settings-")
# ...and never the real profiles folder (Phone Deck reads it).
os.environ["TYPE84_PROFILES_DIR"] = tempfile.mkdtemp(prefix="type84-test-profiles-")

import pytest


@pytest.fixture(autouse=True)
def _english_ui():
    from keyboard_re.ui import i18n

    i18n._reload()
    i18n.set_language("en")
    yield
    i18n._reload()
