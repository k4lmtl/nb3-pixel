# O manequim de um efeito

`manequim.json` descreve o efeito em volumes lisos, um cinza por parte, sem cor nem textura, e o movimento deles. É dele que `fx.py make` tira o desenho, a cor e os quadros; `fx.py mannequin` mostra a prévia cinza, para aprovar o movimento antes. Copie o pronto mais parecido e mude; os 15 de `manequins/` são os melhores exemplos.

As medidas são blocos de uma grade de **192x108**, a partir do centro: `x` para a direita, `y` para baixo. Fique entre -90 e 90, e entre -50 e 50. Ângulos em graus: 0 direita, 90 baixo, -90 cima.

| Campo | O que é |
|---|---|
| `nome`, `titulo`, `movimento` | o movimento numa frase |
| `repete` | `true` fecha a volta; `false` toca uma vez |
| `cheio` | o quadro (0 a 7) com todas as partes à mostra e o maior tamanho: é dele que sai o desenho |
| `quadros_4` | no que toca uma vez, os quatro quadros que contam a história, com o `cheio` entre eles |
| `partes` | de trás para a frente: `nome`, `tom` (0 quase preto a 5 quase branco) e `formas` |
| `cores`, `duracao`, `brilho` | a rampa do efeito (`{"principal": "gelo"}`), o tempo inteiro em ms e a luz em volta (`raio`, fração do meio tamanho, e `forca`; 0 desliga) |

Numa parte de efeito que repete, `"corpo": true` diz que ela é encostada nas outras com `corpo` e se deforma junto: cauda de fora, cauda de dentro e cabeça de um cometa, ou as camadas de uma chama. O desenho inteiro ondula num movimento só, com os fios inteiros; as `bola` ficam firmes e só a luz delas pulsa. Sem isso, cada parte anda sozinha e os fios quebram na divisa.

Numa parte de `pedacos` de efeito que toca uma vez, `"claras": true` mantém cada pedacinho solto num tom claro da rampa enquanto voa; um pixel escuro sozinho some num fundo escuro. Só no fim ele escurece e apaga. Numa parte de estrelinhas, o mesmo campo faz o brilho encolher até sumir em vez de escurecer.

**Poses.** Qualquer número ou lista pode ser uma tabela `{"0": 8, "2": 30, "7": 4}`: quadro e valor, em linha reta entre um e outro. No que repete, o 8 volta ao 0 sozinho; escreva `"8"` só para o que anda uma volta inteira, como `"fase": {"0": 0, "8": 1}` ou um ângulo que gira. `de` e `ate` dizem em que quadros a forma existe.

| Forma | Para | Campos |
|---|---|---|
| `bola` | núcleo, bolha, nuvem, poça | `c`, `r` (número ou `[rx, ry]`), `ang`, `lobos` e `onda` (borda de nuvem) |
| `gota` | chama, cauda, vapor, cristal | `c` (a base), `r`, `comp`, `dir`, `curva`, `balanco` com `fase` (ondula), `perfil`: `chama`, `cauda`, `cristal`, `folha`, `prisma` (lados retos e ponta de cristal; `ombro` diz onde a ponta começa) |
| `arco` | golpe, anel, onda, braço de portal | `c`, `r`, `esp`, `a0`, `a1`, `ponta` (afina as pontas), `entra` (0 a 1, puxa para o centro), `dentro` (`true`: a beira de fora é a curva exata e só a de dentro engrossa; para golpe de lâmina) |
| `estrela` | clarão, brilho | `c`, `r0`, `r1`, `n`, `ang`, `fina` |
| `raio` | raio, rachadura | `pts`, `largo` (`[começo, fim]`), `mostra` (`[de, até]`, o trecho que se vê) |
| `poligono` | cruz, símbolo | `pts`, `c`, `escala`, `ang` |
| `pedacos` | faíscas, lascas | `n`, `modo`: `fora`, `dentro`, `sobe`, `cai`, `rastro`, `orbita`; `r` (`[perto, longe]`), `tam`, `dir`, `abre`, `peso`, `semente` |

