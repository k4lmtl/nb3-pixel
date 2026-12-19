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
| `palette_hex` | a paleta travada, que `cena.py palette` grava; não vai no prompt, só no `extract` | `["#1F1B1C", ...]` |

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

- **Conversa nova:** na mesma conversa, o site devolve a imagem anterior.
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

| O que aparece | Como o `check` mostra | Por quê | O que fazer |
|---|---|---|---|
| Um cômodo inteiro, com perspectiva, em vez da textura | `FUNDO` | O site leu "chão" ou "parede" como cena | Gere de novo numa conversa nova; se repetir, tire do `what` palavras de cena (room, corridor) e deixe só o material |
| A junta do tile aparece na prévia repetida | `EMENDA` no extract | O site não desenhou cópias iguais | `cena.py emenda --sup <superfície>`; ou `pick` de outra tentativa com junta melhor |
| Moldura ou margem dentro da caixa | `INCOMPLETO`, ou uma linha a cada tile na prévia | O site tratou a caixa como um quadro | Gere de novo; o prompt já pede a textura passando da borda |
| Detalhe mais fino que o pixel pedido | `GRADE (pixel fino)`: o tile sai 2x maior | O site prefere detalhe a pixel grosso | Gere de novo, ou use o tile 2x se o jogo aceitar a densidade maior (em 3D, ele cobre o mesmo metro com o dobro de pixels) |
| Um motivo (losango, flor) torto ou diferente de cópia para cópia no tile, mas certo na imagem do site | (aparece na prévia) | O site desenhou o motivo com pixel maior que o da grade, uns 1,5 bloco, e a leitura na grade da carta quebra o desenho | Gere de novo com o tamanho do motivo em blocos no `what` (veja "Motivos em blocos"); se só alguns saíram tortos, `cena.py carimbo` copia um limpo por cima deles |
| Faixa da parede com altura diferente da pedida | `FAIXAS` no extract (mais de 3 px de diferença) | O site mediu no olho | Diferença de 1 ou 2 px não aparece no jogo; mais que isso, gere de novo |
| A caixa ou o xadrez no desenho | `CAIXA CINZA` | O site copiou a carta | `plan --plain` e gere de novo |
| A variação igual ao tile | `IGUAL` | O site não mexeu na caixa | Gere de novo; descreva no `what` algo maior e mais visível |
| A borda da variação mudou | o check diz quanto a borda guardou | O site redesenhou tudo | O extract devolve a borda do tile; olhe se a emenda entre a borda e o miolo ficou boa na prévia |
| A mesma imagem de antes | `CÓPIA` | Mesma conversa | Conversa nova |
| Cores escuras demais num jogo com luz | (aparece no `montar` e no jogo) | O site seguiu o clima noturno da paleta | Confira `luz: motor` na ficha; acrescente em `palette` "mid-value albedo" e gere de novo |
