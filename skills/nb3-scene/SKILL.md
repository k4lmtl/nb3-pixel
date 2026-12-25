---
name: nb3-scene
description: Cenário em pixel art para o jogo gerado no site grátis do Gemini (Nano Banana), com a paleta e o estilo (pixel_estilo.json) que a nb3-humanoid e a nb3-object também usam. Faz texturas que repetem sem junta no tamanho do tile (chão, parede com papel, lambri e rodapé, teto ou topo das paredes, porta e janela na parede, variações com mancha e desgaste), para tilemap top-down 2D e para paredes e chão de um jogo 3D. Também pinta a cena inteira de um fundo de jogo de lado de uma vez (uma caverna, uma floresta) e a separa em camadas de parallax, com prévia animada e cena Parallax2D do Godot. Use ao pedir chão, parede, piso, teto, tileset, cenário, fundo de fase ou parallax em pixel art com o Nano Banana sem pagar.
---

# Cenário no site grátis do Nano Banana

O usuário gera as imagens no site do Gemini; você entrega cada geração pronta no chat, confere cada imagem que volta e extrai os tiles. Cada superfície do cenário (um chão, uma parede, um teto) é uma textura que se repete: o site desenha uma amostra com várias cópias do tile, e a ferramenta acha nela o recorte do tamanho do tile que repete sem junta. As variações (mancha, nó, rachadura) e as peças da parede (porta, janela) saem depois, desenhadas por cima do tile aprovado e com a borda dele, então encaixam em qualquer vizinho. Tudo vem nesta pasta: as imagens de acabamento em `cards/style/` e as ferramentas em `tools/`. Precisa só de Python com `pillow` e `numpy`.

Ferramentas: `python <pasta desta skill>/tools/cena.py <comando>` (a pasta onde está este SKILL.md), com `--help` em cada comando. Um conjunto de cenário mora numa pasta (`pixel_cenario/<conjunto>/`) com `ficha.json`, `plan.json`, `cards/`, `raw/`, `tiles/`, `out/` e `export/`; os nomes dos arquivos vêm das ferramentas. Num projeto Godot, ponha um `.gdignore` em `pixel_cenario/`.

## Achou um erro: avise e pergunte antes de corrigir

Vale para tudo o que o usuário gerou ou já viu, e vale mais que qualquer outra linha desta skill e que qualquer mensagem das ferramentas. Onde elas dizem "gere de novo", "corrija", "troque" ou "refaça", estão dizendo **como** corrigir, e isso só começa depois do sim dele.

1. **Termine de olhar.** Junte o que a ferramenta apontou e o que você viu na imagem ampliada, para todos os erros dela irem numa pergunta só. Um aviso da ferramenta que não se vê na imagem não é erro.
2. **Analise cada diferença antes de chamar de erro.** Uma diferença não é erro só por ser diferença. Olhe os quadros na ordem e o GIF andando, e veja se ela faz parte do movimento ou do material: a orelha que balança e o rabo que curva na corrida, o cabelo e a capa que acompanham o corpo, a chama que muda de forma, a pedra um pouco diferente da vizinha. Nesse caso não aponte nem ofereça correção; no máximo diga em poucas palavras que é do movimento. É erro quando o movimento não explica: algo some, aparece, troca de lado, muda de cor, de tamanho ou de forma sem motivo, a pose contraria a pedida, ou o GIF dá um tranco. Na dúvida, diga o que você vê e por que acha que é do movimento ou não. Só o que for erro segue para o passo 3.
3. **Diga cada erro**, numerado e em palavras simples, sem o nome que a ferramenta dá: o que está errado e em que quadro, item ou lugar; se aparece no tamanho real do jogo; quantas gerações no Gemini a correção custa (nenhuma, quando é só código); e o que ela pode mudar do que já está bom. Uma geração nova redesenha a imagem inteira; um pedido na mesma conversa costuma mudar só o que foi pedido, mas pode mexer no resto.
4. **Pergunte e pare:** corrigir ou aceitar como está. Com mais de um erro, ele pode escolher quais. Se há mais de um jeito de corrigir, diga qual você recomenda e que um sim simples segue por ele. Até a resposta, não entregue o prompt da correção, não peça outra geração e não rode nada que conserte. Se a resposta não escolhe, pergunte de novo.
5. **Se ele quer corrigir:** guarde a versão de antes, corrija só o que ele escolheu e diga que dá para voltar a ela. O pedido da correção vai para o **mesmo chat** do Gemini em que a imagem saiu, sem anexar nada, e diz o que está errado, o que fazer e o que não muda. Uma conversa nova só entra quando o Gemini devolve a mesma imagem. Um erro novo na imagem que voltar é outra pergunta.
6. **Se ele aceita:** registre o aceite, siga com a imagem e não pergunte de novo sobre aquele erro, nem na imagem corrigida, se for o mesmo erro no mesmo lugar. Se ele explicar por que não era erro, use o motivo dele nos próximos casos iguais.
7. **Erro que impede de continuar** (imagem no formato errado, imagem trocada, quadro vazio): avise e pergunte do mesmo jeito, dizendo que sem corrigir não dá para montar aquela parte. Se ele não quiser, deixe a parte de fora e siga com o resto.

