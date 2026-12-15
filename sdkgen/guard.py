# SPDX-License-Identifier: MIT
"""The generator reads game files and never writes them.

Every output path goes through `checked_output`, which refuses any location
inside a Shadow of War install (a folder that holds ShadowOfWar.exe, directly
or under x64/, at any level above the target).
"""

from __future__ import annotations

import os


class GameFolderWrite(RuntimeError):
    pass


def _is_game_folder(folder: str) -> bool:
    return (os.path.isfile(os.path.join(folder, "ShadowOfWar.exe"))
            or os.path.isfile(os.path.join(folder, "x64", "ShadowOfWar.exe")))


def checked_output(path: str) -> str:
    """Absolute `path`, or GameFolderWrite if it would land in a game install."""
    full = os.path.abspath(path)
    folder = full if os.path.isdir(full) else os.path.dirname(full)
    while True:
        if _is_game_folder(folder):
            raise GameFolderWrite(f"refusing to write inside a game install: {full}")
        parent = os.path.dirname(folder)
        if parent == folder:
            return full
        folder = parent
