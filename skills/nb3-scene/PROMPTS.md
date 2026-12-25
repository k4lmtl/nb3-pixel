# Ficha do conjunto e prompts

Os prompts saem prontos de `cena.py prompt`, montados em `tools/prompts.py` a partir da ficha (`ficha.json` na pasta do conjunto) e do estilo do projeto (`pixel_estilo.json`). Mudar um prompt é mudar `prompts.py`; mudar uma superfície é mudar a ficha.

## A ficha

Os textos (`what`, `palette`) ficam em inglês, que é como o modelo de imagem responde melhor. `cena.py new` cria a ficha com um chão, uma parede e um topo de exemplo.

| Campo | O que diz | Exemplo |
|---|---|---|
| `view` | a vista do jogo: `topdown4` (top-down 2D, ou um jogo 3D com câmera de cima) ou `side2` (de lado); padrão, a do estilo | `topdown4` |
| `tile` | pixels do jogo por tile (num jogo 3D, por metro); padrão, o do estilo, ou 32 | `32` |
| `luz` | `motor` (albedo chapado, o jogo faz a luz) ou `estilo` (a luz do estilo desenhada na textura) | `motor` |
| `camera_inclinada` | num jogo 3D com câmera inclinada, o ângulo em graus (o pitch); engrossa as juntas que correm de lado e faz o `montar` encolher chão e parede como na tela. 0 ou ausente num jogo 2D | `40` |
| `palette` | cores só deste conjunto, além das do estilo (opcional) | `Faded browns and dull greens.` |
| `look` | uma imagem aprovada do projeto para a Imagem 1 (só o visual), caminho relativo à pasta do conjunto (opcional) | `../../pixel_objetos/itens/out/f1_preview.png` |
| `style` | outro arquivo de estilo, ou `none` (opcional) | `../../pixel_estilo.json` |
| `superficies` | a lista de superfícies | veja abaixo |
| `palette_hex` | a paleta travada, que `cena.py palette` grava; não vai no prompt nem muda o desenho; só `cena.py extract --cores-da-paleta`, a pedido do usuário, leva as cores a ela | `["#1F1B1C", ...]` |

### Cada superfície

| Campo | O que diz | Exemplo |
|---|---|---|
| `id` | nome do arquivo: letras minúsculas, números e `-` (sem `_`) | `chao-madeira` |
| `tipo` | `chao` (repete nos dois sentidos, visto de cima), `parede` (repete de lado, vista de frente) ou `teto` (repete nos dois sentidos) | `chao` |
| `what` | o material numa frase, com cor (hex se importa), desgaste e direção das linhas | `old worn wooden floorboards running top to bottom, ...` |
| `altura` | só parede: a altura em pixels do jogo; padrão, 3 tiles | `96` |
| `faixas` | só parede: as faixas de cima para baixo, cada uma com `what` e `h`; os `h` somam a altura | `[{"what": "striped wallpaper", "h": 59}, ...]` |
| `liso` | uma cor só, sem geração (o topo quase preto de uma parede cortada, por exemplo); no lugar de `what` | `#16141A` |
| `w` | largura do tile, se não for o `tile` do conjunto (raro) | `32` |
| `variantes` | as variações e peças | veja abaixo |

### Cada variação ou peça

| Campo | O que diz | Exemplo |
|---|---|---|
| `id` | nome do arquivo (`tiles/<superfície>_<id>.png`) | `mancha` |
| `what` | o que muda, desenhado por cima do tile | `a dark water stain spreading from the center` |
| `largura` | 1 a 3 tiles; uma porta numa parede de 32 px costuma ter 2 | `2` |
| `furo` | `true` se a peça tem uma parte vazada (o vão da porta), que o site pinta de magenta e vira transparente | `true` |

Quantas variações: 3 ou 4 por superfície quebram a repetição sem custar muito; no jogo, a variação limpa (o próprio tile) deve sair mais vezes que as outras. Peças da parede comuns numa casa: porta, janela, marca de quadro tirado, papel rasgado, tomada ou interruptor.

### Medidas que ajudam

