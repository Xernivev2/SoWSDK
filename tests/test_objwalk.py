# SPDX-License-Identifier: MIT
"""What a function does with the objects its parameters lead to, and all it hands them to (sdkgen/objwalk.py and
objclass.py, roadmap 3.13): each rule on hand-assembled functions, checked against capstone first."""

import types

import pytest
from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen import fields, objwalk
from sdkgen.flowgraph import FlowGraph
from sdkgen.objclass import ObjectClasses
from sdkgen.objwalk import BESIDE, HOLDS, IS, PARAMS, SAYS, ObjWalks, Reach

BASE = 0x140000000
(MEMORY, STORES, COMPARES, VALUES, VALUES2, THIS, HELPER, OTHER, CLOBBER, TAIL, MEETS, ORNULL, ZEROED, CAST,
 DEEPER, FATAL, DIES, LOOPS, JOINS, HANDS, TAKES, LEADS, ROW, PUSHES, HOME, ASKS, ISKIND, ASKIND, DEFKIND,
 USESIS, SAID, SWITCH, GUESS, SEVEN, FIVE, ZERO, BLOCKS, GIVES, NODES, WHOSE, KEEPS, KEPT, THIN, PASS, TAGGED,
 NEXT, ROOM, AFTER, ABOVE, MINUS, LESS, UNLESS, YES, NO, NEGBYTE, ASKSBYTE, SHIFTS, EITHER, COUNTS, ENDS, TABLE,
 FREES, LAST, SECOND, UNMADE, STARTS, HEADER, CHUNKS) = range(0x1000, 0x1000 + 68 * 0x100, 0x100)
RECORDS = 0x9000                                # a ClassDef record the functions compare with

