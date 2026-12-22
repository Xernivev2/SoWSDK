# SPDX-License-Identifier: MIT
"""Curated members: the hand-proven part of the SDK, checked against the exe.

`facts/members.json` holds members people have proven. Each one names its
class, offset, type, status and evidence. The checks below are what keep a
wrong fact out of the headers:

- OWNERSHIP. A class owns the bytes from its parent's size to its own size.
  A member below that belongs to an ancestor, one past it to a subclass. This
  is the rule an offset-only list cannot enforce: CCharacter ends at 0x2C60,
  so +0x2CE8 is an NPC member and means something else on the player.
- ALIGNMENT, OVERLAP, KNOWN TYPES, UNIQUE NAMES.
- STATUS. Only MEASURED and IN-GAME CONFIRMED become C++ members. LEAD and
  GUESS are written as comments, so nobody compiles against a hunch.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

PUBLISHED = ("MEASURED", "IN-GAME CONFIRMED")
COMMENT_ONLY = ("LEAD", "GUESS")

# name -> (size, alignment, C++ spelling). The LithTech names (uint8 ...
# LTVector, LTRotation) are the ones the engine's own SDK lineage uses.
_SCALARS: Dict[str, Tuple[int, int, str]] = {
    "int8": (1, 1, "int8"), "uint8": (1, 1, "uint8"),
    "int16": (2, 2, "int16"), "uint16": (2, 2, "uint16"),
    "int32": (4, 4, "int32"), "uint32": (4, 4, "uint32"),
    "int64": (8, 8, "int64"), "uint64": (8, 8, "uint64"),
    "float": (4, 4, "float"), "double": (8, 8, "double"), "bool": (1, 1, "bool"),
    "ptr": (8, 8, "void*"), "text": (8, 8, "const char*"), "enum": (4, 4, "int32"), "record": (8, 8, "void*"),
    "LTVector": (12, 4, "LTVector"), "LTRotation": (16, 4, "LTRotation"),
}
_TYPE = re.compile(r"^(?P<base>[A-Za-z0-9]+)(?::(?P<target>[A-Za-z_][A-Za-z0-9_]*))?(?:\[(?P<n>[0-9]+)\])?$")
_PROOF = re.compile(r"^(?P<kind>lua|prop|text):(?P<cls>[A-Za-z_][A-Za-z0-9_]*)\.(?P<member>[A-Za-z_][A-Za-z0-9_]*)$")
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
VPTR_SIZE = 8


@dataclass
class Member:
    cls: str
    offset: int
    name: str
    type: str
    cpp_type: str            # element type in C++
    count: Optional[int]     # array length, None for a scalar
    size: int
    align: int
    status: str
    evidence: str
    note: str = ""
    points_to: Optional[str] = None
    proof: Tuple[str, ...] = ()
    derived: bool = False
    source: str = ""             # a derived member's rule: "" (accessor bindings), "tables", "pointees", "fills"

    @property
    def end(self) -> int:
        return self.offset + self.size

    @property
    def published(self) -> bool:
        return self.status in PUBLISHED


def parse_type(text: str, class_names) -> Tuple[str, Optional[int], int, int, Optional[str]]:
    """'float[3]' -> ('float', 3, 12, 4, None); 'ptr:NPC' -> ('NPC*', None, 8, 8, 'NPC'); 'enum:EActions' ->
    ('EActions', None, 4, 4, None), an enum of sow/enums.hpp; 'record:Quest_Quest' -> ('db::Quest_Quest*', None, 8, 8, None), a
    record of the database (sow/db/)."""
    m = _TYPE.match(text or "")
    if not m or m.group("base") not in _SCALARS:
        raise ValueError(f"unknown type {text!r} (known: {', '.join(_SCALARS)}, ptr:<Class>, T[N])")
    elem, align, cpp = _SCALARS[m.group("base")]
    target = m.group("target")
    if m.group("base") == "enum":
        if target is None:
            raise ValueError(f"which enum? {text!r}")
        cpp, target = target, None
    if m.group("base") == "record":
        if target is None:
            raise ValueError(f"a record of which type? {text!r}")
        cpp, target = f"db::{target}*", None
    if target is not None:
        if m.group("base") != "ptr":
            raise ValueError(f"only ptr takes a target: {text!r}")
        if target not in class_names:
            raise ValueError(f"ptr target {target!r} is not a known class")
        cpp = f"{target}*"
    n = int(m.group("n")) if m.group("n") else None
    if n is not None and n < 1:
        raise ValueError(f"array length must be >= 1: {text!r}")
    return cpp, n, elem * (n or 1), align, target


class Layout:
    """What each class owns: (start, end) of its own bytes."""

    def __init__(self, classes: Dict[str, Dict], polymorphic: Dict[str, bool]):
        # classes: name -> {"parent": str|None, "size": int}
        self.classes = classes
        self.polymorphic = polymorphic

    def own_range(self, name: str) -> Tuple[int, int]:
        c = self.classes[name]
        if c["parent"] is None:
            start = VPTR_SIZE if self.polymorphic.get(name) else 0
        else:
            start = self.classes[c["parent"]]["size"]
        return start, c["size"]

    def chain(self, name: str) -> List[str]:
        out, cur = [name], name
        while self.classes[cur]["parent"] is not None:
            cur = self.classes[cur]["parent"]
            out.append(cur)
        return out

    def owner_of(self, name: str, offset: int) -> Optional[str]:
        """Which class in `name`'s ancestry owns `offset`."""
        for c in self.chain(name):
            lo, hi = self.own_range(c)
            if lo <= offset < hi:
                return c
        return None