- **Parede em 3D com câmera de cima:** 3 m de altura a 32 px por metro dão 96 px; um lambri de 1 m (32 px) e um rodapé de 15 cm (5 px) deixam 59 px de papel. O topo da parede, visto de cima, é uma faixa quase preta: uma superfície `teto` com `liso`.
- **Câmera inclinada:** com pitch de −40°, o chão aparece com 0,64 da altura e a parede com 0,77. Linhas de 1 px que correm de lado no chão somem ou serrilham: peça tábuas que correm para o fundo (top to bottom) e juntas de 2 px. Listras verticais no papel sobrevivem bem.
- **Detalhe por tamanho:** um tile de 32 px leva 3 a 5 tábuas ou um motivo de papel; mais que isso vira ruído.
- **Motivos em blocos:** dê o tamanho de cada motivo e listra em blocos no `what` ("green stripes 6 blocks wide", "a diamond of four 1-block squares, 3x3 blocks in all"). Sem isso, o site desenha o motivo com pixel maior que o da grade (uns 1,5 bloco) e ele sai torto na extração, porque a ferramenta lê tudo no pixel da carta. Combine a paridade: um motivo com centro de 1 bloco (3x3, 5x5) precisa de uma listra de largura ímpar; numa listra de 10 blocos o site desenha um anel 4x4. Mesmo medido em blocos, um motivo de 1 bloco pode sair torto em alguns lugares: o `carimbo` copia o que saiu limpo por cima dos outros.

## O que cada parte do prompt faz

- **Conversa:** cada geração nova abre uma conversa, porque na mesma o site tende a repetir a imagem anterior; a correção de uma imagem vai no mesmo chat em que ela saiu.
- **ROLE OF EACH IMAGE:** na amostra, a Imagem 1 dá só o visual e a Imagem 2 é a caixa; nas variações, a Imagem 1 é o tile aprovado repetido 2x2 (para o site ver que ele repete) e a Imagem 2 traz uma cópia do tile em cada caixa; a emenda tem só a imagem do tile deslocado.
- **A caixa com tons alternados:** cada tom é uma cópia do tile, para o site ver o tamanho do tile e onde cada cópia começa; o xadrez marca um pixel do desenho. O prompt manda não desenhar caixa, tons nem xadrez.
- **ONE tile repeated, IDENTICAL:** pede cópias iguais e a textura correndo pelas juntas; mesmo quando o site não obedece, as várias cópias dão à ferramenta onde procurar um recorte que repete.
- **Fill the WHOLE box:** sem moldura nem margem; uma borda desenhada viraria uma linha a cada tile no jogo.
- **BANDS:** as faixas da parede com a altura de cada uma em blocos; linhas cinza na carta marcam onde cada faixa termina.
- **CAMERA:** chão visto exatamente de cima e parede exatamente de frente, sem perspectiva: uma textura, não a foto de um cômodo.
- **LIGHT:** com `luz: motor`, albedo chapado, sem direção de luz, sem canto escuro, cores no meio da escala; com `luz: estilo`, a luz do estilo.
- **KEEP the outer blocks** (variações): a borda fica igual à do tile, para a variação encaixar em qualquer vizinho; a ferramenta ainda devolve essa borda no extract.
- **STRICT GRID & STYLE LOCK:** a grade em blocos, nada mais fino que um bloco, linhas do material com 1 bloco ou mais (2 nas que correm de lado, com câmera inclinada), os tons de sombra do estilo, só a superfície (sem móveis nem personagens) e fundo magenta.

## Quando der errado

Esta tabela diz **como** corrigir. Antes, diga ao usuário o que está errado e pergunte se ele quer corrigir ou aceitar como está ("Achou um erro", no SKILL.md). A correção só começa com o sim dele. "Corrija" quer dizer `check --gen <geração> --corrigir`, que dá o pedido para o mesmo chat; "gere de novo" fica para quando a ficha muda (`plan --redo` e uma conversa nova).

