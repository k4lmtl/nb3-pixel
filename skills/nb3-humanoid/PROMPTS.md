# Ficha do personagem e prompts

Os prompts saem prontos de `walk.py prompt`, montados em `tools/prompts.py` a partir da ficha (`ficha.json` na pasta do personagem). Mudar um prompt é mudar `prompts.py`; mudar um personagem é mudar a ficha.

## A ficha

Os campos ficam em inglês, que é como o modelo de imagem responde melhor. Escreva a partir da imagem do usuário ou da descrição dele, e ajuste depois que a folha de poses sai. `walk.py new` já cria só os campos que a vista usa.

| Campo | O que diz | Exemplo (um faroleiro inventado, mistério sério) |
|---|---|---|
| `role` | quem é, no tom do jogo | `a weary lighthouse keeper in a quiet, eerie mystery game. Adult, sober, tired.` |
| `hair` | cor (com hex) e corte | `short ash gray (#8C8F94 family), slightly wavy` |
| `outfit` | roupa de frente, de cima a baixo, com hex | `long dark forest-green raincoat (#3E5A4A family) closed to the neck, reaching mid-thigh, over dark brown trousers (#3A2C24) and black rubber boots` |
| `accent` | a cor de destaque e onde ela fica (opcional) | `Brick-red accent (#A8483A family): the vertical row of toggles down the front center of the coat.` |
| `skin` | tom de pele com hex | `light beige (#E6BC98 family)` |
| `face_front` | rosto de frente, no orçamento do formato | `small 1x2 dark eyes, ZERO white sclera, ZERO catchlight sparkle, ZERO blush, ZERO mouth line, ZERO anime styling. Serious, muted, realistic-leaning expression.` |
| `face_side` | rosto de perfil (de lado) | `ZERO white sclera, ZERO catchlight, ZERO mouth line; small nose bump, serious expression.` |
| `outfit_side` | como a roupa aparece de lado, sem dizer onde o braço está: na corrida ele se mexe | `the same long dark forest-green raincoat with a high closed collar, reaching the hips; the brick-red toggles show only as a thin red line on the right-hand edge of the coat. The brown trousers and black boots stay clearly visible under the coat on every frame.` |
| `outfit_back` | as costas da roupa, com o que a arte original mostra de costas | `the same long dark forest-green raincoat, high collar, reaching the hips, seen from the back, with a center back seam; a narrow brick-red band runs across the back of the collar. The brown trousers and black boots stay clearly visible under the coat on every frame.` |
| `outfit_ref` | a roupa numa frase curta, para a animação de frente e na diagonal repetir o que a folha aprovada mostra; bom para dizer que uma estampa é igual em todos os quadros (opcional) | `forest-green raincoat closed to the neck, brick-red toggles IDENTICAL on every frame, brown trousers, black boots. ZERO hat, no added items.` |
| `palette` | paleta e luz; opcional quando o estilo do projeto já diz (aí, só o que é deste personagem) | `Muted, desaturated palette suited to a foggy coast at night. Top-left key light.` |
| `style` | outro arquivo de estilo, ou `none` para nenhum (opcional; padrão, o `pixel_estilo.json` achado subindo as pastas) | `../../pixel_estilo.json` |
| `passo` | só no `chibi_32`, e a ferramenta escreve sozinha: a quantos blocos uma figura fica da outra (26; 25 num personagem começado antes) | `26` |
| `palette_hex` | a paleta travada, que `walk.py palette` tira da folha de poses aprovada; não vai no prompt nem muda o desenho; só `walk.py extract --cores-da-folha`, a pedido do usuário, leva as cores a ela | `["#22302A", "#A8483A", ...]` |
| `quem` | como o pedido com régua chama o personagem, em uma ou duas palavras (opcional; padrão, o começo de `role`, como `young apprentice blacksmith`) | `lighthouse keeper` |
| `medidas` | medidas em blocos que valem no lugar das que o `prompt` tira da folha, ou peças que ele não achou (opcional; 32, 48 e 64 px) | `{"moon hairclip": "3 wide and 4 tall"}` |
| `grade` | só no `cozy_48`: `128x96`, ou `140x105` num personagem começado antes; a ferramenta escreve | `128x96` |

