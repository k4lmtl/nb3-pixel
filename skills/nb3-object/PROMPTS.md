# Ficha do grupo e prompts

Os prompts saem prontos de `obj.py prompt`, montados em `tools/prompts.py` a partir da ficha (`ficha.json` na pasta do grupo) e do estilo do projeto (`pixel_estilo.json`). Mudar um prompt é mudar `prompts.py`; mudar um objeto é mudar a ficha.

## A ficha

Os textos ficam em inglês, que é como o modelo de imagem responde melhor. `obj.py new` cria a ficha com um item vazio.

| Campo | O que diz | Exemplo |
|---|---|---|
| `kind` | `objeto` (no mundo, na câmera do jogo, apoiado no chão) ou `icone` (inventário, de frente, centrado) | `objeto` |
| `view` | a vista dos personagens: `topdown4`, `iso8` ou `side2`; padrão, a do estilo | `topdown4` |
| `arch` | o formato dos personagens (`chibi_32`, `cozy_48`, `studio_64`, `heroic_128`, ou `side_chibi_64` nos jogos de lado), que dá a escala dos itens e, na vista de lado, a imagem de acabamento; padrão, o do estilo. O `new --size` escreve. Grupos de ícones usam sempre os ícones de exemplo | `chibi_32` |
| `quadro` | o lado do quadro do jogo dos arquivos finais, em `entrega/quadros_<lado>/`; o `new` escreve o do tamanho do grupo. Sem ele, saem só os desenhos justos. Um item ou uma animação pode ter o seu | `32` |
| `palette` | paleta e luz só deste grupo; opcional quando o estilo já diz | `Warm torch-lit dungeon colors.` |
| `style` | outro arquivo de estilo, ou `none` para nenhum (opcional) | `../../pixel_estilo.json` |
| `items` | a lista de objetos, um por caixa | veja abaixo |
| `anims` | as animações (opcional) | veja abaixo |
| `palette_hex` | a paleta travada, que `obj.py palette` grava; não vai no prompt, só no `extract` | `["#1F181E", ...]` |

### Cada item

| Campo | O que diz | Exemplo |
|---|---|---|
| `id` | nome do arquivo: letras minúsculas, números, `_` e `-` | `bau` |
| `what` | o objeto numa frase, com material e cor (com hex se importa) | `a small wooden treasure chest with dark iron bands (#6B4A2B family)` |
| `w`, `h` | largura e altura em pixels do jogo, de 4 a 128 | `24`, `20` |
| `porte` | no lugar de `w` e `h`: a medida comum desse objeto no tamanho do grupo (`obj.py sizes`): `bau`, `barril`, `caixote`, `vaso`, `pocao`, `tocha`, `porta`, `moeda`, `cristal`, `alavanca` | `bau` |
| `anchor` | `chao` (base embaixo) ou `centro`; padrão, `chao` em objeto e `centro` em ícone | `chao` |
| `nome` | o objeto em 1 a 3 palavras, em inglês; as animações usam para dizer qual objeto da folha se mexe e quais não se desenham | `barrel` |

O tamanho manda no quanto de detalhe cabe: um item de 8×8 é uma silhueta e duas ou três cores; peça no `what` só o que cabe. A caixa é o limite do desenho, então um objeto alto e fino (tocha, espada) precisa de uma caixa alta e fina.

### Cada animação

Com um modelo pronto, a animação sai em 8 quadros sobre manequins. Os exemplos completos, testados, estão em `cards/exemplos/bau_abrindo/ficha.json` e `cards/exemplos/moeda_girando/ficha.json`.

| Campo | O que diz | Exemplo |
|---|---|---|
| `id` | nome dos arquivos | `bau_abrindo` |
| `item` | o item da lista que anima; a folha aprovada em que ele está vai inteira como Imagem 1 | `bau` |
| `template` | o modelo (`obj.py templates`): `bau`, `fogo`, `porta`, `moeda`, `brilho`, `alavanca` | `bau` |
| `nome` | o objeto em 1 a 3 palavras, em inglês; padrão, o `nome` do item. A última palavra vira o nome curto (`curto` troca) | `treasure chest` |
| `como_esta` | como reconhecer o objeto na folha | `the closed wooden chest on the right` |
| `igual` | o que copiar dele, em 2 ou 3 palavras | `planks, iron edges, brass` |
| `aparencia` | o objeto em uma frase, com as cores e os detalhes que não podem mudar; padrão, o `what` do item | `oak planks in a few flat browns, grey iron edges...` |
| `fixo` | os detalhes da parte parada que têm de ser iguais nos 8 quadros | `same planks, same iron corners, same lock plate` |
| `materiais` | de que o desenho é feito, na regra do pixel | `planks, iron bands, brass, highlights` |
| `contorno` | a cor do contorno nos 8 quadros, `[r, g, b]`; padrão, se o contorno do item for claro, um tom mais escuro dele, escrito no prompt | `[75, 37, 11]` |
| `fina` | `true` leva a animação de um objeto pequeno para a grade de 256×144, quando o site não segura o pixel na de 160×90 | `true` |
| `ms`, `loop`, `anchor` | tempo por quadro, se repete e o apoio; padrão, os do modelo | `90`, `false`, `chao` |

