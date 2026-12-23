# Outras ações

[← Voltar ao início](../../README.md) · [Todas as skills](README.md)

<img src="../img/nb3-complement.gif" width="480" alt="Dois manequins cinza, um brindando e outro acenando, cada um ao lado do personagem na mesma pose">

`nb3-complement`

Faz o personagem fazer qualquer outra coisa. Primeiro sai um manequim cinza animado, feito por código, para você aprovar o movimento. Depois o Gemini desenha o seu personagem por cima dele.

Usa a mesma pasta de personagem da [`nb3-humanoid`](nb3-humanoid.md), então o que você já aprovou lá serve aqui.

## O que pedir

```text
Faça meu personagem pescar.
```

```text
Quero só o manequim de um golpe de martelo, em 4 quadros.
```

## O que você recebe

- o GIF do manequim, para aprovar antes de gastar imagens
- a folha de sprites da ação e o GIF dela
- um GIF com o manequim e o personagem lado a lado

## Quantas imagens no Gemini

De 1 a 4 por direção:

- **1** em 32 e 48 px;
- **2** em 64 e 128 px;
- **3 ou 4** em 128 px, quando a ação é larga, como um golpe de espada.

A conta é para 8 quadros. Com 4 quadros, 64 e 128 px gastam a metade. O Claude diz o número certo antes de começar. O manequim sozinho não gasta nenhuma.

## As 31 ações prontas

- **Dia a dia:** abrir porta, acenar, aplaudir, comemorar, conversar, dançar, discutir, espreguiçar, ler, pegar do chão, reverência, rezar, tocar flauta
- **Comer e descansar:** beliscar em pé, brindar com chá, comer de uma tigela, cochilar na mesa, dormir
- **Trabalho:** cortar lenha, empurrar, minerar, pescar, regar, procurar com a lanterna
- **Combate:** atacar com espada, conjurar com cajado, levar dano, cair morto
- **Emoção:** levar um susto, suspirar, tremer de medo

Qualquer outra sai de uma descrição sua.

## O que já foi testado

Brindar em 64 px e acenar em 128 px, os dois na diagonal e na imagem acima. O brinde precisou de mais de uma tentativa no Gemini, para acertar o tamanho do pixel, a xícara, os olhos de um quadro e a saia da segunda metade. Os 31 manequins já saem prontos, mas as outras ações ainda não foram vestidas com um personagem.

## Limites

- Não desenha móveis nem cenário. Quem senta, senta no ar, e a cadeira é do jogo.
- Não faz a vista de lado, de jogo de plataforma.
- Com duas imagens por direção, a roupa pode mudar um pouco no meio. A skill não corrige isso por código: ela mede a diferença, diz que parte de que quadro destoa e escreve o pedido de correção para você colar no Gemini.

## Detalhes

[`SKILL.md`](../../skills/nb3-complement/SKILL.md) tem o método, e [`ACOES.md`](../../skills/nb3-complement/ACOES.md) ensina a escrever uma ação nova.
