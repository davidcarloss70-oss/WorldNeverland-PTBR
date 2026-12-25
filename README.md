# World Neverland: Olerud Oukoku Monogatari • PS1 em português brasileiro

**Versão de teste para a edição japonesa SLPS-01037.** Tradução de fã de [davidcarloss70-oss](https://github.com/davidcarloss70-oss), com tradução, programação, dublagem e testes assistidos pelo Claude.

[Baixar o patch PPF3](https://github.com/davidcarloss70-oss/WorldNeverland-PTBR/raw/refs/heads/main/Patches/WorldNeverland-PTBR.ppf)

![Abertura](Testes/abertura.png) ![Menu inicial](Testes/menu.png)

![Guia do reino](Testes/guia.png) ![Ficha](Testes/ficha.png)

![Lutas](Testes/lutas.png) ![Agenda](Testes/agenda.png)

## Como jogar

1. Confira o SHA-256 do seu BIN japonês original, de 180.927.600 bytes. Faça uma cópia.
2. Aplique o patch uma vez à cópia, com um aplicador compatível com PPF3. Use sempre o BIN original, mesmo que já tenha uma versão de teste anterior.
3. Copie o CUE e ajuste o nome do BIN na primeira linha. Preserve a faixa MODE2/2352.
4. Abra o CUE no emulador e comece um jogo novo, sem carregar estado salvo.

| Imagem | SHA-256 |
|---|---|
| Original | `806f057e76a0313361dac4010805a947a1b5988d8e1e3bee429bc8160042c5cf` |
| Traduzida | `f1b4feb77d9c3dc90be7a96fd0a8188f2c100c792c1003e219aab947b46a3fed` |

O repositório não inclui o jogo: é preciso ter o seu próprio disco.

## O que está traduzido

- Os 2.035 textos do programa do jogo: falas, cerimônias, menus, itens, atributos, lutas e história. Fonte com acentos, largura variável e quebra de linha por palavra.
- Os nomes dos personagens em letras latinas (1.440 da tabela e os dos moradores iniciais) e o teclado de "Digite o nome" em ABC. O limite do jogo continua sendo de 6 letras, por isso alguns nomes aparecem abreviados.
- As 108 páginas do Guia do reino, inclusive o texto das capturas de tela, o mapa e as duas agendas do ano.
- O poema que rola na abertura (`Textos/abertura.txt`).
- Balões de fala e as palavras dos recordes e rankings (abreviadas para caber).
- Botões do menu inicial (Novo, Seguir, Migrar, Duelo) e os rótulos desenhados das telas de atributos, lutas, família e Guia.
- Dublagem em português das 67 gravações faladas (poema da abertura, histórias curtas e histórias longas), com as vozes do Windows e sem o japonês por baixo: textos em `Textos/dublagem`, geradas por `Ferramentas/vozes.py`.

## Ainda em japonês

- Créditos (de propósito).
- Detalhes miúdos em algumas capturas de tela dentro do Guia, como plaquinhas de nome.

## Testado em emulador

Abertura, criação do personagem com o teclado ABC, cerimônia de Ano Novo, menus, conversas, lutas, agenda, mapa e cerca de 15 dias de jogo sem travar. A maior parte das páginas do Guia e as palavras dos rankings foram conferidas só na prévia gerada.

**Ainda não testado:** gravar e carregar no Memory Card, casamento, filhos, eleição e partidas longas. Gravações feitas na versão japonesa guardam os nomes antigos e vão mostrá-los trocados: comece um jogo novo.

## Montar a partir do código

Precisa de Windows, Python com Pillow e numpy e da voz "Microsoft Daniel" (pt-BR).

1. Coloque o `.bin` e o `.cue` originais em `ROM/`.
2. Rode `python Ferramentas/vozes.py` (gera as vozes da dublagem; sem isso o disco sai com o áudio japonês).
3. Rode `python Ferramentas/compilar.py`. O disco sai em `Edicoes/`.
4. Para gerar o patch, rode `python Ferramentas/patch.py`.

## Para quem for mexer

Traduções em `Textos/*.txt` no formato `ENDERECO|texto`; um `_` no fim da linha vale um espaço.
As telas desenhadas ficam em `Textos/imagens/*.txt` (formato no topo de `Ferramentas/imagens.py`).
Os nomes ficam em `Textos/nomes/nomes.txt` (mesma ordem da tabela do jogo).