# each function's instructions, assembled by ml64: (bytes, text); TABLE is a jump table's
CODE = {
    CHUNKS: [("488b4108", "mov rax, qword ptr [rcx + 8]"), ("482b4208", "sub rax, qword ptr [rdx + 8]"),
        ("750a", "jne 0x5314"), ("8b4110", "mov eax, dword ptr [rcx + 0x10]"),
        ("448b4210", "mov r8d, dword ptr [rdx + 0x10]"), ("492bc0", "sub rax, r8"), ("4533c9", "xor r9d, r9d"),
        ("4885c0", "test rax, rax"), ("488b4118", "mov rax, qword ptr [rcx + 0x18]"),
        ("482b4220", "sub rax, qword ptr [rdx + 0x20]"), ("48c1f803", "sar rax, 3"),
        ("8b4128", "mov eax, dword ptr [rcx + 0x28]"), ("2b4228", "sub eax, dword ptr [rdx + 0x28]"),
        ("7400", "je 0x532e"), ("488b4130", "mov rax, qword ptr [rcx + 0x30]"),
        ("482b4238", "sub rax, qword ptr [rdx + 0x38]"), ("89442408", "mov dword ptr [rsp + 8], eax"),
        ("4885c0", "test rax, rax"), ("488b4140", "mov rax, qword ptr [rcx + 0x40]"), ("4883e805", "sub rax, 5"),
        ("7400", "je 0x5347"), ("488b4148", "mov rax, qword ptr [rcx + 0x48]"),
        ("482b4248", "sub rax, qword ptr [rdx + 0x48]"), ("4885c2", "test rdx, rax"),
        ("488b4150", "mov rax, qword ptr [rcx + 0x50]"), ("482b4250", "sub rax, qword ptr [rdx + 0x50]"),
        ("4883f805", "cmp rax, 5"), ("488b4158", "mov rax, qword ptr [rcx + 0x58]"),
        ("482b4258", "sub rax, qword ptr [rdx + 0x58]"), ("7200", "jb 0x5368"), ("c3", "ret")],
    MEMORY: [("488b4108", "mov rax, qword ptr [rcx + 8]"), ("8b00", "mov eax, dword ptr [rax]"),
        ("f30f104110", "movss xmm0, dword ptr [rcx + 0x10]"), ("f20f584918", "addsd xmm1, qword ptr [rcx + 0x18]"),
        ("f20f104120", "movsd xmm0, qword ptr [rcx + 0x20]"), ("660f2f4128", "comisd xmm0, xmmword ptr [rcx + 0x28]"),
        ("0f104130", "movups xmm0, xmmword ptr [rcx + 0x30]"), ("0f584140", "addps xmm0, xmmword ptr [rcx + 0x40]"),
        ("48634150", "movsxd rax, dword ptr [rcx + 0x50]"), ("0fb74154", "movzx eax, word ptr [rcx + 0x54]"),
        ("0fb64156", "movzx eax, byte ptr [rcx + 0x56]"), ("f6415704", "test byte ptr [rcx + 0x57], 4"),
        ("f64158ff", "test byte ptr [rcx + 0x58], 0xff"), ("f30f2a415c", "cvtsi2ss xmm0, dword ptr [rcx + 0x5c]"),
        ("f0ff4160", "lock inc dword ptr [rcx + 0x60]"), ("f30fc2416401", "cmpltss xmm0, dword ptr [rcx + 0x64]"),
        ("f75970", "neg dword ptr [rcx + 0x70]"), ("f30fe64178", "cvtdq2pd xmm0, qword ptr [rcx + 0x78]"),
        ("f20fc2818000000001", "cmpltsd xmm0, qword ptr [rcx + 0x80]"),
        ("0fc2819000000001", "cmpltps xmm0, xmmword ptr [rcx + 0x90]"),
        ("0f1881a0000000", "prefetchnta byte ptr [rcx + 0xa0]"), ("ff5168", "call qword ptr [rcx + 0x68]"),
        ("c3", "ret")],
    STORES: [("c6410801", "mov byte ptr [rcx + 8], 1"), ("0f954109", "setne byte ptr [rcx + 9]"),
        ("c6410a00", "mov byte ptr [rcx + 0xa], 0"), ("66c7410c0101", "mov word ptr [rcx + 0xc], 0x101"),
        ("834910ff", "or dword ptr [rcx + 0x10], 0xffffffff"), ("83611400", "and dword ptr [rcx + 0x14], 0"),
        ("83491804", "or dword ptr [rcx + 0x18], 4"), ("33c0", "xor eax, eax"),
        ("89411c", "mov dword ptr [rcx + 0x1c], eax"), ("884120", "mov byte ptr [rcx + 0x20], al"),
        ("895124", "mov dword ptr [rcx + 0x24], edx"), ("c741280000803f", "mov dword ptr [rcx + 0x28], 0x3f800000"),
        ("4489449130", "mov dword ptr [rcx + rdx*4 + 0x30], r8d"),
        ("0f114940", "movups xmmword ptr [rcx + 0x40], xmm1"), ("b801010000", "mov eax, 0x101"),
        ("66894150", "mov word ptr [rcx + 0x50], ax"), ("884152", "mov byte ptr [rcx + 0x52], al"),
        ("085153", "or byte ptr [rcx + 0x53], dl"), ("80715401", "xor byte ptr [rcx + 0x54], 1"),
        ("80495501", "or byte ptr [rcx + 0x55], 1"), ("f65156", "not byte ptr [rcx + 0x56]"),
        ("660f3a16495801", "pextrd dword ptr [rcx + 0x58], xmm1, 1"), ("85d2", "test edx, edx"), ("0f94c0", "sete al"),
        ("88415c", "mov byte ptr [rcx + 0x5c], al"), ("66c7415e0202", "mov word ptr [rcx + 0x5e], 0x202"),
        ("488d7970", "lea rdi, [rcx + 0x70]"), ("ab", "stosd dword ptr [rdi], eax"),
        ("488d7960", "lea rdi, [rcx + 0x60]"), ("f3aa", "rep stosb byte ptr [rdi], al"), ("c3", "ret")],
    COMPARES: [("8b4108", "mov eax, dword ptr [rcx + 8]"), ("83f805", "cmp eax, 5"), ("7c00", "jl 0x1208"),
        ("8b410c", "mov eax, dword ptr [rcx + 0xc]"), ("83f805", "cmp eax, 5"), ("7700", "ja 0x1210"),
        ("8b4110", "mov eax, dword ptr [rcx + 0x10]"), ("83f805", "cmp eax, 5"), ("7400", "je 0x1218"),
        ("8b4114", "mov eax, dword ptr [rcx + 0x14]"), ("85c0", "test eax, eax"), ("7400", "je 0x121f"),
        ("83791800", "cmp dword ptr [rcx + 0x18], 0"), ("7400", "je 0x1225"),
        ("39511c", "cmp dword ptr [rcx + 0x1c], edx"), ("7d00", "jge 0x122a"),
        ("385120", "cmp byte ptr [rcx + 0x20], dl"), ("7400", "je 0x122f"),
        ("8b4124", "mov eax, dword ptr [rcx + 0x24]"), ("3bc2", "cmp eax, edx"), ("7700", "ja 0x1236"),
        ("83792805", "cmp dword ptr [rcx + 0x28], 5"), ("7700", "ja 0x123c"),
        ("39512c", "cmp dword ptr [rcx + 0x2c], edx"), ("7200", "jb 0x1241"),
        ("0fb74130", "movzx eax, word ptr [rcx + 0x30]"), ("83f805", "cmp eax, 5"), ("7f00", "jg 0x124a"),
        ("0fb74132", "movzx eax, word ptr [rcx + 0x32]"), ("83f805", "cmp eax, 5"), ("7400", "je 0x1253"),
        ("c3", "ret")],
    VALUES: [("8b4108", "mov eax, dword ptr [rcx + 8]"), ("4d8b04c1", "mov r8, qword ptr [r9 + rax*8]"),
        ("8b410c", "mov eax, dword ptr [rcx + 0xc]"), ("f3480f2ac0", "cvtsi2ss xmm0, rax"),
        ("8b4110", "mov eax, dword ptr [rcx + 0x10]"), ("f30f2ac0", "cvtsi2ss xmm0, eax"),
        ("8b4114", "mov eax, dword ptr [rcx + 0x14]"), ("d1f8", "sar eax, 1"),
        ("8b4118", "mov eax, dword ptr [rcx + 0x18]"), ("d1e8", "shr eax, 1"),
        ("488b4120", "mov rax, qword ptr [rcx + 0x20]"), ("4889442408", "mov qword ptr [rsp + 8], rax"),
        ("4c8b542408", "mov r10, qword ptr [rsp + 8]"), ("4d8b12", "mov r10, qword ptr [r10]"),
        ("8b4128", "mov eax, dword ptr [rcx + 0x28]"), ("33c0", "xor eax, eax"),
        ("8b412c", "mov eax, dword ptr [rcx + 0x2c]"), ("a801", "test al, 1"),
        ("8b4130", "mov eax, dword ptr [rcx + 0x30]"), ("8bd0", "mov edx, eax"), ("83e207", "and edx, 7"),
        ("4c8b542408", "mov r10, qword ptr [rsp + 8]"), ("4d8b5210", "mov r10, qword ptr [r10 + 0x10]"),
        ("488b4138", "mov rax, qword ptr [rcx + 0x38]"), ("4889442408", "mov qword ptr [rsp + 8], rax"),
        ("8954240c", "mov dword ptr [rsp + 0xc], edx"), ("4c8b542408", "mov r10, qword ptr [rsp + 8]"),
        ("4d8b5208", "mov r10, qword ptr [r10 + 8]"), ("c3", "ret")],
    VALUES2: [("660f6e4108", "movd xmm0, dword ptr [rcx + 8]"), ("0f5bc0", "cvtdq2ps xmm0, xmm0"),
        ("0fb6410c", "movzx eax, byte ptr [rcx + 0xc]"), ("f6d8", "neg al"), ("1bd2", "sbb edx, edx"),
        ("8b4110", "mov eax, dword ptr [rcx + 0x10]"), ("f7d8", "neg eax"), ("418901", "mov dword ptr [r9], eax"),
        ("0fb64114", "movzx eax, byte ptr [rcx + 0x14]"), ("410bc0", "or eax, r8d"),
        ("0fb64115", "movzx eax, byte ptr [rcx + 0x15]"), ("83c804", "or eax, 4"),
        ("8b4118", "mov eax, dword ptr [rcx + 0x18]"), ("410bc0", "or eax, r8d"),
        ("0fbf411c", "movsx eax, word ptr [rcx + 0x1c]"), ("f30f2ac0", "cvtsi2ss xmm0, eax"),
        ("488b4120", "mov rax, qword ptr [rcx + 0x20]"), ("468b1400", "mov r10d, dword ptr [rax + r8]"),
        ("488b4128", "mov rax, qword ptr [rcx + 0x28]"), ("448b1401", "mov r10d, dword ptr [rcx + rax]"),
        ("488b4130", "mov rax, qword ptr [rcx + 0x30]"), ("458b1400", "mov r10d, dword ptr [r8 + rax]"),
        ("488b4138", "mov rax, qword ptr [rcx + 0x38]"), ("4883c010", "add rax, 0x10"),
        ("448b5004", "mov r10d, dword ptr [rax + 4]"), ("488b4140", "mov rax, qword ptr [rcx + 0x40]"),
        ("4e8d14c0", "lea r10, [rax + r8*8]"), ("458b12", "mov r10d, dword ptr [r10]"),
        ("488b4148", "mov rax, qword ptr [rcx + 0x48]"), ("8bd0", "mov edx, eax"), ("4c6bd205", "imul r10, rdx, 5"),
        ("488b4150", "mov rax, qword ptr [rcx + 0x50]"), ("4c8b5158", "mov r10, qword ptr [rcx + 0x58]"),
        ("468b1410", "mov r10d, dword ptr [rax + r10]"), ("0fb64160", "movzx eax, byte ptr [rcx + 0x60]"),
        ("660f6ec8", "movd xmm1, eax"), ("0f5bc9", "cvtdq2ps xmm1, xmm1"),
        ("0fb64161", "movzx eax, byte ptr [rcx + 0x61]"), ("d1f8", "sar eax, 1"),
        ("0fb64162", "movzx eax, byte ptr [rcx + 0x62]"), ("0fbec0", "movsx eax, al"), ("c3", "ret")],
    THIS: [("53", "push rbx"), ("4883ec20", "sub rsp, 0x20"), ("488bd9", "mov rbx, rcx"),
        ("488d9100010000", "lea rdx, [rcx + 0x100]"), ("c6420801", "mov byte ptr [rdx + 8], 1"),
        ("4881c100020000", "add rcx, 0x200"), ("894110", "mov dword ptr [rcx + 0x10], eax"),
        ("4881e900020000", "sub rcx, 0x200"), ("894130", "mov dword ptr [rcx + 0x30], eax"),
        ("488d4b40", "lea rcx, [rbx + 0x40]"), ("e8d0010000", "call 0x1700"), ("488bcb", "mov rcx, rbx"),
        ("e8c8000000", "call 0x1600"), ("894350", "mov dword ptr [rbx + 0x50], eax"),
        ("894158", "mov dword ptr [rcx + 0x58], eax"), ("4c8bd3", "mov r10, rbx"), ("e8ba020000", "call 0x1800"),
        ("41894260", "mov dword ptr [r10 + 0x60], eax"), ("894368", "mov dword ptr [rbx + 0x68], eax"),
        ("4883c420", "add rsp, 0x20"), ("5b", "pop rbx"), ("e9a9030000", "jmp 0x1900")],
    HELPER: [("8b8180000000", "mov eax, dword ptr [rcx + 0x80]"), ("c3", "ret")],
    OTHER: [("8b8188000000", "mov eax, dword ptr [rcx + 0x88]"), ("c3", "ret")],
    CLOBBER: [("4533d2", "xor r10d, r10d"), ("c3", "ret")],
    TAIL: [("8b8190000000", "mov eax, dword ptr [rcx + 0x90]"), ("c3", "ret")],
    MEETS: [("488bc1", "mov rax, rcx"), ("4c8bc9", "mov r9, rcx"), ("4c8bd1", "mov r10, rcx"), ("84d2", "test dl, dl"),
        ("7409", "je 0x1a16"), ("498bc0", "mov rax, r8"), ("490fca", "bswap r10"), ("4c8bd9", "mov r11, rcx"),
        ("c7400805000000", "mov dword ptr [rax + 8], 5"), ("4189510c", "mov dword ptr [r9 + 0xc], edx"),
        ("41895210", "mov dword ptr [r10 + 0x10], edx"), ("41895314", "mov dword ptr [r11 + 0x14], edx"),
        ("c3", "ret")],
    ORNULL: [("33c0", "xor eax, eax"), ("4885c9", "test rcx, rcx"), ("7404", "je 0x1b0b"),
        ("488d4110", "lea rax, [rcx + 0x10]"), ("895004", "mov dword ptr [rax + 4], edx"), ("4c8bc9", "mov r9, rcx"),
        ("84d2", "test dl, dl"), ("7403", "je 0x1b18"), ("4533c9", "xor r9d, r9d"),
        ("41895120", "mov dword ptr [r9 + 0x20], edx"), ("41b801000000", "mov r8d, 1"), ("84d2", "test dl, dl"),
        ("7403", "je 0x1b29"), ("4c8bc1", "mov r8, rcx"), ("41895024", "mov dword ptr [r8 + 0x24], edx"),
        ("c3", "ret")],
    ZEROED: [("8b4108", "mov eax, dword ptr [rcx + 8]"), ("85c0", "test eax, eax"), ("7506", "jne 0x1c0d"),
        ("89410c", "mov dword ptr [rcx + 0xc], eax"), ("214110", "and dword ptr [rcx + 0x10], eax"),
        ("f30f2ac0", "cvtsi2ss xmm0, eax"), ("215114", "and dword ptr [rcx + 0x14], edx"),
        ("488b4118", "mov rax, qword ptr [rcx + 0x18]"), ("4885c0", "test rax, rax"), ("7406", "je 0x1c23"),
        ("48894120", "mov qword ptr [rcx + 0x20], rax"), ("eb04", "jmp 0x1c27"),
        ("48894128", "mov qword ptr [rcx + 0x28], rax"), ("8b4138", "mov eax, dword ptr [rcx + 0x38]"),
        ("83f800", "cmp eax, 0"), ("7503", "jne 0x1c32"), ("89413c", "mov dword ptr [rcx + 0x3c], eax"),
        ("8b4140", "mov eax, dword ptr [rcx + 0x40]"), ("83f805", "cmp eax, 5"), ("7503", "jne 0x1c3d"),
        ("894144", "mov dword ptr [rcx + 0x44], eax"), ("85d2", "test edx, edx"), ("7503", "jne 0x1c44"),
        ("895148", "mov dword ptr [rcx + 0x48], edx"), ("488b4150", "mov rax, qword ptr [rcx + 0x50]"),
        ("85c0", "test eax, eax"), ("7504", "jne 0x1c50"), ("48894158", "mov qword ptr [rcx + 0x58], rax"),
        ("c3", "ret")],
    CAST: [("8b4108", "mov eax, dword ptr [rcx + 8]"), ("894138", "mov dword ptr [rcx + 0x38], eax"),
        ("e9f5000000", "jmp 0x1e00")],
    DEEPER: [("8b410c", "mov eax, dword ptr [rcx + 0xc]"), ("894140", "mov dword ptr [rcx + 0x40], eax"),
        ("c3", "ret")],
    FATAL: [("84d2", "test dl, dl"), ("7408", "je 0x1f0c"), ("e8f7000000", "call 0x2000"),
        ("894170", "mov dword ptr [rcx + 0x70], eax"), ("c3", "ret")],
    DIES: [("cc", "int3")],
    LOOPS: [("488b4108", "mov rax, qword ptr [rcx + 8]"), ("4885c0", "test rax, rax"), ("740b", "je 0x2114"),
        ("8b10", "mov edx, dword ptr [rax]"), ("488b4008", "mov rax, qword ptr [rax + 8]"),
        ("4885c0", "test rax, rax"), ("75f5", "jne 0x2109"), ("4c8bc1", "mov r8, rcx"),
        ("41895010", "mov dword ptr [r8 + 0x10], edx"), ("4983c004", "add r8, 4"), ("4d3bc1", "cmp r8, r9"),
        ("72f3", "jb 0x2117"), ("c3", "ret")],
    JOINS: [("488bc1", "mov rax, rcx"), ("84d2", "test dl, dl"), ("7406", "je 0x220d"),
        ("83790805", "cmp dword ptr [rcx + 8], 5"), ("eb07", "jmp 0x2214"), ("498bc0", "mov rax, r8"),
        ("83790c05", "cmp dword ptr [rcx + 0xc], 5"), ("7c03", "jl 0x2219"),
        ("895010", "mov dword ptr [rax + 0x10], edx"), ("c3", "ret")],
    HANDS: [("4883ec28", "sub rsp, 0x28"), ("488bd1", "mov rdx, rcx"), ("4c8b4110", "mov r8, qword ptr [rcx + 0x10]"),
        ("448b4918", "mov r9d, dword ptr [rcx + 0x18]"), ("4883c140", "add rcx, 0x40"), ("e8e8000000", "call 0x2400"),
        ("4883c428", "add rsp, 0x28"), ("c3", "ret")],
    TAKES: [("f30f104108", "movss xmm0, dword ptr [rcx + 8]"), ("894220", "mov dword ptr [rdx + 0x20], eax"),
        ("498b4004", "mov rax, qword ptr [r8 + 4]"), ("8b400c", "mov eax, dword ptr [rax + 0xc]"),
        ("443bc8", "cmp r9d, eax"), ("7c08", "jl 0x241c"), ("8b4110", "mov eax, dword ptr [rcx + 0x10]"),
        ("4e8b54c960", "mov r10, qword ptr [rcx + r9*8 + 0x60]"), ("c3", "ret")],
    LEADS: [("488b4908", "mov rcx, qword ptr [rcx + 8]"), ("4c8b4110", "mov r8, qword ptr [rcx + 0x10]"),
        ("4d8b4818", "mov r9, qword ptr [r8 + 0x18]"), ("4883c104", "add rcx, 4"), ("e9ebfeffff", "jmp 0x2400")],
    ROW: [("803900", "cmp byte ptr [rcx], 0"), ("740c", "je 0x2611"), ("4883c101", "add rcx, 1"),
        ("488bd2", "mov rdx, rdx"), ("e8efffffff", "call 0x2600"), ("c3", "ret")],
    PUSHES: [("48894c2408", "mov qword ptr [rsp + 8], rcx"), ("53", "push rbx"), ("4883ec60", "sub rsp, 0x60"),
        ("48894c2430", "mov qword ptr [rsp + 0x30], rcx"), ("48894c2448", "mov qword ptr [rsp + 0x48], rcx"),
        ("488d4c2440", "lea rcx, [rsp + 0x40]"), ("e8e2f0ffff", "call 0x1800"),
        ("488b442448", "mov rax, qword ptr [rsp + 0x48]"), ("895008", "mov dword ptr [rax + 8], edx"),
        ("488b442430", "mov rax, qword ptr [rsp + 0x30]"), ("89500c", "mov dword ptr [rax + 0xc], edx"),
        ("488b442470", "mov rax, qword ptr [rsp + 0x70]"), ("895010", "mov dword ptr [rax + 0x10], edx"),
        ("4889442448", "mov qword ptr [rsp + 0x48], rax"), ("4c8d5c2440", "lea r11, [rsp + 0x40]"),
        ("4c895c2420", "mov qword ptr [rsp + 0x20], r11"), ("4889442410", "mov qword ptr [rsp + 0x10], rax"),
        ("e8b1f0ffff", "call 0x1800"), ("4c8b4c2410", "mov r9, qword ptr [rsp + 0x10]"),
        ("4189512c", "mov dword ptr [r9 + 0x2c], edx"), ("488b4c2448", "mov rcx, qword ptr [rsp + 0x48]"),
        ("895114", "mov dword ptr [rcx + 0x14], edx"), ("488b4c2430", "mov rcx, qword ptr [rsp + 0x30]"),
        ("895118", "mov dword ptr [rcx + 0x18], edx"), ("48894c2438", "mov qword ptr [rsp + 0x38], rcx"),
        ("fe442438", "inc byte ptr [rsp + 0x38]"), ("488b442438", "mov rax, qword ptr [rsp + 0x38]"),
        ("89501c", "mov dword ptr [rax + 0x1c], edx"), ("48894c2438", "mov qword ptr [rsp + 0x38], rcx"),
        ("4c8944d430", "mov qword ptr [rsp + rdx*8 + 0x30], r8"), ("488b442438", "mov rax, qword ptr [rsp + 0x38]"),
        ("895020", "mov dword ptr [rax + 0x20], edx"), ("894c2438", "mov dword ptr [rsp + 0x38], ecx"),
        ("488b442438", "mov rax, qword ptr [rsp + 0x38]"), ("895028", "mov dword ptr [rax + 0x28], edx"),
        ("488b442470", "mov rax, qword ptr [rsp + 0x70]"), ("895024", "mov dword ptr [rax + 0x24], edx"),
        ("51", "push rcx"), ("4159", "pop r9"), ("41895130", "mov dword ptr [r9 + 0x30], edx"),
        ("4883c460", "add rsp, 0x60"), ("5b", "pop rbx"), ("c3", "ret")],
    HOME: [("48894c2408", "mov qword ptr [rsp + 8], rcx"), ("48894c2410", "mov qword ptr [rsp + 0x10], rcx"),
        ("4883ec28", "sub rsp, 0x28"), ("488d4c2438", "lea rcx, [rsp + 0x38]"), ("e8e8efffff", "call 0x1800"),
        ("488b442430", "mov rax, qword ptr [rsp + 0x30]"), ("895008", "mov dword ptr [rax + 8], edx"),
        ("488b442438", "mov rax, qword ptr [rsp + 0x38]"), ("89500c", "mov dword ptr [rax + 0xc], edx"),
        ("4883c428", "add rsp, 0x28"), ("c3", "ret")],
    ASKS: [("488b4178", "mov rax, qword ptr [rcx + 0x78]"), ("4885c0", "test rax, rax"), ("7422", "je 0x292b"),
        ("488b00", "mov rax, qword ptr [rax]"), ("4885c0", "test rax, rax"), ("741a", "je 0x292b"),
        ("4c8d05e8660000", "lea r8, [rip + 0x66e8]"), ("493bc0", "cmp rax, r8"), ("7406", "je 0x2923"),
        ("488b4008", "mov rax, qword ptr [rax + 8]"), ("ebe9", "jmp 0x290c"),
        ("c7413005000000", "mov dword ptr [rcx + 0x30], 5"), ("c3", "ret"),
        ("895134", "mov dword ptr [rcx + 0x34], edx"), ("c3", "ret")],
    ISKIND: [("488b4178", "mov rax, qword ptr [rcx + 0x78]"), ("4885c0", "test rax, rax"), ("741a", "je 0x2a23"),
        ("488b00", "mov rax, qword ptr [rax]"), ("4885c0", "test rax, rax"), ("7412", "je 0x2a23"),
        ("4c8d05e8650000", "lea r8, [rip + 0x65e8]"), ("493bc0", "cmp rax, r8"), ("7409", "je 0x2a26"),
        ("488b4008", "mov rax, qword ptr [rax + 8]"), ("ebe9", "jmp 0x2a0c"), ("33c0", "xor eax, eax"), ("c3", "ret"),
        ("b801000000", "mov eax, 1"), ("c3", "ret")],
    ASKIND: [("488b4178", "mov rax, qword ptr [rcx + 0x78]"), ("4885c0", "test rax, rax"), ("7413", "je 0x2b1c"),
        ("488b00", "mov rax, qword ptr [rax]"), ("4c8d05ed640000", "lea r8, [rip + 0x64ed]"),
        ("493bc0", "cmp rax, r8"), ("7504", "jne 0x2b1c"), ("488bc1", "mov rax, rcx"), ("c3", "ret"),
        ("33c0", "xor eax, eax"), ("c3", "ret")],
    DEFKIND: [("4885c9", "test rcx, rcx"), ("7415", "je 0x2c1a"), ("4c8d05f4630000", "lea r8, [rip + 0x63f4]"),
        ("493bc8", "cmp rcx, r8"), ("740c", "je 0x2c1d"), ("488b4908", "mov rcx, qword ptr [rcx + 8]"),
        ("4885c9", "test rcx, rcx"), ("75eb", "jne 0x2c05"), ("33c0", "xor eax, eax"), ("c3", "ret"),
        ("b801000000", "mov eax, 1"), ("c3", "ret")],
    USESIS: [("53", "push rbx"), ("4883ec20", "sub rsp, 0x20"), ("488bd9", "mov rbx, rcx"),
        ("e8f3fcffff", "call 0x2a00"), ("84c0", "test al, al"), ("7403", "je 0x2d14"),
        ("895330", "mov dword ptr [rbx + 0x30], edx"), ("895334", "mov dword ptr [rbx + 0x34], edx"),
        ("488bcb", "mov rcx, rbx"), ("e8e1fdffff", "call 0x2b00"), ("4885c0", "test rax, rax"), ("7403", "je 0x2d27"),
        ("895038", "mov dword ptr [rax + 0x38], edx"), ("488b4b78", "mov rcx, qword ptr [rbx + 0x78]"),
        ("488b09", "mov rcx, qword ptr [rcx]"), ("e8cdfeffff", "call 0x2c00"), ("85c0", "test eax, eax"),
        ("7403", "je 0x2d3a"), ("89533c", "mov dword ptr [rbx + 0x3c], edx"),
        ("488b4b08", "mov rcx, qword ptr [rbx + 8]"), ("e8bdfcffff", "call 0x2a00"), ("84c0", "test al, al"),
        ("7403", "je 0x2d4a"), ("895328", "mov dword ptr [rbx + 0x28], edx"), ("488bcb", "mov rcx, rbx"),
        ("e8aefcffff", "call 0x2a00"), ("84c0", "test al, al"), ("7408", "je 0x2d5e"), ("488bcb", "mov rcx, rbx"),
        ("e8a2e8ffff", "call 0x1600"), ("4883c420", "add rsp, 0x20"), ("5b", "pop rbx"), ("c3", "ret")],
    SAID: [("53", "push rbx"), ("4883ec20", "sub rsp, 0x20"), ("488bd9", "mov rbx, rcx"),
        ("488b01", "mov rax, qword ptr [rcx]"), ("ff5008", "call qword ptr [rax + 8]"), ("83f807", "cmp eax, 7"),
        ("7505", "jne 0x2e18"), ("895330", "mov dword ptr [rbx + 0x30], edx"), ("eb03", "jmp 0x2e1b"),
        ("895334", "mov dword ptr [rbx + 0x34], edx"), ("488b03", "mov rax, qword ptr [rbx]"),
        ("488bcb", "mov rcx, rbx"), ("ff5008", "call qword ptr [rax + 8]"), ("83e805", "sub eax, 5"),
        ("7409", "je 0x2e32"), ("ffc8", "dec eax"), ("7508", "jne 0x2e35"),
        ("895338", "mov dword ptr [rbx + 0x38], edx"), ("eb03", "jmp 0x2e35"),
        ("89533c", "mov dword ptr [rbx + 0x3c], edx"), ("4883c420", "add rsp, 0x20"), ("5b", "pop rbx"), ("c3", "ret")],
    SWITCH: [("53", "push rbx"), ("4883ec20", "sub rsp, 0x20"), ("488bd9", "mov rbx, rcx"),
        ("488b01", "mov rax, qword ptr [rcx]"), ("ff5008", "call qword ptr [rax + 8]"), ("83c0fb", "add eax, -5"),
        ("83f802", "cmp eax, 2"), ("771f", "ja 0x2f35"), ("488d15e3d0ffff", "lea rdx, [rip - 0x2f1d]"),
        ("4898", "cdqe"), ("8b8c82004c0000", "mov ecx, dword ptr [rdx + rax*4 + 0x4c00]"), ("4803ca", "add rcx, rdx"),
        ("ffe1", "jmp rcx"), ("895330", "mov dword ptr [rbx + 0x30], edx"), ("eb08", "jmp 0x2f38"),
        ("895334", "mov dword ptr [rbx + 0x34], edx"), ("eb03", "jmp 0x2f38"),
        ("895338", "mov dword ptr [rbx + 0x38], edx"), ("4883c420", "add rsp, 0x20"), ("5b", "pop rbx"), ("c3", "ret")],
    GUESS: [("488b01", "mov rax, qword ptr [rcx]"), ("4c8d05f6e5ffff", "lea r8, [rip - 0x1a0a]"),
        ("4c8b4808", "mov r9, qword ptr [rax + 8]"), ("4d3bc8", "cmp r9, r8"), ("7503", "jne 0x3016"),
        ("895130", "mov dword ptr [rcx + 0x30], edx"), ("4c394010", "cmp qword ptr [rax + 0x10], r8"),
        ("7503", "jne 0x301f"), ("895134", "mov dword ptr [rcx + 0x34], edx"),
        ("4c8d05da1b0000", "lea r8, [rip + 0x1bda]"), ("493bc0", "cmp rax, r8"), ("7503", "jne 0x302e"),
        ("895138", "mov dword ptr [rcx + 0x38], edx"), ("c3", "ret")],
    SEVEN: [("b807000000", "mov eax, 7"), ("c3", "ret")],
    FIVE: [("b805000000", "mov eax, 5"), ("c3", "ret")],
    ZERO: [("33c0", "xor eax, eax"), ("c3", "ret")],
    BLOCKS: [("488b41f8", "mov rax, qword ptr [rcx - 8]"), ("48894120", "mov qword ptr [rcx + 0x20], rax"),
        ("c3", "ret")],
    GIVES: [("895108", "mov dword ptr [rcx + 8], edx"), ("4883c140", "add rcx, 0x40"), ("e9f4feffff", "jmp 0x3400")],
    NODES: [("4883ec28", "sub rsp, 0x28"), ("488b4908", "mov rcx, qword ptr [rcx + 8]"), ("4885c9", "test rcx, rcx"),
        ("7405", "je 0x3612"), ("e8eeffffff", "call 0x3600"), ("4883c428", "add rsp, 0x28"), ("c3", "ret")],
    WHOSE: [("53", "push rbx"), ("4883ec20", "sub rsp, 0x20"), ("488b5908", "mov rbx, qword ptr [rcx + 8]"),
        ("488bcb", "mov rcx, rbx"), ("e8eff2ffff", "call 0x2a00"), ("84c0", "test al, al"), ("7403", "je 0x3718"),
        ("895330", "mov dword ptr [rbx + 0x30], edx"), ("895334", "mov dword ptr [rbx + 0x34], edx"),
        ("488bcb", "mov rcx, rbx"), ("488b01", "mov rax, qword ptr [rcx]"), ("ff5008", "call qword ptr [rax + 8]"),
        ("83f807", "cmp eax, 7"), ("7405", "je 0x372e"), ("895338", "mov dword ptr [rbx + 0x38], edx"),
        ("eb03", "jmp 0x3731"), ("89533c", "mov dword ptr [rbx + 0x3c], edx"), ("4883c420", "add rsp, 0x20"),
        ("5b", "pop rbx"), ("c3", "ret")],
    KEEPS: [("488d05f9f8ffff", "lea rax, [rip - 0x707]"), ("48894108", "mov qword ptr [rcx + 8], rax"),
        ("48894910", "mov qword ptr [rcx + 0x10], rcx"), ("488d4140", "lea rax, [rcx + 0x40]"),
        ("48894118", "mov qword ptr [rcx + 0x18], rax"), ("48895120", "mov qword ptr [rcx + 0x20], rdx"),
        ("488d442408", "lea rax, [rsp + 8]"), ("48894128", "mov qword ptr [rcx + 0x28], rax"),
        ("895130", "mov dword ptr [rcx + 0x30], edx"), ("4c894138", "mov qword ptr [rcx + 0x38], r8"), ("c3", "ret")],
    KEPT: [("4c8b4108", "mov r8, qword ptr [rcx + 8]"), ("488d5160", "lea rdx, [rcx + 0x60]"),
        ("4881c180000000", "add rcx, 0x80"), ("e9ecfeffff", "jmp 0x3800")],
    THIN: [("8b4908", "mov ecx, dword ptr [rcx + 8]"), ("e9f8000000", "jmp 0x3b00")],
    PASS: [("488b4910", "mov rcx, qword ptr [rcx + 0x10]"), ("e9f7eeffff", "jmp 0x2a00")],
    TAGGED: [("0fb64110", "movzx eax, byte ptr [rcx + 0x10]"), ("83e805", "sub eax, 5"), ("740f", "je 0x3c18"),
        ("83f801", "cmp eax, 1"), ("740a", "je 0x3c18"), ("4c8b4108", "mov r8, qword ptr [rcx + 8]"),
        ("448b4114", "mov r8d, dword ptr [rcx + 0x14]"), ("eb0f", "jmp 0x3c27"),
        ("4c8b4108", "mov r8, qword ptr [rcx + 8]"), ("458b00", "mov r8d, dword ptr [r8]"),
        ("448a4110", "mov r8b, byte ptr [rcx + 0x10]"), ("448b4134", "mov r8d, dword ptr [rcx + 0x34]"),
        ("895118", "mov dword ptr [rcx + 0x18], edx"), ("83792002", "cmp dword ptr [rcx + 0x20], 2"),
        ("7509", "jne 0x3c39"), ("4883c124", "add rcx, 0x24"), ("e9c7000000", "jmp 0x3d00"), ("c3", "ret")],
    NEXT: [("8b4104", "mov eax, dword ptr [rcx + 4]"), ("ffc0", "inc eax"), ("c3", "ret")],
    ROOM: [("4883791810", "cmp qword ptr [rcx + 0x18], 0x10"), ("7205", "jb 0x3e0c"),
        ("4c8b01", "mov r8, qword ptr [rcx]"), ("eb04", "jmp 0x3e10"), ("448b4904", "mov r9d, dword ptr [rcx + 4]"),
        ("448b4908", "mov r9d, dword ptr [rcx + 8]"), ("83791800", "cmp dword ptr [rcx + 0x18], 0"),
        ("7504", "jne 0x3e1e"), ("448b490c", "mov r9d, dword ptr [rcx + 0xc]"), ("c3", "ret")],
    AFTER: [("4c8bc1", "mov r8, rcx"), ("4c8bc9", "mov r9, rcx"), ("4c8bd1", "mov r10, rcx"),
        ("418b4004", "mov eax, dword ptr [r8 + 4]"), ("4983c108", "add r9, 8"), ("ffca", "dec edx"),
        ("75f8", "jne 0x3f0d"), ("418b4120", "mov eax, dword ptr [r9 + 0x20]"), ("4983c010", "add r8, 0x10"),
        ("4d3bc3", "cmp r8, r11"), ("72e7", "jb 0x3f09"), ("418b4030", "mov eax, dword ptr [r8 + 0x30]"),
        ("418b4250", "mov eax, dword ptr [r10 + 0x50]"), ("8b4154", "mov eax, dword ptr [rcx + 0x54]"), ("c3", "ret")],
    ABOVE: [("488bd1", "mov rdx, rcx"), ("488b4108", "mov rax, qword ptr [rcx + 8]"), ("4885c0", "test rax, rax"),
        ("7405", "je 0x4011"), ("488bc8", "mov rcx, rax"), ("ebf2", "jmp 0x4003"),
        ("8b410c", "mov eax, dword ptr [rcx + 0xc]"), ("8b4210", "mov eax, dword ptr [rdx + 0x10]"), ("c3", "ret")],
    MINUS: [("83c8ff", "or eax, 0xffffffff"), ("c3", "ret")],
    LESS: [("48c7c0ffffffff", "mov rax, 0xffffffffffffffff"), ("c3", "ret")],
    UNLESS: [("53", "push rbx"), ("4883ec20", "sub rsp, 0x20"), ("488bd9", "mov rbx, rcx"),
        ("488b01", "mov rax, qword ptr [rcx]"), ("ff5008", "call qword ptr [rax + 8]"), ("83f8ff", "cmp eax, -1"),
        ("7503", "jne 0x4316"), ("895330", "mov dword ptr [rbx + 0x30], edx"), ("4883c420", "add rsp, 0x20"),
        ("5b", "pop rbx"), ("c3", "ret")],
    YES: [("b001", "mov al, 1"), ("c3", "ret")],
    NO: [("32c0", "xor al, al"), ("c3", "ret")],
    NEGBYTE: [("b0ff", "mov al, 0xff"), ("c3", "ret")],
    ASKSBYTE: [("53", "push rbx"), ("4883ec20", "sub rsp, 0x20"), ("488bd9", "mov rbx, rcx"),
        ("488b01", "mov rax, qword ptr [rcx]"), ("ff5008", "call qword ptr [rax + 8]"), ("3cff", "cmp al, 0xff"),
        ("7503", "jne 0x4715"), ("895330", "mov dword ptr [rbx + 0x30], edx"), ("4883c420", "add rsp, 0x20"),
        ("5b", "pop rbx"), ("c3", "ret")],
    SHIFTS: [("488b4908", "mov rcx, qword ptr [rcx + 8]"), ("488b5208", "mov rdx, qword ptr [rdx + 8]"),
        ("488d4960", "lea rcx, [rcx + 0x60]"), ("e9eff2ffff", "jmp 0x3b00")],
    EITHER: [("0fb64110", "movzx eax, byte ptr [rcx + 0x10]"), ("83e805", "sub eax, 5"), ("83f801", "cmp eax, 1"),
        ("7406", "je 0x4912"), ("448b4114", "mov r8d, dword ptr [rcx + 0x14]"), ("eb04", "jmp 0x4916"),
        ("448b4134", "mov r8d, dword ptr [rcx + 0x34]"), ("83794002", "cmp dword ptr [rcx + 0x40], 2"),
        ("7505", "jne 0x4921"), ("448b4144", "mov r8d, dword ptr [rcx + 0x44]"), ("c3", "ret"),
        ("448b4148", "mov r8d, dword ptr [rcx + 0x48]"), ("c3", "ret")],
    COUNTS: [("b803000000", "mov eax, 3"), ("488b4908", "mov rcx, qword ptr [rcx + 8]"), ("ffc8", "dec eax"),
        ("75f8", "jne 0x4a05"), ("448b5120", "mov r10d, dword ptr [rcx + 0x20]"),
        ("c744240803000000", "mov dword ptr [rsp + 8], 3"), ("488b5208", "mov rdx, qword ptr [rdx + 8]"),
        ("ff4c2408", "dec dword ptr [rsp + 8]"), ("75f6", "jne 0x4a19"),
        ("448b5220", "mov r10d, dword ptr [rdx + 0x20]"), ("498d4140", "lea rax, [r9 + 0x40]"),
        ("4d8d5958", "lea r11, [r9 + 0x58]"), ("4d8b4008", "mov r8, qword ptr [r8 + 8]"), ("4883c008", "add rax, 8"),
        ("493bc3", "cmp rax, r11"), ("75f3", "jne 0x4a2f"), ("458b5020", "mov r10d, dword ptr [r8 + 0x20]"),
        ("c3", "ret")],
    ENDS: [("b803000000", "mov eax, 3"), ("ffc8", "dec eax"), ("488b4908", "mov rcx, qword ptr [rcx + 8]"),
        ("83791000", "cmp dword ptr [rcx + 0x10], 0"), ("7402", "je 0x4b13"), ("ebf2", "jmp 0x4b05"),
        ("448b5120", "mov r10d, dword ptr [rcx + 0x20]"), ("418b4110", "mov eax, dword ptr [r9 + 0x10]"),
        ("488b5208", "mov rdx, qword ptr [rdx + 8]"), ("ffc8", "dec eax"), ("75f8", "jne 0x4b1b"),
        ("448b5220", "mov r10d, dword ptr [rdx + 0x20]"), ("b803000000", "mov eax, 3"),
        ("4d8b4008", "mov r8, qword ptr [r8 + 8]"), ("4d85c0", "test r8, r8"), ("7404", "je 0x4b39"),
        ("ffc8", "dec eax"), ("75f3", "jne 0x4b2c"), ("458b5124", "mov r10d, dword ptr [r9 + 0x24]"), ("c3", "ret")],
    TABLE: [("2b2f0000302f00002b2f0000", "")],
    FREES: [("488b4908", "mov rcx, qword ptr [rcx + 8]"), ("e9f7040000", "jmp 0x5200")],
    LAST: [("488b4108", "mov rax, qword ptr [rcx + 8]"), ("8b50fc", "mov edx, dword ptr [rax - 4]"), ("c3", "ret")],
    SECOND: [("4883e908", "sub rcx, 8"), ("e9f7000000", "jmp 0x5000")],
    UNMADE: [("488d05f9e0ffff", "lea rax, [rip - 0x1f07]"), ("488901", "mov qword ptr [rcx], rax"), ("48894108", "mov qword ptr [rcx + 8], rax"), ("c3", "ret")],
    STARTS: [("488d05f9dfffff", "lea rax, [rip - 0x2007]"), ("488901", "mov qword ptr [rcx], rax"), ("c3", "ret")],
    HEADER: [("488b41f8", "mov rax, qword ptr [rcx - 8]"), ("48894120", "mov qword ptr [rcx + 0x20], rax"), ("84d2", "test dl, dl"),
        ("7406", "je 0x5212"), ("488b01", "mov rax, qword ptr [rcx]"), ("ff6008", "jmp qword ptr [rax + 8]"), ("e9e9cbffff", "jmp 0x1e00")],
}


