# SPDX-License-Identifier: MIT
"""The objects the game saves, as its own save code names them (roadmap 3.16): the Nemesis System's captains, their
faction, its pools and events, what they wear, the quests' state.

None of them is a class of the engine's table, so nothing else in the exe says what they are called. The save file does: it
is a tree of named entries, and the code that writes it hands each value over with its name ("XPLevel"), each object with
the entry it goes in ("FactionMember"). `savefile` finds the functions of the format and follows both; this module puts
together what they say, as `data/<build>/saved.json`:

- OBJECT: the save functions that are handed one object, whichever way it is reached (savefile.Objects);
- its NAME: that of the entry it is saved in, where its holder puts nothing else there; or, for one that makes its own
  entry, of that one. Names that differ in capitals or by a `_` and more say one thing: the plainest is taken. Of
  two objects with one name, the one that lies inside another takes that one's name before its own;
- a FIELD: a place whose own value is saved under a name (its truth for a bool), or, where no code saves it, is loaded by
  one. The code that saves decides: a name it takes from two places of one struct is no one's;
- a LIST: `{first, count}` or `{first, last}`, where a cursor runs from the first to what the two make, and how far apart its
  elements lie; its elements are values, pointers or structs, named as the entries they are saved in;
- a ROW: elements that lie in the object itself, as many as a loop's count or its cursor's end says;
- FLAGS: a place whose bits are saved one by one, each under a name; where an enum of the exe's names three of them or more the
  same, and none of them elsewhere, its values are what the bits are;
- what the save code ASKS of an object: the function whose answer it saves under a name, where that picks no place of it;
- what it BEGINS with: where a function saves more of its object than another one it hands it on to, and that one is
  handed objects elsewhere too, the more is of an object that begins with the other's (savefile.Objects);
- a WAY IN: a global and the pointers that lead from it to an object.
"""

from __future__ import annotations

import collections
import json
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .callsites import CallSites
from .flowgraph import FlowGraph
from .insns import Decoder
from .luahelpers import HelperReader
from .objwalk import PARAMS, SET
from .picks import Picks
from .savefile import ELSEWHERE, ENUM, FLAG, INT, RECORD, RECORD_NAME, SAVED, TEXT, WIDTH, Format, Objects, SaveWalks, form, named_calls
from .vtables import own_blocks

Path = Tuple[int, ...]


def plain(names: Iterable[Optional[str]]) -> Set[str]:
    """The names, those that say one thing taken as the plainest of them: `FactionMember` for `FACTIONMEMBER`, `SimEvent`
    for `SIMEvent_NOTLOADEDFROMHERE`."""
    best: Dict[str, str] = {}
    for n in sorted({n for n in names if n}, key=lambda n: (-sum(c.islower() for c in n), n)):
        best.setdefault(n.lower(), n)
    return {n for low, n in best.items() if not any(low.startswith(other + "_") for other in best)}


