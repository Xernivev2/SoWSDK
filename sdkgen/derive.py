# SPDX-License-Identifier: MIT
"""SDK facts derived from the Lua bindings, recomputed on every generation.

Three products, each from data/<build>/bindings.json and classes.json alone:

1. VIRTUAL NAMES. A binding whose only effect on `self` is one call through
   self's table, made in the handler itself, names that slot: GameBase:
   SetVisible calls slot 0x18 and nothing else, so slot 0x18 is SetVisible.
   A slot two bindings name differently is left unnamed and reported. A name
   is used once per inheritance line: C++ would read a second `SetEnabled()`
   in a subclass as an OVERRIDE, not a new slot, and every later slot would
   shift by one.
2. ABSTRACT TABLE FLOORS. An abstract class has no table of its own, but a
   binding that calls slot n on a `self` of that class proves the class's
   interface has at least n + 1 slots. Its slots are then declared on it,
   not on each concrete child.
3. FIELD EVIDENCE. Every offset a binding reads or writes on `self`, filed
   under the class that owns those bytes, for the header comments and for
   checking the curated members' proofs.
"""

from __future__ import annotations

import re

from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

from .propnames import member_name


def _ancestors(classes: Dict[str, Dict], name: str) -> List[str]:
    out, cur = [], classes[name]["parent"]
    while cur is not None:
        out.append(cur)
        cur = classes[cur]["parent"]
    return out


def _descendants(classes: Dict[str, Dict], name: str) -> List[str]:
    out, stack = [], list(classes[name]["children"])
    while stack:
        n = stack.pop()
        out.append(n)
        stack.extend(classes[n]["children"])
    return out


def owner_of_field(classes: Dict[str, Dict], cls: str, off: int, has_vptr: Dict[str, bool]) -> Optional[str]:
    """The class in `cls`'s ancestry that owns byte `off`."""
    for c in [cls] + _ancestors(classes, cls):
        p = classes[c]["parent"]
        lo = classes[p]["size"] if p else (8 if has_vptr.get(c) else 0)
        if lo <= off < classes[c]["size"]:
            return c
    return None


def abstract_floors(classes: Dict[str, Dict], bindings: List[Dict]) -> Dict[str, int]:
    floors: Dict[str, int] = {}
    for b in bindings:
        s = b.get("self_class")
        if s and classes.get(s, {}).get("abstract") and b["vslots"]:
            floors[s] = max(floors.get(s, 0), max(b["vslots"]) + 1)
    return floors


def thin_virtuals(bindings: List[Dict]) -> List[Dict]:
    """Bindings whose only effect on self is one direct call through its table."""
    return [b for b in bindings
            if b.get("self_class") and len(b["vslots"]) == 1 and not b["fields"]
            and not b["paths"] and not b["calls"]]


def slot_names(classes: Dict[str, Dict], plan: Dict[str, range],
               bindings: List[Dict]) -> Tuple[Dict[Tuple[str, int], Dict], List[str]]:
    """(declaring class, slot) -> {name, evidence}; and the conflicts found."""

    def declaring(cls: str, slot: int) -> Optional[str]:
        for c in [cls] + _ancestors(classes, cls):
            if slot in plan.get(c, range(0)):
                return c
        return None

    proposals: Dict[Tuple[str, int], Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))
    for b in thin_virtuals(bindings):
        s = b["self_class"]
        slot = b["vslots"][0]
        targets = []
        d = declaring(s, slot)
        if d is not None:
            targets = [d]
        else:
            # the slot is declared below an abstract self: every subclass line that has it
            targets = sorted({declaring(x, slot) for x in _descendants(classes, s)} - {None})
        for t in targets:
            proposals[(t, slot)][b["member"]].append(f"{b['class']}:{b['member']}")

    conflicts: List[str] = []
    named: Dict[Tuple[str, int], Dict] = {}
    used: Dict[str, Set[str]] = defaultdict(set)        # class -> names declared there
    order = {n: i for i, n in enumerate(classes)}
    for (c, slot) in sorted(proposals, key=lambda k: (order.get(k[0], 0), k[1])):
        names = proposals[(c, slot)]
        if len(names) != 1:
            conflicts.append(f"{c} slot 0x{slot:X}: " + ", ".join(sorted(names)))
            continue
        (name, evidence), = names.items()
        line = [c] + _ancestors(classes, c) + _descendants(classes, c)
        if any(name in used[x] for x in line):
            conflicts.append(f"{c} slot 0x{slot:X}: {name} already names another slot on this line")
            continue
        if name in line:
            # a method named like a class on its own line would read as a constructor
            conflicts.append(f"{c} slot 0x{slot:X}: {name} is a class name on this line")
            continue
        used[c].add(name)
        named[(c, slot)] = {"name": name, "evidence": sorted(set(evidence))}

    # roadmap 1.6 (report A, measured 2026-12-20): a slot whose table holds, at that slot, the very
    # function a named slot's line holds there, a function no table holds at another slot, has that
    # name and that signature (the same code): BaseLayerClass's and BrushBase's 0x18 to 0x1B hold
    # BaseClass's SetVisible, GetVisible, Remove and RemoveFromWorld. Nothing says the class
    # inherits from the named slot's class (no constructor chain stores its table).
    def slots_of(c: Dict) -> List[str]:
        got = (c.get("vtable") or {}).get("slots")
        return got if isinstance(got, list) else []
    where: Dict[str, Set[int]] = defaultdict(set)
    for c in classes.values():
        for i, f in enumerate(slots_of(c)):
            where[f].add(i)
    held: Dict[Tuple[int, str], Set[Tuple[str, str]]] = defaultdict(set)
    for (d, slot), v in named.items():
        for x in [d] + _descendants(classes, d):
            sl = slots_of(classes[x])
            if slot < len(sl):
                held[(slot, sl[slot])].add((d, v["name"]))
    for c in sorted(classes, key=lambda n: order.get(n, 0)):
        sl = slots_of(classes[c])
        for slot in plan.get(c, range(0)):
            if (c, slot) in named or slot >= len(sl):
                continue
            src = held.get((slot, sl[slot]))
            if not src or len(src) != 1 or where[sl[slot]] != {slot}:
                continue
            (d, name), = src
            line = [c] + _ancestors(classes, c) + _descendants(classes, c)
            if any(name in used[x] for x in line) or name in line:
                conflicts.append(f"{c} slot 0x{slot:X}: {name} (the function {d}'s slot holds) already names "
                                 f"another slot on this line, or a class")
                continue
            used[c].add(name)
            named[(c, slot)] = {"name": name, "evidence": named[(d, slot)]["evidence"], "same_as": d}
    return named, conflicts


