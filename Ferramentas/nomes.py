"""Nomes em letras latinas.

O jogo guarda cada nome como até 6 códigos de 1 byte (katakana). Aqui os códigos passam a
valer letras latinas, nas duas fontes (a dos textos e a pequena, dos sprites), a tabela de
1440 nomes é reescrita e o teclado de "Digite o nome" vira ABC.
"""
import collections
import struct
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOMES, TOTAL = 0x800DE33C, 1440
CONVERSAO = 0x800E0D64          # código -> 2 bytes SJIS
TECLADO = 0x800E5E88            # 6 linhas x 17 colunas (5, vão, 5, vão, 5)
FONTE_PEQUENA = 0x91800         # TIM 4bpp em GAMEDATA; célula 8x8 = (256 + 8*(c%16), 8*(c//16))

# fichas dos moradores iniciais em GAMEDATA: 23 cenários x 120 pessoas, nome no byte 134
FICHAS, CENARIOS, CENARIO, PESSOAS, FICHA = 0xD5000 + 134, 23, 0x12000, 120, 508

# nomes que só existem nas fichas (bytes originais em hexadecimal -> nome latino)
SO_NAS_FICHAS = {
    'd7f1d8a80000': 'Lovely',
    'f3dde6acafb8': 'Bonjac',
    'ccd7b2dde221': 'Flying',
    'c2f2d9b8d8dd': 'Tuberc',
    'e0dde2c6b0d9': 'Gungnr',
    'f9d8c4d70000': 'Vritra',
    'ccaab2dbdd00': 'Feilon',
    'cfe2c5bd0000': 'Magnus',
    'd0ecc13b0000': 'Mizuti',
    'cfd5d7000000': 'Mayura',
    'd0aed9c6b0d9': 'Mjolni',
    'bdbed8000000': 'Suseri',
    'f8c6a8000000': 'Pony',
    'e6aab2b80000': 'Jake',
    'bcc9f1000000': 'Shinob',
    'f1dbcab0ee00': 'Brohad',
    'bddab2f6c6d9': 'Sleipn',
    'b6ddeed80000': 'Kandor',
    'eeb0c5c23b00': 'Donut♥',
    'bcadddd2b200': 'Shumey',
    'c3b2cca7dd00': 'Tiffan',
    'eab200000000': 'Dai',
    'f3b2e6acb000': 'Voyage',
    'c3d7c9000000': 'Terano',
    'cfb2c8d90000': 'Mainel',
    'd0ce00000000': 'Miho',
}

MAIUSCULAS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
MINUSCULAS = 'abcdefghijklmnopqrstuvwxyz'
EXTRAS = "áàâãéêíóôõúçÁÉÍ-.'"
LIVRES = [c for c in range(0xB1, 0xFA) if c not in (0xDE, 0xDF)]
CODIGO = dict(zip(MAIUSCULAS + MINUSCULAS + EXTRAS, LIVRES))
CODIGO.update({' ': 0x20, '!': 0x21, '?': 0x3F, '·': 0x3A, '♥': 0x3B})
CODIGO.update({str(d): 0x30 + d for d in range(10)})

# outros nomes gravados do mesmo jeito (cargos, "lojas" e nomes especiais): endereço -> texto
OUTROS = {
    0x800E5A14: 'Ryal', 0x800E5A1A: 'Juiz', 0x800E5A20: 'Padre', 0x800E5A26: 'Miko',
    0x800E5A2C: 'Aroma', 0x800E5A32: 'Mestre', 0x800E5A38: 'Caixão', 0x800E5A3E: 'Loja A',
    0x800E5A44: 'Loja B', 0x800E5A4A: 'Loja C', 0x800E5A50: 'Loja D', 0x800E5A56: 'Loja E', 0x800E5A5C: 'Ryal',
    0x800E7918: 'Tukshi', 0x800E7924: 'Arale', 0x800E7930: 'Kirin', 0x800E793C: 'Rashal',
    0x800E7948: 'Haruno', 0x800E79B4: 'Mocaya', 0x800E79C0: 'Tough',
    **{0x800E7954 + 12 * i: 'Naftal' for i in range(8)},
}

LINHAS = ['ABCDE FGHIJ KLMNO', "PQRST UVWXY Z-.'♥", 'abcde fghij klmno',
          'pqrst uvwxy z·!? ', 'áàâãé êíóôõ úçÁÉÍ', '01234 56789']

