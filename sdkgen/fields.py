# SPDX-License-Identifier: MIT
"""The fields of each class's objects: every place the class's own functions use, themselves or through what they
call, and the type those uses prove (roadmap 3.13). fields.json holds them, one list per class.

WHICH FUNCTIONS. A function in the tables of some classes, a class's constructor and destructor, and each
method a Lua handler names (functions.py) run on an object of the class that has them all as descendants,
or is their only one: their COMMON CLASS. Two classes of different roots have none: a function in both
their tables is judged for each root, within the smaller one's size. Whatever such a function hands the object,
an address inside it or a value read from it to, in one of the four register parameters, is read with it
(objwalk.py), as deep as calls go on handing it: an object built in place is filled by functions that know nothing
of its owner.

WHICH CLASS A FIELD BELONGS TO. Its offset says: the class of the common class's C++ line whose own part
(past its base's size, up to its own) holds it.

CLASS CHECKS. Code that asks an object for its class goes on as that class's: what stands under such a check
counts for the classes that can meet it (objclass.py), and for none where none can. CONTROL: every access then lies
inside its class's exact size, read from its ClassDef record; no walk knows that size. A function that breaks it (the
allocator reading a block's header before the object) is left out whole.

USES. Each access is one use of the place, at the width it reads or writes, with the address of the first
instruction that makes it. A value loaded from a field is followed through the registers and the frame, and into
what it is handed to, so what is done with the whole of it later is a use of the field too, at its width.
- `pointer`: memory is read or written at the value, or it is called. `address`: an address in the image or in the
  frame, or the address of an object or of a place in one, is stored there.
- `float`, `double`: a scalar instruction of that type reads or writes it (`movss` moves nothing else; `movsd`
  copies any 8 bytes, so only arithmetic, a comparison or a conversion says `double`). `floats`: an
  instruction on four floats at once.
- `signed`, `unsigned`: extended, converted, shifted, divided or compared as such a number (a byte's `movzx`
  says nothing: a flag is read so too). `integer`: any other arithmetic, an index (`imul` serves both signs).
  An unsigned order against a constant shows no sign (`0 <= x && x < 5` and a switch are written so).
  `bits`: tested under a mask, or changed by one.
- `truth`: a byte a test's result is stored in (`setcc`). `joined`: a byte flipped, or combined with another value,
  as a flag's may be. `zero`: asked only whether it is zero. `equal`: compared for equality alone.
- `load`, `store`: moved by a general register, or by `movd`. `clear`: zero stored. `one`: a byte set to 1. `ones`: a
  wider constant whose bytes are all 0 or 1 stored (several flags at once). `constant`: any other constant stored,
  of more bytes than one with those that are neither 0 nor 1 (`constant@01`: its first two).
- `set AI.BandType.BandData`: beside its `store`, that the value is that setting of a database record (3.15), and
  `set`, that it is something else, no constant; told where a setting fills the place. One of 8 bytes is
  the address of a record, a text or a curve, whole: it proves a pointer as `address` does. No other proves a width or a
  type; setnames.py takes the field's name from them.
- `record Combat.Hit/Hit`: a getter of that type of record (3.15) is handed the pointer there. It proves nothing here;
  recordtypes.py takes what the pointer leads to from it.
  `block`: 8 or 16 bytes moved by an xmm register. `array`: reached with an index: an array begins there.
- IN DOUBT, a name with a "?" after it (`pointer?`): made only where a field within 32 bytes (`objwalk.NEAR`) was
  compared with a constant other than 0. That may be a variant's tag, or the capacity that says whether a string's text
  lies in place, and the place a union's part. Such a use proves nothing; it speaks against a width or a kind that
  the sure uses prove, and a place only such uses would decide is undecided.

THE WIDTH is what the uses that do something with the value agree on, or else its moves, up to 4 bytes: no move of 1, 2
or 4 bytes is wider than its field anywhere the other uses prove one (a control of the tests). A move of 8 bytes PROVES
NONE: MSVC copies two 4-byte fields with one (FireVolume's +0x1B0 is stored so and used as an integer of 4), so a place
only moved so is a lead, `moved`; a wider constant (`mov word [m], 0x101` sets two flags), a block, or an
access at an address its width does not divide (no field lies so) says no more. An address used or stored as one is 8
bytes wide whatever is done with its low half (`mov eax, [end]; sub eax, [begin]`). A mask reads a part of a wider field
as well as the whole (MSVC shortens `test [m], 4`), and one byte's zero test beside a wider use the low byte: they
prove no width there, and a mask of one byte none anywhere. A place moved whole and set to a constant in a part is several
fields. Two widths left: undecided, and so are two fields that would share a byte.

THE TYPE. A pointer or a float where a use says so and none says another kind; an integer, with its sign
where every use that shows one agrees; a flag where a byte is set to a test's result, or to 1 where it is also cleared
or asked whether it is zero and nothing not known is stored, and nothing takes it for a number: no arithmetic, and no other
constant stored in it, by itself or as a part of a wider one, wherever that begins. Eight bytes compared unsigned, added to or masked may be an address (a list's end,
a tagged pointer): only signed use proves them an integer. A place whose uses show no kind keeps its width alone. Uses
of two kinds: undecided.

THE BUILDS TOGETHER. The two are one source compiled twice, and each compiler shows what the other hides, so a field
takes the uses of both and must be used on both.
"""

