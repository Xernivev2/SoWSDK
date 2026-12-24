# SPDX-License-Identifier: MIT
"""The non-virtual methods Lua reaches (roadmap 1.7): each implementation a handler reaches by a
direct call, named after the method and typed as item 1.5 types the virtual ones.

RULE: a handler with a proven self (its cast's class) whose direct calls on self (argflow's flows
with self in rcx) all go to one function F, which receives every Lua argument the method takes
besides self and those it discards unread, and whose Lua results, if it has any, include F's
result (arguments.json's returns: F's result pushed) or are a frame area whose address F is handed
(a list F fills: `filled`), names F `Class::Member`: the cast's class and the method's name. A
function two names reach, and a name two functions take, stay unnamed and are reported
(`refused`).

SIGNATURE: the parameters are the Lua arguments at the positions the call passes them (rcx is
this), with the C types their fetches give (signatures._param_type). The list is complete by item
1.5's rule: a call follows the standard ABI, so a register or stack slot carries a parameter only
if the call site wrote it since the last call that changes it (argflow's `live`, which a handler,
whose one parameter is the Lua state, starts with every location in); each such location other
than an argument must be one F's own code does not read (af.param_reads), and F's code matters
only then; one it reads is a parameter of the C type F's own code uses it as (1.5's rule for an
implementation: a width that type takes, and 0 or 1 for a bool's constant). The return type is
the C type the handler's use of F's result proves (item 1.4); where nothing uses it, void when F's
own code returns nothing (implreturns), else the type F's other call sites in the exe prove, with
what F returns (returns.unused_result: 1.4's other side). Statuses as signatures.py's: proven;
result (the parameters are proven, the return type is not); unproven, with the reasons.
"""

from __future__ import annotations

import collections
from typing import Callable, Dict, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_REG

from .signatures import UNSIGNED, WIDTHS, _param_type, param_names, prefix
from .vtables import _norm, mnemonic

POSITION = {"rdx": 2, "xmm1": 2, "r8": 3, "xmm2": 3, "r9": 4, "xmm3": 4}   # rcx (and xmm0) is this
STATIC_POSITION = {"rcx": 1, "xmm0": 1, **POSITION}                      # a free function's: no this
LUA_REGS = tuple(POSITION)               # the registers a Lua argument is handed to a method in
MAY_READ = "which its call site may set and the walk does not follow"      # a read that may be a parameter, or what a log call left out
LEAF_BLOCKS = 64                       # blocks a leaf's code is read in at most (the 250 have 1 to 6)


def starts_function(rva: int, function_of: Callable[[int], Optional[tuple]], block: Callable[[int], list],
                    base: int) -> Optional[str]:
    """None when a function starts at rva (item 2.1's check), else why not. A function starts where
    a .pdata row's primary entry begins (`function_of`: the row holding an address, its chained
    parts followed back), or, where no row holds the address, a leaf does: code that calls nothing
    and moves no stack needs no unwind data (a jump into a row's code is a tail jump, not its own)."""
    fo = function_of(rva)
    if fo is not None:
        return None if fo[0] == rva else f"it lies inside the function at {fo[0]:#x}"
    seen, work = set(), [rva]
    while work:
        p = work.pop()
        if p in seen:
            continue
        if len(seen) >= LEAF_BLOCKS:
            return f"no .pdata row holds it, and its code runs past {LEAF_BLOCKS} blocks"
        seen.add(p)
        for insn in block(p) or []:
            m, ops = mnemonic(insn), insn.operands
            at = insn.address - base
            if m == "call":
                return f"no .pdata row holds it, yet it calls ({at:#x})"
            if m in ("push", "pop") or (m in ("sub", "add") and ops and ops[0].type == X86_OP_REG
                                        and _norm(insn.reg_name(ops[0].reg)) == "rsp"):
                return f"no .pdata row holds it, yet it moves the stack ({at:#x})"
            if m.startswith("j"):
                if ops and ops[0].type == X86_OP_IMM and function_of(ops[0].imm - base) is None:
                    work.append(ops[0].imm - base)      # its own code
                if m != "jmp":
                    work.append(at + insn.size)
                break
            if m in ("ret", "int3", "ud2"):
                break
    return None


