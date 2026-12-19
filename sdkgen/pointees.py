# SPDX-License-Identifier: MIT
"""What a member points to (roadmap 3.4): the fields of the object a member pointer holds that Lua
methods reach through it, named by the accessor rules (roadmap 3.6) and declared in a VIEW.

A view is a struct nested in the member's class with those fields at their offsets and nothing
else: the object's class is not declared yet, so the view has no size, and it cannot be made or
copied (its constructors are deleted); it is only used through the member. It is named after the
member (`m_pCombat`: `CombatView`).

A field F of the object member M of class C points to is named by
- a GETTER (Get/Is, self alone, one result) of an object class whose whole effect on self is
  reading M and the one field [M + F] (bindings.json: fields {M: a pointer read}, paths
  [[M, F]], no call, no virtual call), every value it pushes but a constant default being that
  field (arguments.json), as it is read or as its truth (`setne`, of a byte only): as wide as it
  is read and of the C type its uses prove (a pointer, a `bool`, a `float`), else an integer of
  that width;
- a SETTER (Set, self and one value, no result) whose whole effect is reading M and storing its
  Lua argument at [M + F] (its one flow): as wide as it is stored and of the C type its fetch gives;
- a getter whose METHOD returns [M + F] (retpaths: the `path` of a function item 1.7 names, two
  offsets): its load's kind, a flag byte's truth, or a pointer the method returns as an object;
- a setter whose METHOD stores its Lua argument at [M + F], at no other field of that object and
  nowhere not followed (storepaths: a path of the function's `stored` for Lua argument 2, which
  holds one per object, a bool's truth counting as the bool): as wide as it stores it, of the C
  type the binding fetches the argument as (a float where the method stores one with movss).
Two names for one field, or one name for two fields of one object, name neither. M is the member
of C (owner_of_field) at that offset: a pointer, or none, in which case it is declared
`m_pUnk<offset>`, the pointer those methods read and reach the fields through.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

from .derive import _WIDTHS, _accessor, _member_type, owner_of_field
from .facts import Member, parse_type

Key = Tuple[str, int]                    # (the member's class, the member's offset)
VALUE_CONVS = ([], ["zext"], ["sext"], ["i2f"])   # a pushed value that is the field itself


def _value_type(base: str, width: int, c_type: Optional[str], truth: bool) -> Optional[Tuple[str, str]]:
    """(facts type, Hungarian prefix) of a field a value `width` bytes wide is read from or stored
    to, of C type `c_type` (its uses', or its fetch's); `truth`: the value is whether the field is
    nonzero, which names a flag byte only."""
    if truth:
        return ("uint8", "b") if width == 1 else None
    if c_type and c_type.endswith("*") and width == 8:
        return "ptr", "p"
    if c_type == "float" and width == 4:
        return "float", "f"
    if c_type == "double" and width == 8:
        return "double", "d"
    if c_type == "bool" and width == 1:
        return "uint8", "b"
    return _member_type(base, {f"r:i{width * 8}"})


def _one_path(b: Dict) -> Optional[Tuple[str, str]]:
    """(M, F) when a binding's whole effect on self is reading the pointer M and one field through
    it, calling nothing; None otherwise."""
    if b["vslots"] or b["calls"] or len(b["paths"]) != 1 or len(b["fields"]) != 1:
        return None
    m, f = b["paths"][0]
    kinds = set(b["fields"].get(m) or ())
    if "r:i64" not in kinds or not kinds <= {"ptr", "r:i64"}:
        return None
    return m, f


def _getter_value(row: Dict, m: str, f: str) -> Tuple[Optional[Tuple[int, Optional[str], bool]], str]:
    """(width, C type, truth) of the field [m + f] a getter row pushes, or None and why."""
    want = {"kind": "path", "owner": "self", "member": m, "offset": f}
    vals = [p.get("value") or {} for res in row.get("results") or [] for p in res.get("pushes") or []]
    real = [v for v in vals if v.get("from") != "constant"]
    if not real or any(v.get("from") != "field" or v.get("field") != want for v in real):
        return None, "it pushes something other than the field"
    convs = {tuple(v.get("conv") or ()) for v in real}
    widths = {v.get("width") for v in real}
    if len(convs) != 1 or len(widths) != 1:
        return None, "its pushes read the field differently"
    conv, width = list(convs.pop()), widths.pop()
    truth = conv == ["setne"]
    if not truth and conv not in VALUE_CONVS:
        return None, f"it pushes the field through {', '.join(conv)}"
    types = {x.get("c_type") for x in row.get("fields") or [] if x.get("field") == want}
    return (width, types.pop() if len(types) == 1 else None, truth), ""


def _setter_value(row: Dict, m: str, f: str) -> Tuple[Optional[Tuple[int, Optional[str], bool]], str]:
    """(width, C type, False) of the Lua argument a setter row stores at [m + f], or None and why."""
    want = {"kind": "path", "owner": "self", "member": m, "offset": f}
    flows = row.get("flows") or []
    if len(flows) != 1 or flows[0].get("target") != want:
        return None, "it does more than store into the field"
    params = flows[0].get("params") or []
    if len(params) != 1 or params[0].get("arg") != 2:
        return None, "what it stores there is not its Lua argument"
    if params[0].get("conv"):
        return None, f"it stores a value made from its argument ({', '.join(params[0]['conv'])})"
    return (params[0].get("width"), params[0].get("c_type"), False), ""


def fields(classes: Dict[str, Dict], bindings: List[Dict], rows: List[Dict],
           functions: Optional[List[Dict]], has_vptr: Dict[str, bool]) -> Tuple[Dict[Key, Dict[int, Dict]], List[str]]:
    """{(class, member offset): {field offset: facts entry}} of the fields Lua accessors name
    through a member (the module's rules), and what was refused."""
    by_row = {f"{r['class']}:{r['member']}": r for r in rows}
    props: Dict[Tuple[str, int, int], Dict] = {}
    refused: List[str] = []

    def propose(b: Dict, m: str, f: str, base: str, typ: Optional[Tuple[str, str]], how: str) -> None:
        name = f"{b['class']}:{b['member']}"
        if int(f, 16) < 0:
            refused.append(f"{name} +{m} -> {f}: before the start of what the member points to")
            return
        owner = owner_of_field(classes, b["self_class"], int(m, 16), has_vptr)
        if typ is None or owner is None:
            refused.append(f"{name} +{m} -> +{f}: {'no single type' if typ is None else 'no class owns the member'}")
            return
        p = props.setdefault((owner, int(m, 16), int(f, 16)), {"names": set(), "types": set(), "proof": set(),
                                                                 "how": set()})
        p["names"].add(f"m_{typ[1]}{base}")
        p["types"].add(typ[0])
        p["proof"].add(f"lua:{b['class']}.{b['member']}")
        p["how"].add(how)

    for b in bindings:
        acc = _accessor(b["member"])
        if not b.get("self_class") or b["class"] not in classes or not acc:
            continue
        mf = _one_path(b)
        if mf is None:
            continue
        m, f = mf
        base, kind = acc
        name = f"{b['class']}:{b['member']}"
        row = by_row.get(name) or {}
        if kind == "get":
            if (b["lua_args"], b["lua_results"]) != (1, 1):
                refused.append(f"{name}: {b['lua_args']} argument(s) and {b['lua_results']} result(s); "
                               f"a getter has 1 and 1")
                continue
            got, why = _getter_value(row, m, f)
        else:
            if (b["lua_args"], b["lua_results"]) != (2, 0):
                refused.append(f"{name}: {b['lua_args']} argument(s) and {b['lua_results']} result(s); "
                               f"a setter has 2 and 0")
                continue
            got, why = _setter_value(row, m, f)
        if got is None:
            refused.append(f"{name} +{m} -> +{f}: {why}")
            continue
        width, c_type, truth = got
        propose(b, m, f, base, _value_type(base, width, c_type, truth) if width else None,
                "get" if kind == "get" else "set")

    by_binding = {f"{b['class']}:{b['member']}": b for b in bindings}
    for fn in functions or []:
        path, acc = fn.get("path"), _accessor(fn["method"])
        if not path or len(path["offsets"]) != 2 or not acc or acc[1] != "get":
            continue
        width = _WIDTHS.get(path["kind"], path["kind"])
        if path["truth"] and width != "i8":
            refused.append(f"{fn['name']} +{path['offsets'][0]} -> +{path['offsets'][1]}: its method returns "
                           f"whether a {path['kind']} field is nonzero, which is no flag byte")
            continue
        kinds = {f"r:{width}"} | ({"ptr"} if (fn.get("ret") or "").endswith("*") and width == "i64" else set())
        for ev in fn["evidence"]:
            b = by_binding.get(ev)
            if not b or not b.get("self_class") or b["class"] not in classes:
                continue
            if (b["lua_args"], b["lua_results"]) != (1, 1):
                refused.append(f"{ev}: {b['lua_args']} argument(s) and {b['lua_results']} result(s); "
                               f"a getter has 1 and 1")
                continue
            propose(b, path["offsets"][0], path["offsets"][1], acc[0], _member_type(acc[0], kinds),
                    f"method {fn['function']}")
    for fn in functions or []:
        acc = _accessor(fn["method"])
        if not acc or acc[1] != "set":
            continue
        # each object a member of this points to that the method stores its argument in, at one field
        for kept in (p for p in (fn.get("stored") or {}).get("2") or [] if len(p["offsets"]) == 2):
            kind = kept["kind"]
            for ev in fn["evidence"]:
                b = by_binding.get(ev)
                if not b or not b.get("self_class") or b["class"] not in classes:
                    continue
                if (b["lua_args"], b["lua_results"]) != (2, 0):
                    why = f"{ev}: {b['lua_args']} argument(s) and {b['lua_results']} result(s); a setter has 2 and 0"
                    if why not in refused:
                        refused.append(why)
                    continue
                fetched = (((by_row.get(ev) or {}).get("args") or {}).get("2") or {}).get("fetch") or {}
                c_type = {"f32": "float", "f64": "double"}.get(kind, fetched.get("c_type"))   # movss: a float
                propose(b, kept["offsets"][0], kept["offsets"][1], acc[0],
                        _value_type(acc[0], int(kind[1:]) // 8, c_type, False), f"stores {fn['function']}")

    out: Dict[Key, Dict[int, Dict]] = defaultdict(dict)
    by_name: Dict[Tuple[str, int, str], Set[int]] = defaultdict(set)
    for (owner, m, f), p in props.items():
        if len(p["names"]) == 1:
            by_name[(owner, m, next(iter(p["names"])))].add(f)
    for (owner, m, f), p in sorted(props.items()):
        where = f"{owner} +0x{m:X} -> +0x{f:X}"
        if len(p["names"]) != 1 or len(p["types"]) != 1:
            refused.append(f"{where}: {sorted(p['names'])} / {sorted(p['types'])} disagree")
            continue
        name = next(iter(p["names"]))
        if len(by_name[(owner, m, name)]) != 1:
            refused.append(f"{where}: {name} names {len(by_name[(owner, m, name)])} fields")
            continue
        proof = sorted(p["proof"])
        lua = ", ".join(x[4:].replace(".", ":") for x in proof)
        methods = sorted(h[7:] for h in p["how"] if h.startswith("method "))
        stores = sorted(h[7:] for h in p["how"] if h.startswith("stores "))
        what = (f"the value its method {', '.join(methods)} returns is this field" if methods and len(p["how"]) == 1
                else f"its method {', '.join(stores)} stores its argument in this field" if stores and len(p["how"]) == 1
                else "it reads this field and nothing else through the member" if p["how"] == {"get"}
                else "it stores its argument here and nothing else through the member" if p["how"] == {"set"}
                else "each reads or stores this field and nothing else through the member, or its method "
                     "returns it or stores its argument there")
        out[(owner, m)][f] = {"offset": f"0x{f:X}", "name": name, "type": next(iter(p["types"])),
                              "status": "MEASURED", "proof": proof, "evidence": f"Lua {lua}: {what}."}
    return dict(out), refused


def touched(classes: Dict[str, Dict], bindings: List[Dict], has_vptr: Dict[str, bool]) -> Dict[Key, Dict[int, Set[str]]]:
    """Every field through a member a binding touches (bindings.json paths): {(class, member
    offset): {field offset: bindings}}, for the views' comments."""
    out: Dict[Key, Dict[int, Set[str]]] = defaultdict(lambda: defaultdict(set))
    for b in bindings:
        s = b.get("self_class")
        if not s:
            continue
        for m, f in b.get("paths") or []:
            owner = owner_of_field(classes, s, int(m, 16), has_vptr)
            if owner is not None and int(f, 16) >= 0:
                out[(owner, int(m, 16))][int(f, 16)].add(f"{b['class']}:{b['member']}")
    return {k: dict(v) for k, v in out.items()}


def view_name(member: str) -> Optional[str]:
    """`m_pCombat` -> `CombatView`; None for a name that is not a pointer's."""
    if not member.startswith("m_p") or len(member) < 4 or not member[3:].isidentifier():
        return None
    return f"{member[3:]}View"


def unnamed_members(found: Dict[Key, Dict[int, Dict]], members: Dict[str, List[Member]]) -> Dict:
    """The facts document declaring each member a view hangs from that no member names yet:
    `m_pUnk<offset>`, the pointer the fields' proofs read and reach them through."""
    doc: Dict[str, Dict] = {"classes": {}}
    for (owner, m), fs in sorted(found.items()):
        if any(x.offset < m + 8 and m < x.end for x in members.get(owner, [])):
            continue                                     # named, or taken by another member
        proof = sorted({p for e in fs.values() for p in e["proof"]})
        lua = ", ".join(x[4:].replace(".", ":") for x in proof)
        doc["classes"].setdefault(owner, {"members": []})["members"].append({
            "offset": f"0x{m:X}", "name": f"m_pUnk{m:04X}", "type": "ptr", "status": "MEASURED",
            "proof": proof,
            "evidence": f"Lua {lua}: a pointer they read and reach the fields of its view through."})
    return doc


def views(found: Dict[Key, Dict[int, Dict]], members: Dict[str, List[Member]],
          seen: Optional[Dict[Key, Dict[int, Set[str]]]] = None) -> Tuple[Dict[str, Dict[int, Dict]], List[str]]:
    """{class: {member offset: {"name", "fields": [Member], "touched": {offset: bindings}}}} for each
    member a pointer whose fields the rules name, and what was refused."""
    seen = seen or {}
    out: Dict[str, Dict[int, Dict]] = defaultdict(dict)
    refused: List[str] = []
    for (owner, m), fs in sorted(found.items()):
        at = [x for x in members.get(owner, []) if x.offset < m + 8 and m < x.end]
        if len(at) != 1 or at[0].offset != m or at[0].type != "ptr" or not at[0].published:
            refused.append(f"{owner} +0x{m:X}: " + ("no member there" if not at else
                                                   f"{at[0].name} is no published pointer there"))
            continue
        name = view_name(at[0].name)
        if name is None:
            refused.append(f"{owner}.{at[0].name}: not named as a pointer (m_p...)")
            continue
        parsed: List[Member] = []
        for f, e in sorted(fs.items()):
            cpp, n, size, align, target = parse_type(e["type"], ())
            if f % align or any(f < x.end for x in parsed):
                refused.append(f"{owner}.{at[0].name} +0x{f:X} {e['name']}: misaligned or overlapping")
                continue
            parsed.append(Member(cls=f"{owner}::{name}", offset=f, name=e["name"], type=e["type"], cpp_type=cpp,
                                 count=n, size=size, align=align, status=e["status"], evidence=e["evidence"],
                                 points_to=target, proof=tuple(e["proof"]), derived=True))
        if parsed:
            out[owner][m] = {"name": name, "member": at[0].name, "fields": parsed,
                             "touched": {k: sorted(v) for k, v in (seen.get((owner, m)) or {}).items()}}
    return dict(out), refused
