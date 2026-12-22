# A pintura única: pedir, separar e animar

O site do Gemini desenha bem uma imagem e mal uma sequência: num teste real de 8 quadros, 5 saíram quase iguais e os outros mudaram de forma. Por isso ele pinta **uma imagem só**, e o código faz o movimento com as cores e os traços dela.

## Repete ou toca uma vez

| | Repete (`"repete": true`) | Toca uma vez (`"repete": false`) |
|---|---|---|
| Exemplos | buraco negro, portal, fogo, aura, projétil voando | explosão, impacto, estouro de gelo, golpe |
| O que se pinta | o efeito como ele é | o **pico**: o instante maior e mais claro |
| O que o código faz | os fios andam por dentro da pintura; a cor de cada lugar fica | clarão, crescer, a pintura, e depois ela abre, esfria e some |
| Limite | nada nasce que não esteja na pintura | o caminho até o pico é só a pintura menor; um raio que desce ou uma onda que troca de forma pede outra pintura ou os efeitos por código |

## O visual e as cores

`fx.py paint --look energia|pintado --colors <rampa>[,<rampa>]`. O que muda de um para o outro:

| | `energia` (padrão) | `pintado` |
|---|---|---|
| Grade em 16:9 | 112x63, bloco de 12 px; um cometa sai com uns 66 pixels de largura. Um manequim pode pedir outra em `fios.grade`: o buraco negro usa 192x108, porque os fios dele têm um pixel | 192x108, bloco de 7 px; o mesmo cometa sai com uns 113 |
| Traço | fitas de 1 a 4 blocos, uma cor chapada em cada, claro encostado em escuro, pontas rasgadas em lascas | fios e dobras com volume |
| Tons | 3 ou 4 por parte, 6 por família de cor | 6 ou mais por parte |
| Entre os fios | um tom escuro e colorido, nunca o fundo nem preto | tons médios da mesma cor |
| Vai para o site | a guia rasgada, sozinha | o manequim liso |

**A cor é a do efeito.** Cada pronto tem a sua rampa, do escuro ao claro; uma rampa pode trocar de cor no meio, a sombra de uma e a luz de outra:

| Efeito | Rampa | Cores |
|---|---|---|
| fogo, cometa, explosão | `brasa`, `cometa`, `explosao` | vinho, vermelho, laranja, amarelo, branco quente |
| impacto, coleta | `impacto`, `ouro` | bronze, amarelo e branco; âmbar e dourado |
| raio | `raio` | azul por fora, amarelo e branco por dentro |
| gelo, corte | `gelo`, `aco` | azul-escuro a branco; azul-acinzentado e branco |
| cura, veneno | `cura`, `toxico` | verde com realce dourado; verde-limão com sombra roxa |
| poeira | `poeira` | marrom, areia e creme |
| portal, carregar | `portal`, `eletrico` | violeta e ciano; azul elétrico |
| projétil, buraco negro | `neon`; `neon` e `eletrico` | roxo e magenta; com azul do outro lado |

`neon` serve a qualquer um, quando o usuário pede. O fundo do pedido é a cor de chave mais longe da rampa, e muda com ela. `BRILHO`, em `tools/cores.py`, diz a cor da luz em volta quando a média da rampa não serve (o raio brilha em azul, a explosão em laranja). **A cor vem pintada do site**: o prompt leva as seis cores em hex e diz onde cada uma fica, nos dois visuais. Para outras cores, `fx.py prompt --colors <rampa>`. O `fx.py recolor` é um extra para o que já foi pintado: a forma é a mesma, e voltar à rampa antiga devolve a pintura igual.

**A guia rasgada** (`tools/fios.py`) segura lugar, tamanho, pixel e borda; o texto cuida de cor, contraste e energia. Num teste real, só com texto o pixel veio com 21 px em vez de 12, e a descrição de cada forma saiu ao pé da letra, como desenho animado. Com a guia do buraco negro, o pixel veio com 7,0 px e a pintura cobriu 96% dela. O site copia a forma da guia: num projétil de fitas lisas e compridas, elas voltaram lisas e compridas. Por isso não descreva formas no pedido: mude a guia (`furos`, `longo`, `partida`). As frases de cor saem da rampa; `fios.onde_cor` do manequim diz onde cada uma fica.