def proposal(r: Dict, self_class: Optional[str]) -> Tuple[Optional[Dict], Optional[str]]:
    """The function a handler row names, or why it names none (None: not this rule's case)."""
    name = f"{r['class']}:{r['member']}"
    if not self_class:
        return None, None                                # a static function (item 1.7's next rule)
    direct = [f for f in r["flows"] if f["target"]["kind"] == "call" and f.get("rcx") == "self"]
    fns = {f["target"]["function"] for f in direct}
    if not fns:
        return None, None                                # inlined: no function to name
    if len(fns) > 1:
        return None, f"{name}: it calls {len(fns)} functions on self"
    fn = fns.pop()
    # every Lua argument the handler uses; one it discards (pops unread) reaches nothing
    args = {int(k) for k, v in r["args"].items() if v["status"] not in ("self", "discarded")}
    passed: Dict[int, List[Dict]] = collections.defaultdict(list)
    live: List[Dict] = []                                # what else the call sites leave written
    for f in direct:
        for p in f["params"]:
            passed[p["arg"]].append(p)
        live += [x for x in f.get("live", []) if x not in live]
    if not args <= set(passed):
        missing = sorted(args - set(passed))
        if all(r["args"][str(k)]["status"] == "receiver" for k in missing):
            # Class:Cast(obj): the colon call's receiver is the class table, the object is self
            return None, f"{name}: Lua argument 1 is the receiver (the class table a colon call passes), unused"
        return None, f"{name}: Lua argument {', '.join(map(str, missing))} goes elsewhere"
    rets = [x for x in r.get("returns", []) if x["call"] == {"kind": "call", "function": fn}]
    out = None
    if r["lua_results"] and not any("pushed" in u for x in rets for u in x.get("uses", [])):
        out = filled(r, live)
        if out is None:
            return None, f"{name}: no result of it is pushed"
    return {"function": fn, "class": self_class, "method": r["member"], "binding": name,
            "params": dict(passed), "live": live, "rets": rets, "out": out}, None


# what a static handler does with a Lua argument besides a direct call (argflow's targets)
NOT_A_CALL = {"table": "calls through a table", "indirect": "calls through a pointer",
              "result": "pushes a value it makes of a Lua argument itself", "global": "stores a Lua argument in a global",
              "field": "stores a Lua argument in memory", "path": "stores a Lua argument in memory"}


def static_proposal(r: Dict, engine: Optional[List[str]]) -> Tuple[Optional[Dict], Optional[str]]:
    """The free function a static script function's handler names (roadmap 3.10), or why none: a
    handler with no self whose own calls (`engine`: every call its code makes, cold parts and tail
    calls included, a call through a pointer by its operand, the Lua bookkeeping left out; None
    where its code cannot be read whole) are one function F, called at one place, besides the calls
    that push F's result and those an argument F is given comes through (a fetch into a frame
    area); F given every Lua argument the handler uses besides the receiver (argflow's flows; a
    function that takes none is the handler's one call) and its result, where the Lua function has
    one, pushed. Only calls are held to this: what the handler stores or pushes itself besides is
    not. A handler that calls F once per element of a list it builds also calls the function that
    builds it, so it names nothing; one that calls F on an object a global leads to (argflow's
    `handed`) calls a method of that object's class (item 3.10's next step). Create and Serialize
    reach the one object the database holds (the same step), not a function of their own."""
    name = f"{r['class']}:{r['member']}"
    if r["member"] in ("Create", "Serialize"):
        return None, None
    if engine is None:
        return None, f"{name}: its handler cannot be read whole, so what else it calls is not known"
    flows = r.get("flows") or []
    other = sorted({f["target"]["kind"] for f in flows} - {"call"})
    if other:
        return None, f"{name}: it " + " and ".join(NOT_A_CALL.get(k, f"hands a Lua argument to a {k}") for k in other)
    rets = r.get("returns") or []
    fns = {f["target"]["function"] for f in flows} | {
        x["call"]["function"] for x in rets
        if x["call"].get("kind") == "call" and any("pushed" in u for u in x.get("uses", []) if isinstance(u, dict))}
    if not fns:                                         # given no argument, its result not pushed
        if not engine:
            return None, f"{name}: it calls no engine function"
        if len(engine) > 1 or not engine[0].startswith("0x"):
            return None, f"{name}: it calls {', '.join(engine)}, none given a Lua argument or pushed"
        fns = {engine[0]}
    if len(fns) != 1:
        return None, f"{name}: it calls {len(fns)} functions with its arguments or for its results"
    fn = fns.pop()
    if fn not in engine:
        return None, f"{name}: {fn} is called inside another function, not by the handler"
    sites = {f["site"] for f in flows}
    if len(sites) > 1:
        return None, f"{name}: it calls {fn} at {len(sites)} places"
    held = sorted({h["global"] for h in r.get("handed") or [] if h["function"] == fn})
    if held:
        return None, (f"{name}: it calls {fn} on an object the global {', '.join(held)} leads to: a method of "
                      f"that object's class, not a free function")
    mine = [x for x in rets if x["call"] == {"kind": "call", "function": fn}]
    pushers = {p.get("by") for res in r.get("results") or [] for p in res.get("pushes") or []
               if (p.get("value") or {}).get("call") == {"kind": "call", "function": fn}}
    through = {c for f in flows for q in f["params"] for c in q.get("through") or []}
    others = sorted(set(engine) - {fn} - pushers - through)
    if others:
        return None, f"{name}: it also calls {', '.join(others)}"
    args = {int(k) for k, v in r["args"].items() if v["status"] not in ("receiver", "discarded")}
    passed: Dict[int, List[Dict]] = collections.defaultdict(list)
    for f in flows:
        for q in f["params"]:
            passed[q["arg"]].append(q)
    if not args <= set(passed):
        return None, f"{name}: Lua argument {', '.join(map(str, sorted(args - set(passed))))} goes elsewhere"
    if r["lua_results"] and not any("pushed" in u for x in mine for u in x.get("uses", []) if isinstance(u, dict)):
        return None, f"{name}: no result of it is pushed"
    # what else the call sites leave written (argflow's live, positions 2 on): none known where no
    # call of F is given a Lua argument (argflow records only such calls)
    live: Optional[List[Dict]] = None
    if flows and all("live" in f for f in flows):
        live = []
        for f in flows:
            live += [x for x in f["live"] if x not in live]
    return {"function": fn, "class": r["class"], "method": r["member"], "binding": name, "params": dict(passed),
            "live": live, "rets": mine, "out": None, "static": True}, None


