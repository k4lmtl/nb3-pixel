# Ficha da criatura e prompts

Os prompts saem prontos de `cria.py prompt`, montados em `tools/prompts.py` a partir da ficha (`ficha.json` na pasta da criatura), do plano e do estilo do projeto (`pixel_estilo.json`). As poses de cada quadro, em palavras e no boneco cinza, ficam em `tools/rig.py`. Mudar um prompt é mudar `prompts.py`; mudar uma pose é mudar `rig.py`; mudar a criatura é mudar a ficha.

## A ficha

Os textos ficam em inglês, que é como o modelo de imagem responde melhor. `cria.py new` cria a ficha com os campos vazios.

| Campo | O que diz | Exemplo |
|---|---|---|
| `body` | o corpo: `quadrupede`, `voador`, `patas` ou `flutuante` | `flutuante` |
| `tipo` | o boneco do corpo: `cao`, `gato`, `porco`, `raposa` (quadrúpede), `morcego`, `passaro`, `gaviao` (voador), `fantasma`, `grande` (flutuante); padrão, o primeiro | `raposa` |
| `size` | largura e altura do quadro em pixels do jogo; padrão, o do boneco em escala 1 | `[59, 54]` |
| `view` | `topdown4` ou `side2`; padrão, a do estilo | `topdown4` |
| `apoio` | `chao` (pé na base do quadro) ou `ar` (solto no quadro); padrão, o do corpo | `ar` |
| `what` | a criatura numa frase: o que é, tamanho do corpo, cores (com hex se importa), o que a marca | `the ghost of a pale old woman in a long tattered nightgown, blue-grey (#8C9AAE family), hollow dark eyes` |
| `front` | o que só se vê de frente (opcional) | `hollow black eyes and a thin dark mouth` |
| `side` | o que só se vê de lado (opcional) | `a long thin nose in profile` |
| `back` | o que só se vê de costas (opcional) | `long grey hair hanging down her back` |
| `colors` | paleta e luz só desta criatura; opcional quando o estilo já diz | `Cold moonlight colors.` |
| `look` | imagem com o visual aprovado do jogo, para a Imagem 1 do `ref1` (opcional; caminho relativo à pasta da criatura) | `../../pixel_chars/heroi/raw/ref1.png` |
| `cycles` | os ciclos a gerar, na ordem; padrão, os seis, menos o mover e o correr num `flutuante` no ar (ele desliza com o parado) | `["idle", "attack", "hurt", "death"]` |
| `style` | outro arquivo de estilo, ou `none` (opcional) | `../../pixel_estilo.json` |
| `palette_hex` | a paleta travada, que `cria.py palette` grava; não vai no prompt, só no `extract` | `["#1F181E", ...]` |

O tamanho manda no quanto de detalhe cabe: num quadro de 32×24 um rato é uma silhueta com olho e rabo; peça no `what` só o que cabe. A criatura não precisa encher o quadro: o boneco de cada corpo ocupa a caixa com folga para o ataque e a morte, e o site segue o boneco.

## O que cada parte do prompt faz