**Não precisa perguntar:** quando foi ele que apontou o erro e pediu para corrigir, porque isso já é o sim; no recorte, no alinhamento e na limpeza do fundo, que são a montagem; e no que é feito por código (manequins, efeitos, mapas de luz), antes de mostrar a primeira versão. Depois que ele viu, vale a regra.

A pergunta fica assim:

> Achei 2 erros na corrida de lado:
> 1. **Quadro 3:** a espada sumiu. Aparece no jogo.
> 2. **Quadro 6:** a bota está um pouco mais escura. Quase não se vê no tamanho real.
>
> Corrigir custa 1 geração no Gemini e pode mudar um pouco os outros quadros. A versão de agora fica guardada.
>
> Quer corrigir os dois, só um deles, ou aceitar como está?

### Nesta skill

Tudo abaixo vale para `cena.py` e `fundo.py`.

- **O aviso.** `CHECK: ERRO ACHADO` para antes de montar e diz os dois comandos, o de corrigir e o de aceitar. `CHECK OK, mas olhe a imagem` monta, e o que está entre parênteses só vira pergunta se for erro de verdade. A junta e a altura das faixas só aparecem no `extract` (`EMENDA`, `JUNTA`, `FAIXAS`): também são pergunta.
- **Custo.** Corrigir uma amostra, uma folha de variações, a cena ou uma camada: 1 geração, no mesmo chat; costuma mudar só o que foi pedido, mas pode mexer no resto. `emenda`: 1 geração, e só a faixa da junta muda. `carimbo`, `costura` e `pick`: nenhuma.
- **Corrigir.** Só depois do sim: `check --gen <geração> --corrigir` imprime o pedido para o mesmo chat, com `CONVERSA: a MESMA`, e guarda a imagem de agora em `raw/`; `volta --gen <geração> --to <N>` volta a ela. Ele traz sozinho o que o `check` achou. O que só você viu vai em inglês, em `--oque "the third stripe" --errado "it is thicker than the others" --fazer "make it as thin as the others"`; numa folha de variações, `--figuras 2` diz quais caixas. Repita as opções, na mesma ordem, para cada erro que o usuário escolheu (`-` pula uma). A imagem nova vai no lugar da antiga, e o `check --extract` confere. Se o Gemini devolver a mesma imagem, aí sim `plan --redo <geração>` e o `prompt` inteiro numa conversa nova. `carimbo`, `emenda` e `costura` guardam o tile ou a camada de antes em `out/`. O pedido da `emenda` também vai no mesmo chat, com a imagem dela anexada, e só fala da junta: se outro erro que o usuário mandou corrigir cai dentro da faixa, acrescente uma linha dizendo o que tirar.
- **Aceitar.** `check --gen <geração> --extract --aceitar "<erro>"` segue com a imagem e anota em `aceitos`, na ficha; `status` mostra a lista. Para a junta e as faixas, `--aceitar junta` e `--aceitar faixas`. `--aceitar` leva o nome que o `check` deu, ou poucas palavras suas para o que só se vê no olho (`--aceitar "olho torto no quadro 3"`); `--aceitar tudo` vale para todos os que ele apontou.

