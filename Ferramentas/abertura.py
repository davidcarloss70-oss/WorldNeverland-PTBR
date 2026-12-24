"""Poema que rola na abertura: uma figura 320x240 (TIM 4bpp) com uma linha a cada 16 pontos."""
import os, struct
from PIL import Image, ImageDraw, ImageFont

TIM = 0xCB800          # posição da figura no GAMEDATA.DAT
FUNDO, CONTORNO = 15, 14   # paleta: 0 = branco ... 14 = preto, 15 = transparente
FONTE = 'C:/Windows/Fonts/' + 'segoeprb.ttf'
TEXTO = os.path.join(os.path.dirname(__file__), '..', 'Textos', 'abertura.txt')


def linha(texto):
    """Uma faixa 320x16 com o texto centrado, claro e contornado."""
    for tam in range(12, 7, -1):
        fonte = ImageFont.truetype(FONTE, tam)
        x0, _, x1, _ = fonte.getbbox(texto, anchor='ls')
        if x1 - x0 <= 316:
            break
    else:
        raise ValueError('linha longa demais na abertura: ' + texto)
    im = Image.new('L', (320, 16))
    ImageDraw.Draw(im).text(((320 - (x1 - x0)) // 2 - x0, 12), texto, 255, fonte, anchor='ls')
    a = im.load()
    cheio = {(x, y) for y in range(16) for x in range(320) if a[x, y] >= 96}
    px = []
    for y in range(16):
        for x in range(320):
            if a[x, y] >= 40:
                px.append(min(CONTORNO, round(CONTORNO * (1 - min(1, a[x, y] / 215)))))
            elif any((x + i, y + j) in cheio for i in (-1, 0, 1) for j in (-1, 0, 1)):
                px.append(CONTORNO)
            else:
                px.append(FUNDO)
    return px


def aplicar(gd):
    n = struct.unpack_from('<I', gd, TIM + 8)[0]
    p = TIM + 8 + n
    _, _, _, w, h = struct.unpack_from('<IHHHH', gd, p)
    assert (w, h) == (80, 240), 'figura do poema não encontrada'
    linhas = open(TEXTO, encoding='utf-8').read().splitlines()
    assert len(linhas) == 15, 'o poema tem 15 linhas'
    px = [v for t in linhas for v in linha(t)]
    gd[p + 12:p + 12 + w * h * 2] = bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2))
