# nb3-pixel

Conjunto de skills do Claude para fazer a arte em pixel de um jogo no site grátis do Gemini (Nano Banana). O usuário gera as imagens no site; a skill entrega cada prompt pronto, confere cada imagem que volta e monta o resultado no tamanho e com a paleta do jogo.

Todas as skills leem o mesmo arquivo de estilo do projeto, então personagens, objetos, cenário e efeitos saem com o mesmo pixel, o mesmo contorno e as mesmas cores.

## As skills

| Skill | O que faz |
| :- | :- |
| [`nb3-humanoid`](skills/nb3-humanoid/) | Personagem animado (andar, correr, parado, pular) numa folha de sprites: top-down de 4 direções, isométrico de 8 ou de lado (plataforma), em 32, 48 ou 64 px. Parte de um sprite que o jogo já tem, de um desenho ou foto, ou só de uma descrição. |
| [`nb3-complement`](skills/nb3-complement/) | Qualquer outra ação para um personagem humanoide (brindar, saudar, conversar, sentar, pescar, minerar, lutar, conjurar ou a que o usuário descrever), em 4 ou 8 quadros. Faz o manequim cinza animado por código, com 31 ações prontas, e depois veste o personagem nele pelo site. Usa a mesma pasta de personagem da `nb3-humanoid`. |
| [`nb3-non-humanoid`](skills/nb3-non-humanoid/) | Criaturas não humanoides (quadrúpedes como cão, gato, porco e raposa; voadores como morcego, pássaro e gavião; aranha; fantasma, fantasma do tamanho de uma pessoa e slime) com parado, mover, correr, atacar, dano e morte, 8 quadros cada, sobre bonecos cinza feitos por código para cada corpo. Começa por uma folha de 4 poses (diagonal, frente, costas e lado). |
| [`nb3-objects`](skills/nb3-objects/) | Objetos e itens (baú, barril, tocha, poção, ícones de inventário), até 12 numa imagem só, e animações curtas de um objeto (baú abrindo, tocha acesa, moeda girando), de 2 a 6 quadros. |
| [`nb3-scene`](skills/nb3-scene/) | Cenário como texturas que repetem sem junta: chão, parede em faixas (papel, lambri, rodapé), teto ou topo das paredes, variações (mancha, desgaste) e peças da parede (porta, janela), mais um cômodo de prova com o personagem e o atlas para o jogo, para tilemap top-down 2D e paredes e chão de jogo 3D. Também a cena inteira de um fundo de jogo de lado, pintada de uma vez e separada em camadas de parallax, com prévia animada e cena do Godot (`fundo.py`). |
| [`nb3-particle`](skills/nb3-particle/) | Efeitos e partículas (buraco negro, projétil, explosão, cometa, fogo, raio, gelo, cura, veneno ou o que o usuário descrever), em 4 ou 8 quadros. Faz o manequim cinza animado do efeito por código, com 15 prontos, e tira dele uma guia em fios rasgados; o site pinta uma imagem só por cima dela, nas cores que combinam com cada efeito, ou em outras que o usuário pedir; a skill anima a pintura por código e entrega folha, brilho em separado e GIF. Traz também quatro efeitos só por código (buraco negro, portal, corte de lâmina, carregar energia) e faz partículas soltas para o motor. |

Próximas, ainda não feitas: cenário isométrico e outras que o jogo pedir. Cada uma entra como uma pasta nova em `skills/`.

## O estilo do projeto

O arquivo `pixel_estilo.json` fica na pasta do jogo e guarda o que tudo no jogo tem em comum: formato e vista dos personagens, tamanho do tile, paleta em palavras e a paleta travada (`palette_hex`), direção da luz, contorno, tons de sombra e a imagem âncora (o visual aprovado).

- As skills leem o arquivo com o mesmo código, `tools/estilo.py`, e cada uma leva a sua cópia dele (e de `tools/palette.py`, `tools/doctor.py` e `tools/snap.py`). Quem mudar uma cópia muda as outras; o script de zips confere se estão iguais.
- `walk.py style` (nb3-humanoid), `comp.py style` (nb3-complement), `cria.py style` (nb3-non-humanoid), `obj.py style` (nb3-objects), `cena.py style` (nb3-scene) e `fx.py style` (nb3-particle) mostram o estilo achado, e `--new` cria um.
- Sem o arquivo, tudo funciona com os padrões: luz de cima à esquerda, contorno escuro, 3 tons.

## Ordem de uso

Numa sessão nova, cada skill começa pelo `doctor` (`walk.py doctor`, `comp.py doctor`, `cria.py doctor`, `obj.py doctor`, `cena.py doctor`, `fx.py doctor`), que confere o Python, o `pillow`, o `numpy` e os arquivos da skill antes do primeiro personagem ou objeto.