def load(path: str) -> Dict:
    # utf-8-sig: Windows editors (and PowerShell 5.1) write a byte-order mark
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def binding_index(bindings: List[Dict]) -> Dict[str, Dict]:
    """'Class.Member' -> {self_class, offsets touched on self} from bindings.json."""
    out = {}
    for b in bindings:
        out[f"{b['class']}.{b['member']}"] = {
            "self_class": b.get("self_class"),
            "offsets": {int(k, 16) for k in b.get("fields", {})},
        }
    return out


def add_method_reach(index: Dict[str, Dict], functions: Optional[List[Dict]]) -> Dict[str, Dict]:
    """A binding also touches, on self, what its named method reads or stores there (roadmap 3.6):
    the first offset of the path the method returns (retpaths), of each place it stores a
    parameter (storepaths) and of the one field it writes (writepaths), from arguments.json's
    functions. Changes `index` and returns it."""
    for f in functions or []:
        stored = [p for ps in (f.get("stored") or {}).values() for p in ps]
        written = list((f.get("written") or {}).values())
        reach = {int(p["offsets"][0], 16) for p in [f.get("path")] + stored + written if p}
        for ev in f.get("evidence") or []:
            e = index.get(ev.replace(":", "."))
            if e is not None:
                e["offsets"] = set(e["offsets"]) | reach
    return index


def add_slot_reach(index: Dict[str, Dict], accessors: Optional[List[Dict]]) -> Dict[str, Dict]:
    """A binding that only calls a slot reaches, on an object of each class whose table holds one of
    that slot's implementations, what the implementation returns or stores there (roadmap 3.6:
    sdkgen/slotaccess.py, `slot_accessors` in arguments.json): `through`, {class: offsets}. Changes
    `index` and returns it."""
    for a in accessors or []:
        e = index.get(a["binding"].replace(":", "."))
        if e is None:
            continue
        through = e.setdefault("through", {})
        for i in a["implementations"]:
            reach = {int(p["offsets"][0], 16) for p in [i.get("path"), i.get("written")] + (i.get("stored") or []) if p}
            for c in i["classes"]:
                through[c] = through.get(c, set()) | reach
    return index


