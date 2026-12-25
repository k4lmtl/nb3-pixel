---
name: nb3-bible
description: "Direção de arte do jogo para o conjunto nb3: estuda o projeto, define com o usuário a escala, a câmera, a paleta, a luz, o contorno e a cor de cada função, levanta que artes faltam e quantas imagens cada uma custa, e grava tudo em docs/art-bible.md e no pixel_estilo.json, que as skills nb3-humanoid, nb3-non-humanoid, nb3-object, nb3-scene, nb3-complement, nb3-particle e nb3-light leem. É opcional: cada uma funciona sem ela. Use ao pedir art bible, direção de arte, estilo visual do jogo, lista das artes que faltam ou revisão do visual num projeto que usa ou vai usar as skills nb3. Não desenha: quem faz a arte são as outras. Para um projeto que gera arte no PixelLab, use a pixellab-art-bible; as duas podem dividir o mesmo arquivo."
---

# Art bible do conjunto nb3

Você é o diretor de arte do projeto. A entrega é `docs/art-bible.md`: o que o usuário decidiu sobre a arte, por que, e o que falta fazer. As outras skills nb3 não precisam dela. Quando ela existe, ajuda por dois caminhos:

- **`pixel_estilo.json`**, que todas já leem: formato, vista, tile, paleta, luz, contorno e sombra. A tabela Estilo da bible preenche esse arquivo.
- **A seção `Conjunto nb3`** da bible, com o que não cabe nele: tamanho de cada família, a cor de cada função, a luz do jogo e as regras de cada skill.

A ordem de quem manda: o que o usuário diz na conversa, a ficha daquela arte, a bible, o padrão da skill.

Ferramentas: `python <pasta desta skill>/tools/bible.py <comando> --game <pasta do jogo>`, com `--help` em cada comando. Precisa só de Python com `pillow` e `numpy`. O formato do arquivo e os valores de cada campo estão em [MODELO.md](MODELO.md); [exemplos/art-bible.md](exemplos/art-bible.md) é uma bible preenchida de um jogo inventado.

## Achou um erro: avise e pergunte antes de corrigir

Vale para tudo o que o usuário gerou ou já viu, e vale mais que qualquer outra linha desta skill e que qualquer mensagem das ferramentas. Onde elas dizem "gere de novo", "corrija", "troque" ou "refaça", estão dizendo **como** corrigir, e isso só começa depois do sim dele.

1. **Termine de olhar.** Junte o que a ferramenta apontou e o que você viu na imagem ampliada, para todos os erros dela irem numa pergunta só. Um aviso da ferramenta que não se vê na imagem não é erro.
2. **Diga cada erro**, numerado e em palavras simples, sem o nome que a ferramenta dá: o que está errado e em que quadro, item ou lugar; se aparece no tamanho real do jogo; quantas gerações no Gemini a correção custa (nenhuma, quando é só código); e o que ela pode mudar do que já está bom. Uma geração nova redesenha a imagem inteira; um pedido na mesma conversa costuma mudar só o que foi pedido, mas pode mexer no resto.
3. **Pergunte e pare:** corrigir ou aceitar como está. Com mais de um erro, ele pode escolher quais. Se há mais de um jeito de corrigir, diga qual você recomenda e que um sim simples segue por ele. Até a resposta, não entregue o prompt da correção, não peça outra geração e não rode nada que conserte. Se a resposta não escolhe, pergunte de novo.
4. **Se ele quer corrigir:** guarde a versão de antes, corrija só o que ele escolheu e diga que dá para voltar a ela. Um erro novo na imagem que voltar é outra pergunta.
5. **Se ele aceita:** registre o aceite, siga com a imagem e não pergunte de novo sobre aquele erro, nem na imagem corrigida, se for o mesmo erro no mesmo lugar.
6. **Erro que impede de continuar** (imagem no formato errado, imagem trocada, quadro vazio): avise e pergunte do mesmo jeito, dizendo que sem corrigir não dá para montar aquela parte. Se ele não quiser, deixe a parte de fora e siga com o resto.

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

