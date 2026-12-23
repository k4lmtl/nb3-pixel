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
| `outfit_side` | como a roupa aparece de lado | `the same long dark forest-green raincoat with a high closed collar, reaching the hips; the brick-red toggles show only as a thin red line on the right-hand edge of the coat. The brown trousers and black boots stay clearly visible under the coat on every frame.` |
| `outfit_back` | as costas da roupa, com o que a arte original mostra de costas | `the same long dark forest-green raincoat, high collar, reaching the hips, seen from the back, with a center back seam; a narrow brick-red band runs across the back of the collar. The brown trousers and black boots stay clearly visible under the coat on every frame.` |
| `outfit_ref` | a roupa numa frase curta, para a animação de frente e na diagonal repetir o que a folha aprovada mostra; bom para dizer que uma estampa é igual em todos os quadros (opcional) | `forest-green raincoat closed to the neck, brick-red toggles IDENTICAL on every frame, brown trousers, black boots. ZERO hat, no added items.` |
| `palette` | paleta e luz; opcional quando o estilo do projeto já diz (aí, só o que é deste personagem) | `Muted, desaturated palette suited to a foggy coast at night. Top-left key light.` |
| `style` | outro arquivo de estilo, ou `none` para nenhum (opcional; padrão, o `pixel_estilo.json` achado subindo as pastas) | `../../pixel_estilo.json` |
| `palette_hex` | a paleta travada, que `walk.py palette` tira da folha de poses aprovada; não vai no prompt, só no `extract` | `["#22302A", "#A8483A", ...]` |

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
- **Conversa nova e a folha inteira como Imagem 1:** com a metade anterior como Imagem 1, o site devolveu a mesma imagem duas vezes. A folha aprovada tem 4 figuras no mesmo arranjo dos bonecos, então o prompt diz qual pose vale (*use POSE 1, the FIRST figure from the left*), que as outras não se desenham, que o resultado não é uma folha de poses e que todos os quadros têm a mesma direção. No `heroic_128`, na diagonal, isso bastou nas duas metades. Se não bastar, `--imagem1 recorte` manda só a pose do lado.
- **Pernas retas** (na folha) e, no `heroic_128`, a linha *Legs* de cada metade do andar: os bonecos antigos tinham o joelho um pouco dobrado, e o personagem saía agachado.
- **Blocos pequenos no `heroic_128`:** ali o pixel do desenho é o menor que o site faz; pedir *coarse chunky blocks* o engrossaria.
- **ROLE OF EACH IMAGE:** diz que a Imagem 1 é só aparência e a Imagem 2 é só pose; sem isso, o site desenha o personagem parado como no `ref1`.
- **Virar o personagem** (só com o `ref1`, que está de frente, e no NE, que parte da pose de costas): sem a ordem explícita o rosto aparece nas costas. Com a folha, o prompt diz a pose e a direção dela.
- **THE POSES:** a pose de cada quadro em palavras (qual pé vai à frente, quanto, e o balanço da cabeça), lida das cores dos bonecos: prata = braço e perna direitos, ardósia = esquerdos. Só com a figura, o site repetiu as poses da metade anterior.
- **Estilo do projeto:** com `pixel_estilo.json`, a luz, o contorno e a sombra saem dele em todos os prompts, e a âncora entra no `ref1` no lugar da imagem de acabamento; assim personagens e objetos do mesmo jogo combinam.
- **STRICT GRID:** o tamanho da grade e do corpo em pixels do desenho; sem isso, o personagem encolhe ou ganha detalhe mais fino que a grade.

## O pedido de correção

`prompts.py` monta o pedido que o `join` e o `extract` imprimem quando um quadro destoa (`head_fix` para a cabeça, `height_fix` para a altura dela) e o de `walk.py detalhe` (`detail_fix`). O modelo são dois pedidos que funcionaram no site (a faixa do cabelo do ferreiro de 48 px e o topo do cabelo da menina de 64):

- vai na mesma conversa que fez a imagem e começa com *Edit your last image*;
- diz a figura pela posição (*the FOURTH figure from the left*, *the SECOND figure of the TOP row*);
- diz o que está errado, em blocos, e de qual figura copiar o que está certo;
- repete a grade e o tamanho do bloco e diz que o resto não muda, bloco a bloco.

O mesmo formato serve para outro defeito que você vir (uma bota que falta, uma mão): escreva o que mudar e mantenha as linhas do que não muda.

## Quando der errado

As linhas da tabela de problemas do original (`references/prompt-templates.md` da nb3-pixel-character-craft) que valem no site grátis, mais as que o site grátis trouxe. O `check` já pega poses erradas, espelho, ordem, quadro vazio, tamanho e cópia; esta tabela é para o que só aparece no `extract` ou no olho.

| O que aparece | Como aparece | Por quê | O que fazer |
|---|---|---|---|
| Detalhe fino, mais fino que o pixel do formato (*fine/mixel sub-pixels*) | `MIXEL` na linha `grade` do `extract` (`var_score` acima de 3,0 ou `leak_pct` acima de 2,5%, os limites do original) | O site copiou o detalhe do `ref1` em vez da grade grossa dos bonecos | Gere de novo numa conversa nova: o prompt já dá a contagem de blocos do corpo e da cabeça e pede *coarse chunky virtual pixel blocks*. Nas tiras 16:9 do `studio_64`, o `extract` também tira uma cópia no pixel medido do desenho (`_autopitch.png`), como o `--auto-pitch` do original; se ela ficar melhor, `extract --auto-pitch`. Na imagem de 8 quadros (32 e 48 px) o original não tem essa medida |
| Olhos no N ou no NE | No olho | O site copiou o rosto do `ref1` | Gere de novo; o prompt de costas já proíbe rosto |
| Cores neon comendo o fundo | Pixels faltando na roupa | Brilho magenta se mistura com o #FF00FF | Troque o brilho por ciano, âmbar ou verde-limão na ficha |
| Roupa comprida engolindo as pernas | Pés juntos num borrão escuro | Casaco, calça e sapato escuros viram uma silhueta só | Abertura na barra do casaco, sapato em cor contrastante (veja "Roupas que funcionam") |
| Cabeça diferente em um quadro (cabelo mais baixo, faixa mais fina, olho fora do lugar) | `DESTOA` na conferência da cabeça (`join`; no `chibi_32` e no `cozy_48`, `extract`) | O site desenha a cabeça de novo em cada quadro | O pedido de correção que o comando imprime, na mesma conversa. Nunca copiar a cabeça por código |
| Cabeça de uma metade diferente da outra | `METADES` no `join` | Cada metade é uma geração | O mesmo pedido, com a outra metade anexada (ainda não testado no site) |
| Metade 2 igual à metade 1 | `CÓPIA` ou `POSES` errado | O site repete a imagem anterior | Conversa nova; se não sair, `--imagem1 recorte` (o plano B do SKILL.md) |
