# SPDX-License-Identifier: MIT
"""What the implementations of a script class's virtual accessors read and store (sdkgen/slotaccess.py,
roadmap 3.6), on made-up rows (no exe needed), and the Steam exe's."""

import json
import os
import types

from sdkgen.arguments import MethodPaths, compare_arguments
from sdkgen.bindings import BindingReader
from sdkgen.catalog import compare as compare_builds, compare_md
from sdkgen.hierarchy import view
from sdkgen.slotaccess import handed, neutral, pushed_register, read
from tests.test_derive import b

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLASSES = {
    "Root": {"name": "Root", "parent": None, "children": ["Mid"], "vtable": {"status": "resolved", "slots": ["0x1", "0x10", "0x20"]}},
    "Mid": {"name": "Mid", "parent": "Root", "children": ["Leaf"], "vtable": {"status": "abstract"}},
    "Leaf": {"name": "Leaf", "parent": "Mid", "children": [], "vtable": {"status": "resolved", "slots": ["0x2", "0x11", "0x20"]}},
}


def result(slot=1, register="rax", conv=(), kind="slot"):
    return {"value": {"from": "call", "call": {"kind": kind, "slot": slot}, "register": register, "width": 1,
                      "conv": list(conv)}, "c_type": "bool"}


FALSE = {"value": {"from": "constant", "value": 0}, "c_type": "bool"}


def pushes(*values):
    return {"class": "Root", "member": "GetVisible", "results": [{"position": 1, "pushes": list(values)}], "flows": []}


def hands(*params, slot=2, rcx="self", member="SetVisible"):
    return {"class": "Root", "member": member, "results": [],
            "flows": [{"target": {"kind": "slot", "slot": slot}, "rcx": rcx, "params": list(params)}]}


def param(arg=2, via="rdx", c_type="bool", conv=(), through=()):
    return {"arg": arg, "via": via, "c_type": c_type, "conv": list(conv), "through": list(through)}


def test_the_register_a_getters_slot_returns_in():
    assert pushed_register(pushes(result()), 1) == "rax"
    assert pushed_register(pushes(result(), FALSE), 1) == "rax"                     # a null self's false
    assert pushed_register(pushes(result(register="xmm0", conv=["f2i"])), 1) == "xmm0"
    assert pushed_register(pushes(FALSE), 1) is None
    assert pushed_register(pushes(result(slot=2)), 1) is None
    assert pushed_register(pushes(result(), result(slot=2)), 1) is None             # another slot's on another path
    assert pushed_register(pushes(result(), result(register="xmm0")), 1) is None
    assert pushed_register(pushes(result(conv=["mulss 0.5"])), 1) is None           # not the value itself
    two = pushes(result())
    two["results"].append(two["results"][0])
    assert pushed_register(two, 1) is None and pushed_register({}, 1) is None


def test_the_register_a_setter_hands_its_argument_in():
    assert handed(hands(param()), 2) == ("rdx", "bool")
    assert handed(hands(), 2) is None                                               # not handed on
    assert handed(hands(param(), slot=1), 2) is None
    assert handed(hands(param(), rcx=None), 2) is None                              # another object's slot
    assert handed(hands(param(arg=1)), 2) is None
    assert handed(hands(param(conv=["f2i"])), 2) is None
    assert handed(hands(param(through=["0x9"])), 2) is None
    assert handed(hands(param(), param(via="r8")), 2) is None                       # in two registers


def _read(binds, rows, classes=None, facts=None):
    """slotaccess.read over readings given by function, and the questions it asked of them."""
    facts, asked = facts or {}, []

    def ask(what, default):
        def one(f, *how):
            asked.append((what, f) + how)
            return facts.get((what, f), default)
        return one
    got = read(rows, binds, view(classes or CLASSES), ask("path", None), ask("stored", None), ask("written", None),
               ask("into", []))
    return got, asked


def test_each_implementation_is_read_as_a_method_is():
    """One entry per binding with every implementation the tables under self hold, each read in the
    register the handler uses; a bool's stores are read as a bool's."""
    place = {"offsets": ["0x18"], "kind": "i8"}
    binds = [b("Root", "SetVisible", vslots=[2], args=2, results=0), b("Root", "GetVisible", vslots=[1])]
    rows = [hands(param()), pushes(result(), FALSE)]
    got, asked = _read(binds, rows, facts={("path", 0x11): dict(place, truth=True), ("stored", 0x20): {"2": [place]},
                                           ("into", 0x20): [place]})
    assert got == [
        {"binding": "Root:GetVisible", "self_class": "Root", "slot": 1, "kind": "get", "register": "rax", "c_type": "bool",
         "implementations": [{"function": "0x10", "classes": ["Root"]},
                             {"function": "0x11", "classes": ["Leaf"], "path": dict(place, truth=True)}]},
        {"binding": "Root:SetVisible", "self_class": "Root", "slot": 2, "kind": "set", "register": "rdx", "c_type": "bool",
         "implementations": [{"function": "0x20", "classes": ["Leaf", "Root"], "stored": [place], "into": [place]}]}]
    assert asked == [("stored", 0x20, {2: "rdx"}, {2}), ("written", 0x20, {2: "rdx"}), ("into", 0x20, "rdx", True),
                     ("path", 0x10, {"rax"}), ("path", 0x11, {"rax"})]
    area = [hands(param(c_type="void*"), member="SetArea")]
    got, asked = _read([b("Root", "SetArea", vslots=[2], args=2, results=0)], area)
    assert asked[0] == ("stored", 0x20, {2: "rdx"}, set()) and asked[2] == ("into", 0x20, "rdx", False)