`volta: {"n": 9, "r": {...}, "solto": 0.3}` repete a forma em volta de `c`; numa `estrela`, `"pisca": 0.5` faz as cópias piscarem depois do quadro cheio, umas e depois as vizinhas. `so: "cima"` ou `"baixo"` corta a forma no centro: um disco passa atrás do núcleo numa parte e na frente dele em outra.

## Quadro a quadro: `traco`

`"quadro_a_quadro": true`, no manequim, faz o `make` desenhar cada quadro de novo, em vez de mover um desenho só. A bolha fica redonda em qualquer tamanho, o risco afina, a nuvem se abre. Cada forma diz o seu em `"fios": {"traco": ...}`:

| `traco` | Forma | O que desenha |
|---|---|---|
| `bolha` | `bola` | miolo escuro, aro claro e brilho. `estoura: {"em": hora, "c": [x, y], "r": raio, "poca": y}`: quando ela some, um anel de gotas abre ali, e uma onda na poça (`poca` só na que está nela) |
| `poca` | `bola` achatada | líquido grosso com fio de luz na frente (`manchas`, `respingos`: quantos) |
| `luz` | `bola` | núcleo quente em degraus que fervem |
| `nuvem` | `bola` | topo claro e barriga escura. `esvai`, na forma ou no manequim, é uma tabela de 0 a 1: a nuvem se abre até sobrar uma casca. Diminua o `r` junto, no fim |
| `risco` | `gota` | a base é a ponta acesa, e a cauda afina e escurece |
| `anel` | `arco` | a frente clara e o rastro escuro; faça `a0` e `a1` andarem 360 na volta |
| `vortice` | `bola` | `bracos` (3) de luz girando para dentro; `torce` (0.95) |
| `aro` | `arco` inteiro | anel de energia com línguas que correm em volta |
| `vazio` | `bola` | miolo chapado, no tom da parte |

Os pedacinhos (`pedacos`) não precisam de `traco`. No que repete, o que nasce e some precisa de `r` 0 no meio: escreva a hora do salto com dois números colados (`"5.99": 8, "6": 0`), senão a forma atravessa a tela de volta. Copie de `manequins/veneno.json`.

## O traço: `fios`

Sem `quadro_a_quadro`, o desenho é um só, no quadro `cheio`, e o código o move. Os prontos, sem mudança no manequim, saem direto dos quadros de `quadros/`. Com a pose mudada, partem do desenho em `desenhos/`; ele vale enquanto as formas do quadro cheio e `fios` forem iguais às do pronto. Mudou, o `make` refaz tudo em fios que seguem cada forma: ao longo da gota e do raio, em volta do arco e da bola, para fora na estrela. Depois acerta a luz (`tools/retoque.py`: branco só no miolo do raio, quina acesa no cristal, fio branco na lâmina). Sem `fios` já funciona; estes campos afinam, no manequim inteiro ou dentro de uma forma (`"fios": {...}`):

| Campo | O que muda |
|---|---|
| `grade` | a grade do desenho: `[112, 63]` ou, para fios de um pixel, `[192, 108]` (só no manequim) |
| `fio`, `longo` | grossura e comprimento dos fios, em pixels (2.0 e 13) |
| `rasga` | 0 a 1: quanto a borda e as pontas se partem (0.6) |
| `furos` | 0 a 1: buracos no corpo, para cauda e fumaça; fica 0 no que não pode ter vão |
| `contraste`, `luz` | o salto entre fios vizinhos (1.15) e o quanto a base é mais clara que a ponta (0.7) |
| `tom` | outro cinza só no desenho, numa forma |
| `radial` | numa bola, fios do meio para fora; sem ele, em volta. Para o que estoura |
| `soltas`, `retalhos`, `vento` | quantas lascas se soltam (14), se há pedaços maiores, e para que lado (graus); no manequim |
| `facetas` | `true`: a `gota` vira cristal, com três faces chapadas, quinas retas e ponta cortada, em vez de fios. Para gelo e pedra. Num `poligono`, um símbolo chapado e inteiro, com a beira de baixo mais escura, que na animação anda e cresce em pixels exatos, sem deformar. Numa `bola`, uma nuvem de topo claro e barriga escura; `"bolha"` faz uma bolha com aro e brilho, e `"luz"` um clarão em degraus. Sem ela, os fios em volta da bola viram caracol |
| `partida` | 0 a 8: o desenho já sai com a cauda partida, na hora dada do movimento `desfaz` (5 ou 6) |
| `tipo: "orbita"` | o buraco negro: um disco inclinado com campo próprio (`nucleo`, `dentro`, `fora`, `inclina`, `achata`) |
| `tipo: "estouro"` | a explosão no auge: massas desiguais jogadas para fora, já se soltando (`raio`, `massas`, `pedacos`, `semente`: outra semente, outro desenho). O `make` faz clarão, abertura, o auge, e pedaços que voam sem girar até sumir |

