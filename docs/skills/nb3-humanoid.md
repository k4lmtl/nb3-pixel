# Personagens

[← Voltar ao início](../../README.md) · [Todas as skills](README.md)

<img src="../img/nb3-humanoid.gif" width="480" alt="Quatro personagens andando, nos tamanhos 32, 48, 64 e 128 px">

`nb3-humanoid`

Cria um personagem humanoide e o anima andando, correndo e parado, em 8 quadros. Parte de um sprite que o jogo já tem, de um desenho ou foto, ou só de uma descrição.

Primeiro sai uma folha com o personagem parado em 4 poses. Você ajusta e aprova essa folha, e só depois vem a animação.

## O que pedir

```text
Crie um personagem em pixel art de 64 px, visto de cima, andando em 4 direções.
É uma padeira de avental branco e lenço amarelo.
```

```text
Tenho este desenho. Faça dele um personagem de 32 px para o meu jogo.
```

## O que você recebe

- a folha de 4 poses aprovada (`entrega/folha_4_poses.png`)
- a folha de sprites da animação, com uma linha por direção
- um GIF de cada direção
- a paleta do personagem, que as próximas animações usam

## Quantas imagens no Gemini

| Formato | Tamanho do quadro | Folha de poses | Andar em 4 lados |
| :- | :- | :-: | :-: |
| `chibi_32` | 32×32 | 1 | 3 |
| `cozy_48` | 48×48 | 1 | 3 |
| `studio_64` | 64×64 | 1 | 6 |
| `heroic_128` | 128×128 | 1 | 6 |

O lado esquerdo é o espelho do direito e não gasta imagem. Em 8 direções são 5 lados para gerar, em vez de 3. Correr e ficar parado custam o mesmo que andar.

## O que já foi testado

A folha de 4 poses e o andar na diagonal, nos 4 tamanhos, com um personagem em cada. São os quatro da imagem acima.

Em 32, 48 e 64 px, o pedido do andar levou ajustes à mão: manequins em xadrez, com 1 quadradinho por pixel, e a conta de pixels de cada parte do corpo. Mesmo assim, cada personagem precisou de uma correção no Gemini, como um chapéu com pixel maior que o corpo ou uma faixa de cabelo que afinava em alguns quadros.

As outras direções, correr e ficar parado ainda não passaram pelo site com o método atual.

## Limites

- Não faz a vista de lado, de jogo de plataforma.
- Pular e qualquer outra ação ficam com a [`nb3-complement`](nb3-complement.md).
- O rosto e o cabelo podem mudar um pouco entre uma imagem e outra. Em 64 e 128 px a skill repete a mesma cabeça nos 8 quadros para isso não aparecer.

## Detalhes

[`SKILL.md`](../../skills/nb3-humanoid/SKILL.md) tem o método inteiro, e [`PROMPTS.md`](../../skills/nb3-humanoid/PROMPTS.md) explica a ficha do personagem.
