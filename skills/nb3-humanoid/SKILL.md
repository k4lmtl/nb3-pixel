---
name: nb3-humanoid
description: Personagem humanoide em pixel art com animações de andar, correr e ficar parado, gerado no site grátis do Gemini (Nano Banana) e montado numa folha para o jogo: top-down de 4 ou 8 direções ou isométrico de 8, em 32, 48, 64 ou 128 px. Parte de um sprite existente, de um desenho ou foto, ou só de uma descrição. Use ao criar ou animar um personagem com o Nano Banana sem pagar, ou ao continuar um começado com ele.
---

# Personagem animado no site grátis do Nano Banana

O usuário gera as imagens no site do Gemini; você entrega cada geração pronta no chat, confere cada imagem que volta e monta a folha. Tudo vem nesta pasta: os bonecos cinza (as cartas, juntas em poucas imagens que as ferramentas recortam sozinhas na primeira vez para uma pasta de cache) e as imagens de acabamento em `cards/`, as ferramentas em `tools/`. Precisa só de Python com `pillow` e `numpy`.

Ferramentas: `python <pasta desta skill>/tools/walk.py <comando>` (a pasta onde está este SKILL.md), com `--help` em cada comando. O personagem mora numa pasta (`pixel_chars/<nome>/`) com `ficha.json`, `refs/` (as poses recortadas da folha de poses), `raw/`, `entrega/` (a folha de 4 poses final), `strips/` e `out/`; o formato e a vista vêm da ficha, e os nomes dos arquivos, das ferramentas. Num projeto Godot, ponha um `.gdignore` em `pixel_chars/`.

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

- **A correção vai no mesmo chat do Gemini.** A primeira tentativa de cada imagem sai numa conversa nova; a correção dela, na conversa que a fez, com um pedido que diz o que está errado, o que fazer e o que não muda. Só se ela voltar com o mesmo erro, e com outro sim, vai o plano B: o pedido inteiro de novo numa conversa nova.
- **Uma metade corrigida pode ficar diferente da outra.** No `heroic_128`, e no `studio_64` quando ele sai em metades, corrigir a cor dos olhos ou da roupa em uma metade só pode deixá-la com um tom e a outra com outro, e a animação pisca. Diga isso na pergunta. Num teste, o usuário preferiu os 8 quadros iguais, com a cor um pouco errada, a uma metade certa e outra não.
- **O que faz parte do movimento.** Antes de apontar uma diferença entre quadros, pergunte se um corpo de verdade faria isso naquele passo:
  - **É do movimento, siga sem perguntar:** a ponta do cabelo, a saia ou a capa que balança e vai e volta nos quadros vizinhos; o cotovelo que dobra; a ombreira ou o cinto que o braço cobre por um ou dois quadros; o tronco que inclina; a cabeça que sobe e desce com o passo; o braço e a perna de trás mais escuros.
  - **É erro de verdade, pergunte:** o que pula em um quadro só e volta sem nada que explique; a forma do capacete, do rosto ou da roupa que muda; os olhos de outra cor; uma peça que some sem nada na frente dela; uma peça solta ao lado do corpo; um pé, uma mão ou uma perna a mais ou a menos.
  - **Na dúvida**, veja o GIF no tamanho real. Se ele corre liso e nada chama a atenção, não é erro.
  - Quando foi a ferramenta que apontou (`cabeça`, `altura da cabeça`, `fraco`), o mesmo comando com `--movimento "<nome>"` segue e anota à parte do que o usuário aceitou. Imagem espelhada, fora de ordem, vazia ou com as poses de outro ciclo nunca é do movimento.
- **Diferença pequena de cor não é erro sozinha.** O `check` avisa (`CHECK OK, mas olhe a imagem (cor dos olhos)`) e monta. Mostre e deixe o usuário escolher.
- **O aviso.** `CHECK: ERRO ACHADO`, `POSES: ERRO ACHADO` e `CABEÇA <passo>: ERRO ACHADO` param e dizem os dois comandos, o de corrigir e o de aceitar. Nenhum comando imprime o pedido de correção antes do sim.
- **Corrigir.** O mesmo comando com `--corrigir` (`check`, `join`, `extract`, `approve`, `detalhe`) dá o pedido e guarda a imagem de agora em `raw/`, como `<geração>_tentativa<N>.png`. `walk.py volta --cycle <ciclo> --step <passo> --to <N>` (ou `--poses`) volta a ela. O que só se vê no olho sai com `walk.py detalhe`: um detalhe da roupa (`--para`, `--de`, `--oque`), uma peça solta (`--tirar`) ou uma saia que se abre entre as pernas como um short (`--saia`); se os olhos mudaram de cor, vão no mesmo pedido.
- **Aceitar.** O mesmo comando com `--aceitar "<erro>"` segue com a imagem e anota em `aceitos`, na ficha. Leva o nome que o `check` deu, ou poucas palavras suas para o que só se vê no olho (`--aceitar "saia aberta no quadro 4"`); `--aceitar tudo` vale para todos os que ele apontou. `status` mostra a lista.
- **Custo.** 1 geração por imagem corrigida. Nas metades, um erro nas duas são 2. Mudar a folha de 4 poses depois de animar pede gerar as animações de novo: diga isso.
- **O manequim é código.** Acerte sozinho o que sair errado nele antes de entregar.

## Limites do site, que decidem o método

