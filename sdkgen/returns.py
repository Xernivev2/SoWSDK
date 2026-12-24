# SPDX-License-Identifier: MIT
"""Return flow (roadmap 1.4): what each handler's Lua results are, and what each call's result
becomes, for `data/<build>/arguments.json`.

RESULTS. argflow's walk numbers every push: a push helper's (its value register, its Lua type
and C type from lua_helpers, and for an object push the script class its string names), an
inlined push (the tag stored at the top slot's +0 and the value at +8, then the top raised), or
another callee's, or a value the VM's table access reads (a class's None). The modelled stack at
each `ret` holds the results; where paths push them differently, each is listed. A result's value
is a call's result (the call, rax or xmm0, the narrowest width read and the conversions on the
way), a member, an argument, a constant, a value computed from those, or unknown.

RETURNS. A call's result is followed from rax or xmm0 through moves, conversions (cvtdq2ps
reads a signed int), frame slots, `setcc` after a test of it, and MSVC's branchless null select
(`neg al; sbb r, r; and r, obj`: the object or null). Its width is the narrowest read before any
conversion or setcc (after one, the register holds a new value: `test rax, rax; setne dl` reads a
pointer's eight bytes). Each use is kept: pushed as a result, tested or compared (as
argvalues.compare_use reads a compare: "condition", is it zero; "compared", with another value, a
constant other than 0 or under a mask; either one "signed" or "unsigned" by the branch after it;
"dereferenced", an address read through), computed with, stored, or passed to another call.
`returns` lists every call whose result the handler uses, and `fields` every member it reads and
uses, with the C type those uses prove (`c_type`, null when they prove none):

Each use proves what it can from its own conversions, in the order they are made: a use that
transforms the value before converting it (a bit taken out of a word, arithmetic) proves nothing;
what is done after the conversion (an int32 member scaled to seconds) changes only the converted
value. A member's width is the one it is read from memory at.

- int32 / int64: converted to a float as a signed integer from 4 / 8 bytes; uint8 / uint16 (int8 /
  int16): read 1 / 2 bytes wide with `movzx` (`movsx`), then converted;
- bool: otherwise, one byte used as a truth value: tested at one byte (`test al, al`), or pushed
  as a Lua boolean, and never compared with a value or branched on as a number (`cmp r8b, 0xff`
  reads a uint8; `test al, al; js` an int8). MSVC returns and tests a bool so; a uint8 used only
  as a truth value would read the same, so the type says what the uses are, which is what a caller
  relies on (implreturns.py's reading of the callee tells them apart where it returns only 0 or 1);
- float / double: read from xmm0 four / eight bytes wide (`movss` / `movsd`), or converted from it
  (the first conversion each use makes says which); an integer moved into an xmm register (`movd`)
  and converted as one (`cvtdq2ps`) is an int32;
- BaseClass* (or the push helper's C type): pushed by an object push, whether the handler returns
  that slot or a later pop or guard drops it (the 125 Serialize handlers push the object a name
  names, then keep only their argument). The script class the push names is only a use: the push
  checks the class itself and pushes the class's None on a mismatch;
- const char*: pushed as a string; db::Record*: pushed as a record; void*: pushed as a list, or read through (8 bytes
  used as an address, which an order against another address compares as unsigned: a string's
  assignment written out in place asks whether the text lies in its own buffer);
- int8 .. int64 (uint8 .. uint64): tested or compared at 1 .. 8 bytes and branched on as signed
  (`jl`, `js` ...) or unsigned (`jb`, `ja` ...), or widened with `movsx` (`movzx`) and then
  compared as a number (the branch then reads the promoted int), every such use agreeing.
"""

from __future__ import annotations

import collections
from typing import Dict, List, Optional, Tuple

from .argvalues import CONV, FIELDS, carried, is_ret, target_json, through_json
from .luaforms import RECORD

WIDE = 16                                           # an xmm register read whole: no width proven


