# O manequim de um efeito

`manequim.json` descreve o efeito em volumes lisos, um cinza por parte, sem cor, fio nem textura. Ele serve para aprovar o movimento, dá a guia do site (o quadro `cheio`, em fios rasgados no visual `energia`) e, na volta, separa e move a pintura. Copie o pronto mais parecido e mude; os 15 de `manequins/` são os melhores exemplos.

As medidas são blocos da grade do site, **192x108**, a partir do centro: `x` para a direita, `y` para baixo. Fique entre -90 e 90, e entre -50 e 50. Ângulos em graus: 0 direita, 90 baixo, -90 cima.

| Campo | O que é |
|---|---|
| `nome`, `titulo`, `movimento` | o movimento numa frase; ele vira a regra do efeito |
| `repete` | `true` fecha a volta; `false` toca uma vez |
| `cheio` | o quadro (0 a 7) com todas as partes à mostra e o maior tamanho: é o que o site pinta |
| `quadros_4` | no que toca uma vez, os quatro quadros que contam a história, com o `cheio` entre eles |
| `partes` | de trás para a frente: `nome`, `nome_en`, `tom` (0 quase preto a 5 quase branco) e `formas` |
| `pintura` | opcional, já para o `paint`: `en`, `cores` (a rampa do efeito, nos dois visuais), `duracao`, o `en` de cada parte e `energia` (o que muda em `en` e `partes` nesse visual) |

Numa parte de efeito que repete, `"corpo": true` diz que ela é encostada nas outras com `corpo` e se deforma junto: cauda de fora, cauda de dentro e cabeça de um cometa, ou as camadas de uma chama. A pintura inteira ondula num movimento só, com os fios inteiros; as `bola` ficam firmes e só a luz delas pulsa. Sem isso, cada parte anda sozinha e os fios quebram na divisa.

**Poses.** Qualquer número ou lista pode ser uma tabela `{"0": 8, "2": 30, "7": 4}`: quadro e valor, em linha reta entre um e outro. No que repete, o 8 volta ao 0 sozinho; escreva `"8"` só para o que anda uma volta inteira, como `"fase": {"0": 0, "8": 1}` ou um ângulo que gira. `de` e `ate` dizem em que quadros a forma existe.

| Forma | Para | Campos |
|---|---|---|
| `bola` | núcleo, bolha, nuvem, poça | `c`, `r` (número ou `[rx, ry]`), `ang`, `lobos` e `onda` (borda de nuvem) |
| `gota` | chama, cauda, vapor, cristal | `c` (a base), `r`, `comp`, `dir`, `curva`, `balanco` com `fase` (ondula), `perfil`: `chama`, `cauda`, `cristal`, `folha` |
| `arco` | golpe, anel, onda, braço de portal | `c`, `r`, `esp`, `a0`, `a1`, `ponta` (afina as pontas), `entra` (0 a 1, puxa para o centro) |
| `estrela` | clarão, brilho | `c`, `r0`, `r1`, `n`, `ang`, `fina` |
| `raio` | raio, rachadura | `pts`, `largo` (`[começo, fim]`), `mostra` (`[de, até]`, o trecho que se vê) |
| `poligono` | cruz, símbolo | `pts`, `c`, `escala`, `ang` |
| `pedacos` | faíscas, lascas | `n`, `modo`: `fora`, `dentro`, `sobe`, `cai`, `rastro`, `orbita`; `r` (`[perto, longe]`), `tam`, `dir`, `abre`, `peso`, `semente` |

`volta: {"n": 9, "r": {...}, "solto": 0.3}` repete a forma em volta de `c`. `so: "cima"` ou `"baixo"` corta a forma no centro: um disco passa atrás do núcleo numa parte e na frente dele em outra.

## A guia rasgada: `fios`

`fx.py prompt` refaz o quadro `cheio` em fios que seguem cada forma: ao longo da gota e do raio, em volta do arco e da bola, para fora na estrela. Sem `fios` já funciona; estes campos afinam, no manequim inteiro ou dentro de uma forma (`"fios": {...}`):