from __future__ import annotations

import collections
import json
import re
from types import MappingProxyType
from typing import Callable, Dict, FrozenSet, Iterable, List, Mapping, Optional, Set, Tuple

from . import arrays, births, growing, setnames
from .inner import Inner
from .inplace import Builders, Indexers
from .objclass import ObjectClasses
from .objwalk import CLASS_INFO, SET as STORED, Looks, ObjWalks, Reach
from .recordtypes import READ_AS, said as leads_to
from .vtables import own_blocks

KINDS = {"pointer": "pointer", "address": "pointer", "float": "float", "double": "double", "floats": "floats", "signed": "integer",
         "unsigned": "integer", "integer": "integer", "bits": "integer"}
SET = frozenset({"clear", "constant", "ones"})
WEAK = frozenset({"load", "store", "block"}) | SET         # the uses that only move a value


# -- what the uses prove ------------------------------------------------------------------------------
def plain(use: str) -> str:
    """A use's name without the bytes of its constant."""
    return re.sub("@[0-9]+", "", use)


def shown(use: str, width: int) -> Optional[str]:
    """The use that proves something: what a store puts there says no more than the store, but for a setting of 8 bytes,
    which is an address. What a pointer leads to says nothing of the place."""
    if use.startswith(READ_AS + " ") or use in growing.USES or arrays.sized(use) is not None:
        return None
    return plain(use) if not use.startswith(STORED) else "address" if use != STORED and width == 8 else None


def width_of(uses: Iterable[Tuple[str, int]]) -> Optional[int]:
    """The width the uses of a place agree on: an address's, or that of those that do more than move it, or
    its moves' where they are of 4 bytes at most."""
    uses = set(uses)
    if any(KINDS.get(u) == "pointer" for u, _w in uses):
        return 8
    moves = {w for u, w in uses if u in ("load", "store") and w <= 4}
    real = {w for u, w in uses if u not in WEAK and u != "array"}
    widest = max(real, default=0)
    for n in [n for n in real if n < widest or n == 1]:     # a mask may read a part of a wider field, and one byte always may
        if {u for u, w in uses if w == n and u not in WEAK} <= {"bits"} | ({"zero"} if n == 1 < widest else set()):
            real.discard(n)
    if not real and any(u in ("constant", "ones") and w < max(moves, default=0) for u, w in uses):
        return None                                     # moved whole, set in parts: a color's four bytes
    if not real:
        real = moves or {w for u, w in uses if u in SET and w == 1}
        real = real if all(w <= 4 for u, w in uses if u in ("load", "store")) else set()
    return real.pop() if len(real) == 1 and max(moves, default=0) <= max(real) else None


def type_of(uses: Iterable[Tuple[str, int]], width: int) -> Optional[Dict]:
    """{"kind": pointer, float, double, floats, integer, flag, or None for a width alone, "signed": True, False or
    None}; None where the uses show two kinds."""
    uses = set(uses)
    names = {u for u, w in uses if w == width or u not in WEAK}
    if width == 8:                                      # an address is compared, moved on and masked so too, or its low half
        names = {u for u in names if KINDS.get(u) != "integer" or (u, width) in uses and u == "signed"}
    kinds = {KINDS[u] for u in names if u in KINDS}
    if len(kinds) > 1:
        return None
    kind = kinds.pop() if kinds else None
    if kind is None and width == 1 and ("truth" in names or "one" in names and names & {"zero", "clear"}) \
            and names <= {"truth", "one", "zero", "joined"} | WEAK - {"store"}:       # a value no one knows may be any
        kind = "flag"
    signs = names & {"signed", "unsigned"}
    return {"kind": kind, "signed": (signs == {"signed"}) if kind == "integer" and len(signs) == 1 else None}