def _reader():
    """The functions as an image: a BindingReader's pe and block reader."""
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    code = bytearray(len(CODE) * 0x100)
    ends = {}
    for at, body in CODE.items():
        raw = bytes.fromhex("".join(h for h, _t in body))
        code[at - 0x1000:at - 0x1000 + len(raw)], ends[at] = raw, at + len(raw)

    def block(start):
        out = []
        for i in md.disasm(bytes(code[start - 0x1000:start - 0x1000 + 0x100]), BASE + start):
            out.append(i)
            if i.mnemonic in ("ret", "int3") or i.mnemonic.startswith("j"):
                break
        return out

    def function_of(rva):
        f = max((f for f in CODE if f <= rva), default=None)
        return (f, ends[f]) if f is not None and rva < ends[f] else None
    pe = types.SimpleNamespace(image_base=BASE, function_of=function_of, is_exec=lambda f: f in CODE and f != TABLE,
                               section_of=lambda rva: types.SimpleNamespace(executable=0x1000 <= rva and rva & ~0xFF != TABLE, writable=False, flags=0),
                               read=lambda rva, n: bytes(code[rva - 0x1000:rva - 0x1000 + n]))
    return types.SimpleNamespace(pe=pe, _block=block, entries=set(CODE), sites={})


@pytest.fixture(scope="module")
def walks():
    r = _reader()
    return ObjWalks(r, FlowGraph(r), lambda t: t == DIES, r._block, frozenset({RECORDS}))