# letras 5x6 da fonte pequena (linhas 1 a 6 da célula)
DESENHOS = """
A .##.. #..#. #..#. ####. #..#. #..#.
B ###.. #..#. ###.. #..#. #..#. ###..
C .###. #.... #.... #.... #.... .###.
D ###.. #..#. #..#. #..#. #..#. ###..
E ####. #.... ###.. #.... #.... ####.
F ####. #.... ###.. #.... #.... #....
G .###. #.... #.... #.##. #..#. .###.
H #..#. #..#. ####. #..#. #..#. #..#.
I ###.. .#... .#... .#... .#... ###..
J ..##. ...#. ...#. ...#. #..#. .##..
K #..#. #.#.. ##... #.#.. #..#. #..#.
L #.... #.... #.... #.... #.... ####.
M #...# ##.## #.#.# #...# #...# #...#
N #..#. ##.#. ##.#. #.##. #.##. #..#.
O .##.. #..#. #..#. #..#. #..#. .##..
P ###.. #..#. #..#. ###.. #.... #....
Q .##.. #..#. #..#. #..#. #.#.. .#.#.
R ###.. #..#. #..#. ###.. #.#.. #..#.
S .###. #.... .##.. ...#. ...#. ###..
T ##### ..#.. ..#.. ..#.. ..#.. ..#..
U #..#. #..#. #..#. #..#. #..#. .##..
V #...# #...# #...# .#.#. .#.#. ..#..
W #...# #...# #.#.# #.#.# ##.## #...#
X #..#. #..#. .##.. .##.. #..#. #..#.
Y #...# .#.#. ..#.. ..#.. ..#.. ..#..
Z ####. ...#. ..#.. .#... #.... ####.
a ..... .##.. ...#. .###. #..#. .###.
b #.... #.... ###.. #..#. #..#. ###..
c ..... ..... .###. #.... #.... .###.
d ...#. ...#. .###. #..#. #..#. .###.
e ..... .##.. #..#. ####. #.... .###.
f ..##. .#... ###.. .#... .#... .#...
g ..... .###. #..#. .###. ...#. .##..
h #.... #.... ###.. #..#. #..#. #..#.
i .#... ..... .#... .#... .#... .#...
j ..#.. ..... ..#.. ..#.. ..#.. ##...
k #.... #..#. #.#.. ##... #.#.. #..#.
l .#... .#... .#... .#... .#... ..#..
m ..... ..... ##.#. #.#.# #.#.# #.#.#
n ..... ..... ###.. #..#. #..#. #..#.
o ..... ..... .##.. #..#. #..#. .##..
p ..... ###.. #..#. ###.. #.... #....
q ..... .###. #..#. .###. ...#. ...#.
r ..... ..... #.##. ##... #.... #....
s ..... ..... .###. ##... ..##. ###..
t .#... .#... ###.. .#... .#... ..##.
u ..... ..... #..#. #..#. #..#. .###.
v ..... ..... #..#. #..#. #.#.. .#...
w ..... ..... #...# #.#.# #.#.# .#.#.
x ..... ..... #..#. .##.. .##.. #..#.
y ..... #..#. #..#. .###. ...#. .##..
z ..... ..... ####. ..#.. .#... ####.
á ..#.. .#... .##.. ..##. #.#.. .###.
à .#... ..#.. .##.. ..##. #.#.. .###.
â .#... #.#.. .##.. ..##. #.#.. .###.
ã .#.#. #.#.. .##.. ..##. #.#.. .###.
é ..#.. .#... .##.. ####. #.... .###.
ê .#... #.#.. .##.. ####. #.... .###.
í ..#.. .#... ..... .#... .#... .#...
ó ..#.. .#... .##.. #..#. #..#. .##..
ô .#... #.#.. .##.. #..#. #..#. .##..
õ .#.#. #.#.. .##.. #..#. #..#. .##..
ú ..#.. .#... #..#. #..#. #..#. .###.
ç ..... .###. #.... .###. ..#.. .#...
Á ..#.. .##.. #..#. ####. #..#. #..#.
É ..#.. ####. #.... ###.. #.... ####.
Í ..#.. ###.. .#... .#... .#... ###..
- ..... ..... ..... ###.. ..... .....
. ..... ..... ..... ..... ..... .#...
' .#... .#... ..... ..... ..... .....
"""


def bytes_do_nome(texto):
    assert 0 < len(texto) <= 6, ('nome com mais de 6 letras', texto)
    return bytes(CODIGO[c] for c in texto).ljust(6, b'\0')


def ler_nomes():
    nomes = (RAIZ / 'Textos' / 'nomes' / 'nomes.txt').read_text(encoding='utf-8').split()
    assert len(nomes) == TOTAL, ('quantidade de nomes', len(nomes))
    return nomes


