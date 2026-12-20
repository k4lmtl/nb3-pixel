---
name: nb3-humanoid
description: Personagem humanoide em pixel art com animações de andar, correr, ficar parado e pular, gerado no site grátis do Gemini (Nano Banana) e montado numa folha para o jogo: top-down de 4 direções, isométrico de 8 ou de lado (plataforma), em 32, 48 ou 64 px. Parte de um sprite existente, de um desenho ou foto, ou só de uma descrição. Use ao criar ou animar um personagem com o Nano Banana sem pagar, ou ao continuar um começado com ele.
---

# Personagem animado no site grátis do Nano Banana

O usuário gera as imagens no site do Gemini; você entrega cada geração pronta no chat, confere cada imagem que volta e monta a folha. Tudo vem nesta pasta: os bonecos cinza (as cartas, juntas em poucas imagens que as ferramentas recortam sozinhas na primeira vez para uma pasta de cache) e as imagens de acabamento em `cards/`, as ferramentas em `tools/`. Precisa só de Python com `pillow` e `numpy`.

Ferramentas: `python <pasta desta skill>/tools/walk.py <comando>` (a pasta onde está este SKILL.md), com `--help` em cada comando. O personagem mora numa pasta (`pixel_chars/<nome>/`) com `ficha.json`, `refs/`, `raw/`, `strips/` e `out/`; o formato e a vista vêm da ficha, e os nomes dos arquivos, das ferramentas. Num projeto Godot, ponha um `.gdignore` em `pixel_chars/`.

## Limites do site, que decidem o método

- **Resolução fixa em ~1 megapixel.** O site entrega 1152×864 em `4:3` e 1344×756 em `16:9`, sem opção de 2K; escrever "2K" no prompt não muda nada, e o 2K pelo AI Studio é pago. Por isso o `studio_64` sai em **metades** de 4 quadros (`16:9`), e os formatos menores em uma carta de 8 quadros (`4:3`). O `heroic_128` fica de fora: a ~5 px por pixel do desenho, a extração falha.
- **Memória da conversa.** Na mesma conversa, ou com uma geração anterior como Imagem 1, o site devolve a imagem anterior com as mesmas poses. Toda geração vai numa **conversa nova**, e a Imagem 1 é **sempre o `ref1`**, que está parado e não tem pose para copiar.
- **Poses só pela figura não bastam.** O prompt descreve em palavras a pose de cada quadro, lida dos bonecos pela ferramenta, além de mandar a carta como Imagem 2.
- **Rosto e cabelo mudam entre gerações.** Não se gera de novo por isso: nas metades, uma cabeça só vai para os 8 quadros.

## O estilo do projeto

`pixel_estilo.json`, na pasta do jogo ou numa pasta acima, guarda o que todo personagem e objeto do projeto tem em comum: formato e vista, paleta em palavras, luz (`top-left`, `top-right`, `top`, `front`), contorno (`dark`, `black`, `selective`), tons de sombra, a paleta travada do projeto (`palette_hex`) e a imagem âncora (`anchor`, o visual aprovado). A skill nb3-objects lê o mesmo arquivo, com o mesmo código (`tools/estilo.py`). Sem estilo, tudo sai como antes.

- `walk.py style` mostra o estilo achado a partir da pasta atual (`--from <pasta>` para outra).
- `walk.py style --new <pasta do jogo> --arch <formato> --view <vista>` cria um. Edite os textos à mão depois.
- `walk.py style --from <pasta do personagem> --palette-from <ref1 aprovado>` tira do `ref1` a paleta do projeto (32 cores por padrão, `--colors`) e salva a amostra ao lado.
- `walk.py style --from <pasta do personagem> --anchor <ref1 aprovado>` marca o visual aprovado: no `ref1` dos próximos personagens, a âncora vai no lugar da imagem de acabamento, para todos saírem com o mesmo pixel, contorno e luz.

Com estilo, a ficha herda dele o formato, a vista, a paleta em palavras, a luz, o contorno e a sombra; o campo `palette` da ficha fica opcional. Na ficha, `"style": "<caminho>"` aponta para outro arquivo e `"style": "none"` desliga.

## Formatos

`walk.py formats` lista tudo. Escolha pelo jogo:

| Formato | Quadro | Vistas | Uma direção sai em |
|---|---|---|---|
| `chibi_32` | 32×32, ~1,8 cabeça | `topdown4`, `iso8` | 1 carta `4:3` de 8 quadros |
| `cozy_48` | 48×48, ~2,2 cabeças | `topdown4`, `iso8` | 1 carta `4:3` de 8 quadros |
| `studio_64` | 64×64, ~2,7 cabeças | `topdown4`, `iso8` | 2 metades `16:9` de 4 quadros |
| `side_chibi_64` | 64×64, ~1,8 cabeça | `side2` | 1 carta `16:9` de 4 quadros |

