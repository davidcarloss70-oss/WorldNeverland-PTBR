"""World Neverland: Olerud Oukoku Monogatari (SLPS_010.37) - compila o disco em PT-BR.

Uso: python compilar.py            (le ../ROM/*.bin, grava ../Edicoes/WorldNeverland-PTBR.bin)
     python compilar.py --lista N  (mostra o lote N de textos ainda sem traducao)

Os textos do jogo sao lidos do disco do usuario; aqui so ficam as traducoes, por endereco.
"""
import collections
import re
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import imagens
import abertura
import nomes
import rotulos
import dublar
import mips

RAIZ = Path(__file__).resolve().parent.parent
ROM = next((RAIZ / 'ROM').glob('*.bin'))
SAIDA = RAIZ / 'Edicoes' / 'WorldNeverland-PTBR.bin'


# ---------------------------------------------------------------- disco
def carregar(caminho):
    f = caminho.open('rb')

    def setor(n):
        f.seek(n * 2352 + 24)
        return f.read(2048)

    pvd = setor(16)
    raiz = struct.unpack_from('<I', pvd, 158)[0], struct.unpack_from('<I', pvd, 166)[0]
    arquivos = {}
    dados = b''.join(setor(raiz[0] + i) for i in range(raiz[1] // 2048))
    p = 0
    while p < len(dados):
        n = dados[p]
        if not n:
            p = (p // 2048 + 1) * 2048
            continue
        nome = dados[p + 33:p + 33 + dados[p + 32]].decode('latin1').split(';')[0]
        if not dados[p + 25] & 2:
            arquivos['/' + nome] = (struct.unpack_from('<I', dados, p + 2)[0], struct.unpack_from('<I', dados, p + 10)[0])
        p += n

    def ler(nome):
        lba, tam = arquivos[nome]
        return b''.join(setor(lba + i) for i in range((tam + 2047) // 2048))[:tam]

    return arquivos, ler


# EDC/ECC de setor MODE2 form1
_F, _B, _T = [0] * 256, [0] * 256, [0] * 256
for _i in range(256):
    _j = (_i << 1) ^ (0x11D if _i & 0x80 else 0)
    _F[_i] = _j & 255
    _B[_i ^ _F[_i]] = _i
    _c = _i
    for _ in range(8):
        _c = (_c >> 1) ^ (0xD8018001 if _c & 1 else 0)
    _T[_i] = _c


def _ecc(src, maj, mn, mult, inc):
    out = bytearray(maj * 2)
    size = maj * mn
    for m in range(maj):
        ix = (m >> 1) * mult + (m & 1)
        a = b = 0
        for _ in range(mn):
            t = src[ix]
            ix = (ix + inc) % size
            a ^= t
            b ^= t
            a = _F[a]
        a = _B[_F[a] ^ b]
        out[m] = a
        out[m + maj] = a ^ b
    return out


def corrigir(sec):
    c = 0
    for v in sec[16:2072]:
        c = (c >> 8) ^ _T[(c ^ v) & 255]
    sec[2072:2076] = struct.pack('<I', c)
    base = bytearray(sec[12:])
    base[0:4] = bytes(4)
    p = _ecc(base, 86, 24, 2, 86)
    sec[2076:2248] = p
    base[2076 - 12:2248 - 12] = p
    sec[2248:2352] = _ecc(base, 52, 43, 86, 88)
    return sec


# ---------------------------------------------------------------- textos
arquivos, ler = carregar(ROM)
EXE = ler('/SLPS_010.37')
GD = ler('/GAMEDATA.DAT')
BASE = struct.unpack_from('<I', EXE, 0x18)[0] - 0x800
POS_LISTA = 0xD1564
LISTA = EXE[POS_LISTA:EXE.index(0, POS_LISTA)].decode('cp932')
TABELA = 0x800C41E0 - BASE + 16 * 2581   # glifos: 16 bytes cada, largura em +6
# strings lidas de 2 em 2 bytes por funcoes sem gancho: ficam em 2 bytes por letra
SEM_GANCHO = {0x80046F14, 0x8004B0D0, 0x8005B3D4, 0x80075E68, 0x800760B4,
              0x80084108, 0x80084F8C, 0x8003C148, 0x8003C824, 0x8004A7B4}


# textos que a busca geral nao acha, porque vem colados a dados sem um zero antes
COLADOS = [0x5F78, 0x6160, 0x6450, 0x73FC, 0x7434, 0x77F8, 0x7D8C, 0x10E8C, 0xD508C, 0xD5890,
           0xD6D38, 0xD7F7C]
# rotulos copiados byte a byte para a pilha: ficam no lugar, com desenhos proprios de ate 2 glifos
ROTULOS = {0x3078: ('仕事', ['Trab.']), 0x3080: ('学校', ['Esc.']),
           0x10B24: ('赤', ['V.']), 0x10B28: ('青', ['Az']), 0x10800: ('でおます', [])}


def extrair():
    achadas = {o: EXE[o:EXE.index(0, o)].decode('cp932') for o in COLADOS}
    for m in re.finditer(rb'[^\x00]+', EXE):
        try:
            t = m.group().decode('cp932')
        except UnicodeDecodeError:
            continue
        nucleo = re.sub(r'%[0-9a-zA-Z]|%', '', t)
        jp = [c for c in nucleo if c > '\x7f']
        if m.start() != POS_LISTA and jp and all(c in LISTA or c in '○×' for c in jp) and all(c >= ' ' or c == '\n' for c in t):
            achadas[m.start()] = t
    ptr = collections.defaultdict(list)
    for i in range(0x800, len(EXE) - 3, 4):
        v = struct.unpack_from('<I', EXE, i)[0] - BASE
        if v in achadas:
            ptr[v].append(i)
    hi, cod = {}, collections.defaultdict(list)
    for i in range(0x800, len(EXE) - 3, 4):
        w = struct.unpack_from('<I', EXE, i)[0]
        op, rs, rt, im = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        if op == 15:
            hi[rt] = (im << 16, i)
        elif op in (9, 13) and rs in hi and i - hi[rs][1] <= 64:
            v = hi[rs][0] + (im - 0x10000 if op == 9 and im & 0x8000 else im) - BASE
            if v in achadas:
                cod[v].append(i)
    return {o: (t, ptr[o], cod[o]) for o, t in sorted(achadas.items()) if ptr[o] or cod[o]}


TEXTOS = extrair()


def espacos(jp, pt):
    """Recuos e espacos de emenda: '_' no fim vale um espaco; frases sao montadas por pedacos."""
    if not jp.strip('\u3000'):
        return jp
    if pt.endswith('_'):
        return pt[:-1] + ' '
    if jp.endswith('%a\u3000') and pt.endswith('%a'):
        return pt + '\u3000'
    if pt.endswith((',', ':')) or (jp.endswith('\u3000') and not pt.endswith('\u3000')):
        return pt + ' '
    return pt


def traducoes():
    """Textos/*.txt: 'ENDERECO|texto'. Vale para todas as strings iguais a do endereco."""
    porjp = {}
    for arq in sorted((RAIZ / 'Textos').glob('*.txt')):
        for linha in arq.read_text(encoding='utf-8').splitlines():
            if '|' in linha and not linha.startswith('='):
                o, pt = linha.split('|', 1)
                jp = TEXTOS[int(o, 16)][0]
                porjp[jp] = espacos(jp, pt)
    return porjp


def excecoes():
    """'=ENDERECO|texto': vale só para aquele endereço (a mesma palavra japonesa em outro uso)."""
    porend = {}
    for arq in sorted((RAIZ / 'Textos').glob('*.txt')):
        for linha in arq.read_text(encoding='utf-8').splitlines():
            if linha.startswith('='):
                o, pt = linha[1:].split('|', 1)
                porend[int(o, 16)] = espacos(TEXTOS[int(o, 16)][0], pt)
    return porend


def pendentes(porjp):
    vistos = set()
    for o, (t, _, _) in TEXTOS.items():
        if t not in porjp and t not in vistos:
            vistos.add(t)
            yield o, t


# ---------------------------------------------------------------- fonte
ACENTOS = 'áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇüºª'
ASCII = ''.join(chr(c) for c in range(33, 127) if chr(c) != '%')
LETRAS = ASCII + '%' + ACENTOS
BYTE = {c: ord(c) for c in ASCII}
BYTE.update({c: 0xA1 + i for i, c in enumerate(ACENTOS)})
BYTE[' '] = 32
# caracteres japoneses que continuam podendo aparecer dentro de uma traducao
V_MANUAL = ['X...X', 'X...X', 'X...X', '.X.X.', '.X.X.', '..X..']


def desenhar(gd, exe):
    fonte = ImageFont.truetype('C:/Windows/Fonts/tahoma.ttf', 10)
    slots = [i for i in range(300, 900) if '一' <= LISTA[i] <= '龠' and LISTA.count(LISTA[i]) == 1
             and LISTA[i] not in '執事赤青学校葬年仕']
    assert len(slots) > len(LETRAS)
    mapa, largura = {}, {}
    def gravar(i, im, avanco):
        tinta = {(x, y) for x in range(12) for y in range(12) if im.getpixel((x, y))}
        sombra = ({(x + 1, y + dy) for x, y in tinta for dy in (0, 1)} | {(x, y + 1) for x, y in tinta}) - tinta
        j = i - 210
        cx, cy = 128 + (j % 21) * 12, (j // 21) * 12
        for y in range(12):
            for x in range(12):
                v = 10 if (x, y) in tinta else 9 if (x, y) in sombra else 0
                p = 0x9E040 + (cy + y) * 192 + (cx + x) // 2
                sf = 4 * ((cx + x) % 2)
                gd[p] = (gd[p] & (255 ^ (15 << sf))) | (v << sf)
        assert struct.unpack_from('<H', exe, TABELA + 16 * i + 6)[0] == 12
        struct.pack_into('<H', exe, TABELA + 16 * i + 6, avanco)

    def tela(largo):
        im = Image.new('1', (largo, 12), 0)
        d = ImageDraw.Draw(im)
        d.fontmode = '1'
        return im, d

    livre = iter(slots)
    for ch, i in zip(LETRAS + ' ', livre):
        mapa[ch] = LISTA[i]
        im, d = tela(12)
        if ch == 'v':
            for y, l in enumerate(V_MANUAL):
                for x, p in enumerate(l):
                    if p == 'X':
                        im.putpixel((x, y + 4), 1)
        elif ch != ' ':
            d.text((0, -1), ch, font=fonte, fill=1)
        caixa = im.getbbox()
        largura[ch] = min(12, caixa[2] + 1) if caixa else 4
        gravar(i, im, largura[ch])

    for pos, (jp, pecas) in ROTULOS.items():
        assert EXE[pos:pos + len(jp) * 2 + 1] == jp.encode('cp932') + b'\0'
        novo = b''
        for texto in pecas:
            im, d = tela(24)
            d.text((0, -1), texto, font=fonte, fill=1)
            fim = im.getbbox()[2] + 1
            assert fim <= 24, texto
            quantos = len(jp)
            if quantos == 1:
                assert fim <= 12, texto
            for k in range(quantos):
                i = next(livre)
                gravar(i, im.crop((12 * k, 0, 12 * k + 12, 12)), 12 if k + 1 < quantos else max(1, fim - 12 * k) + 2)
                novo += LISTA[i].encode('cp932')
        exe[pos:pos + len(jp) * 2] = novo.ljust(len(jp) * 2, b'\0')
    return mapa, largura, LISTA.index(mapa[' '])


# ---------------------------------------------------------------- codificacao
FICHA = re.compile(r'%[0-9a-zA-Z]|.', re.S)
CODIGOS_DIC = [*range(2, 10), *range(11, 32), 0x7F, 0x80, 0xA0, 0xFD, 0xFE, 0xFF]
FORMATO = {'%s', '%d', '%c', '%b'}


def fichas(pt):
    return FICHA.findall(pt.replace('\n', '%a'))


def montar_dicionario(textos):
    """Escolhe os trechos que mais economizam espaco (1 byte cada)."""
    trechos = []
    for pt in textos:
        atual = ''
        for f in fichas(pt) + ['%a']:
            if len(f) == 1 and f in BYTE:
                atual += f
            else:
                if atual:
                    trechos.append(atual)
                atual = ''
    dic = []
    for marca in range(len(CODIGOS_DIC)):
        freq = collections.Counter()
        for t in trechos:
            for pedaco in t.split('\x00'):
                for n in range(2, 8):
                    for k in range(len(pedaco) - n + 1):
                        freq[pedaco[k:k + n]] += 1
        if not freq:
            break
        melhor = max(freq, key=lambda s: freq[s] * (len(s) - 1))
        if freq[melhor] < 6:
            break
        dic.append(melhor)
        trechos = [t.replace(melhor, '\x00') for t in trechos]
    return dic


def codificar(pt, mapa, dic):
    """1 byte por letra; %s, %d, %c e %b caem em posicao par; tamanho par."""
    out = bytearray()
    lista = fichas(pt)
    k = 0
    while k < len(lista):
        f = lista[k]
        if len(f) > 1:
            if f in FORMATO and len(out) % 2:
                out.append(1)
            out += f.encode('ascii')
            k += 1
        elif f in BYTE:
            j = k
            while j < len(lista) and len(lista[j]) == 1 and lista[j] in BYTE:
                j += 1
            s = ''.join(lista[k:j])
            custo = [0] * (len(s) + 1)
            passo = [None] * len(s)
            for p in range(len(s) - 1, -1, -1):
                custo[p], passo[p] = custo[p + 1] + 1, (1, BYTE[s[p]])
                for n, t in enumerate(dic):
                    if s.startswith(t, p) and custo[p + len(t)] + 1 < custo[p]:
                        custo[p], passo[p] = custo[p + len(t)] + 1, (len(t), CODIGOS_DIC[n])
            p = 0
            while p < len(s):
                out.append(passo[p][1])
                p += passo[p][0]
            k = j
        else:
            assert f in LISTA or f in '○×', ('caractere sem letra', f, pt)
            out += f.encode('cp932')
            k += 1
    if len(out) % 2:
        out.append(1)
    return bytes(out)


def codificar2(pt, mapa):
    """2 bytes por letra, para as strings lidas por funcoes sem gancho."""
    return ''.join(f if len(f) > 1 else mapa.get(f, f) for f in fichas(pt)).encode('cp932')


# ---------------------------------------------------------------- codigo dos ganchos
BUFFER = 0x801F4000   # dois buffers de 1 KB, fora do programa
GANCHOS = [(0x8004295C, 'a1'), (0x80042A3C, 'a1'), (0x80042E18, 'a1'), (0x80043024, 'a0'),
           (0x80043240, 'a0'), (0x80041C38, 'a2'), (0x80041D90, 'a2'), (0x80052AC8, 'a0'),
           (0x80053034, 'a1')]
QUEBRA = [0x80042004, 0x80041F18]
DIALOGO = {0x80052AC8, 0x80053034}


def codigo(inicio, exe, espaco, mapa, dic):
    blob = bytearray(2)
    tab = [0] * 256
    for ch, b in BYTE.items():
        tab[b] = len(blob)
        blob += mapa[ch].encode('cp932') + b'\0\0'
    for n, t in enumerate(dic):
        tab[CODIGOS_DIC[n]] = len(blob)
        blob += ''.join(mapa[c] for c in t).encode('cp932') + b'\0\0'
    while len(blob) % 4:
        blob.append(0)
    dados = struct.pack('<256H', *tab) + bytes(blob) + bytes(4)   # +0 TAB, +512 BLOB
    s = {'TAB': inicio, 'BLOB': inicio + 512, 'VEZ': inicio + len(dados) - 4, 'BUF': BUFFER}
    pc = inicio + len(dados)
    corpo = '''
expandir:                       # t8 = origem, t9 = retorno; devolve v1
    lui t0,%hi(VEZ)
    lw t1,%lo(VEZ)(t0)
    nop
    xori_
    sw t1,%lo(VEZ)(t0)
    sll t1,t1,10
    lui v1,%hi(BUF)
    addiu v1,v1,%lo(BUF)
    addu v1,v1,t1
    move t7,v1
    move t6,t8
proximo:
    lbu t0,0(t6)
    addiu t6,t6,1
    beq t0,zr,fim
    sltiu t1,t0,0x81
    bne t1,zr,um
    sltiu t1,t0,0xa0
    bne t1,zr,dois
    sltiu t1,t0,0xe0
    bne t1,zr,um
    sltiu t1,t0,0xfd
    beq t1,zr,um
    nop
dois:
    sb t0,0(t7)
    lbu t0,0(t6)
    addiu t6,t6,1
    sb t0,1(t7)
    addiu t7,t7,2
    j proximo
    nop
um:
    addiu t1,zr,37
    beq t0,t1,dois
    addiu t1,zr,1
    beq t0,t1,proximo
    sll t1,t0,1
    lui t2,%hi(TAB)
    addu t2,t2,t1
    lhu t2,%lo(TAB)(t2)
    nop
    beq t2,zr,cru
    lui t3,%hi(BLOB)
    addiu t3,t3,%lo(BLOB)
    addu t3,t3,t2
copia:
    lbu t4,0(t3)
    lbu t5,1(t3)
    addiu t3,t3,2
    beq t4,zr,proximo
    nop
    sb t4,0(t7)
    sb t5,1(t7)
    j copia
    addiu t7,t7,2
cru:
    sb t0,0(t7)
    j proximo
    addiu t7,t7,1
fim:
    sb zr,0(t7)
    jr t9
    sb zr,1(t7)
quebrar:                        # t8 = janela: troca espacos por quebra de linha (-1)
    lh t0,10(t8)
    lh t1,4(t8)
    addiu t2,t8,12
    move t3,zr                  # x
    move t4,zr                  # ultimo espaco
    move t5,zr                  # x depois dele
    lui v1,0x800d
    lw v1,0x1c78(v1)
    nop
letra:
    blez_
    lh v0,0(t2)
    addiu t0,t0,-1
    bgez v0,glifo
    addiu t6,zr,-1
    bne v0,t6,segue
    nop
    move t3,zr
    j segue
    move t4,zr
glifo:
    addu t6,v1,v0
    sll t6,t6,4
    lui t7,0x800c
    addu t7,t7,t6
    lhu t7,0x41e6(t7)
    addiu t6,zr,ESPACO
    bne v0,t6,soma
    addu t3,t3,t7
    move t4,t2
    move t5,t3
soma:
    slt t6,t3,t1
    bne t6,zr,segue
    nop
    beq t4,zr,segue
    addiu t6,zr,-1
    sh t6,0(t4)
    subu t3,t3,t5
    move t4,zr
segue:
    j letra
    addiu t2,t2,2
saiu:
    jr t9
    nop
quebrar_sjis:                   # t8 = texto do dialogo: espaco vira %a antes de passar da caixa
    addiu sp,sp,-56
    sw ra,16(sp)
    sw s0,20(sp)
    sw s1,24(sp)
    sw s2,28(sp)
    sw s3,32(sp)
    sw a0,36(sp)
    sw a1,40(sp)
    sw a2,44(sp)
    sw a3,48(sp)
    sw t9,52(sp)
    move s0,t8                  # posicao
    move s1,zr                  # x
    move s2,zr                  # ultimo espaco
    move s3,zr                  # x depois dele
par:
    lbu t0,0(s0)
    nop
    beq t0,zr,pronto
    nop
    jal 0x800428c8
    move a0,s0
    addiu t0,zr,-1
    bne v0,t0,largura
    nop
    move s1,zr
    j prox
    move s2,zr
largura:
    jal 0x80041ebc
    move a0,v0
    addu s1,s1,v0
    lbu t0,0(s0)
    lbu t1,1(s0)
    addiu t2,zr,ESPALTO
    bne t0,t2,cabe
    addiu t2,zr,ESPBAIXO
    bne t1,t2,cabe
    nop
    move s2,s0
    move s3,s1
cabe:
    slti t0,s1,144
    bne t0,zr,prox
    nop
    beq s2,zr,prox
    addiu t0,zr,37
    sb t0,0(s2)
    addiu t0,zr,97
    sb t0,1(s2)
    subu s1,s1,s3
    move s2,zr
prox:
    j par
    addiu s0,s0,2
pronto:
    lw ra,16(sp)
    lw s0,20(sp)
    lw s1,24(sp)
    lw s2,28(sp)
    lw s3,32(sp)
    lw a0,36(sp)
    lw a1,40(sp)
    lw a2,44(sp)
    lw a3,48(sp)
    lw t9,52(sp)
    nop
    jr t9
    addiu sp,sp,56
'''
    corpo = corpo.replace('xori_', 'word 0x39290001').replace('blez_', 'beq t0,zr,saiu')
    linhas = corpo.strip().split('\n')

    def tramp(nome, addr, pre, destino, pos):
        o = addr - BASE
        w1, w2 = struct.unpack_from('<II', exe, o)
        for w in (w1, w2):
            assert w >> 26 not in (1, 2, 3, 4, 5, 6, 7) and not (w >> 26 == 0 and w & 63 in (8, 9)), hex(addr)
        return ([nome + ':'] + pre +
                [f'lui t9,%hi(volta_{nome})', f'addiu t9,t9,%lo(volta_{nome})', f'j {destino}', 'nop', f'volta_{nome}:'] +
                pos + [f'word {w1}', f'word {w2}', f'j {addr + 8}', 'nop'])

    for addr, reg in GANCHOS:
        nome = f'g{addr:x}'
        pos = [f'move {reg},v1']
        if addr in DIALOGO:             # depois de expandir, quebrar as linhas por palavra
            pos += ['move t8,v1', f'lui t9,%hi(fim_{nome})', f'addiu t9,t9,%lo(fim_{nome})',
                    'j quebrar_sjis', 'nop', f'fim_{nome}:']
        linhas += tramp(nome, addr, [f'move t8,{reg}'], 'expandir', pos)
    for addr in QUEBRA:
        linhas += tramp(f'q{addr:x}', addr, ['move t8,a0'], 'quebrar', [])
    s['ESPACO'] = espaco
    s['ESPALTO'], s['ESPBAIXO'] = mapa[' '].encode('cp932')
    bin_, nomes = mips.montar(linhas, pc, s)
    for prefixo, addr in [('g', a) for a, _ in GANCHOS] + [('q', a) for a in QUEBRA]:
        salto = (2 << 26) | ((nomes[f'{prefixo}{addr:x}'] >> 2) & 0x3FFFFFF)
        struct.pack_into('<II', exe, addr - BASE, salto, 0)
    return dados + bin_


def poke(exe, addr, antigo, novo):
    assert struct.unpack_from('<I', exe, addr - BASE)[0] == antigo, hex(addr)
    struct.pack_into('<I', exe, addr - BASE, novo)


def mover_buffer_dialogo(exe):
    """O jogo monta as falas em 0x8014E4A4, onde so cabem 516 bytes: passa para uma area de 2 KB."""
    velho, novo, hi, n = 0x8014E4A4, BUFFER + 0x800, {}, 0
    assert struct.pack('<I', velho) not in EXE
    for i in range(0x800, len(EXE) - 3, 4):
        w = struct.unpack_from('<I', EXE, i)[0]
        op, rs, rt, im = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        if op == 15:
            hi[rt] = (im << 16, i)
        elif op == 9 and rs in hi and i - hi[rs][1] <= 64:
            v = hi[rs][0] + (im - 0x10000 if im & 0x8000 else im)
            if velho <= v < velho + 516:
                alvo = novo + v - velho
                assert (alvo + 0x8000) >> 16 == (novo + 0x8000) >> 16
                struct.pack_into('<H', exe, hi[rs][1], (alvo + 0x8000) >> 16)
                struct.pack_into('<H', exe, i, alvo & 0xFFFF)
                n += 1
    assert n >= 40, n


def compilar():
    exe, gd = bytearray(EXE), bytearray(GD)
    porjp = traducoes()
    mapa, largura, espaco = desenhar(gd, exe)

    # o avanco de cada letra passa a vir da tabela de glifos (+6) e nao do sprite (+8)
    for a in (0x80041EF8, 0x80041F98, 0x8004208C, 0x8004213C, 0x80042254):
        poke(exe, a, 0x84440000, 0x94420006)
        j = struct.unpack_from('<I', exe, a + 4 - BASE)[0]
        assert j >> 26 == 3
        poke(exe, a + 4, j, 0)
        poke(exe, a + 12, 0x94420008, 0)
    poke(exe, 0x800421F4, 0x96020008, 0x96220006)
    # o dialogo contava letra de 8 px como 12 na hora de quebrar a linha
    for a in (0x80052B3C, 0x80052C30, 0x80052CB8, 0x800530B0):
        poke(exe, a, 0x2402000C, 0)

    mover_buffer_dialogo(exe)

    # nomes dos atributos que a tela de luta copia byte a byte: ficam no lugar, 2 bytes por letra
    for jp, pt in (('スピード', 'Vel.'), ('スタミナ', 'Vig.'), ('スピリット', 'Esp.')):
        velho, novo = jp.encode('cp932'), codificar2(pt, mapa)
        for m in re.finditer(b'(?<=\\x00)' + re.escape(velho) + b'(?=\\x00)', EXE):
            if m.start() not in TEXTOS:
                exe[m.start():m.end()] = novo.ljust(len(velho), b'\0')

    feitos = {o: v for o, v in TEXTOS.items() if v[0] in porjp}

    def funcao(i):
        while struct.unpack_from('<I', EXE, i - 8)[0] != 0x03E00008 and struct.unpack_from('<I', EXE, i - 4)[0] != 0x03E00008:
            i -= 4
        return i + BASE

    dois = {o for o, v in feitos.items() if any(funcao(u) in SEM_GANCHO for u in v[2])}
    pt = {o: porjp[v[0]] for o, v in feitos.items()}
    pt.update(excecoes())
    dic = montar_dicionario([pt[o] for o, v in feitos.items() if o not in dois])
    bruto = {o: (codificar2(pt[o], mapa) if o in dois else codificar(pt[o], mapa, dic)) + b'\0\0'
             for o, v in feitos.items()}

    # espaco liberado pelos textos japoneses
    livres = []
    for o in feitos:
        fim = EXE.index(0, o) + 1
        alinhado = (fim + 3) & ~3
        if not any(EXE[fim:alinhado]):
            fim = alinhado
        livres.append([o, fim])
    livres.sort()
    juntos = []
    for a, b in livres:
        if juntos and a <= juntos[-1][1]:
            juntos[-1][1] = max(juntos[-1][1], b)
        else:
            juntos.append([a, b])
    for a, b in juntos:
        exe[a:b] = bytes(b - a)
    total = sum(b - a for a, b in juntos)

    def reservar(tam, hi=None, alinhar=4):
        melhor = None
        for k, (a, b) in enumerate(juntos):
            ini = (a + alinhar - 1) & -alinhar
            if hi is not None:
                ini = max(ini, (hi << 16) - 0x8000 - BASE)
                ini = (ini + alinhar - 1) & -alinhar
                if (BASE + ini + 0x8000) >> 16 != hi:
                    continue
            if ini + tam <= b and (melhor is None or b - a < melhor[0]):
                melhor = (b - a, k, ini)
        if melhor is None:
            raise SystemExit(f'Sem espaco para {tam} bytes: encurte textos.')
        _, k, ini = melhor
        a, b = juntos.pop(k)
        if ini > a:
            juntos.append([a, ini])
        if ini + tam < b:
            juntos.append([ini + tam, b])
        juntos.sort()
        return ini

    tam_codigo = len(codigo(BASE + 0x1000, bytearray(EXE), espaco, mapa, dic))
    onde = reservar(tam_codigo, alinhar=16)
    exe[onde:onde + tam_codigo] = codigo(BASE + onde, exe, espaco, mapa, dic)

    usados = {}
    ordem = sorted(feitos, key=lambda o: (not feitos[o][2], -len(bruto[o])))
    for o in ordem:
        _, ptrs, cods = feitos[o]
        his = set()
        for u in cods:
            w = struct.unpack_from('<I', EXE, u)[0]
            v = BASE + o
            assert w >> 26 == 9 and w & 0xFFFF == v & 0xFFFF, ('ref nao prevista', hex(o))
            his.add((v + 0x8000) >> 16)
        assert len(his) <= 1
        hi = his.pop() if his else None
        b = bruto[o]
        novo = usados.get(b)
        if novo is None or (hi is not None and (BASE + novo + 0x8000) >> 16 != hi):
            novo = reservar(len(b), hi, alinhar=2)
            exe[novo:novo + len(b)] = b
            usados[b] = novo
        for p in ptrs:
            struct.pack_into('<I', exe, p, BASE + novo)
        for u in cods:
            struct.pack_into('<H', exe, u, (BASE + novo) & 0xFFFF)

    latina = BASE + reservar(512)
    nomes.aplicar(exe, gd, BASE, mapa, latina)
    nomes.desenho_direto(exe, BASE, latina, BASE + reservar(512), BASE + reservar(24))
    print('telas traduzidas', imagens.aplicar(gd))
    abertura.aplicar(gd)
    rotulos.aplicar(gd)

    SAIDA.parent.mkdir(exist_ok=True)
    shutil.copyfile(ROM, SAIDA)
    with SAIDA.open('r+b') as out:
        for nome, velho, novo in (('/SLPS_010.37', EXE, bytes(exe)), ('/GAMEDATA.DAT', GD, bytes(gd))):
            for k in range(0, len(velho), 2048):
                parte = novo[k:k + 2048]
                if parte == velho[k:k + 2048]:
                    continue
                pos = (arquivos[nome][0] + k // 2048) * 2352
                out.seek(pos)
                sec = bytearray(out.read(2352))
                assert corrigir(sec[:]) == sec
                sec[24:24 + len(parte)] = parte
                out.seek(pos)
                out.write(corrigir(sec))
    with SAIDA.open('r+b') as out:
        print('falas dubladas', dublar.aplicar(out))
    SAIDA.with_suffix('.cue').write_text(
        f'FILE "{SAIDA.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
    sobra = sum(b - a for a, b in juntos)
    print(f'textos traduzidos {len(feitos)}/{len(TEXTOS)}; espaco {total}, sobra {sobra}; dicionario {len(dic)}')


if __name__ == '__main__':
    if '--lista' in sys.argv:
        n = int(sys.argv[sys.argv.index('--lista') + 1])
        falta = list(pendentes(traducoes()))
        print(len(falta), 'pendentes')
        for o, t in falta[:n]:
            print(f'{o:x}|{t}'.replace('\n', '\\n'))
    else:
        compilar()
