# SPDX-License-Identifier: MIT
"""The arrays in place in the engine's objects (roadmap 3.18, step 2): `CombatListener` holds 30 elements of 0x18 bytes, each with its fields.

The game indexes an array of a fixed length through a small function that stops past its last element, and MSVC builds one through a function
that calls the element's constructor for each (inplace.py proves both by running them). The field walk (objwalk.py) notes such a call as one
use of the place it is handed, `array 30` with the element's size as its width, and follows the element the first returns, and the
constructor, as the first element. This module puts what is done to any other element on the first too: an element is one struct, whichever
of them the code touches.

- AN ARRAY of a class is the one length and width its uses say. One said two ways, or that lies across another and in no element of it,
  is none; an array may lie in the element of another.
- FOLDED: the place +0x138 of an array of 0x18 bytes each that begins at +0x120 is +0x120's. So each element's field takes the uses of all.
- IN THE HEADERS an array of one field each is a C++ array of it (`uint32 m_aUnk0148[6]`); any other has a struct of its own nested beside it,
  as long as the element (`Unk0120Entry m_aUnk0120[30]`), whose fields the other rules named or typed as they do the class's own.
"""

from __future__ import annotations

import collections
import re
from typing import Callable, Dict, Iterable, List, NamedTuple, Optional, Set, Tuple

from .facts import Member

ARRAY = "array"                 # a use of the place an array begins at: `array`, an indexed access, or `array 30`, how many elements it has
Path = Tuple[int, ...]


class Row(NamedTuple):
    at: int                     # where the first element begins
    count: int
    stride: int

    @property
    def end(self) -> int:
        return self.at + self.count * self.stride

    def first(self, off: int) -> int:
        """The place of the first element that is what off is of its own."""
        return self.at + (off - self.at) % self.stride if self.at <= off < self.end else off


def use(count: int) -> str:
    return f"{ARRAY} {count}"


def sized(name: str) -> Optional[int]:
    """How many elements a use says, None of any other."""
    return int(name[len(ARRAY) + 1:]) if name.startswith(ARRAY + " ") else None


def within(rows: Iterable[Row], off: int) -> int:
    """The place in the first elements of the arrays off lies in, the outermost first."""
    for r in rows:
        off = r.first(off)
    return off


def said(places: Dict[int, Iterable[Tuple[str, int]]]) -> List[Row]:
    """The arrays that the uses of an object's places ({offset: {(use, width)}}) say, the outermost first, one in an element of another
    where it lies in the first. None of a place said to hold two, nor of any that crosses another."""
    rows = []
    for at, uses in places.items():
        sizes = {(n, w) for u, w in uses if (n := sized(u)) is not None}
        if len(sizes) == 1:
            (n, w), = sizes
            rows.append(Row(at, n, w))
    rows.sort(key=lambda r: (r.at - r.end, r.at))       # the longest first
    bad: Set[Row] = set()
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if a.at < b.end and b.at < a.end:
                k = a.first(b.at)
                if not (a.at <= b.at and k + b.count * b.stride <= a.at + a.stride):
                    bad |= {a, b}
    out: List[Row] = []
    for r in rows:
        if r not in bad:
            r = r._replace(at=within(out, r.at))
            if r not in out:
                out.append(r)
    return out


def folding(places: Dict[str, Dict[Path, Dict]], owner: Callable[[str, int], str]) -> Callable[[str, Path], Path]:
    """fold(class, path): the same place of the first elements, over fields.places_of's places ({a class: {path: uses}}), where a path is an
    offset in the object, or that of a pointer and one in what it leads to. owner(class, offset): the class whose own part holds it."""
    of: Dict[Tuple[str, Path], List[Row]] = {}
    for depth in range(1, 1 + max((len(p) for ps in places.values() for p in ps), default=0)):
        found: Dict[Tuple[str, Path], Dict[int, Set]] = collections.defaultdict(lambda: collections.defaultdict(set))
        for cls, ps in places.items():
            for p, uses in ps.items():
                if len(p) == depth and any(sized(u) for u, _w in uses):
                    found[cls, _folded(of, cls, p[:-1])][p[-1]] |= set(uses)
        of.update({k: said(ats) for k, ats in found.items()})
    return lambda cls, p: _folded(of, owner(cls, p[0]), p) if p else p


