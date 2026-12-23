# Ficha do grupo e prompts

Os prompts saem prontos de `obj.py prompt`, montados em `tools/prompts.py` a partir da ficha (`ficha.json` na pasta do grupo) e do estilo do projeto (`pixel_estilo.json`). Mudar um prompt é mudar `prompts.py`; mudar um objeto é mudar a ficha.

## A ficha

Os textos ficam em inglês, que é como o modelo de imagem responde melhor. `obj.py new` cria a ficha com um item vazio.

| Campo | O que diz | Exemplo |
|---|---|---|
| `kind` | `objeto` (no mundo, na câmera do jogo, apoiado no chão) ou `icone` (inventário, de frente, centrado) | `objeto` |
| `view` | a vista dos personagens: `topdown4`, `iso8` ou `side2`; padrão, a do estilo | `topdown4` |
| `arch` | o formato dos personagens (`chibi_32`, `cozy_48`, `studio_64`, `heroic_128`, ou `side_chibi_64` nos jogos de lado), que dá a escala dos itens e, na vista de lado, a imagem de acabamento; padrão, o do estilo. Grupos de ícones usam sempre os ícones de exemplo | `chibi_32` |
| `palette` | paleta e luz só deste grupo; opcional quando o estilo já diz | `Warm torch-lit dungeon colors.` |
| `style` | outro arquivo de estilo, ou `none` para nenhum (opcional) | `../../pixel_estilo.json` |
| `items` | a lista de objetos, um por caixa | veja abaixo |
| `anims` | as animações curtas (opcional) | veja abaixo |
| `palette_hex` | a paleta travada, que `obj.py palette` grava; não vai no prompt, só no `extract` | `["#1F181E", ...]` |

### Cada item

| Campo | O que diz | Exemplo |
|---|---|---|
| `id` | nome do arquivo: letras minúsculas, números, `_` e `-` | `bau` |
| `what` | o objeto numa frase, com material e cor (com hex se importa) | `a small wooden treasure chest with dark iron bands (#6B4A2B family)` |
| `w`, `h` | largura e altura em pixels do jogo, de 4 a 96 | `24`, `20` |
| `anchor` | `chao` (base embaixo) ou `centro`; padrão, `chao` em objeto e `centro` em ícone | `chao` |

O tamanho manda no quanto de detalhe cabe: um item de 8×8 é uma silhueta e duas ou três cores; peça no `what` só o que cabe. A caixa é o limite do desenho, então um objeto alto e fino (tocha, espada) precisa de uma caixa alta e fina.

### Cada animação

| Campo | O que diz | Exemplo |
|---|---|---|
| `id` | nome dos arquivos | `bau_abrindo` |
| `item` | o item da lista que anima; a folha aprovada em que ele está vai inteira como Imagem 1, e o prompt diz qual item é | `bau` |
| `template` | um modelo pronto (`obj.py templates`): `bau`, `fogo`, `porta`, `moeda`, `brilho`, `alavanca` | `bau` |
| `w`, `h` | o tamanho do quadro; padrão, o do item. Dê espaço ao que cresce (a tampa aberta, a chama) | `24`, `30` |
| `frames` | os quadros em palavras, 2 a 6; só sem modelo, ou para trocar os dele | `["the lever to the left", ...]` |
| `what_moves` | o que se mexe e o que fica parado; só sem modelo | `only the handle turns` |
| `what` | o objeto, quando não há `item` | `a spinning blue gem` |
| `ms`, `loop`, `anchor` | tempo por quadro, se repete e o apoio; padrão, os do modelo | `120`, `false`, `chao` |

## O que cada parte do prompt faz

