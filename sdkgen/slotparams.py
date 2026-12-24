# SPDX-License-Identifier: MIT
"""What each function of the classes' tables reads of its parameters (roadmap 3.11, step 2):
arguments.json's `slot_params`, the implementations' side of a slot's parameter list.

A virtual function is called through a table, so it keeps the standard ABI at its entry: `this` in
rcx, positions 2 to 4 in rdx, r8 and r9 (xmm1 to xmm3 for a float or a double), position 5 at
[entry rsp + 0x28] and one 8-byte slot per position after it. Whatever else those places hold at
the entry is the caller's leftover, so a read of an entry value there is a parameter's.

DEFINITE (`definite`: a position the list has). A parameter register or stack position is read at
a point no path from the entry has written it (the union of the writes over every path into that
point: an impossible path cannot make a read look like an entry read), and the instruction's result
depends on it: a zeroing idiom (`xor edx, edx`, `sbb`, `xorps`, `pcmpeqd x, x`), `or r, -1` and
`and r, 0` read nothing, nor does the destination of `movss` / `movsd` between registers, `movlps`,
`movhlps` or `roundss`, which keep its upper lanes, no part of a float or a double (capstone
reports them as reads); `cmovcc` reads its destination, which capstone does not report. Each read
is held to its instruction (`at`), one through a callee to the call (`via`: the callee); where a
name is read more than once, the read resting on no kept register, then the lowest address.
- A call writes every volatile register its callee may write, read whole (`may_write`: every path,
  WRITE_DEPTH calls down; one it cannot read, or a call through a pointer, writes them all). A
  register a callee read whole never writes keeps its entry value, and whole-program optimization
  lets code rely on that: a read every path reaches only across such a call is `kept` (Steam's NPC
  0x2DCAA0 writes through r8 after `call 0x1FDED4`). `registers.clobbers`, what a callee is SEEN to
  write, is right for the possible side only.
- A home slot ([entry rsp + 8 .. 0x20]) holding a parameter register's entry value: storing it
  there, through rsp or any register copied from it (`mov rax, rsp`, `lea r11, [rsp + ..]`, `lea
  rbp, [rsp - ..]`), is no read; reading it back is. A variadic function saves rdx, r8 and r9 there
  whatever it is passed (GOG's logger 0x19EBAC4 does so through rax = rsp), whole: a part of one saved
  (`mov dword ptr [rsp + 0x10], edx`), or an xmm register, is a parameter the function declares, as wide
  as that, and the save its read (measured 2026-12-23: CMaterialOverrideHandle's setters save a name's
  hash so, and hand the address of the value saved beside it on), but where another value is stored over it
  before anything can read it (Steam 0x6C4BD4 saves r9d and puts 5 there; its callers leave r9 unset).
- A direct call or tail jump made while a register holds its entry value on every path passes on
  the callee's definite reads of it, callees walked DEPTH calls down; a tail jump at the entry rsp
  passes on its stack positions too. A call or jump through `this`'s own table (`mov rax, [rcx];
  call [rax + 8k]`, or slot k loaded into a register first) is recorded (`this_calls`): it passes
  on slot k's function's reads in each holder class's table (`resolve`), never pooled over classes
  (AINodeConfinement's IsUsable is `mov rax, [rcx]; jmp [rax + 0x178]`, its own slot 0x2F).

POSSIBLE (`possible`: whether a further position may be read; null when the function's own code is
not read whole). A register is possibly read where some path into the read has not written it
(the intersection). A direct call drops only what `registers.clobbers` sees its callee write, a
call through a pointer every volatile register. Every call is taken to return there, as the
compiler takes one it does not know never returns: the code after it is live, and what it writes
is the callee's too (luastack's `raises` changes no function's reads, measured 2026-12-20, and its
reading of the callees cost 5 GB). A callee read whole possibly reads its own possible reads and what it hands its
own object's table; one not read whole (past DEPTH, or cut) possibly reads every register some path
has not written (`truncated`). A call or tail jump through a pointer other than `this`'s table
possibly reads every such register (`pointer`), a tail one every stack position (`s*`) too; one
through the slot of a documented import reads that function's parameters and nothing else, surely where
the registers hold their entry value on every path (imports.py: EnterCriticalSection's one parameter is
the lock, so a virtual function that takes its lock first hands nothing of its own on). Stack
positions are read through rsp or a register copied from it, at any width and alignment; rsp lost
(`and rsp, -16`) makes a read through it any position's. A size moved into rax survives a call whose
callee, read whole, never writes rax, so `mov eax, size; call __chkstk; sub rsp, rax` keeps the
frame known. A home slot read back is its register's possible read. An address taken at or above
the first home slot makes the registers saved there possible; one in the stack-parameter area, or
at a home slot holding a saved parameter (`va_start`), every stack position too, which it also
writes on the definite side; one at a home slot holding none is a local's (MSVC keeps locals in the
home area: an out-parameter's address) and reaches no stack position. A `push` of a parameter
register is a possible read only (a `pop` writes its register), and so is the destination of
`movhps`, `movhpd` and `movlhps`, which keep its low 64 bits, a double parameter's whole value.

PREMISES. Only rsp, a register copied from it, or one built from it by `lea` addresses the
parameter area (an indexed address is a local array's element, a local's address reaches only the
local); a write to part of a register writes it. A memory operand is surely read where it is a
source, compared, or computed with (RMW); a move only writes its destination; any other
instruction's destination is possibly read.

THE WALK. Each block is walked with what every path into it brings (its state: the union and the
intersection above, the home slots, the registers holding `this`, its table, a slot of it, or an
address in the frame), again whenever a path changes that, until nothing changes; reads are taken
from each block's last walk. A path falling into a place a jump lands (flowgraph.targets, a switch's
cases too) goes on there as a block of its own, where the paths jumping there meet it. A walk longer
than BUDGET instructions, one meeting code it cannot read, or one of more than MAX_BLOCKS blocks is
not read whole (`cut`: nothing definite, nothing possible). A switch's jump into its cases is no call
through a pointer: the cases are walked from its bound check (flowgraph.cases). A walk depends on its
function and depth alone (a callee is walked one level down; recursion ends at the depth), and a
result nothing cut holds at every greater depth: the order functions are read in changes nothing.
DEPTH is 24: at 6, eight unnamed slots stay open on Steam (CCharacter 0x7E's tail jumps run deeper), at
10 one on both builds and one more on Steam, from 16 on none for its depth. Report F's reader closed them
by reusing a result read whole at a greater depth, which makes what is read depend on the order. Walks read blocks through a cache of their own (vtables.own_blocks).

PER HOLDER (`resolve`). A call through `this`'s table reaches, for an object of class C, the slot
of C's table: what (C, f) reads is f's own reads and those of the slot functions its calls reach in
C's table, each register passed on where it still holds its entry value: the least fixpoint over
every class and function in its table. A slot C's table does not have leaves the call a pointer's.

THE STACK POSITIONS' TYPES (`stack`: {position: [its C type or null, the widest read of it]}). Each instruction
that surely reads one is a load whose value's uses prove its type as a register's do (callsites.CallSites.loaded),
a tail jump's callee's loads of it among them; a position's width is the widest load's.

MEASURED (2026-12-21, both builds alike, 2,001 functions of 433 tables, about 45 s and 0.5 GB each):
of the 346 unnamed slots 191 have a complete list (155 of them `()`), 84 a lower bound, 71 nothing proven,
182 positions in all. On the 56 slots named by their bindings, which pass their parameters, the
implementations surely read 50 of them and nothing else (`compare` holds the builds to the definite reads).
"""

