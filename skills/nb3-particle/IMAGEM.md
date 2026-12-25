# Animar uma imagem que a pessoa já tem

Para quando o usuário traz um efeito desenhado (um PNG dele, de um pacote ou de outro programa) e quer vê-lo se mexer. A forma e as cores ficam as da imagem (`--colors N` limita a N cores, só se o usuário pedir); o código faz o movimento. Para um efeito do zero, o caminho é `fx.py make`.

1. `fx.py check --effect pixel_efeitos/<nome> --image <arquivo> --from <receita>` copia a imagem para `raw/`, mede o pixel do desenho, tira o fundo e separa em partes. Serve PNG transparente, no tamanho do jogo ou ampliado, e imagem com fundo de **uma cor só**. Se o `check` achar um erro na imagem (`ERRO ACHADO`, ou o que vem depois de `mas olhe`), diga ao usuário o que é e pergunte antes de mexer: ela é dele. Receitas: `chama` (o que corre e se rasga: fogo, cauda, vapor), `buraco_negro` (o que gira em volta de um núcleo escuro), `estouro` (energia que abre e some), `explosao` (fogo e fumaça em bolotas).
2. **Abra `partes/partes.png` e `partes/mapa.png` sempre.** Cada célula tem de mostrar a parte inteira e só ela. O que veio colado, separe com `onde` e rode `fx.py parts` até ficar certo; isso é montagem, sem pergunta.
3. `fx.py animate --effect <pasta> [--frames 4|8|12|16]`. Abra `out/quadros.png` ao lado de `partes/limpa.png`: nada pula, e o que devia ficar parado ficou.

`--size` leva o desenho ao tamanho do jogo; `--pixel` diz o tamanho do pixel na imagem, quando a medida sai errada; `--fill` fecha vãos vazios em volta do núcleo, e muda o desenho dele, então só com o sim; `--keep` mantém o seu `onde`. `exemplos/imagem_buraco_negro/` e `exemplos/imagem_explosao/` mostram dois prontos.

**O limite:** nada nasce que não esteja na imagem. Um efeito que troca de forma no meio (bolha que estoura, raio que desce) pede o `make`, ou uma segunda imagem.

## `efeito.json`

| Campo | O que diz |
|---|---|
| `repete` | `true`: a imagem é o efeito como ele é, e os fios andam por dentro dela. `false`: a imagem é o **auge**, o instante maior; o código faz o clarão, o crescer e o sumir |
| `quadros`, `duracao` | 4, 8, 12 ou 16, e o tempo inteiro em ms |
| `brilho` | `raio` (fração do meio tamanho) e `forca` |
| `clarao`, `fumaca` | no auge: `false` tira o quadro branco; `fumaca` é a rampa em que o quente acaba (`"fumaca"`, `"poeira"`), ou fica de fora |
| `centro` | `[x, y]` em `limpa.png`, se o coração do efeito não foi achado |
| `partes` | de trás para a frente: `nome`, `papel`, `onde` e o movimento |

De 2 a 6 partes: só separe o que se mexe de outro jeito. `papel` ajuda o `check` a achá-las: `nucleo` (bola escura), `aro` (a luz colada nela), `arco` (por cima), `anel` (por baixo), `disco` (o que gira em volta), `corpo` (o resto) e `soltas` (pedacinhos).

**`move`, no que repete:**

- `gira`: os fios correm numa elipse (`elipse: [cx, cy, rx, ry, graus]`). `vezes`: em quantos pedaços iguais a volta se divide (3 calmo, 2 rápido e mais fiel à imagem, 5 para um arco fino). `sentido: -1` inverte. `frente_de: "núcleo"` passa por trás e pela frente dele.
- `flui`: a imagem fica intacta e a luz corre pelos fios dela. É o que guarda melhor uma imagem rica em fios finos, e serve a qualquer curva fechada. Um anel redondo pede `circulos: [cx, cy, r de dentro, r de fora]`. Outra forma pede `trilhos` (veja abaixo). `sentido: 1` anda, na tela, do alto para a esquerda e volta por baixo para a direita; `-1`, ao contrário. `forca` (1; 1.5 aparece mais, acima de 2 os fios se quebram), `riscos: [fora, dentro]` (9 e 5: menos riscos, volta mais rápida), `fios` (16; 2 a 4 num anel fino).
- `corre`: a matéria corre numa direção e a ponta se rasga: chama, cauda, vapor. `direcao` em graus (-90 sobe, 180 esquerda), `ondula` (0.05), `vezes`.
- `ondula`: balança sem correr: fita, tentáculo, raiz.
- `pulsa`: clareia e escurece no lugar. `parado`: fica.
- `orbita` (cada pedacinho anda um trecho em volta de `elipse`; `sentido: -1` acompanha o `flui` de `sentido: 1`; `atras: true` passa por trás de tudo; `esconde: [cx, cy, rx, ry]` some ali dentro), `sobe` (`altura`, `direcao`), `pisca`: para as soltas.

