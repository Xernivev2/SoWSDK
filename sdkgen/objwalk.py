# SPDX-License-Identifier: MIT
"""What a function does with the objects its parameters lead to, itself and through every function it hands
them, or a value read from them, to (roadmap 3.13 and 3.14; fields.py decides what the uses prove).

A PLACE is a path from an object: (8,) the field at +8, (8, 0x10) the field at +0x10 of what the pointer at
+8 leads to. A VALUE a register or a frame slot holds is (root, path, moved, width, guards): what lies at that
path from the root, `moved` bytes added to it; the empty path is the root itself (a parameter, as it came).
Memory at such a value plus a displacement is the place one step further. A function is walked once, its four
register parameters as roots, and `Reach` puts the places of what it calls onto the caller's: a callee handed
`this + 0x40` that writes a float at its own +8 writes the object's +0x48, whatever either function is.

GUARDS. Engine code asks an object for its class and goes on as that class's: it walks the object's ClassDef
chain ([[obj + 0x78]], then the parent at +8) up to one record, calls a helper that does and returns 1 or the
object, asks a virtual function for a number and compares it, or compares its table, or one entry of it, with an
address (the compiler's guess at a virtual call's target, whose code follows inline). What it does then holds of
objects of that class only. A guard is such a condition on one object: (IS, object, record), (SAYS, object, slot
offset, numbers, whether it is one of them) or (HOLDS, object, slot offset or None for the table itself, address);
every use and call keeps those its path stands under. `Reach` weighs them against the
classes the object can be: under one that none meets the code never runs for it, under one that only classes
below meet the object is theirs. Of an object whose class is not known nothing is taken from under a guard.

BESIDE. One kind of guard is on no class: where a field was compared with a constant other than 0, what lies
beside it may be a union's part, of this kind only then (a variant's tag; a string's capacity, which says whether its
text lies in place). A use of a place under a compare of another within NEAR bytes is told apart by a "?".

SETTINGS (roadmap 3.15). What a getter of a database record returns (`settings`: getters.py's functions) is followed
as it came, through the registers, the frame and the calls it is handed to in one of the four integer or the
first four float registers. Beside the use a store is, one that is no constant's says what it puts there: `set
Models.Bundle`, a setting as wide as the store (an int's or an enum's lowest bytes too), or `set`, anything else.
Where two paths meet, a setting on one and a constant on the other are the setting and its default. `set` by a function
that puts nothing in what rcx leads to but constants and the same places of what rdx leads to is told apart, `set copy
0x12` (its address): what lay there in an object of the same type, where the function writes the whole of one (growing.py).

CATEGORIES (roadmap 3.21). The database's records lie in arrays, one of each category, whose address the game keeps in a global of its own.
What a function finds in the array of a category's, itself or through one that looks there for it (`looks`: categories.py), is a record of
that category wherever it is stored or handed on, as a setting's value is: `set [Quest/Quests]`.
"""

from __future__ import annotations

import re
import types
from typing import Dict, FrozenSet, Iterable, List, Mapping, NamedTuple, Optional, Set, Tuple

from capstone import CS_AC_READ, CS_AC_WRITE
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from . import arrays, growing
from .argvalues import compare_use, flags_read
from .database import CATEGORY as LAID, RECORD
from .imports import slot_of
from .registers import VOLATILE, clobbers
from .vtables import _norm, mnemonic

BUDGET = 60000                    # instructions one walk reads
SHORT = 200                       # ... and the longest function that is asked what smart pointer it moves (GOG: 3,080 of the 3,099 that move one)
DEEP = 2                          # steps of the longest place kept
FAR = DEEP + 2                    # and of the longest value followed: an object's ClassDef lies two steps on
CALLS = 100                       # calls deep, from a class's own function: a walk ends by itself long before
CLASS_INFO = 0x78                 # BaseClass::m_pClassInfo, whose first qword is the ClassDef
PARAMS = ("rcx", "rdx", "r8", "r9")
HOME = 0x20                       # the callee's to write, above the return address

SINGLE = frozenset({"movss", "addss", "subss", "mulss", "divss", "minss", "maxss", "sqrtss", "comiss", "ucomiss", "cvtss2sd",
                    "cvttss2si", "cvtss2si", "roundss", "rcpss", "rsqrtss", "cmpss", "insertps"})
DOUBLE = frozenset({"addsd", "subsd", "mulsd", "divsd", "minsd", "maxsd", "sqrtsd", "comisd", "ucomisd", "cvtsd2ss",
                    "cvttsd2si", "cvtsd2si", "roundsd"})
PACKED = frozenset({"addps", "subps", "mulps", "divps", "minps", "maxps", "sqrtps", "shufps", "dpps", "cmpps", "rcpps",
                    "rsqrtps", "cvttps2dq", "haddps"})
MASKED = re.compile(r"cmp(?:eq|lt|le|unord|neq|nlt|nle|ord)([sp][sd])$")      # cmpss and its kin, by their predicate
FROM_INT = frozenset({"cvtsi2ss", "cvtsi2sd", "cvtdq2ps", "cvtdq2pd"})
SIGNED = frozenset({"movsx", "movsxd", "sar", "idiv"})
UNSIGNED = frozenset({"shr", "div", "mul"})
BITS = frozenset({"and", "or", "xor", "bt", "bts", "btr", "btc", "not"})
INTEGER = frozenset({"add", "sub", "inc", "dec", "adc", "sbb", "shl", "imul", "xadd", "cmpxchg", "lea"})
COMPARE = frozenset({"cmp", "test"})
MOVES = frozenset({"mov", "movzx", "movd"})
COPIES = frozenset({"movss", "movsd", "movaps", "movups", "movapd", "movdqa", "movdqu"})     # of an xmm register, or its low part
ROWS = re.compile(r"(?:rep\w* )?(?:movs|stos|lods|scas|cmps)[bwdq]$|prefetch")  # one element of a row, or none
# roots that are no parameter: a frame address, a constant, an address in the image, the number a virtual
# function of an object returned (SLOT, object, its slot's offset), a yes or no (TRUTH, the guards a helper's yes
# stands under), a field's number with a constant added (TAG, the field's object, its offset), a number of the image's
# own read-only data, a setting's value (SETTING, its name), what the function was handed in xmm<i> (GIVEN, 4 + i), and how far the end of a row of
# elements is from its start, two addresses side by side (SPAN, the first's place, 0), the high half of that times a number (SPAN, the place, the number),
# or such a number itself (SPAN, None, it): on the way to how many elements there are (`_span`), and a category of the database (KEPT, its name),
# whose records are values (SETTING, "[its name]"), and what the function a tail jump goes to returns, handed a parameter of this one's
# as its first (ENDS, that function, the parameter's number)
FRAME, NUM, IMAGE, SLOT, TRUTH, TAG = "frame", "num", "image", "slot", "truth", "tag"
CONST, SETTING, GIVEN, SPAN, ASKED, KEPT, ENDS = "const", "setting", "given", "span", "asked", "kept", "ends"
SET = "set"                       # the use of storing what is no constant; "set X": the setting X; within a walk "set <i>": the
                                  # function's own parameter i (0 to 3 in the integer registers, 4 to 7 in xmm0 to xmm3)
OWN = "own "                      # the use of storing a parameter's own value, by its number: an address where it was given one
IS, SAYS, HOLDS, DEF = "is", "says", "holds", "def"     # DEF: an IS whose object is not known yet, on the ClassDef pointer itself
BESIDE = "beside"                 # a field was compared with a constant other than 0: (BESIDE, object, its offset, the way taken)
NEAR = 0x20                       # how far a union's tag lies from what it tells the kind of
ORDERS = frozenset({"ja", "jae", "jb", "jbe", "jg", "jge", "jl", "jle"})
NONE: FrozenSet = frozenset()


def num(k: int) -> Tuple:
    return NUM, (), k, 8, NONE


def of_object(v: Optional[Tuple]) -> bool:
    """A value that leads from a parameter."""
    return v is not None and isinstance(v[0], int)


def own(v: Optional[Tuple]) -> bool:
    """A parameter as it came."""
    return v is not None and v[0] in range(len(PARAMS)) and v[1:4] == ((), 0, 8)


def made_here(v: Optional[Tuple]) -> bool:
    """The address of an object the function makes, or meets as one."""
    return of_object(v) and v[0] >= len(PARAMS) and v[1:4] == ((), 0, 8)


class Maker(NamedTuple):
    """A function that makes an object for its caller: how long, the address where it asks for the memory, the number of the parameter that
    points to where it leaves the object's address (`make(&p)`), None where it leaves it nowhere, and whether it returns it (or has it in rax still)."""
    size: Optional[int]
    at: int
    into: Optional[int] = None
    back: bool = True


class Looks(NamedTuple):
    """How the code finds records (categories.py). kept: {a global: the category it holds}; finders: {a function that returns a record of a category's, or
    null: (the number of its parameter, the way from there to where that category's records lie)}."""
    kept: Mapping[int, str] = types.MappingProxyType({})
    finders: Mapping[int, Tuple[int, Tuple]] = types.MappingProxyType({})


def record_of(category: str) -> Tuple:
    """A record of the category, which one is not known."""
    return (SETTING, f"[{category}]"), (), 0, 8, NONE


def is_record(v: Optional[Tuple]) -> bool:
    return v is not None and isinstance(v[0], tuple) and v[0][0] == SETTING and v[0][1].startswith("[")