def value_json(v) -> Dict:
    """Where a pushed or passed value comes from."""
    if v is None:
        return {"from": "unknown"}
    if v[0] == "arg":
        return {"from": "argument", "arg": v[1], "c_type": v[2], "conv": list(v[3]), "through": through_json(v[5])}
    if is_ret(v) and v[1][0] in FIELDS:
        return {"from": "field", "field": target_json(v[1]), "width": v[4] if v[4] < WIDE else None,
                "conv": list(v[3])}
    if is_ret(v):
        return {"from": "call", "call": target_json(v[1]), "register": v[2],
                "width": v[4] if v[4] < WIDE else None, "conv": list(v[3])}
    if v[0] == "f":                                 # a pointer read from a field of self
        return {"from": "field", "field": target_json(("field", "self", v[1])), "width": 8, "conv": []}
    if v[0] == "af":
        return {"from": "field", "field": target_json(("field", f"arg{v[1]}", v[2])), "width": 8, "conv": []}
    if v[0] == "gp" and v[2]:
        return {"from": "field", "field": target_json(("global", f"{v[1]:#x}") + tuple(v[2][:-1]) + (v[2][-1],)),
                "width": 8, "conv": []}
    if v[0] == "imm":
        return {"from": "constant", "value": v[1]}
    if v[0] == "computed":                          # arithmetic on known values
        return {"from": "computed", "of": sorted((f"argument {x[1]}" if x[0] == "arg" else target_json(x)
                                                   for x in v[1]), key=repr)}
    if v[0] == "rip":
        return {"from": "image", "at": f"{v[1]:#x}"}
    if v[0] == "addr" and isinstance(v[1], int):    # a frame area: where it lies (from rsp at entry)
        return {"from": "addr", "frame": f"{v[1]:#x}"}
    return {"from": v[0]}


def push_json(rec: Dict, names: Dict[int, str]) -> Dict:
    """One push: who pushed it, its Lua type, and its value."""
    tag = rec.get("tag")
    out = {"by": rec.get("by"), "tag": tag,
           "lua_type": rec.get("lua_type") or (names.get(tag) if tag is not None else None),
           "value": value_json(rec.get("value")) if "value" in rec else None}
    for k in ("tags", "c_type", "form", "class", "width", "names"):
        if rec.get(k) is not None:
            out[k] = rec[k]
    if rec.get("table") is not None:                # a field read: the table it read (argslots)
        out["table"] = [push_json(t, names) for t in rec["table"]]
    if rec.get("key") is not None:                  # a field read: the key it was read with
        out["key"] = [push_json(k, names) for k in rec["key"]]
    if rec.get("inlined") is not None:              # read by the VM's code inlined there (a premise)
        out["inlined"] = rec["inlined"]
    return out


def results_json(results: Optional[List[List[Dict]]], names: Dict[int, str]) -> Optional[List[Dict]]:
    if results is None:
        return None
    return [{"position": i + 1, "pushes": sorted((push_json(r, names) for r in recs), key=repr)}
            for i, recs in enumerate(results)]


def _use(how) -> object:
    if isinstance(how, tuple) and how[0] == "passed":
        out = {"passed": target_json(how[1]), "position": how[2]}
        if len(how) > 3 and how[3]:
            out["forwarded"] = True                 # the callee only hands it to a call through a pointer
        return out
    return how


def callee_type(reg: str, width: Optional[int], values: List[Tuple]) -> Optional[str]:
    """What a callee's own returns prove beside its callers' width (implreturns.py): only 0 and 1
    in the bytes its callers read (a setcc, or those constants, each written at least that wide)
    is a truth value, a bool read one byte wide, an int32 read four."""
    if reg != "rax" or width not in (1, 4) or not values or any(r != "rax" for r, _k, _w in values):
        return None
    mask = (1 << (8 * width)) - 1
    for _r, k, w in values:
        if w < width or not (k == "truth" or k.startswith("const:") and int(k.split(":")[1]) & mask in (0, 1)):
            return None
    return "bool" if width == 1 else "int32"


