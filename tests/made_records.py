# SPDX-License-Identifier: MIT
"""Records of the database's types made up byte by byte, for the tests that read them two ways: with the game's
getters, run on an exe (tests/test_database.py), and with the structs of include/sow/db/, compiled (tests/test_emit_db.py)."""

import struct

from sdkgen.database import BOUND, CATEGORY, DATABASE, MADE, NUMBER, RECORD
from sdkgen.schemas import SETTING_SIZE
from sdkgen.startup import After

FLOATS = {"vector2": 2, "vector3": 3, "vector4": 4}
CURVES = {"float curve": "<ff", "int curve": "<fi", "color curve": "<fI", "vector curve": "<f3f", "texture curve": "<fI"}
SORTED, NAMED, NATIVE = 1, 2, 0x10


def rows_of(t):
    """A type's settings, a group's bounds as the strings they are."""
    return [{"type": "string", **s} if "group" in s else s for s in t["settings"]]


def once(t):
    """{the name of each setting that has a name of its own: its place}."""
    names = [s["name"].lower() for s in t["settings"]]
    return {s["name"]: i for i, s in enumerate(t["settings"]) if "type" in s and names.count(s["name"].lower()) == 1}


class Laid:
    """A database with one record of each of `types` that holds every setting (its values the `way`-th choice), one that
    holds none, and a copy of the types' declarations, a parent's before its children's. `by_hash`: their descriptors lie
    in the order of their hashes (flag 1), else in the type's. `flags`: more of a record's. What it holds of the settings
    is in `self.values`: {(type, setting): [value, ...]}, as C++ or the game returns it."""

    def __init__(self, types, enums, hash_of, way=0, by_hash=False, flags=0):
        self.types, self.enums, self.hash_of, self.way, self.by_hash = types, enums, hash_of, way, by_hash
        self.mem = bytearray(0x100)
        self.kinds, self.blobs, self.values, self.places, self.sizes = {}, {}, {}, {}, {}
        names = {f"Cat/{i}": t for i, t in enumerate(types)}
        for w in (0, 1):                                 # what the values of both ways lead to, in one order
            for t in types:
                for i, s in enumerate(rows_of(t)):
                    for j in range(self.many(s)):
                        self.blobs[self.key(t), i, j, w] = self.lead(s, i, j, w)
        for t in types:
            self.kinds[self.key(t)] = self.declare(t)
        self.first = self.room(CATEGORY["size"] * len(types))
        order = sorted(names, key=hash_of)
        for k, name in enumerate(order):
            t, at = names[name], self.first + CATEGORY["size"] * k
            full, table = self.lay(t)
            home = self.room(2 * RECORD["size"])
            held = (("Full", len(rows_of(t)), full), ("None", 0, 0))
            for r, (rec, n, values) in enumerate(sorted(held, key=lambda x: hash_of(x[0]))):
                a = home + r * RECORD["size"]
                self.places[self.key(t), rec] = a
                self.put(a, RECORD, settings=(n, 1), hash=(hash_of(rec), 4),
                         flags=(NAMED | (SORTED if by_hash else 0) | flags, 1), descriptors=(table, 8), values=(values, 8), category=(at, 8), name=(self.text(rec), 8))
            self.places[self.key(t)] = at
            for (kind, i, _j, _w), held_in_place in self.blobs.items():      # as the loader leaves one: its holder's category
                if kind == self.key(t) and t["settings"][i].get("type") == "struct":
                    self.put(held_in_place, RECORD, flags=(SORTED, 1), category=(at, 8))
            self.put(at, CATEGORY, name=(self.text(name), 8), path=(self.text(t["path"]), 8), database=(MADE, 8),
                     type=(self.kinds[self.key(t)], 8), records=(2, 4), first_record=(home, 8), hash=(hash_of(name), 4))
        self.put(MADE, DATABASE, count=(len(types), 4), categories=(self.first, 8))

    @staticmethod
    def key(t):
        return f"{t['path']}/{t['name']}"

    # -- memory
    def room(self, size):
        at = len(self.mem)
        self.mem += bytes(size + 15 & ~15)
        return MADE + at

    def add(self, data):
        at = self.room(len(data))
        self.sizes[at] = len(data)
        self.mem[at - MADE:at - MADE + len(data)] = data
        return at

    def text(self, s):
        return self.add(s.encode() + b"\0")

    def put(self, at, layout, **values):
        for k, (v, size) in values.items():
            self.mem[at - MADE + layout[k]:at - MADE + layout[k] + size] = v.to_bytes(size, "little")

    # -- values
    @staticmethod
    def many(s):
        if s.get("count", 1) == 1 or s["type"] in CURVES:
            return 1
        return 2 if s["count"] == "any" else s["count"] if s["type"] == "bool" else min(s["count"], 3)      # bools past one place

    def lead(self, s, i, j, w):
        """What the j-th value of the i-th setting leads to, where it is held by its address."""
        n, kind = 1 + i + 40 * j + 3 * w, s["type"]
        if kind in ("string", "text"):
            return self.text(f"T{i}.{j}.{w}")
        if kind in FLOATS:
            return self.add(struct.pack(f"<{FLOATS[kind]}f", *(n + 0.25 * k for k in range(FLOATS[kind]))))
        if kind == "record" or kind == "struct":
            return self.room(RECORD["size"])
        if kind.endswith("curve"):
            values = [[n + k + m for m in range(3 if kind == "vector curve" else 1)] for k in range(2)]
            texts = b""
            if kind == "texture curve":                  # a key leads to its text, from where the curve begins
                values, texts = [[20], [23]], f"{n:02}\0{n + 1:02}\0".encode()
            return self.add(struct.pack("<I", 2) + b"".join(struct.pack(CURVES[kind], k, *v) for k, v in enumerate(values)) + texts)
        return 0

    def value(self, t, s, i, j, w):
        """(the 8 bytes a record holds, what a getter returns) of a setting's j-th value."""
        kind = s["type"]
        n = 1 + i + 40 * j + 3 * w
        if kind == "bool":
            return (i + j + w) % 2, (i + j + w) % 2
        if kind == "float":
            return struct.unpack("<I", struct.pack("<f", n + 0.5))[0], n + 0.5
        if kind == "enum":
            values = self.enums[s["enum"]]
            name, v = values[(1 + j + w) % len(values)]
            return self.hash_of(name), next(x for nm, x in values if self.hash_of(nm) == self.hash_of(name))
        if kind == "int":
            if "enum" in s:
                n = self.enums[s["enum"]][(1 + j + w) % len(self.enums[s["enum"]])][1]
            return n & 0xFFFFFFFF, n
        return (self.blobs[self.key(t), i, j, w],) * 2

    def lay(self, t):
        """(where the values of a type's full record lie, where its descriptors do)."""
        rows, bits, at, data = rows_of(t), 0, 0, []
        bools = sum(self.many(s) for s in rows if s["type"] == "bool")
        at = bools + 31 >> 5                             # the bools first, 32 to a place
        places, table, own = {}, [], once(t)
        for i, s in enumerate(rows):
            many, w = self.many(s), self.way if s["name"] in own else 0     # one no struct has a function of: alike both ways
            here = [self.value(t, s, i, j, w) for j in range(many)]
            self.values[self.key(t), s["name"]] = [v for _held, v in here]
            if s["type"] == "bool":
                first, bits = bits, bits + many
                for j, (held, _v) in enumerate(here):
                    places[first + j >> 5] = places.get(first + j >> 5, 0) | held << (first + j & 31)
            else:
                first, at = at, at + many
                places.update({first + j: held for j, (held, _v) in enumerate(here)})
            table.append((self.hash_of(s["name"]), NUMBER[s["type"]], many, first))
        if self.by_hash:
            table.sort()
        order = sorted((h, i) for i, (h, _k, _n, _f) in enumerate(table))
        kinds = [NUMBER["record"] if k == NUMBER["struct"] else k for _h, k, _n, _f in table]          # as the loader leaves them
        descriptors = self.add(b"".join(struct.pack("<IIBBBBHH", h, order[i][0], i, order[i][1], kinds[i], 0, n, f)
                                        for i, (h, _k, n, f) in enumerate(table)))
        return self.add(b"".join(struct.pack("<Q", places.get(k, 0)) for k in range(at))), descriptors

    def declare(self, t):
        """A copy of the type's declaration."""
        rows = rows_of(t)
        first = self.room(SETTING_SIZE * len(rows))
        for i, s in enumerate(rows):
            count = {"any": 0xFFFFFFFF}.get(s.get("count", 1), s.get("count", 1))
            row = struct.pack("<4Q6I2Q", self.text(s["name"]), 0, 0, 0, self.hash_of(s["name"]), NUMBER[s["type"]], count,
                              s.get("flags", 0), BOUND, 0, 0, i)
            self.mem[first - MADE + SETTING_SIZE * i:first - MADE + SETTING_SIZE * (i + 1)] = row
        return self.add(struct.pack("<8Q", first, len(rows), self.text(t["name"]), 0, self.text(t["path"]),
                                    self.kinds.get(t["parent"], 0), 0, t.get("flags", 0)))



class On(After):
    """A function of the game run on what `Laid` made, laid under everything the function itself stores."""

    def __init__(self, pe, memory, quiet, insns, region):
        super().__init__(pe, memory, quiet, insns)
        self.region = region

    def _bytes(self, addr, size):
        at = addr - MADE
        if 0 <= at < len(self.region) and addr not in self.mem:
            return list(self.region[at:at + size])
        return super()._bytes(addr, size)

    def result(self, kind):
        """What a getter of a setting of this kind returned, as `Laid.values` has it."""
        if kind == "float":
            got = self.xmm.get("xmm0", [None])[:4]
            return None if None in got else struct.unpack("<f", bytes(got))[0]
        rax = self.reg["rax"]
        return rax & 0xFF if kind == "bool" else (rax & 0xFFFFFFFF ^ 1 << 31) - (1 << 31) if kind in ("int", "enum") else rax