## O que a skill faz e o que não faz

- **Superfícies planas que repetem:** chão visto de cima, parede vista de frente, teto. Servem para um tilemap top-down 2D (chão, face da parede e topo da parede), para as texturas de um jogo 3D com câmera de cima (o chão e as faces das paredes de um GridMap, por exemplo) e para fundos de jogo de lado.
- **Parede em faixas:** papel de parede em cima, lambri no meio, rodapé embaixo, cada um com a altura em pixels do jogo. A parede repete só de lado.
- **Teto ou topo da parede:** uma textura que repete nos dois sentidos, ou uma cor só (`liso`), como o topo quase preto das paredes cortadas de um jogo visto de cima.
- **Emenda:** quando a junta do tile aparece e o usuário quer corrigir, uma geração de conserto leva a junta para o meio e o site redesenha só aquela faixa.
- **Carimbo:** quando um motivo que se repete (losango, flor) sai torto em alguns lugares e o usuário quer corrigir, copia o que saiu limpo por cima dos outros, sem gerar de novo.
- **Variações e peças:** o mesmo tile com mancha, desgaste ou marca de quadro tirado, e peças de 1 a 3 tiles de largura (porta com o vão vazado, janela), sempre com a borda do tile aprovado.
- **Bordas para tilemap 2D:** 16 tiles do teto com borda nos lados que dão para fora (`bordas`).
- **Cômodo de prova:** chão, parede com as peças, topo das paredes e um personagem da nb3-humanoid juntos, para ver a escala e a repetição (`montar`). Com a câmera inclinada de um jogo 3D, o chão e a parede encolhem como na tela do jogo.
- **Atlas:** todos os tiles numa imagem com um JSON dos retângulos, para o TileSet do Godot (`exportar`).
- **Cena inteira e parallax:** um fundo de jogo de lado pintado de uma vez, do tamanho de uma tela, e separado em camadas que andam cada uma na sua velocidade (`fundo.py`, em [FUNDO.md](FUNDO.md)).
- **Não faz:** cenário isométrico (`iso8`), cena top-down pintada inteira (como a nb3-pixel-scene-craft faz com uma maquete 3D), nem móveis e objetos, que são da nb3-object (tapete, mesa, abajur).

## Limites do site, que decidem o método

- **Resolução fixa em ~1 megapixel.** O site entrega 1152×864 em `4:3` e 1344×756 em `16:9`. A grade da carta é escolhida para cada pixel do desenho ter 7 a 10 pixels da imagem (só peças grandes descem a 5,25). Uma amostra de chão de 32 px leva 3×3 cópias (96×96 pixels do desenho); uma parede de 32×96 leva 3 cópias lado a lado. Um lado maior que 192 px do jogo não cabe.
- **Memória da conversa.** Cada geração nova vai numa **conversa nova**, porque na mesma o site tende a repetir a imagem anterior. Só a correção de uma imagem volta ao chat em que ela saiu.
- **Repetição não é garantida.** O site raramente desenha cópias idênticas. Por isso a amostra tem várias cópias e a ferramenta procura nela o recorte cuja última coluna continua igual à primeira (e a última linha igual à primeira): onde a textura de fato se repete. Se nenhum recorte repete bem, o `check` avisa `EMENDA` e a geração de emenda conserta.
- **Luz no motor ou no desenho.** Num jogo com luz de verdade (3D, ou 2D com luzes), a textura sai como *albedo*: luz chapada, sem sombra nem canto escuro, cores no meio da escala, porque o jogo escurece e tinge com as luzes dele. Esta é a lição da nb3-pixel-scene-craft (deixar o clima para o motor). Num jogo 2D sem luzes, a textura sai com a luz do estilo.

## Formatos e grades

| Formato do site | Grades (blocos) | Pixels da imagem por bloco |
|---|---|---|
| `4:3` | 120×90, 144×108, 160×120 (e 192×144 em peças grandes) | 9,6 / 8,0 / 7,2 (6,0) |
| `16:9` | 128×72, 160×90, 192×108 (e 256×144 em peças grandes) | 10,5 / 8,4 / 7,0 (5,25) |

