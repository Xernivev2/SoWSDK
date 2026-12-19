# SPDX-License-Identifier: MIT
"""Members a class's constructor fills through their address (roadmap 3.4, measured 2026-12-18).

A ClassDef class's constructor (the function its ClassDef record's constructor reaches that
stores the class's own table at the object's start: `constructors`, the end of the vtable reader's
`ctor_path`) hands `this + off` to a function, the filler, whose every write over its own first 8
bytes is a store of zero or of one object (what a builder returned, called on the memory an
allocator returned for a constant size), which writes through no pointer the walk lost and hands
its `this` to no call. The constructor has then stored in the member a new object of that size the
builder built, with the table the builder stores at its start (read as
`globalobj.GlobalObjects.resolve` reads a global's object: the same value, `("ret", builder,
("ret", allocator, ("imm", size)))`, the same table, `GlobalObjects.table_of`).

MEASURED: that store, an event of the class's construction. Nothing after it is read, in the
constructor or elsewhere: any code holding the object can store into the member (CWorldUICollectible's
+0x1D8 takes another holder's object by a move assignment, `0x184FE84` on Steam), so no type or size
is claimed for it: the headers declare such a member a pointer and say what the constructor stores
there.

A fill counts for the class only where the member lies in its own part, at or past its C++ base's
size and inside its own: a constructor storing into its base's part says nothing of the base's
other descendants' objects.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

from capstone import CS_AC_WRITE
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .vtables import _norm, mnemonic


def fill_of(insns: Dict[int, object], values: Callable[[List[int]], Dict[int, Dict]], f: int) -> Optional[Dict]:
    """What f stores at its own this when it fills it with a new object: {"builder", "allocator",
    "size"}, where every write f makes over [this, this + 8) is an 8-byte `mov` there of zero or of
    the object one builder made of one allocation of a constant size, at least once (a string
    store there, or one through an index, is none), f writes through no pointer the walk lost and
    hands its this to no call or tail jump (which could store there); None otherwise.
    `insns` is f's code by address, `values(sites)` the register values before each site
    (globalobj.values_before: a frame address is ("sp", offset))."""
    sites = []
    for a, i in insns.items():
        m = mnemonic(i)
        if m in ("call", "jmp") or any(op.type == X86_OP_MEM and op.access & CS_AC_WRITE for op in i.operands):
            sites.append(a)
    if not sites:
        return None
    vals = values(sorted(sites))
    built = set()
    for a in sorted(sites):
        i = insns[a]
        m = mnemonic(i)
        st = vals.get(a) or {}
        if m in ("call", "jmp"):
            op = i.operands[0] if i.operands else None
            local = m == "jmp" and op is not None and op.type == X86_OP_IMM and op.imm - (i.address - a) in insns
            if not local and any(st.get(r) == ("this", f) for r in ("rcx", "rdx", "r8", "r9")):
                return None                             # a callee handed this could store there
            continue
        for op in i.operands:
            if not (op.type == X86_OP_MEM and op.access & CS_AC_WRITE):
                continue
            base = _norm(i.reg_name(op.mem.base)) if op.mem.base else None
            if base in ("rip", "rsp"):
                continue                                # a global, or the frame
            v = st.get(base) if base else None
            if v is not None and v[0] == "sp":
                continue                                # the frame through a copy of rsp
            if v is None:
                return None                             # through a pointer the walk lost
            if v != ("this", f):
                continue                                # another object
            if op.mem.index or not (op.mem.disp < 8 and op.mem.disp + op.size > 0):
                if op.mem.index:
                    return None                         # indexed through this
                continue                                # past the member, in what holds it
            got = _stored(i, m, op, st)
            if got is None:
                return None                             # over the member, and not a pointer stored whole
            if got != "zero":
                built.add(got)
    if len(built) != 1:
        return None
    builder, allocator, size = built.pop()
    return {"builder": builder, "allocator": allocator, "size": size}


def _stored(i, m: str, op, st: Dict) -> Optional[object]:
    """"zero", or (builder, allocator, size), for an 8-byte `mov` or `and` of [this + 0]: what an
    `and` with zero or a `mov` of zero or of a new object stores; None for any other write."""
    if op.size != 8 or op.mem.disp != 0 or len(i.operands) != 2 or m not in ("mov", "and"):
        return None
    src = i.operands[1]
    if src.type == X86_OP_IMM:
        return "zero" if src.imm == 0 else None
    if m != "mov" or src.type != X86_OP_REG:
        return None
    v = st.get(_norm(i.reg_name(src.reg)))
    if v == ("imm", 0):
        return "zero"
    made = v[2] if v and v[0] == "ret" and len(v) > 2 else None
    if not (made and made[0] == "ret" and len(made) > 2 and made[2] and made[2][0] == "imm"):
        return None                                     # anything else stored there: no fill
    return (v[1], made[1], made[2][1])


def constructors(classes: Dict[str, Dict]) -> Dict[int, str]:
    """{function: class}: each ClassDef class's constructor, the function its ClassDef record's
    constructor reaches that stores the class's own table at the object's start (the end of the
    vtable reader's `ctor_path`, which follows rcx across calls as a constructor keeps it: no
    destructor and no other class's constructor). A function two classes' paths end at is none's."""
    ends: Dict[int, List[str]] = {}
    for n, c in sorted(classes.items()):
        v = c.get("vtable") or {}
        if v.get("status") == "resolved" and v.get("ctor_path"):
            ends.setdefault(int(v["ctor_path"][-1], 16), []).append(n)
    return {f: ns[0] for f, ns in ends.items() if len(ns) == 1}


def own_part(cls: str, off: int, classes: Dict[str, Dict], base_of: Callable[[str], Optional[str]]) -> bool:
    """The 8 bytes at `off` lie in `cls`'s own part of its objects: at or past its C++ base's size
    (none: 0), and inside its own size."""
    base = base_of(cls)
    return (classes[base]["size"] if base else 0) <= off and off + 8 <= classes[cls]["size"]


def base_of_classes(by_name: Dict[str, Dict]) -> Callable[[str], Optional[str]]:
    """A class's C++ base (classes.json's `cpp_base`, where the binary shows one other than the
    ClassDef parent: item 3.9), else its ClassDef parent."""
    def base_of(n: str) -> Optional[str]:
        c = by_name.get(n) or {}
        return (c.get("cpp_base") or {}).get("name") or c.get("parent")
    return base_of


def read_fills(ctors: Dict[int, str], calls: Callable[[int], List[Tuple[int, tuple]]],
               fill: Callable[[int], Optional[Dict]], classes: Dict[str, Dict],
               base_of: Callable[[str], Optional[str]]) -> Tuple[List[Dict], List[str]]:
    """The members ClassDef classes' constructors fill through their address, and what was refused:
    `ctors` {constructor: its class} (constructors), `calls(f)` f's direct calls with the value of
    rcx (methods.Methods.calls, inner objects included), `fill(g)` fill_of for g. One member filled
    with two objects names none."""
    found: Dict[Tuple[str, int], Dict] = {}
    refused: List[str] = []
    for f, cls in sorted(ctors.items()):
        for g, rcx in calls(f):
            if not (rcx and rcx[0] == "inner" and rcx[1] == f and rcx[2] > 0):
                continue
            got = fill(g)
            if got is None:
                continue
            off = rcx[2]
            key = (cls, off)
            if not own_part(cls, off, classes, base_of):
                refused.append(f"{cls} +{off:#x}: {f:#x} fills it outside the class's own part")
                continue
            old = found.get(key)
            if old is None:
                found[key] = {"class": cls, "offset": off, "constructor": f, "filler": g, **got}
            elif old.get("refused"):
                continue
            elif (old["builder"], old["size"]) != (got["builder"], got["size"]):
                refused.append(f"{cls} +{off:#x}: its constructor fills it with two objects")
                found[key] = {"refused": True}
    rows = [r for _k, r in sorted(found.items()) if not r.get("refused")]
    return rows, sorted(set(refused))


def fills_json(rows: List[Dict], table_of: Callable[[int], Optional[Tuple[int, List[int]]]],
               rtti: Callable[[int], Optional[str]]) -> List[Dict]:
    """The rows as arguments.json's members hold them (`filled`): addresses as text, and the table
    each builder stores at the object's start with its slot count (globalobj.table_of; none: an
    object with no table) and its RTTI name where it has one."""
    out = []
    for r in rows:
        got = table_of(r["builder"])
        out.append({"class": r["class"], "offset": f"{r['offset']:#x}", "constructor": f"{r['constructor']:#x}",
                    "filler": f"{r['filler']:#x}", "builder": f"{r['builder']:#x}",
                    "allocator": f"{r['allocator']:#x}", "size": f"{r['size']:#x}",
                    "table": f"{got[0]:#x}" if got else None, "slots": len(got[1]) if got else None,
                    "rtti": rtti(got[0]) if got else None})
    return out


def neutral(rows: List[Dict]) -> List[Tuple]:
    """What the builds must agree on (no addresses): each member, its object's size, and whether
    it has a table, with what RTTI name. Not its slot count: a table's walk stops where code loads
    an address into it, which differs between the builds (arguments.compare_arguments)."""
    return sorted((r["class"], r["offset"], r["size"], r["table"] is not None, r["rtti"] or "") for r in rows)


def members_doc(by_build: Dict[str, List[Dict]], primary: str, declared: Callable[[str, int], bool]) -> Dict:
    """The facts document declaring each filled member no other rule declares (`declared(class,
    offset)`): `m_pUnk<offset>`, a pointer, with what the class's constructor stores there on each
    build (`by_build`, its rows, the primary build's first)."""
    doc: Dict[str, Dict] = {"classes": {}}
    for r in by_build.get(primary, []):
        off = int(r["offset"], 16)
        if declared(r["class"], off):
            continue
        doc["classes"].setdefault(r["class"], {"members": []})["members"].append({
            "offset": f"0x{off:X}", "name": f"m_pUnk{off:04X}", "type": "ptr", "status": "MEASURED",
            "evidence": fill_note(r["class"], on_builds(by_build, primary, r["class"], r["offset"]))})
    return doc


def on_builds(by_build: Dict[str, List[Dict]], primary: str, cls: str, offset: str) -> List[Tuple[str, Dict]]:
    """[(build, row)] of one filled member on each build that reads it, the primary first."""
    return [(b, r) for b in sorted(by_build, key=lambda x: (x != primary, x)) for r in by_build[b]
            if (r["class"], r["offset"]) == (cls, offset)]


def fill_note(cls: str, rows: List[Tuple[str, Dict]]) -> str:
    """What a class's constructor stores in a member, on each build that reads it so (`rows`, the
    primary build's first: its size and table)."""
    size = int(rows[0][1]["size"], 16)
    table = rows[0][1]["table"]
    by = ", ".join(f"{b.split('-')[0].capitalize()} {r['builder']}" for b, r in rows)
    what = f"a new {size:#x}-byte object" + (" with a table" if table else "")
    return (f"{cls}'s constructor stores in it {what} (built by {by}); what is stored there after that is "
            f"not read.")


def annotate(by_build: Dict[str, List[Dict]], primary: str, taken: Callable[[str, int], List]) -> List[str]:
    """For each filled member of the primary build, the members declared over its 8 bytes
    (`taken(class, offset)`, facts.Member): one pointer there that another rule declares says the
    fill in its evidence too; anything else declared over it is refused, with what (no member
    there: the fill is declared by members_doc, which runs first)."""
    refused: List[str] = []
    for r in by_build.get(primary, []):
        off = int(r["offset"], 16)
        at = taken(r["class"], off)
        if len(at) == 1 and at[0].offset == off and at[0].type == "ptr":
            if at[0].source != "fills":
                at[0].evidence += " " + fill_note(r["class"], on_builds(by_build, primary, r["class"], r["offset"]))
        else:
            refused.append(f"{r['class']} +0x{off:X}: its constructor fills it, but "
                           f"{', '.join(x.name for x in at) or 'no pointer'} is declared there")
    return refused


def with_leads(members: Dict[str, List], field_ev: Dict[str, Dict[int, Dict]], users: Callable[[List[str]], str]) -> None:
    """A filled member keeps the Lua methods that reach its offset (derive.field_evidence: the lead
    the header would have shown there before it was declared)."""
    for ms in members.values():
        for m in ms:
            e = (field_ev.get(m.cls) or {}).get(m.offset) if m.source == "fills" else None
            if e:
                m.evidence += f" Lua {users(sorted(e['bindings']))} reach it ({'/'.join(sorted(e['kinds']))})."
