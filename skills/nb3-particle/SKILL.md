---
name: nb3-particle
description: "Efeitos (VFX) e partículas em pixel art para o jogo: explosão, impacto, projétil, buraco negro, portal, magia, fogo, cura, veneno, gelo, aura ou qualquer outro que o usuário descrever, em 4, 8, 12 ou 16 quadros. Desenha, colore e anima tudo por código, nas cores que combinam com o efeito, e entrega folha, brilho em separado e GIF; traz 15 efeitos prontos, em qualquer cor e tamanho, e as peças de desenho deles para criar outros no mesmo nível, com uma conferência que aponta o que refazer. Também faz o manequim cinza para julgar forma e movimento, analisa um efeito de referência quadro a quadro, anima uma imagem de efeito que o usuário já tem e faz partículas soltas para o motor. Use ao pedir efeito, VFX, partícula, magia, explosão ou aura em pixel art, manequim de efeito, ou ao animar o desenho de um efeito. Para um objeto que se mexe (baú, moeda, tocha com o cabo) use a nb3-objects-beta; para o corpo do personagem, a nb3-complement."
---

# Efeitos e partículas em pixel art

**Tudo sai de código**: a pessoa pede o efeito, e a skill desenha, colore e anima, sem imagem de fora. Um dos 15 prontos sai de quadros guardados. Qualquer outro é um `desenho.py` curto, escrito com as peças dos prontos ([DESENHO.md](DESENHO.md)) e conferido pelo `make`.

Ferramentas: `python <pasta desta skill>/tools/fx.py <comando>` (a pasta onde está este SKILL.md), com `--help` em cada comando. Precisa só de Python com `pillow` e `numpy`. Um efeito mora em `pixel_efeitos/<nome>/`: `efeito.json`, `desenho.py` (num efeito novo), `analise/`, `partes/` e `out/`. Num projeto Godot, ponha um `.gdignore` em `pixel_efeitos/` e copie para o jogo só as folhas prontas.

## O que decide se um efeito é bom

- **O lugar fica, a luz corre.** O núcleo, a base da chama ou o aro não mudam de lugar, mas a matéria dentro deles anda junto com o resto, no mesmo sentido.
- **O traço afina e gira.** Fios, línguas e braços com claro e escuro na mesma forma; uma massa redonda e lisa fica fraca.
- **A matiz anda.** Do escuro ao claro (vermelho, laranja, amarelo) ou no espaço (um lado dourado, o outro rosa), em 4 a 7 tons.
- **A luz vem de dentro.** Miolo claro, borda escura, sem contorno claro.
- **O clarão dura um quadro**, e tudo que explode abre rápido e some devagar.

## Passos

0. **Conferir o ambiente**, uma vez em cada sessão nova: `fx.py doctor`. Pronto quando sai `DOCTOR OK`.
1. **Entender o pedido.** O que é o efeito, onde aparece no jogo (chão, mão, alvo, tela), se repete ou toca uma vez, o tamanho ao lado do personagem e as cores. Leia o projeto e o `pixel_estilo.json` antes de perguntar (`fx.py style --from <pasta do jogo>`). Se o projeto tem `docs/art-bible.md` com a seção `Conjunto nb3`, leia essa seção e as Lições, e use o que já está decidido ali em vez de perguntar; sem ela, nada muda. **Quadros: 4 ou 8** (padrão 8, como os personagens; um efeito novo e `animate` também fazem 12 e 16). Diga o que escolheu.
2. **Analisar a referência**, se houver. Peça um GIF, uma folha ou uma captura, e **o que** o usuário gosta nela; um vídeo não dá para abrir. `fx.py analyze --effect pixel_efeitos/<nome> --ref <arquivo> [--cols 8 --rows 1] [--crop x,y,w,h]`. Abra `analise/<ref>_quadros.png` e olhe um a um. Pronto quando você tem de 3 a 5 regras conferíveis ("o núcleo não muda de tamanho", "a cauda se divide em línguas"). A referência ensina tempo, forma e cor; **não copie o desenho**.
3. **Um pronto serve?** `fx.py models` lista os 15 (projétil, cometa, explosão, impacto, raio, gelo, fogo, cura, veneno, coleta, poeira, corte, portal, buraco negro, carregar); `exemplos/<nome>.gif` mostra cada um. Se o pedido é um deles, ou um deles em outra cor: `fx.py make --effect pixel_efeitos/<nome> --from <pronto> [--colors gelo] [--size 48] [--frames 4|8]` faz tudo e grava em `out/`, sempre igual ao exemplo. Rode de novo na mesma pasta para trocar a cor ou o tamanho. Vá ao passo 6.
4. **Efeito novo**, ou um pronto com outra forma ou outro movimento. **Leia [DESENHO.md](DESENHO.md) inteiro**: ele tem as peças e as regras.
   - Escreva em três linhas o que é, o que fica no lugar, para onde a matéria corre e como acaba.
   - Escolha o modelo pelo **movimento**, não pela cor: voa (projétil, cometa), arde no lugar (fogo), gira ou suga (portal, carregar, buraco negro), brota do chão (cura, veneno, gelo), estoura (explosão, impacto, coleta), risca (corte, raio), assenta (poeira).
   - `fx.py start --effect pixel_efeitos/<nome> --from <modelo>`, mude o `desenho.py`, e `fx.py make --effect pixel_efeitos/<nome>`. Mudar só a rampa não faz um efeito novo.
   - Para julgar forma e movimento antes da cor, `fx.py gray --effect <pasta>` faz o manequim, a prévia cinza (`cinza/previa.gif`). Quem pediu só o manequim para por aqui.