Os hexes não são só para o modelo: em 32, 48 e 64 px, o `prompt` acha a pele, o rosto e cada peça na folha por eles. Dê um hex a cada peça que importa, com o nome logo antes, como em `a brick-red bandana (#B5442F family)`.

### O rosto pelo formato

O rosto segue o tom do jogo, dentro do que o tamanho comporta. As imagens de acabamento mostram outros personagens nas 4 poses (no `chibi_32` um jardineiro de chapéu de palha, no `cozy_48` um aprendiz de ferreiro, no `studio_64` a menina de cabelo preto, com olhos de anime e brilho); os prompts usam delas só o tamanho do pixel, o contorno e o sombreado, e o rosto vem da ficha.

- `chibi_32` e `cozy_48`: olhos `1x2` escuros, sem branco nem sobrancelha nem boca; no máximo `1px` de bochecha.
- `studio_64`: olhos de `1x2` a `2x3`; brilho branco de `1px` só se o tom pedir. Sem boca e sem sobrancelha grossa, que viram careta nesse tamanho.
- `heroic_128`: olho de `2x2` a `3x2` com branco e íris, sobrancelha de `1px` de altura, nariz de 2 ou 3 pixels e boca de `4x1`. Sombra escura em volta dos olhos envelhece o rosto e dá cara de cansaço: peça pele lisa. A orelha precisa de uma dobra mais escura, senão some no rosto. A folha de acabamento é um personagem de roupa preta em camadas.

### Roupas que funcionam

- Contraste de brilho entre casaco, calça e sapato: se os três forem escuros, as pernas viram um borrão e a passada some. Um casaco longo precisa de uma barra que se abre sobre o joelho da frente.
- Sem magenta nem rosa neon na roupa: o fundo `#FF00FF` come essas cores na extração. Use ciano, âmbar ou verde-limão como brilho.

## O que cada parte do prompt faz

Cada parte entrou por uma falha que aconteceu no site:

- **Folha de poses primeiro:** o personagem pedido de costas ou de perfil a partir de uma imagem de frente, cada vez numa conversa, mudava detalhes de um lado para outro. Desenhado 4 vezes numa imagem só (diagonal, frente, costas, lado), ele sai igual em todos os lados. A folha usa a grade e o pixel das gerações dos ciclos (as 4 poses lado a lado: 16:9 no `studio_64` e no `heroic_128`, como uma metade; 4:3, como uma fileira de quadros, nos de 8 quadros), e o *SIZE & GRID LOCK* diz a altura em blocos e proíbe aumentar o personagem para encher o espaço.
- **Acabamento no pixel das cartas:** a folha de acabamento de 4 poses do `studio_64` foi desenhada pelo site no pixel da grade (8,4 px) e guardada como ele a entregou, 1344×756. O site desenha com o pixel da Imagem 1; quando ela tinha outro tamanho de pixel, ele desenhava com o dela, em geral mais fino.
- **O boneco da folha de 4 poses** (`regua.bonecos_da_folha`): é o mesmo para todo personagem, com o xadrez e o sapato marcado dos manequins da animação. Os de antes vinham do primeiro quadro do parado, que tem um pé mais alto que o outro, e o site desenhava o personagem com esse pé no ar. Agora as solas ficam na mesma linha de frente e de costas, e o texto diz quantos pixels o pé de trás sobe na diagonal e de lado (`formats.pe_de_tras`). Na geração feita com cada tamanho, as solas saíram no lugar das do boneco ou a 1 pixel dele.
- **A folha de acabamento precisa ter os pés certos:** o site copia as pernas dela. No `cozy_48`, com a folha do aprendiz que tinha um pé no ar, as pernas do personagem novo saíram 96 a 100% iguais às dela e só 63 a 74% às dos bonecos. Por um tempo foi só a pose de frente; em 25/12/2026 o Gemini nivelou os pés do aprendiz nas 4 poses, e a folha inteira voltou ao pedido. Uma folha de acabamento nova só entra com os pés iguais aos dos bonecos (`check --poses` mede). O pedido também proíbe copiar a postura e os pés.
- **Conversa nova e a folha inteira como Imagem 1:** com a metade anterior como Imagem 1, o site devolveu a mesma imagem duas vezes. A folha aprovada tem 4 figuras no mesmo arranjo dos bonecos, então o prompt diz qual pose vale (*use POSE 1, the FIRST figure from the left*), que as outras não se desenham, que o resultado não é uma folha de poses e que todos os quadros têm a mesma direção. No `heroic_128`, na diagonal, isso bastou nas duas metades. Se não bastar, `--imagem1 recorte` manda só a pose do lado.
- **Pernas retas** (na folha) e, no `heroic_128`, a linha *Legs* de cada metade do andar: os bonecos antigos tinham o joelho um pouco dobrado, e o personagem saía agachado.
- **Blocos pequenos no `heroic_128`:** ali o pixel do desenho é o menor que o site faz; pedir *coarse chunky blocks* o engrossaria.
- **ROLE OF EACH IMAGE:** diz que a Imagem 1 é só aparência e a Imagem 2 é só pose; sem isso, o site desenha o personagem parado como no `ref1`.
- **Virar o personagem** (só com o `ref1`, que está de frente, e no NE, que parte da pose de costas): sem a ordem explícita o rosto aparece nas costas. Com a folha, o prompt diz a pose e a direção dela.
- **THE POSES:** a pose de cada quadro em palavras (qual pé vai à frente, quanto, e o balanço da cabeça), lida das cores dos bonecos: prata = braço e perna direitos, ardósia = esquerdos. Só com a figura, o site repetiu as poses da metade anterior.
- **Estilo do projeto:** com `pixel_estilo.json`, a luz, o contorno e a sombra saem dele em todos os prompts, e a âncora entra no `ref1` no lugar da imagem de acabamento; assim personagens e objetos do mesmo jogo combinam.
- **O manequim vestido** (os quatro tamanhos, `tools/vestir.py`): com o boneco cinza e só a cabeça do personagem, o site ainda escolhia sozinho onde a manga acabava, até onde a saia descia e o tamanho da bota, e isso mudava de um quadro para outro. Agora a ferramenta separa as peças da folha aprovada pelas cores da ficha, mede cada uma e a põe nos 8 manequins, e o texto lista as peças e as medidas (*THE MANNEQUINS ALREADY WEAR THIS CHARACTER*). Com isso a mesma cavaleira correu nos 8 quadros sem correção em 32, 48 e 64 px, com 1 geração em cada; em 128 px precisou de 1 correção em cada metade. É um personagem só: não promete o mesmo para todos.
- **O que o manequim erra, o site copia:** a pupila preta puxava a íris para o roxo do contorno, e a barra aberta entre as pernas virava um short. Por isso a íris vai na cor da folha, a saia vai fechada e o pé de trás aparece mesmo quando a perna o cobriria (`regua._perna_escondida`). Um tamanho de olho escrito na ficha sai do texto quando o olho foi medido: duas medidas diferentes confundem o site.
- **A régua e a conta** (os quatro tamanhos, `prompts.ruled` e `tools/regua.py`): sem elas, o site desenhou chapéu e cabelo com pixel de ~12,5 px num corpo de 11,08. O xadrez mostra o tamanho do bloco, a conta diz quantos cabem em cada parte, e a regra do pixel vem antes de tudo.
- **A forma da cabeça no manequim** (os mesmos três): com a cabeça redonda do boneco, o chapéu saiu maior que o da folha, a faixa do cabelo afinou em 3 quadros e o cabelo encurtou em 1. No 32, resolveu pôr no manequim um chapéu do tamanho certo, tingido só ele (`regua.chapeu`); no 48, a cabeça com a forma do cabelo deu 7 dos 8 quadros iguais; no 64, com cabelo comprido, a cabeça lisa do boneco pediu correção nas duas metades (`CABELO`), e resolveu pôr nela o alto do cabelo (veja *Cabelo comprido e saia*).
- **O pé no ar com número** (os mesmos três): nos bonecos antigos, no quadro 7 as duas solas ficavam na mesma linha em várias direções, e o site punha as duas botas no chão. Os de agora (`cards/andar/`) levantam o pé que passa, e o texto diz quantos blocos.
- **TRACE e PLACE** (os mesmos três): numa geração, o site desenhou o personagem certo e inventou o andar, todas as figuras na mesma altura. O texto diz para cobrir cada parte do manequim e em que linha de blocos cada figura começa e pisa. Com isso, no `cozy_48`, as 8 poses saíram em cima dos manequins. Pelo mesmo motivo a paleta em palavras saiu desse pedido: as cores vêm da Imagem 1.
- **O que só as outras poses mostram** (os mesmos três): numa geração em SE, a cabeça do quadro 4 ganhou o nó da faixa, que na folha aparece só de lado e de costas. Quando a ficha descreve uma peça assim (nó, laço, mochila) só de outro lado, a frase que manda não desenhar as outras figuras cita a peça. Um aviso mais longo, com duas linhas próprias, só esteve num pedido que falhou, e saiu.
- **Cabelo comprido e saia** (os mesmos três): o cabelo que passa do queixo, recortado em cima do ombro, virava um retalho no manequim, e com a cabeça lisa do boneco o cabelo piscava: em 3 dos 4 quadros de uma metade, o alto do cabelo era o contorno da careca, que muda 14 blocos de um quadro para outro. Agora a cabeça do manequim tem a forma do cabelo do topo até os olhos, fechada em curva embaixo e igual nos 8 quadros (`regua.coroa`), com os olhos no lugar da folha; o texto diz a medida dessa parte e até onde o cabelo desce. Em 1 geração por metade, 7 dos 8 quadros saíram com a forma da folha, contra 2 antes. Uma saia, vestido ou casaco cobre as pernas do manequim, e o texto diz isso, como no pedido à mão de 64 px.
- **O lugar das figuras no `chibi_32`:** cada figura tem 26 blocos de largura na imagem, e os bonecos antigos ficavam a 25 uns dos outros. Agora ficam a 26, como no pedido que deu certo. Um personagem já começado segue com 25 (`passo` na ficha), para a extração dele não mudar.
- **BOOTS / SHOES** (os mesmos três): sem essa linha e sem o sapato marcado, a perna no ar acabou sem bota.
- **STRICT GRID** (`heroic_128` e personagens do `ref1`)**:** o tamanho da grade e do corpo em pixels do desenho; sem isso, o personagem encolhe ou ganha detalhe mais fino que a grade.