**`trilhos`: disco e arco numa parte só.** Na receita `buraco_negro` o `check` acha os trilhos sozinho, com vão ou com tudo encostado: mede onde o aro acaba e onde o núcleo reaparece embaixo da frente do disco. Confira em `partes.png`; só escreva à mão se a divisa saiu errada ou se o efeito é outro. Quando o arco de trás nasce do disco numa curva contínua, não corte: qualquer corte aparece ao girar. Faça dos dois uma parte `disco` com `flui`. Em `partes/limpa.png` ampliada, siga a borda de dentro e a de fora da matéria e escreva de 24 a 32 degraus `[x dentro, y dentro, x fora, y fora]`, do alto do arco para a esquerda, por baixo e de volta ao alto. Ponha mais degraus onde a curva aperta, nas pontas do disco. A borda e os fios se acertam sozinhos a uns 2 pixels. No `onde` dessa parte, `poligono` com folga por fora e `fora_poligono` com a curva de dentro. Mesmo sentido na frente, no arco e nas soltas: na frente a luz vai para um lado, no arco volta pelo outro.

**`fim`, no auge:**

- `gomos`: fogo e fumaça desenhados em bolotas, como na receita `explosao`. Cada gomo anda inteiro para fora, sem girar nem esticar (o pixel fica do mesmo tamanho), esfria pelas cores da própria imagem, vira a fumaça que ela tem na borda e some roído por dentro. Antes do pico os gomos estão juntos e mais quentes, e as pontas do clarão saem para onde as fagulhas vão. `tamanho` (0.26: gomos maiores ou menores), `alcance` (0.30: quanto andam), `abre` (0.62: o buraco do meio), `sobe` (0.10), `esfria` (1). Precisa de gomos redondos com sulcos escuros entre eles: é por eles que a divisa passa.
- `abre`: matéria mole sem gomos (energia, magia, névoa). Estica para fora, esvazia do meio e se rasga em línguas. `alcance` (0.38), `torce` (0.35; 0 reto, 0.8 redemoinho), `sobe`, `vaza` (0 não abre o vão), `grao` (maior, línguas maiores).
- `voa`: matéria dura (gelo, pedra, cacos). Racha em `pedacos`, que voam (`alcance`), caem (`peso`) e encolhem. Em matéria mole parece um casco rachado: use `abre`.
- `some`: só encolhe. `demora` (0 a 1) segura uma parte antes de começar.

## `onde`: que pixels são de cada parte

O `check` propõe e mostra em `partes/partes.png`. O que veio colado, separe você, lendo as coordenadas em `partes/mapa.png` (a régua vai de 10 em 10; os números grandes são os pedaços). Todas as condições valem juntas, e cada pixel fica com a primeira parte que o pega: `vez` menor escolhe antes.

| Condição | Pega |
|---|---|
| `pedacos: [2, 3]` | pedaços numerados no mapa |
| `soltas: true` | os pedacinhos |
| `elipse: [cx, cy, rx, ry, graus]`, `fora: [...]` | dentro, ou fora, da elipse |
| `poligono: [[x, y], ...]`, `fora_poligono: [...]` | dentro, ou fora, do polígono |
| `acima`, `abaixo`, `esquerda`, `direita` | um lado de uma linha |
| `luz: [0, 42]` | por claridade, 0 a 255 |
| `matiz: [20, 60]` | por cor, em graus |
| `ligado: [x, y]` | só o que está ligado a esse ponto |
| `resto: true` | o que sobrou |

`circulo: [cx, cy, r]` no núcleo completa o pedaço que o disco esconde.

## Quando a animação não convence

Antes de mostrar, mexa à vontade. Depois que o usuário viu, avise o que está errado e pergunte antes de mexer ("Achou um erro", no SKILL.md).

| O que se vê | O que mexer |
|---|---|
| Os fios piscam em vez de andar | `vezes` maior, ou 12 quadros |
| Quase não mexe | `vezes` menor, `forca: 1.4` |
| Perdeu os traços da imagem | `fio` menor (0.02) ou `forca` maior |
| A borda some e volta | `rasgo: 0.4` |
| O disco não acompanha a imagem | corrija `elipse`: centro, raios e inclinação lidos no mapa |
| A explosão some cedo ou tarde | `vaza` e `alcance`; ou `duracao` |
| Um pedaço ficou parado no ar | está em `SEM PARTE` ou na parte errada: veja `partes.png` |