def _folded(of: Dict[Tuple[str, Path], List[Row]], cls: str, p: Path) -> Path:
    out: Path = ()
    for off in p:
        out += (within(of.get((cls, out), ()), off),)
    return out


def fold(got: Dict, owner: Callable[[str, int], str]) -> None:
    """Put every place of fields.places_of's result that lies in an array on its first element, in place."""
    move(got, folding(got["places"], owner))


def move(got: Dict, at: Callable[[str, Path], Path]) -> None:
    """Put what fields.places_of's result says of every place on the place it is, at(class, path), in place."""
    for cls, ps in got["places"].items():
        out: Dict[Path, Dict] = {}
        for p, uses in ps.items():
            have = out.setdefault(at(cls, p), {})
            for u, where in uses.items():
                have[u] = min(where, have.get(u, where))
        got["places"][cls] = out
    for name in ("asked", "handed", "given", "images", "through"):
        those: Dict[Tuple[str, Path], Set] = {}
        for (cls, p), more in got[name].items():
            those.setdefault((cls, at(cls, p)), set()).update(more)
        got[name] = those
    held: Dict[Tuple[str, int], Set[int]] = {}
    for (cls, off), tables in got["held"].items():
        held.setdefault((cls, at(cls, (off,))[0]), set()).update(tables)
    got["held"], got["tables"] = held, {(cls, at(cls, (off,))[0]) for cls, off in got["tables"]}


def onto_first(places: Dict[int, Dict]) -> Dict[int, Dict]:
    """The places of one object ({offset: {(use, width): where}}), those in its arrays on the first elements."""
    rows, out = said(places), {}
    for off, uses in places.items():
        have = out.setdefault(within(rows, off), {})
        for u, where in uses.items():
            have[u] = min(where, have.get(u, where))
    return out


# -- every build -------------------------------------------------------------------------------------------------------
def _read(doc: Dict) -> Dict[str, Dict[Row, str]]:
    """{a class, or an object behind pointers: {an array of it: where it is indexed or built}} of one build's fields.json or pointers.json."""
    out = {}
    for name, rows in doc["classes"].items():
        places = {int(r["offset"], 16): {(u, w) for u, w, _f, _at in r["uses"]} for r in rows}
        where = {(int(r["offset"], 16), sized(u), w): at for r in rows for u, w, _f, at in r["uses"]}
        if found := {r: where[r] for r in said(places)}:
            out[name] = found
    return out


def agreed(docs: Dict[str, Dict]) -> Dict[str, Dict[Row, Dict[str, str]]]:
    """{a class, or an object behind pointers: {an array every build shows there: {build: where it is indexed or built}}}."""
    each = {b: _read(d) for b, d in docs.items()}
    out: Dict[str, Dict[Row, Dict[str, str]]] = {}
    for name, rows in next(iter(each.values()), {}).items():
        for r in rows:
            if all(r in e.get(name, {}) for e in each.values()):
                out.setdefault(name, {})[r] = {b: e[name][r] for b, e in each.items()}
    return out


def differ(docs: Dict[str, Dict]) -> List[str]:
    """The places where one build shows an array and another none, or another one."""
    each = [{(n, r) for n, rows in _read(d).items() for r in rows} for d in docs.values()]
    return sorted({f"{n}+{r.at:#x}" for e in each for n, r in e if not all((n, r) in x for x in each)})


# -- the headers -------------------------------------------------------------------------------------------------------
UNNAMED = re.compile(r"(m_[A-Za-z]*Unk|m_pTable)([0-9A-F]{4,})$")
STRUCT = re.compile(r"(Unk)([0-9A-F]{4,})(View|Entry)$")        # what is declared beside a member no one named


