# Ficha do personagem e prompts

Os prompts saem prontos de `comp.py prompt`, montados em `tools/prompts.py`: a folha de poses, a partir da ficha; a ação, a partir da ficha, do `acao.json` e da pose de cada quadro. Mudar um prompt é mudar `prompts.py`; mudar o personagem é mudar a ficha; mudar o movimento é mudar a ação ([ACOES.md](ACOES.md)).

## A ficha

Os campos ficam em inglês, que é como o modelo de imagem responde melhor. Escreva a partir da imagem do usuário ou da descrição dele, e ajuste depois que a folha de poses sai. É a mesma ficha da nb3-humanoid: a de um personagem feito lá serve como está.

| Campo | O que diz | Exemplo (um faroleiro inventado, mistério sério) |
|---|---|---|
| `role` | quem é, no tom do jogo | `a weary lighthouse keeper in a quiet, eerie mystery game. Adult, sober, tired.` |
| `hair` | cor (com hex) e corte | `short ash gray (#8C8F94 family), slightly wavy` |
| `outfit` | roupa de frente, de cima a baixo, com hex | `long dark forest-green raincoat (#3E5A4A family) closed to the neck, reaching mid-thigh, over dark brown trousers (#3A2C24) and black rubber boots` |
| `accent` | a cor de destaque e onde ela fica (opcional) | `Brick-red accent (#A8483A family): the vertical row of toggles down the front center of the coat.` |
| `skin` | tom de pele com hex | `light beige (#E6BC98 family)` |
| `face_front` | rosto de frente, no orçamento do formato | `small 1x2 dark eyes, ZERO white sclera, ZERO catchlight sparkle, ZERO blush, ZERO mouth line, ZERO anime styling. Serious, muted, realistic-leaning expression.` |
| `face_side` | rosto de perfil | `ZERO white sclera, ZERO catchlight, ZERO mouth line; small nose bump, serious expression.` |
| `outfit_side` | como a roupa aparece de lado | `the same long dark forest-green raincoat with a high closed collar, reaching the hips; the brick-red toggles show only as a thin red line on the right-hand edge of the coat. The brown trousers and black boots stay clearly visible under the coat on every frame.` |
| `outfit_back` | as costas da roupa, com o que a arte original mostra de costas | `the same long dark forest-green raincoat, high collar, reaching the hips, seen from the back, with a center back seam; a narrow brick-red band runs across the back of the collar. The brown trousers and black boots stay clearly visible under the coat on every frame.` |
| `palette` | paleta e luz; opcional quando o estilo do projeto já diz (aí, só o que é deste personagem) | `Muted, desaturated palette suited to a foggy coast at night. Top-left key light.` |
| `style` | outro arquivo de estilo, ou `none` para nenhum (opcional; padrão, o `pixel_estilo.json` achado subindo as pastas) | `../../pixel_estilo.json` |
| `objetos` | como cada objeto da mão saiu na primeira imagem da ação, para as outras imagens repetirem (opcional; só nesta skill) | `{"xicara": "a rounded cream-grey mug, dark brown tea"}` |
| `palette_hex` | a paleta travada, que `comp.py palette` tira da folha de poses aprovada; não vai no prompt nem muda o desenho; só `comp.py extract --cores-da-paleta`, a pedido do usuário, leva as cores a ela | `["#22302A", "#A8483A", ...]` |

### O rosto pelo formato

O rosto segue o tom do jogo, dentro do que o tamanho comporta. As imagens de acabamento mostram outros personagens nas 4 poses (no `chibi_32` um jardineiro de chapéu de palha, no `cozy_48` um aprendiz de ferreiro, no `studio_64` a menina de cabelo preto, com olhos de anime e brilho, no `heroic_128` um personagem de camiseta preta com uma estampa clara, gola larga e bolsa atravessada); os prompts usam delas só o tamanho do pixel, o contorno e o sombreado, e o rosto vem da ficha.

- `chibi_32` e `cozy_48`: olhos `1x2` escuros, sem branco nem sobrancelha nem boca; no máximo `1px` de bochecha.
- `studio_64`: olhos de `1x2` a `2x3`; brilho branco de `1px` só se o tom pedir. Sem boca e sem sobrancelha grossa, que viram careta nesse tamanho.
- `heroic_128`: olho de `2x2` a `3x2` com branco e íris, sobrancelha de `1px` de altura, nariz de 2 ou 3 pixels e boca de `4x1`. Peça pele lisa: sombra escura em volta dos olhos envelhece o rosto.

