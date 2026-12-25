"""Gera as vozes em português (vozes do Windows) para as narrações.

Textos/dublagem/historias.txt      NOME|personagem|texto          uma fala por gravação
Textos/dublagem/longas/NOME.txt    segundo|personagem|texto       falas em momentos marcados;
                                   a linha "# fundo 0.3" mantém o áudio original baixinho por baixo
Uso: python vozes.py [NOMES...]    (depois rode compilar.py)
"""
import array
import re
import struct
import subprocess
import sys
import wave
from pathlib import Path

import dublar

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / 'Edicoes' / 'dublagem'
TEXTOS = RAIZ / 'Textos' / 'dublagem'
ROM = next((RAIZ / 'ROM').glob('*.bin'))
TAXA_VOZ = 16000
# personagem -> (voz, tom)
VOZES = {
    'narrador': ('Daniel', 1.0), 'dragao': ('Daniel', 0.7), 'guerreiro': ('Daniel', 0.85),
    'homem': ('Daniel', 1.12), 'menino': ('Daniel', 1.4), 'poema': ('Maria', 0.95),
    'mulher': ('Maria', 1.0), 'moca': ('Maria', 1.2), 'menina': ('Maria', 1.4),
}
# como escrever os nomes para a voz pronunciar direito
SOM = {'Bagwell': 'Béguel', 'Niven': 'Níven', 'Lyle': 'Láil', 'Carby': 'Cárbi', 'Shizni': 'Xízni',
       'Shizuni': 'Xizúni', 'noram': 'nóram', 'Aref': 'Árefe', 'Edge': 'Édi', 'Dibble': 'Díbol',
       'Copa DD': 'Copa Dê Dê', 'Org': 'Órgue', 'Orgs': 'Órgues', 'Pete': 'Píti', 'Julius': 'Július', 'Ban': 'Bân'}


def faixas():
    """'XA001_19' -> setores de áudio da gravação original."""
    with ROM.open('rb') as f:
        f.seek(16 * 2352 + 24 + 156)
        raiz = f.read(34)
        pasta = dublar.entradas(f, *dublar.entradas(f, struct.unpack_from('<I', raiz, 2)[0],
                                                     struct.unpack_from('<I', raiz, 10)[0])['XA'])
        saida = {}
        for arq in ('XA000', 'XA001', 'XA002'):
            lba, tam = pasta[arq + '.XA']
            f.seek(lba * 2352)
            for _ in range(tam // 2048):
                s = f.read(2352)
                if s[18] & 4:
                    saida.setdefault(f'{arq}_{s[17]:02d}', []).append(s)
    return saida


def sintetizar(pedidos):
    """pedidos: (arquivo, ritmo, personagem, texto)."""
    linhas = []
    for nome, ritmo, quem, texto in pedidos:
        for escrito, som in SOM.items():
            texto = re.sub(rf'\b{escrito}\b', som, texto)
        voz, tom = VOZES[quem]
        linhas.append(f'{nome}|{ritmo:.3f}|{tom}|{voz}|{texto}')
    lista = PASTA / 'lista.txt'
    lista.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                    str(Path(__file__).with_name('voz.ps1')), '-lista', str(lista),
                    '-pasta', str(PASTA / 'partes')], check=True)


def ler(nome):
    """Amostras de uma voz gerada, sem o silêncio das pontas."""
    with wave.open(str(PASTA / 'partes' / f'{nome}.wav')) as w:
        assert w.getframerate() == TAXA_VOZ and w.getnchannels() == 1
        a = array.array('h', w.readframes(w.getnframes()))
    altos = [i for i, v in enumerate(a) if abs(v) > 250]
    return a[max(0, altos[0] - 400):altos[-1] + 1200]


def gravar(nome, amostras):
    with wave.open(str(PASTA / 'pt' / f'{nome}.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA_VOZ)
        w.writeframes(array.array('h', amostras).tobytes())


def montar(nome, falas, fundo, setores):
    """Coloca cada fala no seu momento; acelera o que não couber até a fala seguinte."""
    total = len(setores) * dublar.POR_SETOR * TAXA_VOZ // dublar.TAXA
    ritmo = [1.0] * len(falas)
    fim_marcado = [t for t, _, _ in falas[1:]] + [total / TAXA_VOZ]
    pendentes = range(len(falas))
    for _ in range(3):
        sintetizar([(f'{nome}_{i:03d}', ritmo[i], falas[i][1], falas[i][2]) for i in pendentes])
        longas = []
        for i in pendentes:
            dur, vaga = len(ler(f'{nome}_{i:03d}')) / TAXA_VOZ, max(1.0, fim_marcado[i] - falas[i][0])
            if dur > vaga and ritmo[i] < 1.5:
                ritmo[i] = min(1.5, ritmo[i] * dur / vaga * 1.03)
                longas.append(i)
        pendentes = longas
        if not pendentes:
            break
    vozes = [ler(f'{nome}_{i:03d}') for i in range(len(falas))]
    # cada fala começa na hora marcada, ou logo depois da anterior; de trás para a frente, para caber
    inicio, livre = [], 0
    for (t, _, _), v in zip(falas, vozes):
        inicio.append(max(int(t * TAXA_VOZ), livre))
        livre = inicio[-1] + len(v)
    limite = total
    for i in range(len(falas) - 1, -1, -1):
        inicio[i] = min(inicio[i], limite - len(vozes[i]))
        limite = inicio[i]
    assert limite >= 0, ('as falas não cabem na gravação', nome)
    saida = array.array('h', bytes(2 * total))
    if fundo:
        antigo = dublar.decodificar(setores)
        for i in range(total):
            x = i * dublar.TAXA // TAXA_VOZ
            saida[i] = int(antigo[x] * fundo)
    for p, v in zip(inicio, vozes):
        for k, s in enumerate(v):
            saida[p + k] = max(-32768, min(32767, saida[p + k] + s))
    gravar(nome, saida)
    atraso = max(p / TAXA_VOZ - f[0] for p, f in zip(inicio, falas))
    print(f'{nome}: {len(falas)} falas, ritmo máximo {max(ritmo):.2f}, maior atraso {atraso:.1f}s')


def main(pedidos):
    (PASTA / 'pt').mkdir(parents=True, exist_ok=True)
    setores = faixas()
    curtas = [l.split('|', 2) for p in sorted(TEXTOS.glob('*.txt'))
              for l in p.read_text(encoding='utf-8').splitlines() if l]
    tarefas = [(n, [(0.0, quem, texto)], 0) for n, quem, texto in curtas]
    for p in sorted((TEXTOS / 'longas').glob('*.txt')):
        linhas = p.read_text(encoding='utf-8').splitlines()
        fundo = next((float(l.split()[2]) for l in linhas if l.startswith('# fundo')), 0)
        falas = [(float(t), q, x) for t, q, x in (l.split('|', 2) for l in linhas if l and l[0] != '#')]
        tarefas.append((p.stem, falas, fundo))
    for nome, falas, fundo in tarefas:
        if not pedidos or nome in pedidos:
            montar(nome, falas, fundo, setores[nome])


if __name__ == '__main__':
    main(sys.argv[1:])
