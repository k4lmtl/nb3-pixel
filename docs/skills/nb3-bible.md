# Direção de arte

[← Voltar ao início](../../README.md) · [Todas as skills](README.md)

<img src="../img/nb3-bible.png" width="480" alt="Resumo de uma direção de arte: formato, tile, luz, contorno e uma cor para coletar, curar, perigo e minerar">

`nb3-bible`

Ajuda a decidir o visual do jogo antes de desenhar. O Claude estuda o projeto, propõe cada escolha com o motivo, e você aceita ou muda: o tamanho dos personagens, a câmera, a paleta, a luz, o contorno e a cor de cada função, como perigo e cura.

Ela também lista as artes que faltam e quantas imagens cada uma custa. É opcional: as outras funcionam sem ela.

## O que pedir

```text
Faça a direção de arte do meu jogo e liste os sprites que faltam.
```

```text
O que ainda falta de arte no projeto, e por onde começo?
```

## O que você recebe

- `docs/art-bible.md`, com cada decisão e o motivo
- o `pixel_estilo.json`, que as outras skills leem
- a lista de artes que faltam, com o custo em imagens

## Quantas imagens no Gemini

Nenhuma. Ela não desenha: quem faz a arte são as outras.

## O que já foi testado

Num jogo de teste inventado, com e sem ela. Ainda não foi testada com imagens do Gemini feitas a partir dela.

## Limites

- Ela não apaga nem troca uma decisão já escrita sem você escolher.

## Detalhes

[`SKILL.md`](../../skills/nb3-bible/SKILL.md) tem o método. [Este exemplo](../../skills/nb3-bible/exemplos/art-bible.md) é uma direção de arte preenchida, de um jogo inventado.
