---
name: nb3-light
description: "Luz e volume para pixel art: recebe uma folha pronta (personagem, criatura ou objeto das skills nb3, ou qualquer PNG com fundo transparente) e gera por código o mapa de volume (normal map) na mesma grade, quadro a quadro, para a tocha, o luar ou a magia do jogo clarear um lado do desenho e escurecer o outro. Confere o mapa, mostra um GIF com a luz passando, com e sem ele, e entrega shaders e cenas de teste do Godot 4, em 2D (CanvasTexture e PointLight2D) e em mundo 3D (Sprite3D). Use ao pedir normal map, mapa normal, luz dinâmica, volume, relevo ou iluminação em sprite, ou quando o personagem parece um adesivo no cenário. Não desenha nem muda a arte: para criar o personagem use a nb3-humanoid; para o efeito que emite a luz, a nb3-particle."
---

# Luz e volume em pixel art

Um sprite é plano: a luz do jogo clareia o desenho inteiro por igual, e ele parece um adesivo. O **mapa de volume** (normal map) é uma segunda imagem, do mesmo tamanho, que diz para que lado cada pixel está virado. Com ela, a luz da esquerda acende só o lado esquerdo.

**Tudo sai de código**, sem gerador de imagem, e **a folha nunca é alterada**. Ferramentas: `python <pasta desta skill>/tools/luz.py <comando>` (a pasta onde está este SKILL.md), com `--help` em cada comando. Precisa só de Python com `pillow` e `numpy`. Cada folha ganha uma pasta `pixel_luz/<folha>/`. Num projeto Godot, ponha um `.gdignore` em `pixel_luz/` e leve ao jogo só o mapa.

## O que a skill faz e o que é do jogo

- **Da skill:** o mapa, a conferência, a prévia, os shaders e as cenas de teste.
- **Do jogo:** onde ficam as luzes, a cor e a força delas, e o reflexo no chão (o sprite virado para baixo, mais transparente, que não precisa do mapa).
- **O efeito que ilumina** vem da nb3-particle: ponha uma luz no `centro` do `.meta.json` dele, na cor dele. A folha de brilho somada só clareia por cima; ela não usa o mapa.

## Passos

0. **Conferir o ambiente**, uma vez em cada sessão nova: `luz.py doctor`. Pronto quando sai `DOCTOR OK`.
1. **Entender o pedido.** Qual folha, e onde o jogo a mostra: Godot 2D, sprite num mundo 3D ou outro motor. Leia o projeto antes de perguntar. Se o projeto tem `docs/art-bible.md` com a seção `Conjunto nb3`, leia essa seção e as Lições, e use o que já está decidido ali em vez de perguntar; sem ela, nada muda. A folha é a já extraída, com fundo transparente, e não a imagem do site.
2. **Fazer o mapa.** `luz.py map --sheet <folha.png>`. A grade vem do `.meta.json` ao lado da folha, de qualquer skill nb3; sem ele, `--frame 64x64`; um PNG sozinho é um quadro só. Faça uma folha por animação (parado, andar, correr). Pronto quando sai `MAPA OK`. `FALTA` diz o que refazer; `AVISO` pede que você olhe a prévia.
3. **Ver a luz.** `luz.py preview --sheet <folha.png> [--light fogo|luar|lampada|magia|#RRGGBB]` grava em `pixel_luz/<folha>/`:
   - `<folha>_quadros.png`: o desenho, o mapa e a luz de quatro lados. Abra e olhe primeiro: o lado aceso é o da luz, e nenhum material fica com vinco onde devia ser liso.
   - `<folha>_luz.gif`: a luz dando a volta, com e sem o mapa.
   - `<folha>_linhas.gif`: cada direção andando com a luz parada. É onde se vê a luz tremer.
4. **Ajustar**, se preciso, e refazer o mapa:
   - volume demais (meio rosto preto): `--strength 0.7`; de menos: `--strength 1.4`;
   - objeto de faces retas inchado como balão: marque as faces (abaixo).
5. **Mostrar** ao usuário o `_luz.gif` e o `_quadros.png`, e perguntar se o volume está bom.
6. **Levar ao Godot.** `luz.py godot --sheet <folha.png> --out <pasta dentro do projeto>` copia a folha, o mapa, os shaders e duas cenas de teste já ligadas a eles. Fora de um projeto, cria um projeto de teste novo na pasta. Siga [GODOT.md](GODOT.md). Pronto quando o usuário vê a luz passando no jogo.

## Faces retas: baú, geladeira, caixote, livro

A ferramenta supõe que cada parte é redonda, o que serve para corpo, cabelo, roupa e almofada. Uma face reta precisa ser marcada, uma vez por objeto:

1. `luz.py grid --sheet <objeto.png>` grava `<objeto>_regua.png`, o desenho ampliado com régua, e o molde `faces.json`.
2. Leia na régua os cantos de cada face e escreva os pontos, em pixels do desenho, dando a volta na face:

```json
{"faces": [
  {"nome": "frente", "olha": "frente",   "pontos": [[13,20],[24,14],[52,12],[52,108],[13,108]]},
  {"nome": "lado",   "olha": "esquerda", "pontos": [[0,10],[13,19],[13,108],[0,108]]},
  {"nome": "topo",   "olha": "cima",     "pontos": [[2,10],[6,4],[40,4],[50,12],[24,14],[13,19]]}]}
```

3. `luz.py grid --sheet <objeto.png> --faces faces.json` desenha as faces por cima: confira as divisas e refaça o mapa com `map --faces faces.json`.

`olha` é `frente`, `cima`, `baixo`, `esquerda`, `direita`, `frente-esquerda`, `frente-direita`, `frente-cima`, `frente-baixo` ou três números `[x, y, z]` (x para a direita, y para baixo, z para quem vê). `curva`, de 0 a 1, arredonda um pouco a face (um tampo de baú, 0.5). Os pontos podem passar do contorno. O que ficar fora de toda face continua redondo, e o `map` diz quantos pixels são. As mesmas faces valem para todos os quadros da folha: num objeto que muda de forma (baú abrindo), só marque o que fica parado.

## Limites, para dizer ao usuário

- **O volume é suposto pela forma**, não medido. Braço por cima do casaco da mesma cor fica liso com o tronco, comum na vista de costas.
- **Luz já pintada no desenho.** O `map` mede e diz de onde ela vem. Sombra leve não atrapalha. A partir do `AVISO LUZ PINTADA`, a luz do jogo do outro lado mostra as duas sombras, e código não conserta bem: gere o desenho com luz de frente (`"light": "front"` no `pixel_estilo.json`, que as skills nb3 leem).
- **Espelhar.** Não espelhe o arquivo do mapa: a direção ficaria trocada. Rode o `map` na folha que já tem as linhas espelhadas, ou use o `flip_h` do motor como em GODOT.md.
- **Redimensionar ou comprimir** o mapa estraga as direções. Importe sem compressão, sem mipmaps e com filtro Nearest.
- **Chão e parede** que repetem não precisam disto: a luz do motor já funciona numa superfície plana.

## O formato

`<folha>_normal.png` está no padrão **OpenGL** (verde para cima), o que o Godot, o Unity e o Blender leem. Num motor que usa DirectX (Unreal), inverta o canal verde na importação. O `<folha>_normal.meta.json` repete a grade e guarda a força e as faces usadas. `luz.py check --sheet <folha> --map <mapa>` confere um mapa já feito ou vindo de outra ferramenta: tamanho, contorno, comprimento dos vetores, eixos trocados e tremor da luz entre quadros.
