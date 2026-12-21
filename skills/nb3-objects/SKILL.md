---
name: nb3-objects
description: Objetos e itens em pixel art para o jogo (baú, barril, tocha, poção, ícones de inventário) gerados no site grátis do Gemini (Nano Banana), vários numa imagem só, e animações curtas de um objeto (baú abrindo, tocha acesa, moeda girando). Extrai cada item no tamanho certo e com a paleta do projeto, e herda a luz, o contorno e as cores do arquivo de estilo (pixel_estilo.json) que os personagens da nb3-humanoid também usam. Use ao pedir objetos, itens, ícones ou props em pixel art com o Nano Banana sem pagar.
---

# Objetos e itens no site grátis do Nano Banana

O usuário gera as imagens no site do Gemini; você entrega cada geração pronta no chat, confere cada imagem que volta e extrai os itens. Vários objetos saem numa imagem só: cada um tem uma caixa cinza do tamanho certo numa carta, e o site desenha um objeto dentro de cada caixa. Tudo vem nesta pasta: as imagens de acabamento em `cards/style/` e as ferramentas em `tools/`. As imagens de acabamento são seis objetos de exemplo (baú, barril, tocha, vaso, caixote e poção) no nível de detalhe de cada formato (`chibi_32`, `cozy_48` e `studio_64`), nove ícones de inventário (`icones.png`) e, para a vista de lado, um personagem de perfil (`side_chibi_64`). Precisa só de Python com `pillow` e `numpy`.

Ferramentas: `python <pasta desta skill>/tools/obj.py <comando>` (a pasta onde está este SKILL.md), com `--help` em cada comando. Um grupo de objetos mora numa pasta (`pixel_objetos/<grupo>/`) com `ficha.json`, `plan.json`, `cards/`, `raw/`, `items/`, `anims/`, `refs/` e `out/`; os nomes dos arquivos vêm das ferramentas. Num projeto Godot, ponha um `.gdignore` em `pixel_objetos/`.

## Limites do site, que decidem o método

- **Resolução fixa em ~1 megapixel.** O site entrega 1152×864 em `4:3` e 1344×756 em `16:9`. A grade da carta é escolhida para cada pixel do desenho ter 7 a 10 pixels da imagem; mais fino que isso, a extração falha. Por isso cabem no máximo **12 itens** e **6 quadros** de animação por geração, e um grupo grande vira várias folhas (`f1`, `f2`...).
- **Memória da conversa.** Na mesma conversa o site devolve a imagem anterior. Toda geração vai numa **conversa nova**.
- **Tamanho só por palavras não basta.** A carta dá o tamanho e o lugar de cada objeto, e o prompt repete em palavras o que vai em cada caixa, da esquerda para a direita.
- **O site pode desenhar a caixa ou o xadrez.** O `check` pega isso (`CAIXA CINZA`). Se acontecer duas vezes, `obj.py plan --plain` refaz as cartas com caixas lisas.

## Formatos e grades

O `plan` escolhe sozinho a grade mais grossa em que os itens cabem:

| Formato do site | Grades (blocos) | Pixels da imagem por bloco |
|---|---|---|
| `4:3` | 120×90, 144×108, 160×120 | 9,6 / 8,0 / 7,2 |
| `16:9` | 128×72, 160×90, 192×108 | 10,5 / 8,4 / 7,0 |

Cada item tem `w` e `h` em pixels do jogo, de 4 a 96. O tamanho vem do jogo: um objeto de chão de 1 tile tem o tamanho do tile (o `new` mostra o tile do estilo, se tiver); um objeto ao lado do personagem segue a altura dele no formato (32, 48 ou 64). Ícones de inventário costumam ser 16×16 ou 24×24.

## O estilo do projeto

`pixel_estilo.json`, na pasta do jogo ou numa pasta acima, guarda o que todo personagem e objeto do projeto tem em comum: formato e vista dos personagens, tile, paleta em palavras, luz (`top-left`, `top-right`, `top`, `front`), contorno (`dark`, `black`, `selective`), tons de sombra (2 a 5), a paleta travada (`palette_hex`) e a imagem âncora (`anchor`, o visual aprovado). A nb3-humanoid lê o mesmo arquivo, com o mesmo código (`tools/estilo.py`).

- `obj.py style` mostra o estilo achado a partir da pasta atual.
- `obj.py style --new <pasta> --arch <formato> --view <vista>` cria um. Edite os textos à mão depois.
- `obj.py style --palette-from <imagem>` tira dela a paleta do projeto (32 cores por padrão, `--colors`) e salva a amostra ao lado.
- `obj.py style --anchor <imagem>` marca o visual aprovado (um `ref1` ou uma folha de objetos aprovada); dali em diante ela é a Imagem 1 no lugar da imagem de acabamento.