def _check_proofs(m: Dict, cls: str, off: int, size: int, layout: Layout,
                  bindings: Optional[Dict[str, Dict]]) -> List[str]:
    """Each `lua:Class.Member` proof must be a binding whose self is `cls` (or a
    subclass) and which touches a byte of the member, itself or, where it only calls
    a slot, through the implementation a class with that member holds; each `prop:Class.Property` a
    field its class's reader fills with that property (sdkgen/propnames.py, in the
    index as `prop:Class.Property`: propnames.proof_index), in `cls` or a subclass,
    at a byte of the member; each `text:Class.Member` a byte a printed condition quotes by that
    name (sdkgen/diagnostics.py, in the index the same way). Checked, never trusted."""
    errs = []
    for p in m.get("proof") or []:
        pm = _PROOF.match(str(p))
        if not pm:
            errs.append(f"proof {p!r} is not lua:Class.Member, prop:Class.Property or text:Class.Member")
            continue
        if bindings is None:
            errs.append(f"proof {p!r} cannot be checked: no bindings loaded")
            continue
        lua = pm.group("kind") == "lua"
        b = bindings.get(f"{pm.group('cls')}.{pm.group('member')}" if lua else str(p))
        if b is None:
            what = {"lua": "Lua binding", "prop": "property a reader fills", "text": "member a text quotes"}
            errs.append(f"proof {p!r}: no such {what[pm.group('kind')]}")
            continue
        s = b["self_class"]
        if any(c in layout.classes and cls in layout.chain(c) and any(off <= o < off + size for o in offs)
               for c, offs in (b.get("through") or {}).items()):
            continue                                     # the slot's implementation in a class that has the member
        if not s or s not in layout.classes or cls not in layout.chain(s):
            errs.append(f"proof {p!r}: its self is {s or 'not an object'}, not {cls} or a subclass")
            continue
        if not any(off <= o < off + size for o in b["offsets"]):
            errs.append(f"proof {p!r}: the binding never touches [{off:#x}, {off + size:#x}) on self")
    return errs


def check(raw: Dict, layout: Layout, bindings: Optional[Dict[str, Dict]] = None,
          derived: bool = False) -> Tuple[Dict[str, List[Member]], List[str]]:
    """Members per class (published and comment-only alike), and every error.

    `bindings` (from binding_index) lets `proof` entries be verified against
    the exe's own Lua handlers; a member that cites one is checked, not trusted.
    """
    errors: List[str] = []
    out: Dict[str, List[Member]] = {}
    names = set(layout.classes)
    for cls, body in sorted((raw.get("classes") or {}).items()):
        if cls not in layout.classes:
            errors.append(f"{cls}: no such class")
            continue
        lo, hi = layout.own_range(cls)
        seen_names = set()
        members: List[Member] = []
        for i, m in enumerate(body.get("members") or []):
            where = f"{cls}.members[{i}]"
            try:
                off = int(str(m["offset"]), 0)
                name, status = m["name"], m["status"]
                cpp, n, size, align, target = parse_type(m["type"], names)
            except (KeyError, ValueError, TypeError) as e:
                errors.append(f"{where}: {e}")
                continue
            if not _NAME.match(name):
                errors.append(f"{where}: bad member name {name!r}")
                continue
            if name in seen_names:
                errors.append(f"{where}: duplicate member name {name!r}")
                continue
            seen_names.add(name)
            if status not in PUBLISHED + COMMENT_ONLY:
                errors.append(f"{where}: status {status!r} is not one of {PUBLISHED + COMMENT_ONLY}")
                continue
            if not str(m.get("evidence", "")).strip():
                errors.append(f"{where}: {name} has no evidence")
                continue
            if off < lo:
                owner = layout.owner_of(cls, off)
                errors.append(f"{where}: {name} at {off:#x} is below {cls}'s own bytes "
                              f"[{lo:#x}, {hi:#x}); it belongs to {owner or 'the vtable pointer'}")
                continue
            if off >= hi:
                errors.append(f"{where}: {name} at {off:#x} is past {cls}'s end {hi:#x}; "
                              f"it belongs to a subclass")
                continue
            if off + size > hi:
                errors.append(f"{where}: {name} [{off:#x}, {off + size:#x}) runs past {cls}'s end {hi:#x}")
                continue
            if off % align:
                errors.append(f"{where}: {name} at {off:#x} is not {align}-byte aligned")
                continue
            perr = _check_proofs(m, cls, off, size, layout, bindings)
            if perr:
                errors.extend(f"{where}: {name}: {e}" for e in perr)
                continue
            members.append(Member(cls=cls, offset=off, name=name, type=m["type"], cpp_type=cpp,
                                  count=n, size=size, align=align, status=status,
                                  evidence=str(m["evidence"]).strip(),
                                  note=str(m.get("note", "")).strip(), points_to=target,
                                  proof=tuple(m.get("proof") or ()), derived=derived))
        members.sort(key=lambda x: x.offset)
        for a, b in zip(members, members[1:]):
            if a.end > b.offset:
                errors.append(f"{cls}: {a.name} [{a.offset:#x}, {a.end:#x}) overlaps "
                              f"{b.name} at {b.offset:#x}")
        out[cls] = members
    return out, errors