from __future__ import annotations

import types
from typing import Dict, FrozenSet, Iterable, List, NamedTuple, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from . import imports, returns
from .flowgraph import MAX_BLOCKS, null_store
from .registers import clobbers
from .vtables import _norm, mnemonic, own_blocks, rewritten

INT_PARAMS = ("rdx", "r8", "r9")
FLOAT_PARAMS = ("xmm1", "xmm2", "xmm3")
PARAMS = frozenset(INT_PARAMS + FLOAT_PARAMS)        # positions 2 to 4: rcx is `this`
POSITION = {"rdx": 2, "r8": 3, "r9": 4, "xmm1": 2, "xmm2": 3, "xmm3": 4}
VOLATILE = frozenset({"rax", "rcx", "rdx", "r8", "r9", "r10", "r11",
                      "xmm0", "xmm1", "xmm2", "xmm3", "xmm4", "xmm5"})
RESULT = frozenset({"rax", "xmm0"})
HOME, STACK = 0x8, 0x28           # entry rsp + 8: the first home slot; + 0x28: position 5
ANY_STACK = "s*"                  # every stack position
DEPTH = 24                        # calls walked down for what a callee reads
WRITE_DEPTH = 3                   # calls read down for what a callee may write
BUDGET = 60000                    # instructions one walk reads, over all its paths
WRITE_BUDGET = 20000

ZEROING = frozenset({"xor", "sub", "sbb", "xorps", "xorpd", "pxor", "vxorps", "vxorpd", "vpxor",
                     "psubb", "psubw", "psubd", "psubq", "vpsubb", "vpsubw", "vpsubd", "vpsubq",
                     "pcmpeqb", "pcmpeqw", "pcmpeqd", "pcmpeqq", "vpcmpeqb", "vpcmpeqw", "vpcmpeqd",
                     "vpcmpeqq"})
UPPER = frozenset({"movss", "movsd", "movlps", "movlpd", "movhlps", "roundss", "roundsd"})
LOWER = frozenset({"movhps", "movhpd", "movlhps"})
SPILLS = frozenset({"mov", "movss", "movsd", "movq", "movd", "movaps", "movups", "movapd", "movupd",
                    "movdqa", "movdqu"})
READ_ONLY = frozenset({"push", "call", "jmp", "cmp", "test", "bt", "ucomiss", "ucomisd", "comiss", "comisd",
                       "ptest"})
RMW = frozenset({"add", "sub", "and", "or", "xor", "inc", "dec", "neg", "not", "shl", "shr", "sar", "sal",
                 "rol", "ror", "rcl", "rcr", "adc", "sbb", "xchg", "xadd", "cmpxchg", "bts", "btr", "btc",
                 "shld", "shrd"})


def reg_name(insn, r) -> Optional[str]:
    """A register's name, whole: eax is rax, ymm1 is xmm1."""
    n = insn.reg_name(r)
    if n is None:
        return None
    if n.startswith(("ymm", "zmm")):
        return "xmm" + n[3:]
    return _norm(n)


def ends_path(insn, m: str) -> bool:
    """No path goes on: a return, a trap, __fastfail (int 0x29), or a store to the null page."""
    return m in ("ret", "int3", "ud2", "hlt") or (m == "int" and insn.op_str == "0x29") or null_store(insn)


def effects(insn, m: str, ops) -> Tuple[Set[str], Set[str], Set[str]]:
    """(the registers the instruction's result depends on, those it writes, those it reads only for
    the low 64 bits it keeps, a double parameter's value: possible reads)."""
    try:
        rd, wr = insn.regs_access()
    except Exception:  # noqa: BLE001
        rd, wr = (), ()
    reads = {reg_name(insn, x) for x in rd}
    writes = {reg_name(insn, x) for x in wr}
    reads.discard(None)
    writes.discard(None)
    low: Set[str] = set()
    if ops and ops[0].type == X86_OP_REG:
        d = reg_name(insn, ops[0].reg)
        same = len(ops) >= 2 and ops[1].type == X86_OP_REG and ops[1].reg == ops[0].reg
        if m in ZEROING and len(ops) == 2 and same:
            reads.discard(d)                            # xor edx, edx: zero, whatever edx held
        elif m in ZEROING and len(ops) == 3 and ops[1].type == ops[2].type == X86_OP_REG \
                and ops[1].reg == ops[2].reg:
            reads.discard(reg_name(insn, ops[1].reg))
        elif m == "or" and len(ops) == 2 and ops[1].type == X86_OP_IMM \
                and ops[1].imm & ((1 << (8 * ops[0].size)) - 1) == (1 << (8 * ops[0].size)) - 1:
            reads.discard(d)                            # every bit set
        elif m == "and" and len(ops) == 2 and ops[1].type == X86_OP_IMM and ops[1].imm == 0:
            reads.discard(d)
        elif m in UPPER and d.startswith("xmm") and not same:
            reads.discard(d)                            # its upper lanes kept: no part of a float
        elif m in LOWER and d.startswith("xmm") and not same:
            reads.discard(d)
            low.add(d)                                  # its low 64 bits kept: a double's value
        elif m.startswith("cmov"):
            reads.add(d)                                # kept where the condition fails
    return reads, writes, low


