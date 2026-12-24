"""Telas com texto desenhado (mapa, calendário, Guia do reino).

Textos/imagens/*.txt:
    @POSICAO                      posição (hexa) da imagem no GAMEDATA.DAT
    x y w h [opções]|texto        apaga a caixa e escreve dentro dela, quebrando por palavra
Opções: u sublinhado · c centralizado · w letra branca · r letra vermelha ·
        f=rrggbb cor do fundo · n não apaga · s letra menor ·
        b borda na caixa · i refaz um fundo com desenho. "|" no texto força nova linha.
"""
import collections
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import mdec

PASTA = Path(__file__).resolve().parent.parent / 'Textos' / 'imagens'
FONTES = {False: (ImageFont.truetype('C:/Windows/Fonts/tahoma.ttf', 10), 11),
          True: (ImageFont.truetype('C:/Windows/Fonts/tahoma.ttf', 9), 9)}


def ler_specs():
    paginas = collections.OrderedDict()
    atual = None
    for arq in sorted(PASTA.glob('*.txt')):
        for n, linha in enumerate(arq.read_text(encoding='utf-8').splitlines(), 1):
            if not linha or linha.startswith('#'):
                continue
            if linha[0] == '@':
                atual = paginas.setdefault(int(linha[1:], 16), [])
                continue
            cab, texto = linha.split('|', 1)
            p = cab.split()
            atual.append((tuple(map(int, p[:4])), p[4:], texto, f'{arq.name}:{n}'))
    return paginas


def quebrar(texto, fonte, largura):
    linhas = []
    for trecho in texto.split('|'):
        atual = ''
        for palavra in trecho.split(' '):
            tent = atual + ' ' + palavra if atual else palavra
            if atual and fonte.getlength(tent) > largura:
                linhas.append(atual)
                atual = palavra
            else:
                atual = tent
        linhas.append(atual)
    return linhas


def desenhar(rgb, itens, avisos):
    im = Image.fromarray(rgb)
    # primeiro apaga tudo, depois escreve: caixas vizinhas não se comem
    for (x, y, w, h), ops, texto, onde in itens:
        if 'n' in ops:
            continue
        if 'i' in ops:
            # refaz o fundo ligando a primeira e a última linha da caixa (sem os pontos claros)
            a = np.asarray(im).copy()

            def liso(lin):
                return np.array([np.percentile(a[lin, max(x + k - 8, 0):x + k + 9], 30, axis=0) for k in range(w)])

            topo, base = liso(y), liso(y + h - 1)
            f = np.linspace(0, 1, h)[:, None, None]
            a[y:y + h, x:x + w] = topo[None] * (1 - f) + base[None] * f
            im = Image.fromarray(a)
            continue
        fundo = next((o[2:] for o in ops if o.startswith('f=')), None)
        if fundo:
            cor = tuple(bytes.fromhex(fundo))
        else:
            reg = rgb[y:y + h, x:x + w].reshape(-1, 3)
            chave = collections.Counter(map(tuple, reg >> 3)).most_common(1)[0][0]
            cor = tuple(np.median(reg[((reg >> 3) == chave).all(1)], 0).astype(int))
        ImageDraw.Draw(im).rectangle((x, y, x + w - 1, y + h - 1), fill=tuple(int(c) for c in cor))
    d = ImageDraw.Draw(im)
    d.fontmode = '1'
    for (x, y, w, h), ops, texto, onde in itens:
        if not texto:
            continue
        fonte, alt = FONTES['s' in ops]
        if 'b' in ops:
            d.rectangle((x - 1, y - 1, x + w, y + h), outline=(175, 85, 60))
        linhas = quebrar(texto, fonte, w)
        larg = max(fonte.getlength(l) for l in linhas)
        if larg > w + 1 or len(linhas) * alt > h + 2:
            avisos.append(f'{onde}: não coube ({len(linhas)} linhas x {int(larg)} px em {w}x{h}): {texto[:40]}')
        cor = (255, 255, 255) if 'w' in ops else (200, 30, 30) if 'r' in ops else (45, 40, 35)
        for i, l in enumerate(linhas):
            lx = x + (w - fonte.getlength(l)) // 2 if 'c' in ops else x
            ly = y + i * alt - 1
            d.text((lx, ly), l, font=fonte, fill=cor)
            if 'u' in ops and l:
                d.line((lx, ly + alt, lx + fonte.getlength(l), ly + alt), fill=cor)
    return np.asarray(im)


# balões de fala: figura 4bpp no GAMEDATA; a caixa é o miolo do balão
BALOES = 0x91800
FALAS = [((8, 17, 33, 8), 'Ei!'), ((194, 17, 60, 8), 'Quem paga?'), ((6, 33, 52, 9), 'Boa tarde'),
         ((122, 33, 52, 9), 'Vamos lá!'), ((5, 49, 53, 9), 'Boa noite'), ((66, 49, 60, 9), 'Bem-vindo!'),
         ((194, 65, 61, 9), 'Mãos cheias'), ((5, 65, 38, 9), 'Bom dia'), ((50, 65, 44, 9), 'Valeu!')]


def baloes(gd):
    clut = struct.unpack_from('<I', gd, BALOES + 8)[0]
    dados = BALOES + 8 + clut + 12
    larg = struct.unpack_from('<H', gd, BALOES + 8 + clut + 8)[0] * 4
    fonte = FONTES[True][0]

    def pos(x, y):
        return dados + y * larg // 2 + x // 2

    def ler(x, y):
        return (gd[pos(x, y)] >> 4 * (x & 1)) & 15

    for (x, y, w, h), texto in FALAS:
        usados = collections.Counter(ler(x + i, y + j) for j in range(h) for i in range(w)).most_common()
        fundo, letra = usados[0][0], usados[1][0]
        m = Image.new('1', (w, h))
        d = ImageDraw.Draw(m)
        d.fontmode = '1'
        caixa = fonte.getbbox(texto)
        d.text(((w - (caixa[2] - caixa[0])) // 2 - caixa[0], -1), texto, font=fonte, fill=1)
        for j in range(h):
            for i in range(w):
                p, s = pos(x + i, y + j), 4 * ((x + i) & 1)
                gd[p] = gd[p] & ~(15 << s) & 255 | (letra if m.getpixel((i, j)) else fundo) << s


def aplicar(gd, previa=None):
    """Grava os balões e as telas traduzidas em `gd` (bytearray)."""
    baloes(gd)
    original = bytes(gd)
    specs = ler_specs()
    avisos = []
    for pos, itens in specs.items():
        rgb, q, usado = mdec.decodificar(original[pos:pos + 0xa000])
        nova = desenhar(rgb, itens, avisos)
        palavras = struct.unpack_from('<H', original, pos)[0]
        dados, _ = mdec.codificar(nova, usado, q0=max(1, q - 3), palavras=palavras)
        velho = original[pos:pos + usado]
        p = original.find(velho)
        while p >= 0:
            gd[p:p + usado] = dados.ljust(usado, b'\0')
            p = original.find(velho, p + usado)
        if previa is not None:
            previa[pos] = mdec.decodificar(dados)[0]
    for a in avisos:
        print('AVISO', a)
    return len(specs)