def _against(row: Dict, doubt: Iterable[Tuple[str, int]]) -> Optional[str]:
    """What the uses in doubt say against a place's width or kind, as its reason, or None."""
    real = {(u, w) for u, w in doubt if u not in WEAK and u != "array"}
    other = {w for u, w in real if w > row["width"] or w < row["width"] and row["kind"] != "pointer" and u != "bits" and (u, w) != ("zero", 1)}
    if other:
        return "used at " + " and at ".join(str(w) for w in sorted({row["width"], max(other)})) + " bytes"
    kinds = {KINDS[u] for u, w in real if u in KINDS and (row["width"] != 8 or KINDS[u] != "integer")} - {row["kind"]}
    if row["kind"] is not None and kinds:
        return "used as " + " and as ".join(sorted(kinds | {row["kind"]}))
    return None


def decide(places: Dict[int, Dict]) -> Dict[int, Dict]:
    """{offset: {"width", "kind", "signed"} or {"why"}} for the uses of one class's own part; a place only moved
    says how wide the moves are ("moved") where they agree. A use in doubt ("pointer?") proves nothing, and may
    speak against what the others prove."""
    out: Dict[int, Dict] = {}
    numbers = {off + int(i) for off, uses in places.items() for u, _w in uses                # bytes set to 2 or more
               for base, _at, which in [u.rstrip("?").partition("@")] if base == "constant" for i in which or "0"}
    places = {off: {(shown(u, w) if u == "array" or off % w == 0 else "block", w) for u, w in uses if shown(u, w)}
              for off, uses in places.items()}
    for off, every in places.items():
        uses, doubt = {(u, w) for u, w in every if u[-1] != "?"}, {(u[:-1], w) for u, w in every if u[-1] == "?"}
        names, w = {u for u, _w in uses}, width_of(uses)
        t = type_of(uses, w) if w is not None else None
        moves = {n for u, n in uses if u in ("load", "store")}
        if t is not None:
            out[off] = {"width": w, **t}
            why = _against(out[off], doubt)
            if why:
                out[off] = {"why": why}
            elif ({True: "unsigned", False: "signed"}.get(t["signed"]), w) in doubt:
                out[off]["signed"] = None
        elif w is not None:
            out[off] = {"why": "used as " + " and as ".join(sorted({KINDS[u] for u in names if u in KINDS}))}
        elif doubt and names <= WEAK | {"array"} and (not names or any(u not in WEAK and u != "array" for u, _w in doubt)):
            out[off] = {"why": "used only where a field beside it was compared with a constant: a union's part may be so"}
        elif names <= {"array"}:
            out[off] = {"why": "an array begins there"}
        elif names <= WEAK | {"array"} and len(moves) == 1:
            out[off] = {"why": f"{min(moves)} bytes moved at once: one field or several", "moved": min(moves)}
        elif names <= SET | {"block", "array"}:
            out[off] = {"why": "only set to constants, or copied with what lies beside it"}
        elif names - WEAK == {"bits"} and {n for u, n in uses if u not in SET} == {1}:
            out[off] = {"why": "only one byte masked: a field of its own or a part of a wider one"}
        else:
            out[off] = {"why": "used at " + " and at ".join(str(n) for n in sorted({n for u, n in uses if u != "array"})) + " bytes"}
    for off in numbers:                                 # a byte set to 2, by `mov word [m], 0x202` too, is no flag
        if out.get(off, {}).get("kind") == "flag":
            out[off] = {**out[off], "kind": None}
    for off in sorted(out):
        w = out[off].get("width")
        for o in sorted(o for o in out if w is not None and off < o < off + w and "width" in out[o]):
            out[off], out[o] = {"why": f"overlaps the field at {o:#x}"}, {"why": f"overlaps the field at {off:#x}"}
    return out


# -- the classes --------------------------------------------------------------------------------------
def functions_of(classes: List[Dict], methods: List[Dict]) -> Dict[int, Set[str]]:
    """function -> the classes it is a function of: by their tables, constructors, destructors and the
    methods named by the Lua handlers (functions.py)."""
    out: Dict[int, Set[str]] = collections.defaultdict(set)
    known = {c["name"] for c in classes}
    for c in classes:
        t = c.get("vtable") or {}
        for f in (t["slots"] if t.get("status") == "resolved" else []) + [c.get("ctor_rva"), c.get("dtor_rva")]:
            if f:
                out[int(f, 16)].add(c["name"])
    for f in methods:
        cls = f["name"].split("::")[0]
        if cls in known:
            out[int(f["function"], 16)].add(cls)
    return out