- **Resolução fixa em ~1 megapixel.** O site entrega 1152×864 em `4:3` e 1344×756 em `16:9`, sem opção de 2K; escrever "2K" no prompt não muda nada, e o 2K pelo AI Studio é pago. Os formatos de 32 e 48 px saem em uma carta de 8 quadros (`4:3`). O `studio_64` também sai com os **8 quadros numa imagem só** (`16:9`, 2 fileiras de 4) sempre que cabem, e o `heroic_128` em **metades** de 4 quadros. Os dois usam a grade de 256×144: cada pixel do desenho tem 5,25 px, que é o pixel em que o site já desenha. A folha de 4 poses do `studio_64` continua no pixel de 8,4 px.
- **Memória da conversa.** Na mesma conversa, ou com uma geração anterior como Imagem 1, o site devolve a imagem anterior com as mesmas poses. A primeira tentativa de cada geração vai numa **conversa nova** (a correção dela, na mesma), e a Imagem 1 é **sempre a folha de 4 poses aprovada, inteira** (nos personagens começados antes da folha, o `ref1`). Ela não tem nenhuma pose de andar para copiar, e o prompt diz qual das 4 poses vale para aquela direção, que as outras três só mostram a mesma pessoa de outros lados e não se desenham, e que as poses e o lugar vêm da Imagem 2. O recorte de uma pose só ficou como plano B (veja o fim).
- **O personagem muda quando o site o vira.** Pedir a costas ou o perfil a partir de um personagem de frente, cada vez numa conversa, mudava detalhes de uma direção para outra. Por isso a primeira geração é a **folha de poses**: o mesmo personagem 4 vezes numa imagem só (1 diagonal, 2 frente, 3 costas, 4 lado), na mesma grade e no mesmo pixel das gerações dos ciclos. O site desenha o personagem uma vez para todos os lados, do tamanho que ele vai ter nos quadros.
- **Poses só pela figura não bastam.** O prompt descreve em palavras a pose de cada quadro, lida dos bonecos pela ferramenta, além de mandar a carta como Imagem 2.
- **Rosto e cabelo mudam entre gerações, e às vezes de um quadro para outro.** Quem desenha os quadros é só o Gemini: a skill não copia a cabeça de um quadro para outro. Ela compara a cabeça dos 8 quadros, diz qual destoa e o que se vê e, com o sim do usuário, dá o pedido de correção pronto para o site (passo 7).
- **O que já foi testado com imagem real.** A **folha de 4 poses** (passo 3), o **andar na diagonal (SE)**, com um personagem por tamanho, e a **corrida na diagonal**, com a mesma cavaleira nos quatro tamanhos. A **corrida de lado (E)** foi ao site em 64 px, com a mesma cavaleira, e saiu certa de primeira. A **corrida de frente (S)** também foi em 64 px, com ela: saiu na 1ª geração, com uma ressalva, a ponta da bota em bico em 6 quadros. Ficar parado, costas e NE ainda não foram ao site em nenhum tamanho, nem a frente e o lado em 32, 48 e 128 px ou andando: os manequins e os pedidos saem, mas ninguém viu a volta. Diga isso ao usuário na primeira geração de um caso novo e olhe a imagem com cuidado; o NE pede mais atenção, porque usa a pose de costas virada um pouco.

  A corrida, com os manequins vestidos (25/12/2026):

  | Tamanho | Gerações | Correções | O que aconteceu |
  |---|---|---|---|
  | `chibi_32` | 1, com os 8 quadros | nenhuma | Passou de primeira. A folha veio com as mãos sem a manopla pedida, e o usuário aceitou; a ficha foi acertada antes da corrida |
  | `cozy_48` | 1, com os 8 quadros | nenhuma | Passou de primeira |
  | `studio_64` | 1, com os 8 quadros | nenhuma | Passou de primeira. O dourado varia um pouco entre os quadros. O pixel de 5,25 px borra o tom entre blocos vizinhos, e a limpeza o desfaz (`snap.sem_borrado`). Em metades também saiu, 1 geração cada |
  | `heroic_128` | 1 por metade | 1 em cada metade | Olhos arroxeados nas duas, uma saia que parecia short e uma manga. Os manequins ganharam a íris na cor da folha e a saia fechada por causa disso. O usuário preferiu a metade 1 de antes da correção |

  As outras direções da corrida, em `studio_64`, também com os 8 quadros numa imagem só:

  | Direção | Gerações | Correções | O que aconteceu |
  |---|---|---|---|
  | lado (E) | 1 | nenhuma | Passou de primeira |
  | frente (S) | 1 | nenhuma | A bota de baixo saiu em bico nos quadros 1, 2, 3, 5, 6 e 7, copiada dos manequins; o usuário aceitou. Os manequins de frente e de costas agora têm a ponta redonda, e isso ainda não foi ao site |

  O andar, com os manequins de antes, que só levavam a cabeça do personagem:

  | Tamanho | Gerações do andar | Correções | O que aconteceu (24/12/2026; o 128, antes) |
  |---|---|---|---|
  | `chibi_32` | 2 | nenhuma | A 1ª não seguiu os manequins (figuras 1,3 vez maiores, poses inventadas). O pedido mudou, e a 2ª saiu certa nos 8 quadros |
  | `cozy_48` | 2 | 1 | A 1ª inventou as poses, 4 a 5 blocos acima dos manequins. O pedido mudou, e na 2ª só o quadro 4 veio com um nó a mais na faixa, que saiu na 1ª correção |
  | `studio_64` | 1 na metade 1 e 2 na metade 2 | 1 em cada metade, as duas no cabelo | A 1ª da metade 2 veio com pixel de 5,25 px em vez de 8,4 (o `check` agora avisa em `PIXEL`); o mesmo pedido saiu certo na 2ª. O alto do cabelo comprido mudava de forma entre os quadros nas duas metades e piscava (`CABELO`); as duas correções deram certo na 1ª, com sobra de 1 px entre o cabelo e o rosto em alguns quadros. O manequim ainda tinha a cabeça lisa: veja o de agora, embaixo |
  | `heroic_128` | 1 por metade | nenhuma | O pedido daquele teste não usava régua nem manequim vestido |

  Com o alto do cabelo no manequim (25/12/2026), a mesma menina de 64 px saiu, em 1 geração por metade e sem correção, com a forma certa em 7 dos 8 quadros; com a cabeça lisa, tinham sido 2. Não saiu tudo certo: num quadro a cabeça veio 2 px alta (`RITMO`), em outro o rosto veio 1 px alto (`CABELO`), e a íris veio castanha numa metade e cor de vinho na outra. O `check` agora mede a cor da íris contra a folha e avisa quando as metades não combinam.

  O boneco novo da folha de 4 poses foi testado com 1 geração certa em cada tamanho (25/12/2026). É pouco para prometer que sai sempre: confira os pés na volta.

  Não se sabe qual das mudanças consertou as primeiras gerações do 32 e do 48, então conte com 2 gerações por imagem. Um chapéu ou cabelo com pixel maior que o do corpo, uma faixa que afina em alguns quadros e os dois pés no chão nos quadros 3 e 7 já apareceram nesses tamanhos: olhe os três.