No `energia`, o `check` leva a pintura às cores exatas das rampas, e nenhum quadro tem cor fora delas. No projétil, o `desfaz` do manequim parte a cauda em pedaços que voam para trás. Nos outros que repetem com partes de `corpo` (cometa, fogo), o `animate` ainda parte as pontas da cauda, solta lascas que voam para trás e somem, faz a luz descer pelos fios, o clarão pulsar e o risco aceso dentro do núcleo piscar. Por isso uma pintura com poucas lascas não precisa ser gerada de novo. Se vier com outras cores (o `check` avisa), só a onda e a luz funcionam.

O `check` mede o contraste entre pixels vizinhos: um traço de energia fica acima de 0.07; uma pintura com volume, perto de 0.04. As rampas estão em `fx.py effects`. `segunda` pinta o que está mais longe do ponto mais claro. Se o jogo tem outra referência de estilo, meça com `analyze` e escreva o que ela ensina em `regras_en`: tamanho em pixels, número de tons, contraste e tipo de borda, nunca o desenho dela.

## `efeito.json`

Parta de uma receita (`fx.py paint --from buraco_negro` para o que repete, `--from explosao` para o pico) e reescreva para o efeito pedido.

| Campo | O que diz |
|---|---|
| `en` | o efeito numa expressão, em inglês: "a poison cloud" |
| `cor_en` | as cores em inglês, do escuro ao claro, e onde cada uma fica |
| `cores` | rampas prontas ou listas hex com as mesmas cores: servem para escolher o fundo que não some com o efeito |
| `regras`, `regras_en` | o que a referência ensinou, em frases que se conferem na imagem |
| `formato`, `grade`, `ocupa` | `16:9`, `4:3` ou `1:1`; a grade de pixels da imagem; e o tamanho do efeito nela. O `paint` já põe a do visual: em 16:9, `[112,63]` no `energia` e `[192,108]` no `pintado` |
| `quadros`, `duracao` | 4, 8, 12 ou 16, e o tempo inteiro em ms |
| `visual` | `energia` ou `pintado`; sem ele vale `pintado` |
| `fundo` | só para forçar `magenta`, `verde`, `ciano` ou `azul` |
| `brilho` | `raio` (fração do meio tamanho) e `forca` |
| `clarao`, `fumaca` | no pico: `false` tira o quadro branco; `fumaca` é a rampa em que o quente acaba (`"fumaca"`, `"poeira"`), ou fica de fora quando não há fumaça |
| `centro` | `[x, y]` em `limpa.png`, se o coração do efeito não foi achado |
| `partes` | de trás para a frente |

## As partes

Cada uma tem `nome`, `nome_en`, `en` (como o site a pinta), `papel` e o movimento. De 2 a 6 partes: só separe o que se mexe de outro jeito. **Nunca peça vão vazio entre as partes:** elas se tocam, se sobrepõem e correm uma para a outra, e o efeito sai inteiro. O que as separa é a cor, a claridade e o rumo dos fios; descreva isso em `en` e diga onde uma começa ("starts right at the rim"). O pedido já proíbe fundo aparecendo no meio.

`papel` ajuda a achá-la: `nucleo` (bola escura), `aro` (a luz colada nela), `arco` (por cima), `anel` (por baixo), `disco` (o que gira em volta), `soltas` (pedacinhos). Outro efeito usa `corpo` e `soltas`.

**`move`, no que repete:**

- `gira`: os fios correm numa elipse (`elipse: [cx, cy, rx, ry, graus]`). `vezes`: em quantos pedaços iguais a volta se divide (3 calmo, 2 rápido e mais fiel à pintura, 5 para um arco fino). `sentido: -1` inverte. `frente_de: "núcleo"` passa por trás e pela frente dele.
- `flui`: a pintura fica intacta e a luz corre pelos fios dela. É o que guarda melhor uma pintura rica em fios finos, e serve a qualquer curva fechada. Um anel redondo pede `circulos: [cx, cy, r de dentro, r de fora]`. Outra forma pede `trilhos` (veja abaixo). `sentido: 1` anda, na tela, do alto para a esquerda e volta por baixo para a direita; `-1`, ao contrário. `forca` (1; 1.5 aparece mais, acima de 2 os fios se quebram), `riscos: [fora, dentro]` (9 e 5: menos riscos, volta mais rápida), `fios` (16; 2 a 4 num anel fino).
- `corre`: a matéria corre numa direção e a ponta se rasga: chama, cauda, vapor. `direcao` em graus (-90 sobe, 180 esquerda), `ondula` (0.05), `vezes`.
- `ondula`: balança sem correr: fita, tentáculo, raiz.
- `pulsa`: clareia e escurece no lugar. `parado`: fica.
- `orbita` (cada pedacinho anda um trecho em volta de `elipse`; `sentido: -1` acompanha o `flui` de `sentido: 1`; `atras: true` passa por trás de tudo; `esconde: [cx, cy, rx, ry]` some ali dentro), `sobe` (`altura`, `direcao`), `pisca`: para as soltas.

