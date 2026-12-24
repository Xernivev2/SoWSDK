# SPDX-License-Identifier: MIT
"""The Lua helper classifier (roadmap item 1.2).

Against the Steam exe: values measured 2026-12-14, the same on GOG at its own
addresses. Without an exe: the rules that combine what the walk found.
"""

import copy

import pytest

from sdkgen import luahelpers as lh

# -- measured on the Steam exe --------------------------------------------------


@pytest.fixture(scope="session")
def steam_helpers(steam_table):
    from sdkgen.bindings import BindingReader
    reader = BindingReader(steam_table)
    binds, _meta = reader.read()
    out = lh.classify_helpers(reader, [BindingReader.to_json(b) for b in binds])
    return out, {h["helper"]: h for h in out["helpers"]}, lh.HelperReader(reader)


def _pick(h, *keys):
    return tuple(h.get(k) for k in keys)


FETCH = ("kind", "tag", "lua_type", "c_type", "register", "check", "convert")


def test_type_names_are_the_engines_own(steam_helpers):
    out = steam_helpers[0]
    assert out["type_names"]["tables"] == ["0x21dae30"] and out["type_names"]["index_offset"] == 1
    assert out["type_names"]["by_tag"] == {
        "-1": "no value", "0": "nil", "1": "boolean", "2": "userdata", "3": "number", "4": "string",
        "5": "table", "6": "function", "7": "userdata", "8": "thread", "9": "function",
        "10": "function", "11": "ui64", "12": "struct"}
    assert out["type_error"] == ["0x1d0ad68"]


def test_bool_fetcher(steam_helpers):
    """GameBase:SetVisible's argument 2: checktype(L, -1, 1), toboolean, setne al."""
    assert _pick(steam_helpers[1]["0x501444"], *FETCH) == \
        ("fetch", 1, "boolean", "bool", "al", "0x564af0", "0x564f70")


def test_number_fetchers(steam_helpers):
    """Lua numbers are float32: one fetcher returns it in xmm0, one truncates it into eax."""
    by = steam_helpers[1]
    assert _pick(by["0x56c0a8"], *FETCH) == ("fetch", 3, "number", "float", "xmm0", "0x564af0", "0x7b6e78")
    assert _pick(by["0x5009b0"], *FETCH) == ("fetch", 3, "number", "int32", "eax", "0x564af0", "0x5650f0")


def test_string_fetcher(steam_helpers):
    """The check reports the type name "string" (names[4 + 1]); tolstring returns TString + 0x14."""
    assert _pick(steam_helpers[1]["0x407b80"], *FETCH) == \
        ("fetch", 4, "string", "const char*", "rax", "0x5643e4", "0x564708")


def test_cookie_check_keeps_the_return_value(steam_helpers):
    """lua_tolstring calls __security_check_cookie after computing its result."""
    hr = steam_helpers[2]
    assert hr.cookie_check(0x8C3D50) and hr.preserves(0x8C3D50, 0)
    assert not hr.cookie_check(0x564AF0)


def test_casts(steam_helpers):
    by = steam_helpers[1]
    assert _pick(by["0x500904"], "kind", "class", "c_type", "register", "tag") == \
        ("cast", "CCharacter", "CCharacter*", "rax", None)
    # this one checks userdata (tag 7) through 0x4ff6d0 before its GameBase test
    assert _pick(by["0x4ff6ac"], "kind", "class", "c_type", "register", "tag", "lua_type") == \
        ("cast", "GameBase", "GameBase*", "rax", 7, "userdata")


def test_push_boolean(steam_helpers):
    assert _pick(steam_helpers[1]["0x1159618"], "kind", "tag", "lua_type", "c_type", "register") == \
        ("push", 1, "boolean", "bool", "dl")


def test_lua_remove_is_a_stack_move(steam_helpers):
    """Its last block is reached by two paths; the pop must be counted once."""
    assert _pick(steam_helpers[1]["0x565800"], "kind", "own_slots", "slots", "moves_slots") == \
        ("stack", -1, [-1], True)


def test_every_frequent_helper_is_accounted_for(steam_helpers):
    out, by, _hr = steam_helpers
    assert out["counts"] == {"cast": 35, "fetch": 5, "push": 6, "raises": 1, "shared": 2, "stack": 1}
    assert len(out["listed"]) == 254 and all(x["users"] < 5 for x in out["listed"])
    assert all(h["users"] >= 5 for h in out["helpers"])
    assert not any(x["kind"] == "unclassified" for x in by.values())
    hc = out["handler_control"]
    # 13 handlers count their arguments through another register (System:IsDayTime); 10 of them are
    # decided; System:ForceAISpawnWithName crashes on purpose on its one path (0x819104). Math:Ceiling
    # and ParticleSurface:Cast are decided since luastack follows the VM's table internals (their
    # least effect, as they call each other) and guards built inline (2026-12-16)
    assert (hc["checked"], hc["unknown"], hc["never_return"], hc["mismatched"]) == \
        (1549, 23, ["System:ForceAISpawnWithName"], [])


def test_pushes_through_calls(steam_helpers):
    """Five helpers push exactly one slot across their calls (tests/test_luaforms.py reads what)."""
    by = steam_helpers[1]
    for h in ("0x4fdf5c", "0x79fc30", "0x4ffc8c", "0x115d200", "0x1d0b7fc"):
        assert _pick(by[h], "kind", "slots", "through_calls") == ("push", [1], True), h


