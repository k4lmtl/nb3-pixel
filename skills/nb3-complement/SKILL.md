---
name: nb3-complement
description: "Animação de qualquer ação para um personagem humanoide em pixel art, com um manequim cinza (o boneco de tons brancos) como guia de pose: brindar, saudar, conversar, sentar, dormir, pescar, minerar, lutar, conjurar, levar dano ou qualquer outra que o usuário descrever, em 4 ou 8 quadros. Primeiro faz o manequim animado, por código, em 32, 48 ou 64 px, top-down ou isométrico, com GIF e folha; depois monta as imagens e os prompts para o site grátis do Gemini (Nano Banana) desenhar o personagem do usuário na mesma ação, confere, extrai e monta a folha. Completa a nb3-humanoid (andar, correr, parado, pular) e usa a mesma pasta de personagem. Use ao pedir um manequim animado, uma animação específica que a nb3-humanoid não tem, ou ao vestir um personagem numa ação."
---

# Manequim em qualquer ação, e a ação no personagem do usuário

São duas partes. **O manequim** sai pronto daqui, sem o site: você descreve a ação num arquivo pequeno (a pose nos quadros que importam) e a ferramenta desenha o boneco cinza em todos os quadros. **O personagem** sai do site do Gemini, como na nb3-humanoid: o usuário gera as imagens, você entrega cada geração pronta no chat, confere a que volta e monta a folha. O usuário pode querer só o manequim; nesse caso, pare depois dele.

O manequim é o mesmo boneco da nb3-humanoid (parado, sai igual pixel por pixel), nos mesmos tons: braço e perna direitos quase brancos, esquerdos cinza escuro, cabeça e cintura cinza médio, contorno quase preto. Precisa só de Python com `pillow` e `numpy`.

Ferramentas: `python <pasta desta skill>/tools/comp.py <comando>` (a pasta onde está este SKILL.md), com `--help` em cada comando.

- Uma **ação** mora em `pixel_acoes/<ação>/`: `acao.json` (veja [ACOES.md](ACOES.md)) e `manequim/`.
- Um **personagem** mora na pasta que a nb3-humanoid usa, `pixel_chars/<nome>/` (`ficha.json`, `raw/poses.png`, `refs/pose_*.png`). Um personagem feito lá já serve aqui, sem refazer nada. A ação dele fica em `acoes/<ação>/`, dentro dela.
- Num projeto Godot, ponha um `.gdignore` nas duas pastas.

Formatos: `chibi_32`, `cozy_48` e `studio_64`. Vistas: `topdown4`, `topdown8` e `iso8`. Direções que se geram: `S`, `SE`, `E`, `NE` e `N`; `SW`, `W` e `NW` são espelhos e saem sozinhas na folha. A vista de plataforma (`side2`) fica de fora.

## O que decide o método

- **O manequim é por código.** Bonecos gerados no site trocavam as pernas de lugar entre os quadros. Aqui os ossos têm sempre o mesmo comprimento e o pé fica no chão.
- **4 ou 8 quadros, à escolha do usuário**, em qualquer ação, pronta ou nova (`--frames 4|8`). A ação está inteira nas duas: na de 4 ficam os quadros do começo, do ponto alto e da volta (`quadros_4`), e cada um dura mais.
  - **8 quadros** (o padrão, como nos ciclos da nb3-humanoid): movimento mais suave. No `studio_64` são duas imagens por direção, em metades de 4 (`_h0`, `_h1`), e a folha iguala a segunda à primeira (passo 8); no `chibi_32` e no `cozy_48`, uma só.
  - **4 quadros**: movimento mais seco e estilizado, uma imagem por direção em todos os formatos, e menos chance de o personagem mudar de uma imagem para a outra.
