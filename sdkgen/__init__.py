# SPDX-License-Identifier: MIT
"""sdkgen: builds the Shadow of War SDK headers from the game executable.

Static only. It reads the exe from disk, never attaches to a running game and
never writes inside a game install. See README.md at the repository root.
"""

__version__ = "0.1.0"