## Os manequins vestidos e o pedido com régua

O site mistura dois tamanhos de pixel e muda a cabeça e a roupa de um quadro para outro. Por isso os comandos `manequins` e `prompt --cycle` medem a folha de 4 poses aprovada e montam, sem edição à mão, nos quatro tamanhos:

- **A Imagem 2**, em `manequins/<nome>_<ciclo>_<passo>.png`: os 8 manequins (4 em cada metade) em xadrez de 1 bloco, **já vestidos** com o que a folha mostra. Cada peça é uma área de cor chapada, no lugar, no contorno e no tamanho que ela tem na folha, igual em todos os quadros:
  - a cabeça: capacete, chapéu ou cabelo, com a mecha comprida, os olhos, o cílio, o branco e a íris na cor da folha. O rosto fica cinza;
  - o tronco, com a ombreira solta em 128 px, e a saia ou o casaco fechado na frente das duas pernas;
  - os braços: manga, luva ou mão nua (a ponta cinza). O braço e a perna do outro lado são mais escuros;
  - as pernas: a calça e a bota.

  É só manequim, feito por código: nenhum desenho do personagem entra nele. Uma peça de aço ou cinza sai azulada, para não se confundir com o boneco. Quando as cores da ficha não separam as peças na folha, volta o manequim simples: o boneco com a silhueta da cabeça e o sapato marcado.
- **O texto**, com a regra do pixel primeiro, a conta de blocos (altura, rosto, olhos, sapato), a lista das peças que os manequins vestem, com a medida de cada uma, a distância entre os olhos, a pose de cada quadro, em que quadros a cabeça sobe e em que linha de blocos cada figura começa e pisa.

O comando mostra o que mediu na linha `MEDIDO NA FOLHA`. Antes de mostrar o GIF, abra a imagem dos 8 manequins ao lado da 1ª pose da folha (ou da pose da direção) e olhe, nesta ordem:

1. Cada peça está na cor e no lugar dela? Uma luva com a cor da calça ou uma sombra que virou outra peça quer dizer que duas cores da ficha estão perto demais: acerte o hex de `outfit` pelo que a folha mostra.
2. Os olhos estão nos 8 quadros, com o branco e a íris certos?
3. Os dois pés aparecem? Em 32 e 48 px o pé de trás some atrás da perna em alguns quadros da corrida na diagonal, e a ferramenta o traz de volta.
4. A saia fecha na frente das pernas e a mão não a corta?
5. Se a folha veio diferente da ficha e o usuário aceitou (uma mão sem luva, por exemplo), mude a ficha antes: o texto não pode pedir uma coisa e a imagem mostrar outra.

O resto é medida:

- Um número errado, ou uma peça pequena que ele não achou (uma presilha, um laço): escreva em `"medidas"` na ficha, como `{"moon hairclip": "3 wide and 4 tall"}`. O que estiver ali vale no lugar do medido. Rode o `prompt` de novo; não edite o texto pronto.
- `AVISO: CABEÇA` ou `AVISO: OLHOS`: a cor da pele da ficha não bate com a do desenho. Acerte o hex de `skin` e rode de novo.
- No NE os manequins usam a pose de costas da folha, porque ela não tem essa pose.

Um personagem que parte do `ref1` segue com o pedido antigo, porque não há folha para medir.

## O estilo do projeto

`pixel_estilo.json`, na pasta do jogo ou numa pasta acima, guarda o que todo personagem e objeto do projeto tem em comum: formato e vista, paleta em palavras, luz (`top-left`, `top-right`, `top`, `front`), contorno (`dark`, `black`, `selective`), tons de sombra, a paleta travada do projeto (`palette_hex`) e a imagem âncora (`anchor`, o visual aprovado). A skill nb3-object lê o mesmo arquivo, com o mesmo código (`tools/estilo.py`). Sem estilo, tudo sai como antes.