def slot_users(classes: Dict[str, Dict], plan: Dict[str, range],
               bindings: List[Dict]) -> Dict[Tuple[str, int], List[str]]:
    """(declaring class, slot) -> every binding that calls it on self."""
    out: Dict[Tuple[str, int], List[str]] = defaultdict(list)
    for b in bindings:
        s = b.get("self_class")
        if not s:
            continue
        for slot in b["vslots"]:
            for c in [s] + _ancestors(classes, s) + _descendants(classes, s):
                if slot in plan.get(c, range(0)):
                    out[(c, slot)].append(f"{b['class']}:{b['member']}")
    return {k: sorted(set(v)) for k, v in out.items()}


_ACCESSOR = (("GetIs", "Is", "get"), ("SetIs", "Is", "set"), ("Get", "", "get"),
             ("Set", "", "set"), ("Is", "Is", "get"), ("Has", "Has", "get"))
_FLAG_START = ("Is", "Can", "Has", "Allow", "Should", "Use", "Enable", "Disable")
_FLAG_END = ("Enabled", "Disabled", "Visible", "Invisible", "Allowed", "Active", "Hidden", "able")


def _accessor(member: str) -> Optional[Tuple[str, str]]:
    """('RevengeCameraEnabled', 'get' | 'set') for an accessor-shaped name."""
    for prefix, keep, kind in _ACCESSOR:
        if member.startswith(prefix) and len(member) > len(prefix) and member[len(prefix)].isupper():
            return keep + member[len(prefix):], kind
    return None


_WIDTHS = {"z8": "i8", "s8": "i8", "z16": "i16", "s16": "i16", "s32": "i32", "z32": "i32"}


def _member_type(base: str, kinds: Set[str]) -> Optional[Tuple[str, str]]:
    """(facts type, LithTech Hungarian prefix) from the access kinds, or None.

    Integers stay integers: a uint64 the method never dereferences may be a
    pointer or a handle, and nothing here has proven which. A byte whose
    accessor reads like a flag (SetTargetable, GetIsPlayerFollower) keeps the
    `b` prefix but stays uint8: the engine may store values other than 0/1.
    """
    widths = {k.split(":", 1)[1] for k in kinds if ":" in k}
    if "ptr" in kinds:
        return ("ptr", "p") if widths <= {"i64"} else None
    if len(widths) != 1:
        return None
    w = widths.pop()
    if w == "f32":
        return "float", "f"
    if w == "f64":
        return "double", "d"
    if w == "i8":
        flag = base.startswith(_FLAG_START) or base.endswith(_FLAG_END)
        return "uint8", ("b" if flag else "n")
    return {"i16": ("uint16", "n"), "i32": ("int32", "n"), "i64": ("uint64", "n")}.get(w)


_NAME = re.compile(r"^m_([a-z]+)(Is(?=[A-Z]))?([A-Z]\w*)$")


def _subject(name: str) -> str:
    """What a member's name says, for telling whether two names name one thing (roadmap 3.6): its
    words without an Is-predicate's `Is`, and a byte's `b` and `n` alike (the prefix the name's
    words choose, `IsArmed` a flag's and `Armed` not): m_bIsEnabled and m_bEnabled, m_bIsArmed and
    m_nArmed, are one subject, as IsEnabled reads the field SetEnabled stores. Island keeps its Is."""
    m = _NAME.match(name)
    if not m:
        return name
    return f"m_{'bn' if m.group(1) in ('b', 'n') else m.group(1)}{m.group(3)}"


def _one_name(names: Set[str]) -> Optional[str]:
    """The one name for a field the rules name: names of one subject are one, its Is form kept where
    there is one (the predicate names it: no name the other rules give changes); None where they
    disagree otherwise."""
    if not names or len({_subject(n) for n in names}) != 1:
        return None
    forms = {n for n in names if _NAME.match(n) and _NAME.match(n).group(2)} or set(names)
    return next(iter(forms)) if len(forms) == 1 else None


def _words(text: str) -> List[str]:
    """A CamelCase name's words: SpawnCount is Spawn, Count."""
    return re.findall(r"[A-Z]+(?![a-z])|[A-Z][a-z]*|[0-9]+", text)


def _fuller_name(p: Dict) -> Optional[str]:
    """The longer of two names of one field where its words begin or end with all of the other's
    (AISpawnerAmbientSet's GetCount and GetSpawnCount, both of +0x244): the shorter says less of the same
    thing. Only where both accessors read or store the field itself (`whole`): one that converts it
    (SetMinHealthPct beside SetMinHealth) speaks of another value."""
    if len(p["names"]) != 2 or not p["names"] <= p["whole"]:
        return None
    short, full = sorted(p["names"], key=len)
    a, b = _NAME.match(short), _NAME.match(full)
    if not a or not b or a.group(1, 2) != b.group(1, 2):
        return None
    wa, wb = _words(a.group(3)), _words(b.group(3))
    return full if len(wa) < len(wb) and wa in (wb[:len(wa)], wb[-len(wa):]) else None


