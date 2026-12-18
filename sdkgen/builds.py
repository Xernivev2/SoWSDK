# SPDX-License-Identifier: MIT
"""Known Shadow of War executables, identified by content, never by path.

A file is named by its SHA-256. A tool that trusts a path reads whatever exe
happens to sit there (another store's copy, a patched file) and reports it as
the build it expected. Local install paths live in `local.json` at the
repository root (git-ignored), never in code.
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Dict, Optional, Tuple

KNOWN: Dict[str, Dict[str, object]] = {
    "steam-1.21": {
        "label": "Steam, version 1.21 (protected exe)",
        "sha256": "ED0D95CABB033CD66AAA99D699374881846C3CB03EC345F1123D82D45E0BDAEF",
        "size": 117732784,
        # the PE header the running exe carries: how sow::Init knows it (roadmap 2.3)
        "pe_timestamp": 0x5B7F5782,
        "size_of_image": 0x73FD000,
    },
    "gog-1.21": {
        "label": "GOG Definitive Edition, version 1.21",
        "sha256": "F16DC9492E0F31565071936A652252C80CA32EB6E9C07C331AE89BDD9C3DE5D8",
        "size": 44474880,
        "pe_timestamp": 0x631BB422,
        "size_of_image": 0x2E3D000,
    },
}

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def identify(path: str) -> Optional[str]:
    """The known build this file is, or None."""
    size = os.path.getsize(path)
    candidates = [k for k, v in KNOWN.items() if v["size"] == size]
    if not candidates:
        return None
    digest = sha256_of(path)
    for k in candidates:
        if KNOWN[k]["sha256"] == digest:
            return k
    return None


def local_paths() -> Dict[str, str]:
    """build -> exe path from local.json, if the file exists."""
    p = os.path.join(REPO_ROOT, "local.json")
    if not os.path.isfile(p):
        return {}
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    return {k: v for k, v in data.get("exe", {}).items() if isinstance(v, str)}


def find_exe(build: str) -> Tuple[Optional[str], str]:
    """(path, "") if local.json names a file whose content is `build`, else (None, why not).

    The one answer to "is this build's exe here?": the tests skip on it, and
    tools/check_skips.py and tools/mutation_check.py decide from it which
    skips to expect. Every reason names the build.
    """
    path = local_paths().get(build)
    if not path or not os.path.isfile(path):
        return None, f"{build} exe not available (local.json)"
    if identify(path) != build:
        return None, f"{path} is not {build}"
    return path, ""