**`"desfaz": {"anda": 16, "rasga": 0.6}`**, no manequim que repete e tem `corpo`: a cauda não ondula. Ela corre para trás `anda` pixels por volta (múltiplo de 8), parte-se em pedaços que somem, e a cabeça (as `bola` e o `arco` em volta) fica parada, com a luz correndo pelo anel. `dir` é para onde ela corre (180, para a esquerda). Uma cabeça clara fica em brasa, com o contorno aberto em trechos, e nada vai na frente dela. Use em projétil, cometa e no que se rasga no ar; fita que ondula inteira parece braço.

**`"varre": {"partes": [...]}`**, no manequim de um golpe feito de `arco` com a mesma curva: o desenho não estica. A lâmina passa e o descobre, e o que ficou para trás esfria, abre em riscos finos e some no rumo do golpe. As tabelas de `a0` (a cauda) e `a1` (a ponta) mandam no tempo.

**`"quebra": {"partes": [...], "cacos": 26, "voa": 11, "cai": 4.2, "chao": 37}`**, no manequim que toca uma vez: depois do quadro cheio, o desenho dessas partes racha em cacos pontudos, que voam, caem até o `chao` e diminuem, sem entortar. Use em gelo, pedra e vidro.

Olhe o desenho em tamanho pequeno e diga em voz alta o que ele parece, sem saber o nome do efeito: cor nenhuma conserta uma silhueta errada. Gelo de pontas curvas que saem de um centro vira planta; golpe de beira esfiapada vira pena. Luz em gotas largas e verdes sobre um disco cheio vira capim numa poça: use riscos finos, soltos do chão, e um anel partido. Raios iguais em volta de uma bola viram sol: incline e curve os riscos para o mesmo lado, com distâncias desiguais. Um círculo claro dentro de um círculo escuro vira olho, e cauda com duas pontas iguais vira peixe: deixe os lados desiguais. Uma cauda fechada de contorno contínuo vira pássaro, e um anel inteiro em volta de uma estrela vira moeda ou bússola: parta a cauda (`furos`, `partida`) e faça o anel com três a cinco `arco` curtos e desiguais. Um raio grosso com a poça redonda no chão vira fita ou redemoinho: use traço fino, `luz` baixa para ele chegar claro ao chão, galhos que saem de alturas diferentes (na mesma altura viram braços de boneco) e, no chão, outros `raio` finos em vez de uma `bola`.

## O que faz um bom manequim

- **De 3 a 6 partes**, cada uma com um cinza diferente da vizinha. O miolo quente é o mais claro.
- **Volumes grandes.** Fio, rasgo e lasca não se desenham aqui: `fios` os faz no desenho.
- **Sem vão** entre as partes no quadro `cheio`.
- **Um movimento por ideia.** O gelo brota e quebra, a poeira rola para os lados, o raio desce e se apaga de cima. Girar é só para o que gira.
- **Peso:** no que toca uma vez, cresce em um ou dois quadros e some em quatro ou cinco. O último quadro ainda tem desenho.
- Pedacinhos separados ficam numa parte só deles.

`fx.py mannequin` avisa de quadro vazio e do que encosta na borda. Buraco negro (`orbita`) e explosão (`estouro`) têm desenho e movimento próprios.