def _field_name(p: Dict) -> Optional[str]:
    """The name a field's proposal gives it, or None where its names disagree."""
    return _one_name(p["names"]) or _fuller_name(p)


NUMBER = frozenset({"zext", "sext", "i2f", "f2i"})      # a number's own conversions between C and Lua


def _takes_whole(row: Optional[Dict], off_hex: str, kind: str) -> bool:
    """Whether a handler that touches one field of self pushes the field itself, or stores its argument
    itself there (arguments.json's row; a number's conversion to and from Lua's float aside)."""
    if not row:
        return False
    here = {"kind": "field", "owner": "self", "offset": off_hex}
    if kind == "get":
        values = [p.get("value") or {} for r in row.get("results") or [] for p in r["pushes"]]
        return bool(values) and all(v.get("field") == here and set(v["conv"]) <= NUMBER for v in values)
    stored = [f["params"] for f in row.get("flows") or [] if f["target"] == here]
    return bool(stored) and all(len(ps) == 1 and set(ps[0]["conv"]) <= NUMBER and not ps[0]["through"] for ps in stored)


def _proposal() -> Dict:
    """A field's proposal: its names, types and proofs, each proof under the rule that gives it."""
    return {"names": set(), "types": set(), "proof": set(), "leaf": set(), "returns": set(), "stores": set(),
            "writes": set(), "props": set(), "texts": set(), "whole": set(), "family": {}, "vector": set(), "flow": set(), "slots": set(),
            "by": {"effect": set(), "returns": set(), "stores": set(), "writes": set(), "props": set()}}


def _evidence(p: Dict) -> str:
    """Each rule's reason, for the proofs it gives (a binding the binding rule already cites is not
    cited again for its method)."""
    def lua(xs) -> str:
        return ", ".join(x[4:].replace(".", ":") for x in sorted(xs))
    effect = p["by"]["effect"]
    parts = []
    if effect:
        parts.append(f"Lua {lua(effect)}: this field is the method's only effect on self"
                     + (f" (through the leaf method{'s' if len(p['leaf']) > 1 else ''} "
                        f"{', '.join(sorted(p['leaf']))})." if p["leaf"] else "."))
    if p["family"]:
        parts.append(f"Lua {', '.join(f'{k} ({v})' for k, v in sorted(p['family'].items()))}: each stores its own "
                     f"constant in this field, its only effect on self; the name is the words they share.")
    if p["vector"]:
        parts.append(f"Lua {lua(p['vector'])}: stores its three float arguments here, in order, and does nothing else.")
    if p["flow"]:
        parts.append(f"Lua {lua(p['flow'])}: stores its argument in this field, and only constants in others.")
    if p["by"]["returns"] - effect:
        parts.append(f"Lua {lua(p['by']['returns'] - effect)}: the value its method {', '.join(sorted(p['returns']))} "
                     f"returns is this field, read in the method's code (a constant default aside).")
    if p["by"]["stores"] - effect:
        parts.append(f"Lua {lua(p['by']['stores'] - effect)}: its method {', '.join(sorted(p['stores']))} stores its "
                     f"argument in this field.")
    if p["by"]["writes"] - effect:
        parts.append(f"Lua {lua(p['by']['writes'] - effect)}: its method {', '.join(sorted(p['writes']))} writes this "
                     f"field and no other of its object, a value made from its argument.")
    for how, text in (("returns", "returns this field"), ("stores", "stores its argument in this field"),
                      ("writes", "writes this field and no other of its object, a value made from its argument")):
        mine: Dict[Tuple[str, int], Set[str]] = defaultdict(set)
        for name, slot, fn, h in p["slots"]:
            if h == how:
                mine[(name, slot)].add(fn)
        for (name, slot), fns in sorted(mine.items()):
            parts.append(f"Lua {name}: calls slot 0x{slot:X} and does nothing else; its implementation"
                         f"{'s' * (len(fns) > 1)} {', '.join(sorted(fns))} {text if len(fns) == 1 else 'each ' + text}.")
    for prop, typ, reader in sorted(p["props"]):
        what = ("what a lookup by name returns for the string" if typ == "record" else f"the {typ}")
        parts.append(f"Property {prop}: its class's reader {reader} stores here {what} its object's property "
                     f"record holds for it, Get(record, Hash(\"{prop}\"), default).")
    for member, fn in sorted(p["texts"]):
        parts.append(f"The game's own name: {fn} prints a message quoting `{member} == false` only where this byte is zero.")
    return " ".join(parts)