| O que aparece | Como o `check` mostra | Por quê | O que fazer, com o sim do usuário |
|---|---|---|---|
| Um cômodo inteiro, com perspectiva, em vez da textura | `FUNDO` | O site leu "chão" ou "parede" como cena | Corrija; se repetir, tire do `what` palavras de cena (room, corridor), deixe só o material e gere de novo |
| A junta do tile aparece na prévia repetida | `EMENDA` no extract | O site não desenhou cópias iguais | `cena.py emenda --sup <superfície>`; ou `pick` de outra tentativa com junta melhor |
| Moldura ou margem dentro da caixa | `INCOMPLETO`, ou uma linha a cada tile na prévia | O site tratou a caixa como um quadro | Corrija; o pedido manda a textura encher a caixa |
| Detalhe mais fino que o pixel pedido | `GRADE (pixel fino)` com as duas medidas, e nada é gravado | O site prefere detalhe a pixel grosso | Corrija. Numa amostra, `extract --escala desenho` guarda o detalhe num tile 2x maior, se o jogo aceitar a densidade maior (em 3D, ele cobre o mesmo metro com o dobro de pixels); `--escala 1` força o tamanho da ficha, com borrão |
| Pixel do desenho maior que o pedido | `GRADE (pixel grosso)` com as duas medidas, e nada é gravado | O site desenhou numa grade própria (9 px por bloco em vez de 8, em duas amostras) | Pergunte. Se ele corrigir, `check --corrigir` (pedido ainda não testado no site); se aceitar, olhe os motivos pequenos: `carimbo` copia um limpo por cima dos tortos |
| Um motivo (losango, flor) torto ou diferente de cópia para cópia no tile, mas certo na imagem do site | (aparece na prévia) | O site desenhou o motivo com pixel maior que o da grade, uns 1,5 bloco, e a leitura na grade da carta quebra o desenho | Gere de novo com o tamanho do motivo em blocos no `what` (veja "Motivos em blocos"); se só alguns saíram tortos, `cena.py carimbo` copia um limpo por cima deles |
| Faixa da parede com altura diferente da pedida | `FAIXAS` no extract (mais de 3 px de diferença) | O site mediu no olho | Diferença de 1 ou 2 px não aparece no jogo; mais que isso, corrija |
| A caixa ou o xadrez no desenho | `CAIXA CINZA` | O site copiou a carta | Corrija; se repetir, `plan --plain` e gere de novo |
| A variação igual ao tile | `IGUAL` | O site não mexeu na caixa | Corrija; se repetir, descreva no `what` algo maior e mais visível e gere de novo |
| A borda da variação mudou | o check diz quanto a borda guardou | O site redesenhou tudo | O extract devolve a borda do tile; olhe se a emenda entre a borda e o miolo ficou boa na prévia |
| A mesma imagem de antes | `CÓPIA` | O Gemini repetiu a imagem | É o único caso de conversa nova: `plan --redo` e o `prompt` inteiro |
| Cores escuras demais num jogo com luz | (aparece no `montar` e no jogo) | O site seguiu o clima noturno da paleta | Confira `luz: motor` na ficha; acrescente em `palette` "mid-value albedo" e gere de novo |

## Ficha do fundo

A cena inteira e as camadas de parallax ([FUNDO.md](FUNDO.md)) têm uma ficha própria, com `"tipo": "fundo"`, criada por `fundo.py new`. Os prompts saem de `tools/fundo.py`. Os textos ficam em inglês.

| Campo | O que diz | Exemplo |
|---|---|---|
| `tela` | largura e altura da tela em pixels do jogo; 16:9 ou 4:3 | `[256, 144]` |
| `cena` | a cena inteira numa frase: o lugar, o clima, o que tem nela | `a dark blue-grey cave interior with stalactites, rock columns and a flat stone floor` |
| `atmosfera` | a cor para onde as camadas de longe puxam (opcional) | `cold blue-grey cave haze` |
| `chao` | a faixa de baixo onde o personagem anda: `altura` em pixels (0 sem faixa), `what`, e `pe`, a altura dos pés contada de cima (opcional; padrão, o meio da faixa) | `{"altura": 36, "what": "flat grey stone floor with a few pebbles"}` |
| `escala_boneco` | a altura do personagem em pixels do jogo; desenha o vulto na carta, para o site acertar o tamanho das coisas (0 sem vulto) | `48` |
| `repete` | `true` se o fundo repete de lado (o padrão em todas as camadas); cada camada pode dizer outro | `true` |
| `luz` | `estilo` (a luz do estilo, ou luz suave de cima) ou `motor` (albedo chapado, para um jogo 2D com luzes) | `estilo` |
| `palette`, `look`, `style` | como na ficha das superfícies | |
| `camadas` | as camadas, cada uma com `id`, `what` e `fator`; vazia, o fundo é só a cena parada | veja abaixo |
| `palette_hex` | a paleta que o extract da cena grava; as camadas usam a mesma | `["#1B1C2A", ...]` |