- **Uma ação larga muda a grade.** A carta usa a grade da nb3-humanoid (160×90 no `studio_64`); com espada, braços abertos ou corpo deitado, passa para uma mais fina em que os quadros cabem, e o quadro do jogo cresce junto (o `.meta.json` diz o tamanho e a linha do chão).
- **Sem móveis nem cenário.** Quem senta, senta no ar: a cadeira, a mesa, a cama e a porta são do jogo. Só entra o objeto que fica na mão, que no manequim é quase branco. O prompt repete isso.
- **Limites do site.** Ele entrega 1344×756 em `16:9` e 1152×864 em `4:3`, e na mesma conversa devolve a imagem anterior. Toda geração vai numa **conversa nova**, com a pose parada do personagem naquela direção como Imagem 1 e o manequim como Imagem 2.

## Entrega de cada geração

`comp.py prompt` monta a geração inteira. Passe ao usuário, sem abrir pastas nem editar texto, nesta ordem:

1. **As imagens na conversa.** Envie cada `IMAGEM` com a ferramenta de enviar arquivos ao usuário (`SendUserFile`, exibição `render`), uma chamada por imagem, na ordem em que vão no site, com a legenda que o comando dá. Sem essa ferramenta, anexe as imagens à resposta ou dê o caminho completo de cada uma.
2. **O roteiro curto:** abrir uma conversa nova no site, anexar a Imagem 1 e depois a Imagem 2, escolher o `FORMATO`, colar o prompt, gerar e devolver a imagem aqui (anexada ao chat ou salva no caminho de `SALVAR COMO`).
3. **O prompt, sozinho num bloco ` ```text `**, copiado como o comando o imprime. Um bloco por geração.

Imagens que o usuário manda no chat chegam num caminho temporário: copie para o caminho de `SALVAR COMO` antes de qualquer coisa.

## Parte 1: o manequim

0. **Conferir o ambiente**, uma vez em cada sessão nova: `comp.py doctor`. Pronto quando sai `DOCTOR OK`; cada `FALTA` diz como resolver.
1. **Entender a ação.** O que acontece, do começo ao fim; se repete ou toca uma vez; o que está na mão; de que lado o jogo mostra o personagem; **4 ou 8 quadros**. Se o usuário não disse quantos quadros, pergunte, com a diferença numa linha para cada (acima), ou mostre as duas versões no passo 3 e deixe ele escolher vendo. Do resto, pergunte só o que mudaria a animação e não dá para deduzir do pedido ou do projeto. `comp.py actions` lista as ações prontas, as posturas, os lugares da mão e os objetos.
2. **Escrever a ação.** `comp.py action --action pixel_acoes/<nome> --from <pronta>` parte da mais parecida; sem `--from`, cria uma vazia. Escreva `acao.json` seguindo [ACOES.md](ACOES.md), sempre com 8 quadros, mesmo que o usuário queira 4: a versão de 4 sai dela. 3 a 5 quadros-chave bastam na maioria. Uma ação pronta que já é o que o usuário pediu dispensa este passo: use o nome dela em `--action`.
3. **Desenhar e olhar.** `comp.py mannequin --action <pasta ou nome> [--arch studio_64] [--view iso8] [--dirs SE,NE] [--frames 4|8|ambos]` desenha tudo, imprime a pose de cada quadro e grava `manequim/quadros.png` (todos os quadros, numerados e ampliados), `previa.gif`, a folha e o `.meta.json`. A versão de 4 vai para `manequim_4q/`, sem apagar a de 8; `ambos` faz as duas e `previa_4_e_8.gif`, com elas lado a lado na velocidade certa. Abra `quadros.png` e confira quadro a quadro: a ação se reconhece sem legenda, a mão chega onde devia, nada some atrás do corpo na direção escolhida, o último quadro volta ao primeiro quando repete. Cada `OLHE` aponta um quadro: `não alcança o alvo` se corrige sempre; `salta` é normal num golpe e, num gesto calmo, pede uma chave no meio. Na versão de 4, confira que o começo, o ponto alto e a volta estão lá; numa ação nova a ferramenta escolhe os quadros e diz quais (`ficam os quadros 1, 3, 5, 7 dos 8`), e se o golpe ou o auge ficou de fora escreva `quadros_4` na ação. Ajuste e repita até ficar bom. Pronto quando sai `MANEQUIM OK` e você olhou os quadros.
4. **Mostrar.** Envie `previa.gif` ao usuário e pergunte se a ação é essa (ou `previa_4_e_8.gif`, se ele ainda não escolheu, e pergunte qual). Pronto quando ele aprova o movimento e o número de quadros; só então vale gastar gerações no site. Se ele queria só o manequim, entregue também a folha e o `.meta.json`.

## Parte 2: a ação no personagem

5. **Personagem.** Se há uma pasta da nb3-humanoid com a folha de 4 poses aprovada, siga para o passo 6. Senão, faça a folha aqui, igual à de lá:
   - `comp.py new --char pixel_chars/<nome> --arch <formato> --view <vista>` cria a ficha; preencha seguindo [PROMPTS.md](PROMPTS.md) e confirme com o usuário as cores e o rosto. De um sprite que o jogo já tem, `comp.py refs` amplia os desenhos.
   - `comp.py prompt --char <pasta> --poses A|B|C [--source <imagem>]` (A sprite do jogo, B desenho ou foto, C só a descrição) e, na volta, `comp.py check --char <pasta> --poses`. Pronto quando sai `POSES OK` e o usuário aprova: a mesma pessoa nas 4 poses, a diagonal virada para baixo e para a direita, o lado olhando para a direita, as costas sem rosto.
   - `comp.py palette --char <pasta>` trava as cores do personagem; mostre a amostra. Se a ação usa um objeto com cor que o personagem não tem (o metal da espada, o chá), acrescente o hex à lista `palette_hex` da ficha, senão o extract leva essa cor à mais próxima.
6. **Plano.** `comp.py plan --char <pasta> --action <ação> --frames <4 ou 8> [--dirs SE]` divide em imagens e desenha as cartas. A versão de 4 fica em `acoes/<ação>_4q/` e a de 8 em `acoes/<ação>/`, e as duas podem existir; o fim do comando diz o nome para usar em `--action` daqui em diante. O número de quadros fica no plano, então não se repete `--frames` nos outros comandos. Comece por uma direção só; as outras entram depois com `--dirs`, e as já feitas ficam. Pronto quando sai `PLANO OK`.
7. **Cada geração**, na ordem do plano (`comp.py status` diz a próxima). Entregue `comp.py prompt --char <pasta> --action <ação> --gen <geração>` e, na volta, `comp.py check ... --gen <geração> --extract`, que confere e, se passar, já extrai. Pronto quando sai `CHECK OK` e `EXTRACT OK`.
   - `CHECK: GERAR DE NOVO` diz o motivo e não extrai: `TAMANHO` (formato errado no site), `FUNDO`, `VAZIO`, `MANEQUIM` (deixou o boneco cinza), `CORTADO`, `JUNTOS`, `QUADROS IGUAIS`, `PARADO` (copiou a pose parada da Imagem 1), `ESPELHADO`, `ERRADO` (as poses são de outra parte da ação) ou `CÓPIA` (devolveu uma imagem anterior). Diga o que falhou e entregue a mesma geração numa conversa nova (`comp.py plan ... --redo <geração>` guarda a imagem recusada).
   - `CHECK OK, mas olhe a imagem` extrai e pede o olho: `desenho Nx o tamanho` (o extract leva cada figura ao tamanho do manequim), `bate pouco` (roupa larga ou cabelo comprido fazem isso; pose errada também), `ordem`, `passa do quadro` ou `pixel mais fino`.
   - `cores do desenho que a paleta não tem` lista o que o extract trocaria pela cor mais próxima. Compare com a imagem: o que é do personagem ou do objeto entra em `palette_hex`, e rode `comp.py extract` de novo.
   - **Depois da primeira imagem aprovada, descreva o objeto da mão na ficha**, como ele saiu: `"objetos": {"xicara": "a rounded cream-grey mug, dark brown tea"}` (o nome do objeto na ação, em inglês a descrição). As outras imagens da ação levam essa frase e o objeto sai igual. A imagem anterior não vai anexada: com ela, o site devolve a mesma imagem.
   - O pixel mais fino que o da grade não reprova. Além da tira normal, o extract grava a tira no pixel que o site desenhou, sem reduzir (`strips/<direção>_fina.png`), e a folha sai nas duas versões; mostre as duas e deixe o usuário escolher. No `studio_64` o site costuma desenhar com ~5,25 px por pixel (a grade pede 8,4) e a `_fina`, 1,6 vez maior, guarda o rosto e o objeto como vieram; na de 64 eles se perdem.
   - Olhe a prévia (`out/<geração>_preview.png`, o manequim em cima e o personagem embaixo): a mesma pose em cada quadro, o mesmo personagem da folha, o objeto igual em todos, nenhum móvel. Um quadro só ruim, numa ação que passa duas vezes pela mesma pose: `comp.py frame --dir SE --copy <bom> --to <ruim>`.
8. **Folha e GIFs.** `comp.py sheet --char <pasta> --action <ação>` monta a folha (uma linha por direção, com os espelhos), o `.meta.json`, os GIFs e `_comparar.gif`, o manequim ao lado do personagem. Envie a folha e o `_comparar.gif`. Pronto quando sai `SHEET OK`, nenhum GIF tem magenta visível e, se houve emenda, você fez o passo 9.
9. **A emenda entre as duas metades**, só quando a direção saiu de duas imagens. O site muda um pouco a roupa, a mochila ou o objeto de uma imagem para a outra, e o personagem pisca do quadro 4 para o 5 e do 8 para o 1. O `sheet` já trata disso: o manequim diz que partes ficam paradas, e as que vieram diferentes na segunda metade são trocadas pelo desenho da primeira, com a divisa por onde os dois concordam. O que se move não é tocado.
   - A folha principal sai com a emenda. A que veio do site fica ao lado, em `_como_veio.png`, e as tiras originais em `strips/` não mudam.
   - Leia a linha `do quadro 4 para o 5: 21% como veio, 12% com a emenda`: é quanto muda do que devia estar parado. Perto do número de dentro das metades, não se vê piscar.
   - Abra `_emenda.gif` (manequim, como veio, com a emenda) e olhe os quadros da segunda metade um a um: nada dobrado ou cortado, o rosto e a mão no lugar. Envie este GIF ao usuário também. `comp.py emenda` refaz só a emenda e o GIF, sem a folha; as escolhas abaixo ficam guardadas, então rode `sheet` depois.
   - A segunda metade é que está certa (mais perto da folha de poses): `comp.py emenda ... --base 2`.
   - A expressão do rosto muda de propósito na ação: `--cabeca nao`. Sem isso, a cabeça parada também é igualada.
   - A emenda ficou pior do que veio: `--usar nao` nessa direção.
   - `OLHE` diz o que a emenda não resolve, e em que quadros. `mudou de cor ... e se move` ou uma parte do corpo que ficou como veio e pisca no GIF: gere a segunda metade de novo (`plan --redo`), com o objeto descrito em `objetos` e a roupa em mais detalhe na ficha. `ainda muda bastante`: olhe o GIF antes de decidir, porque numa ação agitada isso pode ser o próprio movimento. `nada fica parado`: a medida não vale, só o olho. Se depois de duas tentativas ainda pisca, ofereça a versão de 4 quadros, que sai de uma imagem só.

O estilo do projeto (`pixel_estilo.json`) é o mesmo das outras skills nb3: `comp.py style` mostra ou cria, e os prompts herdam dele a paleta em palavras, a luz, o contorno e a sombra.