def filled(r: Dict, live: List[Dict]) -> Optional[Dict]:
    """The location through which the one call fills what the handler pushes: every push of every
    result is the same frame area (`addr`, at one offset from rsp at entry: a list), whose address
    the call is handed in a location it leaves written (`live`). None otherwise."""
    values = [p.get("value") or {} for res in r.get("results") or [] for p in res["pushes"]]
    if not values or any(v.get("from") != "addr" or v.get("frame") is None for v in values):
        return None
    frames = {v["frame"] for v in values}
    if len(frames) != 1:
        return None
    frame = frames.pop()
    got = [x for x in live if (x.get("value") or {}).get("from") == "addr" and x["value"].get("frame") == frame]
    return got[0] if len(got) == 1 else None


def signature(p: Dict, reads: Optional[List], own: Optional[Dict], uses: Optional[Dict[str, str]] = None,
              unused: Tuple[Optional[str], Optional[str]] = (None, None)) -> Dict:
    """The signature of a proposal's function: `reads` what its code may read of its parameters
    (af.param_reads, None when it cannot be read), `own` what its code returns (implreturns),
    `uses` the C type its own code uses each parameter register as (callsites.param_uses, 1.4's
    rules: a register it only hands on is not listed), `unused` the C type of a result the handler
    does not use and its proof (returns.unused_result: the function's other call sites in the exe
    and its own returns)."""
    uses = uses or {}
    reasons: List[str] = []
    proofs: List[str] = []
    first = 1 if p.get("static") else 2                 # a free function's parameters start at rcx
    if p.get("static"):
        # a position a Lua argument fills is that argument; of the others, `live` (the locations the
        # call site leaves written) holds positions 2 on, and none where no call of the function
        # is given a Lua argument: a read of a location the walk does not follow there (position
        # 1's rcx and xmm0 always) may be a parameter the call site sets
        filled = {q["position"] for qs in p["params"].values() for q in qs}
        if reads is None:
            reasons.append("its code cannot be read whole, so what else it reads is not known")
        else:
            unseen = [x for x in reads if STATIC_POSITION.get(x, x) not in filled
                      and (p.get("live") is None or STATIC_POSITION.get(x, x) == 1)]
            if unseen:
                reasons.append(f"its code reads {', '.join(str(x) for x in unseen)}, {MAY_READ}")
    by_pos: Dict[int, set] = collections.defaultdict(set)
    extra: set = set()                                  # positions no Lua argument fills
    for ps in p["params"].values():
        for q in ps:
            t, why = _param_type(q)
            if why:
                reasons.append(why)
            by_pos[q["position"]].add(t or UNSIGNED.get(q.get("width"), "uint64"))
    for x in p.get("live") or []:                       # written by the call site, not an argument
        where = x["position"] if x["via"].startswith("[") else x["via"]   # a stack slot by its number
        out = x == p.get("out")                         # the area whose contents the method pushes
        if reads is not None and where not in reads:
            if out:
                reasons.append(f"its code does not read {x['via']}, the address of what the Lua method pushes")
            continue                                    # its code does not read it: no parameter
        v = x["value"] or {}
        what = ("the address of the list the Lua method pushes" if out
                else f"the constant {v.get('value')}" if v.get("from") == "constant" else f"a value ({v.get('from')})")
        t = typed_as(uses.get(x["via"]), x) if reads is not None else None
        extra.add(x["position"])
        if t is not None:                               # a parameter its code types (1.5's rule)
            by_pos[x["position"]].add(t)
            proofs.append(f"parameter {x['position'] - first + 1} ({x['via']}, {what}): its code uses it as {t}")
            continue
        if v.get("from") == "addr" and x["width"] == 8 and reads is not None:
            # the address of a frame area of the handler's: a pointer, whatever the code does with it
            by_pos[x["position"]].add("void*")
            proofs.append(f"parameter {x['position'] - first + 1} ({x['via']}): the call site passes "
                          + (what if out else "the address of a frame area"))
            continue
        reasons.append(f"the call also passes {what} in {x['via']}, which "
                       + ("its code, which cannot be read whole, may read" if reads is None else "its code reads"))
        by_pos[x["position"]].add(UNSIGNED.get(x["width"], "uint64"))
    positions = sorted(by_pos)
    if positions != list(range(first, len(positions) + first)):
        reasons.append("the parameters it is passed leave a position out")
    if any(len(v) > 1 for v in by_pos.values()):
        reasons.append("its call sites pass different types")
    types = [sorted(by_pos[pos])[0] for pos in positions]
    ctypes = {x.get("c_type") for x in p["rets"]}
    ret, ret_proof = None, None
    if p["rets"]:
        if len(ctypes) == 1 and None not in ctypes:
            ret, ret_proof = next(iter(ctypes)), "its use by the Lua method"
    elif own is not None and own.get("kind") == "void":
        ret, ret_proof = "void", "its code returns nothing"
    elif unused[0] is not None:
        ret, ret_proof = unused                         # its other call sites type it
    status = "unproven" if reasons else "result" if ret is None else "proven"
    if status == "result":
        reasons.append("its result is used, but no use proves its type" if p["rets"]
                       else "nothing uses its result, and its code may return one"
                       + (f"; {unused[1]}" if unused[1] else ""))
    # a method's subject names its one parameter only when that is its Lua argument (SetSolid's
    # bSolid); a value the handler passes on its own (ClearFollow's flag) is an Arg
    names = [f"{prefix(t)}Arg{i + 1}" for i, t in enumerate(types)] if extra else param_names(p["method"], types)
    return {"ret": ret, "params": list(zip(types, names)), "status": status,
            "reasons": reasons, "ret_proof": ret_proof, "proofs": proofs}