def places_of(reader, fg, ends, classes: List[Dict], methods: List[Dict], slots, settings: Dict[int, Tuple] = MappingProxyType({}),
              records: Dict[int, str] = MappingProxyType({}), news: FrozenSet[int] = frozenset(), meets: Callable[[ObjWalks], ObjWalks] = lambda w: w,
              looks: Looks = Looks(), tells: Mapping[int, Tuple] = MappingProxyType({})) -> Dict:
    """What the classes' own functions do with their objects, by (class, path): {"places": {class: {path: {(use, width):
    (function, address)}}}, "past": {function: {class: offsets}}, "asked": the pointers whose object is asked for its
    class, "handed": {(class, path): {(function, parameter)}}, the functions a field's value is handed to as it came,
    "needs": {(function, parameter): the classes whose own part it uses of an object it is given}, "held": {(class, offset):
    the tables of the object in place there}, "tables": every place a table is stored, "spilled": the places of such objects
    past their class's end (inner.py; slots(address): a table's functions), "lua": {a function no table, constructor or
    destructor gives a class, only the Lua method it is named by: the classes whose own part it, and what it calls, uses of
    its object}, "through": {(class, a table's path): the calls through it (objwalk.Reached)}, the class the one the function
    runs on, "walks": the walks}. `settings`: the getters of the database's settings (getters.returns), `records`: the type
    whose records each of them, and of those that pick one of several values, reads (getters.record_types); `news`: `operator new`
    (births.allocators); `looks`: how the code finds the database's records (categories.py); `tells`: {a function: what its parameters are where Lua's methods
    call it} (recordparams.tells); `meets`: the walks that meet the engine's objects too, of walks that know who makes one (enginedoc.know); "made": what a member leads to where one kind of new object is stored there, "beyond": where one is used past its end, "one_type": the members one constructor's objects are stored in (births.read)."""
    from .arguments import base_of_classes
    blocks = own_blocks(reader)
    known = ObjectClasses(classes, base_of_classes({c["name"]: c for c in classes}), blocks)

    def fresh(makers=MappingProxyType({})) -> ObjWalks:
        return ObjWalks(reader, fg, ends, blocks, frozenset(known.records), settings, Indexers(reader.pe), Builders(reader.pe), news, makers, looks)
    _ = fg.entries                                      # the reader's call sites
    walks = meets(fresh(births.makers(news, lambda t: {fg.primary(s) for s in reader.sites.get(t, ())} - {None}, fresh)))
    reach = Reach(walks, known.narrow)
    places: Dict[str, Dict[Tuple, Dict]] = collections.defaultdict(dict)
    past: Dict[int, Dict[str, List[int]]] = collections.defaultdict(dict)
    asked: Dict[Tuple[str, Tuple], Set[int]] = {}
    handed: Dict[Tuple[str, Tuple], Set] = {}
    given: Dict[Tuple[str, Tuple], Set] = {}
    images: Dict[Tuple[str, Tuple], Set[int]] = {}
    born: Dict[Tuple[str, Tuple], Set] = {}
    needs: Dict[Tuple[int, int], Dict[str, int]] = {}
    tabled, lua = functions_of(classes, []), {}
    through: Dict[Tuple[str, Tuple], Set] = {}

    def add(cls: str, p: Tuple, uses: Dict):
        have = places[known.owner(cls, p[0])].setdefault(p, {})
        for use, where in uses.items():
            have[use] = min(where, have.get(use, where))
    for f, names in sorted(functions_of(classes, methods).items()):
        top = known.common(names)
        tops = [top] if top is not None else sorted({known.line(n)[-1] for n in names})
        least = min(known.size[t] for t in tops)
        for t in tops:
            got = reach.read(f, t, lambda c: known.size[c] if len(tops) == 1 else min(known.size[c], least), tell=tells.get(f, ()))
            for (g, cls), offs in got.past.items():
                past[g][cls] = sorted(set(offs) | set(past[g].get(cls, [])))
            for into, those_ in ((asked, got.asked), (handed, got.handed), (given, got.given), (born, got.born)):
                for (cls, p), those in those_.items():
                    into.setdefault((known.owner(cls, p[0]), p), set()).update(those)
            for (g, i, cls), last in got.whole.items():
                need = needs.setdefault((g, i), {})
                part = known.owner(cls, last)
                need[part] = max(last, need.get(part, 0))
            for into, those_ in ((images, got.images), (through, got.through)):
                for k, those in those_.items():
                    into.setdefault(k, set()).update(those)
            for (cls, p), uses in got.places.items():
                add(cls, p, uses)
            if f not in tabled:
                lua.setdefault(f, set()).update(known.owner(t, p[0]) for (cls, p) in got.places
                                                if cls == t and (known.base(t) or p[0] >= CLASS_INFO))
    inner = Inner(walks, slots)
    held, spilled = inner.held(images), []
    for (cls, off), tables in sorted(held.items()):
        for got in map(inner.read, sorted(tables)):
            def at(p: Tuple, width: int = 1) -> Optional[Tuple]:
                return (off + p[0],) + p[1:] if 0 <= off + p[0] <= known.size[cls] - width else None
            for p, uses in got["places"].items():
                q = at(p, min(growing.widths(uses)) if len(p) == 1 else 8)
                if q is None:
                    spilled.append((cls, off, p))
                else:
                    add(cls, q, uses)
            for into, name in ((asked, "asked"), (handed, "handed"), (given, "given"), (born, "born")):
                for p, those in got[name].items():
                    if at(p):
                        into.setdefault((known.owner(cls, at(p)[0]), at(p)), set()).update(those)
    made, beyond, one_type = births.read(inner, born, {"handed": handed, "given": given, "images": images, "asked": asked}, add, known.owner)
    for (cls, p), those in handed.items():
        for f, i in those:
            if i == 0 and f in records:
                add(cls, p, {(f"{READ_AS} {records[f]}", 8): (f, f)})
    got = {"places": places, "past": past, "asked": asked, "handed": handed, "given": given, "images": images, "needs": needs, "held": held, "tables": inner.tables,
           "lua": lua, "inner": inner, "spilled": spilled, "through": through, "known": known, "walks": walks.walks, "born": born, "made": made, "beyond": beyond, "one_type": one_type}
    arrays.fold(got, known.owner)
    growing.read(got, (growers := growing.Growers(reader.pe)), known.owner, growers.makes)
    return got


