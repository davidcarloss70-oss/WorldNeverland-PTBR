"""Troca as narrações (áudio XA) pelas vozes em português de Edicoes/dublagem/pt/XA001_19.wav etc.

O nome do WAV diz o arquivo do disco e o canal. A voz ocupa os mesmos setores da original.
"""
import array
import struct
import sys
import wave
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / 'Edicoes' / 'dublagem' / 'pt'
TAXA, POR_SETOR = 18900, 4032
FILTROS = ((0, 0), (60, 0), (115, -52), (98, -55))

TABELA = []
for n in range(256):
    for _ in range(8):
        n = n >> 1 ^ (0xD8018001 if n & 1 else 0)
    TABELA.append(n)


def edc(dados):
    v = 0
    for b in dados:
        v = v >> 8 ^ TABELA[(v ^ b) & 255]
    return v


def decodificar(setores):
    """Setores XA (2352 bytes) -> amostras."""
    saida, h1, h2 = [], 0, 0
    for s in setores:
        for g in range(24, 24 + 18 * 128, 128):
            for u in range(8):
                p = s[g + 4 + u]
                desloca, (f0, f1) = p & 15, FILTROS[min(p >> 4, 3)]
                for j in range(28):
                    n = s[g + 16 + j * 4 + u // 2] >> 4 * (u & 1) & 15
                    n = (n - 16 if n & 8 else n) << 12
                    v = max(-32768, min(32767, (n >> desloca) + ((h1 * f0 + h2 * f1 + 32) >> 6)))
                    saida.append(v)
                    h1, h2 = v, h1
    return saida


def ler_voz(caminho):
    """WAV mono de 16 bits -> amostras a 18900 Hz, com o volume ajustado."""
    w = wave.open(str(caminho), 'rb')
    assert w.getsampwidth() == 2 and w.getnchannels() == 1, caminho
    taxa = w.getframerate()
    a = array.array('h', w.readframes(w.getnframes()))
    pico = max(map(abs, a)) or 1
    ganho = 29000 / pico
    saida = []
    for i in range(len(a) * TAXA // taxa):
        x = i * taxa / TAXA
        k = int(x)
        b = a[k + 1] if k + 1 < len(a) else 0
        saida.append(int((a[k] + (b - a[k]) * (x - k)) * ganho))
    return saida


def bloco(alvo, h1, h2):
    """Codifica 28 amostras: devolve (parâmetro, 28 nibbles, histórico)."""
    melhor = None
    for f, (f0, f1) in enumerate(FILTROS):
        a, b, pico = h1, h2, 0
        for v in alvo:
            pico = max(pico, abs(v - ((a * f0 + b * f1 + 32) >> 6)))
            a, b = v, a
        if melhor is None or pico < melhor[0]:
            melhor = pico, f
    pico, f = melhor
    f0, f1 = FILTROS[f]
    desloca = 12
    while desloca and pico > 7 << (12 - desloca):
        desloca -= 1
    passo, nibbles = 12 - desloca, []
    for v in alvo:
        previsto = (h1 * f0 + h2 * f1 + 32) >> 6
        n = max(-8, min(7, round((v - previsto) / (1 << passo))))
        nibbles.append(n & 15)
        h1, h2 = max(-32768, min(32767, (n << passo) + previsto)), h1
    return f << 4 | desloca, nibbles, h1, h2


def codificar(amostras, setores):
    total = setores * POR_SETOR
    assert len(amostras) <= total, f'voz longa demais: {len(amostras) / TAXA:.1f}s para {total / TAXA:.1f}s'
    amostras = amostras + [0] * (total - len(amostras))
    h1 = h2 = i = 0
    for _ in range(setores):
        dados = bytearray()
        for _ in range(18):
            params, corpo = [], bytearray(112)
            for u in range(8):
                p, nibbles, h1, h2 = bloco(amostras[i:i + 28], h1, h2)
                i += 28
                params.append(p)
                for j, n in enumerate(nibbles):
                    corpo[j * 4 + u // 2] |= n << 4 * (u & 1)
            dados += bytes(params[:4] * 2 + params[4:] * 2) + corpo
        yield bytes(dados)


def entradas(disco, lba, tam):
    """Conteúdo de uma pasta do disco: nome -> (setor inicial, tamanho)."""
    dados = b''
    for i in range(tam // 2048):
        disco.seek((lba + i) * 2352 + 24)
        dados += disco.read(2048)
    achados, p = {}, 0
    while p < len(dados):
        n = dados[p]
        if not n:
            p = (p // 2048 + 1) * 2048
            continue
        nome = dados[p + 33:p + 33 + dados[p + 32]].decode('latin1').split(';')[0]
        achados[nome] = struct.unpack_from('<I', dados, p + 2)[0], struct.unpack_from('<I', dados, p + 10)[0]
        p += n
    return achados


def aplicar(disco):
    """disco: a imagem aberta em r+b."""
    disco.seek(16 * 2352 + 24 + 156)
    raiz = disco.read(34)
    pasta = entradas(disco, *entradas(disco, struct.unpack_from('<I', raiz, 2)[0], struct.unpack_from('<I', raiz, 10)[0])['XA'])
    vozes = {}
    for caminho in sorted(PASTA.glob('XA*.wav')):
        nome, canal = caminho.stem.split('_')
        vozes.setdefault(nome, {})[int(canal)] = caminho
    for nome, canais in vozes.items():
        lba, tam = pasta[f'{nome}.XA']
        disco.seek(lba * 2352)
        dados = bytearray(disco.read(tam // 2048 * 2352))
        for canal, caminho in canais.items():
            pos = [p for p in range(0, len(dados), 2352) if dados[p + 18] & 4 and dados[p + 17] == canal]
            assert pos and dados[pos[0] + 19] == 4, ('esperado mono 18900 Hz', nome, canal)
            for p, parte in zip(pos, codificar(ler_voz(caminho), len(pos))):
                dados[p + 24:p + 24 + len(parte)] = parte
                if any(dados[p + 2348:p + 2352]):
                    struct.pack_into('<I', dados, p + 2348, edc(dados[p + 16:p + 2348]))
        disco.seek(lba * 2352)
        disco.write(dados)
    return sum(map(len, vozes.values()))
