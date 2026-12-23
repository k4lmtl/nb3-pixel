# Criaturas

[← Voltar ao início](../../README.md) · [Todas as skills](README.md)

<img src="../img/criaturas.png" width="820" alt="As 11 criaturas de exemplo: cão, gato, porco, raposa, morcego, pássaro, gavião, aranha, slime, fantasma e fantasma grande">

`nb3-non-humanoid`

Cria bichos, monstros e assombrações. Cada corpo tem um boneco cinza próprio, feito por código, que dá as poses ao Gemini:

- **quadrúpedes:** cão, gato, porco, raposa, e parecidos como lobo e rato;
- **voadores:** morcego, pássaro, gavião;
- **muitas patas:** aranha, inseto, caranguejo;
- **flutuantes:** fantasma, olho flutuante, slime.

Cada criatura pode ter até 6 animações de 8 quadros: parado, mover, correr, atacar, levar dano e morrer.

## O que pedir

```text
Crie um lobo cinza de olhos amarelos, visto de cima, que anda, ataca e morre.
```

```text
Preciso de um slime azul para um jogo de lado, parado e pulando.
```

## O que você recebe

- a folha da criatura parada, para aprovar
- uma folha de sprites por animação, com um JSON do tempo de cada quadro
- os GIFs

## Quantas imagens no Gemini

1 para a folha de poses. Depois, por animação, **6** num jogo visto de cima (3 direções) ou **2** num jogo de lado. Uma criatura pequena pode gastar menos, porque as direções cabem juntas.

## O que já foi testado

As folhas das 11 criaturas da imagem acima vieram do Gemini. O jeito atual de animar, com a folha inteira de referência, foi testado com quatro delas (raposa, gavião, aranha e slime) se movendo de lado, com 8 quadros por imagem. As outras animações e direções ainda não foram testadas. Olhe a primeira imagem de cada animação com cuidado, em especial o tamanho dos voadores.

## Limites

- Não tem vista isométrica.
- O Gemini costuma desenhar os bichos maiores do que o pedido. A skill mede e reduz tudo na mesma escala.
- Fantasma e olho flutuante não têm "mover" por padrão: o jogo usa a animação de parado, que já balança.

## Detalhes

[`SKILL.md`](../../skills/nb3-non-humanoid/SKILL.md) tem o método, e [`PROMPTS.md`](../../skills/nb3-non-humanoid/PROMPTS.md) explica a ficha da criatura.
