---
name: nb3-objects-beta
description: Objetos e itens em pixel art para o jogo (baú, barril, tocha, poção, ícones de inventário) gerados no site grátis do Gemini (Nano Banana), vários numa imagem só, e animações de 8 quadros de um objeto (baú abrindo, tocha acesa, porta, moeda girando, brilho, alavanca) com manequins cinza como guia, em 32, 48, 64 ou 128 px. Extrai cada item no tamanho certo e com a paleta do projeto, e herda a luz, o contorno e as cores do arquivo de estilo (pixel_estilo.json) que os personagens da nb3-humanoid também usam. Use ao pedir objetos, itens, ícones ou props em pixel art com o Nano Banana sem pagar.
---

# Objetos e itens no site grátis do Nano Banana

O usuário gera as imagens no site do Gemini; você entrega cada geração pronta no chat, confere cada imagem que volta e extrai os itens. Vários objetos saem numa imagem só: cada um tem uma caixa cinza do tamanho certo numa carta, e o site desenha um objeto dentro de cada caixa. A animação de um objeto parte dessa folha e de manequins cinza com a pose de cada quadro.

Os quatro passos, os mesmos das outras skills nb3:

1. **A folha dos objetos.** O usuário vê a folha de referência, recebe a carta de caixas e o prompt, e o site desenha a folha dele.
2. **A animação.** A folha aprovada, inteira, mais os manequins dos 8 quadros e o prompt. Se os 8 não couberem numa imagem, vão em metades: aqui, os quadros 1 a 4.
3. **A metade 2,** só quando houver: a mesma folha, os manequins dos quadros 5 a 8 e o prompt, em outra conversa.
4. **A montagem.** A ferramenta recorta os quadros, confere cada um com o manequim dele e monta a tira e o GIF.

Tudo vem nesta pasta: as imagens de acabamento em `cards/style/` e as ferramentas em `tools/`. As imagens de acabamento são seis objetos de exemplo (baú, barril, tocha, vaso, caixote e poção) no nível de detalhe de cada formato (`chibi_32`, `cozy_48` e `studio_64`), as folhas de referência (`objetos_de_frente.png`, seis objetos no tamanho do `heroic_128`, e `objetos_de_frente_32_48_64.png`, nove nos outros três), nove ícones de inventário (`icones.png`) e, para a vista de lado, um personagem de perfil (`lado.png`, para os projetos com `arch` `side_chibi_64`). Em `cards/exemplos/bau_abrindo/` está uma animação completa: a ficha, os manequins, o prompt e o resultado; em `cards/exemplos/moeda_girando/`, uma que se fechou com uma imagem para acabar (`guia.png`). Precisa só de Python com `pillow` e `numpy`.

Ferramentas: `python <pasta desta skill>/tools/obj.py <comando>` (a pasta onde está este SKILL.md), com `--help` em cada comando. Um grupo de objetos mora numa pasta (`pixel_objetos/<grupo>/`) com `ficha.json`, `plan.json`, `cards/`, `raw/`, `items/`, `entrega/` (a folha de objetos final), `anims/`, `refs/` e `out/`; os nomes dos arquivos vêm das ferramentas. Num projeto Godot, ponha um `.gdignore` em `pixel_objetos/`.

## Os quatro tamanhos

O tamanho do grupo é o do personagem no jogo: 32, 48, 64 ou 128 (`chibi_32`, `cozy_48`, `studio_64` e `heroic_128` na nb3-humanoid). `obj.py new --size 48` cria o grupo nesse tamanho; com um `pixel_estilo.json`, ele vem do estilo. O que muda com ele:

| | 32 | 48 | 64 | 128 |
|---|---|---|---|---|
| Altura do personagem | ~24 | ~36 | ~57 | ~90 |
| Baú fechado | 24×20 | 30×25 | 36×30 | 43×36 |
| Barril | 18×24 | 22×30 | 26×35 | 31×42 |
| Tocha | 9×27 | 11×33 | 13×39 | 15×47 |
| Porta | 22×32 | 30×46 | 42×62 | 56×104 |
| Grade da folha de 6 objetos (px da imagem por pixel) | 120×90 (9,6) | 120×90 (9,6) | 120×90 (9,6) | 144×108 (8) |
| Grade do baú abrindo | 160×90 (8,4) | 160×90 (8,4) | 256×144 (5,25) | 256×144 (5,25) |
| Imagens do baú abrindo | 1 | 1 | 1 | 1 |

