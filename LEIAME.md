# World Neverland: Olerud Oukoku Monogatari (PS1, SLPS-01037) em português

Tradução de fã, em teste. O jogo é japonês; é preciso ter o seu próprio disco.

## Como montar

1. Coloque o `.bin` e o `.cue` originais em `ROM/`.
2. Rode `python Ferramentas/compilar.py` (precisa de Python com Pillow e numpy, no Windows).
3. O disco traduzido sai em `Edicoes/WorldNeverland-PTBR.cue`.

## O que está traduzido

- Os 2.035 textos do programa do jogo: falas, cerimônias, menus, itens, atributos, lutas e história. Fonte com acentos, largura variável e quebra de linha por palavra.
- Os nomes dos personagens em letras latinas (1.440 da tabela e os dos moradores iniciais) e o teclado de "Digite o nome" em ABC. O limite do jogo continua sendo de 6 letras, por isso alguns nomes aparecem abreviados.
- As 108 páginas do Guia do reino, inclusive o texto das capturas de tela, o mapa e as duas agendas do ano.
- O poema que rola na abertura (`Textos/abertura.txt`).
- Balões de fala e as palavras dos recordes e rankings (abreviadas para caber).
- Botões do menu inicial (Novo, Seguir, Migrar, Duelo) e os rótulos desenhados das telas de atributos, lutas, família e Guia.
- Dublagem em português das histórias curtas (35 falas), com as vozes do Windows: textos em `Textos/dublagem`, depois `python Ferramentas/vozes.py` e `compilar.py`. As histórias longas continuam em japonês.

## Ainda em japonês

- Créditos (de propósito).
- Detalhes miúdos em algumas capturas de tela dentro do Guia, como plaquinhas de nome.

## Testado em emulador

Abertura, criação do personagem com o teclado ABC, cerimônia de Ano Novo, menus, conversas, lutas, agenda, mapa e cerca de 15 dias de jogo sem travar. A maior parte das páginas do Guia e as palavras dos rankings foram conferidas só na prévia gerada.

**Ainda não testado:** gravar e carregar no Memory Card, casamento, filhos, eleição e partidas longas. Gravações feitas na versão japonesa guardam os nomes antigos e vão mostrá-los trocados: comece um jogo novo.

## Para quem for mexer

Traduções em `Textos/*.txt` no formato `ENDERECO|texto`; um `_` no fim da linha vale um espaço.
As telas desenhadas ficam em `Textos/imagens/*.txt` (formato no topo de `Ferramentas/imagens.py`).
Os nomes ficam em `Textos/nomes/nomes.txt` (mesma ordem da tabela do jogo).