class Model:
    """What the save functions of `o` say of each object; `ways`: {an object's key: the globals that lead to it}. `enums`:
    schemas.json's."""

    def __init__(self, o: Objects, enums: Iterable[Dict] = ()):
        self.o, self.groups = o, o.groups()
        self.enums = {e["name"]: dict(e["values"]) for e in enums}
        self.lists = {k: self._lists(fns) for k, fns in self.groups.items()}
        self.in_place = {k: self._in_place(fns) for k, fns in self.groups.items()}
        self.values = {k: self._values(fns) for k, fns in self.groups.items()}
        self.flags = {k: self._flags(fns) for k, fns in self.groups.items()}
        self.held: Dict[Tuple, Dict[Path, Set[Tuple]]] = collections.defaultdict(lambda: collections.defaultdict(set))
        self.ways: Dict[Tuple, Set[Tuple]] = collections.defaultdict(set)
        self.given: Dict[Tuple, Set[Tuple]] = collections.defaultdict(set)              # key: (its holder's, the entry's name)
        self.unread: Dict[Tuple, Dict[Path, Set[str]]] = collections.defaultdict(dict)
        self.read: Dict[Tuple[str, str], Set[str]] = collections.defaultdict(set)       # (an entry, a name in it) -> categories
        looked: Dict[int, Set[str]] = collections.defaultdict(set)
        for w in o.far.walks.values():
            for t, entries in w.looked.items():
                looked[t] |= entries
        for fn, w in o.far.walks.items():
            for (entry, name), paths in w.read.items():
                for e in looked[fn] if entry in (None, ELSEWHERE) else {entry}:         # a function handed what was found
                    self.read[e, name] |= paths
        for fn, t, j, (root, path, moved), _i, name, at in o.rows:
            if j:
                continue
            h, k = o.find(o.holder(fn, root)), o.find((t, 0))
            if root >= len(PARAMS):
                if path and not moved:
                    self.ways[k].add((root, path))
                self.given[k].add((h, name))
            elif path or moved or (fn, t) in o.begins:
                place, inside = self._place(self.lists.get(h, {}), path, moved) if path or moved else ((0,), True)
                self.held[h][place].add((k, inside, at))
                self.given[k].add((h, name))
        for fn, _t, _j, (root, path, moved), _i, name, at in o.others:                  # its functions name nothing themselves
            h = o.find(o.holder(fn, root))
            if root < len(PARAMS) and path and not moved and name and path not in self.lists.get(h, {}) and path not in self.held[h]:
                self.unread[h].setdefault(path, set()).add(name)
        self.names = self._names()
        self.refused: List[str] = []

    @staticmethod
    def _place(lists: Dict[Path, Dict], path: Path, moved: int) -> Tuple[Path, bool]:
        """Where a pointer handed on leads: (the place of what is handed, whether that lies there itself). An
        element of a list lies in it; the one a list's last pointer less one element leads to is its last."""
        for first, row in lists.items():
            if path == first[:-1] + (row["end"],) and moved == -row["stride"]:
                return first + (0,), True
        if moved or path in lists:
            return path + (moved,), True
        return path, False

    # -- what one object's functions say ----------------------------------------------------------------
    def _lists(self, fns: List[int]) -> Dict[Path, Dict]:
        """{the place of a list's first pointer: {"how", "end": the place of its count or last pointer, "stride"}}."""
        out: Dict[Path, Dict] = {}
        ends: Dict[Path, Set[Tuple]] = collections.defaultdict(set)
        steps: Dict[Path, Set[int]] = collections.defaultdict(set)
        for fn in fns:
            w = self.o.near.walks[fn]
            for how, rows in (("array", w.arrays), ("range", w.ranges)):
                for (root, path), got in rows.items():
                    if root == 0:
                        for end, size in got:
                            ends[path].add((how, end[-1]))
                            steps[path] |= {size} - {None}
            for (root, path), by in w.strides.items():
                if root == 0:
                    steps[path] |= by
        for path in sorted(ends):
            if len(ends[path]) == 1 and len(steps[path]) == 1:
                (how, end), = ends[path]
                out[path] = {"how": how, "end": end, "stride": min(steps[path])}
        return out

    def _in_place(self, fns: List[int]) -> Dict[Path, Tuple[int, int]]:
        """{the place of an array's first element in the object: (how far apart its elements lie, how many there are)}."""
        got: Dict[Path, Set[Tuple[int, int]]] = collections.defaultdict(set)
        for fn in fns:
            w = self.o.near.walks[fn]
            for (root, path, start), rows in w.rows.items():
                if not root:
                    got[path + (start,)] |= rows
            for (root, path, start), steps in w.steps.items():
                for by in steps if not root else ():
                    ends = w.ends.get((root, path, start), set()) | w.ends.get((root, path, start + by), set())
                    got[path + (start,)] |= {(by, (end - start) // by) for end in ends if end - start > by and not (end - start) % by}
        return {place: rows.pop() for place, rows in got.items() if len(rows) == 1}

    def _values(self, fns: List[int]) -> Dict[Path, Dict]:
        """{a place: {"saved": {(name, kind)}, "loaded": the same, "width", "of": the categories a record of it is looked up
        in, "under": the entries it is saved in, "at": {whether it is loaded there: {a name: where}}}}. The width is that of
        the widest move of it: a number may be saved by its low byte."""
        out: Dict[Path, Dict] = {}
        signed: Set[Path] = set()
        wide: Dict[Path, Set[int]] = collections.defaultdict(set)
        read: Dict[str, Set[str]] = collections.defaultdict(set)
        for fn in fns:
            for (_entry, name), paths in self.o.near.walks[fn].read.items():
                read[name] |= paths
        for fn in fns:
            w = self.o.near.walks[fn]
            for (root, path, _g), uses in w.uses.items():
                for (use, width), at in uses.items():
                    how, is_one, rest = use.partition(f"{SAVED} ")
                    if use == "signed" and not root:
                        signed.add(path)
                    if root or not path or not is_one or how not in ("", f"{SET} "):
                        continue
                    kind, name = rest.split(" ")[:2]
                    if kind == FLAG:                    # _flags'
                        continue
                    if kind == TEXT and path[-1] == RECORD_NAME[0] and (root, path[:-1]) in w.records:
                        path, kind = path[:-1], RECORD      # a record, by its name
                    row = out.setdefault(path, {"saved": set(), "loaded": set(), "width": set(), "of": set(), "under": set(),
                                                "at": {True: {}, False: {}}})
                    row["loaded" if how else "saved"].add((name, kind))
                    row["width"].add(width)
                    row["of"] |= {rest.split(" of ")[1]} if " of " in rest else read[name] if kind == RECORD else set()
                    row["under"] |= w.under.get((root, path), set())
                    row["at"][bool(how)].setdefault(name, at)
            for (root, path, _g), uses in w.uses.items():
                if not root:
                    wide[path] |= {width for _use, width in uses if width in (1, 2, 4)}
        for path, row in out.items():
            row["signed"] = path in signed
            row["width"] |= wide[path]
        return out

    def _flags(self, fns: List[int]) -> Dict[Path, Dict]:
        """{a place: {"width", "bits": {a bit: {whether it is loaded there: {the name it is saved under: where}}}}}."""
        out: Dict[Path, Dict] = {}
        for fn in fns:
            for (root, path, _g), uses in self.o.near.walks[fn].uses.items():
                for (use, width), at in uses.items():
                    how, is_one, rest = use.partition(f"{SAVED} {FLAG} ")
                    if is_one and not root:
                        name, bit = rest.split(" ")
                        row = out.setdefault(path, {"width": 0, "bits": {}})
                        row["width"] = max(row["width"], width)
                        row["bits"].setdefault(int(bit), {True: {}, False: {}})[bool(how)].setdefault(name, at)
        return out

    # -- what they are called ---------------------------------------------------------------------------
    def _names(self) -> Dict[Tuple, str]:
        by: Dict[Tuple, Set[Tuple]] = collections.defaultdict(set)                      # (a holder, an entry's name) -> objects
        for k, given in self.given.items():
            for h, name in given:
                by[h, name].add(k)
        out: Dict[Tuple, str] = {}
        for k in sorted(self.groups):
            own = {name for h, name in self.given.get(k, ()) if name and len(by[h, name]) == 1
                   and not any(name in row["under"] for path, row in self.values.get(h, {}).items() if len(path) == 1)}
            if not self.given.get(k):
                continue
            called = plain(own)
            if not called:                              # it makes its own entry, which is not that of its lists' elements
                made = {n for fn in self.groups[k] for p, n in self.o.far.walks[fn].entries if p == 1}
                called = made - {n for path, row in self.values[k].items() if len(path) > 1 for n in row["under"]}
            if len(called) == 1:
                out[k] = called.pop()
        def holders(k: Tuple) -> Set[str]:
            """The objects k lies in, or, for one that begins with another, that lead to it."""
            if any(k in self._begun(x) for x, _i, _at in self.held.get(k, {}).get((0,), ())):
                return {out[h] for h, _n in self.given[k] if h in out}
            return {out[h] for h, places in self.held.items() for rows in places.values() for x, inside, _at in rows
                    if x == k and inside and h in out}
        begun = {self.o.find((t, 0)): self.o.find(self.o.holder(fn, 0)) for fn, t in sorted(self.o.begins)}
        for k, more in begun.items():                   # saved in no entry known, it is called as the one that begins with it
            if k not in out and more in out:
                out[k] = out[more]
        for ks in ({*out} - {*begun} - {*begun.values()}, {*begun.values()}, {*begun}):    # of two such, the one with more
            twice = {n for n in out.values() if list(out.values()).count(n) > 1}
            for k in sorted(k for k in ks if out.get(k) in twice):
                within = holders(k)
                if len(within) == 1:
                    out[k] = within.pop() + out[k]
        return out

    def _begun(self, k: Tuple) -> Set[Tuple]:
        """The objects that begin with the object k, and hold more."""
        return {self.o.find(self.o.holder(fn, 0)) for fn, t in self.o.begins if self.o.find((t, 0)) == k}

    # -- as rows ----------------------------------------------------------------------------------------
    def struct(self, k: Tuple, at: Path = (), past: int = 0) -> List[Dict]:
        """The fields of what lies at `at` of an object, by offset: those of the object k itself (), of an element of a list
        (its place, 0 left out) or of what a pointer leads to."""
        places: Dict[int, List[Path]] = collections.defaultdict(list)
        for path in {*self.lists[k], *self.held.get(k, ()), *self.values[k], *self.flags[k], *self.unread.get(k, ())}:
            if len(path) > len(at) and path[:len(at)] == at:
                places[path[len(at)]].append(path)
        inside = {off for off in places if any(i for _k, i, _at in self.held.get(k, {}).get(at + (off,), ()))}
        out: List[Dict] = []
        for off in sorted(places):
            row = self._row(k, at + (off,), off in inside)
            if row is not None and "fields" in row and "is" not in row:                 # an object of no name lies there
                out += [{**f, "at": off + f["at"]} for f in row["fields"]]
            elif row is not None:
                out.append({"at": off, **row})
        for r in [r for r in out if r["is"] == "flags"]:
            if any(r["at"] < x["at"] < r["at"] + r["width"] or x["at"] < r["at"] < x["at"] + x.get("width", 0) for x in out):
                self.refused.append(f"{self.names.get(k)} {place(at + (r['at'],))}: flags, and a field that lies in them")
                out.remove(r)
        return self._once(k, at, self._arrays(k, at, out))

    def _arrays(self, k: Tuple, at: Path, rows: List[Dict]) -> List[Dict]:
        """The rows, those that are of the first element of an array in place made its own."""
        for place, (stride, count) in sorted(self.in_place[k].items()):
            start = place[-1]
            one = [r for r in rows if start <= r["at"] < start + stride]
            if place[:-1] != at or not one or any(start + stride <= r["at"] < start + stride * count for r in rows):
                continue
            fields = [{**r, "at": r["at"] - start} for r in one]
            alone = len(one) == 1 and not fields[0]["at"] and stride == {"pointer": 8, "value": one[0].get("width")}.get(one[0]["is"])
            rows = [r for r in rows if r not in one] + [{"at": start, "is": "row", "name": one[0].get("name") if len(one) == 1 else None, "count": count,
                                                         "stride": stride, "of": {x: v for x, v in fields[0].items() if x != "at"} if alone else
                                                         {"is": "struct", "fields": fields}}]
        return sorted(rows, key=lambda r: r["at"])

    def _once(self, k: Tuple, at: Path, rows: List[Dict]) -> List[Dict]:
        """Each name once in a struct: one that code saves from two places is no one's, one a place is only loaded with gives
        way to the place it is saved from; two pointers or lists of one name keep it, with their offsets (emit_saved)."""
        out = []
        for r in rows:
            if r["is"] == "value":
                same = [x for x in rows if x is not r and x["is"] == "value" and x["name"] == r["name"]]
                if any(x["saved"] >= r["saved"] for x in same):
                    self.refused.append(f"{self.names.get(k)} {place(at + (r['at'],))}: {r['name']} is at {len(same) + 1} places")
                    continue
            out.append(r)
        return out

    def _row(self, k: Tuple, path: Path, inside: bool) -> Optional[Dict]:
        held = {(x, i) for x, i, _at in self.held.get(k, {}).get(path, ())}
        if len(held) > 1:
            self.refused.append(f"{self.names.get(k)} {place(path)}: {len(held)} objects")
            return None
        if held:
            (x, _i), = held
            name = self._entry(k, path)
            to = {"object": self.names[x]} if x in self.names else {"fields": self.struct(x)}
            if not inside:
                return {"is": "pointer", "name": name, "to": to}
            if x in self.names or to["fields"]:             # else a list, handed whole to a function of its own
                return {"is": "object", "name": name, **to} if x in self.names else to
        if path in self.lists[k]:
            row = self.lists[k][path]
            of = self._element(k, path, row["stride"])
            return {"is": "list", "name": self._entry(k, path + (0,), path), "how": row["how"], "end": row["end"] - path[-1],
                    "stride": row["stride"], "of": of} if of else None
        if path in self.values[k]:
            if path in self.flags[k]:
                self.refused.append(f"{self.names.get(k)} {place(path)}: flags, and a value of its own")
            return self._value(self.values[k][path], path, k)
        if path in self.flags[k]:
            return self._bits(self.flags[k][path], path, k)
        if path in self.unread.get(k, {}):
            called = plain(self.unread[k][path])
            return {"is": "pointer", "name": called.pop(), "to": {}} if len(called) == 1 else None
        behind = self.struct(k, path)
        return {"is": "pointer", "name": self._entry(k, path), "to": {"fields": behind}} if behind else None

    def _element(self, k: Tuple, path: Path, stride: int) -> Optional[Dict]:
        """What a list's elements are: a value, a pointer or an object that fills them, or a struct."""
        fields = self.struct(k, path)
        if len(fields) == 1 and not fields[0]["at"] and (fields[0]["is"] == "pointer" and stride == 8 or
                                                        fields[0]["is"] == "value" and stride == fields[0]["width"] or
                                                        fields[0]["is"] == "object"):
            return {x: v for x, v in fields[0].items() if x != "at"}
        return {"is": "struct", "fields": fields} if fields else None

    def _entry(self, k: Tuple, path: Path, of: Optional[Path] = None) -> Optional[str]:
        """The one name what lies at a place, or in the elements of the list `of`, is saved under: that of the entries its
        values and objects go in, where the holder puts nothing else there, or its object's, its one value's, its one list's."""
        head = of or path
        beside = {n for p, row in self.values[k].items() if p[:len(head)] != head for n in row["under"]} | {
            n for p, rows in self.held.get(k, {}).items() if p[:len(head)] != head for x, _i, _at in rows for h, n in self.given[x] if h == k}
        under = {n for p, row in self.values[k].items() if len(p) > len(head) and p[:len(head)] == head for n in row["under"]}
        given = {n for p, rows in self.held.get(k, {}).items() if p == path or of and p[:len(of)] == of
                 for x, _i, _at in rows for h, n in self.given[x] if h == k}
        own = {self.names[x] for p, rows in self.held.get(k, {}).items() if p == path for x, _i, _at in rows if x in self.names}
        called = plain((under | given) - {None} - beside)
        if len(own) == 1 and all(n.lower().split("_")[0] == min(own).lower() for n in called):
            entry = plain(given - {None})               # that of two places, of an object called after its holder too
            called = entry if not called and len(entry) == 1 and min(own).endswith(min(entry)) else own
        if not called:
            called = {n for p, row in self.values[k].items() if p[:len(head)] == head for n, _kind in row["saved"] or row["loaded"]}
        if not called:                                  # an object of no name that is one list
            called = {f["name"] for p, rows in self.held.get(k, {}).items() if p == path for x, _i, _at in rows for f in self.struct(x)}
        return called.pop() if len(called) == 1 else None

    def _bits(self, row: Dict, path: Path, k: Tuple) -> Optional[Dict]:
        """A place of flags: its bits by the names they are saved under, or, where none is, loaded by."""
        bits = []
        for n, by in sorted(row["bits"].items()):
            names = {**by[True], **by[False]}           # what is saved comes back under the same name
            other = [m for m, x in row["bits"].items() if m != n and {**x[True], **x[False]}.keys() & names.keys()]
            if len(names) > 1 or other:
                self.refused.append(f"{self.names.get(k)} {place(path)} bit {n}: {', '.join(sorted(names))}{f', which bit {other[0]} is too' if other else ''}")
                continue
            (name, at), = names.items()
            bits.append({"bit": n, "name": name, "saved": bool(by[False]), "loaded": bool(by[True]), "where": f"0x{at:x}"})
        same = {e: sum(values.get(b["name"]) == b["bit"] for b in bits) for e, values in self.enums.items()
                if all(values.get(b["name"], b["bit"]) == b["bit"] for b in bits)}
        most = [e for e, n in same.items() if n > 2 and n == max(same.values()) and {b["bit"] for b in bits} <= {*self.enums[e].values()}]
        enum = most[0] if len(most) == 1 else None
        for b in bits:
            b["other"] = enum is not None and b["name"] not in self.enums[enum]        # the enum has another name for it
        return {"is": "flags", "width": row["width"], "enum": enum, "bits": bits} if bits else None

    def _value(self, row: Dict, path: Path, k: Tuple) -> Optional[Dict]:
        names = sorted(row["saved"] or row["loaded"])
        looked = {n: row["of"] or {p for e in row["under"] - {None} for p in self.read.get((e, n), ())} for n, _kind in names}
        one = [{"name": n, "kind": kind, "width": 1 if kind == TEXT and 1 in row["width"] else min(max(row["width"]), WIDTH[kind]),
                "where": f"0x{row['at'][not row['saved']][n]:x}"} for n, kind in names]
        for r in one:
            if r["kind"] == RECORD:
                r["category"] = sorted(looked[r["name"]])
            elif r["kind"] == ENUM:
                r["enum"], = row["of"]
            elif r["kind"] == INT and (r["width"] == 4 or row["signed"]):               # a narrower one is printed as an int
                r["signed"] = True
        if len(one) == 1:
            return {"is": "value", "saved": bool(row["saved"]), **one[0]}
        if len({r["name"] for r in one}) == len(one) and row["saved"]:
            return {"is": "union", "of": one}
        self.refused.append(f"{self.names.get(k)} {place(path)}: {len(one)} names")
        return None

    def rows(self) -> List[Dict]:
        """Every object with a name, with its save functions, its fields and the ways in to it."""
        return [{"name": name, "functions": [f"0x{f:x}" for f in self.groups[k]],
                 "ways": [{"global": f"0x{g:x}", "path": list(p)} for g, p in sorted(self.ways.get(k, ()))],
                 "asks": self._asks(k), "fields": self.struct(k)}
                for name, k in sorted((n, k) for k, n in self.names.items())]

    def _asks(self, k: Tuple) -> List[Dict]:
        """What the save code asks functions of the object itself, by the one name each answer is saved under."""
        asked: Dict[Tuple[str, str], Set[int]] = collections.defaultdict(set)
        for fn in self.groups[k]:
            for (kind, name), answers in self.o.near.walks[fn].asked.items():
                asked[name, kind] |= {t for t, of, number in answers if of == (0, (), 0) and number is None}
        return [{"name": name, "kind": kind, "function": f"0x{t:x}"} for (name, kind), ts in sorted(asked.items()) if len(ts) == 1 for t in ts]


def place(path: Path) -> str:
    return "+".join(f"0x{x:x}" for x in path)


# -- one build, and both ---------------------------------------------------------------------------------
def read(reader, categories: Dict[str, str], enums: Iterable[Dict]) -> Dict:
    """saved.json of one exe. `reader`: a BindingReader; `categories`: database.json's; `enums`: schemas.json's."""
    return document(*modeled(reader, HelperReader(reader).stack.raises, own_blocks(reader), {int(g, 16): path for path, g in categories.items()}, enums))


def document(f: Format, model: Model) -> Dict:
    return {"format": {"writers": {f"0x{t:x}": kind for t, kind in sorted(f.writers.items())},
                       "readers": {f"0x{t:x}": kind for t, kind in sorted(f.readers.items())},
                       "make": f"0x{f.maker:x}", "find": f"0x{f.finder:x}"},
            "objects": model.rows(), "refused": sorted(set(model.refused))}


def modeled(reader, ends, blocks, of: Dict[int, str], enums: Iterable[Dict] = ()) -> Tuple[Format, Model]:
    """The save format of one exe, and what its code says of the objects. `ends`(t): a call of t never returns; `of`:
    {a category's pointer: its path}."""
    pe, fg, decoder = reader.pe, FlowGraph(reader), Decoder()
    calls = named_calls(pe, decoder)
    f = form(pe, decoder, calls)

    def holds(at: int) -> Optional[int]:
        row = pe.function_of(at)
        return row[0] if row else None
    format_ = {*f.writers, *f.readers, f.maker, f.finder}
    apart = {None, *format_}
    functions = {holds(at) for t, _name, at in calls if t in format_} - apart
    sites = CallSites(reader, fg, blocks)
    callers = {holds(at) for fn in sorted(functions) for at in sites.sites(fn)} - apart
    picks = Picks(pe, enums)
    far, near = (SaveWalks(reader, fg, ends, blocks, f, of, g, picks) for g in (True, False))
    for fn in sorted(functions | callers):
        far.walk(fn)
    for fn in sorted(functions):
        near.walk(fn)
    return f, Model(Objects(far, near, functions), enums)


def dump(doc: Dict, head: Dict) -> str:
    """saved.json: an object's own rows a line each."""
    objects = [json.dumps({k: v for k, v in o.items() if k != "fields"})[:-1] + ', "fields": [\n  ' +
               ",\n  ".join(json.dumps(f) for f in o["fields"]) + "]}" for o in doc["objects"]]
    rest = json.dumps({**head, **{k: v for k, v in doc.items() if k != "objects"}}, indent=1)
    return rest[:-2] + ',\n "objects": [\n ' + ",\n ".join(objects) + "]\n}\n"


def one_field(rows: List[Optional[Dict]]) -> Optional[Dict]:
    """One row of the builds' rows of a field, `where` a list; None where they differ. A record's categories are taken
    from the builds that show any: both read one file."""
    first = rows[0]
    if first is None or any(r is None or r.keys() ^ first.keys() for r in rows):
        return None
    out: Dict = {}
    for key, v in first.items():
        every = [r[key] for r in rows]
        if key == "where":
            out[key] = every
        elif key == "category":
            shown = [e for e in every if e]
            if any(e != shown[0] for e in shown):
                return None
            out[key] = shown[0] if shown else []
        elif isinstance(v, dict):
            out[key] = one_field(every)
        elif isinstance(v, list):
            out[key] = [one_field(list(r)) for r in zip(*every)] if len({len(e) for e in every}) == 1 else None
            if out[key] is not None and None in out[key]:
                return None
        else:
            out[key] = v if all(e == v for e in every) else None if v is not None else ()
        if out[key] is None and any(e is not None for e in every):
            return None
    return out


def agreed(docs: Dict[str, Dict]) -> Tuple[List[Dict], List[str]]:
    """(the objects the builds show alike, each `where`, "functions" and way's "global" by build, those they do not)."""
    by = {b: {o["name"]: o for o in d["objects"]} for b, d in docs.items()}
    out, differ = [], []
    for name in sorted(set().union(*by.values())):
        rows = [d.get(name) for d in by.values()]
        ways = [[w["path"] for w in o["ways"]] for o in rows if o]
        fields = one_field([{"fields": o["fields"]} if o else None for o in rows])
        asks = [[(a["name"], a["kind"]) for a in o["asks"]] for o in rows if o]
        if fields is None or any(w != ways[0] for w in ways) or any(a != asks[0] for a in asks):
            differ.append(name)
            continue
        out.append({"name": name, "functions": {b: d[name]["functions"] for b, d in by.items()}, "fields": fields["fields"],
                    "asks": [{"name": n, "kind": kind, "function": {b: d[name]["asks"][i]["function"] for b, d in by.items()}}
                             for i, (n, kind) in enumerate(asks[0])],
                    "ways": [{"path": p, "global": {b: d[name]["ways"][i]["global"] for b, d in by.items()}} for i, p in enumerate(ways[0])]})
    return out, differ


def count(fields: List[Dict]) -> int:
    """The named values among fields, those of lists' elements and of what pointers lead to included."""
    n = 0
    for f in fields:
        n += {"value": 1, "union": len(f.get("of", ())), "flags": len(f.get("bits", ()))}.get(f["is"], 0)
        n += count(f.get("to", {}).get("fields", [])) + count(f.get("fields", []))
        if f["is"] in ("list", "row"):
            n += count([f["of"]]) if f["of"]["is"] != "struct" else count(f["of"]["fields"])
    return n


def compare_line(a: Dict, b: Dict) -> str:
    both, differ = agreed({"a": a, "b": b})
    return (f"| Objects the game saves, by the names its save code gives them (roadmap 3.16) | {len(both)} alike, "
            f"{sum(count(o['fields']) for o in both)} named values, {len(differ)} differ{': ' if differ else ''}{', '.join(differ)} |")


def report_lines(doc: Dict) -> List[str]:
    """report.md's section on one build's saved objects."""
    lines = ["", "## The objects the game saves (roadmap 3.16)", "",
             f"{len(doc['objects'])} objects the save code names, {sum(count(o['fields']) for o in doc['objects'])} named values; "
             f"{len(doc['refused'])} places refused.", "", "| Object | Save functions | Named values |", "|---|---|---|"]
    lines += [f"| {o['name']} | {', '.join(o['functions'])} | {count(o['fields'])} |" for o in doc["objects"]]
    return lines + [f"- refused: {r}" for r in doc["refused"]]