def _place(root, path):
    """A place as text: "8" the field at +8 of rcx's object, "rdx:8>10" at +0x10 of what rdx's +8 leads to."""
    return ("" if root == 0 else PARAMS[root] + ":") + ">".join(f"{o:x}" for o in path)


def _uses(walk, guarded=False):
    """{place: {"use width"}} of a walk, without what the stores put there (test_setnames.py); `guarded`: {place: its
    guards} of those under any."""
    if guarded:
        return {_place(root, path): {g[:1] + (_place(g[1][0], g[1][1]),) + g[2:] for g in guards}
                for (root, path, guards) in walk.uses if guards}
    out = {}
    for (root, path, _guards), uses in walk.uses.items():
        out.setdefault(_place(root, path), set()).update(f"{u} {w}" for u, w in uses if not u.startswith(objwalk.SET))
    return out


def test_the_hand_assembled_code():
    """Each function's bytes are the instructions its table names."""
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    for at, body in CODE.items():
        if at != TABLE:
            got = [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(bytes.fromhex("".join(h for h, _t in body)), at)]
            assert got == [t for _h, t in body], hex(at)


# -- what one function does ---------------------------------------------------------------------------
def test_what_an_instruction_makes_of_the_place_it_reaches(walks):
    """A move says a width; an instruction of a type says the type, at the width it reads whatever capstone calls
    its operand (`comisd` reads 8 bytes). movsd and movups copy bytes of any kind, movzx says no sign, a mask of
    every bit is a test for zero, and a prefetch uses nothing."""
    assert _uses(walks.walk(MEMORY)) == {
        "": {"pointer 8"}, "8": {"load 8", "pointer 8"}, "8>0": {"load 4"}, "10": {"float 4"}, "18": {"double 8"},
        "20": {"block 8"}, "28": {"double 8"}, "30": {"block 16"}, "40": {"floats 16"}, "50": {"signed 4"}, "54": {"load 2"},
        "56": {"load 1"}, "57": {"bits 1"}, "58": {"zero 1"}, "5c": {"signed 4"}, "60": {"integer 4"}, "64": {"float 4"},
        "68": {"pointer 8"}, "70": {"integer 4"}, "78": {"block 8"}, "80": {"double 8"}, "90": {"floats 16"}, "a0": {"array 1"}}


