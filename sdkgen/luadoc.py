# SPDX-License-Identifier: MIT
"""data/<build>/lua.json (roadmap 3.22): the script classes the game registers with its Lua (scriptapi.py), and what code outside the game needs
to run Lua in it (gamelua.py)."""

from __future__ import annotations

import json
from typing import Dict, List

from . import categories, gamelua, luahelpers, scriptapi
from .argflow import ArgFlow
from .arguments import to_json, type_names
from .bindings import Binding, BindingReader

POINTERS = ("Lua:Game", "Lua:Handle")               # the IDs that lead to data; the others are functions


def read(reader, hr, helpers: List[Dict], bindings: List[Dict], held: Dict[str, str], classes: List[Dict]) -> Dict:
    """lua.json's content. helpers: lua_helpers.json's; bindings: bindings.json's, which the registrations are held to; held: database.json's categories;
    classes: classes.json's."""
    api = scriptapi.read(reader, hr, held)
    against = scriptapi.against(api, bindings)
    return {**gamelua.GameLua(reader, hr).read(helpers, int(api["class_registrar"], 16)), **api, "against_handlers": against,
            "others": others(reader, hr, api, against["only_registered"], bindings, held, classes)}


def others(reader, hr, api: Dict, names: List[str], bindings: List[Dict], held: Dict[str, str], classes: List[Dict]) -> Dict[str, Dict]:
    """What the functions whose handlers name no arguments take and give (`names`, and the global ones), as arguments.json says it of the others: {name: its count of
    arguments, what each is, its results}. The count is what the handler returns less what it does to the stack's top, both the same on all its paths;
    a function of which that is not known is left out."""
    af = ArgFlow(reader, luahelpers.rank_helpers([int(t, 16) for t in b["lua_fetches"]] for b in bindings), classes)
    said = type_names(af)
    named = {**{n: api["classes"][n.split(":")[0]]["functions"][n.split(":")[1]] for n in names}, **api["globals"]}
    rows = []
    for name, at in named.items():
        cls, _, member = name.rpartition(":")
        b = Binding(cls, member, int(at, 16), int(at, 16))
        BindingReader._handler_self(reader, b)
        effect = hr.stack.effect(b.handler)
        if effect is None or len(effect) != 1 or len(b.returns) != 1 or min(b.returns) < 0:
            continue
        b.results = min(b.returns)
        b.args = b.results - min(effect)
        rows.append((name, to_json(b, af.binding(b), said)))
    categories.name([r for _n, r in rows], held)
    return {n: {k: r[k] for k in ("lua_args", "lua_results", "args", "results")} for n, r in sorted(rows)}


def dump(doc: Dict, head: Dict) -> str:
    """lua.json's text, one function a line."""
    return json.dumps({**head, **doc}, indent=1) + "\n"


def functions(doc: Dict) -> Dict[str, str]:
    """{`Class:Function`: its handler} of every function the game registers."""
    return {f"{c}:{n}": f for c, row in doc["classes"].items() for n, f in row["functions"].items()}


def ids(doc: Dict) -> Dict[str, str]:
    """The address IDs of the bridge: `Lua:Load`; `Lua:Game`, the global the way to the Lua state begins at; `Lua:Handle`, the table of what the
    userdata of a game object holds."""
    return {**{f"Lua:{k}": v for k, v in doc["api"].items()}, "Lua:Game": doc["state"]["global"], "Lua:Handle": doc["handle"]}


def compare(a: Dict, b: Dict) -> Dict:
    """Two builds' lua.json: the same classes with the same bases and functions, the same way from the global to the state."""
    differ = [k for k in ("options",) if a[k] != b[k]] + [k for k in ("manager", "state") if a["state"][k] != b["state"][k]] \
        + sorted(set(a["api"]) ^ set(b["api"]))
    rows = [{c: (r["base"], r["alias"], sorted(r["functions"])) for c, r in d["classes"].items()} for d in (a, b)]
    differ += [c for c in sorted(set(rows[0]) | set(rows[1])) if rows[0].get(c) != rows[1].get(c)]
    differ += sorted({c for c, _n in set(a["records"].items()) ^ set(b["records"].items())} | set(a["globals"]) ^ set(b["globals"]))
    differ += [f"{x} read on no run" for d in (a, b) for x in d["unread"]]
    return {"classes": len(rows[0]), "functions": sum(len(r[2]) for r in rows[0].values()), "differ": differ}


def compare_line(r: Dict) -> str:
    return (f"| Script classes the game registers with its Lua, their functions, and the way to the Lua state, alike (roadmap 3.22) | "
            f"{len(r['differ'])} of {r['classes']} classes ({r['functions']} functions) differ {', '.join(r['differ'][:8])} |")


def report_lines(doc: Dict) -> List[str]:
    """The catalog report's section."""
    libs = [c for c, r in doc["classes"].items() if r["alias"] is None]
    against = doc["against_handlers"]
    lines = ["", "## The game's Lua (lua.json)", "", "| What | Count |", "| --- | --- |",
             f"| Script classes the game registers | {len(doc['classes']) - len(libs)} |",
             f"| Libraries (functions with no object) | {len(libs)}: {', '.join(libs)} |",
             f"| Functions | {len(functions(doc))} |",
             f"| Tables of a category's records, by their names | {len(doc['records'])} |",
             f"| Global functions of the game's own | {len(doc['globals'])}: {', '.join(doc['globals'])} |",
             f"| CONTROL: calls of the four registering functions no run reached | {len(doc['unread'])} |",
             f"| CONTROL: script functions whose handler checks its arguments under another name, or is another | {len(against['other_handler'])} |",
             f"| CONTROL: ... that nothing registers | {len(against['only_found'])} |",
             f"| Functions registered whose handler names no arguments | {len(against['only_registered'])} |", "",
             "The Lua state: [[[" + doc["state"]["global"] + "] + " + doc["state"]["manager"] + "] + " + doc["state"]["state"] + "]. What runs Lua: "
             + ", ".join(f"{k} {v}" for k, v in doc["api"].items()) + "."]
    return lines