def read(got: Dict, classes: List[Dict], also: Dict[str, Dict[int, Dict]]) -> Dict:
    """fields.json from places_of's result and what is done through pointers to the classes' objects (also, pointed.py):
    {"classes": {class: [a field]}, "functions": how many were read, "past": those that reach outside
    their class's object, left out, with an offset and how many classes' objects they are handed, "in_place": how many
    objects in place were read through their tables, "spilled": what lies past their class's end}."""
    def every(cls: str) -> Dict[int, Dict]:
        out = {p[0]: dict(u) for p, u in got["places"].get(cls, {}).items() if len(p) == 1}
        for off, uses in also.get(cls, {}).items():
            have = out.setdefault(off, {})
            for use, where in uses.items():
                have[use] = min(where, have.get(use, where))
        return arrays.onto_first(out)
    return {"functions": len(got["walks"]), "cut": sorted(f"{f:#x}" for f, w in got["walks"].items() if w.cut),
            "past": {f"{f:#x}": {"offsets": sorted({f"{o:#x}" for v in by.values() for o in v}), "classes": len(by)}
                     for f, by in sorted(got["past"].items())},
            "in_place": len(got["held"]), "spilled": sorted(f"{c}+{o:#x}" for c, o, _p in got["spilled"]),
            "classes": {c["name"]: to_json(every(c["name"])) for c in classes if c["name"] in got["places"]}}


def to_json(places: Dict[int, Dict]) -> List[Dict]:
    """A class's fields, by offset: what is proven of each, and its uses, each with one instruction (use,
    width, function, address)."""
    got = decide(places)
    set_ = [(off, off + w) for off, uses in places.items() for u, w in uses if u.startswith(STORED + " ")]

    def told(off: int, u: str, w: int) -> bool:
        """What else is stored is told only over a place some setting fills."""
        return u != STORED or any(off < hi and lo < off + w for lo, hi in set_)
    return [{"offset": f"{off:#x}", **got[off],
             "uses": [[u, w, f"{f:#x}", f"{at:#x}"] for (u, w), (f, at) in sorted(places[off].items()) if told(off, u, w)]}
            for off in sorted(places)]