def held_back(rows: List[Dict], others: List[Dict]) -> List[Dict]:
    """A build's functions as the builds prove them together: one of which another build's code may read more than it is seen to be passed (MAY_READ, and
    nothing else is against it) is unproven, for that build's reasons, whatever this build's code shows. A log call the one build has and the other's
    compiler left out reads what it is handed: the build that lacks it is no proof that nothing is."""
    may = {f["name"]: f for f in others if f["status"] == "unproven" and all(w.endswith(MAY_READ) for w in f["reasons"])}
    return [dict(f, status="unproven", reasons=may[f["name"]]["reasons"]) if f["status"] != "unproven" and f["name"] in may else f for f in rows]


def unused_type(regs: set, read: Callable[[str], Tuple[Optional[str], Optional[str]]]) -> Tuple[Optional[str], Optional[str]]:
    """The type a function's call sites read a result its handler leaves unused as, and its proof
    (`read(reg)`: returns.unused_result for one register): in the one register its own code returns
    in (`regs`, implreturns' values), else in rax and xmm0 both, since a caller reads only the
    register the result is in. Two types are none; with none, why not, as the first register's
    call sites give it."""
    cands = sorted(regs) if regs in ({"rax"}, {"xmm0"}) else ["rax", "xmm0"]
    got = [read(reg) for reg in cands]
    typed = {t for t, _why in got if t is not None}
    if len(typed) > 1:
        return None, "its call sites read it as " + " and as ".join(sorted(typed))
    return next((g for g in got if g[0] is not None), got[0])


