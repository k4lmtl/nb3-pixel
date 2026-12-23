# Art bible

> Exemplo: um jogo inventado, a Mina dos Vaga-lumes.

## Jogo

Um minerador desce uma mina abandonada, visto de cima, só com a lanterna e os vaga-lumes que solta dos cristais (`GDD.md`). Tela de 320×180, até 8 criaturas por sala.

## Pilares visuais

1. **Pouca luz, muita cor onde ela bate.** A mina é fria e apagada; o que brilha é quente ou ciano. É o contraste que dá identidade ao jogo.
2. **Curioso antes de assustador.** Formas redondas, bichos de olhos simples, nada de sangue.

## Tom e paleta

Pedra azul-acinzentada e madeira gasta no fundo. Âmbar só no que é seguro (lanterna, casa). Ciano só no que dá para coletar. Vermelho-alaranjado só em perigo.

## Vocabulário (EN)

chunky rounded shapes, worn oak wood, cold blue-grey stone, dull iron bands, glowing cyan crystal, quiet abandoned mine

## Silhouette test

| Família | O que a silhueta mostra |
|---|---|
| Gente | o capacete largo com a lâmpada na frente |
| Criatura | orelhas ou patas bem separadas do corpo |
| Objeto da mina | o contorno de uso: a alça, o arco, a tampa |
| Item | uma forma só, cheia, sem partes soltas |

## Conjunto nb3

### Estilo

| Campo | Valor | Motivo |
|---|---|---|
| arch | chibi_32 | 320×180 com até 8 criaturas por sala; o minerador atual já tem 32 px |
| view | topdown4 | o jogo é visto de cima |
| direcoes | 4 | o jogo anda em 4 direções |
| tile | 16 | o TileSet da sala é 16×16 |
| palette | Cold desaturated blue-grey mine tones, worn brown wood, with small warm amber accents on lamps and glowing cyan only on crystals. | pilar 1 |
| light | front | a lanterna do jogo já ilumina; sombra pintada de um lado brigaria com ela |
| outline | dark | é o da arte que já existe |
| shading | 3 | em 32 px, mais tons viram ruído |
| palette_hex | | sai da primeira arte aprovada |
| anchor | | a folha de poses do minerador, quando aprovada |
| luz_do_jogo | sim | `PointLight2D` e `CanvasModulate` em `cenas/sala.tscn` |
| quadros | 8 | movimento suave combina com o tom calmo; em 32 px os 8 cabem numa imagem por direção |

### Tamanhos

| Tipo | Skill | Tamanho | Opções | Motivo |
|---|---|---|---|---|
| Gente | nb3-humanoid | 32x32 | | o `arch` |
| Criatura | nb3-non-humanoid | 36x47 | --body voador --tipo morcego | cabe entre duas paredes de 3 tiles |
| Slime de musgo | nb3-non-humanoid | 24x20 | --body flutuante | menor que o minerador, para não assustar |
| Objeto da mina | nb3-objects-beta | 16x16 | --kind objeto | 1 tile |
| Lampião de parede | nb3-objects-beta | 16x24 | --kind objeto | mais alto que largo, mais baixo que o minerador |
| Item | nb3-objects-beta | 16x16 | --kind icone | o quadro do inventário |
| Cenário | nb3-scene | 16x16 | | o tile |
| Topo da parede | nb3-scene | 16x16 | liso | quase preto, para a sala recortar |
| Efeito | nb3-particle | 48 | --from impacto --colors poeira | 1,5 minerador |
| Coleta de cristal | nb3-particle | 40 | --from coleta --colors aqua | a cor de coletar |
| Cura do musgo | nb3-particle | 48 | --from cura --colors cura | a cor de curar |

### Cor por função

| Função | Cor | Rampa da nb3-particle |
|---|---|---|
| coletar | ciano | aqua |
| curar | verde-musgo | cura |
| perigo | vermelho-alaranjado | brasa |
| minerar, pousar | areia | poeira |

### Por skill

- **Todas:** nada de sangue nem caveira.
- **nb3-humanoid:** olhos 1x2 escuros, sem boca; o capacete aparece nas 4 direções.
- **nb3-non-humanoid:** olhos simples, sem dentes à mostra; o slime fica no chão (`"apoio": "chao"`).
- **nb3-scene:** poucas pedras por tile; o chão fica mais escuro que qualquer personagem.
- **nb3-particle:** `neon` não entra neste jogo.
- **nb3-light:** luz de teste `fogo`, a cor da lanterna.

## Inventário

| Família | Elemento | Papel no jogo | Estático ou animação (ação) | Intenção | Estado | Arquivo |
|---|---|---|---|---|---|---|
| Gente | Minerador | o jogador | andar, parado, minerar | | falta | |
| Criatura | Morcego | derruba a lanterna | mover, atacar | | falta | |
| Criatura | Slime de musgo | cura quem pisa nele | parado, mover | | futuro | |
| Objeto da mina | Lampião de parede | acende e marca o caminho | acender | | falta | |
| Objeto da mina | Barril | bloqueia a passagem | estático | | feito | arte/barril.png |
| Item | Picareta | ferramenta | estático | | falta | |
| Item | Cristal | solta vaga-lumes | estático | | feito | arte/cristal.png |
| Item | Poção de musgo | cura | estático | | falta | |
| Cenário | Chão de pedra | a sala | pedra solta, rachadura | | falta | |
| Cenário | Topo da parede | recorta a sala | estático | | falta | |
| Efeito | Pancada na pedra | a picareta acertou (`scripts/mina.gd:4`) | uma vez | dar peso ao golpe | falta | |
| Efeito | Coleta de cristal | pegou um cristal (`scripts/mina.gd:6`) | uma vez | recompensa | falta | |
| Efeito | Cura do musgo | o slime cura | repete | mostrar o que aconteceu | futuro | |

## Lições

- Todas: `arte/bau_antigo.png` (contorno preto, pixel dobrado) não serve de referência.
- Item: brilho em volta do ícone foi recusado; o brilho é do efeito de coleta.