def dump(doc: Dict, head: Dict) -> str:
    """fields.json's text, one field a line."""
    def one(x) -> str:
        return json.dumps(x, separators=(", ", ": "))
    rest = {k: v for k, v in doc.items() if k != "classes"}
    lines = ["{"] + [f" {one(k)}: {one(v)}," for k, v in {**head, **rest}.items()] + [' "classes": {']
    names = list(doc["classes"])
    for n in names:
        rows = doc["classes"][n]
        lines += [f"  {one(n)}: ["] + [f"   {one(r)}{',' if r is not rows[-1] else ''}" for r in rows]
        lines.append("  ]" + ("," if n != names[-1] else ""))
    return "\n".join(lines + [" }", "}"]) + "\n"


# -- what every build proves --------------------------------------------------------------------------
PROVES = {"pointer": ("pointer", "address"), "float": ("float",), "double": ("double",), "floats": ("floats",), "flag": ("truth", "one"),
          "integer": ("signed", "unsigned", "bits", "integer"), None: ("zero", "equal", "unsigned", "integer", "bits", "truth", "one", "joined", "load", "store", "clear", "constant")}
SAID = {"pointer": "memory is reached through it", "address": "an address is stored in it", "float": "a float instruction uses it",
        "double": "a double instruction uses it", "floats": "an instruction uses it as four floats",
        "truth": "set to a test's result", "one": "set to 1", "signed": "used as a signed number", "unsigned": "used as an unsigned number",
        "bits": "masked", "joined": "combined with another value", "integer": "used as an integer", "zero": "compared with zero", "equal": "compared",
        "load": "read", "store": "written", "clear": "set to 0", "constant": "set to a constant"}


def _by_offset(rows: List[Dict]) -> Dict[int, Dict]:
    return {int(r["offset"], 16): r for r in rows}


def proof(row: Dict, uses: List) -> Optional[Tuple[str, str]]:
    """(use, address) of the instruction among a build's uses that shows best what the place is, or None."""
    names = PROVES[row.get("kind")]
    if row.get("signed") is not None:
        names = ("signed",) if row["signed"] else ("unsigned",)
    got = {shown(u, w): at for u, w, _f, at in uses if w == row.get("width", row.get("moved"))}
    use = next((n for n in names if n in got), None)
    return (use, got[use]) if use else None


def together(docs: Dict[str, Dict]) -> Dict[str, Dict[int, Dict]]:
    """class -> offset -> what the uses of every build say together of a place each of them uses (decide's rows), and
    on each build that shows it the use that does and that instruction's address. The builds are one source
    compiled twice: what one compiler moved into a function of its own, the other left in the loop, so one may
    show a kind the other does not. A place some build does not use is left out, but speaks against what it
    contradicts."""
    out: Dict[str, Dict[int, Dict]] = {}
    first, *others = sorted(docs, key=lambda b: (b.split("-")[0] != "steam", b))
    for cls in docs[first]["classes"]:
        by = {b: _by_offset(docs[b]["classes"].get(cls, [])) for b in [first] + others}
        places = {off: {(u, w) for r in by.values() if off in r for u, w, _f, _at in r[off]["uses"]}
                  for off in sorted(set().union(*by.values()))}
        for off, row in decide(places).items():
            if all(off in r for r in by.values()):
                shown = {b: proof(row, r[off]["uses"]) for b, r in by.items()}
                out.setdefault(cls, {})[off] = {**row, "uses": {b: u for b, u in shown.items() if u}}
    return out


def agreed(docs: Dict[str, Dict]) -> Dict[str, Dict[int, Dict]]:
    """The fields among what the builds say together: a width, a kind and a sign for each."""
    got = {c: {off: r for off, r in rows.items() if "why" not in r} for c, rows in together(docs).items()}
    return {c: rows for c, rows in got.items() if rows}


def leads(docs: Dict[str, Dict]) -> Dict[str, Dict[int, str]]:
    """class -> offset -> the comment on a place that is only moved, all of its moves as wide: how many fields lie in
    it the code does not say."""
    return {c: {off: f"{r['moved']} bytes moved at once, one field or several: {said(r)}" for off, r in rows.items() if "moved" in r}
            for c, rows in together(docs).items()}


