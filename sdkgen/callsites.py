# SPDX-License-Identifier: MIT
"""What callers do with a function's result: the caller's side of a call's result, at the call
sites in the exe (roadmap 1.4's and 1.5's limits on return types).

THE SITES: every `call f` in the exe (the binding reader's index of direct calls), each confirmed
an instruction of its function: decoded from the function's start (.pdata), an instruction
begins at the site and calls f; or, where decoding straight on does not reach it, control flow
from the function's start does (measured 2026-12-17: 39 more sites of the 726 functions item 1.7
names on GOG, 47 on Steam). Straight decoding misses a site in a cold part chained to its
function, which lies past every function between, and one after junk bytes a jump skips, as in
the Steam exe's protected code (a call to Camera::SetEnabled at 0x6F5FB8E).

AT A SITE the result is followed from rax (and, apart, from xmm0) after the call, through moves
into other registers, until each register holding it is written again or its path ends (control
flow inside the caller, at most MAX_INSNS instructions over its paths). Each use is recorded as
the argument walk records a handler's, for returns.py's rules to say what it proves:
- a test or a compare, at the width it reads, as argvalues.compare_use reads it: "condition" (is
  it zero), "compared" (with another value, a constant other than 0, or under a mask), either one
  "signed" or "unsigned" by the branch after it (`jl`, `js` ... / `jb`, `ja` ...);
- an address read or written through ("dereferenced", argvalues.address_use: the base of a memory
  operand; an index is "computed", and `lea` reaches no memory);
- a constant taken away where a branch reads what is left (`sub edx, 1; je`: how MSVC tells a switch's cases apart), or one past 1: "compared";
- a conversion (`cvtsi2ss` "i2f" from 4 or 8 bytes, `movzx` "zext", `movsx` "sext"; a value of 4 bytes converted as one of 8 was widened with
  zeros: "zext" too), a store
  ("stored"), a later call's parameter ("passed"), the caller's own result ("returned"), anything
  else ("computed").
What reads an xmm register reads the float or the double in it where that is all it works on (`movss`, `mulsd`: LANE).
A register stops holding it at a call seen to change it (registers.clobbers: whole-program optimization lets a caller go on using what the
callee leaves, `mov r11, rdx; call f; mov [r11 + 8], rdi`), any volatile one at a call through a pointer, which is handed none that only came
across an earlier call. On the side of a `je` or `jne` where a test of it found it zero,
what reads no more bytes than the test did reads a zero the compiler had at hand, not the value (measured 2026-12-23: `test rdi, rdi; jne`,
then `mov byte ptr [rsp + 0x40], dil` to end a text: no byte is passed there).
A register that only lies where a callee does not look (`unread`: the fatal-error report saves rdx, r8 and r9 and reads none) is handed on to
nothing there.
"""

from __future__ import annotations

import re
import types
from typing import Callable, Collection, Dict, FrozenSet, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .argvalues import COMPARE, address_use, compare_use, flags_read, same_whatever_held, tested_next
from .registers import clobbers
from .returns import WIDE, proves
from .vtables import _norm, mnemonic, writes_flags

HAND_DEPTH = 3                      # calls a parameter is followed down that hand it on, for what is done with it
HAND_PLACES = 2000                  # places it is followed to at most, for how much of it is read
MAX_INSNS = 400                     # instructions followed after one call, over its paths
REACH_BLOCKS = 4000                 # blocks of a caller's control flow walked to find a site
VOLATILE = frozenset({"rax", "rcx", "rdx", "r8", "r9", "r10", "r11",
                      "xmm0", "xmm1", "xmm2", "xmm3", "xmm4", "xmm5"})
RESULTS = frozenset({"rax", "xmm0"})
PARAMS = ("rcx", "rdx", "r8", "r9", "xmm0", "xmm1", "xmm2", "xmm3")
HANDED_ON = ("returned", "passed")  # uses that hand the whole register on: they read none of its width
CONVS = {"cvtsi2ss": "i2f", "cvtsi2sd": "i2f", "cvtdq2ps": "i2f", "cvtss2sd": "f2d", "cvtsd2ss": "d2f",
         "cvttss2si": "f2i", "cvtss2si": "f2i", "cvttsd2si": "d2i"}
