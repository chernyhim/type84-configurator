"""
Launcher for the IO Type 84 Configurator exe (used by PyInstaller).

No arguments opens the window; `apply-profile <name|file>` applies a profile
without a window (for Phone Deck). See keyboard_re/launcher.py.
"""

import sys

from keyboard_re.launcher import main

if __name__ == "__main__":
    sys.exit(main())
