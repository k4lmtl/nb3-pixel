# Ficha do personagem e prompts

Os prompts saem prontos de `walk.py prompt`, montados em `tools/prompts.py` a partir da ficha (`ficha.json` na pasta do personagem). Mudar um prompt é mudar `prompts.py`; mudar um personagem é mudar a ficha.

## A ficha

Os campos ficam em inglês, que é como o modelo de imagem responde melhor. Escreva a partir da imagem do usuário ou da descrição dele, e ajuste depois que o `ref1` sai. `walk.py new` já cria só os campos que a vista usa.

| Campo | O que diz | Exemplo (Investigador 0 do Phanture, horror sério) |
|---|---|---|
| `role` | quem é, no tom do jogo | `a grim paranormal insurance investigator in a tense horror game. Adult, sober, tired.` |
| `hair` | cor (com hex) e corte | `short dark brown (#3D2A20 family), neat side part` |
| `outfit` | roupa de frente, de cima a baixo, com hex | `long dark slate-blue work coat (#475263 family) closed to the neck, reaching mid-thigh, over dark charcoal trousers (#272A33) and black work shoes` |
| `accent` | a cor de destaque e onde ela fica (opcional) | `Mustard-yellow accent (#C6B13E family): the vertical strip down the front center of the coat.` |
| `skin` | tom de pele com hex | `warm tan (#E0AA80 family)` |
| `face_front` | rosto de frente, no orçamento do formato | `small 1x2 dark eyes, ZERO white sclera, ZERO catchlight sparkle, ZERO blush, ZERO mouth line, ZERO anime styling. Serious, muted, realistic-leaning expression.` |
| `face_side` | rosto de perfil (de lado, e todo rosto no `side2`) | `ZERO white sclera, ZERO catchlight, ZERO mouth line; small nose bump, serious expression.` |
| `outfit_side` | como a roupa aparece de lado | `the same long dark slate-blue coat with a high closed collar, reaching the hips; the mustard-yellow strip shows only as a thin yellow line on the right-hand edge of the coat. The charcoal trousers and black shoes stay clearly visible under the coat on every frame.` |
| `outfit_back` | as costas da roupa, com o que a arte original mostra de costas | `the same long dark slate-blue coat, high collar, reaching the hips, seen from the back, with a center back seam; a narrow mustard-yellow band runs across the back of the collar. The charcoal trousers and black shoes stay clearly visible under the coat on every frame.` |
| `palette` | paleta e luz; opcional quando o estilo do projeto já diz (aí, só o que é deste personagem) | `Muted, desaturated palette suited to a dark house lit by a flashlight. Top-left key light.` |
| `style` | outro arquivo de estilo, ou `none` para nenhum (opcional; padrão, o `pixel_estilo.json` achado subindo as pastas) | `../../pixel_estilo.json` |
| `palette_hex` | a paleta travada, que `walk.py palette` tira do `ref1` aprovado; não vai no prompt, só no `extract` | `["#29202D", "#602935", ...]` |

### O rosto pelo formato

O rosto segue o tom do jogo, dentro do que o tamanho comporta. As imagens de acabamento têm olhos de anime com brilho (no `side_chibi_64`, um personagem de perfil de touca e óculos); os prompts usam delas só o tamanho do pixel, o contorno e o sombreado, e o rosto vem da ficha.

- `chibi_32` e `cozy_48`: olhos `1x2` escuros, sem branco nem sobrancelha nem boca; no máximo `1px` de bochecha.
- `studio_64`: olhos de `1x2` a `2x3`; brilho branco de `1px` só se o tom pedir. Sem boca e sem sobrancelha grossa, que viram careta nesse tamanho.
- `side_chibi_64`: cabeça grande, olhos grandes, boca de `1-2px` no máximo, contorno preto puro. O `face_side` descreve o rosto que aparece de lado nesse estilo.

### Roupas que funcionam

- Contraste de brilho entre casaco, calça e sapato: se os três forem escuros, as pernas viram um borrão e a passada some. Um casaco longo precisa de uma barra que se abre sobre o joelho da frente.
- Sem magenta nem rosa neon na roupa: o fundo `#FF00FF` come essas cores na extração. Use ciano, âmbar ou verde-limão como brilho.

## O que cada parte do prompt faz

Cada parte entrou por uma falha que aconteceu no site:

- **Conversa nova e `ref1` como Imagem 1:** com a metade anterior como Imagem 1, o site devolveu a mesma imagem duas vezes.
- **ROLE OF EACH IMAGE:** diz que a Imagem 1 é só aparência e a Imagem 2 é só pose; sem isso, o site desenha o personagem parado como no `ref1`.
- **Virar o personagem** (de lado, de costas, na diagonal): o `ref1` está de frente, e sem a ordem explícita o rosto aparece nas costas.
- **THE POSES:** a pose de cada quadro em palavras (qual pé vai à frente, quanto, e o balanço da cabeça), lida das cores dos bonecos: prata = braço e perna direitos, ardósia = esquerdos. Só com a figura, o site repetiu as poses da metade anterior.
- **Estilo do projeto:** com `pixel_estilo.json`, a luz, o contorno e a sombra saem dele em todos os prompts, e a âncora entra no `ref1` no lugar da imagem de acabamento; assim personagens e objetos do mesmo jogo combinam.
- **STRICT GRID:** o tamanho da grade e do corpo em pixels do desenho; sem isso, o personagem encolhe ou ganha detalhe mais fino que a grade.

## Quando der errado

As linhas da tabela de problemas do original (`references/prompt-templates.md` da nb3-pixel-character-craft) que valem no site grátis, mais as que o site grátis trouxe. O `check` já pega poses erradas, espelho, ordem, quadro vazio, tamanho e cópia; esta tabela é para o que só aparece no `extract` ou no olho.

| O que aparece | Como aparece | Por quê | O que fazer |
|---|---|---|---|
| Detalhe fino, mais fino que o pixel do formato (*fine/mixel sub-pixels*) | `MIXEL` na linha `grade` do `extract` (`var_score` acima de 3,0 ou `leak_pct` acima de 2,5%, os limites do original) | O site copiou o detalhe do `ref1` em vez da grade grossa dos bonecos | Gere de novo numa conversa nova: o prompt já dá a contagem de blocos do corpo e da cabeça e pede *coarse chunky virtual pixel blocks*. Nas tiras 16:9 do `studio_64`, o `extract` também tira uma cópia no pixel medido do desenho (`_autopitch.png`), como o `--auto-pitch` do original; se ela ficar melhor, `extract --auto-pitch`. No `side_chibi_64` a medida já é sempre usada. Na imagem de 8 quadros (32 e 48 px) o original não tem essa medida |
| Olhos no N ou no NE | No olho | O site copiou o rosto do `ref1` | Gere de novo; o prompt de costas já proíbe rosto |
| Cores neon comendo o fundo | Pixels faltando na roupa | Brilho magenta se mistura com o #FF00FF | Troque o brilho por ciano, âmbar ou verde-limão na ficha |
| Roupa comprida engolindo as pernas | Pés juntos num borrão escuro | Casaco, calça e sapato escuros viram uma silhueta só | Abertura na barra do casaco, sapato em cor contrastante (veja "Roupas que funcionam") |
| Metade 2 igual à metade 1 | `CÓPIA` ou `POSES` errado | O site repete a imagem anterior | Conversa nova; se não sair, o plano B do SKILL.md |
