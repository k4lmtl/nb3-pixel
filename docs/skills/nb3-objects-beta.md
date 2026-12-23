# Objetos e ícones (beta)

[← Voltar ao início](../../README.md) · [Todas as skills](README.md)

<img src="../img/nb3-objects-beta.png" width="480" alt="Ícones de espada, escudo, moeda, chave, diamante e pergaminho, e objetos: tocha, barril, baú, vaso e poção">

`nb3-objects-beta`

Faz os objetos do mundo e os ícones do inventário, vários numa imagem só. Cada um sai no tamanho que o jogo pede, de 4 a 96 px. Também anima um objeto da folha em 8 quadros, como um baú abrindo.

<img src="../img/bau_abrindo.gif" width="215" alt="Baú de carvalho abrindo a tampa e fechando de volta">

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

## Os quatro passos

1. **A folha.** Você vê uma folha de exemplo, recebe a imagem das caixas cinza e o pedido, e cria os seus objetos no Gemini.
2. **A animação.** Vão a sua folha e os manequins cinza dos 8 quadros, cada parte num tom. O pedido diz qual objeto se mexe.
3. **A segunda metade,** só se o objeto for grande demais para os 8 quadros numa imagem.
4. **A montagem.** O Claude recorta os quadros, confere cada um e monta a tira e o GIF.

## O que você recebe

- um PNG por item, com fundo transparente
- a folha com todos os itens, para aprovar
- por animação, a tira de 8 quadros, o GIF e um JSON com o tempo; o baú, a porta e a alavanca voltam com os mesmos quadros de trás para a frente

## Quantas imagens no Gemini

1 para até 12 itens, e mais 1 por animação. Um objeto com mais de 56 px de largura ou 64 de altura, já com o movimento, pede 2. Há 6 modelos de animação prontos: baú abrindo, fogo, porta, moeda girando, brilho e alavanca.

## O que já foi testado

Folhas de objetos e de ícones, e o baú abrindo em 8 quadros numa imagem só, certo na primeira geração. Fogo, porta, moeda, brilho e alavanca usam o mesmo método, mas ainda não foram testados com imagem do Gemini, nem as animações em duas metades. Por isso ela ainda é beta.

## Limites

- No máximo 12 itens por folha. Um grupo grande vira várias folhas.
- Os manequins do baú e da porta são de frente. Na vista isométrica, essas duas animações saem com caixas no lugar deles, em 4 quadros.
- O Gemini às vezes desenha com pixel mais fino que o pedido, e o item sai com o dobro do tamanho. O Claude avisa e diz como usar ou refazer.
- Fogo, magia e explosão ficam melhores na [`nb3-particle`](nb3-particle.md).

## Detalhes

[`SKILL.md`](../../skills/nb3-objects-beta/SKILL.md) tem o método, e [`PROMPTS.md`](../../skills/nb3-objects-beta/PROMPTS.md) explica a ficha dos itens. O pedido completo do baú está em [`cards/exemplos/bau_abrindo`](../../skills/nb3-objects-beta/cards/exemplos/bau_abrindo).