1. **O primeiro personagem** com a `nb3-humanoid`. Depois que o `ref1` dele for aprovado, a skill oferece criar o `pixel_estilo.json` com a paleta e a imagem âncora desse `ref1`.
2. **Os outros personagens**, que herdam do estilo o formato, a vista, a luz e as cores, e as **criaturas** com a `nb3-non-humanoid`, com o mesmo estilo. As **ações específicas** de cada personagem vêm da `nb3-complement`, sem refazer a folha de poses dele.
3. **Objetos e itens** com a `nb3-objects`, que usa o mesmo estilo. Num projeto que começa pelos objetos, a `nb3-objects` cria o estilo e a primeira folha aprovada vira a imagem âncora.
4. **Cenário** com a `nb3-scene`, com o mesmo estilo: uma folha de objetos aprovada pode ser a imagem de visual (`look`) das texturas, e o cômodo de prova confere a escala com o personagem.
5. **Efeitos** com a `nb3-particle`, com o mesmo estilo: a magia de um personagem, o golpe, a poeira do pouso.

## Instalar

### No claude.ai, uma skill de cada vez

Monte os zips e suba cada um na parte de Skills das configurações do claude.ai:

```bash
python scripts/build_zips.py
```

Os zips ficam em `dist/` (`nb3-humanoid.zip`, `nb3-complement.zip`, `nb3-non-humanoid.zip`, `nb3-objects.zip`, `nb3-scene.zip`, `nb3-particle.zip`). Para uma só: `python scripts/build_zips.py nb3-objects`.

### No Claude Code, todas de uma vez

O repositório é um plugin e um marketplace ao mesmo tempo. Dentro do Claude Code:

```
/plugin marketplace add k4lmtl/nb3-pixel
/plugin install nb3-pixel@nb3-pixel
```

As skills aparecem como `nb3-pixel:nb3-humanoid`, `nb3-pixel:nb3-complement`, `nb3-pixel:nb3-non-humanoid`, `nb3-pixel:nb3-objects`, `nb3-pixel:nb3-scene` e `nb3-pixel:nb3-particle`. Como o repositório é privado, o git do computador precisa ter acesso a ele sem pedir senha, por exemplo com `gh auth login` e depois `gh auth setup-git`. Para pegar mudanças novas: `/plugin marketplace update nb3-pixel`.

As ferramentas das skills precisam de Python com `pillow` e `numpy`.

## Estrutura

```
nb3-pixel/
├── .claude-plugin/
│   ├── plugin.json        o plugin do Claude Code
│   └── marketplace.json   o marketplace com esse plugin
├── skills/
│   ├── nb3-humanoid/          SKILL.md, PROMPTS.md, cards/, tools/, LICENSE
│   ├── nb3-complement/    SKILL.md, ACOES.md, PROMPTS.md, acoes/, cards/, tools/, LICENSE
│   ├── nb3-non-humanoid/  SKILL.md, PROMPTS.md, cards/, tools/, LICENSE
│   ├── nb3-objects/       SKILL.md, PROMPTS.md, cards/, tools/, LICENSE
│   ├── nb3-scene/         SKILL.md, PROMPTS.md, FUNDO.md, cards/, tools/, LICENSE
│   └── nb3-particle/      SKILL.md, MANEQUIM.md, PINTURA.md, EFEITOS.md, manequins/, efeitos/, receitas/, exemplos/, tools/, LICENSE
├── scripts/
│   └── build_zips.py      um zip por skill, para o claude.ai
└── README.md
```

Cada pasta em `skills/` é completa sozinha: tem as próprias ferramentas, imagens e licença.

## Nova skill

1. Crie `skills/<nome>/` com um `SKILL.md` cujo `name` é igual a `<nome>`.
2. Se ela ler o estilo, copie `tools/estilo.py`, `tools/palette.py`, `tools/doctor.py` e `tools/snap.py` de uma skill que já tem.
3. Ponha uma linha na tabela acima e rode `python scripts/build_zips.py <nome>`.

O claude.ai aceita no máximo 200 arquivos por skill, e o script para se alguma passar disso. Ele também para se houver arquivo compactado dentro de uma skill (`.zip`, `.tar`...), que o claude.ai recusa. Por isso a nb3-humanoid junta as cartas em poucas imagens (`cards/<formato>/<vista>_<ciclo>.png`, com `cards/atlas.json`); `scripts/pack_cards.py` refaz esses atlas a partir das cartas soltas.

O plugin acha a skill nova sozinho, sem mudar o `plugin.json`.

## Licença

Cada skill tem o seu `LICENSE`, com os créditos do que veio de fora (bonecos de referência em CC0, ferramentas de extração e o gerador de bonecos de quadrúpedes em MIT, da skill nb3-pixel-character-craft). Ver [LICENSE](LICENSE).