## O pedido de correção

Ele só sai com `--corrigir`, depois que o usuário viu o erro e disse que quer corrigir. `prompts.py` tem um texto para cada caso:

| Texto | Para quê |
|---|---|
| `sheet_fix` | a folha de 4 poses: um pé no ar, uma figura grande ou pequena, boneco cinza deixado, fundo |
| `redo_fix` | a tira inteira: poses fora dos manequins, outro ciclo, ordem, lado, tamanho do bloco, cópia, quadro vazio |
| `head_fix`, `height_fix` | a cabeça que destoa em um quadro, e a altura dela |
| `detail_fix`, `extra_fix` | um detalhe da roupa que sumiu, e uma peça solta que sobrou |
| `volta_fix` | os olhos de outra cor, a saia aberta, uma peça solta e um detalhe da roupa, juntos numa mensagem só |

Todos vão na mesma conversa que fez a imagem e começam com *(Same conversation where you generated...)*. Os modelos funcionaram no site: a faixa do ferreiro de 48 px, o topo do cabelo da menina de 64, o pé da cavaleira de 64 e a saia e os olhos da cavaleira de 128. O plano B, `--conversa-nova`, vale para a cabeça em 64 e 128 px: a imagem a corrigir vai como Imagem 1 e o texto começa com *Edit Image 1, a 16:9 pixel-art strip of 4 frames* (igualou o cabelo de 4 quadros em 24/12/2026). O pedido:

- diz a figura pela posição (*the FOURTH figure from the left*, *the SECOND figure of the TOP row*);
- diz o que está errado, em blocos, e de qual figura copiar o que está certo;
- repete a grade e o tamanho do bloco e diz que o resto não muda, bloco a bloco.

O mesmo formato serve para outro defeito que você vir (uma bota que falta, uma mão): com o sim do usuário, escreva o que mudar e mantenha as linhas do que não muda.

## Quando der errado

As linhas da tabela de problemas do original (`references/prompt-templates.md` da nb3-pixel-character-craft) que valem no site grátis, mais as que o site grátis trouxe. O `check` já pega poses erradas, espelho, ordem, quadro vazio, tamanho e cópia; esta tabela é para o que só aparece no `extract` ou no olho.

