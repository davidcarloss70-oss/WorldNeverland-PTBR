"""Palavrinhas desenhadas como figura: rótulos das telas, botões do menu inicial e o aviso de esgotado.

Fonte própria 3x5, a única que cabe nos espaços de 16 pontos.
"""
import collections
import struct

import nomes

LETRAS = """
A .#. #.# ### #.# #.#
B ##. #.# ##. #.# ##.
C .## #.. #.. #.. .##
D ##. #.# #.# #.# ##.
E ### #.. ##. #.. ###
F ### #.. ##. #.. #..
G .## #.. #.# #.# .##
H #.# #.# ### #.# #.#
I ### .#. .#. .#. ###
L #.. #.. #.. #.. ###
M #.# ### ### #.# #.#
N ##. #.# #.# #.# #.#
O .#. #.# #.# #.# .#.
P ##. #.# ##. #.. #..
Q .#. #.# #.# .#. ..#
R ##. #.# ##. #.# #.#
S .## #.. .#. ..# ##.
T ### .#. .#. .#. .#.
U #.# #.# #.# #.# ###
V #.# #.# #.# #.# .#.
X #.# #.# .#. #.# #.#
. ... ... ... ... .#.
"""
DESENHO = {l.split()[0]: l.split()[1:] for l in LETRAS.strip().split('\n')}
ACENTOS = {'Á': ('A', 2), 'Í': ('I', 2), 'Ó': ('O', 2), 'É': ('E', 2)}


def pontos(texto):
    """(pontos acesos, largura); a linha 0 é do acento, as letras ocupam 1 a 5."""
    tinta, x = set(), 0
    for ch in texto:
        base, acento = ACENTOS.get(ch, (ch, None))
        for j, l in enumerate(DESENHO[base]):
            tinta |= {(x + i, j + 1) for i, p in enumerate(l) if p == '#'}
        if acento is not None:
            tinta.add((x + acento, 0))
        x += 4
    return tinta, x - 1


class Figura:
    """Uma imagem TIM de 4 bits dentro do GAMEDATA."""

    def __init__(self, gd, pos):
        clut = struct.unpack_from('<I', gd, pos + 8)[0]
        self.gd, self.dados = gd, pos + 8 + clut + 12
        self.larg = struct.unpack_from('<H', gd, pos + 8 + clut + 8)[0] * 4

    def ler(self, x, y):
        return self.gd[self.dados + (y * self.larg + x) // 2] >> 4 * (x & 1) & 15

    def por(self, x, y, v):
        p, s = self.dados + (y * self.larg + x) // 2, 4 * (x & 1)
        self.gd[p] = self.gd[p] & ~(15 << s) & 255 | v << s


# rótulos de 8 pontos de altura: (x, y, largura, texto)
TIRA = 0xB5000
ROTULOS = [
    (2496, 0, 32, 'VELOC.'), (2496, 8, 32, 'VIGOR'), (2528, 0, 32, 'ESPÍRITO'),
    (2448, 0, 24, 'ESPADA'), (2448, 8, 32, 'LUTA'), (2472, 0, 24, 'MAGIA'),
    (2480, 8, 16, 'CASA'), (2528, 8, 24, 'TÓPICO'), (2560, 0, 16, 'ITEM'),
    (2584, 0, 32, 'ATLETAS'), (2560, 8, 24, 'COTA'), (2584, 8, 32, 'CHAVES'), (2552, 8, 8, 'D'),
    (2688, 8, 24, 'FAMA'), (2712, 8, 40, 'FAMÍLIA'), (2700, 0, 16, 'AMOR'),
    (2716, 0, 16, 'AMIG'), (2732, 0, 16, 'CONH'), (2748, 0, 24, 'FADIGA'),
    (2752, 8, 24, 'CRISE'), (2776, 8, 24, 'REINO'),
]


def rotulos(gd):
    fig = Figura(gd, TIRA)
    for x0, y0, larg, texto in ROTULOS:
        usados = collections.Counter(fig.ler(x0 + i, y0 + j) for i in range(larg) for j in range(8))
        del usados[0]
        # cores do original: letra 4 (ou 15, nas brancas) com sombra 8 à direita
        letra, sombra = (15 if usados[15] else 4), 8
        tinta, w = pontos(texto)
        assert w <= larg, ('rótulo não cabe', texto)
        escuro = {(x + 1, y) for x, y in tinta} - tinta
        for j in range(8):
            for i in range(larg):
                fig.por(x0 + i, y0 + j, letra if (i, j - 1) in tinta else sombra if (i, j - 1) in escuro else 0)


# botões 32x32 do menu inicial: duas fileiras (aceso e apagado)
MENU = 0xC4800
BOTOES = ['NOVO', 'SEGUIR', 'MIGRAR', 'DUELO']


def botoes(gd):
    fig = Figura(gd, MENU)
    for fileira in (0, 32):
        for k, texto in enumerate(BOTOES):
            x0 = 32 * k
            miolo = collections.Counter(fig.ler(x0 + i, fileira + j) for i in range(3, 29) for j in range(3, 26))
            (fundo, _), (letra, _) = miolo.most_common(2)
            for j in range(3, 31):          # apaga o miolo, repetindo a moldura das laterais
                for i in range(3, 29):
                    fig.por(x0 + i, fileira + j, fundo)
            for j in range(3, 29):          # sobras das letrinhas japonesas encostadas na moldura
                for i in (29, 30, 31):
                    fig.por(x0 + i, fileira + j, fig.ler(x0 + i, fileira + 10))
            for j in (29, 30):              # a moldura de baixo é o espelho da de cima
                for i in range(32):
                    fig.por(x0 + i, fileira + j, fig.ler(x0 + i, fileira + 31 - j))
            grande = nomes.palavra(texto[0], 5)   # inicial três vezes maior
            w = max(i for i, _ in grande) + 1
            for i, j in grande:
                for a in range(3):
                    for b in range(3):
                        fig.por(x0 + (32 - 3 * w) // 2 + 3 * i + a, fileira + 1 + 3 * j + b, letra)
            tinta, w = pontos(texto)
            for i, j in tinta:
                fig.por(x0 + (32 - w) // 2 + i, fileira + 21 + j, letra)


# carimbo "esgotado" (antes うりきれ)
CARIMBO = 0xAA800


def carimbo(gd):
    fig = Figura(gd, CARIMBO)
    caixa = [(i, j) for i in range(309, 339) for j in range(4, 13)]
    (fundo, _), (letra, _) = collections.Counter(fig.ler(*p) for p in caixa).most_common(2)
    for p in caixa:
        fig.por(*p, fundo)
    tinta, w = pontos('ESGOT.')
    for i, j in tinta:
        fig.por(309 + (30 - w) // 2 + i, 5 + j, letra)


def aplicar(gd):
    rotulos(gd)
    botoes(gd)
    carimbo(gd)