def where(by: Dict[str, str]) -> str:
    """Each build and its address: `Steam 0x12, GOG 0x34`."""
    return ", ".join(f"{'GOG' if b.startswith('gog') else b.split('-')[0].capitalize()} {at}" for b, at in sorted(by.items(), reverse=True))


def every_field(members: Iterable[Member], views: Dict[int, Dict]) -> List[Member]:
    """The members, and the fields of what is declared beside them: an array's elements, and what their pointers lead to."""
    out = list(members)
    for v in views.values():
        out += every_field(v["fields"], v.get("views", {}))
    return out


def every_view(views: Dict[int, Dict]) -> List[Dict]:
    """The views, and those declared in them."""
    return [x for v in views.values() for x in [v] + every_view(v.get("views", {}))]


def in_place(members: Iterable[Member], views: Dict[int, Dict]) -> List[Tuple[Member, Dict[int, Dict]]]:
    """[(a member, the views beside it)] of an object, the fields of its arrays' elements among them, each once."""
    out = []
    for m in members:
        out.append((m, views))
        if m.type == "entry":
            out += in_place(views[m.offset]["fields"], views[m.offset]["views"])
    return out


def _within(name: str, at: int) -> str:
    """The name of a field of an element, or of what is declared beside it: one no one named has its offset in the element."""
    m = UNNAMED.match(name) or STRUCT.match(name)
    return f"{m[1]}{int(m[2], 16) - at:04X}{''.join(m.groups()[2:])}" if m else name


def _moved(m: Member, v: Optional[Dict], scope: str, at: int) -> Tuple[Member, Optional[Dict]]:
    """A member of the element at `at`, and what is declared beside it, by where it lies in the element."""
    typ, cpp = m.type, m.cpp_type
    if v is not None and not v.get("shared"):
        was, v = v["name"], {**v, "name": _within(v["name"], at), "member": _within(v.get("member", ""), at)}
        typ, cpp = (re.sub(rf"\b{was}\b", v["name"], x) for x in (typ, cpp))
    return Member(**{**vars(m), "cls": scope, "offset": m.offset - at, "name": _within(m.name, at), "type": typ, "cpp_type": cpp}), v