def typed_as(t: Optional[str], x: Dict) -> Optional[str]:
    """The C type a location the call site leaves written is passed as: what the function's own
    code uses it as, when the call passes it at a width that type takes; for a bool, a constant
    passed must be 0 or 1 (signatures.read_as's rule for one implementation)."""
    if t is None:
        return None
    want = (8,) if t.endswith("*") else WIDTHS.get(t)
    if want is None or x["width"] not in want:
        return None
    v = x["value"] or {}
    if t == "bool" and v.get("from") == "constant" and v.get("value") not in (0, 1):
        return None
    return t


def functions_json(rows: List[Dict], selfs: Dict[str, Optional[str]],
                   reads: Callable[[int], Optional[List]], own: Callable[[int], Optional[Dict]],
                   uses: Optional[Callable[[int], Dict[str, str]]] = None,
                   start: Optional[Callable[[int], Optional[str]]] = None,
                   unused: Optional[Callable[[int], Tuple[Optional[str], Optional[str]]]] = None,
                   path: Optional[Callable[[int, Set[str]], Optional[Dict]]] = None,
                   stored: Optional[Callable[[int, Dict[int, str], Set[int]], Optional[Dict]]] = None,
                   engine: Optional[Dict[str, List[str]]] = None,
                   written: Optional[Callable[[int, Dict[int, str]], Optional[Dict]]] = None) -> Dict:
    """{"functions": [...], "refused": [...]}: every function the rule names, with its signature,
    and every handler or name it does not take, with why; `path` (retpaths: the loads from `this`
    its returned value is, roadmap 3.6) where its code shows one, read in the register its
    handlers read its result from (none: no handler uses one); `stored` (storepaths: where it
    stores each Lua argument, given the register its call sites hand each in and which arguments
    are bools) where it stores one at one field of each object it reaches, by the Lua argument;
    `written` (writepaths: the one field of its object it writes, of a value made from each Lua
    argument) where it writes one so. With `engine` (each static handler's calls that are no Lua
    helper), the free functions static script functions name (roadmap 3.10) too: `statics`, and
    `statics_refused`."""
    props, refused = [], []
    for r in rows:
        p, why = proposal(r, selfs.get(f"{r['class']}:{r['member']}"))
        if p:
            props.append(p)
        elif why:
            refused.append(why)
    by_fn: Dict[str, List[Dict]] = collections.defaultdict(list)
    for p in props:
        by_fn[p["function"]].append(p)
    by_name: Dict[Tuple[str, str], set] = collections.defaultdict(set)
    for fn, ps in by_fn.items():
        for p in ps:
            by_name[(p["class"], p["method"])].add(fn)
    out = []
    for fn, ps in sorted(by_fn.items(), key=lambda kv: int(kv[0], 16)):
        names = sorted({(p["class"], p["method"]) for p in ps})
        if len(names) > 1:
            refused.append(f"{fn}: {len(names)} methods name it ({', '.join(f'{c}::{m}' for c, m in names)})")
            continue
        cls, method = names[0]
        if len(by_name[(cls, method)]) > 1:
            refused.append(f"{cls}::{method}: {len(by_name[(cls, method)])} functions take the name")
            continue
        at = int(fn, 16)
        why = start(at) if start else None
        if why:
            refused.append(f"{fn}: {why}")
            continue
        mine = uses(at) if uses and any(p["live"] for p in ps) else {}
        side = unused(at) if unused and not any(p["rets"] for p in ps) else (None, None)
        sig = signature(ps[0], reads(at), own(at), mine, side)
        if len(ps) > 1:                                  # every naming method passes the same
            others = [signature(p, reads(at), own(at), mine, side) for p in ps[1:]]
            if any((o["params"], o["ret"]) != (sig["params"], sig["ret"]) for o in others):
                sig["status"], sig["reasons"] = "unproven", sig["reasons"] + ["its methods pass different parameters"]
        row = {"name": f"{cls}::{method}", "class": cls, "method": method, "function": fn, **sig,
               "evidence": sorted(p["binding"] for p in ps)}
        got = path(at, {x["register"] for p in ps for x in p["rets"]}) if path else None
        if got is not None:
            row["path"] = got
        handed: Dict[int, set] = collections.defaultdict(set)
        for p in ps:                                     # the register each Lua argument comes in,
            for arg, qs in p["params"].items():          # as the Lua value itself (no conversion)
                handed[int(arg)] |= {q.get("via") if not q.get("conv") else None for q in qs}
        lua_regs = {a: next(iter(v)) for a, v in handed.items() if len(v) == 1 and next(iter(v)) in LUA_REGS}
        types: Dict[int, set] = collections.defaultdict(set)
        for p in ps:                                     # the C type each Lua argument is fetched as
            for arg, qs in p["params"].items():
                types[int(arg)] |= {q.get("c_type") for q in qs}
        bools = {a for a, ts in types.items() if ts == {"bool"}}
        kept = stored(at, lua_regs, bools) if stored and lua_regs else None
        if kept:
            row["stored"] = kept
        wrote = written(at, lua_regs) if written and lua_regs else None
        if wrote:
            row["written"] = wrote
        out.append(row)
    got = {"functions": sorted(out, key=lambda x: x["name"]), "refused": sorted(refused)}
    if engine is not None:
        got["statics"], got["statics_refused"] = _statics(rows, selfs, engine, {r["function"] for r in out},
                                                          {r["name"] for r in out}, reads, own, uses, start, unused)
    return got