| Campo | O que muda |
|---|---|
| `grade` | a grade da imagem: `[112, 63]` ou, para fios de um pixel, `[192, 108]` (só no manequim) |
| `fio`, `longo` | grossura e comprimento dos fios, em pixels (2.0 e 13) |
| `rasga` | 0 a 1: quanto a borda e as pontas se partem (0.6) |
| `furos` | 0 a 1: buracos no corpo, para cauda e fumaça; fica 0 no que não pode ter vão |
| `contraste`, `luz` | o salto entre fios vizinhos (1.15) e o quanto a base é mais clara que a ponta (0.7) |
| `tom` | outro cinza só na guia, numa forma |
| `radial` | numa bola, fios do meio para fora; sem ele, em volta. Para o que estoura |
| `soltas`, `retalhos`, `vento` | quantas lascas se soltam (14), se há pedaços maiores, e para que lado (graus); no manequim |
| `partida` | 0 a 8: a guia já sai com a cauda partida, na hora dada do movimento `desfaz` (6 é um bom valor; ainda não passou pelo site) |
| `en`, `materia`, `fluxo_en` | o texto do pedido: o que é (sem cor, que muda com `--colors`), de que são os fios (`fire`, `dust`; sem ela, `energy`) ou a frase inteira de como o ruído vira traço |
| `onde_cor` | uma ou duas frases em inglês: onde fica cada cor da rampa. Só entram quando as cores são as do manequim |
| `cor_en`, `cores`, `outras_cores`, `en_sem_cor` | para escrever à mão todas as frases de cor de uma rampa, e as de outra que o efeito também usa; e o `en` para as rampas que não têm frases |
| `tipo: "orbita"` | o buraco negro: um disco inclinado com campo próprio (`nucleo`, `dentro`, `fora`, `inclina`, `achata`) |
| `tipo: "estouro"` | a explosão no auge: massas desiguais jogadas para fora, já se soltando (`raio`, `massas`, `pedacos`, `semente`: outra semente, outro desenho). O `animate` faz clarão, abertura, a pintura, e pedaços que voam sem girar até sumir |

**`"desfaz": {"anda": 16, "rasga": 0.6}`**, no manequim que repete e tem `corpo`: no visual `energia`, a cauda não ondula. Ela corre para trás `anda` pixels por volta (múltiplo de 8), parte-se em pedaços que somem, e a cabeça (as `bola` e o `arco` em volta) fica parada, com a luz correndo pelo anel. `dir` é para onde ela corre (180, para a esquerda). Use em projétil e no que se rasga no ar; fita que ondula inteira parece braço.

Olhe a guia em tamanho pequeno. Um círculo claro dentro de um círculo escuro vira olho, e cauda com duas pontas iguais vira peixe: deixe os lados desiguais.

No site, com a guia rasgada, já foram pintados o buraco negro, o projétil e a explosão; os outros prontos só passaram por pinturas simuladas.

## O que faz um bom manequim

- **De 3 a 6 partes**, cada uma com um cinza diferente da vizinha. O miolo quente é o mais claro.
- **Volumes grandes.** Fio, rasgo e lasca não se desenham aqui: `fios` os faz na guia.
- **Sem vão** entre as partes no quadro `cheio`.
- **Um movimento por ideia.** O gelo brota e quebra, a poeira rola para os lados, o raio desce e se apaga de cima. Girar é só para o que gira.
- **Peso:** no que toca uma vez, cresce em um ou dois quadros e some em quatro ou cinco. O último quadro ainda tem desenho.
- Pedacinhos separados ficam numa parte só deles.

`fx.py mannequin` avisa de quadro vazio e do que encosta na borda. Buraco negro e explosão usam o manequim como guia, mas têm um movimento próprio na pintura (`flui` e `gomos`).