def test_struct_fetch_through_calls(steam_helpers):
    """0x407BAC pops its argument two calls down (a table read with lua_gettable), and looks the record it names up in the category it is given in rdx."""
    assert _pick(steam_helpers[1]["0x407bac"], "kind", "c_type", "register", "slots", "through_calls", "category") == \
        ("fetch", "db::Record*", "rax", [-1], True, "rdx")


def test_a_string_made_from_the_text_in_rdx(steam_helpers):
    """lua_pushlstring (0x408300; GameBase:GetName pushes through it) builds its slot on the stack:
    the tag, 4, at +0 and, at +8, what its one call makes from the caller's rdx (the text) and r8
    (its length). The text is the value; lua_pushstring (0x4082D8) tests it for null first."""
    out, _by, hr = steam_helpers
    lh.warm_up(hr, [int(h["helper"], 16) for h in out["helpers"]])
    assert _pick(hr.classify(0x408300), "kind", "tag", "lua_type", "c_type", "register") == \
        ("push", 4, "string", "const char*", "rdx")
    assert _pick(hr.classify(0x4082D8), "kind", "c_type", "register") == ("push", None, None)


def test_argerror_raises(steam_helpers):
    assert steam_helpers[1]["0x1d0aba4"]["kind"] == "raises"


def test_shared_method_bodies(steam_helpers):
    """Two helpers fetch their own arguments with the classified fetchers: shared method bodies."""
    by = steam_helpers[1]
    assert _pick(by["0x5013a8"], "kind", "fetches") == ("shared", ["0x407b80", "0x501444"])
    assert _pick(by["0x1c6624c"], "kind", "fetches") == ("shared", ["0x407b80"])


# -- the rules, without an exe ------------------------------------------------------


def test_combine_return_paths():
    assert lh.combine({("int32", "rax"), ("zero", "rax")}) == ("int32", "rax")
    assert lh.combine({("pointer", "rax"), ("zero", "rax"), ("none", None)}) == ("pointer", "rax")
    assert lh.combine({("float", "xmm0"), ("int32", "rax")}) == ("mixed", None)
    assert lh.combine({("zero", "rax")}) == ("zero", "rax")
    assert lh.combine({("none", None)}) == ("none", None)


def test_a_string_push_takes_its_text_from_rdx():
    """A push of one string (tag 4) whose value is what its one call makes from the caller's rdx
    and r8 pushes the text in rdx; a call given only one of them, a second call, or another tag
    proves nothing of the value."""
    hr = lh.HelperReader.__new__(lh.HelperReader)
    hr.name_tables = set()

    def push(tag, calls, value=("ret", 0x10)):
        w = lh.Walk()
        w.tags, w.values = [(0x20, 0, tag)], [(0x28, 0, value)]
        w.calls = [(0x18, t, False, args) for t, args in calls]
        out = hr._push(w)
        return out["c_type"], out["register"]
    text = {"rcx": ("off", None, 0x1B0), "rdx": ("L",), "r8": ("in", "rdx"), "r9": ("in", "r8")}
    assert push(4, [(0x10, text)]) == ("const char*", "rdx")
    assert push(4, [(0x10, {**text, "r9": ("imm", 3)})]) == (None, None)        # the length is not its own
    assert push(4, [(0x10, {**text, "r8": ("imm", 0)})]) == (None, None)        # nor the text
    assert push(4, [(0x10, text), (0x30, {})]) == (None, None)                  # two calls
    assert push(4, [(0x10, text)], ("ret", 0x30)) == (None, None)               # another call's value
    assert push(5, [(0x10, text)]) == (None, None)                              # a table, not a string


def test_c_type_of_each_kind():
    assert lh.c_type("bool", "boolean") == ("bool", "al")
    assert lh.c_type("float", "number") == ("float", "xmm0")
    assert lh.c_type("int32", "number") == ("int32", "eax")
    assert lh.c_type("pointer", "string") == ("const char*", "rax")
    assert lh.c_type("pointer", "userdata") == ("void*", "rax")
    assert lh.c_type("mixed", "number") == (None, None)


def _build(name, addr):
    """Two handlers that call one fetcher, at a different address in each build."""
    fetch = {"helper": addr, "users": 2, "kind": "fetch", "tag": 1, "lua_type": "boolean",
             "c_type": "bool", "register": "al"}
    return {"build": {"name": name},
            "bindings": [{"class": "GameBase", "member": "SetVisible", "lua_fetches": [addr, "0x9"]},
                         {"class": "GameBase", "member": "SetSolid", "lua_fetches": [addr]}],
            "lua_helpers": {"helpers": [fetch]}}


def test_compare_pairs_by_handler_not_by_address():
    r = lh.compare_by_handler(_build("steam", "0x501444"), _build("gog", "0x2303d4"))
    assert r == {"handlers": 2, "calls": 3, "differ": []}


def test_compare_catches_a_different_classification():
    gog = _build("gog", "0x2303d4")
    bad = copy.deepcopy(gog)
    bad["lua_helpers"]["helpers"][0]["c_type"] = "int32"
    r = lh.compare_by_handler(_build("steam", "0x501444"), bad)
    assert r["differ"] == ["GameBase:SetSolid", "GameBase:SetVisible"]
