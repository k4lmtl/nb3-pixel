---
name: nb3-particle
description: "Efeitos (VFX) e partículas em pixel art para o jogo: explosão, impacto, projétil, buraco negro, portal, magia, fogo, cura, veneno, gelo, aura ou qualquer outro que o usuário descrever, em 4, 8, 12 ou 16 quadros. Desenha, colore e anima tudo por código, nas cores que combinam com o efeito, e entrega folha, brilho em separado e GIF; traz 15 efeitos prontos, em qualquer cor e tamanho, para usar, mudar ou combinar. Também faz o manequim cinza para julgar forma e movimento, analisa um efeito de referência quadro a quadro, anima uma imagem de efeito que o usuário já tem e faz partículas soltas para o motor. Use ao pedir efeito, VFX, partícula, magia, explosão ou aura em pixel art, manequim de efeito, ou ao animar o desenho de um efeito. Para um objeto que se mexe (baú, moeda, tocha com o cabo) use a nb3-objects; para o corpo do personagem, a nb3-complement."
---

# Efeitos e partículas em pixel art

**Tudo sai de código**: a pessoa pede o efeito, e a skill desenha, colore e anima, sem imagem de fora. Um efeito é um `manequim.json`: poucos volumes e o movimento deles. Dele saem o traço, a cor e os quadros.

Ferramentas: `python <pasta desta skill>/tools/fx.py <comando>` (a pasta onde está este SKILL.md), com `--help` em cada comando. Precisa só de Python com `pillow` e `numpy`. Um efeito mora em `pixel_efeitos/<nome>/`: `efeito.json`, `manequim.json`, `analise/`, `partes/` e `out/`. Num projeto Godot, ponha um `.gdignore` em `pixel_efeitos/` e copie para o jogo só as folhas prontas.

## O que decide se um efeito é bom

- **Uma coisa fica parada.** O núcleo, a base da chama ou o aro não mudam de lugar, e o resto se mexe em volta.
- **O traço afina e gira.** Fios, línguas e braços com claro e escuro na mesma forma; uma massa redonda e lisa fica fraca.
- **A matiz anda.** Do escuro ao claro (vermelho, laranja, amarelo) ou no espaço (um lado dourado, o outro rosa), em 4 a 7 tons.
- **A luz vem de dentro.** Miolo claro, borda escura, sem contorno claro.
- **O clarão dura um quadro**, e tudo que explode abre rápido e some devagar.

## Passos

0. **Conferir o ambiente**, uma vez em cada sessão nova: `fx.py doctor`. Pronto quando sai `DOCTOR OK`.
1. **Entender o pedido.** O que é o efeito, onde aparece no jogo (chão, mão, alvo, tela), se repete ou toca uma vez, o tamanho ao lado do personagem e as cores. Leia o projeto e o `pixel_estilo.json` antes de perguntar (`fx.py style --from <pasta do jogo>`). **Quadros: 4 ou 8** (padrão 8, como os personagens; um efeito novo e `animate` também fazem 12 e 16). Diga o que escolheu.
2. **Analisar a referência**, se houver. Peça um GIF, uma folha ou uma captura, e **o que** o usuário gosta nela; um vídeo não dá para abrir. `fx.py analyze --effect pixel_efeitos/<nome> --ref <arquivo> [--cols 8 --rows 1] [--crop x,y,w,h]`. Abra `analise/<ref>_quadros.png` e olhe um a um. Pronto quando você tem de 3 a 5 regras conferíveis ("o núcleo não muda de tamanho", "a cauda se divide em línguas"). A referência ensina tempo, forma e cor; **não copie o desenho**.
3. **Desenhar, colorir e animar.** `fx.py mannequins` lista os 15 prontos (projétil, cometa, explosão, impacto, raio, gelo, fogo, cura, veneno, coleta, poeira, corte, portal, buraco negro, carregar); `exemplos/<nome>.gif` mostra cada um. `fx.py make --effect pixel_efeitos/<nome> --from <o mais parecido>` faz tudo e grava em `out/`. Um pronto sai dos quadros dele, guardados em `quadros/`, sempre igual ao exemplo. `--colors`, `--size` e `--frames 4|8` mudam a cor, o tamanho e os quadros; rode de novo na mesma pasta para trocar. 12 e 16 quadros são só para efeito novo.
   - **As cores combinam com o efeito** (a tabela abaixo). `neon` só quando o usuário pedir ou no que for mágico. Duas rampas (`--colors brasa,gelo`): a segunda fica no que está longe do miolo. Cores próprias: em `efeito.json`, `cores.principal` pode ser uma lista de seis hex, da mais escura à mais clara.
   - **`--size`** é o lado maior do desenho, de 16 a 256 pixels; sem ele, os 15 saem com o mesmo tamanho de pixel e ocupam um espaço parecido, para conviver na mesma cena. Mudar o tamanho de um só o separa dos outros, e menos de uns 40 pixels perde detalhe: olhe antes de mostrar.
   - **Efeito novo:** parta do mais parecido, mude partes, formas, poses e cores em `manequim.json` seguindo [MANEQUIM.md](MANEQUIM.md) e rode `make` de novo, sem `--from`. Com o manequim mudado, os quadros do pronto não valem mais e o código redesenha o efeito: mudou só a pose, anima o desenho de `desenhos/`; mudou a forma, refaz em fios. O `make` diz qual usou, e o resultado não fica igual ao pronto. Um efeito que troca de forma (bolha que estoura, nuvem que se abre, braços que giram) fica melhor **desenhado quadro a quadro**: `"quadro_a_quadro": true` e um `traco` em cada forma, como em veneno, portal, carregar e poeira.
   - **Dúvida sobre forma ou movimento?** Antes da cor, `fx.py mannequin --effect <pasta> [--from <pronto>] [--frames 4|8|ambos]` faz a prévia cinza (`manequim/previa.gif`). Quem pediu só o manequim para por aqui.