def accessor_members(classes: Dict[str, Dict], bindings: List[Dict], has_vptr: Dict[str, bool],
                     functions: Optional[List[Dict]] = None, properties: Optional[List[Dict]] = None,
                     rows: Optional[List[Dict]] = None,
                     slot_accessors: Optional[List[Dict]] = None,
                     quoted: Optional[List[Dict]] = None) -> Tuple[Dict, List[str]]:
    """Members named by accessor bindings, as a facts document; and what was refused.

    The rule: a Get/Set/Is method OF AN OBJECT CLASS whose ENTIRE effect on
    self is one field (no virtual call, nothing reached through the field, and
    no call with self but to a leaf method that only reads that field into its
    result or stores the argument there: bindings.leaf_access, roadmap 3.6)
    names that field. A getter takes only self, returns one
    Lua value and only reads; a setter takes self and one value, returns
    nothing and writes. GetRevengeCameraEnabled
    reads only +0x24FE and SetRevengeCameraEnabled writes only it:
    m_bRevengeCameraEnabled. Two names for one offset, or one name for two
    offsets, names neither. (Engine:IsObjectOfType(obj, type) reads one field
    of its argument and is no accessor: Engine is not an object class.)
    `rows`: arguments.json's bindings, where each handler's arguments and results go;
    `slot_accessors`: what the implementations of virtual accessors read and store (slotaccess);
    `quoted`: the members the exe's messages quote (diagnostics).
    """
    proposals: Dict[Tuple[str, int], Dict] = {}
    refused: List[str] = []
    row_of = {f"{r['class']}:{r['member']}": r for r in rows or []}
    family = _constant_families(classes, bindings, has_vptr, proposals, refused)
    for b in bindings:
        s = b.get("self_class")
        if not s or b["class"] not in classes or f"{b['class']}:{b['member']}" in family:
            continue
        if b["vslots"] or b["paths"] or len(b["fields"]) != 1:
            continue
        leaf = b.get("leaf") or {}
        if any(leaf.get(c, "")[2:] != next(iter(b["fields"])) for c in b["calls"]):
            continue                                    # a call that may do more than touch the field
        acc = _accessor(b["member"])
        if not acc:
            continue
        base, kind = acc
        (off_hex, kinds), = b["fields"].items()
        off = int(off_hex, 16)
        rws = {k.split(":", 1)[0] for k in kinds if ":" in k}
        want = (1, 1) if kind == "get" else (2, 0)          # (Lua arguments, Lua results)
        want_rw = {"r"} if kind == "get" else {"w"}
        if (b["lua_args"], b["lua_results"]) != want:
            refused.append(f"{b['class']}:{b['member']}: {b['lua_args']} argument(s) and "
                           f"{b['lua_results']} result(s); a {kind}ter has {want[0]} and {want[1]}")
            continue
        if not (rws & want_rw) or (kind == "get" and "w" in rws):
            refused.append(f"{b['class']}:{b['member']} +{off_hex}: {sorted(rws)} is not a {kind}ter's access")
            continue
        typ = _member_type(base, set(kinds))
        owner = owner_of_field(classes, s, off, has_vptr)
        if typ is None or owner is None:
            refused.append(f"{b['class']}:{b['member']} +{off_hex}: access kinds {sorted(kinds)} name no single type")
            continue
        name = f"m_{typ[1]}{base}"
        key = (owner, off)
        p = proposals.setdefault(key, _proposal())
        p["names"].add(name)
        p["types"].add(typ[0])
        p["proof"].add(f"lua:{b['class']}.{b['member']}")
        p["by"]["effect"].add(f"lua:{b['class']}.{b['member']}")
        p["leaf"].update(b["calls"])
        if not b["calls"] and _takes_whole(row_of.get(f"{b['class']}:{b['member']}"), off_hex, kind):
            p["whole"].add(name)
    _vector_setters(classes, bindings, has_vptr, row_of, proposals)

    # roadmap 3.6: a getter whose method's returned value is one field of self (retpaths, the
    # `path` arguments.json gives a named function) names that field, whatever else it touches
    by_binding = {f"{b['class']}:{b['member']}": b for b in bindings}
    for f in functions or []:
        path = f.get("path")
        acc = _accessor(f["method"])
        if not path or len(path["offsets"]) != 1 or not acc or acc[1] != "get":
            continue
        base, _kind = acc
        off = int(path["offsets"][0], 16)
        width = _WIDTHS.get(path["kind"], path["kind"])
        if path["truth"] and width != "i8":
            # whether a wider field is nonzero is not its value (AIStimulusEmitterPersistent::GetEnabled
            # returns [this + 0x140] != 0, a pointer tested for null): it names no flag, as the leaf rule
            refused.append(f"{f['name']} +{off:#x}: its method returns whether a {path['kind']} field is "
                           f"nonzero, which is no flag byte")
            continue
        kinds = {f"r:{width}"} | ({"ptr"} if (f.get("ret") or "").endswith("*") and width == "i64" else set())
        for ev in f["evidence"]:
            b = by_binding.get(ev)
            if not b or not b.get("self_class") or b["class"] not in classes:
                continue
            if (b["lua_args"], b["lua_results"]) != (1, 1):
                refused.append(f"{b['class']}:{b['member']}: {b['lua_args']} argument(s) and "
                               f"{b['lua_results']} result(s); a getter has 1 and 1")
                continue
            typ = _member_type(base, kinds)
            owner = owner_of_field(classes, b["self_class"], off, has_vptr)
            if typ is None or owner is None:
                refused.append(f"{b['class']}:{b['member']} +{off:#x}: its method's returned {path['kind']} names "
                               f"no single type")
                continue
            p = proposals.setdefault((owner, off), _proposal())
            p["names"].add(f"m_{typ[1]}{base}")
            p["types"].add(typ[0])
            p["proof"].add(f"lua:{b['class']}.{b['member']}")
            p["by"]["returns"].add(f"lua:{b['class']}.{b['member']}")
            p["returns"].add(f["function"])

    # roadmap 3.6: a setter whose method stores its Lua argument in one field of self, and nowhere
    # else it can be followed to (storepaths, the `stored` arguments.json gives a named function),
    # names that field, typed by how the method stores it, as the binding rule types a write. Where
    # none is stored so, a method whose only write to its object is one field, of a value made from
    # its Lua argument (writepaths, `written`: AINodeAttract::SetMovementSpeed's enum), names that
    # one. It never takes a field's name from the other rules: where they name it, it adds its
    # proof to the same name or nothing (IsEnabled and SetEnabled: m_bIsEnabled stays)
    setters: Dict[Tuple[str, int], Dict] = {}
    for f in functions or []:
        # the one field of this it stores its argument in (others may lie in the objects its
        # members point to: pointees.py names those)
        kept = next((p for p in (f.get("stored") or {}).get("2") or [] if len(p["offsets"]) == 1), None)
        how = "stores"
        if kept is None:
            kept, how = (f.get("written") or {}).get("2"), "writes"
        acc = _accessor(f["method"])
        if not kept or not acc or acc[1] != "set":
            continue
        base, _kind = acc
        off = int(kept["offsets"][0], 16)
        typ = _member_type(base, {f"w:{_WIDTHS.get(kept['kind'], kept['kind'])}"})
        for ev in f["evidence"]:
            b = by_binding.get(ev)
            if not b or not b.get("self_class") or b["class"] not in classes:
                continue
            if (b["lua_args"], b["lua_results"]) != (2, 0):
                refused.append(f"{b['class']}:{b['member']}: {b['lua_args']} argument(s) and "
                               f"{b['lua_results']} result(s); a setter has 2 and 0")
                continue
            owner = owner_of_field(classes, b["self_class"], off, has_vptr)
            if typ is None or owner is None:
                refused.append(f"{b['class']}:{b['member']} +{off:#x}: its method's {kept['kind']} store names "
                               f"no single type")
                continue
            p = setters.setdefault((owner, off), _proposal())
            p["names"].add(f"m_{typ[1]}{base}")
            p["types"].add(typ[0])
            p["proof"].add(f"lua:{b['class']}.{b['member']}")
            p["by"][how].add(f"lua:{b['class']}.{b['member']}")
            p[how].add(f["function"])
    _flow_setters(classes, bindings, has_vptr, row_of, setters)
    taken = {(owner, _subject(n)) for (owner, _off), p in proposals.items() for n in p["names"]}
    for key, sp in sorted(setters.items()):
        have = proposals.get(key)
        if have is None and {(key[0], _subject(n)) for n in sp["names"]} & taken:
            refused.append(f"{key[0]}+0x{key[1]:X}: its setters' methods name it {sorted(sp['names'])}, a name the "
                           f"other rules give another field, which keeps it")
        elif have is None:
            proposals[key] = sp
        elif have["types"] == sp["types"] and _one_name(have["names"]) is not None and \
                _one_name(have["names"] | sp["names"]) == _one_name(have["names"]):
            have["names"] |= sp["names"]                # one subject: the other rules' name stays
            have["proof"] |= sp["proof"]
            have["flow"] |= sp["flow"]
            for how in ("stores", "writes"):
                have["by"][how] |= sp["by"][how]
                have[how] |= sp[how]
        else:
            refused.append(f"{key[0]}+0x{key[1]:X}: its setters' methods name it {sorted(sp['names'])}; "
                           f"{sorted(have['names'])}, from the other rules, stays")
    _property_members(classes, proposals, properties or [], refused)
    _slot_accessors(classes, has_vptr, proposals, slot_accessors or [], refused)
    _quoted_members(classes, proposals, quoted or [], refused)

    by_name: Dict[Tuple[str, str], List[int]] = defaultdict(list)
    for (owner, off), p in proposals.items():
        if _field_name(p) is not None:
            by_name[(owner, _subject(_field_name(p)))].append(off)

    doc: Dict[str, Dict] = {"classes": {}}
    for (owner, off), p in sorted(proposals.items()):
        name = _field_name(p)
        if name is None or len(p["types"]) != 1:
            refused.append(f"{owner}+0x{off:X}: {sorted(p['names'])} / {sorted(p['types'])} disagree")
            continue
        if len(by_name[(owner, _subject(name))]) != 1:
            refused.append(f"{owner}.{name}: names {len(by_name[(owner, _subject(name))])} offsets")
            continue
        proof = sorted(p["proof"])
        doc["classes"].setdefault(owner, {"members": []})["members"].append({
            "offset": f"0x{off:X}", "name": name, "type": next(iter(p["types"])),
            "status": "MEASURED", "proof": proof,
            "evidence": _evidence(p),
        })
    return doc, refused


