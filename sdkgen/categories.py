# SPDX-License-Identifier: MIT
"""How the game's code finds a record in a category of its database, and which type the records of each category are (roadmap 3.21).

The database keeps its records in categories (`Quest/Quests`, `Inventory/Items`), each an array of its records in the order of their
names' hashes, and the game keeps the address of each category it uses in a global of its own (database.py). So a record that comes
from the array of `Quest/Quests` is a quest's wherever the code stores it or hands it on: objwalk.py follows it as a setting's value.

- THE SEARCH: a function that is handed the address of a category's first record, the address of a hash and how many records there
  are, and returns the record of that hash, or null. It is found by running each function that is handed a category's first record on one made up here.
- A FINDER returns, on every path that returns anything, what the search does of a category it is handed (`Find(category, "Name")`), or a
  record it reads there itself, by its number: those that call the search, those that call one of these, and so on.
- A function that returns a record of ONE category returns that category's (`FindQuest("Name")`): followed at each call of it.

THE TYPE of a category's records is shown by two things:
- its NAME, where the words of it are those of one type's path (`Interface/WorldUI`: `Interface.WorldUI`), but for a plural (`Quest/Jobs/Group`: `Quest.JobGroup`),
  for the type's own name after its path (`Faction/Events/Events`: `Faction.Event/Event`) or for a part of three words or more by its initials
  (`DynamicObjectGroup/Tag`: `DOG.Tag`);
- its USE: the getters of a type (getters.py) its records are handed to, by the function that finds them or by one that hands them on.
The game's categories hold records of one type each: a category has one type's path and one `RecordType*` (database.py). So the type is the lowest
shown, both builds' uses together, where each build has one; where a name and a use say types of two lines, neither is believed. CONTROL: on both builds they agree wherever both are known, but for `Inventory/GemSocketType`, in which the game
looks `SocketedItem` up and reads an item's settings of it, which it is not.
"""

from __future__ import annotations

import collections
import re
import struct
import zlib
from types import MappingProxyType
from typing import Callable, Dict, Iterable, List, Mapping, NamedTuple, Optional, Set, Tuple

from .database import CATEGORY, OUT, STEPS, Made
from .emulate import EmuError, Program
from .flowgraph import FlowGraph
from .globalobj import GlobalObjects
from .luahelpers import HelperReader
from .objwalk import KEPT, PARAMS, Looks, ObjWalks, Reach, Walk, is_record, num, of_object

FIRST = CATEGORY["first_record"]
GIVEN = tuple(((8 * i,), 0, 8) for i in range(len(PARAMS)))        # four objects at four places of one made up here
ANY = "?"                               # ... of a class that is no matter
ROUNDS = 8                              # finders that call finders that call ...


def searches(pe, f: int) -> bool:
    """Does `f`, given the address of a category's first record, the address of a hash and how many records there are, return the record of that
    hash, or null?"""
    names, hash_of = ["Absent", "One", "Two", "Three", "Four", "Five", "Six"], lambda t: zlib.crc32(t.encode("ascii"))
    made, insns = Made([("Some/Category", "", [], names[1:])], hash_of), {}
    first = min(made.records.values())
    try:
        for n, many in [(n, len(names) - 1) for n in names] + [(names[1], 0)]:
            p = made.give(Program(pe, None, insns))
            p.put_bytes(OUT, struct.pack("<I", hash_of(n)))
            p.reg.update(rcx=first, rdx=OUT, r8=many)
            p.call(f, STEPS)
            if p.reg["rax"] != (made.records.get(("Some/Category", n), 0) if many else 0):
                return False
    except EmuError:
        return False
    return True


class Handing(Walk):
    """hands: {(a function called, the number of its parameter, the category whose record it is handed there, or None for the category itself): address}."""
    __slots__ = ("hands",)

    def __init__(self):
        super().__init__()
        self.hands: Dict[Tuple[int, int, Optional[str]], int] = {}


class Hands(ObjWalks):
    """Walks that keep which calls are handed a category or a record of one."""
    record = Handing

    def _goes_to(self, t, at, vals, rec):
        for i, r in enumerate(PARAMS):
            v = vals.get(r)
            if self._records(v) or v is not None and isinstance(v[0], tuple) and v[0][0] == KEPT:
                rec.hands.setdefault((t, i, v[0][1][1:-1] if is_record(v) else FIRST if self._records(v) else None), at)