def test_what_a_store_says(walks):
    """A setcc's byte is a truth, in a register too; a 1 is told apart (`one`), and a wider constant whose bytes are all 0
    or 1 (`ones`), for it may set several flags at once; a zero, stored however, is a clear; any other constant,
    `or m, -1` and one held in a register too, only a constant. A byte flipped, or combined with another
    value, may be a flag's; a mask of some bits is a number's. An index, or a string instruction, says an array begins
    there."""
    got = _uses(walks.walk(STORES))
    assert {k: v for k, v in got.items() if ":" not in k} == {
        "": {"pointer 8"}, "8": {"one 1"}, "9": {"truth 1"}, "a": {"clear 1"}, "c": {"ones 2"}, "10": {"constant@0123 4"},
        "14": {"clear 4"}, "18": {"bits 4"}, "1c": {"clear 4"}, "20": {"clear 1"}, "24": {"store 4"}, "28": {"constant@23 4"},
        "30": {"array 4"}, "40": {"block 16"}, "50": {"ones 2"}, "52": {"one 1"}, "53": {"joined 1"}, "54": {"joined 1"},
        "55": {"bits 1"}, "56": {"joined 1"}, "58": {"store 4"}, "5c": {"truth 1"}, "5e": {"constant@01 2"},
        "60": {"array 1"}, "70": {"array 4"}}