- **As medidas.** `obj.py sizes` mostra a tabela inteira. Um item da ficha pode trazer `"porte": "bau"` no lugar de `w` e `h`, e a medida vem do tamanho do grupo. São medidas de partida: o que o usuário pedir vale mais, e um item pode ter de 4 a 128 px.
- **O detalhe.** Quanto menor o objeto, menos cabe: em 32, um baú tem 2 tábuas, a borda e o fecho. Escreva no `what` só isso.
- **O arquivo final.** Além de `items/` e `anims/`, com o desenho justo, o `extract` grava cada item e cada animação no quadro do jogo, em `entrega/quadros_<tamanho>/`: 32×32, 48×48, 64×64 ou 128×128, no meio e apoiado na borda de baixo (ícones, centrados). Um desenho maior que o quadro ocupa 2 ou mais, e a ferramenta avisa. O desenho não é encolhido nem ampliado. É essa pasta que vai para o jogo.
- **A referência.** Na vista de cima, `objetos_de_frente_32_48_64.png` mostra um baú, um vaso e uma poção em cada um dos três tamanhos menores (o marrom, o vaso laranja e a poção vermelha são os de 64; o vermelho, o vaso azul e a poção amarela, os de 48; o verde, o vaso creme e a poção verde, os de 32), e `objetos_de_frente.png` é a do 128. As folhas `chibi_32`, `cozy_48` e `studio_64` mostram o baú e o caixote com a quina para a frente, e só servem para o `iso8`.

## Limites do site, que decidem o método

- **Resolução fixa em ~1 megapixel.** O site entrega 1152×864 em `4:3` e 1344×756 em `16:9`. A grade da carta é escolhida para cada pixel do desenho ter 7 a 10 pixels da imagem; mais fino que isso, a extração falha. Por isso cabem no máximo **12 itens** por geração, e um grupo grande vira várias folhas (`f1`, `f2`...). As animações com manequim usam `16:9` e a grade mais grossa em que os 8 quadros cabem: 160×90 (8,4 px por pixel do desenho) ou 256×144 (5,25 px, o pixel em que o site já desenha). Um item grande demais para as grades das folhas, até 128×128, também vai na de 256×144.
- **Memória da conversa.** Na mesma conversa o site devolve a imagem anterior. Toda geração vai numa **conversa nova**.
- **Tamanho só por palavras não basta.** A carta dá o tamanho e o lugar de cada objeto, e o prompt repete em palavras o que vai em cada caixa, da esquerda para a direita.
- **O site pode desenhar a caixa ou o xadrez.** O `check` pega isso (`CAIXA CINZA`). Se acontecer duas vezes, `obj.py plan --plain` refaz as cartas com caixas lisas.

- **A animação parte da folha inteira e de manequins.** A Imagem 1 é a folha de objetos aprovada, inteira, levada à grade dos manequins: cada pixel do desenho continua um pixel, só a tela em volta muda. A Imagem 2 são os manequins, feitos por código em `tools/manequins.py`, com um tom para cada parte (a tampa, o corpo, o avesso da tampa) e um xadrez de 1 bloco como régua nas partes claras. O prompt diz qual objeto da folha animar, a conta de blocos, o que acontece em cada quadro e o que não muda. Só o item recortado ficou como plano B (`obj.py prompt --gen <animação> --imagem1 recorte`), para quando o site copiar a folha ou animar o item errado.
- **Uma imagem ou metades.** O padrão são os 8 quadros numa imagem só, em 2 fileiras de 4, com pelo menos 8 pixels de magenta entre os vizinhos. A ferramenta escolhe a grade e divide sozinha, pelo tamanho do quadro:

| Quadro, com o movimento | Grade | Imagens | Em cada uma |
|---|---|---|---|
| até 32×37 | 160×90 | 1 | 8 quadros, 2 fileiras de 4 |
| até 56×64 | 256×144 | 1 | 8 quadros, 2 fileiras de 4 |
| até 56×136 | 256×144 | 2 metades | 4 quadros lado a lado |
| até 120×64 | 256×144 | 2 metades | 4 quadros, 2 fileiras de 2 |
| até 120×136 | 256×144 | 4 partes | 2 quadros lado a lado |

  A folha aprovada também precisa caber na grade, porque vai inteira na Imagem 1; se ela não couber na de 160×90, a animação usa a de 256×144. Se o site desenhar um objeto pequeno com detalhe mais fino que o pedido (`GRADE`), ponha `"fina": true` na animação e refaça o plano: ela vai para a grade de 256×144.

- **O site pode desenhar em outro pixel.** Uma folha pedida em blocos de 8 px já voltou em blocos de 9 px exatos. O `check` e o `extract` medem o bloco da imagem e leem a folha nele, então os itens saem no tamanho em que foram desenhados, um pouco menores ou maiores que a ficha; a linha `GRADE` diz quanto. Numa animação, a leitura também segue o bloco desenhado, até 15% de diferença; aí compare o tamanho dos quadros com o do item.
- **O que já foi testado com imagem real.** As folhas de objetos e de ícones, a extração, e o baú abrindo: os 8 quadros numa imagem só, a partir de uma folha de seis objetos do `heroic_128`, voltaram certos na primeira geração (23/12/2026). No mesmo dia, uma folha com nove objetos em 32, 48 e 64 voltou certa (blocos de 9 px no lugar de 9,6), e o baú abriu certo na primeira em 32 (25×22) e em 48 (32×26), na grade de 160×90. Em 64 (38×31, na de 256×144) o corpo e o pixel saíram certos, mas o fecho, com um cadeado pendurado, pulou para cima da tampa no quadro 6, e os quadros 6 a 8 saíram até 11 px mais altos que o manequim. Por isso o pedido do baú ganhou a linha `HEIGHT LIMIT`, e a `aparencia` daquele baú, o cadeado preso ao corpo: refeito com os dois, o de 64 voltou certo na primeira, no máximo 1 px mais alto que o manequim. Os baús de 32, 48 e 128 (o do `cards/exemplos`) são de antes dessa linha. A tocha acesa, tirada da folha do `heroic_128` (15×45), também voltou certa na primeira: 8 quadros em ciclo, o suporte igual em todos e a altura da chama igual à dos manequins. A moeda girando, tirada dos ícones (25×26), acertou a forma, o tamanho e o giro na primeira, mas pediu mais duas gerações (24/12/2026): o contorno mudava de cor entre os quadros, a luz virou de lado nos quadros 6 a 8, e as manchas claras do aro da moeda original apareceram em todos. O pedido de agora já leva essas três lições (o contorno por extenso, a luz marcada no manequim, o aro limpo), mas ainda não foi gerado de uma vez só; o que fechou a moeda foi a imagem para acabar, no passo 5. **Sem imagem real ainda:** os outros três modelos (porta, brilho e alavanca) em qualquer tamanho, a moeda com menos de 25 px, o fogo em 32, 48 e 64 e em outro objeto que não uma tocha, um item com mais de 96 px, as metades e as partes, e as animações nas vistas `iso8` e `side2`. Diga isso ao usuário na primeira geração desses casos e olhe a imagem com cuidado.

## Formatos e grades

O `plan` escolhe sozinho a grade mais grossa em que os itens cabem:

| Formato do site | Grades (blocos) | Pixels da imagem por bloco |
|---|---|---|
| `4:3` | 120×90, 144×108, 160×120 | 9,6 / 8,0 / 7,2 |
| `16:9` | 128×72, 160×90, 192×108 | 10,5 / 8,4 / 7,0 |

Cada item tem `w` e `h` em pixels do jogo, de 4 a 128, ou um `porte` da tabela de `obj.py sizes`. O tamanho vem do jogo: um objeto de chão de 1 tile tem o tamanho do tile (o `new` mostra o tile do estilo, se tiver); um objeto ao lado do personagem segue a altura dele no formato (32, 48, 64 ou, no `heroic_128`, uns 90). Ícones de inventário costumam ser 16×16 ou 24×24.