def other_side(entry: Dict, target, reg: str, evidence: List[Tuple], read: Optional[int], extra) -> None:
    """The other side of a direct call's result (roadmap 1.4's limits), into its entry: where the
    handler's uses leave the type open, the uses at the callee's other call sites in the exe
    (`extra.sites(target, reg)`: their evidence, how many sites, and the widest width a site reads
    it at), read as wide as the widest reading site (a type the callers share holds what each
    reads); then what the callee returns (`extra.callee(target)`: every value it returns, or none
    when not known on every path). A bool is a byte used as a truth value: another call site
    reading more of it proves it none, the callee returning only 0 and 1 proves it one, and
    returning another constant in that byte proves it none."""
    if entry["c_type"] not in (None, "bool"):
        return
    more, sites, widest = extra.sites(target, reg)
    width = max((w for w in (entry["width"], widest) if w is not None), default=None)
    if entry["c_type"] is None:
        entry["c_type"] = c_type(reg, evidence + more, width)
        if entry["c_type"] is not None:
            entry["proof"] = f"its uses here and at its {sites} call sites in the exe"
    elif widest is not None and widest > 1:
        entry["c_type"] = None
        entry["not_bool"] = f"its other call sites read {widest} bytes of it"
    values = extra.callee(target) if entry["c_type"] in (None, "bool") else []
    if entry["c_type"] == "bool" and values:
        others = sorted({k for r, k, _w in values if r == reg and k.startswith("const:")
                         and int(k.split(":")[1]) & 0xFF not in (0, 1)})
        if others:
            entry["c_type"] = None
            entry.pop("proof", None)
            entry["not_bool"] = f"the callee returns {', '.join(o.split(':')[1] for o in others)} in that byte"
        elif callee_type(reg, 1, values) == "bool":
            entry["proof"] = (entry.get("proof", "its uses") + ", and the callee returns only 0 and 1")
    elif entry["c_type"] is None and "not_bool" not in entry:
        entry["c_type"] = callee_type(reg, width, values)
        if entry["c_type"] is not None:
            entry["proof"] = "its uses here, and the callee returns only 0 and 1"


def unused_result(target, reg: str, extra) -> Tuple[Optional[str], Optional[str]]:
    """The C type of a direct call's result its caller leaves unused (roadmap 1.7), and its proof:
    other_side's rules with no use of the caller's own. The uses at the callee's other call sites
    in the exe, read as wide as the widest reading site; else, where they read it one or four
    bytes wide, the callee returning only 0 and 1 (a bool, an int32). With no type, why not."""
    entry: Dict = {"c_type": None, "width": None}
    other_side(entry, target, reg, [], None, extra)
    seen, n_sites, wide = extra.sites(target, reg)
    if entry["c_type"] is None:
        if not seen:
            return None, f"none of its {n_sites} call sites in the exe reads it"
        return None, f"its uses at its {n_sites} call sites in the exe prove no type"
    if entry["proof"].startswith("its uses here and at"):
        proof = f"its uses at its {n_sites} call sites in the exe"
        if entry["proof"].endswith("and the callee returns only 0 and 1"):
            proof += ", and it returns only 0 and 1"
    else:
        proof = (f"its {n_sites} call sites in the exe read {wide} byte{'' if wide == 1 else 's'} of it, "
                 "and it returns only 0 and 1")
    return entry["c_type"], proof