def memory_access(m: str, index: int) -> Tuple[int, bool]:
    """(how an operand in memory is read: 0 not, 1 possibly, 2 surely; whether it is written)."""
    if m in ("lea", "nop") or m.startswith("prefetch"):
        return 0, False
    if index > 0:
        return 2, False
    if m in READ_ONLY:
        return 2, False
    if m in RMW:
        return 2, True
    if m == "pop" or m.startswith(("mov", "vmov", "set", "stos")):
        return 0, True
    return 1, True


def positions(e: int, size: int) -> List[str]:
    """The stack positions an access of `size` bytes at entry rsp + e touches."""
    lo, hi = max(e, STACK), e + max(size, 1) - 1
    if hi < STACK:
        return []
    return [f"s{5 + (o - STACK) // 8}" for o in range(lo - (lo - STACK) % 8, hi + 1, 8)]


# the state a block is walked with, and how paths into it meet: True = union, False = intersection
#   wu      written on some path        wi      written on every path
#   kept    crossed a call unwritten, on every path
#   homes_i (slot, register): the slot holds the register's entry value on every path
#   homes_u (slot, register): on some path
#   this    registers holding `this`    vt      registers holding its table
#   slotp   (register, k): slot k of its table          frames  (register, entry rsp + offset)
UNION = (True, False, False, False, True, False, False, False, False)


def _meet(a: Tuple, b: Tuple) -> Tuple:
    return tuple((x | y) if u else (x & y) for x, y, u in zip(a, b, UNION))


def could_take(given: Iterable[str], unset: Optional[int]) -> FrozenSet[str]:
    """The registers a function can take a parameter in, called with `given` written for it alone and position
    `unset` left as an earlier call left it: those of the positions before that one, and of a position given in
    one register not the other; and the positions on the stack before it, where one is unset."""
    by = {POSITION[r]: r for r in given if r in POSITION}
    return frozenset(r for r in PARAMS if (unset is None or POSITION[r] < unset) and by.get(POSITION[r], r) == r) | \
        frozenset(f"s{p}" for p in range(5, unset or 0))


class Walk:
    """One function's walk: what it reads of its parameters."""
    __slots__ = ("definite", "possible", "this_calls", "object_calls", "pointer", "truncated", "cut", "loads")

    def __init__(self):
        self.definite: Dict[str, Tuple[int, Optional[int], bool]] = {}   # name -> (at, via, kept)
        self.loads: Dict[str, Set[Tuple[int, Optional[int]]]] = {}       # a stack position -> its every sure read: (at, via)
        self.possible: Optional[Set[str]] = set()
        self.this_calls: Dict[int, Dict] = {}
        self.object_calls: Dict[int, Dict] = {}         # its own and its callees', on objects of a known class
        self.pointer: Set[str] = set()
        self.truncated = False
        self.cut: Optional[str] = None


def _pass_on(calls: Dict[int, Dict], at: int, site: Dict) -> Dict:
    """Add to `calls` what the call at `at` may pass on; the call's record."""
    have = calls.setdefault(at, {})
    for k, v in site.items():
        have[k] = have.get(k, set()) | v if isinstance(v, set) else v
    return have


def _evidence(old, new):
    """The read kept as a name's evidence: one resting on no kept register first, then the lowest
    address (the same choice whatever order the reads are met in)."""
    if old is None:
        return new
    return min(old, new, key=lambda e: (e[2], e[0], -1 if e[1] is None else e[1]))


class _Block:
    """One block's walk from a state (SlotParams._block_walk): the state as it changes, and what
    the block's instructions read."""

    def __init__(self, st: Tuple, rsp: Optional[int], rec: Walk, fn: int):
        self.fn = fn
        self.wu, self.wi, self.kept, self.homes_i, self.homes_u = (set(x) for x in st[:5])
        self.this, self.vt, self.slotp = set(st[5]), set(st[6]), set(st[7])
        self.frames = dict(st[8])
        self.rsp = rsp
        self.rec = rec
        self.walked = 0
        self.rax: Optional[int] = None                  # a constant rax holds in this block (__chkstk's size)
        self.parts: Dict[Tuple[int, int], Tuple[str, Optional[Tuple]]] = {}   # (home slot, how wide): the parameter saved there in part, its sure read

    def state(self) -> Tuple:
        return (frozenset(self.wu), frozenset(self.wi), frozenset(self.kept), frozenset(self.homes_i),
                frozenset(self.homes_u), frozenset(self.this), frozenset(self.vt), frozenset(self.slotp),
                frozenset(self.frames.items()))

    def frame_of(self, r: str) -> Optional[int]:
        return self.rsp if r == "rsp" else self.frames.get(r)

    def definite(self, name: str, at: int, via: Optional[int] = None, kept: bool = False):
        self.rec.definite[name] = _evidence(self.rec.definite.get(name), (at, via, kept))
        if name not in PARAMS:
            self.rec.loads.setdefault(name, set()).add((at, via))

    def settle(self, e: int = 0, size: int = STACK):
        """What was saved in these bytes of the home slots, in part, is read, for all that is known."""
        for at in [p for p in self.parts if p[0] < e + size and e < p[0] + p[1]]:
            r, sure = self.parts.pop(at)
            if sure is not None:
                self.definite(r, *sure)
            self.rec.possible.add(r)

    def drop(self, regs):
        """Registers written: they no longer hold `this`, its table, a slot or a frame address."""
        self.this.difference_update(regs)
        self.vt.difference_update(regs)
        self.slotp.difference_update({x for x in self.slotp if x[0] in regs})
        for r in [r for r in self.frames if r in regs]:
            del self.frames[r]

    def address_taken(self, e: int):
        """An address at or above the first home slot handed on: the registers saved at and above it
        may be read through it, and the slots written. One in the stack-parameter area, or at a home
        slot holding a saved parameter (va_start, or the parameter passed by address), reaches every
        stack position too; one at a home slot holding none is a local's (MSVC keeps locals there)."""
        floor = e - (e - HOME) % 8 if e < STACK else STACK
        self.rec.possible.update(r for o, r in self.homes_u if o >= floor)
        self.homes_i.difference_update({x for x in self.homes_i if x[0] >= floor})
        if e >= STACK or any(o == floor for o, _r in self.homes_u):
            self.rec.possible.add(ANY_STACK)
            self.wu.add(ANY_STACK)