def _constant_families(classes: Dict[str, Dict], bindings: List[Dict], has_vptr: Dict[str, bool],
                       proposals: Dict[Tuple[str, int], Dict], refused: List[str]) -> Set[str]:
    """Setters without an argument, each storing its own constant in one field as its whole effect on
    self, name the field by the whole words they all begin with: AISpawnVolume's SetLayoutColumns stores 1
    at +0x180 and SetLayoutRows 0, so it is m_nLayout. Two or more, constants all different, the stem
    shorter than every name. Two fields of one stem (SetDirectionRightLeft's and SetDirectionBackFront's)
    are refused with every other name of two fields. Returns the setters that name one."""
    named: Set[str] = set()
    families: Dict[Tuple[str, int, str], Dict[str, int]] = defaultdict(dict)
    for b in bindings:
        s = b.get("self_class")
        if not s or b["class"] not in classes or (b["lua_args"], b["lua_results"]) != (1, 0) \
                or b["calls"] or b["vslots"] or b["paths"] or len(b["fields"]) != 1 \
                or not re.match(r"Set[A-Z]", b["member"]):
            continue
        (off_hex, kinds), = b["fields"].items()
        stored = (b.get("constants") or {}).get(off_hex) or []
        owner = owner_of_field(classes, s, int(off_hex, 16), has_vptr)
        if owner is not None and len(kinds) == 1 and kinds[0].startswith("w:") and len(stored) == 1:
            families[(owner, int(off_hex, 16), kinds[0])][f"{b['class']}:{b['member']}"] = stored[0]
    for (owner, off, kind), family in sorted(families.items()):
        names = [_words(k.split(":")[1][3:]) for k in family]
        stem: List[str] = []
        for group in zip(*names):
            if len(set(group)) != 1:
                break
            stem.append(group[0])
        if not stem or any(len(w) == len(stem) for w in names):
            continue                                     # one setter alone shares its whole name with itself
        if len(set(family.values())) != len(family):
            refused.append(f"{owner}+0x{off:X}: {sorted(family)} store one constant, so no value of it is theirs")
            continue
        typ = _member_type("".join(stem), {kind})
        if typ is None:
            continue
        p = proposals.setdefault((owner, off), _proposal())
        p["names"].add(f"m_{typ[1]}{''.join(stem)}")
        p["types"].add(typ[0])
        p["proof"] |= {f"lua:{k.replace(':', '.')}" for k in family}
        p["family"].update(family)
        named |= set(family)
    return named