LANE = re.compile(r"(?!cvt)\w+(?:(ss)|(sd))$|(movd)$|(movq)$")       # what an instruction reads of an xmm register: a float, a double, a part
CONV_READS = {"cvtdq2ps": 4, "cvttss2si": 4, "cvtss2si": 4, "cvtss2sd": 4, "cvtsd2ss": 8, "cvttsd2si": 8}


class CallSites:
    """The call sites of functions and what each does with the result (reader: a BindingReader,
    its index of direct calls built; fg: a FlowGraph)."""

    def __init__(self, reader, fg, block=None):
        self.r, self.fg = reader, fg
        self._block = block or reader._block            # vtables.own_blocks in a scan: a cache of its own
        self.base = reader.pe.image_base
        if not getattr(reader, "sites", None):
            reader._call_sites()
        self._confirmed: Dict[int, bool] = {}
        self._params: Dict[Tuple[int, str], Tuple[List[Tuple], List[Tuple]]] = {}
        self._evidence: Dict[Tuple[int, str, int], Tuple[List[Tuple], bool]] = {}
        self._written: Dict[Tuple[int, int], FrozenSet[str]] = {}
        self._decoder = types.SimpleNamespace(_block=self._block)
        self.unread: Callable[[int], Collection[str]] = lambda _fn: ()     # the parameter registers a function surely does not read

    def _changes(self, t: Optional[int]) -> FrozenSet[str]:
        """The registers a call changes: those its callee is seen to write and its result's; every volatile one through a pointer."""
        return VOLATILE if t is None else clobbers(self._decoder, self.base, self.fg, lambda _t: False, self._written, t) | RESULTS

    def sites(self, f: int) -> List[int]:
        """The confirmed `call f` sites."""
        return [s for s in self.r.sites.get(f, []) if self._is_call(s, f)]

    def _is_call(self, site: int, f: int) -> bool:
        """An instruction begins at the site, decoding straight on from its function's start, and
        calls f. Only instruction boundaries matter here: capstone's light decoder reads them
        without building an instruction object for each."""
        if site not in self._confirmed:
            self._confirmed[site] = False
            fn = self.r.pe.function_of(site)
            if fn:
                code = self.r.pe.read(fn[0], site + 5 - fn[0])
                for addr, _size, m, op in self.r.md.disasm_lite(code, self.base + fn[0]):
                    if addr - self.base < site:
                        continue
                    for p in ("bnd ", "notrack "):
                        m = m[len(p):] if m.startswith(p) else m
                    self._confirmed[site] = addr - self.base == site and m == "call" \
                        and op.startswith("0x") and int(op, 16) - self.base == f
                    break
                if not self._confirmed[site]:
                    self._confirmed[site] = self._reached(fn[0], site, f)
        return self._confirmed[site]

    def _reached(self, start: int, site: int, f: int) -> bool:
        """Control flow from the function's start (jumps followed into its chained parts, calls not
        entered) reaches an instruction at the site that calls f."""
        primary = self.fg.primary(start)
        work, seen = [start], set()
        while work and len(seen) < REACH_BLOCKS:
            pos = work.pop()
            if pos in seen:
                continue
            seen.add(pos)
            blk = self._block(pos)
            for insn in blk or []:
                if insn.address - self.base == site:
                    ops = insn.operands
                    return mnemonic(insn) == "call" and bool(ops) and ops[0].type == X86_OP_IMM \
                        and ops[0].imm - self.base == f
            if blk:
                work.extend(self.fg.successors(blk, primary))
        return False

    def uses(self, site: int, reg: str = "rax") -> List[Tuple]:
        """[(use, width, conversions, None)] of the result at one site, from `reg` (rax or xmm0):
        evidence as returns.c_type takes it."""
        return self.uses_from(site + 5, reg)

    def uses_from(self, after: int, reg: str) -> List[Tuple]:
        """The same evidence for the result of the call that ends at `after`: any call's, one through a
        table included (its length is not a direct call's)."""
        return self._follow(after, reg)

    def param_uses(self, fn: int, reg: str) -> List[Tuple]:
        """The same evidence for one of fn's parameters (rcx, rdx, r8, r9, xmm0-3), from its entry:
        what the function itself does with it (a call it hands it to is "passed")."""
        return self._param(fn, reg)[0]

    def _param(self, fn: int, reg: str) -> Tuple[List[Tuple], List[Tuple]]:
        """fn's uses of a parameter and where it hands it on, read once."""
        if (fn, reg) not in self._params:
            hands: List[Tuple] = []
            uses = self._follow(fn, reg, hands)
            self._params[(fn, reg)] = (uses, sorted(set(hands), key=str))
        return self._params[(fn, reg)]

    def param_hands(self, fn: int, reg: str) -> List[Tuple[Optional[int], str, int, Tuple]]:
        """The calls and tail jumps fn hands that parameter on to: (the function, None through a
        pointer; the parameter register it is in there; the width and conversions it has by then)."""
        return self._param(fn, reg)[1]

    def param_evidence(self, fn: int, reg: str, depth: int = HAND_DEPTH) -> Tuple[List[Tuple], bool]:
        """What fn does with a parameter and what the functions it hands it to do with it, `depth`
        calls down (each use once, at the width and with the conversions it reached them with); and
        whether that is all: not when it goes through a pointer, or further down."""
        key = (fn, reg, depth)
        if key not in self._evidence:
            self._evidence[key] = self._with_hands(self.param_uses(fn, reg), self.param_hands(fn, reg), depth)
        return self._evidence[key]

    def _with_hands(self, uses: List[Tuple], hands: List[Tuple], depth: int) -> Tuple[List[Tuple], bool]:
        out = dict.fromkeys(e for e in uses if e[0] not in HANDED_ON)
        whole = True
        for t, r, width, conv in hands:
            if t is not None and r in self.unread(t):
                continue
            if t is None or depth <= 0:
                whole = False
                continue
            below, all_of_it = self.param_evidence(t, r, depth - 1)
            out.update(dict.fromkeys((u, w if w is None else min(w, width), conv + tuple(c), p)
                                     for u, w, c, p in below))
            whole = whole and all_of_it
        return list(out), whole

    def loaded(self, at: int) -> Tuple[str, List[Tuple], int]:
        """What is done with the value the instruction at `at` reads from memory: ("xmm" or "mem": what it is loaded into; the uses, those of
        the functions it is handed on to among them, the load itself first; how many bytes are read)."""
        insn = (self._block(at) or [None])[0]
        ops = insn.operands if insn is not None else []
        mem = next((o for o in ops if o.type == X86_OP_MEM), None)
        if mem is None:
            return "mem", [], 8
        m, width, reg = mnemonic(insn), min(mem.size, 8), ops[0].type == X86_OP_REG
        kind = "xmm" if any(o.type == X86_OP_REG and _norm(insn.reg_name(o.reg)).startswith("xmm") for o in ops) else "mem"
        if m in CONVS:
            return "mem" if CONVS[m] == "i2f" else kind, [("converted", CONV_READS.get(m, width), (CONVS[m],), None)], width
        if m in COMPARE:
            zero = m == "cmp" and ops[1].type == X86_OP_IMM and not ops[1].imm
            sign = flags_read(self._block(at + insn.size) or ())
            return kind, [(("condition" if zero else "compared") + (f" {sign}" if sign else ""), width, (), None)], width
        if not reg or not m.startswith("mov"):
            return kind, [("computed", width, (), None)], width
        conv = {"movzx": ("zext",), "movsx": ("sext",), "movsxd": ("sext",)}.get(m, ())
        hands: List[Tuple] = []
        uses = self._follow(at + insn.size, _norm(insn.reg_name(ops[0].reg)), hands, width, conv)
        return kind, [("loaded", width, conv, None), *self._with_hands(uses, sorted(set(hands), key=str), HAND_DEPTH - 1)[0]], width

    def param_width(self, fn: int, reg: str) -> int:
        """How many bytes of a parameter fn, and what it hands it to however far down, may read: 0 where they read none. What goes through a
        pointer, or into code that is not read, may be read as wide as it is handed on."""
        widest, seen, todo, places = 0, {}, [(fn, reg, 16 if reg.startswith("xmm") else 8)], 0
        while todo:
            f, r, given = todo.pop()
            if given <= max(widest, seen.get((f, r), 0)):
                continue                                    # nothing wider can come of it
            places += 1
            if f is None or not self._block(f) or places > HAND_PLACES:
                widest = given
                continue
            seen[f, r] = given
            widest = max([widest, *(min(given, w or 8) for u, w, _c, _p in self.param_uses(f, r) if u not in HANDED_ON)])
            todo += [(t, p, min(given, width)) for t, p, width, _c in self.param_hands(f, r) if t is None or p not in self.unread(t)]
        return widest

    def _follow(self, start: int, reg: str, hands: Optional[List] = None, wide: Optional[int] = None, conv: Tuple = ()) -> List[Tuple]:
        """What is done with the value in `reg` from `start` on: `wide` bytes of it (all), converted so far as `conv` says."""
        out: List[Tuple] = []
        work = [(start, frozenset({reg}), wide or (16 if reg.startswith("xmm") else 8), conv, 0, frozenset(), 0)]
        seen: Set = set()
        n = 0
        while work and n < MAX_INSNS:
            # zero: how many of its low bytes are known to be 0; over: the registers that kept it across a call; tested: how many the flags,
            # as they are now, compare with 0
            state = pos, held_in, width, conv, zero, over, tested = work.pop()
            if state in seen:
                continue
            seen.add(state)
            held = set(held_in)
            blk = self._block(pos) or []
            for insn in blk:
                n += 1
                if not held:
                    break
                m, ops = mnemonic(insn), insn.operands
                if m == "ret":
                    if held & {"rax", "xmm0"}:              # the caller's own result, then
                        out.append(("returned", width, conv, None))
                    break
                got = self._use(insn, m, ops, held, width, conv)
                tested = self._zero_test(insn, m, ops, held) if writes_flags(insn) else tested
                if got is not None and got[1] > zero:
                    kind, w = got
                    out.append((kind, w, _converted(m, ops, width, conv) if kind == "converted" else conv, None))
                if m in ("call", "jmp") or m.startswith("j"):
                    t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
                    over &= held
                    if hands is not None and m in ("call", "jmp") and width > zero:
                        if m == "call" or t is None or not self.fg.local(t, self.fg.primary(start)):
                            hands += [(t, p, width, conv) for p in PARAMS if p in held and (t is not None or p not in over)]
                    if m == "call":
                        held -= self._changes(t)
                        over = frozenset(held & VOLATILE)
                        if insn is blk[-1]:             # a block that ends at the call goes on after it
                            work.append((insn.address - self.base + insn.size, frozenset(held), width, conv, zero, over, 0))
                        continue
                    if m != "jmp" and t is not None:
                        work.append((t, frozenset(held), width, conv, max(zero, tested) if m == "je" else zero, over, tested))
                    if m == "jmp":
                        if t is not None and self.fg.local(t, self.fg.primary(start)):
                            work.append((t, frozenset(held), width, conv, zero, over, tested))
                        break
                    work.append((insn.address - self.base + insn.size, frozenset(held), width, conv, max(zero, tested) if m == "jne" else zero, over, tested))
                    break
                to = {_norm(insn.reg_name(o.reg)) for o in ops[:1] if o.type == X86_OP_REG}
                over -= to
                held, *copy = self._carry(insn, m, ops, held, width, conv)
                if copy != [width, conv]:               # part of it, or converted, in one register: what the others hold is as it was
                    if held - to:
                        work.append((insn.address - self.base + insn.size, frozenset(held - to), width, conv, zero, over, tested))
                    held, width, conv = held & to, *copy
        return out

    @staticmethod
    def _zero_test(insn, m, ops, held) -> int:
        """How many low bytes of the value the instruction compares with 0 (`test r, r`, `cmp r, 0`), 0 for any other."""
        if len(ops) != 2 or ops[0].type != X86_OP_REG or _norm(insn.reg_name(ops[0].reg)) not in held:
            return 0
        same = m == "test" and ops[1].type == X86_OP_REG and ops[0].reg == ops[1].reg
        return ops[0].size if same or m == "cmp" and ops[1].type == X86_OP_IMM and ops[1].imm == 0 else 0

    def _use(self, insn, m, ops, held, width, conv) -> Optional[Tuple[str, int]]:
        """The use one instruction (not a `ret`: _follow) makes of the result, and the width it
        reads, or None."""
        if same_whatever_held(m, ops):
            return None                                 # xor eax, eax: a new value, nothing read
        if m == "call" and any(p in held for p in PARAMS):
            return "passed", width                      # in a parameter register: the callee may read it
        try:
            rd, _wr = insn.regs_access()
        except Exception:  # noqa: BLE001
            rd = ()
        reads = {_norm(insn.reg_name(r)) for r in rd} & held
        if not reads:
            return None
        size = max((_lane(m, o) for o in ops if o.type == X86_OP_REG and _norm(insn.reg_name(o.reg)) in held),
                   default=width)
        w = min(width, size)
        if m in COMPARE or _tells_apart(m, ops) and _norm(insn.reg_name(ops[0].reg)) in held and (
                ops[1].imm > 1 or tested_next(self._block(insn.address - self.base + insn.size))):
            kind = compare_use(insn, m, ops, held, self._block(insn.address - self.base + insn.size))
            return kind, (8 if kind == "dereferenced" else w)
        addr = address_use(insn, m, ops, held)
        if addr is not None:                            # only inside an address: read through, or an index
            return addr, (8 if addr == "dereferenced" else w)
        if m == "call":
            return "computed", w
        if m in CONVS:
            return "converted", min(w, CONV_READS.get(m, w))
        if m in ("movzx", "movsx", "movsxd"):
            return None                                 # carried on with its extension (_carry)
        if m in ("mov", "movss", "movsd", "movd", "movq", "movaps", "movups") and ops and ops[0].type == X86_OP_MEM:
            return "stored", w
        if m in ("mov", "movss", "movsd", "movaps", "movd", "movq") and ops and ops[0].type == X86_OP_REG:
            return None                                 # a move: carried (_carry)
        return "computed", w

    def _carry(self, insn, m, ops, held, width, conv):
        """The registers that hold the result after one instruction, the width read, the
        conversions so far."""
        try:
            _rd, wr = insn.regs_access()
        except Exception:  # noqa: BLE001
            wr = ()
        written = {_norm(insn.reg_name(r)) for r in wr}
        if len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG \
                and _norm(insn.reg_name(ops[1].reg)) in held:
            d = _norm(insn.reg_name(ops[0].reg))
            if m in ("mov", "movaps", "movss", "movsd", "movd", "movq"):
                return (held - written) | {d}, min(width, _lane(m, ops[1])), conv
            if m in ("movzx", "movsx", "movsxd"):
                return (held - written) | {d}, min(width, ops[1].size), conv + ({"movzx": "zext"}.get(m, "sext"),)
            if m in CONVS:
                return (held - written) | {d}, min(width, ops[1].size if m.startswith("cvtsi") else width), _converted(m, ops, width, conv)
        return held - written, width, conv

    def evidence(self, f: int, reg: str = "rax", limit: int = 200) -> Tuple[List[Tuple], int, Optional[int]]:
        """Every confirmed site's uses of f's result in `reg` (at most `limit` sites), the number of
        sites read, and the widest of the widths the sites read it at: each site's narrowest read,
        as returns.py takes a handler's, of the uses that read it (one that returns the value or
        hands it to a call reads none of it). A type every caller shares holds what each reads."""
        out: List[Tuple] = []
        widest: Optional[int] = None
        sites = self.sites(f)[:limit]
        for s in sites:
            got = self.uses(s, reg)
            out.extend(got)
            reads = [w for u, w, c, _p in got if u not in HANDED_ON and w is not None and w < WIDE and proves(c)]
            if reads:
                widest = max(widest or 0, min(reads))
        return out, len(sites), widest


def _lane(m: str, op) -> int:
    """How many bytes of a register an instruction reads: of an xmm register what it works on, where that is a part of it."""
    part = LANE.match(m) if op.size == 16 else None
    return op.size if part is None else 4 if part[1] or part[3] else 8


def _tells_apart(m: str, ops) -> bool:
    """`sub r, n`: what is left says whether the value was n."""
    return m == "sub" and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_IMM and ops[1].imm > 0


def _converted(m: str, ops, width: int, conv: Tuple) -> Tuple:
    """The conversions of a value once `m` converts it: one of 4 bytes read as an integer of 8 was widened with zeros by the write of its half
    (`mov eax, eax; cvtsi2ss xmm0, rax`: how MSVC converts a uint32)."""
    widened = m.startswith("cvtsi") and len(ops) == 2 and ops[1].size == 8 and width == 4 and not {"zext", "sext"} & set(conv)
    return conv + (("zext",) if widened else ()) + (CONVS[m],)