def _statics(rows: List[Dict], selfs: Dict[str, Optional[str]], engine: Dict[str, Optional[List[str]]],
             methods: Set[str], method_names: Set[str], reads: Callable[[int], Optional[List]],
             own: Callable[[int], Optional[Dict]], uses: Optional[Callable[[int], Dict[str, str]]],
             start: Optional[Callable[[int], Optional[str]]],
             unused: Optional[Callable[[int], Tuple[Optional[str], Optional[str]]]]) -> Tuple[List[Dict], List[str]]:
    """The free functions static script functions name (static_proposal), each typed by
    `signature` from its position 1, and those refused: a function two names reach, one a named
    method is too, a name a named method has, an address no function starts at, and a function
    shaped as a method (position 1, rcx or xmm0, holds no Lua argument, and the Lua arguments begin
    after it or its code reads it: a this, or a parameter the walk does not follow; its address
    would be renamed once its class is known, so it takes no name yet)."""
    props, refused = [], []
    for r in rows:
        name = f"{r['class']}:{r['member']}"
        if selfs.get(name) is None:
            p, why = static_proposal(r, engine.get(name, []))
            if p:
                props.append(p)
            elif why:
                refused.append(why)
    by_fn: Dict[str, List[Dict]] = collections.defaultdict(list)
    for p in props:
        by_fn[p["function"]].append(p)
    out = []
    for fn, ps in sorted(by_fn.items(), key=lambda kv: int(kv[0], 16)):
        names = sorted({(p["class"], p["method"]) for p in ps})
        if len(names) > 1:
            refused.append(f"{fn}: {len(names)} script functions name it ({', '.join(f'{c}::{m}' for c, m in names)})")
            continue
        cls, method = names[0]
        if fn in methods or f"{cls}::{method}" in method_names:
            refused.append(f"{cls}::{method}: {fn if fn in methods else 'the name'} is a named method's too")
            continue
        at = int(fn, 16)
        why = start(at) if start else None
        if why:
            refused.append(f"{fn}: {why}")
            continue
        (p,) = ps                                       # one script function (names) names it once
        filled = {q["position"] for qs in p["params"].values() for q in qs}
        got = reads(at)
        if 1 not in filled:
            first = [x for x in got or [] if STATIC_POSITION.get(x) == 1]
            if filled or got is None or first:
                refused.append(f"{cls}::{method}: " + (
                    f"its Lua arguments begin at position {min(filled)}" if filled else
                    "its code cannot be read whole" if got is None else
                    f"its code reads {', '.join(first)}, which no Lua argument fills") +
                    ": position 1 may be a method's this or a parameter the walk does not follow")
                continue
        side = unused(at) if unused and not any(p["rets"] for p in ps) else (None, None)
        mine = uses(at) if uses and p["live"] else {}
        sig = signature(p, got, own(at), mine, side)
        out.append({"name": f"{cls}::{method}", "class": cls, "method": method, "function": fn, **sig,
                    "evidence": [p["binding"]]})
    return sorted(out, key=lambda x: x["name"]), sorted(refused)