def test_a_compare_says_its_branch(walks):
    """A compare's sign is the branch's that reads it, on the value loaded or on the place itself; against a constant
    an unsigned order says none, for a switch and `0 <= x && x < 5` are written so; a value widened with zeros has none
    whatever the branch."""
    got = _uses(walks.walk(COMPARES))
    assert {k: v for k, v in got.items() if ":" not in k} == {
        "": {"pointer 8"}, "8": {"load 4", "signed 4"}, "c": {"load 4", "integer 4"}, "10": {"load 4", "equal 4"},
        "14": {"load 4", "zero 4"}, "18": {"zero 4"}, "1c": {"signed 4"}, "20": {"equal 1"}, "24": {"load 4", "unsigned 4"},
        "28": {"integer 4"}, "2c": {"unsigned 4"}, "30": {"load 2", "unsigned 2"}, "32": {"load 2", "equal 2"}}
    assert _uses(walks.walk(JOINS))["c"] == {"signed 4"}, "the branch is another path's landing place"


def test_a_part_of_a_memcmp_is_no_field(walks):
    """A difference of 8 bytes that is only asked whether it is 0 compares what several fields may hold, whether loaded or in memory; one that something
    else reads first, that is ordered, of fewer bytes, or less a constant, is a number's."""
    got = _uses(walks.walk(CHUNKS))
    assert {k: got[k] for k in ("8", "rdx:8", "10", "rdx:10")} == {
        "8": {"load 8", "block 8"}, "rdx:8": {"block 8"}, "10": {"load 4", "block 4"}, "rdx:10": {"load 4", "block 4"}}
    assert {k: v for k, v in got.items() if k in ("18", "28", "30", "40", "48", "50", "58")} == {
        k: {f"load {w}", f"integer {w}"} for k, w in (("18", 8), ("28", 4), ("30", 8), ("40", 8), ("48", 8), ("50", 8), ("58", 8))}
    assert {k: v for k, v in got.items() if k[:4] == "rdx:" and len(k) > 5 and k != "rdx:10"} == {
        f"rdx:{x:x}": {f"integer {4 if x == 0x28 else 8}"} for x in (0x20, 0x28, 0x38, 0x48, 0x50, 0x58)}


def test_a_loaded_value_is_followed(walks):
    """What is done with the whole of a loaded value later is a use of its place: in a register, an xmm register's
    conversion included, copied, or spilled and read back until something is written over the spill. A new zero in
    the register, or a part of the value, is none. `neg r; sbb s, s` asks whether it is zero. A value widened with zeros
    has no sign, whatever reads it then, converts it in an xmm register or shifts it."""
    got = _uses(walks.walk(VALUES))
    assert {k: v for k, v in got.items() if ":" not in k} == {
        "": {"pointer 8"}, "8": {"load 4", "integer 4"}, "c": {"load 4", "unsigned 4"}, "10": {"load 4", "signed 4"},
        "14": {"load 4", "signed 4"}, "18": {"load 4", "unsigned 4"}, "20": {"load 8", "pointer 8"}, "20>0": {"load 8"},
        "20>10": {"load 8"}, "28": {"load 4"}, "2c": {"load 4"}, "30": {"load 4", "bits 4"}, "38": {"load 8"}}
    at = walks.walk(VALUES).uses[(0, (0x20,), frozenset())]
    assert at == {("load", 8): VALUES + 0x20, ("pointer", 8): VALUES + 0x2E}, "the first instruction of each use"
    got = _uses(walks.walk(VALUES2))
    assert {k: got[k] for k in ("8", "c", "10", "14", "15", "18", "1c", "48", "60", "61", "62")} == {
        "8": {"load 4", "signed 4"}, "c": {"load 1", "zero 1"}, "10": {"load 4", "integer 4"}, "14": {"load 1", "joined 1"},
        "15": {"load 1", "bits 1"}, "18": {"load 4", "bits 4"}, "1c": {"signed 2"}, "48": {"load 8"},
        "60": {"load 1", "unsigned 1"}, "61": {"load 1", "unsigned 1"}, "62": {"load 1", "signed 1"}}


def test_which_register_of_an_address_holds_it(walks):
    """In `[a + b]` either register may hold the address, unless one is known to be an object's; a scaled index is a
    number, and an address moved by a constant reaches one place further on."""
    got = _uses(walks.walk(VALUES2))
    assert {k: got[k] for k in got if k.split(">")[0] in ("20", "28", "30", "38", "40", "50", "58")} == {
        "20": {"load 8"}, "28": {"load 8", "integer 8"}, "30": {"load 8", "integer 8"},
        "38": {"load 8", "integer 8", "pointer 8"}, "38>14": {"load 4"}, "40": {"load 8"},
        "50": {"load 8"}, "58": {"load 8"}}


def test_a_register_a_test_finds_zero(walks):
    """On the way a value was found to be zero its register stores zeros, and masks with them; where the ways meet it is
    the value again. A test of the low half says nothing of the rest."""
    got = _uses(walks.walk(ZEROED))
    assert {k: v for k, v in got.items() if k and ":" not in k} == {
        "8": {"load 4", "zero 4", "signed 4"}, "c": {"clear 4"}, "10": {"clear 4"}, "14": {"bits 4"}, "18": {"load 8", "zero 8"},
        "20": {"store 8"}, "28": {"clear 8"}, "38": {"load 4", "zero 4"}, "3c": {"clear 4"}, "40": {"load 4", "equal 4"},
        "44": {"store 4"}, "48": {"store 4"}, "50": {"load 8"}, "58": {"store 8"}}


def test_an_object_is_followed_and_handed_on(walks):
    """An object's address moved by a constant, copied, or kept across a call that does not write its register still
    leads to it; a register the callee writes does not. Where paths meet only what all hold does, or what one holds
    where the others hold 0; nothing runs after a call that never returns."""
    w = walks.walk(THIS)
    assert {k: v for k, v in _uses(w).items() if k} == {
        "108": {"one 1"}, "210": {"store 4"}, "30": {"store 4"}, "50": {"store 4"}, "58": {"store 4"}, "68": {"store 4"}}
    assert [(t, given[0][1:3]) for t, given, _g, _told in w.calls] == [(OTHER, ((), 0x40)), (HELPER, ((), 0)), (CLOBBER, ((), 0)), (TAIL, ((), 0))]
    assert not w.cut
    assert {k: v for k, v in _uses(walks.walk(MEETS)).items() if k and ":" not in k} == {"c": {"store 4"}}
    assert {k for k in _uses(walks.walk(ORNULL)) if ":" not in k} == {"", "14", "20"}
    assert {k for k in _uses(walks.walk(JOINS)) if ":" not in k} == {"", "8", "c"}, "a block is read once every path into it is"
    assert set(_uses(walks.walk(FATAL))) == {"rdx:"}


def test_what_lies_in_the_frame(walks):
    """A value saved in the frame is read back until a store, in part, through an index or by one operand, reaches it, or
    a call is handed an address of the frame at or below it; one in the space a call may write its parameters to is gone
    with the call. A local's address reaches the locals alone: the
    register saved in the home space above the return address is still what it was."""
    assert {k for k in _uses(walks.walk(PUSHES)) if ":" not in k} == {"", "c", "10", "18", "24", "30"}
    assert {k for k in _uses(walks.walk(HOME)) if ":" not in k} == {"", "8"}


def test_a_loop_takes_nothing_away(walks):
    """What the first pass of a loop does is done, whatever its register holds on the next: a list is walked from the
    place's value, and a cursor starts at the object."""
    got = _uses(walks.walk(LOOPS))
    assert (got["8"], got["8>0"], got["8>8"], got["10"]) == ({"load 8", "pointer 8", "zero 8"}, {"load 4"}, {"load 8", "zero 8"},
                                                             {"store 4"})