### Cada camada

| Campo | O que diz | Exemplo |
|---|---|---|
| `id` | nome do arquivo: letras minúsculas, números e `-` (não `cena`) | `meio` |
| `what` | o que fica nesta camada, e só nela; as outras camadas vão no prompt como o que sai | `tall rock columns and hanging stalactites in the middle distance` |
| `fator` | a velocidade em relação à câmera: 0 parada, menos de 1 atrás, 1 a do jogo, mais de 1 na frente do personagem | `0.45` |
| `jogo` | `true` na camada onde o personagem anda (padrão: a de fator 1) | `true` |
| `repete` | `false` se esta camada não repete de lado | `true` |

A camada de fator menor é a mais longe: ela enche a tela, sem transparência. Escreva os `what` sem sobreposição: uma pedra que está em duas camadas sai duas vezes.

### O que cada parte do prompt do fundo faz

- **Image 2 (a carta da cena):** a tela inteira é a cena, sem margem magenta; o xadrez marca um pixel do jogo, a faixa mais escura é o chão e o vulto dá o tamanho do personagem. O prompt manda pintar por cima de tudo.
- **DEPTH:** os planos da cena, do mais longe para o mais perto, com o que vai em cada camada. Pede menos contraste nos planos de longe e um salto de valor entre eles, para cada camada ser legível sozinha depois.
- **THE GROUND:** o meio do chão fica limpo, porque é onde o jogo acontece.
- **loops from left to right, quiet edges, NO vignette:** o que cruza a borda fica na mesma altura e na mesma cor dos dois lados, as formas grandes ficam longe das bordas e as bordas não escurecem. Isso deixa as pontas parecidas, que é o que a costura precisa para achar um corte bom; o site raramente acerta a repetição sozinho.
- **Split out ONE depth layer** (camadas): a cena aprovada entra como Imagem 1, e o site devolve só um plano, no mesmo lugar e na mesma grade; o que sai vira magenta, e o que estava escondido atrás das coisas da frente é completado. A camada mais longe vem inteira, sem magenta.
- **STRICT GRID & STYLE LOCK:** a grade da tela, sem detalhe mais fino que um pixel do jogo, sem degradê fino, sem magenta na arte e sem personagens, texto ou interface.

### Quando der errado no fundo

| O que aparece | Como o `check` mostra | O que fazer, com o sim do usuário |
|---|---|---|
| A cena vista de cima, em perspectiva ou com o horizonte torto | (aparece na prévia) | Corrija; se repetir, ponha "side view" na `cena` e gere de novo |
| Um personagem, uma placa ou texto na cena | (aparece na prévia) | Corrija, com `--oque` dizendo o que tirar; se repetir, tire da `cena` palavras que chamam gente (village, market) e gere de novo |
| O vulto cinza da carta ficou na cena | `CAIXA CINZA` | Corrija; se repetir, ponha `escala_boneco` 0 e gere de novo |
| A camada veio com a cena inteira | `CENA INTEIRA` | Corrija; se repetir, deixe o `what` da camada mais concreto (as colunas de pedra, não "o meio") |
| A camada mais longe veio com buraco magenta | `FUNDO` | Corrija |
| A junta aparece quando a camada repete | `JUNTA` no extract | Olhe `out/<camada>_repete.png`; `fundo.py costura --camada <camada>`, sem gerar, ou `fundo.py emenda --camada <camada>`, com 1 geração |
| A camada não bate com a cena (outro lugar, outro tamanho) | (aparece no `parallax_parado.png`) | Gere de novo; no parallax as camadas andam separadas, então diferença pequena de posição não aparece |