def returns_json(results: Optional[List[List[Dict]]], ret_uses: Dict, names: Dict[int, str],
                 fields: bool = False, extra=None, pushed: Optional[List[Dict]] = None) -> List[Dict]:
    """Every call whose result the handler uses (or, with `fields`, every member it reads and
    uses): the register, the narrowest width read, the conversions, the uses, and the C type they
    prove. A push is a use whether the handler returns it or a later pop or guard drops it
    (`pushed`: every push the walk saw). With `extra` (arguments.CallerAndCallee), a direct call's
    other side as well (other_side): the type it proves beside the handler's uses, and where it
    comes from (`proof`)."""
    seen: Dict[Tuple, Dict] = collections.defaultdict(lambda: {"evidence": [], "read": set()})
    kept = [rec for recs in results or [] for rec in recs]
    for rec in kept + [r for r in pushed or [] if r.get("by") != "paths" and r not in kept]:
        v = rec.get("value")
        v = carried(v) or v                             # a call's result that carries one argument
        if not is_ret(v):
            continue
        pj = push_json(rec, names)
        use = {"pushed": pj["lua_type"]}
        if pj.get("class"):
            use["class"] = pj["class"]
        seen[(v[1], v[2])]["evidence"].append((use, v[4], v[3], pj))
    for (target, reg), uses in ret_uses.items():
        e = seen[(target, reg)]
        for how, width, conv in uses:
            if how == "read":                       # a member, read from memory this wide
                e["read"].add(width)
            else:
                e["evidence"].append((_use(how), width, conv, None))
    out = []
    for (target, reg), e in seen.items():
        if (target[0] in FIELDS) != fields:
            continue
        read = max(e["read"]) if e["read"] else None
        widths = [w for _u, w, _c, _p in e["evidence"] if w is not None and w < WIDE]
        uses = []
        for u, *_ in e["evidence"]:
            if u not in uses:
                uses.append(u)
        width = read if read is not None else min(widths) if widths else None
        entry = {("field" if fields else "call"): target_json(target), "register": reg, "width": width,
                 "conv": sorted({c for _u, _w, cv, _p in e["evidence"] for c in cv}),
                 "uses": sorted(uses, key=repr), "c_type": c_type(reg, e["evidence"], read)}
        if not fields and extra is not None and target[0] == "call":
            other_side(entry, target, reg, e["evidence"], read, extra)
        if not fields and extra is not None and entry["c_type"] is None and "not_bool" not in entry:
            handed_on(entry, reg, e["evidence"], extra)
        out.append(entry)
    return sorted(out, key=lambda r: (repr(r.get("call") or r.get("field")), r["register"]))


PARAMS = {"rax": ("rcx", "rdx", "r8", "r9"), "xmm0": ("xmm0", "xmm1", "xmm2", "xmm3")}


def handed_on(entry: Dict, reg: str, evidence: List[Tuple], extra) -> None:
    """A result the handler's uses leave untyped, handed to a direct call as one of its parameters
    (item 3.4): the parameter's type, where the callee's own uses of it prove one
    (`extra.param(f, register)`: callsites.param_uses) and read it as wide as it is handed on; a
    use the callee only hands to a call through a pointer proves nothing."""
    more, names = [], []
    for u, width, conv, _p in evidence:
        if not (isinstance(u, dict) and "passed" in u and u["passed"].get("kind") == "call"
                and not u.get("forwarded") and not conv and 1 <= u["position"] <= 4 and reg in PARAMS):
            continue
        f = int(u["passed"]["function"], 16)
        ev = [x for x in extra.param(f, PARAMS[reg][u["position"] - 1]) if proves(tuple(x[2]))]
        if not ev or any(w is not None and width is not None and w != width for _u, w, _c, _p2 in ev):
            continue
        more += ev
        names.append(f"{f:#x}'s parameter {u['position']}")
    got = c_type(reg, evidence + more) if more else None
    if got is not None:
        entry["c_type"] = got
        names = sorted(set(names))
        entry["proof"] = f"its uses here, and what {' and '.join(names)} {'is' if len(names) == 1 else 'are'} used as"


TYPED = frozenset(CONV.values())                    # a conversion that says what it converts from
KEEPING = frozenset({"zext", "sext", "or null", "chosen by a test"})   # the value, still as it came


def proves(conv: Tuple[str, ...]) -> bool:
    """A use proves something of the value when nothing transforms it before its first conversion
    (or setcc, a test of it): what comes after acts on the converted value."""
    for c in conv:
        if c in TYPED or c.startswith("set"):
            return True
        if c not in KEEPING:
            return False
    return True