class Finding(Hands):
    """Walks that take what lies where a category's first record would, of whatever a parameter leads to, for one: of functions handed a category."""

    def _records(self, v) -> bool:
        return super()._records(v) or of_object(v) and v[1][-1:] == (FIRST,) and v[2:4] == (0, 8)

    def finds(self, fn: int) -> Optional[Tuple[int, Tuple]]:
        """(the number of a parameter, the way from it to a category's records) where fn returns one of them, or null."""
        one = only(self, fn)
        return one[:2] if one is not None and of_object(one) and self._records(one) else None


def only(walks: ObjWalks, fn: int) -> Optional[Tuple]:
    """What every call of fn that returns anything but 0 returns."""
    those = {v[:4] if v is not None else None for v, _g in walks.walk(fn).returns} - {num(0)[:4]}
    return those.pop() if len(those) == 1 else None


def looks(pe, kept: Mapping[int, str], users: Iterable[int], callers: Callable[[int], Iterable[int]],
          walks: Callable[..., ObjWalks]) -> Tuple[Looks, Dict[int, Tuple[str, str, int]]]:
    """(how the code finds records, {a function that returns a record of one category: (its value's name, "rax", 8)}, as `ObjWalks.settings` has them).
    kept: {a global: the category it holds}; users: the functions that read one; callers(function): those with a call of it; walks(kind, looks, settings)."""
    users = sorted(users)
    first = walks(Finding, Looks(kept), MappingProxyType({}))
    into = {t for f in users for t, _i, what in first.walk(f).hands if what is None and pe.is_exec(t)}
    handed = {t for f in (*users, *sorted(into)) for t, i, what in first.walk(f).hands if what is not None and not i and pe.is_exec(t)}
    finders: Dict[int, Tuple[int, Tuple]] = {t: (0, ()) for t in sorted(handed) if searches(pe, t)}
    new, ask = set(finders), into
    for _ in range(ROUNDS):
        one = walks(Finding, Looks(kept, dict(finders)), MappingProxyType({}))
        ask = ask | {c for t in new for c in callers(t)}
        got = {f: g for f in sorted(ask - set(finders)) if pe.is_exec(f) and (g := one.finds(f)) is not None}
        if not got:
            break
        finders.update(got)
        new, ask = set(got), set()
    how, gives = Looks(kept, MappingProxyType(finders)), {}
    ask = set(users)
    while ask:
        one = walks(ObjWalks, how, MappingProxyType(dict(gives)))
        got = {f: v[0][1:] + ("rax", 8) for f in sorted(ask - set(gives) - set(finders)) if is_record(v := only(one, f))}
        gives.update(got)
        ask = {c for t in got for c in callers(t)}
    return how, gives


def handed_on(walks: Hands, reach: Reach, fns: Iterable[int], takes: Mapping[int, str]) -> Dict[str, Dict[str, List[int]]]:
    """{a category: {a type whose getters its records are handed to: [the function that finds the record, the getter]}}, by fns and by what they hand
    a record on to. takes: getters.record_types'; `reach`: of the same walks."""
    out: Dict[str, Dict[str, List[int]]] = {}
    memo: Dict[int, Mapping] = {}

    def on(t: int) -> Mapping:
        if t not in memo:
            memo[t] = reach.read(t, ANY, lambda _cls: 1 << 40, GIVEN).handed if walks.pe.is_exec(t) else {}
        return memo[t]
    for f in sorted(fns):
        for t, i, what in sorted((h for h in walks.walk(f).hands if h[2] not in (None, FIRST)), key=str):
            for g in ({t} if not i else set()) | {g for g, j in on(t).get((ANY, (8 * i,)), ()) if not j}:
                if g in takes:
                    at = out.setdefault(what, {}).setdefault(takes[g], [f, g])
                    at[:] = min(at, [f, g])
    return out


class Found(NamedTuple):
    """What one exe's code does with the database's categories. looks, gives: `looks`'; shown: `handed_on`'s."""
    looks: Looks
    gives: Dict[int, Tuple[str, str, int]]
    shown: Dict[str, Dict[str, List[int]]]