def _vector_setters(classes: Dict[str, Dict], bindings: List[Dict], has_vptr: Dict[str, bool],
                    rows: Dict[str, Dict], proposals: Dict[Tuple[str, int], Dict]) -> None:
    """A setter whose whole effect on self is storing its three float arguments, whole and in order, at
    three consecutive floats names an LTVector there (KeyFramer::SetTargetOffset, +0x294)."""
    for b in bindings:
        s, acc = b.get("self_class"), _accessor(b["member"])
        if not s or b["class"] not in classes or not acc or acc[1] != "set" or b["calls"] or b["vslots"] \
                or b["paths"] or (b["lua_args"], b["lua_results"]) != (4, 0) or len(b["fields"]) != 3:
            continue
        at: Dict[int, int] = {}
        for f in (rows.get(f"{b['class']}:{b['member']}") or {}).get("flows") or []:
            off = _whole_store(f)
            if off is None or f["params"][0]["c_type"] != "float" or f["params"][0]["arg"] in at:
                at = {}
                break
            at[f["params"][0]["arg"]] = off
        if sorted(at) != [2, 3, 4] or (at[3], at[4]) != (at[2] + 4, at[2] + 8) \
                or any(kinds != ["w:f32"] for kinds in b["fields"].values()):
            continue
        owner = owner_of_field(classes, s, at[2], has_vptr)
        if owner is None or owner_of_field(classes, s, at[4], has_vptr) != owner:
            continue
        p = proposals.setdefault((owner, at[2]), _proposal())
        p["names"].add(f"m_v{acc[0]}")
        p["types"].add("LTVector")
        p["proof"].add(f"lua:{b['class']}.{b['member']}")
        p["vector"].add(f"lua:{b['class']}.{b['member']}")


def _whole_store(flow: Dict) -> Optional[int]:
    """The field of self one argument is stored in unchanged by a flow of arguments.json; None for any
    other flow."""
    t, ps = flow["target"], flow["params"]
    if t.get("kind") != "field" or t.get("owner") != "self" or len(ps) != 1 or ps[0]["conv"] or ps[0]["through"]:
        return None
    return int(t["offset"], 16)


def _flow_setters(classes: Dict[str, Dict], bindings: List[Dict], has_vptr: Dict[str, bool],
                  rows: Dict[str, Dict], setters: Dict[Tuple[str, int], Dict]) -> None:
    """A setter whose handler stores its argument whole in one field of self and only constants in others,
    reading none and calling nothing on self, names that field (AISpawnerAmbientBase::SetPredicate stores
    it at +0x168 and clears two flags). It joins the methods' setters: it never renames."""
    for b in bindings:
        s, acc = b.get("self_class"), _accessor(b["member"])
        if not s or b["class"] not in classes or not acc or acc[1] != "set" or b["calls"] or b["vslots"] \
                or b["paths"] or (b["lua_args"], b["lua_results"]) != (2, 0) or len(b["fields"]) < 2:
            continue
        flows = (rows.get(f"{b['class']}:{b['member']}") or {}).get("flows") or []
        off = _whole_store(flows[0]) if len(flows) == 1 else None
        if off is None or flows[0]["params"][0]["arg"] != 2:
            continue
        mine = b["fields"].get(f"{off:#x}") or []
        others = {k: v for k, v in b["fields"].items() if k != f"{off:#x}"}
        if any(not k.startswith("w:") for kinds in b["fields"].values() for k in kinds) \
                or any(k not in (b.get("constants") or {}) for k in others):
            continue
        typ, owner = _member_type(acc[0], set(mine)), owner_of_field(classes, s, off, has_vptr)
        if typ is None or owner is None:
            continue
        p = setters.setdefault((owner, off), _proposal())
        p["names"].add(f"m_{typ[1]}{acc[0]}")
        p["types"].add(typ[0])
        p["proof"].add(f"lua:{b['class']}.{b['member']}")
        p["flow"].add(f"lua:{b['class']}.{b['member']}")