Sem âncora, a Imagem 1 é a imagem de acabamento: a de ícones num grupo de ícones (`kind: icone`); nos objetos de cima, a folha de objetos de exemplo (`cards/style/objetos_exemplo.png`), desenhada pelo site sobre uma carta de objetos e guardada como ele desenhou, sem mexer nos pixels (como a folha de poses da nb3-humanoid), para todas as folhas saírem no mesmo pixel e com o mesmo acabamento dela; sem ela, a do formato da ficha (`arch`), que mostra o nível de detalhe e o contorno daquele tamanho. No `side_chibi_64` ela é o personagem de perfil, que dá o contorno preto e o pixel grande da vista de lado. O prompt manda não copiar nada do que ela mostra.

Na ficha, `"style": "<caminho>"` aponta para outro arquivo e `"style": "none"` desliga. Sem estilo, tudo funciona com os padrões (luz de cima à esquerda, contorno escuro, 3 tons).

## Entrega de cada geração

`obj.py prompt --set <pasta> --gen <geração>` monta a geração inteira: as imagens com legenda, o formato, onde salvar e o prompt. Passe ao usuário, sem abrir pastas nem editar texto, nesta ordem:

1. **As imagens na conversa.** Envie cada `IMAGEM` com a ferramenta de enviar arquivos ao usuário (`SendUserFile`, exibição `render`), uma chamada por imagem, na ordem em que vão no site, com a legenda que o comando dá. Sem essa ferramenta, dê o caminho completo de cada uma.
2. **O roteiro curto:** abrir uma conversa nova no site, anexar a Imagem 1 e depois a Imagem 2, escolher o `FORMATO`, colar o prompt, gerar e devolver a imagem aqui (anexada ao chat ou salva no caminho de `SALVAR COMO`).
3. **O prompt, sozinho num bloco ` ```text `**, copiado como o comando o imprime, pronto para copiar com um clique. Um bloco por geração.

Imagens que o usuário manda no chat chegam num caminho temporário: copie para o caminho de `SALVAR COMO` antes de qualquer coisa.

## Passos

0. **Conferir o ambiente**, uma vez em cada sessão nova: `obj.py doctor`. Ele olha o Python, o `pillow` e o `numpy`, as imagens de acabamento, as ferramentas e o estilo do projeto. Pronto quando sai `DOCTOR OK`; cada `FALTA` diz como resolver (em geral, `pip install pillow numpy`).
1. **Ler o projeto.** Vista dos personagens, tamanho do tile, altura do personagem em px, tom do jogo, e se já há um `pixel_estilo.json` (`obj.py style --from <pasta do jogo>`). Pronto quando você sabe a vista, os tamanhos e o estilo.
2. **Estilo** (uma vez por projeto). Sem arquivo de estilo, ofereça criar com `obj.py style --new <pasta do jogo>`, preenchido com o que o jogo e os personagens já têm (paleta, luz, contorno). Com um personagem da nb3-humanoid já aprovado, `--palette-from` no `ref1` dele e `--anchor` no mesmo `ref1`. Pronto quando `obj.py style` mostra o estilo sem problema, ou o usuário prefere seguir sem.
3. **Ficha.** `obj.py new --set pixel_objetos/<grupo> --kind objeto|icone` cria a ficha (vista e formato vêm do estilo; `--view` e `--arch` mudam). Liste os itens com o usuário e preencha seguindo [PROMPTS.md](PROMPTS.md): `id`, `what` e o tamanho de cada um, e as animações. `obj.py templates` lista os modelos de animação. Pronto quando a ficha não tem campo vazio e o usuário confirmou a lista e os tamanhos.
4. **Plano.** `obj.py plan --set <pasta>` divide os itens em folhas, uma geração por animação, e desenha as cartas em `cards/`. Mostre a carta da primeira folha. Pronto quando o plano passa sem erro (um item que não cabe diz o tamanho máximo).
5. **Cada geração**, na ordem do `plan` (as folhas de itens antes das animações, para a animação partir do item aprovado). Entregue com `obj.py prompt --gen <geração>` e, na volta:
   - `obj.py check --gen <geração> --extract` confere e, se passar, já extrai, num comando só. Pronto quando sai `CHECK OK` e, depois do `---- extract`, `EXTRACT OK`. `CHECK: GERAR DE NOVO` diz o motivo e não extrai: `TAMANHO` (formato errado no site), `FUNDO` (fundo não é magenta liso), `GRADE` só com `--escala 1` (detalhe mais fino que a grade), `VAZIO` (caixa sem objeto), `CAIXA CINZA` (o site desenhou a caixa ou o xadrez), `SAIU DA CAIXA` (objeto cortado ou fora do lugar), `QUADROS IGUAIS` (a animação não mexe) ou `CÓPIA` (o site devolveu uma imagem anterior). As notas (`PEQUENO`, `GRADE GROSSA`, largura do site) extraem do mesmo jeito, mas pedem o olho na prévia. `GRADE (pixel fino)` também extrai: o site desenhou com pixel menor que o da folha (com objetos pequenos ele costuma desenhar a uns 5 px por pixel, a folha pede uns 10), e o `extract` tira no pixel do desenho, como o `--auto-pitch` do original, pelo snapper: os itens saem 2x maiores que a ficha, com o detalhe, e a linha de cada item diz o tamanho final. Mostre a prévia e diga isso ao usuário: no jogo, eles vão com escala 1/2 para ocupar o mesmo espaço, com pixel mais fino que o resto; para itens no tamanho da ficha, gere de novo numa conversa nova, ou `--escala 1` força a grade da folha, com borrão. Use a mesma escala em todas as folhas do grupo: o `extract` avisa quando uma folha sai em outra. Toda extração passa pelo snapper, que tira o fundo magenta e a franja roxa e dá a cada pixel a cor que mais aparece nele (`out/<geração>_limpa.png`). Na grade da ficha (e nas animações), a imagem limpa tem o mesmo tamanho e a extração de sempre lê ela, então os itens saem no tamanho da caixa e os quadros alinhados. `--sem-snap` extrai a imagem como veio. No caso de pixel fino, o `extract` recorta os itens da folha limpa pelo snapper, no pixel que ele achou: ele tira o fundo magenta e a franja roxa e limpa a imagem nos quatro passos do Pixel Snapper da Sprite Fusion (quantizar as cores, perfis de borda, cortes da grade, reamostragem pela cor que mais aparece em cada pixel, sem prioridade para os escuros, para o contorno ficar como o site desenhou). Os itens saem no mesmo tamanho, mais limpos e com no máximo 16 cores (`--cores`), e a folha limpa inteira fica em `out/<geração>_snap.png`. `--sem-snap` volta à extração anterior; `--snap` usa o snapper também numa folha sem pixel fino; `--escuros media` ou `forte` dá prioridade aos pixels escuros no voto (o contorno engrossa); `--passos` grava `out/<geração>_snap_passos.png` com os quatro passos em volta do primeiro item. Uma folha extraída pelo snapper faz o `pick` usar o snapper também, com as cores da imagem atual da folha.
   - O que o extract grava: cada item vai para `items/<id>.png` no tamanho da caixa, apoiado embaixo (objetos) ou centrado (ícones); cada animação vai para `anims/<id>.png` (tira), `.gif` e `.json` (tamanho do quadro, quadros, ms, repete). Um item maior que a caixa é avisado. `obj.py extract --gen <geração>` sozinho refaz só a extração (depois da paleta, por exemplo).
   - Olhe a prévia ampliada em `out/<geração>_preview.png` sobre fundo escuro: cada objeto é o pedido, na vista do jogo, sem chão nem sombra, com a luz do estilo.
   - Imagem errada: diga o que falhou e entregue a mesma geração de novo, numa conversa nova. Para gerar de novo uma folha já extraída, `obj.py plan --redo <geração>`: a imagem anterior fica guardada em `raw/` como `<geração>_tentativa<N>.png`, com N seguindo a última tentativa. Quando cada tentativa acerta itens diferentes, não é preciso gerar tudo de novo: `obj.py pick --gen <geração> --item <id> --from <N>` troca só aquele item em `items/` pelo da tentativa N (ou `--from atual`, ou o nome do arquivo em `raw/`), na mesma escala e com a mesma paleta dos outros itens, e refaz a prévia da folha; `--item` repete para mais de um. Sem `--from`, `pick` lista as tentativas e de onde veio cada item. Um `extract` da folha inteira depois disso volta todos os itens à imagem atual e avisa qual tinha vindo de outra.
6. **Paleta.** Depois da primeira folha aprovada, `obj.py palette --gen f1` tira as cores dela, junta com a paleta do projeto e grava em `palette_hex` na ficha; a amostra fica em `out/palette.png`. Mostre a amostra. `--add` soma as cores de outra folha; `--own` não junta com o projeto. Refaça o `extract` da `f1` para levar os itens à paleta travada. Pronto quando a amostra tem as cores dos objetos.
7. **Entregar.** Envie a prévia de cada folha e o GIF de cada animação na conversa e diga onde estão os arquivos. `obj.py status --set <pasta>` resume o que falta. Pronto quando toda geração do plano está extraída.

Itens novos num grupo já começado: acrescente na ficha e rode o `plan` de novo. As folhas já geradas ficam como estão; os itens novos vão para folhas novas. Mudar o tamanho de um item já gerado exige `--redo` da folha dele.