def test_after_a_loop(walks):
    """A register a loop changes holds after it what no one pass says, an inner loop's within the outer one too; one it
    leaves alone is what it was, and one that climbs from an object to what it hangs from may end at the first."""
    assert {k for k in _uses(walks.walk(AFTER)) if k and ":" not in k} == {"4", "50", "54"}
    assert {k for k in _uses(walks.walk(ABOVE)) if k and ":" not in k} == {"8", "10", "c"}


def test_after_a_loop_that_constants_count(walks):
    """Three links on is no field of the first object: a loop left by a compare of constants, of a local, or of two
    addresses a constant apart, may not end at its first pass. One left by what the object holds may, though a constant
    counts its passes too."""
    assert {k for k in _uses(walks.walk(COUNTS)) if k[-1:] != ":"} == {"", "8", "rdx:8", "r8:8"}
    assert {k for k in _uses(walks.walk(ENDS)) if k[-1:] != ":"} == {"", "8", "8>10", "8>20", "r9:10", "rdx:8", "rdx:8>20", "r8:8", "r9:24"}


def test_a_walk_too_long_is_cut(monkeypatch):
    monkeypatch.setattr(objwalk, "BUDGET", 10)
    r = _reader()
    w = ObjWalks(r, FlowGraph(r), block=r._block).walk(THIS)
    assert w.cut and not w.uses


# -- what code asks of an object ------------------------------------------------------------------------
def test_a_class_check_guards_what_follows_it(walks):
    """What stands where a walk up the object's ClassDef chain found a record holds of that class's objects: after
    the walk itself, a helper that returns 1 or the object, or one handed the ClassDef. What both ways reach has no
    guard, nor has this from a check of another object."""
    kind = (IS, "", RECORDS)
    assert _uses(walks.walk(ASKS), True) == {"": {kind}, "30": {kind}}
    assert _uses(walks.walk(USESIS), True) == {k: {kind} for k in ("", "30", "38", "3c")}
    assert "34" in _uses(walks.walk(USESIS)) and "28" in _uses(walks.walk(USESIS))
    assert [g for t, _given, g, _told in walks.walk(USESIS).calls if t == HELPER] == [{(IS, (0, (), 0), RECORDS)}]
    asks = objwalk.Walk()
    asks.asks([(SAYS, (0, (), 0), 8, frozenset({5}), True), (IS, (0, (8,), 0), RECORDS)])
    assert asks.checks == {(0, (8,), 0): {RECORDS}}, "a number it answers is no class asked for"
    assert walks.walk(ASKS).checks == {(0, (), 0): {RECORDS}} and set(walks.walk(USESIS).checks) == {(0, (), 0), (0, (8,), 0)}
    assert [walks.helper(f) is None for f in (ISKIND, ASKIND, DEFKIND, HELPER, SEVEN, USESIS)] == [False] * 3 + [True] * 3


def test_a_number_a_virtual_function_answers_guards(walks):
    """A virtual function's number compared, moved by constants first or not, or switched on: which numbers lead to a
    place. The switch's default is any other's."""
    def says(yes, *numbers):
        return SAYS, "", 8, frozenset(numbers), yes
    assert _uses(walks.walk(SAID), True) == {"": {says(True, 6), says(False, 5)}, "30": {says(True, 7)}, "34": {says(False, 7)},
                                             "38": {says(True, 6), says(False, 5)}, "3c": {says(True, 5)}}
    assert _uses(walks.walk(SWITCH), True) == {"": {says(True, 5, 7)}, "30": {says(True, 5, 7)}, "34": {says(True, 6)}}
    assert _uses(walks.walk(UNLESS), True)["30"] == _uses(walks.walk(ASKSBYTE), True)["30"] == {says(True, 0xFFFFFFFF)}, \
        "-1 is one number however it is written, one byte's too"


def test_a_field_compared_guards_what_lies_beside_it(walks):
    """What is reached where a field was compared with a constant other than 0 may be a union's part, the field its tag:
    where the numbers are equal and where they are not, taken from the tag in steps or not, and either way of an order
    (a string's capacity), until the ways meet. A compare with 0 says no such thing."""
    def tag(off, way=True):
        return BESIDE, "", off, way
    got = {(_place(root, p), g[2:]) for (root, p, guards) in walks.walk(TAGGED).uses for g in guards if p}
    assert got == {(k, (0x10, True)) for k in ("8", "8>0", "10", "34")} | {(k, (0x10, False)) for k in ("8", "14")}
    assert [g for _t, _given, g, _told in walks.walk(TAGGED).calls] == [{(BESIDE, (0, (), 0), 0x20, True)}]
    assert {k: v for k, v in _uses(walks.walk(ROOM), True).items() if k} == {"0": {tag(0x18, False)}, "4": {tag(0x18)}}
    assert {k: v for k, v in _uses(walks.walk(EITHER), True).items() if k} == {
        "14": {tag(0x10, False)}, "34": {tag(0x10)}, "44": {tag(0x40)}, "48": {tag(0x40, False)}}


def test_a_guess_at_a_table_guards(walks):
    """An entry of the object's table compared with a function, in a register or in memory, or the table itself with
    an address: the code of the compiler's guess."""
    assert {k: v for k, v in _uses(walks.walk(GUESS), True).items() if k} == {
        "30": {(HOLDS, "", 8, HELPER)}, "34": {(HOLDS, "", 0x10, HELPER)}, "38": {(HOLDS, "", None, TABLE)}}


# -- a function and all it calls ------------------------------------------------------------------------
def _read(walks, fn, size=0x100, narrow=lambda c, _guards: c, **kw):
    """{(class, place): {"use width"}}, the functions past their class's end, the pointers asked for their class."""
    r = Reach(walks, narrow, **kw)
    got = r.read(fn, "C", size if callable(size) else lambda _c: size)
    return {(c, _place(0, p)): {f"{u} {w}" for u, w in uses if not u.startswith(objwalk.SET)} for (c, p), uses in got.places.items()}, \
        got.past, set(got.asked)


def test_what_a_callee_does_is_done_to_the_object(walks):
    """An address inside the object, a value read from it, or both, in any parameter register: what the callee does
    with them lies in the object, at its place, up to two steps from it. A value read wider than it was handed on is
    not it."""
    got, past, asked = _read(walks, HANDS)
    assert {k[1]: v for k, v in got.items()} == {
        "10": {"load 8", "pointer 8"}, "18": {"load 4", "signed 4"}, "48": {"float 4"}, "20": {"store 4"}, "50": {"load 4"},
        "10>4": {"load 8", "pointer 8"}, "a0": {"array 8"}}
    assert (past, asked) == ({}, set())
    assert {k[1]: v for k, v in _read(walks, LEADS)[0].items()} == {
        "8": {"load 8", "integer 8", "pointer 8"}, "8>10": {"load 8", "pointer 8"}, "8>c": {"float 4"}, "8>14": {"load 4"},
        "8>64": {"array 8"}}
    assert {k[1]: v for k, v in _read(walks, THIN)[0].items()} == {"8": {"load 4"}}, "four bytes lead nowhere"
    assert {k[1]: v for k, v in _read(walks, SHIFTS)[0].items()} == {"8": {"load 8", "pointer 8"}, "8>70": {"load 8", "pointer 8"}}, \
        "handed on moved, what memory is reached through is an address"


def test_an_address_stored_in_a_field(walks):
    """Eight bytes set to an address in the image or the frame, or to a parameter's own value, moved or not, where the
    parameter is an address of the object or in it, hold an address; to another parameter's value, whatever the
    caller gave says; to four bytes of it, nothing."""
    assert {k[1]: v for k, v in _read(walks, KEEPS)[0].items()} == {
        "8": {"address 8"}, "10": {"address 8"}, "18": {"address 8"}, "20": {"store 8"}, "28": {"address 8"}, "30": {"store 4"},
        "38": {"store 8"}}
    assert {k[1]: v for k, v in _read(walks, KEPT)[0].items()} == {
        "8": {"load 8"}, "88": {"address 8"}, "90": {"address 8"}, "98": {"address 8"}, "a0": {"address 8"}, "a8": {"address 8"},
        "b0": {"store 4"}, "b8": {"store 8"}}


def test_a_use_beside_a_field_compared_is_in_doubt(walks):
    """A use of a place within 32 bytes of the field compared is told apart, a pointer's in what it leads to and a
    callee's too; the tag's own, and one further off, is not."""
    assert {k[1]: v for k, v in _read(walks, TAGGED)[0].items()} == {
        "8": {"load? 8", "pointer? 8"}, "8>0": {"load 4"}, "10": {"load 1", "integer 1"}, "14": {"load? 4"},
        "18": {"store 4"}, "20": {"equal 4"}, "28": {"load? 4", "integer? 4"}, "34": {"load 4"}}


def test_a_function_that_calls_itself(walks):
    """An address it moved is the next element of a row, no place of the object; a value it read is one step further,
    and the walk ends where the steps do."""
    assert _read(walks, ROW)[0] == {("C", "0"): {"zero 1"}}
    assert _read(walks, NODES)[0] == {("C", "8"): {"load 8", "zero 8", "pointer 8"}, ("C", "8>8"): {"load 8", "zero 8", "pointer 8"}}
    r = Reach(walks, lambda c, _guards: c)
    r.read(NODES, "C", lambda _c: 0x100)
    assert r.deepest == 2


def test_how_deep_calls_are_followed(walks):
    assert ("C", "80") not in _read(walks, THIS, depth=1)[0] and ("C", "80") in _read(walks, THIS, depth=2)[0]