def _property_members(classes: Dict[str, Dict], proposals: Dict[Tuple[str, int], Dict], rows: List[Dict],
                      refused: List[str]) -> None:
    """Roadmap 3.6: a field its class's reader fills with a property of the object's record
    (sdkgen/propnames.py, `properties` in arguments.json) is named by the property, m_ + its type's
    prefix + the property verbatim, proof `prop:Class.Property`. It never renames a field the other
    rules name: one of the same C type gets the property's proof (StartEnabled fills LookAtTrigger's
    m_bEnabled), another keeps its name alone; nor takes a subject a field of the class's line has at
    another offset (each of the AINode classes has a Radius of its own). Changes `proposals`."""
    props: Dict[Tuple[str, int], Dict] = {}
    for r in rows:
        key = (r["class"], int(r["offset"], 16))
        if r["class"] not in classes:
            continue
        proof = f"prop:{r['class']}.{r['property']}"
        have = proposals.get(key)
        if have is not None:
            if have["types"] == {r["ctype"]}:
                have["proof"].add(proof)
                have["by"]["props"].add(proof)
                have["props"].add((r["property"], r["type"], r["reader"]))
            else:
                refused.append(f"{key[0]}+0x{key[1]:X}: its reader fills it with the {r['type']} property "
                               f"{r['property']} ({r['ctype']}); {sorted(have['names'])} "
                               f"({', '.join(sorted(have['types']))}), from the other rules, stays")
            continue
        p = props.setdefault(key, _proposal())
        p["names"].add(member_name(r))
        p["types"].add(r["ctype"])
        p["proof"].add(proof)
        p["by"]["props"].add(proof)
        p["props"].add((r["property"], r["type"], r["reader"]))
    subjects: Dict[str, Dict[str, Set[int]]] = defaultdict(lambda: defaultdict(set))
    for (c, off), p in list(proposals.items()) + list(props.items()):
        for n in p["names"]:
            subjects[c][_subject(n)].add(off)
    for (c, off), p in sorted(props.items()):
        subject = _subject(next(iter(p["names"])))
        line = [c] + _ancestors(classes, c) + _descendants(classes, c)
        clash = sorted((x, o) for x in line for o in subjects[x].get(subject, ()) if (x, o) != (c, off))
        if len(p["names"]) != 1 or clash:
            refused.append(f"{c}+0x{off:X}: its reader fills it with the property {sorted(p['names'])}, a name "
                           + (", ".join(f"{x}+0x{o:X}" for x, o in clash) or "several properties give")
                           + (" has" if clash else ""))
            continue
        proposals[(c, off)] = p


def _quoted_members(classes: Dict[str, Dict], proposals: Dict[Tuple[str, int], Dict], rows: List[Dict],
                    refused: List[str]) -> None:
    """Roadmap 3.12: a byte whose condition a message of the game's prints (`m_bName == false`,
    sdkgen/diagnostics.py, `diagnostics` in arguments.json) has the name the text quotes, the source's
    own: a bool (uint8, as every bool member is declared), proof `text:Class.Member`. It replaces the
    name a property gave (the data calls AISpawnerAmbientGangMember's +0x200
    CanSpawnWithoutGangLeaderTrait, the source m_bCanSpawnWithoutTrait), or the prefix a Lua accessor's
    name got (m_nReady, m_bReady), never another name an accessor gives, and names nothing where another
    field of the class's line has its subject.
    Changes `proposals`."""
    for r in rows:
        key, name = (r["class"], int(r["offset"], 16)), r["member"]
        have = proposals.get(key)
        if have is not None and (have["types"] != {"uint8"} or (
                have["proof"] != have["by"]["props"] and {_subject(n) for n in have["names"]} != {_subject(name)})):
            refused.append(f"{key[0]}+0x{key[1]:X}: a message quotes it as {name}; {sorted(have['names'])} "
                           f"({', '.join(sorted(have['types']))}), from the other rules, stays")
            continue
        line = {key[0], *_ancestors(classes, key[0]), *_descendants(classes, key[0])}
        clash = sorted((c, o) for (c, o), p in proposals.items() if c in line and (c, o) != key
                       and any(_subject(n) == _subject(name) for n in p["names"]))
        if clash:
            refused.append(f"{key[0]}+0x{key[1]:X}: a message quotes it as {name}, a name "
                           f"{', '.join(f'{c}+0x{o:X}' for c, o in clash)} has")
            continue
        p = proposals.setdefault(key, _proposal())
        p["names"] = {name}
        p["types"].add("uint8")
        p["proof"].add(f"text:{r['class']}.{name}")
        p["texts"].add((name, r["function"]))