### Roupas que funcionam

- Contraste de brilho entre casaco, calça e sapato: se os três forem escuros, as pernas viram um borrão e a passada some. Em ação sentada ou agachada, uma saia ou um casaco longo cobre as pernas: diga na ficha até onde a roupa vai.
- Sem magenta nem rosa neon na roupa: o fundo `#FF00FF` come essas cores na extração. Use ciano, âmbar ou verde-limão como brilho.

## O que cada parte do prompt da ação faz

- **ONLY frames 1 to 4 of the 8** (ação de 8 em duas imagens): sem isso, o site espreme a ação inteira em 4 quadros. Com os 8 numa imagem só a linha é a contrária, **These 8 frames are the WHOLE movement**, e entram **TWO ROWS** (as linhas vazias entre as fileiras) e **ORDER** (do quadro 4, em cima, para o 5, embaixo).
- **ROLE OF EACH IMAGE:** a Imagem 1 é só aparência (o recorte da folha aprovada, com as 4 poses; o texto diz qual pose vale, *use POSE 1, the FIRST figure from the left*, e que as outras não se desenham) e a Imagem 2 é só pose. Sem isso, o site desenha o personagem de pé.
- **THE MANNEQUINS ALREADY WEAR THIS CHARACTER:** diz que cada área de cor lisa do manequim é o lugar, o contorno e o tamanho de uma parte do personagem, e que a cor de verdade, a luz e a sombra vêm da Imagem 1.
- **PLACE:** em que linha de blocos começa cada cabeça e termina cada sola, para o site não escorregar as figuras.
- **THE POSES:** cada quadro em palavras: o `texto` da chave e os fatos lidos das juntas do manequim (postura, inclinação, onde está cada mão, para onde aponta o objeto, qual pé sai do chão). Só pela figura o site erra a pose.
- **PROPS:** diz o que é a forma quase branca na mão e proíbe cadeira, mesa, cama e porta. Sem objeto na mão, diz que as mãos estão vazias.
- **Legs** (só no `heroic_128`): em que quadros cada perna está reta. Sem isso, o site agacha o personagem.
- **STRICT GRID:** a grade da carta, o tamanho do bloco em pixels da imagem e a altura do personagem em blocos e em porcentagem; sem isso, ele cresce para encher o espaço.

## Quando der errado

A correção vai no **mesmo chat** do Gemini que fez a imagem, sem anexar nada: `comp.py check ... --corrigir` escreve o pedido (com `--oque`, `--figuras`, `--errado`, `--fazer` e `--modelo` para o que só você viu). Conversa nova, só quando ele devolve a mesma imagem.

Esta tabela diz **como** corrigir. Antes, diga ao usuário o que está errado e pergunte se ele quer corrigir ou aceitar como está ("Achou um erro", no SKILL.md). A correção só começa com o sim dele.

| O que aparece | O que fazer, com o sim do usuário |
|---|---|
| O site desenhou uma cadeira ou uma mesa | `check --corrigir --oque "the chair" --fazer "remove it, leave pure magenta there"`; se insistir, ponha `zero_en` na ação (`no chair under the character`) |
| A mão certa, o objeto trocado | Descreva o objeto em `en` com mais detalhe, num objeto próprio (ACOES.md) |
| A pose de um quadro só saiu errada | `check --corrigir --oque` com `--figuras` nesse quadro; ou `comp.py frame`, que repete um quadro parecido e não gasta geração |
| O personagem pisca do quadro 4 para o 5 ou do 8 para o 1 | O `sheet` diz que parte de que quadro destoa, e `comp.py emenda --pedido` escreve o pedido de correção para a mesma conversa (passo 10 do SKILL.md). Para um objeto que muda sempre, descreva-o em `objetos` antes de gerar de novo |
| A segunda metade parece outro personagem | Compare com a folha de poses: a que estiver mais longe dela é a que se refaz; o pedido de correção serve para um detalhe, não para um personagem trocado |
| O site copia a pose parada (`PARADO`) | Confira se a Imagem 2 foi anexada depois da Imagem 1; `check --corrigir` no mesmo chat; se repetir, `prompt --imagem1 recorte` numa conversa nova |
| Roupa ou objeto com cor trocada depois do extract | A cor não está em `palette_hex`: acrescente o hex e rode `comp.py extract` |
| Detalhe borrado na tira | O site desenhou com pixel mais fino: use a tira `_fina` |