def test_a_function_that_leaves_the_object(walks):
    """A callee that reaches before the object or past its end, or below the address inside it that it is handed (the
    allocator reads a block's header there), was handed another: it is left out whole and named. The class's own
    function is left out only there."""
    out, past, _asked = _read(walks, CAST)
    assert {p for _c, p in out} == {"8", "38", "c", "40"} and past == {}
    out, past, _asked = _read(walks, CAST, 0x40)
    assert {p for _c, p in out} == {"8", "38"} and past == {(DEEPER, "C"): [0x40]}
    out, past, _asked = _read(walks, CAST, 0x3A)
    assert {p for _c, p in out} == {"8"} and past == {(CAST, "C"): [0x38], (DEEPER, "C"): [0x40]}, "one that ends past it is past it"
    out, past, _asked = _read(walks, BLOCKS)
    assert {p for _c, p in out} == {"20"} and past == {(BLOCKS, "C"): [-8]}
    out, past, _asked = _read(walks, GIVES)
    assert {p for _c, p in out} == {"8"} and past == {(BLOCKS, "C"): [-8]}, "below the address inside the object it is handed"
    out, past, _asked = _read(walks, SECOND)
    assert out == {} and past == {(UNMADE, "C"): [-8]}, "handed the whole object from a second base's place in it"


def test_a_function_that_reads_a_blocks_header(walks):
    """The allocator's free, handed a field's value, reads the block's header before it: what it does there and past it,
    and what it hands it to does, is no field of the object's, but the field is a pointer all the same. The class's own code reads an array's last
    element before the end the field points to."""
    out, past, _asked = _read(walks, FREES)
    assert {p: u for (_c, p), u in out.items()} == {"8": {"load 8", "pointer 8"}} and past == {}
    assert Reach(walks, lambda c, _g: c).read(FREES, "C", lambda _c: 0x100).through == {}, "a call through a table there too"
    assert {p for _c, p in _read(walks, LAST)[0]} == {"8", "8>-4"}


def _class(name, parent, size, slots, record):
    return {"name": name, "parent": parent, "size": size, "record_rva": hex(record), "abstract": not slots,
            "vtable": {"status": "resolved", "rva": hex(0x8000 + record), "slots": [hex(s) for s in slots]} if slots else {}}


@pytest.fixture(scope="module")
def known(walks):
    """Base (abstract) > Kind (RECORDS) > Low, High; Base > Side."""
    rows = [_class("Base", None, 0x80, (), 0x9100), _class("Kind", "Base", 0xA0, (HELPER, SEVEN), RECORDS),
            _class("Low", "Kind", 0x100, (HELPER, FIVE, YES), 0x9200), _class("High", "Kind", 0x100, (HELPER, HELPER, HELPER), 0x9300),
            _class("Side", "Base", 0x90, (HELPER, ZERO, NO), 0x9400)]
    parents = {c["name"]: c["parent"] for c in rows}
    return ObjectClasses(rows, parents.get, walks._block)


def test_which_classes_an_object_can_be(known):
    """A guard leaves the classes below that can meet it, and the object is of the nearest class above them all:
    by the ClassDef line, the constant a class's own function answers (one that computes it answers anything), or
    what its table holds; none where none can."""
    def narrow(name, *guards):
        return known.narrow(name, [(g[0], (0, (), 0)) + g[1:] for g in guards])
    assert [known.says(c, 1) for c in ("Kind", "Low", "High", "Side")] == [7, 5, None, 0] and known.says("Kind", 5) is None
    assert (known.says("Low", 2), known.says("Side", 2)) == (1, 0), "a bool's answer"
    assert known._constant(MINUS) == known._constant(LESS) == known._constant(NEGBYTE) == 0xFFFFFFFF
    assert narrow("Base") == "Base" and narrow("Base", (IS, RECORDS)) == "Kind" and narrow("Low", (IS, RECORDS)) == "Low"
    assert narrow("Side", (IS, RECORDS)) is None and narrow("Base", (IS, 0x9999)) is None
    assert narrow("Base", (SAYS, 8, frozenset({5}), True)) == "Kind", "Low, or High, which computes its answer"
    assert narrow("Base", (SAYS, 8, frozenset({5, 7}), False)) == "Base" and narrow("Kind", (SAYS, 8, frozenset({5, 7}), False)) == "High"
    assert narrow("Base", (HOLDS, 8, FIVE)) == "Low" and narrow("Base", (HOLDS, 0x10, HELPER)) == "High"
    assert narrow("Base", (HOLDS, None, 0x8000 + 0x9400)) == "Side"
    assert (known.owner("Low", 0x7F), known.owner("Low", 0x80), known.owner("Low", 0xA0)) == ("Base", "Kind", "Low")
    assert known.common(["Low", "High"]) == "Kind" and known.common(["Low", "Side"]) == "Base"
    assert known.records[RECORDS] == "Kind" and known.size["Low"] == 0x100


def test_what_stands_under_a_guard_is_its_classes(walks, known):
    """A use or a call under a guard counts for the class of the objects that meet it, and for none where none does. A
    guard on another object, one a member points to, stops what is done to that one, whose class is not known, but
    for one that says what it is not; the pointer is told apart as asked for its class."""
    def read(fn, cls):
        r = Reach(walks, known.narrow)
        got = r.read(fn, cls, known.size.get)
        return {(c, _place(0, p)) for c, p in got.places}, got.past, got.asked
    got, past, _asked = read(USESIS, "Base")
    assert got >= {("Kind", "30"), ("Base", "34"), ("Kind", "38"), ("Kind", "3c"), ("Base", "28")} and ("Base", "30") not in got
    assert ("Kind", "80") in got and ("Base", "80") not in got and past == {}, "called on the class the guard says"
    assert {p for _c, p in read(USESIS, "Side")[0]} & {"30", "34", "38", "3c"} == {"34"}
    assert ("Low", "80") in read(USESIS, "Low")[0]
    got, _past, _asked = read(SAID, "Base")
    assert got >= {("Kind", "30"), ("Base", "34"), ("Kind", "3c")}
    got, _past, asked = read(WHOSE, "Base")
    assert {p for _c, p in got if p.startswith("8>3")} == {"8>34", "8>38"} and asked == {("Base", (8,)): {RECORDS}}


# -- whose field a place is ----------------------------------------------------------------------------
def test_whose_field_a_place_is(walks, monkeypatch):
    """A function in several tables runs on an object of the class above them all, and a place is the field of
    the class whose own bytes hold it; a named method's object is its class's. One in the tables of two roots is
    read for each, within the smaller."""
    def cls(name, parent, size, slots=(), ctor=None):
        return {**_class(name, parent, size, slots, 0x9100 + size), "ctor_rva": ctor and hex(ctor), "dtor_rva": None}
    classes = [cls("Root", None, 0x10), cls("Mid", "Root", 0x40, [CAST]), cls("Leaf", "Mid", 0x80, [CAST], STORES),
               cls("Other", None, 0x14, [MEETS]), cls("Third", None, 0x10, [MEETS]),
               cls("Small", None, 0xC, [JOINS]), cls("Large", None, 0x20, [JOINS])]
    methods = [{"name": "Mid::Get", "function": hex(HELPER)}, {"name": "Free::Get", "function": hex(OTHER)}]
    assert fields.functions_of(classes, methods) == {
        CAST: {"Mid", "Leaf"}, STORES: {"Leaf"}, MEETS: {"Other", "Third"}, HELPER: {"Mid"}, JOINS: {"Small", "Large"}}
    monkeypatch.setattr(fields, "own_blocks", lambda _r: walks._block)
    r = _reader()
    got = fields.read(fields.places_of(r, FlowGraph(r), lambda t: t == DIES, classes, methods, lambda _t: []), classes, {})
    at = {c: [f["offset"] for f in fs] for c, fs in got["classes"].items()}
    assert at == {"Root": ["0x8", "0x9", "0xa", "0xc"], "Leaf": ["0x40", "0x50", "0x52", "0x53", "0x54", "0x55", "0x56", "0x58", "0x5c", "0x5e",
                                                                 "0x60", "0x70"],
                  "Mid": ["0x10", "0x14", "0x18", "0x1c", "0x20", "0x24", "0x28", "0x30", "0x38"], "Other": ["0xc"], "Third": ["0xc"],
                  "Small": ["0x8"], "Large": ["0x8"]}
    assert got["past"] == {hex(HELPER): {"offsets": ["0x80"], "classes": 1}, hex(DEEPER): {"offsets": ["0x40"], "classes": 1},
                           hex(JOINS): {"offsets": ["0xc"], "classes": 2}} and got["cut"] == [] and got["functions"] == 6
    c8 = next(f for f in got["classes"]["Root"] if f["offset"] == "0x8")
    assert c8 == {"offset": "0x8", "why": "used at 1 and at 4 bytes",
                  "uses": [["load", 4, hex(CAST), hex(CAST)], ["one", 1, hex(STORES), hex(STORES)]]}


def test_the_calls_through_the_classes_tables(walks, monkeypatch):
    """Every call the classes' functions make through the table of an object of theirs, or of one a member points to, by
    the class whose functions make it (roadmap 3.11): slotcalls.py reads what each passes."""
    classes = [_class("Root", None, 0x10, [UNLESS], 0x9100), _class("Mid", "Root", 0x40, [SWITCH, WHOSE], 0x9110)]
    monkeypatch.setattr(fields, "own_blocks", lambda _r: walks._block)
    r = _reader()
    got = fields.places_of(r, FlowGraph(r), lambda t: t == DIES, classes, [{"name": "Mid::Get", "function": hex(ASKSBYTE)}], lambda _t: [])
    assert {k: {(f, slot) for f, slot, _at, _n, _tail in v} for k, v in got["through"].items()} == {
        ("Root", (0,)): {(UNLESS, 1)}, ("Mid", (0,)): {(SWITCH, 1), (ASKSBYTE, 1)}, ("Mid", (8, 0)): {(WHOSE, 1)}}
