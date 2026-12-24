"""Montador minimo de MIPS R3000, so com o que os ganchos usam."""
import struct
R = {n: i for i, n in enumerate('zr at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split())}
I = {'addiu': 9, 'sltiu': 11, 'slti': 10, 'andi': 12, 'ori': 13}
M = {'lb': 32, 'lh': 33, 'lw': 35, 'lbu': 36, 'lhu': 37, 'sb': 40, 'sh': 41, 'sw': 43}
F = {'addu': 33, 'subu': 35, 'slt': 42, 'or': 37}


def montar(linhas, base, simbolos=None):
    """linhas: lista de 'rotulo:' ou 'op a,b,c'. Devolve (bytes, rotulos)."""
    nomes = dict(simbolos or {})
    ins, pc = [], base
    for l in linhas:
        l = l.split('#')[0].strip()
        if not l:
            continue
        if l.endswith(':'):
            nomes[l[:-1]] = pc
            continue
        ins.append((pc, l))
        pc += 4

    def num(x):
        x = x.strip()
        if x.startswith('%hi('):
            return (num(x[4:-1]) + 0x8000) >> 16
        if x.startswith('%lo('):
            return num(x[4:-1]) & 0xffff
        if x in nomes:
            return nomes[x]
        return int(x, 0)

    out = bytearray()
    for pc, l in ins:
        op, _, resto = l.partition(' ')
        a = [x.strip() for x in resto.split(',')] if resto else []
        if op == 'nop':
            w = 0
        elif op == 'word':
            w = num(a[0])
        elif op == 'move':
            w = (R[a[1]] << 21) | (R[a[0]] << 11) | 33
        elif op in F:
            w = (R[a[1]] << 21) | (R[a[2]] << 16) | (R[a[0]] << 11) | F[op]
        elif op == 'sll':
            w = (R[a[1]] << 16) | (R[a[0]] << 11) | (num(a[2]) << 6)
        elif op in I:
            w = (I[op] << 26) | (R[a[1]] << 21) | (R[a[0]] << 16) | (num(a[2]) & 0xffff)
        elif op == 'lui':
            w = (15 << 26) | (R[a[0]] << 16) | (num(a[1]) & 0xffff)
        elif op in M:
            off, reg = a[1].rsplit('(', 1)
            w = (M[op] << 26) | (R[reg[:-1]] << 21) | (R[a[0]] << 16) | (num(off) & 0xffff)
        elif op in ('beq', 'bne'):
            d = (num(a[2]) - pc - 4) >> 2
            w = ((4 if op == 'beq' else 5) << 26) | (R[a[0]] << 21) | (R[a[1]] << 16) | (d & 0xffff)
        elif op in ('bltz', 'bgez'):
            d = (num(a[1]) - pc - 4) >> 2
            w = (1 << 26) | (R[a[0]] << 21) | ((op == 'bgez') << 16) | (d & 0xffff)
        elif op == 'j':
            w = (2 << 26) | ((num(a[0]) >> 2) & 0x3ffffff)
        elif op == 'jal':
            w = (3 << 26) | ((num(a[0]) >> 2) & 0x3ffffff)
        elif op == 'jr':
            w = (R[a[0]] << 21) | 8
        else:
            raise ValueError(l)
        out += struct.pack('<I', w)
    return bytes(out), nomes
