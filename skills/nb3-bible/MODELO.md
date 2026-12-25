# O arquivo docs/art-bible.md

`bible.py new` grava este modelo. Numa art bible que já existe, ele acrescenta só a seção `Conjunto nb3` (e `Inventário` e `Lições`, se faltarem), no fim, e guarda uma cópia de antes.

````markdown
# Art bible

## Jogo

## Pilares visuais

## Tom e paleta

## Vocabulário (EN)

## Silhouette test

| Família | O que a silhueta mostra |
|---|---|

## Conjunto nb3

<!-- As skills nb3 leem esta seção quando ela existe. O pedido do usuário na conversa vale mais que ela. -->

### Estilo

| Campo | Valor | Motivo |
|---|---|---|
| arch | | |
| view | | |
| direcoes | | |
| tile | | |
| palette | | |
| light | | |
| outline | | |
| shading | | |
| palette_hex | | |
| anchor | | |
| luz_do_jogo | | |
| quadros | | |

### Tamanhos

| Tipo | Skill | Tamanho | Opções | Motivo |
|---|---|---|---|---|

### Cor por função

| Função | Cor | Rampa da nb3-particle |
|---|---|---|

### Por skill

- **Todas:** …

## Inventário

| Família | Elemento | Papel no jogo | Estático ou animação (ação) | Intenção | Estado | Arquivo |
|---|---|---|---|---|---|---|

## Lições

````

Uma célula vazia, `—` ou `a decidir` quer dizer "sem decisão": nenhuma skill lê nada dela.

## Estilo

Os nove primeiros campos abaixo vão para o `pixel_estilo.json` com `bible.py apply`. Os três últimos ficam só na bible.

| Campo | Valores | O que muda |
|---|---|---|
| `arch` | `chibi_32`, `cozy_48`, `studio_64`, `heroic_128`; `side_chibi_64` só nos jogos de lado | altura do personagem (32, 48, 64 ou 128 px) e nível de detalhe de tudo |
| `view` | `topdown4`, `iso8`, `side2` | a câmera de personagens, criaturas, objetos e cenário. `side2` pede `side_chibi_64` e serve para criaturas, objetos e cenário: a nb3-humanoid e a nb3-complement não fazem personagem de lado |
| `tile` | lado do tile em pixels | cenário, e a medida dos objetos de chão |
| `palette` | uma ou duas frases em inglês | entra no prompt de toda imagem. Sem magenta nem rosa vivo, que é a cor do fundo no site |
| `light` | `top-left`, `top-right`, `top`, `front` | a sombra pintada no desenho |
| `outline` | `dark`, `black`, `selective` | o contorno de tudo |
| `shading` | 2 a 5 | tons por material |
| `palette_hex` | cores `#RRGGBB` separadas por vírgula | a paleta travada. Em geral sai da primeira arte aprovada, e não daqui |
| `anchor` | caminho a partir da pasta do jogo | a arte aprovada que vai como Imagem 1 dos próximos pedidos |
| `direcoes` | `4`, `8`; `2` de lado | com `8` no top-down, o personagem é criado com `--view topdown8` |
| `luz_do_jogo` | `sim`, `não` | com `sim`: `light` é `front`, o cenário sai com `"luz": "motor"` e as folhas aprovadas ganham mapa na nb3-light |
| `quadros` | `8` (recomendado), `4` | as ações da nb3-complement e os efeitos da nb3-particle. `4` só economiza imagens no `studio_64` e no `heroic_128` |

## Tamanhos

`Tipo` é uma família do inventário ou o nome de um elemento só, quando ele foge da família. `Skill` diz quem faz; uma arte feita de outro jeito leva outro nome ali (`à mão`, `PixelLab`). `Opções` são as opções do comando da skill:

| Skill | Tamanho | Opções |
|---|---|---|
| nb3-humanoid | sai do `arch` | `--arch`, `--view`, só para fugir do estilo |
| nb3-non-humanoid | `LxA`, de 16 a 96; vazio usa o do boneco | `--body quadrupede\|voador\|patas\|flutuante` (obrigatório), `--tipo` |
| nb3-object | `LxA`, de 4 a 96 | `--kind objeto\|icone` |
| nb3-scene | `LxA` do tile ou da parede | `--tile`; a palavra `liso` numa superfície de uma cor só |
| nb3-complement | sai do personagem | `--frames`, `--dirs` |
| nb3-particle | o lado maior; vazio usa o tamanho comum | `--from <pronto>`, `--colors <rampa>` |
| nb3-light | o da folha | `--strength` |

## Inventário

- **Ação:** `estático`, ou as ações separadas por vírgula. Gente: `andar`, `correr`, `parado`; qualquer outra, `pular` inclusive, vai para a nb3-complement. Bicho: `parado`, `mover`, `correr`, `atacar`, `dano`, `morte`. Objeto: cada animação. Cenário: cada variação ou peça.
- **Estado:** `feito` (com o arquivo), `falta`, `futuro` ou `sugestão`.
- **Intenção:** só nas artes que vieram das oportunidades.

## Aceitos

`### Aceitos`, no fim da seção `Conjunto nb3`, não vem no modelo: nasce quando o usuário aceita como está algo que não bate. É uma lista, uma linha por pendência, com as palavras do `check`. O que está ali não se pergunta de novo.

## Por skill e Lições

Uma linha por regra, começando pelo nome da skill ou por `Todas`. Em Lições, cite na linha a família, o elemento ou a skill: é por esse nome que o `brief` acha a lição.