- **Conversa nova:** na mesma conversa, o site devolve a imagem anterior.
- **ROLE OF EACH IMAGE:** no `ref1`, a Imagem 1 dá só o visual do projeto (tamanho do pixel, contorno, sombra, luz) sem copiar o personagem de exemplo; num ciclo, a Imagem 1 é a folha de poses aprovada, inteira, para todos os quadros serem a mesma criatura; o texto diz qual figura vale (*use FIGURE 2, the SECOND figure from the left*), que as outras não se desenham e que o resultado não é uma folha de poses. A Imagem 2 é o lugar, o tamanho e a pose.
- **O boneco cinza de cada quadro:** formas cinza simples com o plano do corpo, a pose, o lado para onde olha, o lugar e o tamanho daquele quadro, no meio do seu quarto da largura. O prompt manda desenhar a criatura por cima, na mesma pose e no mesmo tamanho, e não deixar o boneco; os pixels do boneco marcam o tamanho de um bloco.
- **SIZE LOCK:** o tamanho da criatura em blocos, em pixels da imagem e em porcentagem da altura, com "do NOT enlarge it": com o boneco pequeno, o site tende a desenhar maior.
- **Cada lado em palavras** (`FACING`): frente com o rosto para quem olha, direita de perfil para a direita, costas sem rosto. O `check` confere o espelho da direita pelo boneco.
- **Body plan:** o corpo em palavras (quatro patas, oito patas, duas asas, sem pernas), porque só pelo boneco o site às vezes troca o bicho.
- **Os quadros em palavras:** a pose de cada quadro, lida das mesmas poses que desenham o boneco. Com as três direções numa imagem, uma fileira por direção, com os mesmos quadros em cada fileira.
- **Sempre opaco:** fantasma e slime saem com pixels opacos, porque um pixel meio transparente mistura com o magenta e vira franja roxa.
- **STRICT GRID & STYLE LOCK:** a grade inteira em blocos, o contorno, os tons de sombra e a luz do estilo, e nada de chão, sombra projetada, rastro de movimento ou efeito de golpe, que viraria parte do sprite (o motor do jogo faz o piscar de dano e os efeitos).

## Quando der errado

| O que aparece | Como o `check` mostra | Por quê | O que fazer |
|---|---|---|---|
| A caixa cinza ou o xadrez no desenho | `CAIXA CINZA` | o site copiou a carta | gerar de novo numa conversa nova |
| O boneco cinza no lugar da criatura | `BONECO CINZA` | o site pintou por cima do boneco sem trocar | gerar de novo; se repetir, deixar o `what` mais concreto (cores e material) |
| Olha para a esquerda na direção E ou R | `ESPELHADO` | o site virou a criatura | gerar de novo numa conversa nova |
| Todos os quadros iguais | `QUADROS IGUAIS` | o site ignorou as poses | gerar de novo; conferir que a Imagem 2 é a carta do ciclo |
| Poses de outro ciclo | `ERRADO` | imagem de outra geração, ou o site seguiu o `ref1` em vez dos bonecos | conferir a imagem salva; gerar de novo |
| Imagem anterior repetida | `CÓPIA` | a mesma conversa | conversa nova; se for a folha parada (`ref1.png`) e repetir, `prompt --imagem1 recorte` |
| Detalhe mais fino que o pixel do quadro | `GRADE (pixel fino)` com as medidas, e nada é gravado | o site desenhou com pixel 1,5 vez menor ou mais, ou a criatura 1,5 vez maior ou mais | gerar de novo numa conversa nova (`plan --redo`); se repetir, conferir o pixel do `look`, pedir menos detalhe no `what` ou combinar um `size` maior. Para guardar o desenho, `extract --escala desenho` (arquivo à parte, fora da folha); `--escala 1` força o tamanho da ficha, com borrão |
| Parte do detalhe um pouco menor que o pixel do quadro | `pixel fino` (nota) | o site desenhou um pouco mais fino ou maior | olhar a prévia; o snapper junta pela cor que mais aparece; se o detalhe sumir, gerar de novo |
| Ordem dos quadros trocada | `ordem` (nota) | o site deslocou os quadros | olhar o GIF; gerar de novo se a animação pular |
| Outra criatura em cada direção | prévia | o `ref1` ou o `what` deixam espaço | ajustar o `what` (cor, forma, marca) e gerar a direção de novo |
| Chão, sombra ou rastro | `FUNDO` ou prévia | o site pôs cenário | gerar de novo |
| Ave ou morcego 1,5 a 2 vezes maior | `GRANDE`, com `GRADE (pixel fino)` a partir de 1,5 | boneco pequeno no meio da imagem, ou a menina como Imagem 1 | conferir que a Imagem 1 é a folha de outra ave (`cards/style/criaturas/`) e gerar de novo |