def compare(a: Dict, b: Dict) -> Dict:
    """Two builds' fields: decided alike, or one showing more of the kind than the other; decided against each
    other (two widths, two kinds, two signs, or together nothing: a disagreement); decided on one only (the
    other compiler moved the place together with what lies beside it, or never)."""
    both = agreed({"a": a, "b": b})
    alike, fuller, differ, one = 0, [], [], []
    for cls in sorted(set(a["classes"]) | set(b["classes"])):
        ra, rb = _by_offset(a["classes"].get(cls, [])), _by_offset(b["classes"].get(cls, []))
        for off in sorted(set(ra) | set(rb)):
            x, y = (r if r and "why" not in r else None for r in (ra.get(off), rb.get(off)))
            if x and y:
                shown = [{r[k] for r in (x, y)} - {None, "flag"} for k in ("kind", "signed")]
                if x["width"] != y["width"] or max(map(len, shown)) > 1 or off not in both.get(cls, {}):
                    differ.append(f"{cls}+{off:#x}")
                elif (x["kind"], x["signed"]) != (y["kind"], y["signed"]):
                    fuller.append(f"{cls}+{off:#x}")
                else:
                    alike += 1
            elif x or y:
                one.append(f"{cls}+{off:#x}")
    return {"alike": alike, "fuller": fuller, "differ": differ, "one": one}


# -- the headers --------------------------------------------------------------------------------------
def member_type(row: Dict) -> Tuple[str, str]:
    """(facts type, name prefix) of a field no one named: an integer is unsigned unless its uses prove a sign."""
    kind, w = row["kind"], row["width"]
    if kind == "pointer":
        return "ptr", "m_pUnk"
    if kind in ("float", "double"):
        return kind, "m_fUnk" if kind == "float" else "m_dUnk"
    if kind == "floats":
        return "float[4]", "m_fUnk"
    if kind == "flag":
        return "uint8", "m_bUnk"
    return ("int" if row["signed"] else "uint") + str(8 * w), "m_nUnk" if kind == "integer" else "m_Unk"


def said(row: Dict) -> str:
    """What a field's uses show, and where on each build: `memory is reached through it, Steam 0x12, GOG 0x34`."""
    at = collections.defaultdict(list)
    for b, (use, where) in row["uses"].items():
        at[SAID[use]].append(f"{'GOG' if b.startswith('gog') else b.split('-')[0].capitalize()} {where}")
    return "; ".join(f"{word}, {', '.join(where)}" for word, where in at.items())


def evidence(row: Dict) -> str:
    """The comment on a field no one named."""
    return ("" if row["kind"] else "only moved: " if all(u in WEAK for u, _at in row["uses"].values())
            else "kind not proven: ") + said(row)


def declare(off: int, row: Dict, names: Set[str]) -> Tuple[str, str, str]:
    """(facts type, name, evidence) of a field no other rule names: by the setting that fills it (setnames.mark) where
    that gives a name none of `names` is, else by its offset."""
    got, record = row.get("filled"), row.get("record")
    typ, prefix = member_type(row)
    name, why = f"{prefix}{off:04X}", [evidence(row)]
    named = got is not None and "member" in got and got["member"][1] not in names
    if named:
        typ, name = got["member"]
    if record is not None and typ == "ptr":             # what the record's type is known by (recordtypes.mark)
        typ = f"record:{record['struct']}"
        if record["setting"] is None or got is None or got["settings"] != [record["setting"]]:     # else its own text says it
            why.insert(0, leads_to(record))
    if got is not None:
        why.insert(0 if named else len(why), setnames.said(got))
    return typ, name, "; ".join(why)


def members_doc(rows: Dict[str, Dict[int, Dict]], taken, line=lambda c: [c], names=lambda _c: set()) -> Dict:
    """The facts document of the fields no member covers (taken(class, offset, end): one does). `line(class)`: it and
    its bases, `names(class)`: the names its own members have, for a name a base has is not given again."""
    doc: Dict[str, Dict] = {"classes": {}}
    given: Dict[str, Set[str]] = {}
    for cls, fs in sorted(rows.items(), key=lambda kv: (len(line(kv[0])), kv[0])):
        given[cls] = set()
        for off, r in sorted(fs.items()):
            if taken(cls, off, off + r["width"]):
                continue
            typ, name, why = declare(off, r, set().union(*(given.get(c, set()) | names(c) for c in line(cls))))
            given[cls].add(name)
            doc["classes"].setdefault(cls, {"members": []})["members"].append(
                {"offset": f"0x{off:X}", "name": name, "type": typ, "status": "MEASURED", "evidence": why})
    return doc