def test_every_field_a_setter_puts_its_value_in():
    """`into`: the fields of the object itself the argument is stored in, a bool's truth too, and those a
    value made from it is written to, whether or not the rest is known."""
    m = MethodPaths.__new__(MethodPaths)
    whole, truth = {"rdx": {((0x18,), "i8")}}, {"rdx": {((0x18,), "i8"), ((0x1C,), "i8")}, "r8": {((0x40,), "i8")}}
    m.sp, m.spt = (types.SimpleNamespace(stores=lambda f, got=got: got) for got in (whole, truth))
    writes = [((0x20,), "i32", frozenset({"rdx", "old"})), ((0x28,), "i32", frozenset({"r8"})),
              ((0x30, 0x8), "i8", frozenset({"rdx"}))]
    m.wp = types.SimpleNamespace(writes=lambda f: writes)

    def places(is_bool):
        return [(p["offsets"], p["kind"]) for p in m.into(0x10, "rdx", is_bool)]
    assert places(False) == [(["0x18"], "i8"), (["0x20"], "i32")]
    assert places(True) == [(["0x18"], "i8"), (["0x1c"], "i8"), (["0x20"], "i32")]
    m.wp = types.SimpleNamespace(writes=lambda f: None)                             # its writes not known
    m.sp = types.SimpleNamespace(stores=lambda f: {"rdx": None})                    # where it goes neither
    assert places(False) == [] and places(True) == [(["0x18"], "i8"), (["0x1c"], "i8")]
    m.spt = types.SimpleNamespace(stores=lambda f: None)
    assert places(True) == []


def test_only_a_call_of_one_slot_is_read():
    rows = [pushes(result())]
    for extra in ({"vslots": [1, 2]}, {"vslots": [1], "calls": ["0x9"]}, {"vslots": [1], "fields": {"0x18": ["r:i8"]}},
                  {"vslots": [1], "args": 2}, {"vslots": [1], "results": 0}, {"vslots": [1], "self_class": "Script"}):
        assert _read([b("Root", "GetVisible", **extra)], rows)[0] == [], extra
    assert _read([b("Root", "GetVisible", vslots=[1])], rows)[0] != []
    assert _read([b("Root", "GetVisible", vslots=[1])], [])[0] == []


def _row(function="0x10", classes=("A",), **facts):
    return {"binding": "A:GetX", "self_class": "A", "slot": 1, "kind": "get", "register": "rax", "c_type": "bool",
            "implementations": [{"function": function, "classes": list(classes), **facts}]}


def test_the_builds_read_the_accessors_alike():
    """By binding and by the classes that hold each implementation, never by address."""
    place = {"offsets": ["0x18"], "kind": "i8"}
    assert neutral([_row(path=place)]) == neutral([_row("0x99", path=place)])
    for other in (_row(path=place), _row(path=dict(place, kind="i32")), _row(classes=("B",)), _row(stored=[place]),
                  _row(written=place), _row(into=[place])):
        assert neutral([_row()]) != neutral([other]), other

    def cat(rows):
        return {"arguments": {"bindings": [], "globals": [], "slot_accessors": rows}, "classes": []}
    assert compare_arguments(cat([_row(path=place)]), cat([_row("0x99", path=place)]))["accessors_agree"]
    assert not compare_arguments(cat([_row(path=place)]), cat([_row()]))["accessors_agree"]

    def build(name, rows):
        return {"build": {"name": name}, "bindings": [], "classes": [], "arguments": cat(rows)["arguments"]}
    line = "| What the implementations of virtual accessors return and store, alike (roadmap 3.6) | "
    same = compare_builds(build("a", [_row(path=place)]), build("b", [_row("0x99", path=place)]))
    other = compare_builds(build("a", [_row(path=place)]), build("b", [_row()]))
    assert same["agree"] and line + "yes |" in compare_md(same).splitlines()
    assert not other["agree"] and line + "no |" in compare_md(other).splitlines()


def test_the_builds_read_a_methods_fields_alike():
    """What each named method returns, stores and writes of its object is compared too."""
    def cat(**facts):
        f = {"name": "A::GetX", "ret": "bool", "params": [], "status": "MEASURED", "function": "0x10", **facts}
        return {"arguments": {"bindings": [], "globals": [], "functions": {"functions": [f], "statics": []}}, "classes": []}
    path = {"offsets": ["0x18"], "kind": "i8", "truth": True, "conv": None}
    assert compare_arguments(cat(path=path), cat(path=path, function="0x99"))["functions_agree"]
    for facts in ({}, {"path": dict(path, truth=False)}, {"path": path, "stored": {"2": []}}, {"path": path, "written": {"2": {}}}):
        assert not compare_arguments(cat(path=path), cat(**facts))["functions_agree"], facts


def test_the_virtual_accessors_of_the_steam_exe(steam_flow):
    """arguments.json's slot_accessors is what the Steam exe gives, read as the scan reads it: GameBase's
    GetVisible returns whether its byte at +0xE9 is nonzero, CCharacter's own implementation +0x2C13's."""
    with open(os.path.join(ROOT, "data", "steam-1.21", "arguments.json"), encoding="utf-8") as f:
        data = json.load(f)
    with open(os.path.join(ROOT, "data", "steam-1.21", "classes.json"), encoding="utf-8") as f:
        classes = json.load(f)["classes"]
    m = MethodPaths(steam_flow.af, classes, steam_flow.side)
    got = read(data["bindings"], [BindingReader.to_json(x) for x in steam_flow.raw], view({c["name"]: c for c in classes}),
               m.path, m.stored, m.written, m.into)
    assert got == data["slot_accessors"] and len(got) == 39
    visible = next(a for a in got if a["binding"] == "GameBase:GetVisible")
    assert {i["path"]["offsets"][0]: len(i["classes"]) for i in visible["implementations"]} == \
        {"0xe9": 296, "0x2c13": 2, "0x428": 1}