def _slot_accessors(classes: Dict[str, Dict], has_vptr: Dict[str, bool], proposals: Dict[Tuple[str, int], Dict],
                    accessors: List[Dict], refused: List[str]) -> None:
    """Roadmap 3.6: an accessor that only calls a slot names the field that slot's implementations
    return, or store its argument in (sdkgen/slotaccess.py, `slot_accessors` in arguments.json), in
    each class's own bytes: GameBase:GetVisible's slot returns the byte at GameBase's +0xE9. The last
    of the rules: it adds its proof to a field another rule names alike and names only fields none
    names. Three more guards: a field two subjects' setters are known to put their values in is no
    one's (LightBase's SetHidden and SetVisible both store theirs at +0x121); a value written that is
    only made from a bool may be its opposite (FactionMemberProp's SetHidden writes `h == 0` at
    +0x428) and names nothing; and a subject is named once per inheritance line, at the class nearest
    the root, as slots are (CCharacter keeps a visible byte of its own at +0x2C13, which a second
    m_bVisible would hide GameBase's behind). Changes `proposals`."""
    found: Dict[Tuple[str, int], Dict] = {}
    put: Dict[Tuple[str, int], Set[str]] = defaultdict(set)      # field -> the subjects whose setters put a value there

    def field(base: str, kind: str, place: Dict, held: List[str], ptr: bool):
        """((owner, offset), (type, prefix)) of a place in the object of each class that holds the
        implementation, or None where they do not agree on whose it is."""
        off, width = int(place["offsets"][0], 16), _WIDTHS.get(place["kind"], place["kind"])
        typ = _member_type(base, {f"{kind}:{width}"} | ({"ptr"} if ptr and width == "i64" else set()))
        owners = {owner_of_field(classes, c, off, has_vptr) for c in held if c in classes}
        if typ is None or len(owners) != 1 or None in owners:
            return None
        return (owners.pop(), off), typ

    for a in accessors:
        cls, member = a["binding"].split(":")
        acc = _accessor(member)
        if not acc or acc[1] != a["kind"] or cls not in classes:
            continue
        for i in a["implementations"]:
            for place in i.get("into") or []:
                got = field(acc[0], "w", place, i["classes"], False)
                if got is not None:
                    put[got[0]].add(_subject(f"m_{got[1][1]}{acc[0]}"))
            if a["kind"] == "get":
                place, how = i.get("path"), "returns"
                if place is not None and place["truth"] and _WIDTHS.get(place["kind"], place["kind"]) != "i8":
                    place = None                         # whether a wider field is nonzero is no flag byte
            else:
                place, how = next((p for p in i.get("stored") or [] if len(p["offsets"]) == 1), None), "stores"
                if place is None and a["c_type"] != "bool":
                    place, how = i.get("written"), "writes"
            if place is None or len(place["offsets"]) != 1:
                continue
            got = field(acc[0], "r" if how == "returns" else "w", place, i["classes"],
                        how == "returns" and (a["c_type"] or "").endswith("*"))
            if got is None:
                continue
            p = found.setdefault(got[0], _proposal())
            p["names"].add(f"m_{got[1][1]}{acc[0]}")
            p["types"].add(got[1][0])
            p["proof"].add(f"lua:{cls}.{member}")
            p["slots"].add((a["binding"], a["slot"], i["function"], how))

    subjects: Dict[str, Dict[str, Set[int]]] = defaultdict(lambda: defaultdict(set))
    for (c, off), p in proposals.items():
        for n in p["names"]:
            subjects[c][_subject(n)].add(off)
    for (c, off), p in sorted(found.items(), key=lambda kv: (len(_ancestors(classes, kv[0][0])), kv[0])):
        said = f"{c}+0x{off:X}: the implementations of {', '.join(sorted({s[0] for s in p['slots']}))} name it " \
               f"{sorted(p['names'])}"
        have = proposals.get((c, off))
        mine = {_subject(n) for n in p["names"]}
        if len(mine | put[(c, off)]) != 1 or len(p["types"]) != 1:
            others = sorted(put[(c, off)] - mine)
            refused.append(said + (f", and those of another setter put a value there ({', '.join(others)})" if others
                                   else ", which disagree"))
            continue
        if have is not None:
            if have["types"] == p["types"] and {_subject(n) for n in have["names"]} == mine:
                have["proof"] |= p["proof"]
                have["slots"] |= p["slots"]
            else:
                refused.append(said + f"; {sorted(have['names'])}, from the other rules, stays")
            continue
        subject, = mine
        line = [c] + _ancestors(classes, c) + _descendants(classes, c)
        clash = sorted((x, o) for x in line for o in subjects[x].get(subject, ()))
        if clash:
            refused.append(said + ", a name " + ", ".join(f"{x}+0x{o:X}" for x, o in clash) + " has on its line")
            continue
        subjects[c][subject].add(off)
        proposals[(c, off)] = p


def table_members(classes: Dict[str, Dict], rows: List[Dict],
                  has_vptr: Dict[str, bool]) -> Tuple[Dict, List[str]]:
    """Members from the tables a class's methods store at this + offset (roadmap 3.1, from
    arguments.json's `members.built_in_place`), as a facts document; and what was refused.

    Each place holds a table pointer: the first qword of an object built in place there (a census
    table: that object's class), or the class's own second table (one no code stores at [x + 0]:
    the part of a second base). It is declared on the class that owns those bytes (a base's part
    is stored by its descendants' methods too) as `m_pTable<offset>`, MEASURED: the code stores it.
    """
    places: Dict[Tuple[str, int], Dict] = {}
    refused: List[str] = []
    for r in rows:
        off = int(r["offset"], 16)
        if r["class"] not in classes:
            refused.append(f"{r['class']}+{r['offset']}: no such class")
            continue
        owner = owner_of_field(classes, r["class"], off, has_vptr)
        if owner is None:
            refused.append(f"{r['class']}+{r['offset']}: no class on its line owns the offset")
            continue
        e = places.setdefault((owner, off), {"tables": {}, "by": set()})
        for t in r["tables"]:
            e["tables"][t["table"]] = t
        e["by"].add(r["class"])
    doc: Dict[str, Dict] = {"classes": {}}
    for (owner, off), e in sorted(places.items()):
        tabs = sorted(e["tables"].values(), key=lambda t: int(t["table"], 16))
        second = all(t["kind"] == "second" for t in tabs)
        what = ", ".join(f"{t['table']} ({t.get('class') or t.get('rtti') or t['kind']}, {t['slots']} "
                         f"slot{'' if t['slots'] == 1 else 's'})" for t in tabs)
        by = sorted(e["by"])
        doc["classes"].setdefault(owner, {"members": []})["members"].append({
            "offset": f"0x{off:X}", "name": f"m_pTable{off:04X}", "type": "ptr", "status": "MEASURED",
            "note": "the class's second table (a second base's part)" if second else
                    "the table of an object built in place here",
            "evidence": f"The methods of {', '.join(by[:3])}{f' and {len(by) - 3} more' if len(by) > 3 else ''} "
                        f"store {what} here."})
    return doc, refused


def field_evidence(classes: Dict[str, Dict], bindings: List[Dict],
                   has_vptr: Dict[str, bool]) -> Dict[str, Dict[int, Dict]]:
    """owner class -> offset -> {kinds, bindings}."""
    out: Dict[str, Dict[int, Dict]] = defaultdict(dict)
    for b in bindings:
        s = b.get("self_class")
        if not s:
            continue
        for off_hex, kinds in b["fields"].items():
            off = int(off_hex, 16)
            owner = owner_of_field(classes, s, off, has_vptr)
            if owner is None:
                continue
            e = out[owner].setdefault(off, {"kinds": set(), "bindings": set()})
            e["kinds"] |= set(kinds)
            e["bindings"].add(f"{b['class']}:{b['member']}")
    return out