class Walk:
    """One function's own part. uses: {(root, path, guards): {(use, width): address}}, the path empty for a use
    of the parameter's own value; calls: {(function, the value in each parameter register, guards, told)}, `told` the settings
    and the function's own parameters handed on as they came, by position as in "set <i>", () for none; checks: the
    objects whose class it asks, {(root, path, moved): the ClassDef records it asks for}; images: {(root, path, guards): the addresses in the image
    stored there}, a class's table among them; through: {(root, a table's path, guards): the calls through that table on
    its object, (slot, address, size, whether a tail jump)}; returns: [(rax, guards)] at each ret; copied: {(offset, width) of each
    store into what rcx leads to: whether it puts a constant there or the same place of what rdx leads to}; news: [(how many bytes, or None, address, None
    or (the function called here that makes and returns it, the address there))] of each object made here, whose root is 4 and its place on; built: {such a root: {(function, address)}}, the calls handed it as `this`, but
    another module's; born: {(root, path, guards):
    the roots of the objects, new or a parameter's, whose address is stored there}; mixed: the parameters that lead to a place where something else is
    stored that is not 0; left {a parameter: the values, or None for one not known, stored where it points, 0 aside}; `cut`: longer than BUDGET."""
    __slots__ = ("uses", "calls", "checks", "images", "through", "returns", "copied", "news", "built", "born", "mixed", "left", "cut")

    def __init__(self):
        self.uses: Dict[Tuple, Dict[Tuple[str, int], int]] = {}
        self.calls: Dict[Tuple, int] = {}
        self.checks: Dict[Tuple, Set[int]] = {}
        self.images: Dict[Tuple, Set[int]] = {}
        self.through: Dict[Tuple, Set[Tuple[int, int, int, bool]]] = {}
        self.returns: List[Tuple] = []
        self.copied: Dict[Tuple[int, int], bool] = {}
        self.news: List[Tuple[Optional[int], int, Optional[Tuple[int, int]]]] = []
        self.built: Dict[int, Set[Tuple[int, int]]] = {}
        self.born: Dict[Tuple, Set[int]] = {}
        self.mixed: Set[int] = set()
        self.left: Dict[int, Set[Optional[Tuple]]] = {}
        self.cut = False

    def use(self, v: Tuple, guards: FrozenSet, kind: str, width: int, at: int):
        """A use of the value v itself, at its place."""
        have = self.uses.setdefault((v[0], v[1], about(guards | v[4], v[0], v[1][:-1])), {})
        have[(kind, width)] = min(at, have.get((kind, width), at))

    def asks(self, guards: Iterable[Tuple]):
        """The objects guards ask for their class."""
        for g in guards:
            if g[0] == IS:
                self.checks.setdefault(g[1], set()).add(g[2])


def about(guards: Iterable[Tuple], root: int, path: Tuple) -> FrozenSet:
    """The guards on the objects a path leads through, the root's first."""
    return frozenset(g for g in guards if g[0] != DEF and g[1][0] == root and g[1][1] == path[:len(g[1][1])])


def of_class(root: int, path: Tuple, record: int) -> Tuple:
    """The guard `the ClassDef at this place is the record, or has it above`."""
    if path[-2:] == (CLASS_INFO, 0):
        return IS, (root, path[:-2], 0), record
    return DEF, (root, path, 0), record


def told(v: Optional[Tuple]) -> Optional[Tuple]:
    """A value that says where it is from: (SETTING, name, width), or the function's own parameter as it came (GIVEN, i)."""
    if v is None or v[1] or v[2]:
        return None
    if isinstance(v[0], int):
        return (GIVEN, v[0]) if v[0] < len(PARAMS) else None
    return v[0] + (v[3],) if isinstance(v[0], tuple) and v[0][0] == SETTING else v[0] if isinstance(v[0], tuple) and v[0][0] == GIVEN else None


def fits(width: int, size: int) -> bool:
    """Whether a store of `size` bytes stores a setting's value, `width` bytes wide: whole, or a number's lowest bytes."""
    return size == width or size < width == 4


def spans(v: Optional[Tuple]) -> Tuple:
    """(the place, the number) of a SPAN, (None, None) of any other value."""
    return v[0][1:] if v is not None and isinstance(v[0], tuple) and v[0][0] == SPAN else (None, None)


def _alike(insn, m: str, after) -> bool:
    """A difference of 8 bytes that is only asked whether it is 0: a part of an inlined memcmp, which compares several fields at once (`a == b` of one
    is a cmp)."""
    a = insn.operands[0]
    if m != "sub" or a.type != X86_OP_REG or a.size != 8 or insn.operands[1].type == X86_OP_IMM:
        return False
    if after and mnemonic(after[0]) in ("jne", "je"):
        return True
    name = _norm(insn.reg_name(a.reg))
    reads = next((x for x in after or () if name in {_norm(x.reg_name(r)) for r in x.regs_access()[0]}), None)
    return reads is not None and mnemonic(reads) == "test" and all(op.type == X86_OP_REG and op.reg == a.reg for op in reads.operands)


def step(v: Tuple, disp: int, width: int) -> Tuple:
    """The value at [v + disp]."""
    return v[0], v[1] + (v[2] + disp,), 0, width, v[4]


def beside(v: Tuple, equal: bool = True) -> FrozenSet:
    """The guard of a compare with a constant other than 0 of the value of the field v, where it is equal or not."""
    return frozenset({(BESIDE, (v[0], v[1][:-1], 0), v[1][-1], equal)})


def constant(k: int, size: int) -> str:
    """What storing the constant says; of a wider one, which of its bytes are neither 0 nor 1 (`constant@3`), for the
    others may set flags."""
    each = (k & (1 << 8 * size) - 1).to_bytes(size, "little")
    if not any(each):
        return "clear"
    other = "".join(str(i) for i, b in enumerate(each) if b > 1)
    return ("one" if size == 1 else "ones") if not other else "constant" if size == 1 else f"constant@{other}"


def meet(a: Dict, ga: FrozenSet, b: Dict, gb: FrozenSet) -> Tuple[Dict, FrozenSet]:
    """What holds where two paths meet: what both hold, and a value one holds where the other holds 0, a null
    pointer or a default (what is done with it then is done with the value on that path, under what it knew)."""
    g, out = ga & gb, {}
    for k, x in a.items():
        y = b.get(k)
        if y is None:
            continue
        if x == y:
            out[k] = x
        elif x[:4] == y[:4]:
            out[k] = x[:4] + (x[4] & y[4],)
        elif x[:3] == (NUM, (), 0) and of_object(y):
            out[k] = y[:4] + (y[4] | (gb - g),)
        elif y[:3] == (NUM, (), 0) and of_object(x):
            out[k] = x[:4] + (x[4] | (ga - g),)
        else:
            for one, other in ((x, y), (y, x)):
                if isinstance(one[0], tuple) and one[0][0] in (SETTING, KEPT) and other[0] in (NUM, CONST, IMAGE):
                    out[k] = one
    return out, g


def _order(after, constant: bool) -> str:
    """What a compare says of a number: the order the flags are read in, or that it is compared at all. The unsigned
    order against a constant is a number's of either sign (`0 <= x && x < 5` and a switch are written so)."""
    order = flags_read(after) or "equal"
    return "integer" if constant and order == "unsigned" else order


def _masked(m: str, size: int, imm: Optional[int]) -> str:
    """`bits`, or for a byte that is flipped, or combined with another value, `joined`: a flag is written so too
    (`b = !b`, `b |= other`)."""
    return "joined" if size == 1 and (m == "not" or m in ("and", "or", "xor") and (imm is None or m == "xor" and imm == 1)) else "bits"