def c_type(reg: str, evidence: List[Tuple], read: Optional[int] = None) -> Optional[str]:
    """The C type a call's result (or a member) has, as far as its uses prove it: `evidence` holds
    each use, the width it reads, its conversions in order and, for a push, the push; `read` is a
    member's width in memory (see the module's rules)."""
    proving = [x for x in evidence if proves(tuple(x[2]))]
    if not proving:
        return None
    widths = [w for _u, w, _c, _p in proving if w is not None and w < WIDE]
    width = read if read is not None else min(widths) if widths else None
    conv = {c for _u, _w, cv, _p in proving for c in cv}
    # what each use converts first says what the value was (cvttss2si after cvtss2sd reads a double)
    firsts = {next((c for c in cv if c in TYPED), None) for _u, _w, cv, _p in proving} - {None}
    uses = [u for u, *_ in proving]
    pushes = [p for *_, p in proving if p]
    if reg in ("xmm0", "xmm"):
        if "i2f" in firsts:                         # an integer moved in (movd), then converted
            return f"int{width * 8}" if firsts == {"i2f"} and width in (4, 8) else None
        if {"d2f", "d2i"} & firsts or width == 8:
            return "double"
        if {"f2d", "f2i"} & firsts or width == 4:
            return "float"
        return None
    if "i2f" in conv:
        if width in (4, 8):                         # 4 bytes widened with zeros to be converted as 8: a uint32 (callsites._converted)
            zeros = {"zext" in cv for _u, _w, cv, _p in proving if "i2f" in cv}
            return None if width == 4 and len(zeros) > 1 else f"{'u' * (width == 4 and True in zeros)}int{width * 8}"
        ext = {"zext", "sext"} & conv
        if width in (1, 2) and len(ext) == 1:
            return ("uint" if ext == {"zext"} else "int") + str(width * 8)
        return None
    # what each compare asked (argvalues.compare_use): zero or not, or the value, signed or not; a
    # value widened first (movzx / movsx) and compared as a number has its extension's sign (the
    # branch then reads the promoted int: `movzx eax, byte; cmp eax, ecx; jl` compares a uint8)
    signs = set()
    for u, _w, cv, _p in proving:
        if not (isinstance(u, str) and u.startswith(("condition ", "compared"))):
            continue
        ext = [c for c in cv if c in ("zext", "sext")]
        if ext and u.startswith("compared"):
            signs.add("unsigned" if ext[-1] == "zext" else "signed")
        elif u.endswith((" signed", " unsigned")):
            signs.add(u.rsplit(" ", 1)[1])
    valued = bool(signs) or "compared" in uses
    tested = "condition" in uses or any(c.startswith("set") for c in conv)
    if width == 1 and not valued and (tested or any(p.get("lua_type") == "boolean" for p in pushes)):
        return "bool"
    forms = {p.get("form") for p in pushes}
    if "object" in forms:
        return next(p.get("c_type") for p in pushes if p.get("form") == "object")
    if forms & {"record", "list"}:
        return RECORD if "list" not in forms else "void*"
    if "format" in forms or any(p.get("lua_type") == "string" for p in pushes):
        return "const char*"
    if width == 8 and "dereferenced" in uses:       # read through: an address, ordered as unsigned
        return "void*" if signs <= {"unsigned"} else None
    # widened by its sign (movsx, movsxd), and nowhere with zeros: signed, whatever a range check asks (`cmp eax, 5; ja`)
    first = {next((c for c in cv if c in ("zext", "sext")), None) for _u, _w, cv, _p in proving}
    if width in (1, 2, 4) and "sext" in first and "zext" not in first:
        return f"int{width * 8}"
    if width in (1, 2, 4, 8) and len(signs) == 1:   # compared, then branched on as signed or not
        return ("int" if signs == {"signed"} else "uint") + str(width * 8)
    return None


def control(rows: List[Dict]) -> Dict:
    """How far each handler's results are known: every result slot with its Lua type, and with
    the value it holds, on every path."""
    out = {"handlers": 0, "results": 0, "typed": 0, "dynamic": 0, "valued": 0, "unknown": []}
    for r in rows:
        if not r.get("lua_results"):
            continue
        out["handlers"] += 1
        name = f"{r['class']}:{r['member']}"
        if r["results"] is None:
            out["unknown"].append(name)
            continue
        for res in r["results"]:
            out["results"] += 1
            pushes = res["pushes"]
            if pushes and all(p.get("lua_type") or p.get("by") == "argument" for p in pushes):
                out["typed"] += 1
            elif any(p.get("by") == "table read" for p in pushes):
                out["dynamic"] += 1                     # a Lua value read from a table at run time
            if pushes and all(p.get("value") and p["value"]["from"] != "unknown" or p.get("lua_type") == "nil"
                              for p in pushes):
                out["valued"] += 1                      # nil has no value besides its tag
    return out