def fichas(gd, originais, nomes):
    """Troca o nome (katakana) de cada ficha pelo latino correspondente."""
    latino = {bytes.fromhex(h): n for h, n in SO_NAS_FICHAS.items()}
    for velho, novo in zip(originais, nomes):
        latino.setdefault(velho, novo)
    trocadas, fora = 0, set()
    for c in range(CENARIOS):
        for p in range(PESSOAS):
            o = FICHAS + c * CENARIO + p * FICHA
            campo = bytes(gd[o:o + 6])
            if campo in latino:
                gd[o:o + 6] = bytes_do_nome(latino[campo])
                trocadas += 1
            elif 0xA6 <= campo[0] <= 0xF9:
                fora.add(campo)
    return trocadas, fora


# palavras dos recordes e rankings, desenhadas como imagem: (x0, x1, y, texto). O jogo recorta
# pedaços fixos, então cada palavra fica dentro do espaço da japonesa.
PAINEIS = [
    (128, 168, 48, 'Copa DD'), (168, 192, 48, 'Novo'),
    (128, 136, 56, 'º'), (136, 164, 56, 'anos'), (164, 180, 56, 'vsB'),
    (128, 163, 64, 'Recorde'), (163, 180, 64, 'vit.'), (128, 180, 72, 'Sequência'),
    (124, 145, 80, 'Taça'), (145, 177, 80, 'Líder'), (179, 213, 80, 'Liga A'), (213, 232, 80, 'ger.'),
    (124, 140, 88, 'Ger'), (140, 156, 88, 'At.'), (156, 171, 88, 'Vid'), (172, 201, 88, 'Cônj.'),
    (212, 220, 88, 'a'), (220, 228, 88, 'de'),
    (232, 256, 80, 'Slot1'), (232, 256, 88, 'Slot2'),
    (0, 10, 120, 'º'), (12, 40, 120, 'Labor'), (0, 10, 128, 'Bi'), (12, 40, 128, 'Grana'),
    (0, 34, 136, 'Ranking'), (36, 52, 136, 'Vida'),
    (0, 27, 144, 'Surra'), (28, 54, 144, 'Fora'), (0, 8, 152, 'p'),
]


def desenhos():
    d = {l.split()[0]: l.split()[1:] for l in DESENHOS.strip().split('\n')}
    d['1'] = ['.#...', '##...', '.#...', '.#...', '.#...', '###..']
    d['2'] = ['.##..', '#..#.', '...#.', '..#..', '.#...', '####.']
    d['º'] = ['.#...', '#.#..', '.#...', '.....', '###..', '.....']
    return d


def palavra(texto, largo):
    """Pontos acesos de `texto` em letras estreitas, apertando o espaço até caber em `largo`."""
    d = desenhos()
    for folga, espaco in ((1, 3), (1, 2), (0, 2), (0, 1)):
        tinta, x = set(), 0
        for ch in texto:
            if ch == ' ':
                x += espaco
                continue
            pontos = [(i, j) for j, l in enumerate(d[ch]) for i, p in enumerate(l) if p == '#']
            esq = min(i for i, _ in pontos)
            tinta |= {(x + i - esq, j + 1) for i, j in pontos}
            x += max(i for i, _ in pontos) - esq + 1 + folga
        if x - folga <= largo:
            return tinta
    raise AssertionError(('palavra não cabe', texto, largo))


def paineis(gd):
    clut = struct.unpack_from('<I', gd, FONTE_PEQUENA + 8)[0]
    dados = FONTE_PEQUENA + 8 + clut + 12

    def pos(x, y):
        return dados + y * 192 + x // 2, 4 * (x & 1)

    cores = []
    for x0, x1, y, _ in PAINEIS:
        usados = collections.Counter()
        for j in range(8):
            for x in range(x0, x1):
                p, s = pos(x, y + j)
                usados[gd[p] >> s & 15] += 1
        del usados[0]
        cores.append([c for c, _ in usados.most_common(2)])
    for (x0, x1, y, texto), (letra, sombra) in zip(PAINEIS, cores):
        tinta = palavra(texto, x1 - x0)
        escuro = {(x + 1, j) for x, j in tinta} - tinta
        for j in range(8):
            for x in range(x1 - x0):
                p, s = pos(x0 + x, y + j)
                v = letra if (x, j) in tinta else sombra if (x, j) in escuro else 0
                gd[p] = gd[p] & ~(15 << s) & 255 | v << s