Só do modelo `bau`: `corpo` (a altura da frente do corpo; padrão, metade do baú), `fecho` (`false` num baú sem fecho, ou a largura dele em blocos, com o contorno, quando a da folha não é a do manequim), `metal` (`brass`), `beirada` (`iron edge`), `forro` (o avesso da tampa), `dentro` (o que há no baú; padrão, vazio e escuro) e `pecas` (a conta de blocos das peças pequenas). Da `porta`: `dentro` (o que se vê no vão). Da `moeda`: `marca` (`estrela` desenha a estrela no manequim; sem ela, um círculo marca o lugar do desenho da face) e `beirada` (como é a espessura vista de lado). Do `fogo`: `chama` (quantas linhas, de cima para baixo, podem ser da chama). Com a folha extraída, a ferramenta separa a chama do suporte pela cor quente, deixa as faíscas soltas de fora e mantém as garras ao lado da chama paradas; com uma chama de outra cor, como azul, escreva `chama`, senão ela conta 38% da altura. Num baú com uma chapa só, por cima da linha da tampa, diga na `aparencia` que ela se abre em duas: a parte de cima vai com a tampa e a de baixo fica no corpo. Com um cadeado pendurado, diga que ele fica no corpo e não sobe com a tampa: sem isso, o site levou o cadeado para cima dela. No `forro`, escreva a cor (`dark green #2F5A33`): só com "2 tons mais escuro", o avesso de um baú verde saiu cinza. O que a folha não mostra, como o avesso da tampa, precisa estar escrito, senão muda de um quadro para outro.

O tamanho não se escreve: vem do objeto na folha. Sem `item`, dê `what` e o `porte`, ou `w` e `h`, do objeto parado.

**Sem manequim.** Uma animação que nenhum modelo faz leva `frames` (de 2 a 6 quadros em palavras) e `what_moves` (o que se mexe e o que fica parado). Ela sai como antes: uma caixa cinza por quadro, com `w` e `h` do quadro, com espaço para o que cresce. O mesmo vale para o `bau` nas vistas `iso8` e `side2` e a `porta` na `iso8`, que não têm manequim, e para objetos menores que o mínimo do modelo.

## O que cada parte do prompt faz

- **Conversa nova:** na mesma conversa, o site devolve a imagem anterior.
- **ROLE OF EACH IMAGE:** a Imagem 1 dá só o visual (tamanho do pixel, contorno, poucos tons), sem copiar o personagem de exemplo nem os objetos ou o personagem de uma âncora; ela já vai no pixel da grade da carta, porque o site copia o pixel da imagem que recebe, mesmo quando o texto pede outro; uma âncora de pixel mais fino também é posta nessa grade ou, se não der, o texto manda ignorar o pixel dela; numa animação, a Imagem 1 é a folha de objetos aprovada, inteira; o texto diz qual objeto animar, contando da esquerda na fileira dele, e que os outros não se desenham, para todos os quadros serem o mesmo objeto. A Imagem 2 é só o lugar e o tamanho.
- **As caixas cinza com xadrez:** cada caixa tem o tamanho do item em blocos e o xadrez marca o tamanho de um bloco, para o site desenhar no tamanho certo e na grade certa. O prompt manda não desenhar caixa nem xadrez; se o site desenhar mesmo assim, `plan --plain` tira o xadrez.
- **A lista por linha, da esquerda para a direita, com o formato de cada caixa** (alta, larga, quadrada): só pela figura, o site troca objetos de lugar.
- **Cada objeto em pé** (só em objetos, não em ícones): na posição normal de uso, reto e alinhado com a caixa, sem inclinar nem deitar na diagonal, a não ser que o `what` diga outra coisa (um cobertor dobrado deitado, por exemplo). Sem isso, o site às vezes inclina um objeto para caber na caixa.
- **CAMERA:** a mesma câmera dos personagens, para os objetos ficarem no mundo do jogo; ícones ficam de frente. No `topdown4` o texto pede o objeto de frente para quem olha, só com a face da frente e a de cima: com "3/4 top-down", o site girava o baú e o caixote com a quina para a frente (23/12/2026). Quem quer a quina para a frente usa a vista `iso8`.
- **LOW detail:** pede poucos tons e formas grandes. Sem isso, o veio da madeira e os pregos viram ruído no tamanho do jogo. Um detalhe que importa vai no `what` do item.
- **STRICT GRID & STYLE LOCK:** a grade inteira em blocos, o contorno, os tons de sombra e a luz do estilo, e nada de chão ou sombra projetada, que viraria parte do sprite.
- **Animação com manequim:** o prompt abre com a regra do pixel (a grade da imagem, os px de cada bloco e a conta de blocos do objeto, tudo pelo tamanho dele), porque é o que segurou o pixel nos testes. Depois diz qual objeto da folha copiar e os que não se desenham, o que cada tom do manequim é, os 8 quadros em palavras, a parte que não muda, o que não aparece na folha (o avesso da tampa, o interior), a ordem e a volta do último ao primeiro. Pede também que o xadrez não seja desenhado: o site já o copiou numa forma pequena e escura, e por isso as partes escuras do manequim não têm xadrez.
- **Animação sem manequim:** o que se mexe e o que fica parado, e cada quadro em palavras; o objeto tem o mesmo tamanho e o mesmo apoio em todos os quadros, e o `extract` ainda alinha a base de cada quadro.

