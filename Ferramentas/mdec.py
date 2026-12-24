"""Imagens BS v2 (MDEC) do PlayStation: decodificar e codificar telas inteiras."""
import struct

import numpy as np

QT = np.array([
    2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37,
    19, 22, 26, 27, 29, 34, 34, 38, 22, 22, 26, 27, 29, 34, 37, 40,
    22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58,
    26, 27, 29, 34, 38, 46, 56, 69, 27, 29, 35, 38, 46, 56, 69, 83], np.float64)
ZZ = sorted(range(64), key=lambda i: ((i // 8 + i % 8), (i % 8 if (i // 8 + i % 8) % 2 == 0 else i // 8)))

# tabela MPEG-1 B.14 (sem o bit de sinal)
_T = """11 0 1;011 1 1;0100 0 2;0101 2 1;00101 0 3;00111 3 1;00110 4 1;000110 1 2;000111 5 1;000101 6 1;000100 7 1
0000110 0 4;0000100 2 2;0000111 8 1;0000101 9 1;00100110 0 5;00100001 0 6;00100101 1 3;00100100 3 2;00100111 10 1
00100011 11 1;00100010 12 1;00100000 13 1;0000001010 0 7;0000001100 1 4;0000001011 2 3;0000001111 4 2
0000001001 5 2;0000001110 14 1;0000001101 15 1;0000001000 16 1;000000011101 0 8;000000011000 0 9
000000010011 0 10;000000010000 0 11;000000011011 1 5;000000010100 2 4;000000011100 3 3;000000010010 4 3
000000011110 6 2;000000010101 7 2;000000010001 8 2;000000011111 17 1;000000011010 18 1;000000011001 19 1
000000010111 20 1;000000010110 21 1;0000000011010 0 12;0000000011001 0 13;0000000011000 0 14;0000000010111 0 15
0000000010110 1 6;0000000010101 1 7;0000000010100 2 5;0000000010011 3 4;0000000010010 5 3;0000000010001 9 2
0000000010000 10 2;0000000011111 22 1;0000000011110 23 1;0000000011101 24 1;0000000011100 25 1;0000000011011 26 1"""
TABELA = {}
for _l in _T.replace('\n', ';').split(';'):
    c, r, v = _l.split()
    TABELA[c] = (int(r), int(v))
for _i in range(16):
    TABELA['000000000' + format(31 - _i, '05b')] = (0, 16 + _i)
for _i in range(9):
    TABELA['0000000000' + format(24 - _i, '05b')] = (0, 32 + _i)
for _i in range(7):
    TABELA['0000000000' + format(31 - _i, '05b')] = (1, 8 + _i)
for _c, _r, _v in [(19, 1, 15), (18, 1, 16), (17, 1, 17), (16, 1, 18), (20, 6, 3), (26, 11, 2), (25, 12, 2),
                   (24, 13, 2), (23, 14, 2), (22, 15, 2), (21, 16, 2), (31, 27, 1), (30, 28, 1), (29, 29, 1),
                   (28, 30, 1), (27, 31, 1)]:
    TABELA['00000000000' + format(_c, '05b')] = (_r, _v)
CODIGO = {v: k for k, v in TABELA.items()}

_n = np.arange(8)
C = np.cos((2 * _n[None, :] + 1) * _n[:, None] * np.pi / 16) * 0.5
C[0] /= np.sqrt(2)


def decodificar(dados, larg=320, alt=240):
    """Devolve (rgb alt x larg x 3, qscale, bytes usados)."""
    _, magia, q, versao = struct.unpack_from('<4H', dados, 0)
    assert magia == 0x3800 and versao == 2
    bits = ''.join(format(w, '016b') for (w,) in struct.iter_unpack('<H', dados[8:8 + 40000 & ~1]))
    p = 0
    mw, mh = larg // 16, alt // 16
    y_ = np.zeros((alt, larg))
    cb_ = np.zeros((alt // 2, larg // 2))
    cr_ = np.zeros((alt // 2, larg // 2))

    def bloco():
        nonlocal p
        co = np.zeros(64)
        dc = int(bits[p:p + 10], 2)
        p += 10
        co[0] = (dc - 1024 if dc & 512 else dc) * 2
        k = 0
        while True:
            if bits.startswith('10', p):
                p += 2
                break
            if bits.startswith('000001', p):
                run = int(bits[p + 6:p + 12], 2)
                v = int(bits[p + 12:p + 22], 2)
                v = v - 1024 if v & 512 else v
                p += 22
            else:
                for n in range(2, 17):
                    t = TABELA.get(bits[p:p + n])
                    if t:
                        break
                else:
                    raise ValueError('codigo invalido')
                run, v = t
                p += n
                if bits[p] == '1':
                    v = -v
                p += 1
            k += run + 1
            z = ZZ[k]
            co[z] = np.trunc(v * QT[z] * q / 8)
        return C.T @ co.reshape(8, 8) @ C

    for mx in range(mw):
        for my in range(mh):
            cr_[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8] = bloco()
            cb_[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8] = bloco()
            for dy, dx in ((0, 0), (0, 8), (8, 0), (8, 8)):
                y_[my * 16 + dy:my * 16 + dy + 8, mx * 16 + dx:mx * 16 + dx + 8] = bloco()
    cr = cr_.repeat(2, 0).repeat(2, 1)
    cb = cb_.repeat(2, 0).repeat(2, 1)
    y = y_ + 128
    rgb = np.stack([y + 1.402 * cr, y - 0.3437 * cb - 0.7143 * cr, y + 1.772 * cb], -1)
    return np.clip(rgb + 0.5, 0, 255).astype(np.uint8), q, 8 + (p + 15) // 16 * 2


def _codificar(planos, q):
    y_, cb_, cr_ = planos
    mh, mw = y_.shape[0] // 16, y_.shape[1] // 16
    saida = []
    total = 0   # codigos MDEC (para o campo de tamanho)

    def bloco(px):
        nonlocal total
        co = (C @ px @ C.T).reshape(64)
        dc = max(-512, min(510, int(round(co[0] / 2))))
        saida.append(format(dc & 1023, '010b'))
        run = 0
        for k in range(1, 64):
            z = ZZ[k]
            v = co[z] * 8 / (QT[z] * q)
            v = int(np.sign(v) * np.floor(abs(v) + 0.4))
            v = max(-511, min(511, v))
            if not v:
                run += 1
                continue
            c = CODIGO.get((run, abs(v)))
            if c:
                saida.append(c + ('1' if v < 0 else '0'))
            else:
                saida.append('000001' + format(run, '06b') + format(v & 1023, '010b'))
            total += 1
            run = 0
        saida.append('10')
        total += 2

    for mx in range(mw):
        for my in range(mh):
            bloco(cr_[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8])
            bloco(cb_[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8])
            for dy, dx in ((0, 0), (0, 8), (8, 0), (8, 8)):
                bloco(y_[my * 16 + dy:my * 16 + dy + 8, mx * 16 + dx:mx * 16 + dx + 8])
    saida.append('0111111111')
    bits = ''.join(saida)
    bits += '0' * (-len(bits) % 16)
    corpo = b''.join(struct.pack('<H', int(bits[i:i + 16], 2)) for i in range(0, len(bits), 16))
    palavras = (total + 1) // 2
    palavras = (palavras + 31) // 32 * 32
    return struct.pack('<4H', palavras, 0x3800, q, 2) + corpo


def codificar(rgb, maximo, q0=1, palavras=0xffff):
    """Codifica com a melhor qualidade que couber em `maximo` bytes e `palavras` de códigos MDEC.

    O jogo reserva a memória pelo tamanho da imagem original: passar dele estraga a borda direita.
    """
    r, g, b = [rgb[..., i].astype(np.float64) for i in range(3)]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = (b - y) / 1.772
    cr = (r - y) / 1.402

    def meio(a):
        return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4

    planos = (y - 128, meio(cb), meio(cr))
    for q in range(max(1, q0), 64):
        out = _codificar(planos, q)
        if len(out) <= maximo and struct.unpack_from('<H', out)[0] <= palavras:
            return out, q
    raise ValueError('imagem nao cabe')