Esta tabela diz **como** corrigir. Primeiro veja se é erro: uma diferença entre quadros que faz parte do movimento (cabelo, saia ou braço que balança com o passo) fica como está, sem pergunta ("O que faz parte do movimento", no SKILL.md). Se for erro de verdade, diga ao usuário o que está errado e pergunte se ele quer corrigir ou aceitar como está ("Achou um erro", no SKILL.md). "Gere de novo" só começa com o sim dele.

| O que aparece | Como aparece | Por quê | O que fazer, com o sim do usuário |
|---|---|---|---|
| Detalhe fino, mais fino que o pixel do formato (*fine/mixel sub-pixels*) | `MIXEL` na linha `grade` do `extract` (`var_score` acima de 3,0 ou `leak_pct` acima de 2,5%, os limites do original) | O site copiou o detalhe do `ref1` em vez da grade grossa dos bonecos | Gere de novo numa conversa nova: o prompt já dá a contagem de blocos do corpo e da cabeça e pede *coarse chunky virtual pixel blocks*. Nas tiras 16:9 do `studio_64`, o `extract` também tira uma cópia no pixel medido do desenho (`_autopitch.png`), como o `--auto-pitch` do original; se ela ficar melhor, `extract --auto-pitch`. Na imagem de 8 quadros (32 e 48 px) o original não tem essa medida |
| Pixel de outro tamanho em 32, 48, ou em 64 em metades | `PIXEL` no `check` | O site às vezes desenha na grade fina dele (5,25 px) mesmo com o pedido certo; reduzido para o formato, o rosto borra | `check --corrigir`: o pedido para a mesma conversa, com o tamanho do bloco; se voltar igual, o pedido inteiro numa conversa nova |
| Olhos no N ou no NE | No olho | O site copiou o rosto do `ref1` | Gere de novo; o prompt de costas já proíbe rosto |
| Cores neon comendo o fundo | Pixels faltando na roupa | Brilho magenta se mistura com o #FF00FF | Troque o brilho por ciano, âmbar ou verde-limão na ficha |
| Roupa comprida engolindo as pernas | Pés juntos num borrão escuro | Casaco, calça e sapato escuros viram uma silhueta só | Abertura na barra do casaco, sapato em cor contrastante (veja "Roupas que funcionam") |
| O cabelo pisca: o alto dele muda de forma entre os quadros | `CABELO` na conferência da cabeça, com a % de cada quadro (0 é igual à folha; até 5% não se notou na animação, e de 9% em diante piscava) | O site desenha o cabelo de novo em cada quadro; em 64 px, com cabelo comprido, apareceu nas duas vezes com a cabeça lisa no manequim, e em 1 de 8 quadros com o alto do cabelo nele | O pedido que o comando dá com `--corrigir`: copiar o cabelo do quadro igual à folha, sem mexer no rosto |
| Cabeça diferente em um quadro (cabelo mais baixo, faixa mais fina, olho fora do lugar, uma ponta para fora) | `DESTOA` na conferência da cabeça (`join`; no `chibi_32` e no `cozy_48`, `extract`) | O site desenha a cabeça de novo em cada quadro | O pedido de correção que o comando dá com `--corrigir`. Nunca copiar a cabeça por código |
| Cabeça de uma metade diferente da outra | `METADES` no `join` | Cada metade é uma geração | O mesmo pedido, com a outra metade anexada |
| Olhos de outra cor, ou de um tom numa metade e de outro na outra | `cor dos olhos` no `check` | O site puxa a íris pequena para a cor do contorno; o manequim leva a íris na cor da folha para evitar isso | Diferença pequena é só aviso. `check --corrigir` dá o pedido, com os dois tons da folha; nas metades, as duas ou nenhuma |
| Saia que se abre entre as pernas, como um short | No olho | A barra acompanha a perna da frente | `detalhe --saia <quadro> --oque "the skirt" --corrigir` |
| Pontinho ou lasca solta ao lado do personagem | No olho | Sobra do manequim | `detalhe --para <quadro> --tirar "<onde>" --corrigir` |
| Metade 2 igual à metade 1 | `CÓPIA` ou `POSES` errado | O site repete a imagem anterior | Conversa nova; se não sair, `--imagem1 recorte` (o plano B do SKILL.md) |