## Quando der errado

Como na tabela de problemas do original (`references/prompt-templates.md` da nb3-pixel-character-craft), com o que mudou no site grátis.

| O que aparece | Como o `check` mostra | Por quê | O que fazer |
|---|---|---|---|
| Pixel fino: o site desenhou com pixel de uns 5 px na imagem, e a folha pede uns 10 | `GRADE (pixel fino)` com as duas medidas (ou os itens finos), e nada é gravado | Com objetos pequenos, o site às vezes prefere pôr detalhe a seguir a grade grossa; uma Imagem 1 de pixel fino também puxa para isso | Gere de novo numa conversa nova (`plan --redo`): o prompt já diz a contagem de blocos de cada caixa e pede *coarse chunky virtual pixel blocks*. Se o usuário preferir ficar com o desenho, `extract --escala desenho` lê no pixel dele: nítido, com os itens umas 2x maiores (no jogo, com escala 1/2). `--escala 1` força o tamanho da ficha, com borrão. Numa animação, se repetir, `"fina": true` |
| A caixa cinza ou o xadrez no desenho | `CAIXA CINZA` | O site copiou a carta | `plan --plain` e gere de novo |
| Item fora da caixa ou cortado | `SAIU DA CAIXA` | O desenho passou do espaço | Gere de novo; se repetir, aumente a caixa na ficha |
| Cinza ou xadrez do manequim num quadro | `MANEQUIM` | O site copiou a Imagem 2 | Gere de novo numa conversa nova; se for um quadro só, peça a correção na mesma conversa |
| A parte parada muda num quadro | `DESTOA` com o quadro | O site redesenhou aquela parte | Olhe ampliado; se muda mesmo, peça na mesma conversa para copiar a parte de outro quadro |
| Os últimos quadros do baú altos demais, com o fecho em pé em cima da tampa | `SAIU DA CAIXA` nesses quadros | O site levou o cadeado junto com a tampa | Diga na `aparencia` que o cadeado fica no corpo e gere de novo numa conversa nova |
| O contorno muda de cor entre os quadros | (o `check` passa; aparece no GIF, piscando) | O contorno do item é claro e o texto pedia escuro | O prompt já dita uma cor só nos 8 quando o contorno do item é claro; `contorno` na ficha escolhe a cor |
| O brilho da moeda troca de lado | (o `check` passa) | O site espelhou os quadros 2 a 4 | O manequim marca a luz e o texto proíbe o espelho; se ainda vier, uma imagem para acabar (passo 5 do SKILL.md) |
| Uma mancha do item em todos os quadros | (o `check` passa) | O site copia a Imagem 1 | Conserte o item antes; ou uma imagem para acabar, com essa parte em manequim |
| Um quadro fora de ordem | `ORDEM` com o quadro | O site trocou as poses | Gere de novo numa conversa nova |
| Os itens saem um pouco menores ou maiores que a ficha | `GRADE: o site desenhou em blocos de...` | O site usou outro pixel, também exato | Nada: o item sai como foi desenhado. `--escala 1` força a grade da carta, e repete linhas e colunas |
| A mesma imagem de antes | `CÓPIA` | Mesma conversa | Conversa nova |
| Um item torto ou deitado na diagonal, os outros bons | (o `check` passa; aparece na prévia) | O site às vezes inclina um objeto para caber na caixa, mesmo com o prompt pedindo cada um em pé | `pick --item <id> --from <N>` pega esse item de uma tentativa em que saiu reto; se nenhuma serviu, gere de novo e escolha os itens bons de cada uma. Se o objeto deve ficar deitado, diga isso no `what` |