Vistas: `topdown4` gera S, E e N (o W é o espelho do E); `iso8` gera S, SE, E, NE e N (os outros três são espelhos); `side2` gera R (o L é o espelho). Ciclos: `walk`, `run` e `idle` em todas, e também `jump` no `side2`.

## Entrega de cada geração

`walk.py prompt` monta a geração inteira a partir da ficha: as imagens com legenda, o formato, onde salvar e o prompt. Passe ao usuário, sem abrir pastas nem editar texto, nesta ordem:

1. **As imagens na conversa.** Envie cada `IMAGEM` com a ferramenta de enviar arquivos ao usuário (`SendUserFile`, exibição `render`), uma chamada por imagem, na ordem em que vão no site, com a legenda que o comando dá. Sem essa ferramenta, dê o caminho completo de cada uma.
2. **O roteiro curto:** abrir uma conversa nova no site, anexar a Imagem 1 e depois a Imagem 2, escolher o `FORMATO`, colar o prompt, gerar e devolver a imagem aqui (anexada ao chat ou salva no caminho de `SALVAR COMO`).
3. **O prompt, sozinho num bloco ` ```text `**, copiado como o comando o imprime, pronto para copiar com um clique. Um bloco por geração.

Imagens que o usuário manda no chat chegam num caminho temporário: copie para o caminho de `SALVAR COMO` antes de qualquer coisa.

## Passos

0. **Conferir o ambiente**, uma vez em cada sessão nova: `walk.py doctor`. Ele olha o Python, o `pillow` e o `numpy`, a pasta de cache, os bonecos de cada formato, as imagens de acabamento e o estilo do projeto. Pronto quando sai `DOCTOR OK`; cada `FALTA` diz como resolver (em geral, `pip install pillow numpy`).
1. **Ler o projeto.** Perspectiva e número de desenhos do sprite atual, tamanho em px, tom do jogo, e se já há um `pixel_estilo.json` (`walk.py style --from <pasta do jogo>`). Pronto quando você sabe o formato, a vista, qual rosto o tom pede e se o projeto tem estilo. No primeiro personagem de um projeto sem estilo, ofereça criar um depois do `ref1` aprovado (passo 4).
2. **Ficha.** Pergunte de onde parte o personagem: **A** o sprite que o jogo já tem, **B** um desenho, rascunho ou foto do usuário, **C** só uma descrição. `walk.py new --char <pasta> --arch <formato> --view <vista>` cria a pasta e a ficha vazia; com estilo, `--arch` e `--view` vêm dele. Em A, `walk.py refs` amplia os desenhos atuais em `refs/` (`--frames` desenhos por linha; `--rows` para folhas de várias linhas); em B, copie a imagem dele para `refs/`. Preencha a ficha seguindo [PROMPTS.md](PROMPTS.md) e confirme com o usuário as cores e o rosto. Pronto quando a ficha não tem campo vazio.
3. **ref1.** `walk.py prompt --ref1 A|B|C [--source <imagem em refs/>]` e entregue. No `side_chibi_64`, além do boneco cinza vai o personagem de perfil de acabamento (ou a âncora do estilo), como última imagem, só para o pixel, o contorno e a sombra. Confira na volta com `walk.py check --ref1`: formato 1:1, fundo magenta liso, altura do formato, tamanho do pixel do desenho, nitidez e rosa na roupa (que o fundo apagaria). Pronto para mostrar quando sai `REF1 OK`; `REF1: GERAR DE NOVO` diz o motivo. No olho ficam as cores da ficha, o rosto no tom pedido e nada copiado da imagem de acabamento. Imagem errada: diga o que falhou, ajuste a ficha e entregue de novo. Pronto quando o usuário aprova o `ref1`; então ajuste a ficha ao que ele mostra (cabelo, gola, comprimento da roupa), para as próximas gerações descreverem o mesmo personagem.
4. **Paleta.** `walk.py palette` tira do `ref1` as cores do personagem (16 a 24, pelo formato), grava em `palette_hex` na ficha e salva a amostra em `out/palette.png`. Com estilo que tem paleta, as cores do personagem que já existem no projeto viram as do projeto, e a linha diz quantas são; `--own` não junta, `--only-style` usa só a paleta do projeto. Mostre a amostra: se faltar uma cor que o `ref1` tem (o olho, um detalhe pequeno), acrescente o hex à lista na ficha à mão; `--colors` muda a quantidade. No primeiro personagem do projeto, ofereça guardar o visual dele no estilo: `walk.py style --from <pasta do personagem> --palette-from <pasta do personagem>/raw/ref1.png --anchor <pasta do personagem>/raw/ref1.png` (ou `--new` antes, se não houver estilo), para os próximos personagens e os objetos seguirem o mesmo. Dali em diante o `extract` leva cada pixel à cor mais próxima da paleta, e todas as gerações saem com as mesmas cores. Pronto quando a amostra tem as cores do `ref1`.
5. **Cada geração do ciclo**, na ordem que `walk.py status --cycle <ciclo>` lista, começando pelo `walk`. Entregue com `walk.py prompt --cycle <ciclo> --step <passo>` e, na volta:
   - `walk.py check --cycle <ciclo> --step <passo> --extract` confere e, se passar, já extrai, num comando só. Pronto quando sai `CHECK OK` e, depois do `---- extract`, `ALTURAS OK`.
   - `CHECK: GERAR DE NOVO` diz o motivo e não extrai: `ERRADO` (poses de outro ciclo), `ESPELHADO` (anda para o lado oposto), `FORA DE ORDEM` (quadros deslocados ou invertidos), `QUADRO VAZIO`, `TAMANHO` (formato errado no site) ou `CÓPIA` (o site devolveu a anterior). `CHECK OK, mas olhe a imagem` extrai do mesmo jeito, mas pede o olho na tira: as pernas batem pouco com os bonecos, ou a imagem não tem a largura do site (print de tela ou imagem reduzida).
   - Antes de extrair, o snapper limpa a imagem no mesmo tamanho (`out/limpa/`): tira o fundo magenta e a franja roxa e dá a cada pixel do formato a cor que mais aparece nele, nos passos do Pixel Snapper da Sprite Fusion, com as cores da paleta da ficha (ou 16 a 24 pelo formato) e prioridade média para os escuros. A extração de sempre lê essa imagem, então a grade, os quadros, as metades e o alinhamento dos pés não mudam. `--sem-snap` extrai a imagem como veio.
   - A linha `grade` do extract mede o detalhe fino com os limites do original. Com `MIXEL`, a tira sai do mesmo jeito, mas mostre-a ao usuário antes de seguir: nas tiras 16:9 do `studio_64` sai também uma cópia no pixel medido do desenho (`_autopitch.png`); se ela ficar melhor, `extract --auto-pitch` nas duas metades da direção. Senão, gere de novo numa conversa nova ([PROMPTS.md](PROMPTS.md), "Quando der errado").
   - A linha `PALETA` do extract diz quantas cores viraram as da paleta; se avisar que muitos pixels têm cor que o `ref1` não tem, compare a roupa com o `ref1`. `walk.py extract` sozinho refaz só a extração (depois de mudar a paleta, por exemplo).
   - Olhe a tira ampliada sobre fundo escuro: direção certa (perfil para a direita no E e no R, nenhum rosto no N e no NE), roupa igual à das outras gerações.
   - Imagem errada: diga o que falhou e entregue a mesma geração de novo, numa conversa nova.
6. **Juntar as metades** (só `studio_64`). `walk.py join --dir <D>` junta as duas metades e põe a cabeça do quadro 3 da metade h0 nos 8 quadros, cada uma no lugar da cabeça daquele quadro, então a cabeça fica igual na animação inteira e o balanço segue o corpo. Só os pixels da cabeça são copiados (cabelo e pele da cabeça, separados da roupa pela cor), e só por cima: onde a cabeça copiada não tem pixel, o quadro fica como está. A mão de cada quadro (pele ligada à manga, fora do meio da cabeça) fica por cima, também quando encosta na cabeça, e nunca é apagada; só saem os restos da cabeça antiga daquele quadro que ficariam fora da cabeça nova. Se a cabeça do quadro 3 da h0 não for a melhor, `--head h1` e `--head-frame <1-4>` escolhem outra, e a escolha fica na ficha (`head_half`, `head_frame`) para as outras direções; `--head-frame 0` volta à cópia quadro a quadro da metade escolhida, e `--head none` deixa cada metade com a própria cabeça. Ajuste `face_side` na ficha para combinar. Pronto quando a tira de 8 quadros não tem emenda visível no pescoço e você mostrou o GIF dela.
7. **Folha.** `walk.py sheet`. Pronto quando passa sem pé flutuando. Se a cabeça muda mais de ~20% dos pixels por quadro, mostre o GIF e ofereça `--lock-head` (repete a mesma cabeça; deixa o movimento mais rígido, por isso fica a critério do usuário).
8. **GIFs.** `walk.py gifs`, e envie a folha e o GIF de todas as direções na conversa. Pronto quando nenhum GIF tem magenta visível.
9. **Edição à mão.** Se o usuário devolver a folha editada, `walk.py adopt --edited <imagem>`: guarda a anterior, aplica a edição na folha e nas tiras e diz se cada direção espelhada ainda é o espelho da sua. Depois refaça os GIFs.

Outro ciclo do mesmo personagem repete os passos 5 a 8 com o mesmo `ref1`, a mesma ficha e a mesma paleta. Um personagem começado antes da paleta: rode `walk.py palette` e refaça o `extract` das gerações já feitas.

## Plano B

Se a metade 2 de uma direção de frente ou de costas continuar voltando com as poses da metade 1 mesmo em conversa nova, `walk.py mirror --dir <D>` faz os quadros 5 a 8 espelhando o corpo da metade 1 e mantendo a cabeça (guarda a metade gerada com `_generated`). A luz do corpo passa a vir do outro lado. De lado e na diagonal não serve: o espelho anda para o lado oposto.