**`trilhos`: disco e arco numa parte só.** Na receita `buraco_negro` o `check` acha os trilhos sozinho, com vão ou com tudo encostado: mede onde o aro acaba e onde o núcleo reaparece embaixo da frente do disco. Confira em `partes.png`; só escreva à mão se a divisa saiu errada ou se o efeito é outro. Quando o arco de trás nasce do disco numa curva contínua, não corte: qualquer corte aparece ao girar. Faça dos dois uma parte `disco` com `flui`. Em `partes/limpa.png` ampliada, siga a borda de dentro e a de fora da matéria e escreva de 24 a 32 degraus `[x dentro, y dentro, x fora, y fora]`, do alto do arco para a esquerda, por baixo e de volta ao alto. Ponha mais degraus onde a curva aperta, nas pontas do disco. A borda e os fios se acertam sozinhos a uns 2 pixels. No `onde` dessa parte, `poligono` com folga por fora e `fora_poligono` com a curva de dentro. Mesmo sentido na frente, no arco e nas soltas: na frente a luz vai para um lado, no arco volta pelo outro.

**`fim`, no pico:**

- `gomos`: fogo e fumaça pintados em bolotas, como na receita `explosao`. Cada gomo anda inteiro para fora, sem girar nem esticar (o pixel fica do mesmo tamanho), esfria pelas cores da própria pintura, vira a fumaça que ela tem na borda e some roído por dentro. Antes do pico os gomos estão juntos e mais quentes, e as pontas do clarão saem para onde as fagulhas vão. `tamanho` (0.26: gomos maiores ou menores), `alcance` (0.30: quanto andam), `abre` (0.62: o buraco do meio), `sobe` (0.10), `esfria` (1). Peça gomos redondos com sulcos escuros entre eles: é por eles que a divisa passa.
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

## Quando a pintura não obedece

| O que veio | O que fazer |
|---|---|
| Pixel mais fino | o `check` junta de volta; `--fine` fica com o detalhe e um efeito maior |
| Sem grade, borrada | é lida na grade pedida; se sair suja, gere de novo |
| Outra cor lisa de fundo | funciona. Em fundo branco ou preto, olhe se ele comeu o desenho ou ficou preso nos vãos |
| O arco e o disco são uma curva só | uma parte, com `flui` e `trilhos` |
| Partes coladas | é o esperado: separe com `onde`, por cor (`matiz`), claridade (`luz`) ou forma. Se nem no mapa dá para ver a divisa, junte as duas numa parte só; `flui` anima bem as duas juntas |
| Veio com volume e degradê, no `energia` | `pouco contraste` no `check`: gere de novo; se repetir, reforce em `regras_en` que cada fita tem uma cor só |
| A guia voltou só colorida, sem melhorar | conversa nova; se repetir, `fios.contraste` maior ou `fios.fio` menor |
| Saiu do lugar da guia | o `check` avisa. O buraco negro passa então ao movimento mais simples, com `flui` |
| Vãos vazios em volta do núcleo | `check --fill` os fecha com fios finos nas cores da pintura, claros para fora e escuros junto do aro; onde a cor muda, cada fio muda num ponto. Olhe ampliado; se parecer remendo, ou se o vão for em outro lugar, peça de novo com o prompt de agora, que os proíbe |
| Falta uma parte | tire-a de `partes`, ou deixe sem `onde`: ela não entra |
| Vários desenhos, cortada, fundo com degradê | `GERAR DE NOVO` |

## Quando a animação não convence

| O que se vê | O que mexer |
|---|---|
| Os fios piscam em vez de andar | `vezes` maior, ou 12 quadros |
| Quase não mexe | `vezes` menor, `forca: 1.4` |
| Perdeu os traços da pintura | `fio` menor (0.02) ou `forca` maior |
| A borda some e volta | `rasgo: 0.4` |
| O disco não acompanha a pintura | corrija `elipse`: centro, raios e inclinação lidos no mapa |
| A explosão some cedo ou tarde | `vaza` e `alcance`; ou `duracao` |
| Um pedaço ficou parado no ar | está em `SEM PARTE` ou na parte errada: veja `partes.png` |
| Os fios se partem na divisa de duas partes que ondulam (`segue`) | `"corpo": true` nas duas, no `manequim.json` |
