# Cross-build check: gog-1.21 vs steam-1.21

Layouts come from the same source code, so every field below must agree. A disagreement is a reader bug until shown otherwise.

| Check | Result |
| --- | --- |
| Classes in both | 443 |
| Only in gog-1.21 | 0  |
| Only in steam-1.21 | 0  |
| parent differs | 0 of 443  |
| size differs | 0 of 443  |
| flags differs | 0 of 443  |
| abstract differs | 0 of 443  |
| create_hook differs | 0 of 443  |
| unknown30 differs | 0 of 443  |
| registered differs | 0 of 443  |
| cpp_base differs | 0 of 443  |
| slot_count differs | 0 of 436  |
| destructor differs | 0 of 436  |
| overrides differs | 0 of 436  |
| Lua bindings in both | 1574 |
| Bindings only in gog-1.21 | 0  |
| Bindings only in steam-1.21 | 0  |
| Bindings that decode differently (self, slots, fields, paths, argument counts) | 0 of 1574  |
| Lua helper calls classified differently, paired by handler | 0 of 1574 handlers (3678 calls)  |
| Bindings whose arguments go elsewhere (status, fetch, targets, parameters) | 0 of 1574  |
| Globals the bindings read, resolved alike (status, slots, size, stores, record name) | yes |
| Script classes' None, read alike (references, each metatable's types, reads typed) | yes |
| Member pointers and inner objects of ClassDef classes (roadmap 3.4), and the one class each holds, alike | yes |
| Non-virtual methods and free functions Lua reaches, named and typed alike (roadmap 1.7, 3.10) | yes |
| Fields named by the property their class's reader fills them with, alike (roadmap 3.6) | yes |
| What the implementations of virtual accessors return and store, alike (roadmap 3.6) | yes |
| Classes, members and singletons the exe's own texts name, alike (roadmap 3.12) | yes |
| What each class's table functions read of their parameters, alike per class and slot (roadmap 3.11) | yes |
| Classes whose overrides or undecided slots, or abstract floors, differ | 0 of 255  |
| Named slots whose signature differs (return type, parameters, status) | 0 of 64  |
| Unnamed slots of which the code proves something else (parameters, return type, proof) | 0 of 327  |
| Fields the classes' own functions use, the builds against each other (width, kind, sign: roadmap 3.13) | 0 of 7092  |
| ... one build showing more of the kind than the other | 3 AINodePatrol+0x2d8, CPlayerObj+0x2d08, CPlayerObj+0x2d0c |
| ... whose width one build alone proves | 0  |
| Pointers that lead to another object, or one of another class (roadmap 3.14) | 0  |
| References on one build alone, or of another type (roadmap 3.18) | 0  |
| Lists that grow, read otherwise on one build (roadmap 3.18) | 0  |
| Fields of what they lead to, the builds against each other | 0 of 11765  |
| Arrays in place on one build alone, or of another length or width (roadmap 3.18) | 0  |
| Record types and enums of the database that the exes declare otherwise (roadmap 3.15) | 0 of 3537 (27701 settings, 3793 values)  |
| Functions that return one setting (each build's own) | 10603 and 10603 |
| The database's modules, the types they list and its kept categories (roadmap 3.15) | alike: 6 modules, 3151 types, 1260 categories |
| Objects the game saves, by the names its save code gives them (roadmap 3.16) | 26 alike, 228 named values, 0 differ |
| What the code that works on the saved objects shows (roadmap 3.16) | 998 places alike, 35 on one build only, 31 pointers and keys, 72 lists, 74 that grow, 7 arrays in place, 10 sizes, 4 rooms of texts, 31 references and 41 heads of linked lists alike, 17 places and 16 functions the reports name, 0 differ |
| The engine's objects, their tables and names, and what is proven of their functions (roadmap 3.19) | 0 differ of 48 objects, 59 tables, 1383 functions (1107 with their parameters)  |
| Script classes the game registers with its Lua, their functions, and the way to the Lua state, alike (roadmap 3.22) | 0 of 147 classes (1604 functions) differ  |
| Functions the exe's own texts name (roadmap 3.20) | 161 alike, 66 of them shown to be of the class named, 5 on one build only; 0 signatures differ  |
| Parameters that are records (roadmap 3.21) | 148 read alike, 89 of them by getters of a type; 455 arguments of the Lua methods looked up in one category; 0 differ  |
| Address IDs both builds derive alike (roadmap 2.1) | 2753: ClassDef 443, Ctor 510, Dtor 433, Global 6, Lua 13, Saved 4, VTable 511, methods 810, free functions 23 |
| IDs only gog-1.21 derives | 0  |
| IDs only steam-1.21 derives | 0  |
| Method IDs the builds name from other handlers | 0  |

Overall: AGREE