class ObjWalks:
    """The walks of functions (reader: a BindingReader, for its image; fg: a FlowGraph; ends(t): a call of t
    never returns; settings: {a getter: (its setting's name, the register it returns in, how wide)}; indexed(t), built(t): inplace.py's
    Indexers and Builders)."""

    record = Walk                                       # what a walk is written into
    most: Optional[int] = None                          # the instructions one reads at most (None: BUDGET)

    def __init__(self, reader, fg, ends=lambda _t: False, block=None, records=frozenset(), settings=types.MappingProxyType({}),
                 indexed=lambda _t: None, built=lambda _t: False, news: FrozenSet[int] = frozenset(),
                 makers: Mapping[int, Maker] = types.MappingProxyType({}), looks: Looks = Looks()):
        self.indexed, self.built, self.news, self.makers, self.looks = indexed, built, news, makers, looks
        self._doing: Set[int] = set()
        self._reader, self._still = reader, None
        self.pe, self.fg, self.ends, self.records = reader.pe, fg, ends, records
        self.base = reader.pe.image_base
        self._block = block or reader._block
        self._decoder = types.SimpleNamespace(_block=self._block)
        self._clobbers: Dict = {}
        self.settings = settings
        self.walks: Dict[int, Walk] = {}
        self._helpers: Dict[int, Optional[Tuple]] = {}

    def walk(self, fn: int) -> Walk:
        if fn not in self.walks:
            self._doing.add(fn)
            self.walks[fn] = w = self._walk(fn)
            for at, asked in growing.freed(w.uses, w.calls).items():
                w.uses.setdefault(at, {})[growing.FREES, 0] = asked
            self._doing.discard(fn)
        return self.walks[fn]

    def itself(self, fn: int, i: int = 0, through: Tuple[int, ...] = ()) -> bool:
        """A call of fn returns its first parameter (or the i-th on) as it came: a constructor does. PREMISE: none calls itself, through others or not.
        through: the functions whose jumps at their ends led to it."""
        if fn in self._doing or fn in through or not self.pe.is_exec(fn):
            return False

        def it(v) -> bool:
            if v is not None and isinstance(v[0], tuple) and v[0][0] == ENDS:
                return v[0][2] == i and self.itself(v[0][1], 0, (*through, fn))
            return v is not None and v[:4] == (i, (), 0, 8)
        rets = self.walk(fn).returns
        return bool(rets) and all(it(v) for v, _g in rets)

    def _ours(self, fn: int) -> bool:
        """It is no jump through an import slot, to another module's function: memset clears the memory of some objects before they are built."""
        first = (self._block(fn) or [None])[0]
        return first is None or mnemonic(first) != "jmp" or slot_of(first, fn) is None

    def makes(self, fn: int) -> Optional[Maker]:
        """The one new object every call of fn that returns any returns, or leaves where one of its parameters points."""
        left = self._leaves(fn)
        those = {v[:4] if v is not None else None for v, _g in self.walk(fn).returns} - {num(0)[:4]}
        one = those.pop() if len(those) == 1 else None
        if one is None or not of_object(one) or one[0] < len(PARAMS) or one[1:] != ((), 0, 8):
            return left
        made = Maker(*self.walk(fn).news[one[0] - len(PARAMS)][:2])
        return made if left is None or left[:2] != made[:2] else left._replace(back=True)

    def _leaves(self, fn: int) -> Optional[Maker]:
        """The one new object, or else 0, that fn stores where one of its parameters points, and nothing else ever there."""
        w, left = self.walk(fn), {}
        for (root, place, _g), those in w.born.items():
            if place == (0,) and root < len(PARAMS):
                left.setdefault(root, set()).update(those)
        rows = [(i, r) for i, those in left.items() for r in those]
        if len(rows) != 1 or rows[0][1] < len(PARAMS) or rows[0][0] in w.mixed:
            return None
        return Maker(*w.news[rows[0][1] - len(PARAMS)][:2], rows[0][0], False)

    @property
    def still(self) -> "Still":
        if self._still is None:
            self._still = Still(self._reader, self.fg, self.ends, self._block)
        return self._still

    def moves(self, fn: int, depth: int = 3) -> Dict[int, Tuple[int, bool]]:
        """What a smart pointer's functions do (`p(&q)`, `p = q`): {the number of a parameter that points to a place: (the number of the one whose value is all
        that fn, or what it hands that address on to, ever stores there, 0 aside; whether it is what lies where that one points, and not itself)}."""
        if depth < 1:
            return {}
        w = self.still.walk(fn)
        left = {i: set(those) for i, those in w.left.items()}
        for t, given, _guards, _told in w.calls:
            for i, (j, there) in (self.moves(t, depth - 1) if any(own(v) for v in given) else {}).items():
                if own(given[i]):
                    left.setdefault(given[i][0], set()).add(None if given[j] is None else step(given[j], 0, 8)[:4] if there else given[j][:4])
        return {i: (v[0], bool(v[1])) for i, those in left.items() if len(those) == 1 and (v := min(those, key=str)) is not None
                and v[0] in range(len(PARAMS)) and v[0] != i and v[1:4] in (((), 0, 8), ((0,), 0, 8))}

    def _moved_on(self, t: Optional[int], vals: Dict, guards: FrozenSet, rec: Walk) -> Dict:
        """What a call of a smart pointer's function leaves: {a place in the frame: the address of an object it holds now}, and the address it returns;
        an object made here that it leaves in a place of another, or where a parameter points, is stored there."""
        given = [vals.get(r) for r in PARAMS]
        frame = [v is not None and v[0] == FRAME for v in given]
        there = [vals.get((FRAME, v[2])) if f else None for f, v in zip(frame, given)]
        if t is None or not any(of_object(v) for v in given + there):
            return {}
        out = {}
        for i, (j, deref) in self.moves(t).items():
            to, it = given[i], there[j] if deref else given[j]
            if frame[i] and of_object(it):
                out[FRAME, to[2]] = it
            elif made_here(it) and of_object(to):
                rec.born.setdefault((to[0], step(to, 0, 0)[1], about(guards | to[4], to[0], to[1])), set()).add(it[0])
        return {**out, "rax": given[0]} if frame[0] and self.still.itself(t) else out

    def helper(self, fn: int) -> Optional[Tuple]:
        """What a class check's helper returns: a value of its own parameters' that is nonzero under guards only
        ((TRUTH, guards) for its 1); None for any other function. One that calls anything is taken for none, which keeps
        a walk from starting others: of what a cast built on a check returns (Steam 0x767160 on 0x76717C), nothing is known."""
        if fn not in self._helpers:
            self._helpers[fn] = None                    # one that calls itself is none
            if self.pe.is_exec(fn) and self._small(fn):
                rets = self.walk(fn).returns
                yes = [(v, g) for v, g in rets if v is None or v[:3] != (NUM, (), 0)]
                if len(yes) < len(rets) and yes and all(v is not None and v[:4] == yes[0][0][:4] for v, _g in yes):
                    v, held = yes[0][0], frozenset.intersection(*(g | v[4] for v, g in yes))
                    if any(g[0] in (IS, DEF) for g in held):
                        if v[0] == NUM:
                            self._helpers[fn] = ((TRUTH, held), (), 0, 8, NONE)
                        elif of_object(v):
                            self._helpers[fn] = v[:4] + (held,)
        return self._helpers[fn]

    def _small(self, fn: int) -> bool:
        """fn is short and names a class record: worth a walk from a caller's."""
        seen, work, named = set(), [fn], False
        while work and len(seen) < 24:
            at = work.pop()
            if at in seen:
                continue
            seen.add(at)
            blk = self._block(at) or []
            for insn in blk:
                if mnemonic(insn) == "call":
                    return False
                named = named or self._address(insn) in self.records
            work.extend(self.fg.successors(blk, self.fg.primary(fn)))
        return named and not work

    def _address(self, insn) -> Optional[int]:
        """The image address a `lea r, [rip + x]` makes."""
        ops = insn.operands
        if mnemonic(insn) == "lea" and len(ops) == 2 and ops[1].type == X86_OP_MEM and ops[1].mem.base == X86_REG_RIP:
            return insn.address - self.base + insn.size + ops[1].mem.disp
        return None

    # -- a function's blocks -------------------------------------------------------------------------
    def _graph(self, fn: int, prim) -> Tuple[Dict[int, Tuple[List, List[int]]], List[int]]:
        """({block start: (its instructions, where it goes on)}, the starts with every block after all that
        lead to it, but by a loop's edge back): fn's code, a block ending where a jump lands."""
        lands = self.fg.targets(fn)
        nodes: Dict[int, Tuple[List, List[int]]] = {}
        done: List[int] = []
        nodes[fn] = self._node(fn, prim, lands)
        n = len(nodes[fn][0])
        stack = [(fn, iter(nodes[fn][1]))]
        while stack:
            if n > (self.most or BUDGET):
                return {}, []
            pos, rest = stack[-1]
            nxt = next(rest, None)
            if nxt is None:
                stack.pop()
                done.append(pos)
            elif nxt not in nodes:
                nodes[nxt] = self._node(nxt, prim, lands)
                n += len(nodes[nxt][0])
                stack.append((nxt, iter(nodes[nxt][1])))
        return nodes, done[::-1]

    def _node(self, pos: int, prim, lands) -> Tuple[List, List[int]]:
        """(the instructions of the block at pos, up to a call that never returns or a place a jump lands,
        where it goes on). A switch's cases follow its bound check (flowgraph.successors)."""
        blk = []
        for insn in self._block(pos) or []:
            at, m = insn.address - self.base, mnemonic(insn)
            if blk and at in lands:
                return blk, [at]
            blk.append(insn)
            if m in ("ret", "int3", "ud2", "hlt"):
                return blk, []
            if m in ("call", "jmp"):
                t = self._target(insn)
                if m == "jmp":
                    return blk, [t] if t is not None and self.fg.local(t, prim) else []
                if t is not None and self.ends(t):
                    return blk, []
            elif m.startswith("j"):
                return blk, list(self.fg.successors(blk, prim))
        return blk, [blk[-1].address - self.base + blk[-1].size] if blk else []

    def _target(self, insn) -> Optional[int]:
        ops = insn.operands
        return ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None

    def _walk(self, fn: int) -> Walk:
        """Every block of fn once, with what every path into it brings; where paths meet, only what all of them
        hold stays known. A loop's edge leads back to a block already read, and takes nothing away: what the
        first pass does is done. After the loop a register it changes holds what no one pass says, a constant bound
        deciding how many there are: the walk is made again without those until it finds no more. One that follows a link
        from object to object may end at any of them, the first too, and stays, unless the way out is one that constants
        decide (`_counts`: three links on is no field of the first). PREMISE: a bound the walk does not know may be one."""
        prim = self.fg.primary(fn)
        nodes, order = self._graph(fn, prim)
        changed: Dict[int, Set] = {}                    # by a loop's first block, what it changes
        links: Dict[int, Set] = {}                      # ... and what follows a link in it
        bodies: Dict[int, Set[int]] = {}
        while True:
            out, more = self._pass(fn, prim, nodes, order, changed, links, bodies)
            if not more:
                return out

    def _again_at(self, first: Dict, back: Dict, guards: FrozenSet, at: int, rec: Walk):
        """A loop comes back to its first block, at `at`: what the registers and the frame held as it began, and hold now. A pointer read
        from the object that it moved on walks what that leads to, a step at a time."""
        for k, v in first.items():
            now = back.get(k)
            if of_object(v) and v[1] and of_object(now) and v[:2] == now[:2] and v[3] == now[3] == 8 and v[2] != now[2]:
                rec.use(v[:2] + (0, 8, v[4]), guards, growing.STEPS, abs(now[2] - v[2]), at)

    def _pass(self, fn: int, prim, nodes, order: List[int], changed: Dict[int, Set], links: Dict[int, Set],
              bodies: Dict[int, Set[int]]) -> Tuple[Walk, bool]:
        """(one walk over fn's blocks, whether a loop was seen to change more than was known)."""
        out, more = self.record(), False
        out.cut = not nodes
        start = {**{r: (i, (), 0, 8, NONE) for i, r in enumerate(PARAMS)}, "rsp": (FRAME, (), 0, 8, NONE),
                 **{f"xmm{i}": ((GIVEN, 4 + i), (), 0, 4, NONE) for i in range(4)}}
        states: Dict[int, Tuple[Dict, FrozenSet]] = {fn: (start, NONE)}
        done: Set[int] = set()
        for pos in order:
            blk, succ = nodes[pos]
            vals, guards = dict(states[pos][0]), states[pos][1]
            done.add(pos)
            for k, insn in enumerate(blk):
                m, ops, at = mnemonic(insn).removeprefix("lock "), insn.operands, insn.address - self.base
                self._uses(insn, m, ops, at, blk[k + 1:] or None, vals, guards, out)
                if m in ("call", "jmp"):
                    t = self._target(insn)
                    if t is None:
                        self._through(insn, ops[0], at, m == "jmp", vals, guards, out)
                    elif not (m == "jmp" and self.fg.local(t, prim)):
                        self._goes_to(t, at, vals, out)
                        given = tuple(v if of_object(v := vals.get(r)) and len(v[1]) <= DEEP else None for r in PARAMS)
                        if any(given):
                            held = frozenset().union(*(about(guards | v[4], v[0], v[1]) for v in given if v))
                            tell = tuple(told(vals.get(r)) for r in PARAMS + ("xmm0", "xmm1", "xmm2", "xmm3"))
                            k = t, given, held, tell if any(tell) else ()
                            out.calls[k] = min(at, out.calls.get(k, at))
                    if m == "call":
                        left = self._left(insn, ops, t, vals, guards, out)
                        self._after_call(t, vals)
                        vals.update(left)
                    elif not self.fg.local(t, prim) if t is not None else ops[0].type == X86_OP_MEM:
                        self._ends_in(insn, ops, t, vals, guards, out)
                elif m == "ret":
                    out.returns.append((vals.get("rax"), guards))
                elif not m.startswith("j"):
                    flags, counts = self._flags(insn, m, ops, vals, out), self._counts(insn, m, ops, vals)
                    if m == "sar":
                        self._divided(insn, ops, at, vals, guards, out)
                    self._step(insn, m, ops, vals)
                    if counts:
                        vals["counted"] = num(1)
                    if flags is not None:
                        vals["rflags"] = flags
            for s in succ:
                known, brings = guards | self._learned(blk, s, succ, vals), dict(vals)
                zero = self._found_zero(blk, s, succ, vals)
                if zero is not None:
                    brings[zero] = num(0)
                if s in done:                           # a loop's edge
                    self._again_at(states[s][0], brings, known, s, out)
                    if s not in bodies or pos not in bodies[s]:
                        bodies.setdefault(s, {s}).update(self._body(nodes, s, pos))
                        more = True
                    for k, v in states[s][0].items():
                        y = brings.get(k, (None,))
                        if v[:4] != y[:4]:
                            found = (links if of_object(v) and of_object(y) and v[1] != y[1] else changed).setdefault(s, set())
                            more = more or k not in found
                            found.add(k)
                    continue
                for h, body in bodies.items():
                    if pos in body and s not in body:
                        for k in changed.get(h, set()) | (links.get(h, set()) if "counted" in vals else set()):
                            brings.pop(k, None)
                have = states.get(s)
                states[s] = (brings, known) if have is None else meet(*have, brings, known)
        return out, more

    @staticmethod
    def _body(nodes, first: int, last: int) -> Set[int]:
        """The blocks of the loop that goes back from `last` to `first`: those that lead to its end, not past its start."""
        into: Dict[int, List[int]] = {}
        for p, (_blk, succ) in nodes.items():
            for s in succ:
                into.setdefault(s, []).append(p)
        body, work = {first}, [last]
        while work:
            p = work.pop()
            if p not in body:
                body.add(p)
                work.extend(into.get(p, []))
        return body

    def _through(self, insn, op, at: int, tail: bool, vals: Dict, guards: FrozenSet, rec: Walk):
        """A call through a table (`call [table + 8k]`, or slot k loaded into a register) on the object the table was
        read from: a pointer's (its table at the empty path's end, 0) or one in place in another (at its offset there)."""
        if op.type == X86_OP_MEM:
            table = vals.get(self._reg(insn, op.mem.base)) if op.mem.base and not op.mem.index else None
            v = step(table, op.mem.disp, 8) if of_object(table) and table[3] == 8 else None
        else:
            v = vals.get(self._reg(insn, op.reg)) if op.type == X86_OP_REG else None
        this = vals.get("rcx")
        if of_object(v) and v[3] == 8 and not v[2] and len(v[1]) > 1 and v[1][-1] >= 0 and v[1][-1] % 8 == 0 and this is not None \
                and this[:4] == (v[0], v[1][:-2], v[1][-2], 8):
            where = v[0], v[1][:-1], about(guards | v[4] | this[4], v[0], v[1][:-1])
            rec.through.setdefault(where, set()).add((v[1][-1] // 8, at, insn.size, tail))

    def _ends_in(self, insn, ops, t: Optional[int], vals: Dict, guards: FrozenSet, rec: Walk):
        """A tail jump: fn returns what the function it goes to does, which `itself` asks where a call would leave nothing known.
        (`jmp rax` is a switch's.)"""
        value, this = self._left(insn, ops, t, vals, guards, rec).get("rax"), vals.get("rcx")
        rec.returns.append(((((ENDS, t, this[0]), (), 0, 8, NONE) if value is None and t is not None and own(this) else value), guards))

    def _goes_to(self, t: int, at: int, vals: Dict, rec: Walk):
        """A call of t at `at`, or a jump to it, for a reader that asks what it is handed."""

    def _left(self, insn, ops, t: Optional[int], vals: Dict, guards: FrozenSet, rec: Walk) -> Dict:
        """What a call leaves, by register: an object's answer, a setting's value, or an array's element, taken for the first."""
        first = self._arrayed(insn, t, vals, guards, rec) if t is not None else None
        if first is not None:
            return {"rax": first}
        got = self._answer(insn, ops, t, vals, rec)
        if got is not None:
            return {"rax": got}
        this, maker = vals.get("rcx"), self.makers.get(t)
        to = vals.get(PARAMS[maker.into]) if maker is not None and maker.into is not None else None
        if to is not None and to[0] != FRAME and not (to[0] in range(len(PARAMS)) and to[1:4] == ((), 0, 8)):
            to = None                                   # a place of an object: it is stored there where it is made
        if t in self.news or maker is not None and (maker.back or to is not None):
            size, where = maker[:2] if maker is not None else (this[2] if this is not None and this[0] == NUM and this[2] > 0 else None, None)
            made = size, insn.address - self.base, None if where is None else (t, where)
            if made not in rec.news:
                rec.news.append(made)
            it = len(PARAMS) + rec.news.index(made), (), 0, 8, NONE
            left = {"rax": it} if maker is None or maker.back else {"rax": to} if self.itself(t, maker.into) else {}
            if to is not None and to[0] == FRAME:
                left[FRAME, to[2]] = it
            elif to is not None:                        # its own caller's: it hands the address on
                rec.born.setdefault((to[0], (0,), about(guards | to[4], to[0], ())), set()).add(it[0])
            return left
        if of_object(this) and this[0] >= len(PARAMS) and this[1:4] == ((), 0, 8) and t is not None and self._ours(t):
            rec.built.setdefault(this[0], set()).add((t, insn.address - self.base))
            if self.itself(t):
                return {"rax": this}
        if t in self.settings:
            name, where, width = self.settings[t]
            return {where: ((SETTING, name), (), 0, width, NONE)}
        if t in self.looks.finders:
            found = self._found(vals, *self.looks.finders[t])
            return {"rax": found} if found is not None else {}
        return self._moved_on(t, vals, guards, rec)

    def _records(self, v: Optional[Tuple]) -> bool:
        """The address of a category's first record, or of any."""
        return is_record(v)

    def _found(self, vals: Dict, i: int, way: Tuple) -> Optional[Tuple]:
        """The record a call finds where the way from its parameter i leads."""
        v = vals.get(PARAMS[i])
        for d in way:
            v = None if v is None else vals.get((FRAME, v[2] + d)) if v[0] == FRAME else self._read(v, d, 8)
        return v if self._records(v) else None

    @staticmethod
    def _read(v: Tuple, disp: int, size: int) -> Optional[Tuple]:
        """What lies `disp` bytes past the address v, in an object or in a category."""
        if of_object(v):
            return step(v, disp, size) if v[3] == 8 and len(v[1]) < FAR else None
        return record_of(v[0][1]) if isinstance(v[0], tuple) and v[0][0] == KEPT and (disp, size) == (LAID["first_record"], 8) else None

    def _arrayed(self, insn, t: int, vals: Dict, guards: FrozenSet, rec: Walk) -> Optional[Tuple]:
        """Note the array in place a call is handed: one it indexes, whose first element is returned, or one it builds or destroys,
        calling a function for each element, noted as called for the first."""
        this, at = vals.get("rcx"), insn.address - self.base
        if not of_object(this) or this[3] != 8:
            return None
        one = self.indexed(t)
        if one is not None:
            first = this[:2] + (this[2] + one.offset, 8, this[4])
            rec.use(step(first, 0, 0), guards, arrays.use(one.count), one.stride, at)
            return first
        wide, n, each = (vals.get(r) for r in PARAMS[1:])
        if wide and n and wide[0] == n[0] == NUM and n[2] > 0 and self.built(t):
            rec.use(step(this, 0, 0), guards, arrays.use(n[2]), wide[2], at)
            if each and each[0] == IMAGE and len(this[1]) <= DEEP:
                k = each[2], (this, None, None, None), about(guards | this[4], this[0], this[1]), ()
                rec.calls[k] = min(at, rec.calls.get(k, at))
        return None

    # -- what a branch says of an object's class -------------------------------------------------------
    def _answer(self, insn, ops, t: Optional[int], vals: Dict, rec: Walk) -> Optional[Tuple]:
        """What a call leaves in rax, where it asks an object what it is: a virtual function's number, called
        through the object's own table, or a class check helper's 1 or object."""
        if t is None:
            op, this = ops[0], vals.get("rcx")
            table = vals.get(self._reg(insn, op.mem.base)) if op.type == X86_OP_MEM and op.mem.base and not op.mem.index else None
            if of_object(this) and of_object(table) and table[0] == this[0] and table[1] == this[1] + (this[2],) and not table[2]:
                return (SLOT, this[:3], op.mem.disp), (), 0, 4, NONE
            return None
        h = self.helper(t)
        if h is None:
            return None
        given = tuple(vals.get(r) if of_object(vals.get(r)) else None for r in PARAMS)
        if isinstance(h[0], tuple):
            held = carried(h[0][1], given)
            rec.asks(held)
            return ((TRUTH, held), (), 0, 8, NONE) if held else None
        v = given[h[0]]
        return v[:2] + (v[2] + h[2], 8, v[4] | carried(h[4], given)) if v is not None and not h[1] else None

    def _flags(self, insn, m, ops, vals: Dict, rec: Walk) -> Optional[Tuple]:
        """What `equal` says after an instruction that sets the flags: (guards where it holds, where it does not)."""
        if m not in ("cmp", "test", "sub", "add", "dec", "inc") or not ops or ops[0].type != X86_OP_REG and m != "cmp":
            return None
        a, b = (self._held(insn, op, vals) for op in (ops + ops[:1])[:2])
        if a is None or m == "test" and (ops[1].type != X86_OP_REG or ops[1].reg != ops[0].reg):
            return None
        by = {"test": 0, "dec": 1, "inc": -1}.get(m, None)
        if by is None:
            if m == "cmp" and b is not None:
                for x, y in ((a, b), (b, a)):
                    if of_object(x) and not x[2] and x[3] == 8 and y[0] == IMAGE and y[2] in self.records:
                        guard = of_class(x[0], x[1], y[2])
                        rec.asks({guard})
                        return "rflags", frozenset({guard}), NONE
                    if of_object(x) and not x[2] and x[3] == 8 and y[0] == IMAGE and x[1]:
                        path, entry = (x[1][:-2], x[1][-1]) if len(x[1]) > 1 and x[1][-2] == 0 and self.pe.is_exec(y[2]) else (x[1][:-1], None)
                        if entry is not None or x[1][-1] == 0:
                            return "rflags", frozenset({(HOLDS, (x[0], path, 0), entry, y[2])}), NONE
            if b is None or b[0] != NUM:
                return None
            by = -b[2] if m == "add" else b[2] if ops[0].size > 1 else (b[2] & 0xFF ^ 0x80) - 0x80
        if of_object(a) and a[1] and by:
            return "rflags", beside(a), beside(a, False)
        if isinstance(a[0], tuple) and a[0][0] == TAG and by != a[2]:
            return "rflags", a[4], frozenset(g[:3] + (False,) for g in a[4] if g[0] == BESIDE)
        if isinstance(a[0], tuple) and a[0][0] == SLOT:
            said = (SAYS, a[0][1], a[0][2], frozenset({by - a[2] & 0xFFFFFFFF}))
            return "rflags", frozenset({said + (True,)}), frozenset({said + (False,)})
        if isinstance(a[0], tuple) and a[0][0] == TRUTH and by == 0:
            return "rflags", NONE, a[0][1]
        return None

    def _counts(self, insn, m, ops, vals: Dict) -> bool:
        """Whether the flags an instruction leaves are the same however the object is: of two constants, of two addresses
        in one object, or of a local the walk keeps no number for."""
        if m not in ("cmp", "test", "sub", "add", "dec", "inc", "and") or not ops:
            return False
        if any((slot := self._place(insn, op, vals)) is not None and not of_object(vals.get(slot)) for op in ops):
            return True
        a, b = (self._held(insn, op, vals) for op in (ops + ops[:1])[:2])
        return a is not None and b is not None and a[:2] == b[:2] and (a[0] == NUM or m in ("cmp", "sub") and not isinstance(a[0], tuple))

    def _held(self, insn, op, vals: Dict) -> Optional[Tuple]:
        """The value of an operand a compare reads."""
        if op.type == X86_OP_IMM:
            return num(op.imm)
        if op.type == X86_OP_REG:
            return vals.get(self._reg(insn, op.reg))
        v = vals.get(self._reg(insn, op.mem.base)) if op.mem.base and not op.mem.index else None
        return step(v, op.mem.disp, op.size) if of_object(v) and v[3] == 8 and len(v[1]) < FAR else None

    def _learned(self, blk, to: int, succ: List[int], vals: Dict) -> FrozenSet:
        """The guards a block's branch puts on the way to `to`: where a field compared with a constant decides, one on
        either way."""
        last = blk[-1] if blk else None
        m = mnemonic(last) if last is not None else ""
        if m in ORDERS and "rflags" in vals and len(set(succ)) > 1:
            way = frozenset(g[:3] + (to == self._target(last),) for g in vals["rflags"][1] if g[0] == BESIDE)
            if way or len(succ) == 2:
                return way
        if m in ("je", "jne", "jz", "jnz") and "rflags" in vals and len(set(succ)) == 2:
            taken = to == self._target(last)
            return vals["rflags"][1 if taken == (m in ("je", "jz")) else 2]
        if m in ("ja", "jae") and len(succ) > 2:
            at = last.address - self.base
            table = self.fg.order.get(at, [])
            for insn in reversed(blk[:-1]):
                ops = insn.operands
                v = vals.get(self._reg(insn, ops[0].reg)) if mnemonic(insn) == "cmp" and ops[0].type == X86_OP_REG else None
                if v is not None and isinstance(v[0], tuple) and v[0][0] == SLOT and to in table and to not in (at + last.size, self._target(last)):
                    return frozenset({(SAYS, v[0][1], v[0][2], frozenset(i - v[2] & 0xFFFFFFFF for i, t in enumerate(table) if t == to), True)})
                break
        return NONE

    def _found_zero(self, blk, to: int, succ: List[int], vals: Dict) -> Optional[str]:
        """The register a block's test finds zero on the way to `to`: `test r, r` or `cmp r, 0`, then je or jne; one of
        four bytes where the rest of the register is known to be zero too."""
        last = blk[-1] if blk else None
        m = mnemonic(last) if last is not None else ""
        if m not in ("je", "jne", "jz", "jnz") or len(blk) < 2 or len(set(succ)) != 2 \
                or (to == self._target(last)) != (m in ("je", "jz")):
            return None
        test, ops = mnemonic(blk[-2]), blk[-2].operands
        if test not in ("test", "cmp") or ops[0].type != X86_OP_REG or \
                (ops[1].type != X86_OP_REG or ops[1].reg != ops[0].reg if test == "test" else ops[1].type != X86_OP_IMM or ops[1].imm):
            return None
        r = self._reg(blk[-2], ops[0].reg)
        v = vals.get(r)
        return r if ops[0].size == 8 or ops[0].size == 4 and v is not None and v[3] <= 4 else None

    # -- what an instruction does with a place ---------------------------------------------------------
    def _uses(self, insn, m, ops, at, after, vals: Dict, guards: FrozenSet, rec: Walk):
        """Record each place the instruction reaches, and each it uses the value of."""
        after = after if after is not None else self._block(at + insn.size) or []
        row = ROWS.match(m) is not None and not any(o.type == X86_OP_REG and insn.reg_name(o.reg).startswith("xmm") for o in ops)
        for i, op in enumerate(ops):
            if op.type != X86_OP_MEM or not op.mem.base or m in ("lea", "nop"):
                continue
            v = vals.get(self._reg(insn, op.mem.base))
            if not of_object(v) or v[3] != 8 or len(v[1]) > DEEP:
                continue
            if op.mem.index and op.mem.scale == 1 and v[1]:
                continue                                # either register may hold the address
            rec.use(v, guards, "pointer", 8, at)
            if len(v[1]) < DEEP:
                place = step(v, op.mem.disp, 0)
                use = "array" if op.mem.index or row else self._memory_use(insn, m, ops, i, after, vals)
                rec.use(place, guards, use, 8 if m in DOUBLE else op.size, at)
                if op.access & CS_AC_WRITE:
                    if (what := self._stored(insn, m, ops, i, vals)) is not None:
                        rec.use(place, guards, what, op.size, at)
                    if v[:2] == (0, ()):
                        k, src = (place[1][0], op.size), ops[1] if len(ops) == 2 and m in MOVES else None
                        same = what == SET and src is not None and src.type == X86_OP_REG and \
                            (vals.get(self._reg(insn, src.reg)) or ())[:4] == (1, place[1], 0, op.size)
                        rec.copied[k] = rec.copied.get(k, True) and (what is None or same)
                what = vals.get(self._reg(insn, ops[1].reg)) if op.size == 8 and m == "mov" and len(ops) == 2 and ops[1].type == X86_OP_REG and i == 0 else None
                if place[1] == (0,) and v[0] in range(len(PARAMS)) and op.access & CS_AC_WRITE and not self._zeroes(insn, m, ops, what):
                    rec.left.setdefault(v[0], set()).add(what[:4] if what is not None else None)
                if of_object(what) and what[1:4] == ((), 0, 8):
                    rec.born.setdefault((v[0], place[1], about(guards | v[4], v[0], v[1])), set()).add(what[0])
                elif place[1] == (0,) and op.access & CS_AC_WRITE and not self._zeroes(insn, m, ops, what):
                    rec.mixed.add(v[0])
                if use == "address" and (what := vals[self._reg(insn, ops[1].reg)])[0] == IMAGE:
                    rec.images.setdefault((v[0], place[1], about(guards | v[4], v[0], v[1])), set()).add(what[2])
        held: Dict[Tuple, Tuple[Set[str], int]] = {}
        for op in ops:
            for r, inside in ([(op.reg, False)] if op.type == X86_OP_REG else
                              [(op.mem.index, True)] if op.type == X86_OP_MEM and op.mem.index and not self._either(insn, op, vals) else []):
                name = self._reg(insn, r)
                v = vals.get(name)
                if of_object(v) and not v[2] and len(v[1]) <= DEEP and (inside or op.access & CS_AC_READ):
                    size = 8 if inside else v[3] if name.startswith("xmm") else op.size
                    if v[1] and size < v[3]:
                        continue                        # a part of a field's value
                    regs, had = held.get(v, (set(), 0))
                    held[v] = (regs | {name}, max(size, had))
        for v, (regs, size) in held.items():
            width = v[3] if v[1] else size
            kind = self._value_use(insn, m, ops, regs, after, width, size > width)
            if kind is not None:
                rec.use(v, guards, kind, width, at)

    @staticmethod
    def _zeroes(insn, m, ops, what: Optional[Tuple]) -> bool:
        """The store puts 0 in the whole of its 8 bytes (`what`: the value of the register stored)."""
        return ops[0].size == 8 and (what is not None and what[:3] == num(0)[:3] or m in ("mov", "and") and ops[1].type == X86_OP_IMM and not ops[1].imm)

    def _stored(self, insn, m, ops, i: int, vals: Dict) -> Optional[str]:
        """The use that says what a store puts in the place its operand i is; None for a constant."""
        src = ops[1] if len(ops) == 2 and i == 0 else None
        if src is not None and src.type == X86_OP_IMM and (m in MOVES or m == "and" and src.imm == 0
                                                           or m == "or" and not ~src.imm & (1 << 8 * ops[0].size) - 1):
            return None
        if src is None or src.type != X86_OP_REG or m not in MOVES | COPIES and ROWS.match(m) is None:
            return SET
        v = vals.get(self._reg(insn, src.reg))
        if v is not None and v[0] in (NUM, CONST, IMAGE):
            return None
        what = told(v)
        if what is None or ROWS.match(m) or what[0] == SETTING and not fits(what[2], ops[0].size):
            return SET
        return f"{SET} {what[1]}"

    def _either(self, insn, op, vals: Dict) -> bool:
        """`[a + b]`, b not scaled: which register holds the address and which the offset the code does not say, unless
        one is known to be an address."""
        base = vals.get(self._reg(insn, op.mem.base)) if op.mem.base else (None,)
        return op.mem.scale == 1 and not (base is not None and (base[0] in (FRAME, IMAGE) or of_object(base) and not base[1]))

    @staticmethod
    def _memory_use(insn, m, ops, i, after, vals: Dict) -> str:
        """The use an instruction makes of a place its operand i reaches."""
        op = ops[i]
        imm = ops[1].imm if len(ops) == 2 and ops[1].type == X86_OP_IMM else None
        ones = (1 << (8 * op.size)) - 1
        if m in ("call", "jmp"):
            return "pointer"
        kind = MASKED.match(m)
        if m in SINGLE and op.size == 4 or kind and kind.group(1) == "ss":
            return "float"
        if m in DOUBLE or kind and kind.group(1) == "sd":
            return "double"
        if (m in PACKED or kind and kind.group(1) == "ps") and op.size == 16:
            return "floats"
        if m in COMPARE:
            if m == "test":
                return "zero" if imm is not None and imm & ones == ones else "bits"
            return "zero" if imm == 0 else _order(after, imm is not None)
        if m.startswith("set"):
            return "truth"
        if m in FROM_INT:
            return "block" if m.startswith("cvtdq") else "signed"
        if m in SIGNED:
            return "signed"
        if m in UNSIGNED:
            return "unsigned"
        if m in BITS:
            if m == "or" and imm is not None and imm & ones == ones:
                return constant(imm, op.size)           # -1, in fewer bytes than a mov
            by = vals.get(_norm(insn.reg_name(ops[1].reg)), (None,)) if len(ops) == 2 and i == 0 and ops[1].type == X86_OP_REG else (None,)
            return "clear" if m == "and" and (imm == 0 or by[:3] == (NUM, (), 0)) else _masked(m, op.size, imm)
        if m == "neg":
            return "integer"
        if m in INTEGER:
            return "block" if _alike(insn, m, after) else "integer"
        written = op.access & CS_AC_WRITE and not op.access & CS_AC_READ
        if written and imm is not None:
            return constant(imm, op.size)
        if len(ops) == 2 and ops[1 - i].type == X86_OP_REG:
            name = insn.reg_name(ops[1 - i].reg)
            held = vals.get(_norm(name), (None,))
            if written and held[0] == NUM:
                return constant(held[2], op.size)
            if written and op.size == 1 and isinstance(held[0], tuple) and held[0][0] == TRUTH:
                return "truth"
            if written and op.size == 8 and held[0] in (IMAGE, FRAME):
                return "address"
            if written and op.size == 8 and of_object(held) and not held[1]:
                return OWN + str(held[0])
            if name.startswith(("xmm", "ymm")) and op.size >= 8:
                return "block"
        return "store" if written else "load"

    @staticmethod
    def _value_use(insn, m, ops, regs: Set[str], after, width: int, wider: bool) -> Optional[str]:
        """The use an instruction makes of a whole value, `width` bytes, in the registers `regs` (`wider`: read by a
        register wider than it, so with zeros above it: a number read so has no sign); None for a move."""
        imm = ops[1].imm if len(ops) == 2 and ops[1].type == X86_OP_IMM else None
        if m in COMPARE:
            got = compare_use(insn, m, ops, regs, after)
            if got.startswith("condition"):
                return "zero"
            if m == "test":
                return "bits"
            order = _order(after, imm is not None)
            return "unsigned" if wider and order != "equal" else order
        if any(op.type == X86_OP_MEM and op.mem.index and _norm(insn.reg_name(op.mem.index)) in regs for op in ops):
            return "integer"
        if m in ("xor", "sub", "sbb") and len(ops) == 2 and ops[0].type == ops[1].type == X86_OP_REG and ops[0].reg == ops[1].reg:
            return None                                 # a new zero
        wider = wider or m in FROM_INT and width < 4    # `movzx`, `movd`, `cvtdq2ps`
        if m in FROM_INT:
            return "unsigned" if wider else "signed"
        if m == "neg":                                  # `neg r; sbb s, s` asks whether r is zero
            return "zero" if after and mnemonic(after[0]) == "sbb" else "integer"
        if m not in SIGNED | UNSIGNED | BITS | INTEGER:
            return None
        if m in BITS:
            return _masked(m, width, imm)
        if _alike(insn, m, after):
            return "block"
        return "integer" if m not in SIGNED | UNSIGNED else "unsigned" if wider or m in UNSIGNED else "signed"

    # -- what the registers and the frame hold ---------------------------------------------------------
    @staticmethod
    def _reg(insn, r) -> Optional[str]:
        return _norm(insn.reg_name(r)) if r else None

    def _place(self, insn, op, vals) -> Optional[Tuple[str, int]]:
        """The frame slot an operand is, or begins at where it has an index, by its offset from the entry rsp."""
        if op.type != X86_OP_MEM or not op.mem.base:
            return None
        v = vals.get(self._reg(insn, op.mem.base))
        return (FRAME, v[2] + op.mem.disp) if v is not None and v[0] == FRAME else None

    def _after_call(self, t: Optional[int], vals: Dict):
        """A call changes the volatile registers its callee is seen to write (registers.clobbers; every one
        through a pointer), the frame below its home space, and what a frame address it can reach leads to (a
        register it is given or a frame slot holds one): the rest of the frame above it, up to the return address
        for a local's, where every local ends."""
        gone = VOLATILE if t is None else clobbers(self._decoder, self.base, self.fg, self.ends, self._clobbers, t)
        top = vals.get("rsp")
        given = [v[2] for k, v in vals.items() if v[0] == FRAME and (k in PARAMS or isinstance(k, tuple))]
        for k in list(vals):
            if isinstance(k, tuple):
                if top is None or k[1] < top[2] + HOME or any(a <= k[1] and (k[1] < 0 or a >= 0) for a in given):
                    del vals[k]
            elif k in gone or k in ("rax", "xmm0", "rflags", "carry"):
                del vals[k]

    def _step(self, insn, m, ops, vals: Dict):
        """What the registers and frame slots hold after an instruction that is no jump or call."""
        rsp = vals.get("rsp")
        if m in ("push", "pop"):
            slot = (FRAME, rsp[2] - (8 if m == "push" else 0)) if rsp is not None else None
            name = self._reg(insn, ops[0].reg) if ops and ops[0].type == X86_OP_REG else None
            if m == "push":
                self._put(vals, slot, vals.get(name) if name else None, 8)
            elif name:
                self._put(vals, name, vals.get(slot))
            if rsp is not None:
                vals["rsp"] = (FRAME, (), rsp[2] + (8 if m == "pop" else -8), 8, NONE)
            return
        dst = self._reg(insn, ops[0].reg) if ops and ops[0].type == X86_OP_REG else None
        for op in ops:
            if op.type == X86_OP_MEM and op.access & CS_AC_WRITE:
                slot = self._place(insn, op, vals)
                if slot is not None:
                    whole = m == "mov" and op.size == 8 and ops[1].type == X86_OP_REG or \
                        m in MOVES | COPIES and self._setting(insn, ops[1], op.size, vals) is not None
                    row = op.mem.index or m.startswith("rep")
                    self._put(vals, slot, vals.get(self._reg(insn, ops[1].reg)) if whole and not row else None,
                              op.size if not row else -slot[1] if slot[1] < 0 else 1 << 32)     # a local's row ends with the locals
        new = self._value(insn, m, ops, vals) if dst is not None and ops else None
        span = self._span(insn, m, ops, vals)
        asked = vals.get(dst) if m == "neg" and ops[0].size == 8 and of_object(vals.get(dst)) and vals[dst][3] == 8 else None
        try:
            _read, written = insn.regs_access()
        except Exception:  # noqa: BLE001
            written = ()
        for r in written:
            name = self._reg(insn, r)
            vals.pop(name, None)
            if name == "rflags":
                vals.pop("counted", None)
                vals.pop("carry", None)
        if new is not None:
            vals[dst] = new
        vals.update(span)
        if asked is not None:
            vals["carry"] = ((ASKED, asked[:3]),) + asked[1:]       # the carry flag now says whether it is no null

    def _span(self, insn, m, ops, vals: Dict) -> Dict[str, Tuple]:
        """{a register: a SPAN} after an instruction on the way from the two ends of a row of elements to how many there are."""
        if not ops or ops[0].type != X86_OP_REG or ops[0].size != 8:
            return {}
        dst, src = self._reg(insn, ops[0].reg), ops[1] if len(ops) == 2 else None
        a, b = vals.get(dst), None
        if src is None:
            if m == "imul":                             # rdx = the high half of rax's product with it
                for v, times in ((a, vals.get("rax")), (vals.get("rax"), a)):
                    if spans(v)[1] == 0 and spans(times)[0] is None and spans(times)[1]:
                        return {"rdx": ((SPAN, spans(v)[0], spans(times)[1]),) + v[1:]}
            return {}
        if src.type == X86_OP_IMM:
            return {dst: ((SPAN, None, (src.imm + (1 << 63)) % (1 << 64) - (1 << 63)), (), 0, 8, NONE)} if m == "movabs" else {}
        if src.type == X86_OP_REG:
            b = vals.get(self._reg(insn, src.reg))
        elif src.type == X86_OP_MEM and src.mem.base and not src.mem.index and of_object(v := vals.get(self._reg(insn, src.mem.base))) and v[3] == 8:
            b = step(v, src.mem.disp, 8)
        if m == "sub" and of_object(a) and of_object(b) and a[1] and b[1] and a[0] == b[0] and a[1] == b[1][:-1] + (b[1][-1] + growing.LAST,) \
                and a[2:4] == b[2:4] == (0, 8):
            return {dst: ((SPAN, b[:2], 0), (), 0, 8, b[4])}
        if m == "add" and spans(a)[0] is not None and spans(a)[0] == spans(b)[0] and spans(b)[1] == 0:
            return {dst: ((SPAN, spans(a)[0], spans(a)[1] + (1 << 64)),) + a[1:]}      # n * x + x, where imul took n's first bit for a sign
        return {}

    def _divided(self, insn, ops, at: int, vals: Dict, guards: FrozenSet, rec: Walk):
        """`sar r, k` on a SPAN: what it divides by is how long an element is."""
        v = vals.get(self._reg(insn, ops[0].reg)) if len(ops) == 2 and ops[0].type == X86_OP_REG and ops[0].size == 8 and ops[1].type == X86_OP_IMM else None
        place, by = spans(v)
        if place is not None and (n := growing.divisor(by, ops[1].imm)):
            rec.use(place + (0, 8, v[4]), guards, growing.COUNTS, n, at)

    def _setting(self, insn, op, size: int, vals: Dict) -> Optional[Tuple]:
        """The setting, or the float parameter as it came, a register or a frame slot holds, moved whole by `size` bytes."""
        v = vals.get(self._reg(insn, op.reg) if op.type == X86_OP_REG else self._place(insn, op, vals) if op.type == X86_OP_MEM and not op.mem.index else None)
        return v if v is not None and isinstance(v[0], tuple) and v[0][0] in (SETTING, GIVEN) and size >= v[3] else None

    def _value(self, insn, m, ops, vals) -> Optional[Tuple]:
        """What an instruction leaves in its destination register: a value moved on by a constant, the value of a
        place, or a constant."""
        dst, src = ops[0], ops[1] if len(ops) == 2 else None
        if m in ("sbb", "and") and src is not None and src.type == X86_OP_REG and dst.size == src.size == 8:
            return self._unless_null(m, self._reg(insn, dst.reg), self._reg(insn, src.reg), vals)
        if m in ("add", "lea") and src is not None and dst.size == 8:
            for r in (dst.reg, src.reg) if m == "add" and src.type == X86_OP_REG else (src.mem.base, src.mem.index) if m == "lea" and src.mem.index else ():
                v = vals.get(self._reg(insn, r))
                if self._records(v) and (m == "add" or not src.mem.disp):
                    return v                            # another of the category's, by its number
        if m in ("dec", "inc", "add", "sub"):
            by = 1 if m in ("dec", "inc") else src.imm if src is not None and src.type == X86_OP_IMM else None
            return self._moved(vals.get(self._reg(insn, dst.reg)), -by if m in ("dec", "sub") else by, dst.size) if by is not None else None
        if m.startswith("set"):
            return (TRUTH, NONE), (), 0, 1, NONE
        if src is None:
            return None
        if m in ("xor", "xorps") and src.type == X86_OP_REG and src.reg == dst.reg:
            return num(0)
        if m == "lea":
            at = self._address(insn)
            if at is not None:
                return IMAGE, (), at, 8, NONE
            return self._moved(vals.get(self._reg(insn, src.mem.base)) if src.mem.base and not src.mem.index else None, src.mem.disp, dst.size)
        if m in MOVES | COPIES:
            v = self._setting(insn, src, min(src.size, dst.size), vals)
            if v is not None:
                return v
            if src.type == X86_OP_MEM and src.mem.base == X86_REG_RIP and not src.mem.index:
                at = insn.address - self.base + insn.size + src.mem.disp
                if at in self.looks.kept and m == "mov" and src.size == 8:
                    return (KEPT, self.looks.kept[at]), (), 0, 8, NONE
                at = self.pe.section_of(at)
                return (CONST, (), 0, src.size, NONE) if at is not None and not at.writable else None
        if m not in MOVES:
            return None
        if src.type == X86_OP_IMM:
            return num(src.imm) if dst.size >= 4 else None
        if src.type == X86_OP_REG:
            v = vals.get(self._reg(insn, src.reg))
            if v is None or v[0] == NUM or isinstance(v[0], tuple):
                return v if m == "mov" and dst.size >= 4 or v is not None and v[:3] == (NUM, (), 0) else None
            if v[0] in (FRAME, IMAGE) or not v[1] or v[2]:   # a parameter as it came, or an address
                return v if m == "mov" and dst.size == 8 else None
            return v if src.size >= v[3] else None      # a part of a field's value is not followed
        if src.type != X86_OP_MEM or src.mem.index or not src.mem.base:
            return None
        v = vals.get(self._reg(insn, src.mem.base))
        if v is not None and v[0] != FRAME:
            return self._read(v, src.mem.disp, src.size)
        slot = self._place(insn, src, vals)
        return vals.get(slot) if slot is not None and src.size == 8 and m == "mov" else None

    @staticmethod
    def _unless_null(m: str, a: str, b: str, vals: Dict) -> Optional[Tuple]:
        """What MSVC makes of an address where it is converted to one of a base further on, which null stays (`lea rcx, [rax + 8]; neg rax;
        sbb rax, rax; and rax, rcx`): the carry flag becomes a mask, and the mask leaves the address, or 0 where the first is null."""
        if m == "sbb":
            return vals.get("carry") if a == b else None
        for mask, v in ((vals.get(a), vals.get(b)), (vals.get(b), vals.get(a))):
            if mask is not None and isinstance(mask[0], tuple) and mask[0][0] == ASKED and of_object(v) and v[3] == 8 and v[:2] == mask[0][1][:2]:
                return v
        return None

    @staticmethod
    def _moved(v: Optional[Tuple], by: int, size: int) -> Optional[Tuple]:
        """A value with a constant added: an address (8 bytes wide), a virtual function's number, or a constant."""
        if v is None:
            return None
        if v[0] == NUM:
            return num(v[2] + by) if size >= 4 else None
        if is_record(v):
            return v if by % RECORD["size"] == 0 and size == 8 else None        # the next one
        if isinstance(v[0], tuple):
            return v[:2] + (v[2] + by,) + v[3:] if v[0][0] in (SLOT, TAG) and size == 4 else None
        if of_object(v) and v[1] and not v[2] and v[3] <= 4 and size == 4:
            return (TAG, v[:2]), (), by, 4, beside(v)
        return v[:2] + (v[2] + by,) + v[3:] if v[3] == size == 8 else None

    @staticmethod
    def _put(vals: Dict, place, value, size: int = 8):
        """Store into a register or a frame slot; a slot written loses every value it overlaps."""
        if place is None:
            for k in [k for k in vals if isinstance(k, tuple)]:
                del vals[k]                             # somewhere in a frame not known
            return
        if isinstance(place, tuple):
            for k in [k for k in vals if isinstance(k, tuple) and k[1] < place[1] + size and place[1] < k[1] + 8]:
                del vals[k]
        else:
            vals.pop(place, None)
        if value is not None:
            vals[place] = value


# -- a function and all it calls ------------------------------------------------------------------------
class Still(ObjWalks):
    """Walks of short functions in which no call moves anything: what `moves` reads. A walk that asked it of walks like itself would wait for those of all
    that is called below it, some hundred calls down, and what it said of functions that call each other would depend on which was read first."""

    most = SHORT

    def _moved_on(self, _t, _vals, _guards, _rec) -> Dict:
        return {}


def carried(guards: Iterable[Tuple], given: Tuple) -> FrozenSet:
    """A callee's guards as its caller's, by what each parameter was given; one on an object the caller does not
    follow is dropped."""
    out = set()
    for g in guards:
        root, path, moved = g[1]
        v = given[root]
        if v is None or v[3] != 8:
            continue
        if g[0] == DEF:
            if path or not v[2]:
                out.add(of_class(v[0], v[1] + (v[2] + path[0],) + path[1:] if path else v[1], g[2]))
            continue
        out.add((g[0], (v[0], v[1] + (v[2] + path[0],) + path[1:], moved) if path else (v[0], v[1], v[2] + moved)) + g[2:])
    return frozenset(out)


def bound(given: Optional[Tuple], b: Tuple) -> Optional[Tuple]:
    """The value a callee is given, `given` by its caller's own parameters, `b` what the caller's were: a value
    (path, moved, width) from the object; None past DEEP steps or through a value narrower than an address."""
    if given is None or b[given[0]] is None:
        return None
    path, moved, width = b[given[0]]
    _root, p, d, w = given[:4]
    if not p:
        return (path, moved + d, width) if not d or width == 8 else None
    if width != 8 or len(path) + len(p) > DEEP:
        return None
    return path + (moved + p[0],) + p[1:], d, w


def placed(root: int, place: Tuple, b: Tuple) -> Optional[Tuple]:
    """Where a place of a callee's lies in the object, by what its parameters were; () for a parameter that is
    no field's value as it came."""
    v = b[root]
    if v is None:
        return None
    path, moved, width = v
    if not place:
        return path if not moved else ()
    return path + (moved + place[0],) + place[1:] if width == 8 and len(path) + len(place) <= DEEP else None


def tested(guards: Iterable[Tuple], b: Tuple) -> FrozenSet[Tuple]:
    """The object's places compared with a constant, by a callee's guards and what its parameters were."""
    out = set()
    for g in guards:
        if g[0] == BESIDE:
            root, path, moved = g[1]
            p = placed(root, path + (moved + g[2],) if path else (moved + g[2],), b)
            if p:
                out.add(p)
    return frozenset(out)


def in_doubt(p: Tuple, compared: Iterable[Tuple]) -> bool:
    """A place lies beside one compared with a constant, so what it is then it may not be otherwise."""
    return any(t[:-1] == p[:-1] and 0 < abs(t[-1] - p[-1]) <= NEAR for t in compared)


class Reached:
    """What a function and all it calls do with one object, by the class it has there: places {(class, path):
    {(use, width): (function, address)}}; past {(function, class): the offsets outside the class's object the function
    reaches, or below the address inside it that it is handed}; asked {(class, path): the ClassDef records the object
    behind the pointer there is asked for}; handed {(class, path): {(function, parameter)}}, the functions a field's value is handed to as it
    came; given {(class, path): {(function, parameter)}}, those handed the address of a place in the object; images
    {(class, path): the addresses in the image stored there}; through {(class, a table's path): the calls
    through it, (function, slot, address, size, whether a tail jump)}; whole {(function, parameter, class): the last
    offset of it the function itself uses}, for each parameter given the object itself."""
    __slots__ = ("places", "past", "asked", "handed", "given", "images", "through", "whole", "born")

    def __init__(self):
        self.places: Dict[Tuple, Dict] = {}
        self.past: Dict[Tuple, List[int]] = {}
        self.asked: Dict[Tuple, Set[int]] = {}
        self.handed: Dict[Tuple, Set[Tuple[int, int]]] = {}
        self.given: Dict[Tuple, Set[Tuple[int, int]]] = {}
        self.images: Dict[Tuple, Set[int]] = {}
        self.through: Dict[Tuple, Set[Tuple[int, int, int, int, bool]]] = {}
        self.whole: Dict[Tuple, int] = {}
        self.born: Dict[Tuple, Set[Tuple[int, int]]] = {}


class Reach:
    """Every place of an object that a function and all it calls reach. `narrow(cls, guards)`: the class an object
    of class cls or one below it has where the guards on it hold, None where none can (objclass.py)."""

    def __init__(self, walks: ObjWalks, narrow, depth: int = CALLS):
        self.walks, self.narrow, self.depth, self.deepest = walks, narrow, depth, 0

    def _class_under(self, cls, guards: FrozenSet, b: Tuple):
        """(whether the code runs as far as is known, the root object's class there); a guard on an object whose
        class is not known stops it, but for one that says what the object is not."""
        mine = []
        for g in guards:
            root, path, moved = g[1]
            v = b[root]
            if v is None or g[0] == BESIDE:
                continue
            at = (v[0] + (v[1] + path[0],) + path[1:], moved) if path else (v[0], v[1] + moved)
            if at == ((), 0):
                mine.append(g)
            elif g[0] != SAYS or g[4]:
                return False, cls
        cls = self.narrow(cls, mine) if mine else cls
        return cls is not None, cls

    @staticmethod
    def _told(use: str, size: int, tell: Tuple) -> str:
        """What a store puts there, a function's own parameter by what its caller told it is."""
        own = use[len(SET) + 1:]
        if not own.isdigit():
            return use
        v = tell[int(own)] if tell else None
        return f"{SET} {v[1]}" if v is not None and fits(v[2], size) else SET

    def read(self, fn: int, cls, size, given: Tuple = (((), 0, 8), None, None, None), tell: Tuple = ()) -> Reached:
        """What fn does with an object of the class cls it runs on (size(class): its exact size). `given`: what its parameters are, and the objects it makes;
        `tell`: what their values are, by position as in "set <i>" (`told`), () where nothing says it."""
        out = Reached()
        first = (fn, given, cls, NONE, tell, ())
        seen, layer = {first}, [first]
        for n in range(self.depth):
            self.deepest = max(self.deepest, n if layer else 0)
            nxt = []
            for f, b, top, under, tell, new in layer:
                if not self.walks.pe.is_exec(f):
                    continue
                w = self.walks.walk(f)
                b += (None,) * (len(PARAMS) + len(w.news) - len(b))
                low = {root: place[0] for root, place, _g in w.uses if place and place[0] < 0 and b[root] is not None}
                below = {(top, off) for root, off in low.items() if not b[root][0]}
                there = tuple(None if i in low and v[0] else v for i, v in enumerate(b))    # a block's header, not the object's
                fresh = (new or (None,) * len(PARAMS)) + tuple((f, n[1]) for n in w.news)       # the new object at each root
                rows, whole = [], {}
                for (root, place, guards), uses in w.uses.items():
                    p = placed(root, place, there if place else b)
                    if p == () and not place and b[root][0] and ("pointer", 8) in uses:
                        p, uses = b[root][0], {("pointer", 8): uses["pointer", 8]}      # an address the field's leads to
                    if p:
                        runs, mine = self._class_under(top, guards, b)
                        if runs:
                            doubt = "?" if in_doubt(p, under | tested(guards, b)) else ""
                            copies = bool(place) and root == 0 and all(w.copied.values())
                            rows.append((p, mine, None if place else b[root][2], uses, doubt, copies))
                            if place and mine == top and b[root] == ((), 0, 8) and p[0] >= 0:
                                whole[root] = max(p[0], whole.get(root, 0))
                for (root, path, moved), records in w.checks.items():
                    p = placed(root, path, there) if not moved else None
                    if p and 0 <= p[0] < size(top):
                        out.asked.setdefault((top, p), set()).update(records)
                over = below | {(mine, p[0]) for p, mine, _w, uses, _d, _c in rows if len(p) == 1
                                and (p[0] < 0 or p[0] + min(growing.widths(uses)) > size(mine))}
                for mine, off in sorted(over):
                    have = out.past.setdefault((f, mine), [])
                    if off not in have:
                        have.append(off)
                if any(mine == top for mine, _off in over) and f != fn:
                    continue                            # called on an object cast down in a way not read
                for root, last in whole.items():
                    if last < size(top):
                        out.whole[f, root, top] = max(last, out.whole.get((f, root, top), 0))
                for p, mine, width, uses, doubt, copies in rows:
                    if (mine, p[0]) in over:
                        continue
                    for (use, n), at in uses.items():
                        if use.startswith(OWN):
                            r = int(use[len(OWN):])
                            use = "address" if fresh[r] is not None or b[r] is not None and not b[r][0] else "store"
                        if width is not None and n != width:
                            continue                    # read wider or narrower than what was handed on
                        if use.startswith(SET):
                            use = self._told(use, n, tell) if not copies or use != SET else f"{growing.COPY}{f:#x}"
                        elif arrays.sized(use) is None and use not in growing.USES:
                            use += doubt
                        have = out.places.setdefault((mine, p), {})
                        have[(use, n)] = min((f, at), have.get((use, n), (f, at)))
                for (root, place, guards), addresses in w.images.items():
                    p = placed(root, place, there)
                    runs, mine = self._class_under(top, guards, b) if p else (False, None)
                    if runs and (mine, p[0]) not in over:
                        out.images.setdefault((mine, p), set()).update(addresses)
                for (root, place, guards), made in w.born.items():
                    p, those = placed(root, place, there), {fresh[r] for r in made} - {None}
                    runs, mine = self._class_under(top, guards, b) if p and those else (False, None)
                    if runs and (mine, p[0]) not in over:
                        out.born.setdefault((mine, p), set()).update(those)
                for (root, place, guards), calls in w.through.items():
                    p = placed(root, place, there)
                    runs, mine = self._class_under(top, guards, b) if p else (False, None)
                    if runs and (mine, p[0]) not in over:
                        out.through.setdefault((mine, p), set()).update((f,) + c for c in calls)
                for t, given, guards, says in w.calls:
                    runs, mine = self._class_under(top, guards, b)
                    if not runs:
                        continue
                    if t == f:                          # an address it moved is the next one of a row
                        given = tuple(g if g is None or g[1] or not g[2] else None for g in given)
                    says = tuple((tell[v[1]] if tell else None) if v is not None and v[0] == GIVEN else v for v in says)
                    made = tuple(fresh[g[0]] if g is not None and g[1:4] == ((), 0, 8) else None for g in given)
                    k = (t, tuple(bound(g, there) for g in given), mine, under | tested(guards, b), says if any(says) else (), made if any(made) else ())
                    for i, v in enumerate(k[1]):
                        if v is not None and v[0] and not v[1] and v[2] == 8:
                            out.handed.setdefault((mine, v[0]), set()).add((t, i))
                        elif v is not None and v[1] and v[2] == 8:
                            out.given.setdefault((mine, v[0] + (v[1],)), set()).add((t, i))
                    if any(k[1]) and k not in seen:
                        seen.add(k)
                        nxt.append(k)
            layer = nxt
        return out