4. **Conferir.** Abra `out/quadros.png` e olhe um a um: o efeito se reconhece sem legenda, nada pula na volta, o que devia ficar parado ficou, e a cor mais escura aparece num fundo escuro. Se algo falhar, mude o `manequim.json` e rode de novo. Pronto quando sai `ANIMACAO OK` e você olhou os quadros.
5. **Mostrar** o GIF e `quadros.png`, e perguntar se ficou como o usuário queria.

| Efeito | Rampa | Cores |
|---|---|---|
| fogo, cometa, explosão | `brasa`, `cometa`, `explosao` | vinho, vermelho, laranja, amarelo, branco quente |
| impacto, coleta | `impacto`, `ouro` | bronze, amarelo e branco; âmbar e dourado |
| raio | `raio` | só amarelos: ocre, amarelo-limão e quase branco |
| gelo, corte | `gelo`, `aco` | azul-escuro a branco; azul-acinzentado e branco |
| cura, veneno | `cura`, `toxico` | verde com realce dourado; verde-limão com sombra roxa |
| poeira | `poeira` | marrom, areia e creme |
| portal, carregar | `portal`, `eletrico` | violeta e ciano; azul elétrico |
| projétil, buraco negro | `neon`; `neon` e `eletrico` | roxo e magenta; com azul do outro lado |

`fx.py effects` lista todas as rampas. `BRILHO`, em `tools/cores.py`, diz a cor da luz em volta quando a média da rampa não serve.

**O usuário já tem a imagem do efeito** e quer animá-la: siga [IMAGEM.md](IMAGEM.md) (`fx.py check`, `parts` e `animate`).

## Efeitos em camadas e partículas soltas

Um segundo jeito, mais simples, só por código: `fx.py effects` lista quatro efeitos em camadas (buraco negro, portal, corte de lâmina e carregar energia), menores e mais lisos que os do `make`. `fx.py new --effect <pasta> --from portal [--colors brasa,ouro]` e `fx.py draw --effect <pasta> [--frames 4|8|12|16] [--size 96]`; os campos estão em [EFEITOS.md](EFEITOS.md). Para um efeito que não é um destes, use o `make`.

**Partículas soltas** para o motor (`CPUParticles2D`, `GPUParticles2D`): `fx.py particles --out <pasta> --colors brasa,gelo [--shapes faisca,estrela] [--cell 9] [--life 6]`. Cada linha é uma partícula, as colunas são a vida dela. Serve para o que muda de lugar a cada vez: chuva de fagulhas, rastro do personagem.

`--lock`, no `make`, no `draw` e no `animate`, leva as cores à paleta do projeto; olhe depois, porque uma paleta sem cores vivas apaga o efeito.

## Entrega

`<efeito>.png` é a folha com fundo transparente, sem borda suave. `<efeito>_brilho.png` tem a mesma grade e vai **atrás, somada** (no Godot, um segundo `Sprite2D` com `CanvasItemMaterial` em `Blend Mode: Add`, no mesmo quadro); sem ela, o efeito só fica mais seco. O `.meta.json` diz o tamanho do quadro, as colunas, os ms, se repete, o `centro` (o ponto que fica no alvo), o quadro do clarão (a hora do som, do tremor de tela e do dano) e o do pico. `fx.py status` mostra o que falta.