def declare(scope: str, have: List[Member], views: Dict[int, Dict], rows: Dict[Row, Dict[str, str]],
            moved: Optional[Dict[int, str]] = None) -> Tuple[List[str], List[str], Dict[str, str]]:
    """Put one member in place of those an array's elements were read as, in `have`, the members of one class, view or element (`scope`);
    `views`: what its members point to, by their offset; `moved`: a comment for each place that is only moved. An element of one field is
    that field's type, one of 1, 2, 4 or 8 bytes nothing is known of a number of its size; any other is a struct nested beside it, kept in
    `views` at the array's offset ("entry": its size, "views": what its own pointers lead to). (a line of each, those refused: a member lies
    across an element's end, or one that has a name in another than the first, {what a member was called: what it is now})."""
    out, refused, renamed = [], [], {}
    for r in sorted(rows, key=lambda r: (r.end - r.at, r.at)):          # one in an element of another first
        inside = [m for m in have if m.offset < r.end and r.at < m.end]
        mine = [m for m in inside if r.at <= m.offset and m.end <= r.at + r.stride]
        bad = [m for m in inside if not (m.published and (m.offset - r.at) % r.stride + m.size <= r.stride and (UNNAMED.match(m.name) or m in mine))]
        if bad:
            refused.append(f"{scope}+0x{r.at:X}, {r.count} elements of 0x{r.stride:X} bytes: {', '.join(m.name for m in bad)} lies across them")
            continue
        for off in [off for off in views if r.at + r.stride <= off < r.end]:
            del views[off]
        why = f"{r.count} of them: the code has them indexed or built, as at {where(rows[r])}"
        name, whole = f"m_aUnk{r.at:04X}", next((m for m in mine if m.size == r.stride and m.count is None), None)
        if whole is not None:
            one = Member(**{**vars(whole), "name": name, "count": r.count, "size": r.count * r.stride, "evidence": f"{why}; each: {whole.evidence}"})
            renamed[f"{scope}::{whole.name}"] = f"{scope}::{name}"
            if r.at in views:
                views[r.at] = {**views[r.at], "member": name}
        elif not mine and r.stride in (1, 2, 4, 8):
            typ = f"uint{8 * r.stride}"
            one = Member(cls=scope, offset=r.at, name=name, type=typ, cpp_type=typ, count=r.count, size=r.count * r.stride, align=r.stride,
                         status="MEASURED", evidence=f"{why}; each: nothing shows its kind", derived=True, source="fields")
        else:
            entry = f"Unk{r.at:04X}Entry"
            for m in mine:
                renamed[f"{scope}::{m.name}"] = f"{scope}::{entry}::{_within(m.name, r.at)}"
            both = [_moved(m, views.pop(m.offset, None), f"{scope}::{entry}", r.at) for m in mine]
            fields, inner = [m for m, _v in both], {m.offset: v for m, v in both if v is not None}
            views[r.at] = {"name": entry, "entry": r.stride, "fields": fields, "views": inner, "touched": {},
                           "moved": {off - r.at: text for off, text in (moved or {}).items() if r.at <= off < r.at + r.stride}}
            one = Member(cls=scope, offset=r.at, name=name, type="entry", cpp_type=entry, count=r.count, size=r.count * r.stride,
                         align=max((m.align for m in mine), default=1), status="MEASURED", evidence=why, derived=True, source="fields")
        have[:] = sorted([m for m in have if m not in inside] + [one], key=lambda m: m.offset)
        out.append(f"{scope}.{name} +0x{r.at:X}: {one.cpp_type}[{r.count}], 0x{r.stride:X} bytes each")
    return out, refused, renamed


def declare_all(members: Dict[str, List[Member]], views: Dict[str, Dict[int, Dict]], shared: List[Dict], classes: Dict[str, Dict[Row, Dict[str, str]]],
                objects: Dict[str, Dict[Row, Dict[str, str]]], moved: Dict[str, Dict[int, str]]) -> Tuple[List[str], List[str]]:
    """Declare every array: of the classes (`classes`, agreed's of fields.json) and of what their pointers lead to (`objects`, of
    pointers.json), whose views say which object each is of; a view that derives from a class holds what lies past that. `moved`: per
    class, a comment for each place that is only moved. ([a line of each], [those refused])."""
    out, refused, renamed = [], [], {}

    def of_view(scope: str, v: Dict) -> None:
        found = {r: at for r, at in objects.get(v.get("object"), {}).items() if r.at >= v.get("from", 0)}
        some, bad, now = declare(f"{scope}{v['name']}", v["fields"], v.setdefault("views", {}), found, v.get("moved"))
        out.extend(some)
        refused.extend(bad)
        renamed.update(now)
    for v in shared:
        of_view("", v)
    for cls, mine in sorted(views.items()):
        for _off, v in sorted(mine.items()):
            if not v.get("shared"):
                of_view(f"{cls}::", v)
    for cls, rows in sorted(classes.items()):
        some, bad, now = declare(cls, members.setdefault(cls, []), views.setdefault(cls, {}), rows, moved.get(cls))
        out += some
        refused += bad
        renamed.update(now)
    for v in shared:
        v["pointers"] = sorted(renamed.get(x, x) for x in v["pointers"])
    return out, refused


def report(declared: List[str]) -> List[str]:
    """derived.md's section on the arrays."""
    return ["", f"## Arrays in place ({len(declared)})", "",
            "What the classes, and what their pointers lead to, hold a fixed number of (roadmap 3.18, sdkgen/arrays.py), alike on every build: the "
            "game indexes it through a function that stops past the last, or MSVC builds each through its constructor.", ""] + [f"- {x}" for x in declared]