5. **Corrigir até passar.** O `make` diz `REFAÇA <regra>`, onde e como. Mude o `desenho.py` e rode de novo até sair `CORREÇÕES OK` e `ANIMACAO OK`. Não cale uma regra com `ACEITA` só para passar.
6. **Olhar.** Abra `out/quadros.png` e veja os quadros um a um, com a lista de olhar de DESENHO.md: a conferência não enxerga o que a figura parece. É comum refazer duas ou três vezes; mostre só quando você não mudaria mais nada.
7. **Mostrar** o GIF e `quadros.png`, e perguntar se ficou como o usuário queria. Uma correção dele que sirva a qualquer efeito vale para os próximos da conversa.

**Cores.** Combinam com o efeito (a tabela abaixo). `neon` só quando o usuário pedir ou no que for mágico. Duas rampas (`--colors brasa,gelo`): a segunda fica no que está longe do miolo. Cores próprias: uma lista de seis hex, da mais escura à mais clara, em `CORES` do `desenho.py` ou em `cores.principal` do `efeito.json`.

**Tamanho.** Sem `--size`, tudo sai com o mesmo tamanho de pixel e ocupa um espaço parecido, para conviver na mesma cena. `--size` (o lado maior, de 16 a 256) separa o efeito dos outros, e menos de uns 40 pixels perde detalhe: olhe antes de mostrar.

| Efeito | Rampa | Cores |
|---|---|---|
| fogo, cometa, explosão | `brasa`, `cometa`, `explosao` | vinho, vermelho, laranja, amarelo, branco quente |
| impacto, coleta | `impacto`, `ouro` | branco e cinza claro; âmbar e dourado |
| raio | `raio` | só amarelos: ocre, amarelo-limão e quase branco |
| gelo, corte | `gelo`, `aco` | azul-escuro a branco; azul-acinzentado e branco |
| cura, veneno | `cura`, `toxico` | verde com realce dourado; verde-limão com sombra roxa |
| poeira | `poeira` | marrom, areia e creme |
| portal, carregar | `portal`, `eletrico` | violeta e ciano; azul elétrico |
| projétil, buraco negro | `neon`; `neon` e `eletrico` | roxo e magenta; com azul do outro lado |

`fx.py effects` lista todas as rampas. `BRILHO`, em `tools/cores.py`, diz a cor da luz em volta quando a média da rampa não serve.

**O usuário já tem a imagem do efeito** e quer animá-la: siga [IMAGEM.md](IMAGEM.md) (`fx.py check`, `parts` e `animate`).

## Efeitos em camadas e partículas soltas

Um segundo jeito, mais simples, só por código: `fx.py effects` lista quatro efeitos em camadas (buraco negro, portal, corte de lâmina e carregar energia), menores e mais lisos que os do `make`; só quando pedirem algo simples assim. `fx.py new --effect <pasta> --from portal [--colors brasa,ouro]` e `fx.py draw --effect <pasta> [--frames 4|8|12|16] [--size 96]`; os campos estão em [EFEITOS.md](EFEITOS.md). 

**Partículas soltas** para o motor (`CPUParticles2D`, `GPUParticles2D`): `fx.py particles --out <pasta> --colors brasa,gelo [--shapes faisca,estrela] [--cell 9] [--life 6]`. Cada linha é uma partícula, as colunas são a vida dela. Serve para o que muda de lugar a cada vez: chuva de fagulhas, rastro do personagem.

`--lock`, no `make`, no `draw` e no `animate`, leva as cores à paleta do projeto; olhe depois, porque uma paleta sem cores vivas apaga o efeito.

## Entrega

`<efeito>.png` é a folha com fundo transparente, sem borda suave. `<efeito>_brilho.png` tem a mesma grade e vai **atrás, somada** (no Godot, um segundo `Sprite2D` com `CanvasItemMaterial` em `Blend Mode: Add`, no mesmo quadro); sem ela, o efeito só fica mais seco. O `.meta.json` diz o tamanho do quadro, as colunas, os ms, se repete, o `centro` (o ponto que fica no alvo), o quadro do clarão (a hora do som, do tremor de tela e do dano) e o do pico. `fx.py status` mostra o que falta.