def aplicar(exe, gd, base, mapa, tabela):
    """`tabela` é o endereço de 512 bytes livres para a cópia latina da tabela de conversão.

    A original não pode mudar: o desenho dos textos a consulta para achar os primeiros glifos.
    """
    nomes = ler_nomes()
    originais = [bytes(exe[NOMES - base + 6 * i:NOMES - base + 6 * i + 6]) for i in range(TOTAL)]
    trocadas, fora = fichas(gd, originais, nomes)
    assert not fora, ('nomes de fichas fora da tabela', fora)
    print('nomes: tabela', TOTAL, '| fichas', trocadas)
    for i, nome in enumerate(nomes):
        o = NOMES - base + 6 * i
        exe[o:o + 6] = bytes_do_nome(nome)
    for end, nome in OUTROS.items():
        o = end - base
        exe[o:o + 6] = bytes_do_nome(nome)
    latina = bytearray(exe[CONVERSAO - base:CONVERSAO - base + 512])
    for ch, c in CODIGO.items():
        if ch in mapa and not ch.isdigit():
            latina[2 * c:2 * c + 2] = mapa[ch].encode('cp932')
    exe[tabela - base:tabela - base + 512] = latina
    for lui in (0x800431F4,):     # só código -> texto: 0x80043320 desenha e usa a lista da fonte
        hi, lo = struct.unpack_from('<II', exe, lui - base)
        assert hi >> 16 & 0xFC00 == 0x3C00 and hi & 0xFFFF == 0x800E and lo & 0xFFFF == 3428
        struct.pack_into('<H', exe, lui - base, (tabela + 0x8000) >> 16)
        struct.pack_into('<H', exe, lui + 4 - base, tabela & 0xFFFF)

    paineis(gd)

    teclas = bytearray()
    for n, linha in enumerate(LINHAS):
        for i, ch in enumerate(linha):
            teclas.append(2 if i in (5, 11) else CODIGO[ch])
        if n == 5:
            teclas += bytes([2, 0x20, 0x01])            # vão, espaço e FIM
    o = TECLADO - base
    assert exe[o:o + 5] == bytes([0xB1, 0xB2, 0xB3, 0xB4, 0xB5])
    exe[o:o + 102] = bytes(teclas).ljust(102, b'\0')

    clut = struct.unpack_from('<I', gd, FONTE_PEQUENA + 8)[0]
    dados = FONTE_PEQUENA + 8 + clut + 12
    for linha in DESENHOS.strip().split('\n'):
        ch, *linhas = linha.split()
        c = CODIGO[ch]
        tinta = {(x, y + 1) for y, l in enumerate(linhas) for x, p in enumerate(l) if p == '#'}
        sombra = {(x + 1, y) for x, y in tinta} - tinta
        for y in range(8):
            for x in range(8):
                v = 15 if (x - 1, y) in tinta else 11 if (x - 1, y) in sombra else 0
                px, py = 256 + 8 * (c % 16) + x, 8 * (c // 16) + y
                p, s = dados + py * 192 + px // 2, 4 * (px & 1)
                gd[p] = gd[p] & ~(15 << s) & 255 | v << s


def desenho_direto(exe, base, latina, glifos, rotina):
    """Duas listas (moradores da casa e afins) desenham o nome código a código, como se fosse glifo.

    `rotina` troca o código pelo glifo da letra latina e segue para o desenho (0x80041cbc).
    `glifos`: 512 bytes livres para a tabela código -> glifo.
    """
    lista = bytes(exe[CONVERSAO - base:])
    posicao = {}
    for i in range(len(lista) // 2):
        par = lista[2 * i:2 * i + 2]
        if not par[0]:
            break
        posicao.setdefault(par, i)
    for c in range(256):
        par = bytes(exe[latina - base + 2 * c:latina - base + 2 * c + 2])
        novo = par != lista[2 * c:2 * c + 2]
        struct.pack_into('<H', exe, glifos - base + 2 * c, posicao[par] if novo else c)
    hi, lo = (glifos + 0x8000) >> 16, glifos & 0xFFFF
    codigo = [0x3C010000 | hi,              # lui  at, hi(glifos)
              0x00061040,                   # sll  v0, a2, 1
              0x00220821,                   # addu at, at, v0
              0x94260000 | lo,              # lhu  a2, lo(at)
              0x08000000 | (0x80041CBC >> 2 & 0x3FFFFFF),    # j desenho
              0]
    struct.pack_into('<6I', exe, rotina - base, *codigo)
    for chamada in (0x8004B094, 0x8004B2CC):
        assert struct.unpack_from('<I', exe, chamada - base)[0] == 0x0C000000 | (0x80041CBC >> 2 & 0x3FFFFFF)
        struct.pack_into('<I', exe, chamada - base, 0x0C000000 | (rotina >> 2 & 0x3FFFFFF))