O `plan` escolhe a grade mais grossa em que a caixa cabe.

## O estilo do projeto

O mesmo `pixel_estilo.json` da nb3-humanoid e da nb3-object, lido com o mesmo código (`tools/estilo.py`): o `tile` dá o tamanho do tile em pixels do jogo; a paleta em palavras, os tons de sombra e a paleta travada (`palette_hex`) vão para o cenário; a luz vai só com `"luz": "estilo"` na ficha. `cena.py style` mostra o estilo achado e `--new`, `--palette-from` e `--anchor` funcionam como nas outras skills.

A Imagem 1 da amostra dá só o visual (tamanho do pixel, escuro das linhas, sombreado, cores): `look` na ficha (uma imagem aprovada do projeto, como uma folha de objetos da nb3-object), senão a âncora do estilo, senão a imagem de acabamento do formato dos personagens, com objetos de exemplo. O prompt manda não copiar nada dela. Num projeto que já tem objetos aprovados, ponha uma folha deles em `look`: é o que mais aproxima o cenário do resto.

## Entrega de cada geração

`cena.py prompt --set <pasta> --gen <geração>` monta a geração inteira: as imagens com legenda, o formato, onde salvar e o prompt. Passe ao usuário, sem abrir pastas nem editar texto, nesta ordem:

1. **As imagens na conversa.** Envie cada `IMAGEM` com a ferramenta de enviar arquivos ao usuário (`SendUserFile`, exibição `render`), uma chamada por imagem, na ordem em que vão no site, com a legenda que o comando dá. Sem essa ferramenta, dê o caminho completo de cada uma. A emenda tem uma imagem só.
2. **O roteiro curto:** abrir a conversa que a linha `CONVERSA` diz (uma nova para uma geração; a mesma para uma correção ou emenda), anexar as imagens na ordem, escolher o `FORMATO`, colar o prompt, gerar e devolver a imagem aqui (anexada ao chat ou salva no caminho de `SALVAR COMO`).
3. **O prompt, sozinho num bloco ` ```text `**, copiado como o comando o imprime, pronto para copiar com um clique. Um bloco por geração.

Imagens que o usuário manda no chat chegam num caminho temporário: copie para o caminho de `SALVAR COMO` antes de qualquer coisa.

## Passos

0. **Conferir o ambiente**, uma vez em cada sessão nova: `cena.py doctor`. Pronto quando sai `DOCTOR OK`; cada `FALTA` diz como resolver (em geral, `pip install pillow numpy`).
1. **Ler o projeto.** A vista e a câmera do jogo (2D top-down, 3D de cima e inclinada, de lado), o tamanho do tile, a altura das paredes, se o jogo tem luzes, e o estilo (`cena.py style --from <pasta do jogo>`). Se o projeto tem `docs/art-bible.md` com a seção `Conjunto nb3`, leia essa seção e as Lições, e use o que já está decidido ali em vez de perguntar; sem ela, nada muda. Pronto quando você sabe a vista, os tamanhos, a luz e o estilo.
2. **Ficha.** `cena.py new --set pixel_cenario/<conjunto>` cria a ficha com um chão, uma parede e um topo de exemplo (tile e vista vêm do estilo; `--tile` e `--view` mudam). Combine com o usuário as superfícies, as faixas da parede, as variações e as peças, e preencha seguindo [PROMPTS.md](PROMPTS.md). Diga o que vem além do chão, da parede e do teto e por quê: o topo da parede, as variações para quebrar a repetição, a porta e a janela, as bordas (só em tilemap 2D) e o cômodo de prova. Pronto quando a ficha não tem campo vazio e o usuário confirmou a lista e os tamanhos.
3. **Plano.** `cena.py plan --set <pasta>` faz uma geração de amostra por superfície (o id da superfície) e as gerações de variações (`<superfície>_v1`...), e desenha as cartas. A carta das variações só sai depois que a amostra for extraída, porque ela traz o tile aprovado. Mostre a carta da primeira amostra. Pronto quando o plano passa sem erro.
4. **Amostra de cada superfície.** Entregue com `cena.py prompt --gen <superfície>` e, na volta, `cena.py check --gen <superfície> --extract`, que confere e, se passar, já extrai. Pronto quando sai `CHECK OK` e `EXTRACT OK`.
   - `CHECK: ERRO ACHADO` diz o motivo e não extrai; avise e pergunte antes de corrigir: `TAMANHO` (formato errado no site), `FUNDO` (o site desenhou fora da caixa, por exemplo um cômodo inteiro), `GRADE (pixel fino)` (o site desenhou com pixel menor que o da carta), `VAZIO` ou `INCOMPLETO` (a textura não enche a caixa), `SAIU DA CAIXA`, `CAIXA CINZA` (o site deixou a caixa ou o xadrez da carta; se repetir, `plan --plain`) ou `CÓPIA` (o site devolveu uma imagem anterior).
   - Com `GRADE (pixel fino)`, nada é gravado, nem pelo `extract` sozinho: o pixel do desenho, medido pelo ritmo das bordas, é 1,5 vez menor que o da carta, ou mais, e o detalhe se perderia. Vale para a amostra, para cada variação (a linha diz quais vieram finas), para a emenda e para o `pick`. Diga ao usuário, em palavras simples, que o Gemini desenhou fino demais, e pergunte qual das saídas ele quer, nesta ordem: **pedir a correção** no mesmo chat (`check --gen <geração> --corrigir`); numa amostra, `extract --escala desenho`, que guarda todo o detalhe, mas o tile sai 2x maior que a ficha (64 px num tile de 32), com o dobro da densidade do personagem; ou `extract --escala 1`, que força o tamanho da ficha, com borrão. As três são escolha dele. Se só algumas variações vieram finas, outra saída é extrair com `--escala 1` e trocar essas pelo `pick --item` de outra tentativa. Uma imagem aceita com `--escala 1` fica marcada no plano, e refazer o `extract` dela não para de novo; um conjunto com todas as amostras já extraídas em 2x segue nele. Use a mesma escala em todo o conjunto.
   - O extract passa pelo snapper (fundo magenta fora, cada pixel com a cor que mais aparece nele, com prioridade média para os escuros), recorta o tile onde a textura mais se repete e grava `tiles/<superfície>.png`. A linha `recorte ... a junta segue o padrão em N%` diz quanto da junta continua igual; numa parede, `faixas medidas` dá a altura de cada faixa no tile, e `FAIXAS` avisa quando uma passa de 3 px da pedida. `EMENDA` (menos de 75%) quer dizer que a junta deve aparecer no jogo: olhe a prévia e, se aparece, avise e pergunte; com o sim, passo 5. Mostre sempre a prévia `out/<superfície>_preview.png`, o tile repetido 3×3 (4 lado a lado na parede): é nela que se vê junta, repetição óbvia, faixa no lugar errado ou motivo torto (o site desenhou o motivo com pixel maior que a grade, ou com o passo variando). Qualquer um deles é erro para avisar e perguntar. As correções do motivo torto, para ele escolher: gerar de novo com o tamanho dele em blocos no `what`, ou, se só alguns saíram tortos, copiar um que saiu limpo por cima dos outros com `cena.py carimbo --sup <superfície> --de x,y,largura,altura --em x,y --em x,y --limpar <cor do fundo>`, em pixels do tile; o tile de antes fica em `out/`, e um extract novo desfaz o carimbo. A linha `contorno: N pixels da borda...` conta os pixels do contorno que estavam misturados com o magenta e ficaram no desenho; se ela disser que ainda faltam, compare a borda com a imagem do site, ampliada.
   - Imagem errada: diga o que falhou e pergunte; só com o sim, `cena.py check --gen <superfície> --corrigir` (a imagem anterior fica em `raw/<superfície>_tentativa<N>.png`), no mesmo chat. Para voltar a uma tentativa melhor: `cena.py volta --gen <superfície> --to <N>` e `check --extract`.
5. **Emenda, se o usuário quiser corrigir a junta.** `cena.py emenda --sup <superfície>` prepara a geração `<superfície>_e1`: o tile deslocado meio tile, com a junta no meio, e um prompt que pede para redesenhar só uma faixa em volta dela. Entregue com `prompt` e confira com `check --gen <superfície>_e1 --extract`. A ferramenta usa só a faixa da imagem nova, o resto continua o tile de antes; o tile anterior fica em `out/`. Faça a emenda antes das variações, porque elas copiam a borda do tile. Pronto quando a prévia não mostra junta, ou quando ele a aceitou.
6. **Paleta.** Com as amostras aprovadas, `cena.py palette` tira as cores dos tiles, junta com a paleta do projeto e grava em `palette_hex` na ficha; a amostra fica em `out/palette.png`. Refaça o `extract` das amostras para levar os tiles à paleta travada. Pronto quando a amostra tem as cores do cenário.
7. **Variações e peças.** `cena.py plan` de novo desenha as cartas das variações; entregue cada `<superfície>_v1` com `prompt` (a Imagem 1 é o tile aprovado repetido 2x2, a Imagem 2 tem uma cópia do tile em cada caixa) e confira com `check --gen <superfície>_v1 --extract`. `IGUAL` quer dizer que o site não mudou aquela caixa: avise e pergunte. A ferramenta devolve a borda do tile a cada variação (2 px em volta no chão, 2 px dos lados na parede), então todas encaixam umas nas outras; numa peça com `furo`, o magenta vira transparente (o vão da porta). Cores que o tile não tem (a mancha escura, a madeira gasta) entram na paleta da ficha, até 6 por geração, e o extract diz quais; sem isso elas virariam a cor mais próxima, às vezes de outro material (madeira gasta virando o verde do papel). A prévia mostra cada variação cercada pelo tile. Uma variação errada também é pergunta; com o sim, ela vem de outra tentativa com `pick --gen <superfície>_v1 --item <id> --from <N>`.
8. **Cômodo de prova.** `cena.py montar --set <pasta> --boneco <folha da nb3-humanoid>` monta o chão com as variações sorteadas, a parede do fundo com as peças, o topo das paredes em volta e o personagem no meio (`out/montagem.png`). Com `camera_inclinada` na ficha, o chão e a parede encolhem como na câmera do jogo; `--plano` mostra sem isso. A prova inclinada encolhe cada pixel sozinho e deforma motivos pequenos mais que o jogo, que desenha cada pixel com 2 ou 3 pixels de tela: julgue o desenho na plana e a proporção na inclinada. Mostre ao usuário e pergunte da escala, da repetição e da cor perto do personagem. Pronto quando o usuário aprova ou diz o que mudar.
9. **Entregar.** `cena.py exportar` grava o atlas e o JSON em `export/`; as texturas soltas ficam em `tiles/`. Num tilemap 2D com teto, `cena.py bordas --sup <teto>` faz os 16 tiles de borda. Diga onde estão os arquivos e, num jogo 3D, que as texturas vão com filtro Nearest. `cena.py status` resume o que falta. Pronto quando toda geração do plano está extraída.

Superfícies novas num conjunto já começado: acrescente na ficha e rode o `plan` de novo; o que já foi gerado fica como está.

## Cena inteira e parallax

Quando o pedido é um fundo de fase de jogo de lado (uma caverna, uma floresta, uma rua) e não uma textura que repete, use `fundo.py` e siga [FUNDO.md](FUNDO.md). A entrega de cada geração e o `doctor` são os mesmos daqui. Os passos, em resumo: ficha (`fundo.py new`, com a cena, a faixa do chão e as camadas), a cena inteira numa geração (já serve como fundo parado), uma geração por camada a partir da cena aprovada, a pergunta sobre as que mostram junta ao repetir (costura, emenda ou aceitar), a prévia animada do parallax (`fundo.py parallax`) e o exportar com as camadas, um JSON e uma cena do Godot com `Parallax2D`. Pergunte ao usuário só o que muda o resultado e ninguém mais sabe: o lugar, quantas camadas (4 é o padrão) e o tamanho da tela do jogo.