class SlotParams:
    """What functions read of their parameters (reader: a BindingReader, for its image; fg: a
    FlowGraph; block: a block decoder, vtables.own_blocks in a scan; known: the calls through the table
    of an object known to be of a class, slotcalls.py; passes(function): what each call in it passes and leaves
    unset, SlotCalls.passes)."""

    def __init__(self, reader, fg, block=None, known: Iterable[int] = (), passes=lambda _fn: {}):
        self.pe, self.fg, self.known, self.passes = reader.pe, fg, frozenset(known), passes
        self.base = reader.pe.image_base
        self._block = block or reader._block
        self._decoder = types.SimpleNamespace(_block=self._block)     # registers.clobbers reads blocks so
        self._walks: Dict[int, Dict[int, Walk]] = {}
        self._writes: Dict[int, Dict[int, Optional[FrozenSet[str]]]] = {}
        self._clobbers: Dict = {}
        self._dispatch: Set[int] = set()               # blocks that only jump into a switch's cases
        self._joins: Dict[int, Optional[FrozenSet[int]]] = {}

    def joins(self, fn: int, prim: Optional[int]) -> Optional[FrozenSet[int]]:
        """Every place a jump in fn lands (a switch's cases too): a walk starts a block at each, so
        the paths that fall into one meet the paths that jump there (flowgraph.targets, read
        through this walk's own blocks). None past MAX_BLOCKS blocks."""
        if fn not in self._joins:
            out: Set[int] = set()
            work, seen = [fn], set()
            while work and len(seen) < MAX_BLOCKS:
                pos = work.pop()
                if pos in seen:
                    continue
                seen.add(pos)
                blk = self._block(pos)
                if not blk:
                    continue
                last = blk[-1]
                m = mnemonic(last)
                if m.startswith("j"):
                    t = last.operands[0].imm - self.base if last.operands and last.operands[0].type == X86_OP_IMM \
                        else None
                    if t is not None and (m != "jmp" or self.fg.local(t, prim)):
                        out.add(t)
                    if m in ("ja", "jae"):
                        out.update(self.fg.cases(blk))
                work.extend(self.fg.successors(blk, prim))
            self._joins[fn] = None if any(p not in seen for p in work) else frozenset(out)
        return self._joins[fn]

    # -- what a callee changes --------------------------------------------------------------------
    def seen_writes(self, fn: int) -> FrozenSet[str]:
        """What a call of fn is seen to change (registers.clobbers, every call taken to return), its
        result registers too."""
        return clobbers(self._decoder, self.base, self.fg, _returns, self._clobbers, fn) | RESULT

    def may_write(self, fn: int, depth: int = WRITE_DEPTH) -> Optional[FrozenSet[str]]:
        """Every volatile register fn may write, read whole (None: a part it cannot read, a callee
        past `depth`, longer than WRITE_BUDGET). A result at some depth holds at every greater one."""
        have = self._writes.setdefault(fn, {})
        for d, got in have.items():
            if d == depth or (got is not None and d <= depth):
                return got
        have[depth] = got = self._may_write(fn, depth)
        return got

    def _may_write(self, fn: int, depth: int) -> Optional[FrozenSet[str]]:
        if depth < 0 or not self.pe.is_exec(fn):
            return None
        prim = self.fg.primary(fn)
        out: Set[str] = set()
        work, seen, n = [fn], set(), 0
        while work:
            pos = work.pop()
            if pos in seen:
                continue
            seen.add(pos)
            blk = self._block(pos)
            if not blk:
                return None
            for insn in blk:
                n += 1
                if n > WRITE_BUDGET:
                    return None
                m, ops = mnemonic(insn), insn.operands
                if ends_path(insn, m):
                    break
                if m in ("call", "jmp"):
                    t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
                    if m == "jmp" and t is not None and self.fg.local(t, prim):
                        work.append(t)
                        break
                    if m == "jmp" and t is None and pos in self._dispatch:
                        break                           # a switch: its cases are followed
                    if t is None:
                        out |= VOLATILE
                    else:
                        sub = self.may_write(t, depth - 1)
                        if sub is None:
                            return None
                        out |= sub
                    if m == "jmp":
                        break
                    continue
                out |= effects(insn, m, ops)[1] & VOLATILE
                if m.startswith("j"):
                    work.extend(self._successors(blk, prim))
                    break
            else:
                if blk:                                 # a block cut for length goes on
                    work.append(blk[-1].address - self.base + blk[-1].size)
        return frozenset(out)

    def _successors(self, blk, prim) -> List[int]:
        """Where a conditional jump goes (flowgraph.successors, a switch's cases with its bound check);
        the block after a switch's bound check, which only jumps into the cases, is marked so."""
        got = self.fg.successors(blk, prim)
        last = blk[-1]
        if mnemonic(last) in ("ja", "jae") and self.fg.cases(blk):
            self._dispatch.add(last.address - self.base + last.size)
        return got

    # -- what a function reads ---------------------------------------------------------------------
    def walk(self, fn: int, depth: Optional[int] = None) -> Optional[Walk]:
        """What fn reads of its parameters, its callees walked `depth` calls down (DEPTH; None: depth
        < 0, or no code there). A result nothing cut holds at every greater depth."""
        depth = DEPTH if depth is None else depth
        if depth < 0 or not self.pe.is_exec(fn):
            return None
        have = self._walks.setdefault(fn, {})
        for d, got in have.items():
            if d == depth or (d <= depth and not got.truncated and got.cut is None):
                return got
        have[depth] = got = self._walk(fn, depth)
        return got

    def _walk(self, fn: int, depth: int) -> Walk:
        out = Walk()
        prim = self.fg.primary(fn)
        empty = frozenset()
        init = (empty, empty, empty, empty, empty, frozenset({"rcx"}), empty, empty, empty)
        states: Dict[Tuple[int, Optional[int]], Tuple] = {}
        records: Dict[Tuple[int, Optional[int]], Walk] = {}
        work: List[Tuple[Tuple[int, Optional[int]], Tuple]] = [((fn, 0), init)]
        joins = self.joins(fn, prim)
        if joins is None:
            return _cut(out, f"more than {MAX_BLOCKS} blocks")
        if rewritten(self._block(fn)):
            return _cut(out, "not as a compiler wrote it")
        n = 0
        while work:
            key, st = work.pop()
            old = states.get(key)
            if old is not None:
                st = _meet(old, st)
                if st == old:
                    continue
            states[key] = st
            pos, rsp = key
            blk = self._block(pos)
            if not blk:
                return _cut(out, f"no code at {pos:#x}")
            rec = records[key] = Walk()
            b = _Block(st, rsp, rec, fn)
            work.extend(self._block_walk(prim, depth, blk, pos, b, joins))
            b.settle()
            n += b.walked
            if n > BUDGET:
                return _cut(out, f"longer than {BUDGET} instructions")
        for rec in records.values():
            for name, ev in rec.definite.items():
                out.definite[name] = _evidence(out.definite.get(name), ev)
            for name, those in rec.loads.items():
                out.loads.setdefault(name, set()).update(those)
            out.possible |= rec.possible
            out.pointer |= rec.pointer
            out.truncated = out.truncated or rec.truncated
            for mine, those in ((out.this_calls, rec.this_calls), (out.object_calls, rec.object_calls)):
                for at, site in those.items():
                    _pass_on(mine, at, site)
        out.possible |= set(out.definite)
        return out

    def _block_walk(self, prim, depth, blk, pos, b: _Block, joins) -> List[Tuple[Tuple[int, Optional[int]], Tuple]]:
        """Walk one block; record its reads in b.rec; return its successors with the state at its end.
        A path falling into a place a jump lands goes on there as a block of its own."""
        base = self.base
        for insn in blk:
            m, ops = mnemonic(insn), insn.operands
            at = insn.address - base
            if at != pos and at in joins:
                return [((at, b.rsp), b.state())]
            b.walked += 1
            if ends_path(insn, m):
                return []
            if m in ("call", "jmp"):
                b.settle()
                t = ops[0].imm - base if ops and ops[0].type == X86_OP_IMM else None
                if m == "jmp" and t is not None and self.fg.local(t, prim):
                    return [((t, b.rsp), b.state())]
                if m == "jmp" and t is None and pos in self._dispatch:
                    return []                           # a switch: its cases are walked from its bound check
                if t is None:
                    self._memory(insn, m, ops, at, b)   # call [rsp + 0x50]: a pointer in a stack position
                self._transfer(depth, insn, m, ops, t, at, b)
                if m == "jmp":
                    return []
                continue
            if m.startswith("j"):
                fs = b.state()
                return [((s, b.rsp), fs) for s in self._successors(blk, prim)]
            if m in ("push", "pop"):
                r = reg_name(insn, ops[0].reg) if ops and ops[0].type == X86_OP_REG else None
                if r is None:
                    self._memory(insn, m, ops, at, b)   # push [mem] reads it, pop [mem] writes it
                if m == "push" and r in PARAMS and r not in b.wi:
                    b.rec.possible.add(r)               # saved: read only where it is restored
                if m == "pop" and r is not None:
                    if r == "rax":
                        b.rax = None
                    if r in PARAMS:
                        b.wu.add(r)
                        b.wi.add(r)
                    b.drop({r})
                b.rsp = None if b.rsp is None else b.rsp + (8 if m == "pop" else -8)
                continue
            self._instruction(insn, m, ops, at, b)
        if not blk:
            return []
        return [((blk[-1].address - base + blk[-1].size, b.rsp), b.state())]   # a block cut for length

    @staticmethod
    def _new_rsp(insn, m, ops, b: _Block) -> Optional[int]:
        """rsp after an instruction writing it: moved by a constant (in rax too: `mov eax, size; call
        __chkstk; sub rsp, rax`, the probe leaving rax), or set from a frame address."""
        if m in ("sub", "add") and len(ops) == 2 and b.rsp is not None:
            k = ops[1].imm if ops[1].type == X86_OP_IMM else \
                b.rax if ops[1].type == X86_OP_REG and reg_name(insn, ops[1].reg) == "rax" else None
            if k is not None:
                return b.rsp - k if m == "sub" else b.rsp + k
        if m == "mov" and len(ops) == 2 and ops[1].type == X86_OP_REG:
            return b.frame_of(reg_name(insn, ops[1].reg))
        if m == "lea" and len(ops) == 2 and ops[1].type == X86_OP_MEM and ops[1].mem.base and not ops[1].mem.index:
            fo = b.frame_of(reg_name(insn, ops[1].mem.base))
            return None if fo is None else fo + ops[1].mem.disp
        if m == "leave":                                # mov rsp, rbp; pop rbp
            fo = b.frame_of("rbp")
            return None if fo is None else fo + 8
        return None                                     # and rsp, -16; sub rsp, rcx: not known

    def _instruction(self, insn, m, ops, at, b: _Block):
        """One instruction other than a call, a jump, push or pop."""
        reads, writes, low = effects(insn, m, ops)
        if "rax" in writes:
            b.rax = ops[1].imm & ((1 << (8 * ops[0].size)) - 1) if m == "mov" and len(ops) == 2 \
                and ops[1].type == X86_OP_IMM and ops[0].size in (4, 8) else None
        if "rsp" in writes:
            b.rsp = self._new_rsp(insn, m, ops, b)
            b.drop(writes)
            return
        spilled = self._memory(insn, m, ops, at, b)
        if spilled is not None:
            reads.discard(spilled)
        for r in reads & PARAMS:
            if r not in b.wu:
                b.definite(r, at, None, r in b.kept)
            if r not in b.wi:
                b.rec.possible.add(r)
        b.rec.possible.update(r for r in low & PARAMS if r not in b.wi)
        b.wu |= writes & PARAMS
        b.wi |= writes & PARAMS
        # what the registers written hold now: `this`, its table, a slot of it, an address in the frame
        dst = reg_name(insn, ops[0].reg) if ops and ops[0].type == X86_OP_REG else None
        facts = None
        if dst is not None and len(ops) == 2 and ops[0].size == 8:
            src = ops[1]
            if m == "mov" and src.type == X86_OP_REG:
                s = reg_name(insn, src.reg)
                facts = (s in b.this, s in b.vt, {k for r, k in b.slotp if r == s}, b.frame_of(s))
            elif m == "mov" and src.type == X86_OP_MEM and src.mem.base and not src.mem.index:
                s = reg_name(insn, src.mem.base)
                d = src.mem.disp
                facts = (False, s in b.this and d == 0, {d // 8} if s in b.vt and d >= 0 and d % 8 == 0 else set(),
                         None)
            elif m == "lea" and src.type == X86_OP_MEM and src.mem.base and not src.mem.index:
                fo = b.frame_of(reg_name(insn, src.mem.base))
                facts = (False, False, set(), None if fo is None else fo + src.mem.disp)
        b.drop(writes)
        if facts is not None:
            is_this, is_vt, ks, fo = facts
            if is_this:
                b.this.add(dst)
            if is_vt:
                b.vt.add(dst)
            b.slotp.update((dst, k) for k in ks)
            if fo is not None:
                b.frames[dst] = fo
                if fo >= HOME:
                    b.address_taken(fo)

    @staticmethod
    def _memory(insn, m, ops, at, b: _Block) -> Optional[str]:
        """The instruction's operands in the frame: the home slots and stack positions it reads and
        writes, the addresses of the parameter area it takes. Returns the parameter register it saves
        in its home slot, if it does."""
        spilled = None
        for i, op in enumerate(ops):
            if op.type != X86_OP_MEM or not op.mem.base:
                continue
            base_reg = reg_name(insn, op.mem.base)
            fo = b.frame_of(base_reg)
            how, written = memory_access(m, i)
            if fo is None:
                if base_reg == "rsp" and not op.mem.index:   # rsp lost: any position's
                    if how:
                        b.rec.possible.add(ANY_STACK)
                    if written:
                        b.wu.add(ANY_STACK)
                        b.homes_i.clear()
                continue
            if op.mem.index:
                continue                                # a local array's element (PREMISE)
            e = fo + op.mem.disp
            if m == "lea":
                if e >= HOME:
                    b.address_taken(e)
                continue
            size = op.size or 8
            if HOME <= e < STACK:
                over = {(o, r) for o, r in b.homes_u if o < e + size and e < o + 8}
                if how:
                    b.settle(e, size)
                    for o, r in over:
                        if how == 2 and (o, r) in b.homes_i:
                            b.definite(r, at)           # its home slot read back
                        b.rec.possible.add(r)
                if written:
                    b.homes_i.difference_update(over)
                    b.homes_u.difference_update(over)
                    b.parts = {p: r for p, r in b.parts.items() if p[0] < e or p[0] + p[1] > e + size}
                    src = reg_name(insn, ops[1].reg) if i == 0 and len(ops) == 2 and ops[1].type == X86_OP_REG \
                        and m in SPILLS else None
                    if src in INT_PARAMS and size == 8 and src not in b.wi and (e - HOME) % 8 == 0:
                        spilled = src                   # saved in its home slot: read where it is read back
                        if src not in b.wu:
                            b.homes_i.add((e, src))
                        b.homes_u.add((e, src))
                    elif src in PARAMS and src not in b.wi:
                        spilled, b.parts[e, size] = src, (src, None if src in b.wu else (at, None, src in b.kept))
            for p in positions(e, size):
                if how and p not in b.wi:
                    b.rec.possible.add(p)
                if how == 2 and p not in b.wu and ANY_STACK not in b.wu:
                    b.definite(p, at)
                if written:
                    b.wu.add(p)
                    b.wi.add(p)
        return spilled

    def _transfer(self, depth, insn, m, ops, t, at, b: _Block):
        """A call or a jump to another function: what it passes on, and (a call) what it changes."""
        entry_d = PARAMS - b.wu                         # its entry value on every path
        entry_m = PARAMS - b.wi                         # on some path
        tail = m == "jmp"
        stack = tail and b.rsp in (0, None)             # the callee's stack positions are this one's
        rec = b.rec
        slot = None
        if t is None and ops and ops[0].type == X86_OP_MEM and ops[0].mem.base and not ops[0].mem.index \
                and ops[0].mem.disp >= 0 and ops[0].mem.disp % 8 == 0 and reg_name(insn, ops[0].mem.base) in b.vt:
            slot = ops[0].mem.disp // 8                 # call [table + 8k]: this's own table
        elif t is None and ops and ops[0].type == X86_OP_REG:
            ks = sorted(k for x, k in b.slotp if x == reg_name(insn, ops[0].reg))
            slot = ks[0] if len(ks) == 1 else None
        known = imports.documented(self.pe, insn, at) if t is None and slot is None else None
        if t is None and known is None and (entry_m or stack):      # what this call itself shows it does not take
            given, unset = self.passes(b.fn).get(at, ({}, None))
            can = could_take(given, unset)
            entry_d, entry_m = entry_d & can, entry_m & can
            stack = stack and (unset is None or unset > 5)      # its list ends before that position
        wu, wi = {x for x in b.wu if x.startswith("s")} | ({ANY_STACK} if b.rsp is None else set()), \
            {x for x in b.wi if x.startswith("s")}      # the stack positions written before it
        here = {"definite": set(entry_d), "possible": set(entry_m), "kept": entry_d & b.kept,
                **({"stack_wu": wu, "stack_wi": wi} if stack else {})}
        if slot is not None:
            _pass_on(rec.this_calls, at, {"slot": slot, "tail": tail, **here})
        elif t is None and known is None and at in self.known:      # an object of a class known otherwise
            _pass_on(rec.object_calls, at, here)
        elif known is not None:                         # an import: its documented parameters, no more
            for name in known.regs & entry_d:
                b.definite(name, at, None, name in b.kept)
            rec.possible |= known.regs & entry_m
            if stack and known.stack:
                rec.possible.add(ANY_STACK)
        elif t is None:
            rec.pointer |= entry_m
            rec.possible |= entry_m
            if stack:
                rec.possible.add(ANY_STACK)
        else:
            need = bool(entry_m) or stack
            sub = self.walk(t, depth - 1) if need and depth > 0 else None
            if need and (sub is None or sub.truncated or sub.cut is not None):
                rec.truncated = True
            if sub is not None:
                for name, (_at, _via, k) in sub.definite.items():
                    if name in entry_d:
                        b.definite(name, at, t, k or name in b.kept)
                    elif tail and b.rsp == 0 and name.startswith("s") and name not in b.wu \
                            and ANY_STACK not in b.wu:
                        b.definite(name, at, t, k)
            if need and (sub is None or sub.possible is None):
                rec.possible |= entry_m
                if stack:
                    rec.possible.add(ANY_STACK)
            elif need:
                handed = set(sub.possible)              # and what it hands its own object's table
                for a, c in list(sub.this_calls.items()) + list(sub.object_calls.items()):
                    if a in self.known:
                        on = {"definite": c["definite"] & entry_d, "possible": c["possible"] & entry_m,
                              "kept": (c["kept"] | b.kept) & entry_d,
                              **({"stack_wu": c["stack_wu"] | wu, "stack_wi": c["stack_wi"] | wi} if stack and "stack_wu" in c else {})}
                        if on["possible"] or "stack_wu" in on:
                            _pass_on(rec.object_calls, a, on)
                    else:
                        handed |= c["possible"] | ({ANY_STACK} if "stack_wu" in c else set())
                rec.possible |= handed & entry_m
                if stack:
                    rec.possible.update(x for x in handed if x.startswith("s") and (x == ANY_STACK or x not in b.wi))
        if tail:
            return
        # a call: what the callee changes. The definite side drops what it may write, read whole
        # (through a pointer, or not read whole: every volatile register); the possible side what it
        # is seen to write (registers.clobbers), every volatile register after a call through a pointer.
        mw = self.may_write(t) if t is not None and slot is None else None
        changed = VOLATILE if mw is None else (mw | RESULT)
        if mw is None or "rax" in mw:
            b.rax = None                                # a callee read whole that never writes rax leaves it
        b.kept |= entry_d - changed
        b.wu |= changed & PARAMS
        b.wi |= (self.seen_writes(t) if t is not None and slot is None else VOLATILE) & PARAMS
        b.drop(changed)

    # -- the record ------------------------------------------------------------------------------
    def record(self, fn: int, loaded=None) -> Dict:
        """fn's walk as arguments.json's slot_params holds it; loaded(at): the uses of what the instruction there loads
        (CallSites.loaded), for the types of the stack positions."""
        w = self.walk(fn)
        if w is None:
            w = _cut(Walk(), "no code")
        out = to_json(w)
        if w.loads and loaded is not None:
            out["stack"] = {name: stack_type([loaded(at) for at in sorted(self.reads_of(fn, name))]) for name in order(w.loads)}
        return out

    def unread(self, fn: int) -> FrozenSet[str]:
        """The parameter registers fn surely does not read, whatever calls it, nor hands on to a call through a pointer or a table: none where
        its code is not read whole."""
        w = self.walk(fn)
        if w is None or w.possible is None:
            return frozenset()
        on = {r for site in (*w.this_calls.values(), *w.object_calls.values()) for v in site.values() if isinstance(v, (set, frozenset)) for r in v}
        return PARAMS - w.possible - on

    def reads_of(self, fn: int, name: str) -> Set[int]:
        """The instructions that surely load a stack position of fn's: its own, and those of the functions it jumps to at the end."""
        out, todo, seen = set(), [fn], set()
        while todo:
            f = todo.pop()
            if f not in seen:
                seen.add(f)
                w = self.walk(f)
                out |= {at for at, via in (w.loads if w is not None else {}).get(name, ()) if via is None}
                todo += [via for _at, via in (w.loads if w is not None else {}).get(name, ()) if via is not None]
        return out


def stack_type(loads: List[Tuple[str, List[Tuple], int]]) -> List:
    """[the C type the loads of one stack position prove together, or None; the widest]: each (what it is loaded into, "xmm" or "mem"; the
    uses of the value; how wide). A float moved by an integer register shows none, so the others say what it is."""
    found = {returns.c_type(kind, [u for k, ev, _w in loads if k == kind for u in ev]) for kind in {k for k, _ev, _w in loads}} - {None}
    return [found.pop() if len(found) == 1 else None, max((w for _k, _ev, w in loads), default=8)]


def _returns(_t: int) -> bool:
    """For registers.clobbers: no call is taken to end its path."""
    return False


def _cut(out: Walk, why: str) -> Walk:
    """A walk not read whole, its records never collected: nothing definite (a block's last walk may
    not have met every path), nothing possible."""
    out.possible, out.cut = None, why
    return out


def order(names: Iterable[str]) -> List[str]:
    """Registers first (rdx, r8, r9, xmm1 to xmm3), then the stack positions in order, then s*."""
    def key(x):
        if x in POSITION:
            return (0, x.startswith("xmm"), POSITION[x])
        return (2, 0, 0) if x == ANY_STACK else (1, 0, int(x[1:]))
    return sorted(names, key=key)


def to_json(w: Walk) -> Dict:
    """A walk as arguments.json's slot_params holds it: each definite read's instruction (the callee
    it reads it through, whether it rests on a register a callee keeps), the possible reads (null:
    not read whole), the calls through this's table (each with what it may pass on), the registers
    handed to another pointer, whether a callee was cut, and why the function's own code was not
    read whole."""
    out: Dict = {"definite": {}}
    for name in order(w.definite):
        at, via, k = w.definite[name]
        ev: Dict = {"at": f"{at:#x}"}
        if via is not None:
            ev["via"] = f"{via:#x}"
        if k:
            ev["kept"] = True
        out["definite"][name] = ev
    out["possible"] = None if w.possible is None else order(w.possible)
    def row(at: int, c: Dict) -> Dict:
        got = {"at": f"{at:#x}", **{k: c[k] for k in ("slot", "tail") if k in c},
               **{k: order(c[k]) for k in ("definite", "possible", "kept")}}
        if "stack_wu" in c:                             # a tail jump at the entry rsp: the stack passes on
            got["stack_written"], got["stack_written_every"] = order(c["stack_wu"]), order(c["stack_wi"])
        return got
    out["this_calls"] = [row(at, c) for at, c in sorted(w.this_calls.items())]
    if w.object_calls:
        out["object_calls"] = [row(at, c) for at, c in sorted(w.object_calls.items())]
    out["pointer"] = order(w.pointer)
    out["truncated"] = w.truncated
    if w.cut is not None:
        out["cut"] = w.cut
    return out


def table_functions(classes: List[Dict]) -> List[int]:
    """Every function of every resolved class table, by address."""
    return sorted({int(f, 16) for c in classes if (c.get("vtable") or {}).get("status") == "resolved"
                   for f in c["vtable"]["slots"]})


def read(reader, fg, classes: List[Dict], known: Iterable[int] = (), passes=lambda _fn: {}, loaded=None) -> Dict:
    """arguments.json's slot_params: every function of every resolved class table, walked DEPTH
    calls down through a block cache of its own (known: slot_calls' sites; passes: SlotCalls.passes; loaded:
    CallSites.loaded)."""
    sp = SlotParams(reader, fg, own_blocks(reader), known, passes)
    return {"depth": DEPTH, "functions": {f"{f:#x}": sp.record(f, loaded) for f in table_functions(classes)}}


Entry = Tuple[str, int]             # (class, slot): an entry of a class's table
EVERY = PARAMS | {ANY_STACK}


class Takes(NamedTuple):
    """What a slot's calls and its functions show together: `sure`, positions it has; `may`, those it can have;
    `whole`, whether `sure` is all of them."""
    sure: FrozenSet[str] = frozenset()
    may: FrozenSet[str] = EVERY
    whole: bool = False


def resolve(functions: Dict[str, Dict], classes: List[Dict],
            targets: Dict[str, Tuple[List[Entry], Takes]] = types.MappingProxyType({}),
            lists: Dict[Entry, Takes] = types.MappingProxyType({})) -> Dict[Entry, Dict]:
    """(class, slot) -> what the function in that slot of the class's table reads, run on an object
    of the class: {"function", "definite": {name: kept}, "possible": a set (None: not read whole),
    "truncated"}. Its calls through this's table reach the slots of the same table, each register
    (and, at a tail jump at the entry rsp, each stack position) passed on where it still holds its
    entry value: the least fixpoint over every class and slot, so a cycle of such calls adds nothing
    of its own. A slot the table does not have leaves the call a pointer's. A call on another object
    (`object_calls`) reaches the entries `targets` gives for it, in the tables of every class the object may
    be of, and takes what the calls of that slot of such an object show; without either it is a pointer's. What
    is known of an entry's slot (`lists`) holds whatever its functions may seem to read."""
    out: Dict[Tuple[str, int], Dict] = {}
    for c in classes:
        if (c.get("vtable") or {}).get("status") != "resolved":
            continue
        for i, f in enumerate(c["vtable"]["slots"]):
            rec = functions.get(f)
            out[(c["name"], i)] = {
                "function": f,
                "definite": {n: bool(ev.get("kept")) for n, ev in (rec or {}).get("definite", {}).items()},
                "possible": None if rec is None or rec["possible"] is None else set(rec["possible"]),
                "truncated": rec is None or rec["truncated"] or "cut" in rec}
    unknown = Takes()

    def takes(entries: List[Entry], shown: Takes) -> Tuple[Dict[str, bool], Set[str], bool]:
        """What a call of the entries takes of what it is passed: (definite, possible, truncated)."""
        sure = dict.fromkeys(shown.sure, False)
        may: Set[str] = set() if entries else set(shown.may)
        cut = False
        for e in entries:
            slot, node = lists.get(e), out[e]
            for n, kept in node["definite"].items():
                sure[n] = sure.get(n, True) and kept
            reads = EVERY if node["possible"] is None else node["possible"]
            if slot is not None:
                sure.update(dict.fromkeys(slot.sure, False))
                reads = slot.sure if slot.whole else within(reads, slot.may)
            may.update(reads)
            cut = cut or (node["truncated"] and not (slot is not None and slot.whole))
        return sure, within(may, shown.may), cut

    changed = True
    while changed:
        changed = False
        for (c, _i), node in out.items():
            rec = functions.get(node["function"]) or {}
            for site, (entries, shown) in [(s, ([(c, s["slot"])], unknown)) for s in rec.get("this_calls", [])] + \
                    [(s, targets.get(s["at"], ([], unknown))) for s in rec.get("object_calls", [])]:
                stack = "stack_written" in site
                entries = [e for e in entries if e in out]
                if not entries and shown == unknown:    # no such slot: a call through a pointer
                    add = set(site["possible"]) | ({ANY_STACK} if stack else set())
                    if node["possible"] is not None and not add <= node["possible"]:
                        node["possible"] |= add
                        changed = True
                    continue
                sure, may, cut = takes(entries, shown)
                for name, kept in sure.items():
                    if name in PARAMS and name in site["definite"]:
                        kept = kept or name in site["kept"]
                    elif not (name not in PARAMS and stack and ANY_STACK not in site["stack_written"]
                              and name not in site["stack_written"]):
                        continue
                    have = node["definite"].get(name)
                    if have is None or (have and not kept):
                        node["definite"][name] = kept
                        changed = True
                if node["possible"] is not None:
                    add = may & set(site["possible"])
                    if stack:
                        add |= {x for x in may if x.startswith("s")
                                and (x == ANY_STACK or x not in site["stack_written_every"])}
                    if not add <= node["possible"]:
                        node["possible"] |= add
                        changed = True
                if cut and not node["truncated"]:
                    node["truncated"] = True
                    changed = True
    return out


def within(names: Iterable[str], may: FrozenSet[str]) -> Set[str]:
    """Those of the names a slot can take: one on the stack where it can take any there; for any on the stack, each it can take."""
    names = set(names)
    return {n for n in names if n in may or n not in PARAMS and ANY_STACK in may} | {n for n in may if n not in PARAMS and ANY_STACK in names}


def compare(a: Dict, a_classes: List[Dict], b: Dict, b_classes: List[Dict]) -> List[str]:
    """What two builds' slot_params must agree on, resolved per class and slot (no addresses): the
    names each function surely reads. The same source reads the same parameters, and both builds'
    walks find them (measured 2026-12-20: 0 of the 16,928 classes' slots differ). What a function may
    read is an upper bound of each build's own code, which differs: GOG's CPlayerObj 0x68 and 0x69
    reach its logger (0x19EBAC4) and an import call nine calls down, which Steam's code does not
    call; GOG's 0x1AD41A8 copies rdx into r9 (and calls a helper Steam's 0x1AB32AC inlines), so only
    on Steam does the chain under AINodeAbstract's 0x11 and 0x28 reach a call through another
    object's table with r9 unwritten. Nor need a walk be cut alike, where one build calls helpers
    the other inlines."""
    ra, rb = resolve(a["functions"], a_classes), resolve(b["functions"], b_classes)
    out = []
    for key in sorted(set(ra) | set(rb)):
        x, y = ra.get(key), rb.get(key)
        where = f"{key[0]} slot {key[1]:#x}"
        if x is None or y is None:
            out.append(f"{where}: in one build only")
        elif set(x["definite"]) != set(y["definite"]):
            out.append(f"{where}: reads {', '.join(order(x['definite'])) or 'nothing'} / "
                       f"{', '.join(order(y['definite'])) or 'nothing'}")
    return out