def read(reader, held: Mapping[str, str], takes: Mapping[int, str]) -> Found:
    """Of one exe: `reader`: a BindingReader; held: database.json's "categories"; takes: getters.record_types'."""
    pe, fg, go, raises = reader.pe, FlowGraph(reader), GlobalObjects(reader), HelperReader(reader).stack.raises
    kept = {int(g, 16): c for c, g in held.items()}
    reader._call_sites()

    def callers(t: int) -> Set[int]:
        return {fg.primary(s) for s in reader.sites.get(t, ())} - {None}

    def walks(kind, how, settings):
        return kind(reader, fg, raises, settings=settings, looks=how)
    users = {go.holder(a) for g in kept for a in go.references(g)[0]} - {None}
    how, gives = looks(pe, kept, users, callers, walks)
    last = walks(Hands, how, MappingProxyType(gives))
    return Found(how, gives, handed_on(last, Reach(last, lambda cls, _guards: cls), users | {c for f in gives for c in callers(f)}, takes))


def rows(found: Found) -> Dict[str, Dict[str, List[str]]]:
    """database.json's "read_as": {a category: {a type its records are read as: [where one is found, the getter]}}."""
    return {c: {t: [f"{x:#x}" for x in at] for t, at in sorted(by.items())} for c, by in sorted(found.shown.items())}


def name(bindings: Iterable[Dict], held: Mapping[str, str]) -> None:
    """Say which category each argument that is a record is looked up in, where argflow.py says which global: arguments.json's rows, changed in place."""
    of = {g: c for c, g in held.items()}
    for b in bindings:
        for a in b["args"].values():
            if "category" in a.get("fetch", {}):
                a["fetch"]["category"] = of.get(a["fetch"]["category"])


def words(path: str) -> Tuple[str, ...]:
    """The words of a path, each in the singular: `AI/SpawnAmbient/AITypes` has those of `AI.SpawnAmbientAIType`."""
    said = (w.lower() for w in re.findall(r"[A-Z]+(?:s(?![a-z])|(?![a-z]))|[A-Z]?[a-z]+|\d+", path))
    return tuple(w[:-3] + "y" if w.endswith("ies") else w.removesuffix("s") for w in said)


def short(path: str) -> str:
    """The path with each part of three words or more by its initials: `DynamicObjectGroup/Tag`: `DOG/Tag`."""
    each = [(part, words(part)) for part in path.split("/")]
    return "/".join("".join(w[0] for w in said).upper() if len(said) > 2 else part for part, said in each)


class Names:
    """The types by what their paths say. types: a recordtypes.Types."""

    def __init__(self, types):
        self.of_path, self.by = types.of_path, collections.defaultdict(set)
        for k in types.of_path.values():
            for said in {words(k.rpartition("/")[0]), words(k)}:
                self.by[said].add(k)

    def of(self, category: str) -> Optional[str]:
        """The one type the category's name says."""
        if (same := self.of_path.get(category.replace("/", ".").lower())) is not None:
            return same
        got = self.by.get(words(category)) or self.by.get(words(short(category))) or ()
        return next(iter(got)) if len(got) == 1 else None


def types_of(names: Iterable[str], shown: Mapping[str, Mapping[str, Mapping[str, List]]], types) -> Tuple[Dict[str, Dict], List[str]]:
    """({a category: {"type": the type of its records, "how"}}, those whose name and uses contradict each other). names: every category's; shown: {build: handed_on's}; types: a
    recordtypes.Types."""
    out, against, said = {}, [], Names(types)
    for c in sorted(names):
        name = said.of(c)
        each = [set(by.get(c, ())) for by in shown.values()]
        uses = set().union(*each) if each and all(each) else set()
        low = types.lowest(uses | ({name} if name else set()))
        if low is not None:
            out[c] = {"type": low, "how": ("its name and the getters its records are handed to" if uses else "its name") if name else "the getters its records are handed to"}
        elif uses:
            against.append(f"{c}: {', '.join(sorted(uses | ({name} if name else set())))}")
    return out, against


def as_settings(names: Iterable[str], of: Mapping[str, Dict]) -> Dict[str, Dict]:
    """Each category as a setting that leads to a record, as the walk names what it finds in one (objwalk.record_of): {"[AI/Actions]": its row}."""
    return {f"[{c}]": {"type": "record", "is": of[c]["type"] if c in of else None} for c in names}
