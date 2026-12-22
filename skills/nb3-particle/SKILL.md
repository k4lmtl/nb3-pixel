---
name: nb3-particle
description: "Efeitos (VFX) e partículas em pixel art para o jogo: explosão, impacto, projétil, buraco negro, portal, magia, fogo, cura, veneno, gelo, aura ou qualquer outro que o usuário descrever, em 4, 8, 12 ou 16 quadros. Primeiro faz o manequim cinza animado do efeito, por código, para julgar forma e movimento; depois o site grátis do Gemini (Nano Banana) pinta uma imagem só, por cima de uma guia em fios rasgados tirada dele, nas cores que combinam com o efeito; a skill confere a pintura e a anima por código, com folha, brilho em separado e GIF. Analisa um efeito de referência quadro a quadro, traz quatro efeitos só por código (buraco negro, portal, corte de lâmina, carregar energia) e faz partículas soltas para o motor. Use ao pedir manequim de efeito, efeito, VFX, partícula, magia, explosão ou aura em pixel art, ou ao animar uma pintura de efeito que o usuário já tem. Para um objeto que se mexe (baú, moeda, tocha com o cabo) use a nb3-objects; para o corpo do personagem, a nb3-complement."
---

# Efeitos e partículas em pixel art

**A guia manda, o Gemini pinta, o código anima.** O site pinta bem uma imagem e não mantém o desenho de um quadro para o outro; o código faz movimento exato, volta que fecha e tempo certo. O caminho é um só:

1. um **manequim cinza** animado, por código, para aprovar forma e movimento;
2. dele sai a **guia rasgada**: os mesmos volumes em fios cinza, com a borda partida, no pixel certo;
3. o usuário gera **uma pintura só** no site, por cima da guia;
4. daqui saem os **4 ou 8 quadros**, com as cores e os traços da pintura.

Ferramentas: `python <pasta desta skill>/tools/fx.py <comando>` (a pasta onde está este SKILL.md), com `--help` em cada comando. Precisa só de Python com `pillow` e `numpy`. Um efeito mora em `pixel_efeitos/<nome>/`: `efeito.json`, `analise/`, `raw/`, `partes/` e `out/`. Num projeto Godot, ponha um `.gdignore` em `pixel_efeitos/` e copie para o jogo só as folhas prontas.

## O que decide se um efeito é bom

- **Uma coisa fica parada.** O núcleo, a base da chama ou o aro não mudam de lugar, e o resto se mexe em volta.
- **O traço afina e gira.** Fios, línguas e braços com claro e escuro na mesma forma; uma massa redonda e lisa fica fraca.
- **A matiz anda.** Do escuro ao claro (vermelho, laranja, amarelo) ou no espaço (um lado dourado, o outro rosa), em 4 a 7 tons.
- **A luz vem de dentro.** Miolo claro, borda escura, sem contorno claro.
- **O clarão dura um quadro**, e tudo que explode abre rápido e some devagar.

## Passos

