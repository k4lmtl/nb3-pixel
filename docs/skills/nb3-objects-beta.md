# Objetos e ícones (beta)

[← Voltar ao início](../../README.md) · [Todas as skills](README.md)

<img src="../img/nb3-objects-beta.png" width="480" alt="Ícones de espada, escudo, moeda, chave, diamante e pergaminho, e objetos: tocha, barril, baú, vaso e poção">

`nb3-objects-beta`

Faz os objetos do mundo e os ícones do inventário, vários numa imagem só. Cada um sai no tamanho que o jogo pede, de 4 a 96 px. Também anima um objeto em 2 a 6 quadros.

## O que pedir

```text
Faça um baú, um barril, um caixote e uma tocha em 32 px, com a mesma luz dos personagens.
```

```text
Anime o baú abrindo.
```

```text
Quero 12 ícones de 16 px para o inventário: 4 poções, 4 minérios e 4 comidas.
```

## O que você recebe

- um PNG por item, com fundo transparente
- a folha com todos os itens, para aprovar
- por animação, a tira de quadros, o GIF e um JSON com o tempo

## Quantas imagens no Gemini

1 para até 12 itens, e mais 1 por animação. Há 6 modelos de animação prontos: baú abrindo, fogo, porta, moeda girando, brilho e alavanca.

## O que já foi testado

Folhas de objetos e de ícones, e a animação a partir de um item recortado. O jeito atual de animar, com a folha inteira de referência, ainda não foi testado com objetos. Por isso ela ainda é beta.

## Limites

- No máximo 12 itens e 6 quadros por imagem. Um grupo grande vira várias folhas.
- O Gemini às vezes desenha com pixel mais fino que o pedido, e o item sai com o dobro do tamanho. O Claude avisa e diz como usar ou refazer.
- Fogo, magia e explosão ficam melhores na [`nb3-particle`](nb3-particle.md).

## Detalhes

[`SKILL.md`](../../skills/nb3-objects-beta/SKILL.md) tem o método, e [`PROMPTS.md`](../../skills/nb3-objects-beta/PROMPTS.md) explica a ficha dos itens.