- **Conversa nova:** na mesma conversa, o site devolve a imagem anterior.
- **ROLE OF EACH IMAGE:** a Imagem 1 dá só o visual (tamanho do pixel, contorno, poucos tons), sem copiar o personagem de exemplo nem os objetos ou o personagem de uma âncora; ela já vai no pixel da grade da carta, porque o site copia o pixel da imagem que recebe, mesmo quando o texto pede outro; numa animação, a Imagem 1 é a folha de objetos aprovada, inteira; o texto diz qual objeto animar, contando da esquerda na fileira dele, e que os outros não se desenham, para todos os quadros serem o mesmo objeto. A Imagem 2 é só o lugar e o tamanho.
- **As caixas cinza com xadrez:** cada caixa tem o tamanho do item em blocos e o xadrez marca o tamanho de um bloco, para o site desenhar no tamanho certo e na grade certa. O prompt manda não desenhar caixa nem xadrez; se o site desenhar mesmo assim, `plan --plain` tira o xadrez.
- **A lista por linha, da esquerda para a direita, com o formato de cada caixa** (alta, larga, quadrada): só pela figura, o site troca objetos de lugar.
- **Cada objeto em pé** (só em objetos, não em ícones): na posição normal de uso, reto e alinhado com a caixa, sem inclinar nem deitar na diagonal, a não ser que o `what` diga outra coisa (um cobertor dobrado deitado, por exemplo). Sem isso, o site às vezes inclina um objeto para caber na caixa.
- **CAMERA:** a mesma câmera dos personagens, para os objetos ficarem no mundo do jogo; ícones ficam de frente. No `topdown4` o texto pede o objeto de frente para quem olha, só com a face da frente e a de cima: com "3/4 top-down", o site girava o baú e o caixote com a quina para a frente (23/12/2026). Quem quer a quina para a frente usa a vista `iso8`.
- **LOW detail:** pede poucos tons e formas grandes. Sem isso, o veio da madeira e os pregos viram ruído no tamanho do jogo. Um detalhe que importa vai no `what` do item.
- **STRICT GRID & STYLE LOCK:** a grade inteira em blocos, o contorno, os tons de sombra e a luz do estilo, e nada de chão ou sombra projetada, que viraria parte do sprite.
- **Animação:** o que se mexe e o que fica parado, e cada quadro em palavras; o objeto tem o mesmo tamanho e o mesmo apoio em todos os quadros, e o `extract` ainda alinha a base de cada quadro.

## Quando der errado

Como na tabela de problemas do original (`references/prompt-templates.md` da nb3-pixel-character-craft), com o que mudou no site grátis.

| O que aparece | Como o `check` mostra | Por quê | O que fazer |
|---|---|---|---|
| Detalhe fino, mais fino que o pixel da folha (o site desenhou com pixel de uns 5 px na imagem, e a folha pede uns 10) | `GRADE` com a % de detalhe fino; o `extract` tira no pixel do desenho e diz `escala 2` | Com objetos pequenos, o site prefere pôr detalhe a seguir a grade grossa | O `extract` já recorta os itens pelo snapper, que limpa a imagem nos passos do Pixel Snapper; os itens saem 2x maiores (no jogo, com escala 1/2, para ocuparem o mesmo espaço). Ou gere de novo numa conversa nova: o prompt já diz a contagem de blocos de cada caixa e pede *coarse chunky virtual pixel blocks*. `--escala 1` força o tamanho da ficha, com borrão |
| A caixa cinza ou o xadrez no desenho | `CAIXA CINZA` | O site copiou a carta | `plan --plain` e gere de novo |
| Item fora da caixa ou cortado | `SAIU DA CAIXA` | O desenho passou do espaço | Gere de novo; se repetir, aumente a caixa na ficha |
| A mesma imagem de antes | `CÓPIA` | Mesma conversa | Conversa nova |
| Um item torto ou deitado na diagonal, os outros bons | (o `check` passa; aparece na prévia) | O site às vezes inclina um objeto para caber na caixa, mesmo com o prompt pedindo cada um em pé | `pick --item <id> --from <N>` pega esse item de uma tentativa em que saiu reto; se nenhuma serviu, gere de novo e escolha os itens bons de cada uma. Se o objeto deve ficar deitado, diga isso no `what` |
