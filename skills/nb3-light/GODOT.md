# O mapa no Godot 4

Testado no Godot 4.6.3 com o renderizador Compatibility: luz dos quatro lados, em 2D e em 3D, com `Sprite`, `AnimatedSprite` e `flip_h`. Não foi testado no Forward+ nem no Mobile; os shaders usam só recursos comuns aos três.

`luz.py godot --out <pasta>` já deixa tudo ligado em `teste_2d.tscn` e `teste_3d.tscn`. Abra a cena e rode com F6: a luz dá a volta no personagem andando. A partir daí, copie para o jogo o que precisa.

## Importar

A folha e o mapa vão com um `.import` pronto, que o Godot respeita na primeira vez. Se você copiar os arquivos à mão, na aba Importar: **Compress Mode: Lossless**, **Normal Map: Disabled**, **Mipmaps: desligado**, **Detect 3D > Compress To: Disabled**. Sem o último, o Godot recomprime a textura quando ela aparece em 3D e o pixel borra.

## Jogo 2D

1. Na textura do `Sprite2D`, crie um **CanvasTexture**: a folha em *Diffuse*, o mapa em *Normal Map*, *Texture Filter* em Nearest. `Hframes`, `Vframes` e a animação ficam como já eram.
2. Num `AnimatedSprite2D`, salve o CanvasTexture como `.tres` e use-o como *Atlas* do `AtlasTexture` de cada quadro.
3. Escureça a cena com `CanvasModulate` e ponha `PointLight2D`. **Height** é a distância da luz à frente do desenho: comece com metade da altura do personagem, em pixels. Em 0 a luz raspa o sprite e quase nada acende.
4. A luz padrão sai em degradê. Para degraus chapados, um `ShaderMaterial` com `sprite_luz_2d.gdshader` no sprite; `degraus` diz quantos.

O `flip_h` do sprite já corrige o mapa sozinho.

## Personagem num mundo 3D

1. No `Sprite3D` ou `AnimatedSprite3D`, *Geometry > Material Override*: um `ShaderMaterial` com `sprite_luz_3d.gdshader`. Ponha a folha em `folha` e o mapa em `mapa`. O recorte do quadro vem do próprio sprite, então o mapa troca junto com a animação.
2. Uma folha por animação: ao trocar de animação, troque os dois juntos.

```gdscript
func usa(folha: Texture2D, mapa: Texture2D) -> void:
	$Sprite3D.texture = folha
	var m := $Sprite3D.material_override as ShaderMaterial
	m.set_shader_parameter("folha", folha)
	m.set_shader_parameter("mapa", mapa)
```

3. `encara`: 0 deixa o sprite como está na cena; 1 gira em pé para a câmera; 2 encara a câmera de frente. Com o shader no lugar, o *Billboard* do próprio sprite não vale mais.
4. `espelhado`: ligue junto com o `flip_h`. Em 3D o Godot vira o desenho e não vira o mapa.
5. Se vários personagens usam o mesmo material, marque *Local to Scene* ou dê um material a cada um, senão a folha de um aparece no outro.

O shader pede Godot 4.4 ou mais novo. Num mais antigo, apague o trecho do `LIGHT_VERTEX`.

**Sem shader:** um `StandardMaterial3D` com *Albedo* e *Normal Map*, *Sampling* em Nearest e *Transparency* em Alpha Scissor também funciona, com luz em degradê.

## Ficou estranho?

Diga ao usuário a causa e pergunte antes de mudar o mapa, a importação ou a cena dele.

| O que se vê | Causa |
|---|---|
| a luz de cima acende embaixo | mapa no formato DirectX: `luz.py check` diz; refaça com o `map` |
| a luz da esquerda acende a direita | arquivo do mapa espelhado, ou `flip_h` em 3D sem `espelhado` |
| pixel borrado ou manchado | compressão ou mipmap na importação |
| o personagem fica todo escuro perto da luz | a luz está atrás dele: traga-a para a frente ou suba o *Height* |
| nada muda com o mapa | em 2D, o sprite ainda usa o PNG e não o CanvasTexture; em 3D, falta o Material Override |