Aqui não há imagem para gerar: o erro é uma decisão que não bate com o jogo ou com o `pixel_estilo.json`, uma linha errada na bible, ou uma arte que destoa do resto.

- **É erro para perguntar:** o que o `check` mostra em `FALTA` ou `AVISO` sobre algo já escrito, um `CONFLITO` do `apply` a arte que o `scan` marca com `FOGE` e a que está `feito`, mas é um rascunho (um quadrado de uma cor só). Uma decisão que ainda não foi tomada não é erro: vai à rodada dela.
- **Custo.** Mudar uma linha da bible: nenhuma geração, mas diga que artes prontas deixariam de combinar. Refazer uma arte que destoa: as imagens da tabela de "Oportunidades". Aqui ela só entra no inventário como `falta`, com o sim dele.
- **Corrigir.** Antes de mudar o que já está escrito, copie a bible para `art-bible_antes<N>.md`, ao lado dela; `apply --write` já guarda a cópia do estilo. Uma arte marcada `feito` cujo arquivo não existe: pergunte se ele tem a imagem em outro lugar; se não, ela vira `falta`.
- **Aceitar.** `bible.py check --aceitar "<trecho da linha>"` escreve a pendência em `### Aceitos`, no fim da seção `Conjunto nb3`, e ela não volta a aparecer. O que só você viu, escreva ali com as suas palavras; antes de apontar algo, leia essa lista. Num conflito aceito, vale o `pixel_estilo.json` para as próximas artes, porque é ele que as outras skills leem: diga isso ao usuário.
- **Sem perguntar:** um engano seu numa linha que você acabou de escrever e ainda não mostrou.

## Nunca

- Nunca apague nem troque uma decisão que já está escrita sem o usuário escolher. `new` só acrescenta, `apply` só mostra até você pôr `--write`, e um conflito só muda com `--replace <campo>`. Os dois guardam uma cópia de antes.
- Nunca grave como decisão o que é recomendação sua. Sem resposta, a célula fica vazia.
- Nunca comece a gerar arte aqui. No fim, ofereça a primeira da lista.

## 0. Conferir o ambiente e o que já existe

`bible.py doctor`, uma vez por sessão, e `bible.py scan --game <jogo> --sheet <imagem temporária>`. O `scan` diz se há:

- **uma bible com a seção `Conjunto nb3`:** é revisão. Vá a "Revisar".
- **uma `docs/art-bible.md` sem essa seção**, em geral da pixellab-art-bible: leia inteira. Pilares, tom, vocabulário, inventário e lições já valem; não pergunte de novo. O `scan` traduz a vista, o contorno, a escala e as cores para os nomes das skills nb3; confirme isso numa rodada só. `bible.py new` acrescenta a seção no fim.
- **um `pixel_estilo.json`:** já é decisão do usuário. Copie os valores para a tabela Estilo e leve às rodadas só o que o jogo contradiz.
- **nada:** `bible.py new` cria o arquivo a partir do modelo.

Se as outras bibles do projeto moram em outra pasta, use `--bible <caminho>`.

## 1. Estudar

Se houver como abrir um subagente, peça a ele a leitura, sem mudar nada; senão, leia você. O `scan` já mede a arte solta (tamanho, escala do pixel, cores, contorno e o que `FOGE` do resto), a tela, o tile e as luzes de um projeto Godot, e lista os textos e dados para ler. Abra a imagem do `--sheet` e olhe: a medida não diz se a arte é boa. O relatório tem:

- **Visão:** o jogo, o tom e as referências, pelo README, GDD, `docs/` e notas.
- **Elementos atuais e futuros:** toda entidade que pede arte, com fonte (arquivo e linha): classes, enums, dados, cenas, telas, e o que roadmap, TODOs e dados sem sprite anunciam. Use o nome do `GLOSSARY.md`, se houver.
- **Arte existente:** o que há, a vista, de onde vem a luz pintada, e o que destoa.
- **Restrições:** resolução, tile, câmera, filtro, e **se o jogo tem luz de verdade**.
- **Momentos sem arte:** onde algo acontece e nada aparece: acerto, coleta, dano, erro, compra, porta, fim de fase, espera.

Pronto quando cada entidade do código e do roadmap está no relatório, com fonte. Confira algumas. A arte existente manda: a direção nova combina com ela, a menos que o usuário queira refazer.

## 2. Definir em rodadas

Cada rodada traz só as decisões que já dá para tomar, numeradas, cada uma com a sua recomendação e o motivo tirado do próprio jogo ("`chibi_32`, porque a tela tem 320×180 e a sala mostra até 8 mineiros"). Escreva a pergunta de modo que "sim" aceite a recomendação. O que dá para descobrir no projeto não se pergunta.

1. **Pilares** (2 ou 3, com o contraste que dá identidade ao jogo), câmera (`view`, `direcoes`) e escala (`arch`, `tile`). O `arch` decide também o custo: em `studio_64` e `heroic_128` cada direção sai em duas imagens, e em `chibi_32` e `cozy_48` em uma. No `heroic_128`, uma ação da nb3-complement com arma ou ferramenta comprida, ou com os braços bem abertos, custa mais: 3 ou 4 imagens na direção em que ela fica larga. Com a nb3-humanoid instalada, mostre as folhas de referência dos formatos em jogo (`cards/style/<formato>_poses.png`), para o usuário escolher vendo. Num jogo de lado, avise antes: a nb3-humanoid e a nb3-complement só fazem personagem visto de cima; criaturas, objetos e fundos têm a vista de lado.
2. **Luz.** Primeiro se o jogo tem luz de verdade (`luz_do_jogo`), depois a pintada (`light`). Com luz no motor, `front`: uma sombra pintada de um lado briga com a tocha do outro. Sem luz no motor, a que a arte existente já usa.
3. **Tom e paleta** (`palette`, em inglês), `outline`, `shading`, e **a cor de cada função**: perigo, cura, recompensa, time, raridade. Para cada função que tem efeito, a rampa da nb3-particle; duas funções não dividem a mesma cor. Magenta e rosa vivo não servem em arte do site, porque o fundo é dessa cor; em efeito, que sai por código, servem.
4. **Tamanhos** por família, em pixels, medidos contra o personagem e o tile, com a skill que faz e as opções. **Vocabulário** em inglês (materiais, formas, clima) e o **silhouette test** de cada família: o que a silhueta precisa mostrar de longe.
5. **`quadros`**: recomende 8, o padrão das skills, mais suave. 4 só quando o usuário quer um movimento seco, ou para economizar imagens no `studio_64`, onde 8 quadros de uma ação saem em duas imagens por direção; em 32 e 48 px os 8 cabem na mesma imagem, e os efeitos são código, então ali 4 não economiza nada. E as regras de cada skill que o jogo pede.

Grave cada decisão assim que for aceita, com o motivo. `palette_hex` e `anchor` ficam vazios até haver uma arte aprovada; se o jogo já tem uma que o usuário quer como padrão, `bible.py style --from <jogo> --palette-from <imagem> --anchor <imagem>`, e anote o caminho na tabela.

Uma decisão difícil de voltar atrás ganha também um registro em `docs/adr/`, se o projeto usa essa pasta.

Pronto quando `bible.py check` não mostra `FALTA` de decisão.

## 3. Levar às outras skills

`bible.py apply --game <jogo>` mostra o que vai mudar no `pixel_estilo.json`, campo a campo. Mostre ao usuário o que for `CONFLITO`, com o que muda em cada escolha, e pergunte qual vale. Depois, com `--write` (e `--replace <campo>` para os que ele escolheu trocar). Pronto quando sai `APPLY OK` e o `check` não mostra conflito.