def _call_neutral(c: Dict) -> Tuple:
    if c["kind"] == "output":                       # the call, the register given the area, the offset
        return ("output", _call_neutral(c["call"]), c["via"], c["offset"])
    o = c.get("owner")
    owner = (o["of"], o.get("offset"), o.get("arg"), tuple(o.get("path", ()))) if isinstance(o, dict) else o
    return (c["kind"], c.get("slot"), owner, c.get("function") is not None if c["kind"] == "table" else None)


def _value_neutral(v: Optional[Dict]) -> Tuple:
    if not v:
        return ()
    return (v["from"], v.get("arg"), v.get("value"), v.get("register"), v.get("width"),
            tuple(v.get("conv", ())), _call_neutral(v["call"]) if v.get("call") else None,
            _field_neutral(v["field"]) if v.get("field") else None)


def _push_neutral(p: Dict) -> Tuple:
    by = p["by"]
    by = "helper" if isinstance(by, str) and by.startswith("0x") else by   # a helper's address varies
    return (by, p.get("tag"), p.get("lua_type"), p.get("form"), p.get("class"), _value_neutral(p.get("value")))


def neutral(row: Dict) -> Tuple:
    """A binding's results and returns as both builds must read them: no addresses."""
    res = []
    for r in row.get("results") or []:
        res.append(tuple(sorted((_push_neutral(p) for p in r["pushes"]), key=repr)))
    rets = []
    for e in row.get("returns", []) + row.get("fields", []):
        uses = tuple(sorted(repr(_use_neutral(u)) for u in e["uses"]))
        place = _call_neutral(e["call"]) if "call" in e else _field_neutral(e["field"])
        rets.append((place, e["register"], e["width"], tuple(e["conv"]), e["c_type"], uses))
    return (row.get("results") is None, tuple(res), tuple(sorted(rets, key=repr)))


def _field_neutral(f: Dict) -> Tuple:
    """A member's place without a global's address (a global's path stays)."""
    return (f["kind"], f.get("owner"), f.get("member"), f.get("offset"), tuple(f.get("offsets", ())))


def _use_neutral(u) -> object:
    if isinstance(u, dict) and "passed" in u:
        return ("passed", _call_neutral(u["passed"]), u["position"], u.get("forwarded", False))
    return u


def report_lines(c: Dict, rows: List[Dict]) -> List[str]:
    """The report's rows on results and returns."""
    types = collections.Counter(p.get("lua_type") or p.get("by") for r in rows for res in r.get("results") or []
                                for p in res["pushes"])
    rets = collections.Counter(e["c_type"] or "not proven" for r in rows for e in r.get("returns", []))
    fields = collections.Counter(e["c_type"] or "not proven" for r in rows for e in r.get("fields", []))
    return [f"| Handlers with results; results | {c['handlers']}; {c['results']} |",
            f"| Results whose Lua type is known on every path | {c['typed']} of {c['results']} |",
            f"| Results read from a Lua table at run time (their type is the table's) | {c['dynamic']} |",
            f"| Results whose value is known on every path (a call's result, a member, an argument, a "
            f"constant, or computed from them; nil has none) | "
            f"{c['valued']} of {c['results']} |",
            f"| Handlers whose results the walk cannot read (a stack lost) | {len(c['unknown'])} |",
            f"| Pushes by Lua type | {', '.join(f'{k} {v}' for k, v in sorted(types.items(), key=str))} |",
            f"| Calls whose result a handler uses, by the C type the uses prove | "
            f"{', '.join(f'{k} {v}' for k, v in sorted(rets.items()))} |",
            f"| Members whose value a handler uses, by the C type the uses prove | "
            f"{', '.join(f'{k} {v}' for k, v in sorted(fields.items()))} |"]
