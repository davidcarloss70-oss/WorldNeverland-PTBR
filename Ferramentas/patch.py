"""Gera Patches/WorldNeverland-PTBR.ppf (PPF 3.0) comparando ROM/*.bin com Edicoes/*.bin.

Depois aplica o patch numa cópia em memória e confere que o resultado é idêntico.
"""
import hashlib
import struct
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
original = next((RAIZ / 'ROM').glob('*.bin')).read_bytes()
novo = (RAIZ / 'Edicoes' / 'WorldNeverland-PTBR.bin').read_bytes()
assert len(original) == len(novo)

ppf = bytearray(b'PPF30\x02' + 'World Neverland PT-BR SLPS-01037'.encode().ljust(50) + bytes(4))
for base in range(0, len(novo), 2352):
    a, b = original[base:base + 2352], novo[base:base + 2352]
    if a == b:
        continue
    i = 0
    while i < len(a):
        if a[i] == b[i]:
            i += 1
            continue
        j = i + 1
        while j < len(a) and j - i < 255 and a[j] != b[j]:
            j += 1
        ppf += struct.pack('<QB', base + i, j - i) + b[i:j]
        i = j

copia, p = bytearray(original), 60
while p < len(ppf):
    pos, n = struct.unpack_from('<QB', ppf, p)
    copia[pos:pos + n] = ppf[p + 9:p + 9 + n]
    p += 9 + n
assert bytes(copia) == novo

destino = RAIZ / 'Patches' / 'WorldNeverland-PTBR.ppf'
destino.parent.mkdir(exist_ok=True)
destino.write_bytes(ppf)
print(f'patch {len(ppf):,} bytes')
print('original', len(original), hashlib.sha256(original).hexdigest())
print('traduzido', hashlib.sha256(novo).hexdigest())