- `walk.py style` mostra o estilo achado a partir da pasta atual (`--from <pasta>` para outra).
- `walk.py style --new <pasta do jogo> --arch <formato> --view <vista>` cria um. Edite os textos à mão depois.
- `walk.py style --from <pasta do personagem> --palette-from <folha de poses ou ref1 aprovado>` tira dela a paleta do projeto (32 cores por padrão, `--colors`) e salva a amostra ao lado.
- `walk.py style --from <pasta do personagem> --anchor <ref1 ou folha de poses aprovada>` marca o visual aprovado: na primeira geração dos próximos personagens, a âncora vai no lugar da imagem de acabamento, para todos saírem com o mesmo pixel, contorno e luz.

Com estilo, a ficha herda dele o formato, a vista, a paleta em palavras, a luz, o contorno e a sombra; o campo `palette` da ficha fica opcional. Na ficha, `"style": "<caminho>"` aponta para outro arquivo e `"style": "none"` desliga.

## Formatos

`walk.py formats` lista tudo. Escolha pelo jogo:

| Formato | Quadro | Vistas | Uma direção sai em |
|---|---|---|---|
| `chibi_32` | 32×32, ~1,8 cabeça | `topdown4`, `topdown8`, `iso8` | 1 carta `4:3` de 8 quadros |
| `cozy_48` | 48×48, ~2,2 cabeças | `topdown4`, `topdown8`, `iso8` | 1 carta `4:3` de 8 quadros, na grade de 128×96 |
| `studio_64` | 64×64, ~2,7 cabeças | `topdown4`, `topdown8`, `iso8` | 1 carta `16:9` de 8 quadros, em 2 fileiras de 4; 2 metades quando os 8 não cabem |
| `heroic_128` | 128×128, ~3,7 cabeças | `topdown4`, `topdown8`, `iso8` | 2 metades `16:9` de 4 quadros |

Vistas: `topdown4` gera S, E e N (o W é o espelho do E); `topdown8` é o mesmo top-down com as diagonais, e gera S, SE, E, NE e N (SW, W e NW são espelhos), com os bonecos de andar na diagonal do `iso8` no SE e no NE; `iso8` gera S, SE, E, NE e N na câmera isométrica. A folha de 8 linhas do `topdown8` sai na ordem do `iso8` (S, SE, E, NE, N, NW, W, SW). Ciclos: `walk`, `run` e `idle` em todas; qualquer outra ação, pular inclusive, é da nb3-complement, nos 4 formatos. A vista de lado de plataforma (`side_chibi_64`, `side2`) saiu desta skill: ao abrir um personagem dela, o `walk.py` avisa e não mexe nos arquivos dele.

**A grade do `cozy_48`.** Era 140×105 (8,23 px por bloco), mas a folha pedida nela voltou desenhada em 128×96, com blocos de 9 px certos, e o andar pedido em 128×96 voltou nela sem erro. Todo personagem novo usa essa (`"grade": "128x96"` na ficha). Um personagem começado antes, sem esse campo e já com imagem em `raw/`, continua na antiga, e o `prompt` grava `"grade": "140x105"` na ficha dele. Se ele só tem a folha, nenhum ciclo, e o `prompt` avisar que ela foi desenhada com 128 blocos, troque o campo para `128x96` antes do primeiro ciclo. Depois do primeiro ciclo, não troque.

O custo do andar em 4 lados, sem contar os ajustes que o usuário pedir: 4 imagens em 32, 48 e 64 px (a folha de poses e 1 para S, E e N; o W é o espelho) e 7 no `heroic_128` (a folha e 2 metades para cada lado).

## Entrega de cada geração

`walk.py prompt` monta a geração inteira a partir da ficha: as imagens com legenda, o formato, onde salvar e o prompt. Passe ao usuário, sem abrir pastas nem editar texto, nesta ordem:

1. **As imagens na conversa.** Envie cada `IMAGEM` com a ferramenta de enviar arquivos ao usuário (`SendUserFile`, exibição `render`), uma chamada por imagem, na ordem em que vão no site, com a legenda que o comando dá. Sem essa ferramenta, dê o caminho completo de cada uma.
2. **O roteiro curto:** abrir uma conversa nova no site, anexar a Imagem 1 e depois a Imagem 2, escolher o `FORMATO`, colar o prompt, gerar e devolver a imagem aqui (anexada ao chat ou salva no caminho de `SALVAR COMO`).
3. **O prompt, sozinho num bloco ` ```text `**, copiado como o comando o imprime, pronto para copiar com um clique. Um bloco por geração.

Imagens que o usuário manda no chat chegam num caminho temporário: copie para o caminho de `SALVAR COMO` antes de qualquer coisa.

## Passos

0. **Conferir o ambiente**, uma vez em cada sessão nova: `walk.py doctor`. Ele olha o Python, o `pillow` e o `numpy`, a pasta de cache, os bonecos de cada formato, as imagens de acabamento e o estilo do projeto. Pronto quando sai `DOCTOR OK`; cada `FALTA` diz como resolver (em geral, `pip install pillow numpy`).
1. **Ler o projeto.** Perspectiva e número de desenhos do sprite atual, tamanho em px, tom do jogo, e se já há um `pixel_estilo.json` (`walk.py style --from <pasta do jogo>`). Se o projeto tem `docs/art-bible.md` com a seção `Conjunto nb3`, leia essa seção e as Lições, e use o que já está decidido ali em vez de perguntar; sem ela, nada muda. Mostre ao usuário a imagem de referência do formato (`cards/style/<formato>_poses.png`: outro personagem nas mesmas 4 poses, feito no site do Gemini) como exemplo do que ele vai criar, e, no `heroic_128`, também o exemplo já andando (`cards/exemplos/heroic_128_andar.gif`; é o personagem da folha, e só mostra como o andar fica). `walk.py new` diz os caminhos. É só exemplo: o personagem é o dele. Pronto quando você sabe o formato, a vista, qual rosto o tom pede e se o projeto tem estilo. No primeiro personagem de um projeto sem estilo, ofereça criar um depois da folha de poses aprovada (passo 4).
2. **Ficha.** Pergunte de onde parte o personagem: **A** o sprite que o jogo já tem, **B** um desenho, rascunho ou foto do usuário, **C** só uma descrição. `walk.py new --char <pasta> --arch <formato> --view <vista>` cria a pasta e a ficha vazia; com estilo, `--arch` e `--view` vêm dele. Em A, `walk.py refs` amplia os desenhos atuais em `refs/` (`--frames` desenhos por linha; `--rows` para folhas de várias linhas); em B, copie a imagem dele para `refs/`. Preencha a ficha seguindo [PROMPTS.md](PROMPTS.md) e confirme com o usuário as cores e o rosto. Pronto quando a ficha não tem campo vazio.
3. **Folha de poses** (vistas de cima). `walk.py prompt --poses A|B|C [--source <imagem em refs/>]` e entregue: a imagem de acabamento (ou a âncora do estilo), só para o pixel, o contorno e a sombra; os 4 bonecos parados (diagonal, frente, costas, lado) na grade do formato; e, em A e B, o desenho do usuário. Os bonecos são os mesmos para todo personagem, um conjunto por tamanho: carecas, em xadrez de 1 pixel, com o sapato marcado e os dois pés no chão (de frente e de costas na mesma linha; na diagonal e de lado, o de trás sobe de 1 a 3 pixels, pela câmera). O ajuste ao personagem só vem depois da folha aprovada, nos manequins da animação. No `studio_64` a imagem de acabamento é uma folha de 4 poses de outro personagem (`cards/style/studio_64_poses.png`, 1344×756, a imagem inteira como o site a entregou), desenhada no mesmo pixel das cartas (8,4 px): o site vê o pixel certo antes de desenhar. No `heroic_128` é a folha de um personagem feito com esta skill, no tamanho em que o site a entrega (`cards/style/heroic_128_poses.png`, 1344×756). No `cozy_48` é a folha do aprendiz de ferreiro (`cards/style/cozy_48_poses.png`, 1152×864), com os pés iguais aos dos bonecos: o site copia as pernas dessa imagem, então uma folha com um pé no ar não serve. Da referência o prompt manda copiar só o pixel, o contorno e o sombreado, nunca o personagem. A folha de poses sai em `16:9` com as 4 poses numa fileira, como uma metade; nos formatos de 8 quadros, em `4:3` com as 4 poses lado a lado numa fileira de quadros, no meio da altura, na mesma grade. Confira na volta com `walk.py check --poses`: formato, fundo magenta liso, uma figura em cada caixa, altura de cada uma no tamanho do formato (`ALTURA` quando o site aumentou ou diminuiu), boneco cinza deixado, figuras que encostam, tamanho do pixel do desenho (`GRADE` quando saiu mais fino) e rosa na roupa. Pronto para mostrar quando sai `POSES OK`: o check já recorta cada pose em `refs/pose_<D>.png` e grava a folha no pixel do desenho em `out/poses_nativo.png`, com a prévia em `out/poses_preview.png`. No olho ficam a mesma pessoa nas 4 poses, a diagonal virada para baixo e para a direita, o lado olhando para a direita, as costas sem rosto, as cores da ficha, os dois pés no chão, nenhum xadrez no desenho e nada copiado da imagem de acabamento. Em 64 e 128 px, o rosto puxou para o da imagem de acabamento: um personagem que pedia olho sem branco e sem boca voltou com os dois, e a imagem de acabamento desses tamanhos tem os dois. Se um pé voltar no ar, o `check` diz quantos blocos (`PÉ NO AR`), e o pedido de correção pede só para descer o pé; se for o mesmo pé da imagem de acabamento e a correção não bastar, gere com `--acabamento frente`. Se o site devolver a própria imagem de acabamento recolorida, `--acabamento frente` manda só a pose de frente dela (`cards/style/studio_64.png`, 512×512). Imagem errada: avise e pergunte (veja "Achou um erro"); com o sim, `check --poses --corrigir` dá o pedido para a mesma conversa. Os 4 bonecos estão de pernas retas; um joelho dobrado também é erro para perguntar.
   - **A folha final vem antes da animação, em todos os tamanhos das vistas de cima.** A ordem é fixa:
     1. Os ajustes que o usuário pedir (rosto, cabelo, roupa) entram na folha inteira, iguais nas 4 poses, em `raw/poses.png`.
     2. `walk.py approve --char <pasta>` confere e monta `entrega/folha_4_poses.png`. Entregue essa imagem pronta, com as 4 poses, e pergunte se falta mudar algo. Uma prévia ampliada ou a pose sozinha não substituem a folha.
     3. Só com o sim, `walk.py approve --char <pasta> --aprovada`. Antes disso `prompt --cycle` recusa, e recusa de novo se a folha mudar depois.
     4. Ajuste a ficha ao que a folha mostra (cabelo, gola, comprimento da roupa), para as próximas gerações descreverem o mesmo personagem; `outfit_ref` pode dizer a roupa em uma frase só (veja PROMPTS.md).
4. **Paleta.** `walk.py palette` tira da folha de poses (ou do `ref1`) as cores do personagem (16 a 24, pelo formato), grava em `palette_hex` na ficha e salva a amostra em `out/palette.png`. Com estilo que tem paleta, as cores do personagem que já existem no projeto viram as do projeto, e a linha diz quantas são; `--own` não junta, `--only-style` usa só a paleta do projeto. A escolha das cores mudou em 24/12/2026: a de antes juntava uma cor pequena à vizinha, e uma faixa vermelha virava marrom. Uma paleta já gravada na ficha não muda sozinha: se um personagem antigo perdeu uma cor, rode `palette` e `extract` de novo. Mostre a amostra: se faltar uma cor que a folha tem (o olho, um detalhe pequeno), acrescente o hex à lista na ficha à mão; `--colors` muda a quantidade. No primeiro personagem do projeto, ofereça guardar o visual dele no estilo: `walk.py style --from <pasta do personagem> --palette-from <pasta do personagem>/raw/poses.png --anchor <pasta do personagem>/refs/pose_S.png` (ou `--new` antes, se não houver estilo), para os próximos personagens e os objetos seguirem o mesmo. O `extract` **não** leva o desenho a esta paleta (mudou em 25/12/2026: antes levava, e cores do Gemini saíam trocadas): a paleta serve para reconhecer os tons da folha, vestir os manequins e guardar o visual do projeto. Só se o usuário pedir para travar as cores na folha, `walk.py extract --cores-da-folha`. O mesmo comando mede a cor do contorno na folha e a grava em `contorno_hex`; antes, o `extract` usava a cor mais escura da paleta, e um contorno roxo saía metade azul-marinho. Pronto quando a amostra tem as cores da folha.
5. **O movimento, antes de gerar.** Toda animação tem sempre **8 quadros**. Com a folha aprovada, `walk.py manequins --cycle <ciclo> --dir <D>` faz os 8 manequins de uma vez, vestidos com o que a folha mostra (capacete, cabelo, chapéu, armadura, mangas, saia, botas, a cor dos olhos e o branco deles), e grava a imagem dos 8 e o GIF do movimento. Confira você antes, ao lado da 1ª pose da folha: manequim errado é código, conserte sem perguntar. Depois mostre o GIF e a imagem ao usuário e pergunte se o movimento está bom: mudar agora não gasta geração. Só com o sim, o mesmo comando com `--aprovado`; antes dele o `prompt` recusa.
   - **64 px: uma imagem ou metades.** O `manequins` decide sozinho e diz na linha `IMAGENS`. O padrão é uma imagem só com os 8 quadros, que gasta 1 geração em vez de 2 e deixa os 8 iguais entre si. Se um manequim vestido encosta na borda do quadro de 64 px (um chapéu alto, por exemplo), a direção vai em metades. Uma direção que já começou de um jeito continua nele, e um personagem antigo, sem folha de 4 poses aprovada, segue em metades. Se o usuário preferir o outro jeito, `--metades` ou `--uma-imagem`. A escolha fica em `imagens`, na ficha.
   - `ATENÇÃO` nesse comando quer dizer que a figura encosta na borda do quadro. Olhe o GIF: se o topo saiu cortado, o personagem é alto demais para o tamanho, e metades não resolvem isso. Avise o usuário antes de animar.
6. **Cada geração do ciclo**, na ordem que `walk.py status --cycle <ciclo>` lista, começando pelo ciclo que o usuário pediu. Em 32, 48 e 64 px os 8 quadros vêm numa imagem só, com o passo `<D>`. Em 128 px, e em 64 px quando os 8 não cabem, vão em metades, `<D>_h0` e `<D>_h1`, uma por vez: diga no roteiro "metade 1 de 2, quadros 1 a 4 de 8" (o comando dá a frase em `PASSO`), e a metade 2 só vai depois da metade 1 aprovada, junto com o recorte dela no tamanho certo. Entregue com `walk.py prompt --cycle <ciclo> --step <passo>`: a Imagem 1 é a folha de 4 poses aprovada, inteira, e o prompt diz qual pose vale (frente no S, lado no E, costas no N, diagonal no SE; no NE, a de costas, que ele manda virar um pouco para a direita); a Imagem 2, os bonecos (em 32, 48 e 64 px, os manequins em xadrez deste personagem). Na volta:
   - Olhe se sobrou xadrez no desenho ou se o cabelo e o sapato pegaram o cinza ou a cor do manequim. O `check` não vê isso: se aparecer, avise e pergunte.
   - Olhe os quadros 3 e 7 do andar: um pé tem de estar no ar. O `check` passa mesmo com os dois no chão.
   - `walk.py check --cycle <ciclo> --step <passo> --extract` confere e, se passar, já extrai, num comando só. Pronto quando sai `CHECK OK` e, depois do `---- extract`, `ALTURAS OK`.
   - `CHECK: ERRO ACHADO` diz o motivo, não extrai e espera a escolha do usuário: `FORA DO LUGAR` (em 32, 48 e 64 px: as figuras não estão em cima dos manequins, então o site não usou a Imagem 2; pergunte também se ela foi anexada), `ERRADO` (poses de outro ciclo), `ESPELHADO` (anda para o lado oposto), `FORA DE ORDEM` (quadros deslocados ou invertidos), `QUADRO VAZIO`, `TAMANHO` (formato errado no site) `CÓPIA` (o site devolveu a anterior) ou `CÓPIA DA FOLHA` (devolveu a folha parada; veja o plano B). `CHECK OK, mas olhe a imagem` extrai do mesmo jeito, mas pede o olho na tira: as pernas batem pouco com os bonecos, ou a imagem não tem a largura do site (print de tela ou imagem reduzida).
   - Antes de extrair, o snapper limpa a imagem no mesmo tamanho (`out/limpa/`): tira o fundo magenta e a franja roxa e dá a cada pixel do formato a cor que mais aparece nele, nos passos do Pixel Snapper da Sprite Fusion, sem prioridade para os escuros (o contorno fica como o site desenhou). As cores são as que o Gemini desenhou: a ferramenta desfaz o borrado que a imagem do site traz entre um bloco e outro e junta só os tons que são o mesmo; um tom que a folha também tem sai com o hex dela, e as duas metades usam os mesmos tons. A linha `CORES OK` confirma, bloco a bloco, que as cores são as do Gemini; `CORES: N% ...` diz quantos blocos saíram com outra: compare a imagem limpa com a do site, ampliadas, e trate como erro achado se der para ver. A extração de sempre lê essa imagem, então a grade, os quadros, as metades e o alinhamento dos pés não mudam. A troca do arroxeado pelo contorno só vale para o pixel que encosta no fundo: uma saia vinho ou um tecido roxo, dentro da figura, fica como o site desenhou. `--sem-snap` extrai a imagem como veio. A linha `contorno: N pixels da borda...` conta os pixels do contorno que estavam misturados com o magenta e ficaram no desenho; se ela disser que ainda faltam, compare a borda com a imagem do site, ampliada.
   - A linha `grade` do extract mede o detalhe fino com os limites do original. Com `MIXEL`, a tira sai do mesmo jeito, mas mostre-a ao usuário antes de seguir: nas metades, se o site desenhou com pixel mais fino que o do formato (~5,25 px no lugar de 8,4, comum no `studio_64`), sai também a tira sem reduzir, com o rosto e os detalhes inteiros (`_fina.png`, quadros de 102 px); o `join` e a folha continuam na do formato. Se o pixel é parecido com o do formato, a cópia é no pixel medido (`_autopitch.png`); se ela ficar melhor, `extract --auto-pitch` nas duas metades da direção. Senão, avise e pergunte; com o sim, gere de novo numa conversa nova ([PROMPTS.md](PROMPTS.md), "Quando der errado").
   - **O que o extract acerta no `heroic_128`** (linha `CONSERTO`). O contorno de um sapato claro some com o fundo, e o extract o devolve; também alinha os quadros inteiros na mesma coluna, pela cabeça. `--sem-conserto` deixa a tira como veio, para comparar. A altura de cada cabeça fica como o site a desenhou: ele costuma fazer as 4 quase iguais, mesmo com o prompt pedindo a de cada boneco, e o balanço do andar sai menor. O `join` avisa quando uma foge 2 px ou mais (`RITMO`, passo 7).
   - **Detalhe da roupa que some** (aviso `DETALHE`, no `heroic_128`). Uma estampa ou adereço pode faltar em um quadro e piscar na animação. O aviso só compara cores vivas e pode errar: olhe a tira ampliada. Se um braço ou o giro do corpo a cobre, é do movimento. Se sumiu mesmo, avise e pergunte; com o sim, `walk.py detalhe --cycle <ciclo> --step <passo> --de 1 --para 3,4 --oque "<o detalhe, em inglês>" --corrigir` escreve o pedido de correção para o Gemini, em que o quadro `--de` é o modelo. Nada é copiado por código. Se o detalhe mudou de forma em todos os quadros, diga que a correção é refazer a imagem.
   - A linha `CORES: as do desenho do Gemini, N tons; M não estão na paleta da folha` só conta: tom novo não é erro, a não ser que a roupa pareça outra ao lado da folha. `walk.py extract` sozinho refaz só a extração.
   - Olhe a tira ampliada sobre fundo escuro: direção certa (perfil para a direita no E, nenhum rosto no N e no NE), roupa igual à das outras gerações.
   - Imagem errada: avise, pergunte e pare. Com o sim, `check --cycle <ciclo> --step <passo> --corrigir` dá o pedido para a mesma conversa.
7. **Juntar as metades** (`heroic_128`, e `studio_64` quando sai em metades; numa imagem só, o `extract` já dá a tira inteira, com a cabeça na mesma coluna). `walk.py join --dir <D>` põe os 8 quadros lado a lado como o site os desenhou. Só move quadros inteiros para o lado, para as cabeças ficarem na mesma coluna; nenhum pixel passa de um quadro para outro. Depois sai a conferência da cabeça, que o `extract` também faz no `chibi_32` e no `cozy_48`, onde os 8 quadros vêm numa imagem só. Ela mede em cada quadro a altura da cabeça, a linha do topo do cabelo, a distância entre os olhos e quanto muda em relação ao quadro que mais se parece com os outros, com as cores no meio.
   - `CABEÇA OK`: mostre o GIF da tira ao usuário e siga.
   - `DESTOA` diz o quadro e o que se vê (o topo do cabelo mais perto do rosto, um olho fora do lugar, uma faixa com menos cor, uma ponta para fora da cabeça). Olhe a tira ampliada e o GIF. Se for o cabelo ou uma fita balançando com o passo, `--movimento "cabeça"` e siga; se for erro de verdade, avise e pergunte. Com o sim, `join --dir <D> --corrigir` (nos de 8 quadros, `extract ... --corrigir`) imprime o pedido, um por imagem, para a **mesma conversa** que fez a imagem, sem anexo; só quando nenhum quadro dela serve de modelo ele leva a outra metade anexada. O plano B, `--conversa-nova`, leva a imagem a corrigir como Imagem 1 (funcionou em 24/12/2026). Diga pelo nome qual conversa e qual imagem: com duas conversas parecidas, o usuário já corrigiu uma imagem velha sem querer. O pedido diz qual figura mudar, o que está errado, de qual figura copiar a cabeça e que o resto não muda. A imagem antiga já ficou guardada. Na volta, salve a nova no lugar e refaça `check --extract` e `join`. Compare com a antiga: só o quadro pedido pode ter mudado.
   - `CABELO` avisa que o alto do cabelo muda de forma de um quadro para o outro. Cada quadro parece certo sozinho, e o cabelo pisca na animação. O modelo é o quadro com o cabelo da folha aprovada. Se a outra metade não tem nenhum certo, o pedido dela leva a metade boa anexada.
   - `ROSTO` avisa que o cabelo tem a forma certa e está 1 px para o lado em relação ao rosto. É pouco: olhe no GIF e só corrija se incomodar.
   - `METADES` avisa que a cabeça inteira mudou de uma imagem para a outra. O pedido leva a outra metade anexada, só para copiar a cabeça. Com o cabelo, no `studio_64`, funcionou na primeira (24/12/2026), sem trazer as poses dela.
   - `RITMO` avisa que, num quadro, a cabeça sobe ou desce 2 px ou mais fora do balanço dos bonecos. Olhe no GIF se ela pula. Se pular, avise e pergunte; `--corrigir --altura` dá o pedido. O site já ignorou a altura da cabeça nas gerações, e na correção isso ainda não foi testado: diga isso na pergunta.
   - `olhos: não medidos` sai de costas, de perfil e em rosto muito pequeno; aí só o olho confere.
   - Uma mudança pequena, abaixo do aviso, fica como veio. Não a conserte por código.
   - Fichas antigas com `head_half` ou `head_frame` continuam abrindo; esses campos não valem mais nada.
   Ajuste `face_side` na ficha para combinar. Pronto quando sai `CABEÇA OK`, ou o usuário aceita o que destoa, e você mostrou o GIF.
8. **Folha.** `walk.py sheet`. Pronto quando passa sem pé flutuando. A linha `cabeça muda N% dos pixels` conta também o cabelo comprido e o balanço; quem diz se um quadro destoa é a conferência do passo 7.
9. **GIFs.** `walk.py gifs`, e envie a folha e o GIF de todas as direções na conversa. Pronto quando nenhum GIF tem magenta visível.
10. **Edição à mão.** Se o usuário devolver a folha editada, `walk.py adopt --edited <imagem>`: guarda a anterior, aplica a edição na folha e nas tiras e diz se cada direção espelhada ainda é o espelho da sua. Depois refaça os GIFs.

Outro ciclo do mesmo personagem repete os passos 5 a 9 com a mesma folha de poses, a mesma ficha e a mesma paleta. Um personagem começado antes da paleta: rode `walk.py palette` e refaça o `extract` das gerações já feitas. Um personagem com a folha já aprovada antes desta versão: rode `walk.py approve --char <pasta> --aprovada` uma vez, e os próximos ciclos usam a folha inteira. Um personagem começado antes da folha de poses continua com o `ref1` de sempre; para passar à folha, gere a folha (passo 3) e os próximos ciclos já usam as poses dela. Para animar também nas diagonais, crie o personagem com `--view topdown8` (ou troque `view` na ficha): os ciclos ganham SE e NE, e a folha sai com 8 linhas.

## Plano B

Se o site devolver a folha de 4 poses parada (`CÓPIA DA FOLHA`) ou misturar as direções (um quadro de frente no meio do perfil, por exemplo) mesmo em conversa nova, entregue a mesma geração com `walk.py prompt --cycle <ciclo> --step <passo> --imagem1 recorte`: a Imagem 1 passa a ser só a pose daquele lado, recortada da folha aprovada.

Se a metade 2 voltar com as poses da metade 1, avise e pergunte; com o sim, `check --cycle <ciclo> --step <D>_h1 --corrigir` dá o pedido para a mesma conversa. Se repetir, pergunte de novo e entregue a geração inteira numa conversa nova, com `walk.py prompt --cycle <ciclo> --step <D>_h1`; por último, com `--imagem1 recorte`. Os quadros 5 a 8 não se fazem espelhando os quadros 1 a 4: o antigo `walk.py mirror` saiu e só avisa isso. Se a metade 2 de um personagem antigo veio do espelho, o `join` diz como voltar à do Gemini.

## Quem desenha é o Gemini

Por código saem só os bonecos cinza, o recorte dos quadros, o alinhamento de quadros inteiros, a limpeza das cores e do contorno e a linha do lado esquerdo na folha, que é o quadro inteiro do lado direito virado. Nenhuma parte do desenho passa de um quadro para outro. Quando um quadro sai errado, diga ao usuário qual e o que se vê, pergunte se ele quer corrigir e só então entregue o pedido de correção. Não redesenhe, não cole e não apague pixel do personagem por código, nem para um defeito pequeno.
