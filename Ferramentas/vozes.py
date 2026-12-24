"""Gera as vozes em português (Windows) a partir de Textos/dublagem/*.txt, no tempo de cada gravação.

Uso: python vozes.py   (depois rode compilar.py)
"""
import re
import struct
import subprocess
import sys
import wave
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / 'Edicoes' / 'dublagem'
ROM = next((RAIZ / 'ROM').glob('*.bin'))
TONS = {'narrador': 1.0, 'dragao': 0.7}
# como escrever os nomes para a voz pronunciar direito
SOM = {'Bagwell': 'Béguel', 'Niven': 'Níven', 'Lyle': 'Láil', 'Carby': 'Cárbi', 'Shizni': 'Xízni',
       'noram': 'nóram', 'Aref': 'Árefe', 'Edge': 'Édi', 'Dibble': 'Díbol', 'Copa DD': 'Copa Dê Dê', 'Org': 'Órgue',
       'Orgs': 'Órgues', 'Pete': 'Píti', 'Julius': 'Július', 'Ban': 'Bân'}


def duracoes():
    """'XA001_19' -> segundos que a gravação original ocupa."""
    sys.path.insert(0, str(Path(__file__).parent))
    import dublar
    with ROM.open('rb') as f:
        f.seek(16 * 2352 + 24 + 156)
        raiz = f.read(34)
        pasta = dublar.entradas(f, *dublar.entradas(f, struct.unpack_from('<I', raiz, 2)[0],
                                                     struct.unpack_from('<I', raiz, 10)[0])['XA'])
        saida = {}
        for arq in ('XA001', 'XA002'):
            lba, tam = pasta[arq + '.XA']
            f.seek(lba * 2352)
            for _ in range(tam // 2048):
                s = f.read(2352)
                if s[18] & 4:
                    nome = f'{arq}_{s[17]:02d}'
                    saida[nome] = saida.get(nome, 0) + dublar.POR_SETOR / dublar.TAXA
    return saida


def segundos(caminho):
    with wave.open(str(caminho)) as w:
        return w.getnframes() / w.getframerate()


def main():
    falas = [l.split('|', 2) for p in sorted((RAIZ / 'Textos' / 'dublagem').glob('*.txt'))
             for l in p.read_text(encoding='utf-8').splitlines() if l]
    limite = duracoes()
    ritmo = {n: 1.0 for n, _, _ in falas}
    pendentes = falas
    for tentativa in range(4):
        linhas = []
        for nome, quem, texto in pendentes:
            for escrito, som in SOM.items():
                texto = re.sub(rf'\b{escrito}\b', som, texto)
            linhas.append(f'{nome}|{ritmo[nome]:.3f}|{TONS[quem]}|{texto}')
        lista = PASTA / 'lista.txt'
        lista.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
        subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        str(Path(__file__).with_name('voz.ps1')), '-lista', str(lista), '-pasta', str(PASTA / 'pt')], check=True)
        longas = []
        for fala in pendentes:
            nome = fala[0]
            dur = segundos(PASTA / 'pt' / f'{nome}.wav')
            if dur > limite[nome]:
                ritmo[nome] *= dur / limite[nome] * 1.03
                longas.append(fala)
        pendentes = longas
        if not pendentes:
            break
    assert not pendentes, ('falas que não couberam', [f[0] for f in pendentes])
    for nome, _, _ in falas:
        d = segundos(PASTA / 'pt' / f'{nome}.wav')
        print(f'{nome} {d:5.1f}s de {limite[nome]:5.1f}s  ritmo {ritmo[nome]:.2f}')


if __name__ == '__main__':
    main()
