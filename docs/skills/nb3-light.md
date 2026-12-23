# Luz e volume

[← Voltar ao início](../../README.md) · [Todas as skills](README.md)

<img src="../img/nb3-light.gif" width="480" alt="A mesma personagem com uma luz girando em volta: sem o mapa ela clareia por igual, com o mapa só o lado da luz acende">

`nb3-light`

Um sprite é plano, então a luz do jogo clareia o desenho inteiro por igual. Esta skill faz o mapa de volume (normal map), uma segunda imagem que diz para que lado cada pixel está virado. Com ela, a tocha da esquerda acende só o lado esquerdo.

Tudo é feito por código, e a sua folha não muda.

## O que pedir

```text
Faça o mapa de luz desta folha de sprites para o Godot.
```

```text
Meu personagem parece um adesivo no cenário escuro. Dê volume a ele.
```

## O que você recebe

- o mapa, na mesma grade da folha
- um GIF com a luz passando, com e sem o mapa
- para o Godot 4: shaders e duas cenas de teste, em 2D e em 3D

## Quantas imagens no Gemini

Nenhuma. Ela aceita uma folha das outras skills ou qualquer PNG com fundo transparente.

## O que já foi testado

No Godot 4.6.3, com o renderizador Compatibility, em 2D e em 3D. O Forward+, o Mobile e os outros motores ainda não foram testados. O mapa segue o padrão OpenGL, que o Godot, o Unity e o Blender leem.

## Limites

- O volume é uma suposição a partir da forma, e não uma medida.
- Objetos de faces retas, como baú e geladeira, precisam das faces marcadas uma vez. O Claude mostra uma régua para isso.
- Se o desenho já tem sombra forte de um lado, ela briga com a luz do jogo. Peça o desenho com luz de frente.

## Detalhes

[`SKILL.md`](../../skills/nb3-light/SKILL.md) tem o método, e [`GODOT.md`](../../skills/nb3-light/GODOT.md) mostra como ligar o mapa no Godot 4.