def retype(members: Dict[str, List], rows: Dict[str, Dict[int, Dict]]) -> List[str]:
    """Give each derived member the type its uses prove where its own rule could not tell: a uint64 that memory
    is reached through is a pointer (`m_nTarget` becomes `m_pTarget`), an int32 used as an unsigned number a
    uint32. Returns what changed."""
    out = []
    for cls, ms in sorted(members.items()):
        for m in ms:
            r = rows.get(cls, {}).get(m.offset)
            if r is None or not m.derived or m.count is not None or r["width"] != m.size:
                continue
            if m.type == "uint64" and r["kind"] == "pointer":
                old, m.type, m.cpp_type = m.name, "ptr", "void*"
                m.name = re.sub(r"^m_n(?=[A-Z])", "m_p", m.name)
            elif m.type == "int32" and r["signed"] is False:
                old, m.type, m.cpp_type = m.name, "uint32", "uint32"
            else:
                continue
            m.evidence += f" Its type by its uses: {said(r)}."
            out.append(f"{cls}.{old} +0x{m.offset:X}: {m.cpp_type} {m.name}")
    return out


# -- the reports --------------------------------------------------------------------------------------
def _tally(rows: Iterable[Dict]) -> List[str]:
    """`583 pointers, 459 floats, ...` of decided fields."""
    word = {"pointer": "pointers", "float": "floats", "double": "doubles", "floats": "groups of four floats",
            "flag": "flags", "integer": "integers", None: "of a kind not proven"}
    n = collections.Counter(r["kind"] for r in rows)
    return [f"{n[k]} {word[k]}" for k in word if n[k]]


def report_lines(doc: Dict) -> List[str]:
    """report.md's section on one build's fields."""
    rows = [r for rs in doc["classes"].values() for r in rs]
    got = [r for r in rows if "why" not in r]
    why = collections.Counter(re.sub(r"0x[0-9a-f]+", "..", r["why"]) for r in rows if "why" in r)
    past = [f"{f} ({p['classes']} class{'es' if p['classes'] > 1 else ''}, at {', '.join(p['offsets'])})" for f, p in doc["past"].items()]
    return ["", "## Fields the classes' own functions use", "", "| What | Count |", "| --- | --- |",
            f"| Functions read (tables, constructors, destructors, named methods, all they hand the object to) | {doc['functions']} |",
            f"| CONTROL: functions reaching outside their class's exact size, left out | {len(past)}: {'; '.join(past) or 'none'} |",
            f"| Functions cut (longer than the walk reads) | {len(doc['cut'])} |",
            f"| Places touched | {len(rows)} in {len(doc['classes'])} classes |",
            f"| ... whose width is proven | {len(got)}: {', '.join(_tally(got))} |"] + \
        [f"| ... undecided: {w} | {n} |" for w, n in sorted(why.items(), key=lambda kv: (-kv[1], kv[0]))]


def derived_lines(rows: Dict[str, Dict[int, Dict]], members: Dict[str, List], retyped: List[str]) -> List[str]:
    """derived.md's section on the fields the builds prove, and what the headers make of them."""
    every = [(c, o, r) for c, fs in rows.items() for o, r in fs.items()]
    if not every:
        return []
    mine = [m for ms in members.values() for m in ms if m.source == "fields"]
    lines = ["", f"## Fields the classes' own functions use ({len(every)} in {len(rows)} classes)", "",
             "Every place the functions of a class's table, its constructor, destructor and named methods, and all they "
             "hand the object, an address inside it or a value read from it to, use on every build, where the uses of all builds "
             f"together prove its width (roadmap 3.13, sdkgen/fields.py): {', '.join(_tally(r for _c, _o, r in every))}. "
             f"{len(mine)} have no name from any other rule and are declared by their offset (`m_pUnk`, `m_fUnk`, `m_bUnk`, "
             "`m_nUnk`; `m_Unk` where only the width is proven). `fields.json` lists them all, with every use.", "",
             "| Class | Fields | Declared by offset | Pointers | Floats | Flags | Integers | Width alone |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for c, fs in sorted(rows.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        n = collections.Counter(r["kind"] for r in fs.values())
        lines.append(f"| {c} | {len(fs)} | {sum(1 for m in mine if m.cls == c)} | {n['pointer']} | "
                     f"{n['float'] + n['double'] + n['floats']} | {n['flag']} | {n['integer']} | {n[None]} |")
    return lines + ["", f"Named members whose type their uses give ({len(retyped)}):", ""] + [f"- {x}" for x in retyped]