def check_slots(raw: Dict, classes: Dict[str, Dict], plan: Dict[str, range],
                derived: Dict[Tuple[str, int], Dict]) -> Tuple[Dict[Tuple[str, int], Dict], List[str]]:
    """Slot names people confirmed (facts/slots.json, roadmap 1.6), checked against the exe's
    tables and the names the bindings prove: {(declaring class, slot): {name, status, evidence,
    by}}, and every error. A name goes on the class that first declares the slot, once per
    inheritance line (a repeated name would read as an override in C++), never a class's name on
    that line, and agrees with the name a binding proves for the same slot. Only MEASURED and
    IN-GAME CONFIRMED names are declared; LEAD and GUESS stay comments."""
    def line(cls: str) -> List[str]:
        up, cur = [], classes[cls]["parent"]
        while cur is not None:
            up.append(cur)
            cur = classes[cur]["parent"]
        down, stack = [], list(classes[cls]["children"])
        while stack:
            x = stack.pop()
            down.append(x)
            stack += classes[x]["children"]
        return [cls] + up + down

    errors: List[str] = []
    out: Dict[Tuple[str, int], Dict] = {}
    taken: Dict[str, Set[str]] = {}                       # class -> names declared there
    for (c, _s), v in derived.items():
        taken.setdefault(c, set()).add(v["name"])
    for cls, body in sorted((raw.get("classes") or {}).items()):
        if cls not in classes:
            errors.append(f"{cls}: no such class")
            continue
        for i, e in enumerate(body.get("slots") or []):
            where = f"{cls}.slots[{i}]"
            try:
                slot, name, status = int(str(e["slot"]), 0), e["name"], e["status"]
            except (KeyError, ValueError, TypeError) as ex:
                errors.append(f"{where}: {ex}")
                continue
            if slot not in plan.get(cls, range(0)):
                owner = next((c for c in line(cls) if slot in plan.get(c, range(0))), None)
                errors.append(f"{where}: slot {slot:#x} is not first declared on {cls}"
                              + (f" but on {owner}" if owner else ": no class on its line declares it"))
                continue
            if not _NAME.match(name) or name.startswith("Unk_"):
                errors.append(f"{where}: bad slot name {name!r}")
                continue
            if status not in PUBLISHED and status not in COMMENT_ONLY:
                errors.append(f"{where}: status {status!r} is not one of {PUBLISHED + COMMENT_ONLY}")
                continue
            if not str(e.get("evidence", "")).strip():
                errors.append(f"{where}: {name} has no evidence")
                continue
            proved = derived.get((cls, slot))
            if proved is not None and proved["name"] != name:
                errors.append(f"{where}: Lua {', '.join(proved['evidence'])} proves slot {slot:#x} is "
                              f"{proved['name']}, not {name}")
                continue
            ln = line(cls)
            if name in ln:
                errors.append(f"{where}: {name} is a class name on {cls}'s line")
                continue
            if proved is None and any(name in taken.get(c, set()) for c in ln):
                errors.append(f"{where}: {name} already names another slot on {cls}'s line")
                continue
            if status in PUBLISHED and proved is None:
                taken.setdefault(cls, set()).add(name)
            out[(cls, slot)] = {"name": name, "status": status, "evidence": str(e["evidence"]).strip(),
                                "by": str(e.get("by", "")).strip()}
    return out, errors