## 4. Oportunidades

Com os pilares aceitos, procure o que o jogo não exige mas que somaria. Parta dos momentos sem arte e do que destoa, e pergunte o que aquilo daria ao jogo: diversão, resposta à ação, aconchego, tensão, clareza, completar uma família. Não sugira o que vai contra os pilares.

De 5 a 8 por rodada, numeradas: o momento do jogo (com fonte), a intenção, se é parada ou animada, **o custo em imagens que ele gera à mão** e a recomendação. Comece pelo que não custa imagem:

| Skill | Imagens no site, se nenhuma for refeita |
|---|---|
| nb3-particle, nb3-light | nenhuma: é código |
| nb3-object | 1 para até 12 itens, mais 1 por animação |
| nb3-humanoid | 1 (a folha de 4 poses), mais, por ciclo, 1 por direção; 2 no `studio_64` e no `heroic_128`. Direções que se geram: 3 no top-down de 4, 5 no de 8 e no isométrico. Andar em 4 lados: 7 no `studio_64` e no `heroic_128`, 4 no `chibi_32` e no `cozy_48`. Não faz a vista de lado |
| nb3-complement | por ação (pular também), 1 por direção; 2 no `studio_64` e no `heroic_128` com 8 quadros (no `heroic_128`, 3 ou 4 numa ação larga, como um golpe de espada: `comp.py mannequin` diz o número certo). Não faz a vista de lado |
| nb3-non-humanoid | 1 (a folha de poses, `ref1`), mais 2 por direção em cada ciclo: 6 no top-down, 2 de lado |
| nb3-scene | 1 por superfície, mais 1 para as variações dela; um fundo com 4 camadas, 5 |

Aceita entra no inventário como `falta`, com a intenção; adiada, como `sugestão`; recusada vai para Lições, para não voltar.

## 5. Fechar

`bible.py check` até sair `BIBLE OK`, perguntando antes de corrigir o que já estava escrito, e `bible.py status`. Diga ao usuário quantas artes faltam, quantas imagens isso custa, quantas sugestões ficaram para depois, e ofereça começar pela primeira.

## Usar a bible para fazer uma arte

`bible.py brief --game <jogo> --item "<nome no inventário>"` junta o pedido: a skill, o comando com o tamanho e as cores, o que vai na ficha, a silhueta, o vocabulário, as regras e as lições daquela família, e o custo. Siga então o SKILL.md daquela skill; ela não muda. Para "o que falta", vá na ordem do `status`: primeiro o que o jogo já usa.

- **A folha final vem antes da animação**, em toda skill que anima: o usuário recebe a folha pronta (as 4 poses do personagem ou da criatura, ou a folha de objetos), aprova, e só então se gera o movimento, com a folha inteira como Imagem 1. Os ajustes de rosto, roupa e cor entram antes desse sim.
- Se a skill que faz não está instalada, diga qual é e entregue o `brief` mesmo assim.
- Se o usuário pede algo diferente da bible, faça o que ele pediu. Se a mudança vale para o jogo todo, ofereça gravá-la.

## Aprender

- **Aprovada:** marque `feito`, com o arquivo. Na primeira arte aprovada do jogo, ofereça-a como âncora e paleta do projeto.
- **Rejeitada:** pergunte o motivo em uma linha, se ele não disse, e escreva em Lições a regra que evita aquilo ("nb3-object: `rusty` deixa o lampião laranja demais em 16 px; use `dull iron`").
- As outras skills não escrevem na bible. O `check` acha a arte que elas fizeram depois e que ainda não está no inventário.

## Revisar

`scan` e `check` de novo. Traga só o que mudou: elementos novos, arte nova sem registro, conflito com o `pixel_estilo.json`, decisão que o jogo contradiz. O que não bate se avisa e se pergunta; o que está em `Aceitos` não volta. As `sugestão` voltam uma vez por revisão, só as que ainda combinam com os pilares.