0. **Conferir o ambiente**, uma vez em cada sessão nova: `fx.py doctor`. Pronto quando sai `DOCTOR OK`.
1. **Entender o pedido.** O que é o efeito, onde aparece no jogo (chão, mão, alvo, tela), se repete ou toca uma vez, o tamanho ao lado do personagem e as cores. Leia o projeto e o `pixel_estilo.json` antes de perguntar (`fx.py style --from <pasta do jogo>`). **Quadros: 4 ou 8** (padrão 8, como os personagens; `animate` também faz 12 e 16). Diga o que escolheu.
2. **Analisar a referência**, se houver. Peça um GIF, uma folha ou uma captura, e **o que** o usuário gosta nela; um vídeo não dá para abrir. `fx.py analyze --effect pixel_efeitos/<nome> --ref <arquivo> [--cols 8 --rows 1] [--crop x,y,w,h]`. Abra `analise/<ref>_quadros.png` e olhe um a um. Pronto quando você tem de 3 a 5 regras conferíveis ("o núcleo não muda de tamanho", "a cauda se divide em línguas"). A referência ensina tempo, forma e cor; **não copie o desenho**.
3. **Manequim.** `fx.py mannequins` lista os 15 prontos (projétil, cometa, explosão, impacto, raio, gelo, fogo, cura, veneno, coleta, poeira, corte, portal, buraco negro, carregar). `fx.py mannequin --effect pixel_efeitos/<nome> --from <o mais parecido> [--frames 4|8|ambos]` cria `manequim.json` e a prévia. Para um efeito novo, mude partes, formas e poses seguindo [MANEQUIM.md](MANEQUIM.md) e rode de novo sem `--from`. Abra `manequim/quadros.png` quadro a quadro: o efeito se reconhece sem legenda, cada um tem um movimento **dele** (nem tudo gira), as partes se tocam sem vão. Envie `manequim/previa.gif` e pergunte se o movimento é esse. **Só gaste uma geração depois do sim.** Quem pediu só o manequim para por aqui.
   Depois, `fx.py paint --effect <a mesma pasta> --from manequim` escreve `efeito.json`. O visual é **energia**: seis cores chapadas, claro contra escuro, borda rasgada. **As cores combinam com o efeito**, e cada manequim já traz a sua rampa: fogo em amarelo, laranja e vermelho, gelo em azuis, veneno em verde com sombra roxa, cura em verde e dourado (a tabela está no PINTURA.md). **Quem põe a cor é o Gemini**: o prompt diz as seis cores em hex, onde cada uma fica e um fundo que não some com elas. `--colors neon`, ou qualquer rampa de `fx.py effects`, muda o pedido inteiro; use neon quando o usuário pedir, ou no que for mágico. Num efeito novo, escolha a rampa pelo que ele é, ou escreva em `cores` uma lista de seis cores hex, da mais escura à mais clara. Num efeito novo, escreva `en` em inglês (o que vier como `ESCREVA` é obrigatório). `exemplos/buraco_negro_neon/` (fios finos), `exemplos/projetil_neon/` e `exemplos/explosao_fogo/` (pixel grosso) mostram o resultado.
   - `--look pintado` é a outra escolha, para efeito grande com volume e muitos tons: vai o manequim liso, e aí `cor_en` e o `en` de cada parte entram no pedido, no jeito do [PINTURA.md](PINTURA.md) (`exemplos/buraco_negro/`, `exemplos/explosao/`).