A tabela é das folhas; só um item que não cabe em nenhuma delas leva a folha para a grade de 256×144 em `16:9`.

Um objeto precisa só da vista do jogo. As 4 vistas (diagonal, frente, costas e lado) fazem sentido para o que o jogador vê de vários lados ou que gira no mundo, como uma carroça, uma cadeira ou uma estátua. Aí, só se o usuário quiser, faça uma folha com o mesmo objeto em 4 caixas e diga a vista de cada uma no `what`. Essa folha ainda não foi testada.

## O estilo do projeto

`pixel_estilo.json`, na pasta do jogo ou numa pasta acima, guarda o que todo personagem e objeto do projeto tem em comum: formato e vista dos personagens, tile, paleta em palavras, luz (`top-left`, `top-right`, `top`, `front`), contorno (`dark`, `black`, `selective`), tons de sombra (2 a 5), a paleta travada (`palette_hex`) e a imagem âncora (`anchor`, o visual aprovado). A nb3-humanoid lê o mesmo arquivo, com o mesmo código (`tools/estilo.py`).

- `obj.py style` mostra o estilo achado a partir da pasta atual.
- `obj.py style --new <pasta> --arch <formato> --view <vista>` cria um. Edite os textos à mão depois.
- `obj.py style --palette-from <imagem>` tira dela a paleta do projeto (32 cores por padrão, `--colors`) e salva a amostra ao lado.
- `obj.py style --anchor <imagem>` marca o visual aprovado (um `ref1` ou uma folha de objetos aprovada); dali em diante ela é a Imagem 1 no lugar da imagem de acabamento.

Sem âncora, a Imagem 1 é a imagem de acabamento: a de ícones num grupo de ícones (`kind: icone`); nos objetos de cima, um personagem de exemplo que a ferramenta desenha no pixel exato da grade daquela carta (`cards/acabamento_<grade>.png`, feito de `cards/style/pixel_certo.png`), para o site travar o tamanho do pixel e os poucos tons; antes ia uma folha de objetos de pixel fino (`objetos_exemplo.png`), e o site desenhava 2 vezes mais fino que o pedido. Um grupo que já tem folha extraída nesse pixel fino continua com a folha antiga, para os itens novos combinarem com os prontos. Na vista de lado vai a do formato da ficha (`arch`), que mostra o nível de detalhe e o contorno daquele tamanho. No `side_chibi_64` (o nome do detalhe dos jogos de lado no arquivo de estilo) ela é um personagem de perfil, `lado.png`, que dá o contorno escuro e o pixel grande; na vista de lado a extração fecha o contorno em preto. O prompt manda não copiar nada do que ela mostra.

Na ficha, `"style": "<caminho>"` aponta para outro arquivo e `"style": "none"` desliga. Sem estilo, tudo funciona com os padrões (luz de cima à esquerda, contorno escuro, 3 tons).

## Entrega de cada geração

`obj.py prompt --set <pasta> --gen <geração>` monta a geração inteira: as imagens com legenda, o formato, onde salvar e o prompt. Passe ao usuário, sem abrir pastas nem editar texto, nesta ordem:

1. **As imagens na conversa.** Envie cada `IMAGEM` com a ferramenta de enviar arquivos ao usuário (`SendUserFile`, exibição `render`), uma chamada por imagem, na ordem em que vão no site, com a legenda que o comando dá. Sem essa ferramenta, dê o caminho completo de cada uma.
2. **O roteiro curto:** abrir uma conversa nova no site, anexar a Imagem 1 e depois a Imagem 2, escolher o `FORMATO` (`4:3` ou `16:9`; as animações com manequim são `16:9`), colar o prompt, gerar e devolver a imagem aqui (anexada ao chat ou salva no caminho de `SALVAR COMO`).
3. **O prompt, sozinho num bloco ` ```text `**, copiado como o comando o imprime, pronto para copiar com um clique. Um bloco por geração.

Imagens que o usuário manda no chat chegam num caminho temporário: copie para o caminho de `SALVAR COMO` antes de qualquer coisa.

## Passos

0. **Conferir o ambiente**, uma vez em cada sessão nova: `obj.py doctor`. Ele olha o Python, o `pillow` e o `numpy`, as imagens de acabamento, as ferramentas e o estilo do projeto. Pronto quando sai `DOCTOR OK`; cada `FALTA` diz como resolver (em geral, `pip install pillow numpy`).
1. **Ler o projeto.** Vista dos personagens, tamanho do tile, altura do personagem em px, tom do jogo, e se já há um `pixel_estilo.json` (`obj.py style --from <pasta do jogo>`). Se o projeto tem `docs/art-bible.md` com a seção `Conjunto nb3`, leia essa seção e as Lições, e use o que já está decidido ali em vez de perguntar; sem ela, nada muda. Mostre ao usuário a imagem de referência (o `new` diz qual: `cards/style/objetos_de_frente_32_48_64.png` ou `objetos_de_frente.png` nas vistas de cima; `icones.png` num grupo de ícones; seis objetos com a quina para a frente no `iso8`) como exemplo do que ele vai criar. Os objetos são os dele. Pronto quando você sabe a vista, os tamanhos e o estilo.
2. **Estilo** (uma vez por projeto). Sem arquivo de estilo, ofereça criar com `obj.py style --new <pasta do jogo>`, preenchido com o que o jogo e os personagens já têm (paleta, luz, contorno). Com um personagem da nb3-humanoid já aprovado, `--palette-from` no `ref1` dele e `--anchor` no mesmo `ref1`. Pronto quando `obj.py style` mostra o estilo sem problema, ou o usuário prefere seguir sem.
3. **Ficha.** `obj.py new --set pixel_objetos/<grupo> --kind objeto|icone` cria a ficha (vista e tamanho vêm do estilo; `--view` e `--size 32|48|64|128` mudam). Sem estilo, pergunte o tamanho se o projeto não o mostrar. Liste os itens com o usuário e preencha seguindo [PROMPTS.md](PROMPTS.md): `id`, `what` e o tamanho de cada um, e as animações. `obj.py templates` lista os modelos de animação, e `obj.py mannequin --template bau --size 43x36 --out <pasta>` mostra o movimento em GIF antes de gastar uma geração. Pronto quando a ficha não tem campo vazio e o usuário confirmou a lista e os tamanhos.
4. **Plano.** `obj.py plan --set <pasta>` divide os itens em folhas, põe cada animação em uma imagem (ou em partes, `<id>_p1`, `<id>_p2`), e desenha as cartas e os manequins em `cards/`. Antes da folha extraída, os manequins usam o tamanho da ficha; depois, o tamanho e a silhueta do objeto como o site o desenhou. Mostre a carta da primeira folha. Pronto quando o plano passa sem erro (um item que não cabe diz o tamanho máximo).
5. **Cada geração**, na ordem do `plan` (as folhas de itens antes das animações, porque a animação parte da folha aprovada, passo 6). Entregue com `obj.py prompt --gen <geração>` e, na volta:
   - `obj.py check --gen <geração> --extract` confere e, se passar, já extrai, num comando só. Pronto quando sai `CHECK OK` e, depois do `---- extract`, `EXTRACT OK`. `CHECK: GERAR DE NOVO` diz o motivo e não extrai: `TAMANHO` (formato errado no site), `FUNDO` (fundo não é magenta liso), `GRADE` só com `--escala 1` (detalhe mais fino que a grade), `VAZIO` (caixa sem objeto), `CAIXA CINZA` (o site desenhou a caixa ou o xadrez), `SAIU DA CAIXA` (objeto cortado ou fora do lugar), `MANEQUIM` (sobrou cinza dos manequins), `QUADROS IGUAIS` (a animação não mexe) ou `CÓPIA` (o site devolveu uma imagem anterior). As notas (`PEQUENO`, `GRADE GROSSA`, largura do site) extraem do mesmo jeito, mas pedem o olho na prévia. `GRADE (pixel fino)` também extrai: o site desenhou com pixel menor que o da folha (com objetos pequenos ele costuma desenhar a uns 5 px por pixel, a folha pede uns 10), e o `extract` tira no pixel do desenho, como o `--auto-pitch` do original, pelo snapper: os itens saem 2x maiores que a ficha, com o detalhe, e a linha de cada item diz o tamanho final. Mostre a prévia e diga isso ao usuário: no jogo, eles vão com escala 1/2 para ocupar o mesmo espaço, com pixel mais fino que o resto; para itens no tamanho da ficha, gere de novo numa conversa nova, ou `--escala 1` força a grade da folha, com borrão. Use a mesma escala em todas as folhas do grupo: o `extract` avisa quando uma folha sai em outra. Toda extração passa pelo snapper, que tira o fundo magenta e a franja roxa e dá a cada pixel a cor que mais aparece nele (`out/<geração>_limpa.png`). Na grade da ficha (e nas animações), a imagem limpa tem o mesmo tamanho e a extração de sempre lê ela, então os itens saem no tamanho da caixa e os quadros alinhados. A troca do arroxeado pelo contorno só vale para o pixel que encosta no fundo: uma cor vinho ou rosada, dentro do desenho, fica como está. Um rosa muito perto do magenta ainda pode sair escuro ou virar buraco, então compare os detalhes pequenos, como um olho, com a imagem do site. `--sem-snap` extrai a imagem como veio. No caso de pixel fino, o `extract` recorta os itens da folha limpa pelo snapper, no pixel que ele achou: ele tira o fundo magenta e a franja roxa e limpa a imagem nos quatro passos do Pixel Snapper da Sprite Fusion (quantizar as cores, perfis de borda, cortes da grade, reamostragem pela cor que mais aparece em cada pixel, sem prioridade para os escuros, para o contorno ficar como o site desenhou). Os itens saem no mesmo tamanho, mais limpos e com no máximo 16 cores, ou 40 num grupo com tamanho, para um tom de um objeto não ir parar em outro (`--cores` muda), e a folha limpa inteira fica em `out/<geração>_snap.png`. `--sem-snap` volta à extração anterior; `--snap` usa o snapper também numa folha sem pixel fino; `--escuros media` ou `forte` dá prioridade aos pixels escuros no voto (o contorno engrossa); `--passos` grava `out/<geração>_snap_passos.png` com os quatro passos em volta do primeiro item. Uma folha extraída pelo snapper faz o `pick` usar o snapper também, com as cores da imagem atual da folha. A linha `contorno: N pixels da borda...` conta os pixels do contorno que estavam misturados com o magenta e ficaram no desenho; se ela disser que ainda faltam, compare a borda com a imagem do site, ampliada.
   - **Numa animação com manequim**, o `check` ainda compara cada quadro com o manequim dele: a altura, a ordem (`ORDEM`) e a parte que não se mexe (`DESTOA`, com o quadro). São avisos: olhe a prévia ampliada. Um quadro que destoa mesmo se corrige no site, na **mesma conversa**: diga qual quadro mudar, o que está errado, de qual quadro copiar a parte parada e que o resto não muda. Depois guarde a imagem antiga com outro nome e refaça `check --extract`.
   - **Imagem para acabar.** Quando o mesmo defeito volta, ou vem da própria Imagem 1, não adianta só proibir no texto: o site copia o que vê. Monte uma imagem só, na mesma grade, em que o que saiu certo fica como o site desenhou e o que saiu errado volta a ser manequim cinza, e peça para acabar, numa conversa nova. O texto diz quais quadros estão prontos, qual deles é o modelo, o que cada tom de cinza vira e o que não pode voltar. Foi assim que a moeda ficou certa: `cards/exemplos/moeda_girando/` tem a imagem (`guia.png`), o pedido e o resultado. Essa imagem é só um guia: o quadro final é sempre o que o site devolve.
   - O que o extract faz numa animação com manequim: lê 1 pixel por bloco, tira o fundo, troca o arroxeado da borda pela cor mais escura do desenho (na chama do `fogo`, que não tem contorno escuro, pela cor viva do vizinho), alinha os quadros inteiros pela base e usa a mesma tabela de cores nos 8 (a paleta da ficha, ou 48 cores do próprio desenho), para a parte parada não piscar. Em partes, a tira só sai quando todas voltarem.
   - O que o extract grava: cada item vai para `items/<id>.png` no tamanho da caixa, apoiado embaixo (objetos) ou centrado (ícones); cada animação vai para `anims/<id>.png` (tira), `.gif` e `.json` (tamanho do quadro, quadros, ms, repete), e uma que não repete ganha também `anims/<id>_ida_e_volta.gif`, que mostra os mesmos quadros de trás para a frente: é assim que o jogo fecha o baú ou a porta, sem outra geração. As cópias no quadro do jogo vão para `entrega/quadros_<tamanho>/`. Um item maior que a caixa é avisado. `obj.py extract --gen <geração>` sozinho refaz só a extração (depois da paleta, por exemplo).
   - Olhe a prévia ampliada em `out/<geração>_preview.png` sobre fundo escuro: cada objeto é o pedido, na vista do jogo, sem chão nem sombra, com a luz do estilo.
   - Imagem errada: diga o que falhou e entregue a mesma geração de novo, numa conversa nova. Para gerar de novo uma folha já extraída, `obj.py plan --redo <geração>`: a imagem anterior fica guardada em `raw/` como `<geração>_tentativa<N>.png`, com N seguindo a última tentativa. Quando cada tentativa acerta itens diferentes, não é preciso gerar tudo de novo: `obj.py pick --gen <geração> --item <id> --from <N>` troca só aquele item em `items/` pelo da tentativa N (ou `--from atual`, ou o nome do arquivo em `raw/`), na mesma escala e com a mesma paleta dos outros itens, e refaz a prévia da folha; `--item` repete para mais de um. Sem `--from`, `pick` lista as tentativas e de onde veio cada item. Um `extract` da folha inteira depois disso volta todos os itens à imagem atual e avisa qual tinha vindo de outra.
6. **A folha final, antes de qualquer animação.** Olhe ampliado o item que vai animar: uma mancha, um brilho quebrado ou uma ponta torta nele aparece nos 8 quadros, então conserte antes. Os ajustes que o usuário pedir entram primeiro nos itens (`pick`, ou a folha gerada de novo). `obj.py approve --gen f1` monta `entrega/folha_f1.png`, com todos os itens como ficaram; entregue essa imagem pronta e pergunte se falta mudar algo. Só com o sim, `obj.py approve --gen f1 --aprovada`. Antes disso `prompt` recusa a animação dos itens dela, e recusa de novo se a folha mudar depois. Um grupo que já tinha animação gerada continua sem parar: a folha dele já estava aprovada. Pronto quando a folha de cada item que vai animar está aprovada.
7. **Paleta.** Depois da primeira folha aprovada, `obj.py palette --gen f1` tira as cores dela, junta com a paleta do projeto e grava em `palette_hex` na ficha; a amostra fica em `out/palette.png`. Mostre a amostra. `--add` soma as cores de outra folha; `--own` não junta com o projeto. Refaça o `extract` da `f1` para levar os itens à paleta travada. Pronto quando a amostra tem as cores dos objetos.
8. **Entregar.** Envie a prévia de cada folha e o GIF de cada animação na conversa e entregue os arquivos de `entrega/quadros_<tamanho>/`. `obj.py status --set <pasta>` resume o que falta. Pronto quando toda geração do plano está extraída.

Um grupo com animação gerada antes dos manequins fica como está. As animações que ainda não tinham imagem passam para os manequins no próximo `plan`.

## Quem desenha é o Gemini

Por código saem só os manequins, o recorte, o alinhamento de quadros inteiros e a limpeza do fundo, da borda e das cores. Nenhum pixel do desenho passa de um quadro para outro. Quando um quadro sai errado, diga ao usuário qual e o que se vê, e entregue o pedido de correção. Não redesenhe, não cole e não apague pixel por código, nem para um defeito pequeno.

## Itens novos

Itens novos num grupo já começado: acrescente na ficha e rode o `plan` de novo. As folhas já geradas ficam como estão; os itens novos vão para folhas novas. Mudar o tamanho de um item já gerado exige `--redo` da folha dele.
