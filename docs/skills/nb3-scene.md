# Cenário

[← Voltar ao início](../../README.md) · [Todas as skills](README.md)

<img src="../img/nb3-scene.gif" width="480" alt="Caverna azulada com quatro camadas que se movem em velocidades diferentes">

`nb3-scene`

Faz dois tipos de cenário:

- **texturas que repetem sem junta**, para montar o mapa: chão, parede em faixas (papel, lambri, rodapé), teto, porta, janela e variações com mancha e desgaste. Servem para tilemap visto de cima e para as paredes de um jogo 3D;
- **o fundo inteiro de uma fase de lado**, separado em camadas que andam em velocidades diferentes (parallax).

## O que pedir

```text
Faça um chão de pedra e uma parede de tijolo em tiles de 32 px, com 3 variações do chão.
```

```text
Crie o fundo de uma cidade à noite, com 4 camadas de parallax, para um jogo de plataforma.
```

## O que você recebe

- os tiles soltos, e todos juntos numa imagem com um JSON
- um cômodo de prova com o seu personagem dentro, para ver a escala
- no fundo de fase: cada camada em PNG, um GIF da câmera andando e uma cena do Godot com `Parallax2D`

## Quantas imagens no Gemini

1 por superfície, e mais 1 para as variações dela. Se a junta aparecer, mais 1 para o conserto. Um fundo com 4 camadas gasta 5.

## O que já foi testado

Chão de madeira e parede de papel com lambri, com porta, janela e manchas, e a caverna da imagem acima, com 4 camadas numa tela de 256×144.

## Limites

- Não faz cenário isométrico, nem uma cena vista de cima pintada inteira.
- Móveis e objetos ficam com a [`nb3-objects-beta`](nb3-objects-beta.md).
- O tamanho recomendado para a tela do fundo é 256×144, perto do máximo. Num jogo maior, amplie no motor.
- A cena pronta do Godot pede a versão 4.3 ou mais nova. Em outro motor, o JSON diz a ordem e a velocidade de cada camada.

## Detalhes

[`SKILL.md`](../../skills/nb3-scene/SKILL.md) cobre as texturas, [`FUNDO.md`](../../skills/nb3-scene/FUNDO.md) cobre o parallax, e [`PROMPTS.md`](../../skills/nb3-scene/PROMPTS.md) explica as fichas.