4. **Entregar o pedido.** Confira antes se as cores são as que o usuário quer: elas vão no prompt. `fx.py prompt --effect <pasta>` grava `refs/guia.png` e escreve o prompt. **Abra a guia antes de entregar**: o site pinta por cima dela quase pixel a pixel, então o que não estiver vivo nela também não estará na pintura. Para mudar, mexa em `fios` no `manequim.json` (MANEQUIM.md), nunca descreva formas no texto. Passe ao usuário o roteiro curto (conversa nova no site, anexar a guia, escolher o `FORMATO`, colar o prompt, devolver a imagem original aqui) e o prompt sozinho num bloco ` ```text `. Nunca anexe um desenho pronto nem a folha de quadros: o site copia o primeiro e repete a segunda.
5. **Conferir e separar.** Salve a imagem no caminho de `SALVAR COMO` e rode `fx.py check --effect <pasta> [--size 64]`. Ele mede o pixel e o fundo que vieram, limpa a borda, encaixa a pintura na guia e mostra as partes.
   - `GERAR DE NOVO` (`FUNDO`, `CORTADO`, `VÁRIOS`, `VAZIO`): diga o que falhou e entregue o mesmo prompt numa conversa nova.
   - **Abra `partes/partes.png` e `partes/mapa.png` sempre.** Cada célula tem de mostrar a parte inteira e só ela. O que veio colado, separe com `onde` e rode `fx.py parts` até ficar certo. Partes encostadas são o normal: o que as divide é cor e forma. Um arco que nasce do disco não se corta: os dois são uma parte com `flui` (PINTURA.md, `trilhos`). Mostre as partes ao usuário quando a divisa for escolha sua.
   - Com a guia rasgada, ele diz quanto a pintura ficou no lugar da guia. No buraco negro e na explosão não há partes a separar: a própria guia diz por onde a luz corre e para onde os pedaços voam.
   - Com manequim, as partes saem dele, e o `check` diz quanto a pintura o cobre. Abaixo de 80%, olhe se a pose mudou. `MANEQUIM` quer dizer que o site devolveu o cinza: mesmo pedido, conversa nova.
   - `--fill` fecha os vãos vazios em volta do núcleo, quando o `check` avisa deles.
   - `--size` leva o desenho ao tamanho do jogo; sem ele fica o tamanho pintado. Rodar `check` de novo refaz a proposta; `--keep` mantém o seu `onde` (só no mesmo tamanho).
6. **Animar.** `fx.py animate --effect <pasta> [--frames 4|8]`. Abra `out/quadros.png` ao lado de `partes/limpa.png`: a cor e os traços são os da pintura, nada pula, e o que devia ficar parado ficou. A pintura faz o movimento do manequim: a cauda do projétil se desfaz em pedaços (`desfaz`), a do cometa e a chama ondulam, no buraco negro a luz corre pelos fios sem mexer neles, e a explosão racha em pedaços que voam e somem. Pintura que o usuário já tem, sem manequim: use `flui`. Ajuste os movimentos pela tabela do fim do PINTURA.md. Pronto quando sai `ANIMACAO OK` e você olhou os quadros.
   - **Outra cor?** O caminho é o pedido: `fx.py prompt --effect <pasta> --colors <rampa>` entrega a guia e o prompt com as cores novas, e o Gemini pinta com elas. Extra, para uma pintura que já agrada e só precisa mudar de cor: `fx.py recolor --effect <pasta> --colors <rampa> [--to <pasta nova>]` troca por código, sem gerar de novo; depois, `animate`.
7. **Mostrar.** O GIF **e** `quadros.png`, com a pintura ao lado. Diga com franqueza o que o código não alcança: se o efeito precisa trocar de forma no meio, ofereça uma segunda pintura.

## Só por código

`fx.py effects` lista os quatro prontos: buraco negro, portal, corte de lâmina e carregar energia. Servem quando o usuário não quer passar pelo site. `fx.py new --effect <pasta> --from portal [--colors brasa,ouro]` e `fx.py draw --effect <pasta> [--frames 4|8|12|16] [--size 96]`; os campos estão em [EFEITOS.md](EFEITOS.md). Para um efeito que não é um destes, vá pela pintura.

**Partículas soltas** para o motor (`CPUParticles2D`, `GPUParticles2D`): `fx.py particles --out <pasta> --colors brasa,gelo [--shapes faisca,estrela] [--cell 9] [--life 6]`. Cada linha é uma partícula, as colunas são a vida dela. Serve para o que muda de lugar a cada vez: chuva de fagulhas, rastro do personagem.

`--lock`, no `draw` e no `animate`, leva as cores à paleta do projeto; olhe depois, porque uma paleta sem cores vivas apaga o efeito.

## Entrega

`<efeito>.png` é a folha com fundo transparente, sem borda suave. `<efeito>_brilho.png` tem a mesma grade e vai **atrás, somada** (no Godot, um segundo `Sprite2D` com `CanvasItemMaterial` em `Blend Mode: Add`, no mesmo quadro); sem ela, o efeito só fica mais seco. O `.meta.json` diz o tamanho do quadro, as colunas, os ms, se repete, o `centro` (o ponto que fica no alvo), o quadro do clarão (a hora do som, do tremor de tela e do dano) e o do pico. `fx.py status` mostra o que falta.
