# Objetos e ícones (beta)

[← Voltar ao início](../../README.md) · [Todas as skills](README.md)

<img src="../img/nb3-objects-beta.gif" width="480" alt="Ícones de espada, escudo, moeda girando, chave, diamante e pergaminho, e objetos: tocha acesa, barril, baú abrindo e fechando, vaso e poção">

`nb3-objects-beta`

Faz os objetos do mundo e os ícones do inventário, vários numa imagem só. Trabalha nos mesmos quatro tamanhos dos personagens: 32, 48, 64 e 128 px. Também anima um objeto da folha em 8 quadros, como um baú abrindo.

<img src="../img/bau_abrindo.gif" width="215" alt="Baú de carvalho abrindo a tampa e fechando de volta"> <img src="../img/tocha_acesa.gif" width="75" alt="Tocha de ferro acesa, com a chama balançando"> <img src="../img/moeda_girando.gif" width="100" alt="Moeda de ouro com estrela girando no lugar">

## O que pedir

```text
Faça um baú, um barril, um caixote e uma tocha em 32 px, com a mesma luz dos personagens.
```

```text
Anime o baú abrindo.
```

```text
Anime a moeda girando.
```

```text
Quero 12 ícones de 16 px para o inventário: 4 poções, 4 minérios e 4 comidas.
```

## Os quatro tamanhos

Diga o tamanho do seu personagem, e a skill escolhe a medida de cada objeto, o pixel das imagens e o quadro final.

| Tamanho | Baú fechado | Barril | Porta | Baú abrindo |
|---|---|---|---|---|
| 32 | 24×20 | 18×24 | 22×32 | 1 imagem |
| 48 | 30×25 | 22×30 | 30×46 | 1 imagem |
| 64 | 36×30 | 26×35 | 42×62 | 1 imagem |
| 128 | 43×36 | 31×42 | 56×104 | 1 imagem |

São medidas de partida; você pode pedir outras, até 128×128.

<img src="../img/bau_abrindo_32.gif" width="192" alt="Baú verde de 32 px abrindo a tampa e fechando de volta"> <img src="../img/bau_abrindo_48.gif" width="192" alt="Baú vermelho de 48 px abrindo a tampa e fechando de volta"> <img src="../img/bau_abrindo_64.gif" width="192" alt="Baú marrom de 64 px com cadeado abrindo a tampa e fechando de volta">

## Os quatro passos

1. **A folha.** Você vê uma folha de exemplo, recebe a imagem das caixas cinza e o pedido, e cria os seus objetos no Gemini.
2. **A animação.** Vão a sua folha e os manequins cinza dos 8 quadros, cada parte num tom. O pedido diz qual objeto se mexe.
3. **A segunda metade,** só se o objeto for grande demais para os 8 quadros numa imagem.
4. **A montagem.** O Claude recorta os quadros, confere cada um e monta a tira e o GIF.

## O que você recebe

- um PNG por item, com fundo transparente, no quadro do jogo (32×32, 48×48, 64×64 ou 128×128)
- a folha com todos os itens, para aprovar
- por animação, a tira de 8 quadros, o GIF e um JSON com o tempo; o baú, a porta e a alavanca voltam com os mesmos quadros de trás para a frente

## Quantas imagens no Gemini

1 para até 12 itens, e mais 1 por animação. Um objeto com mais de 56 px de largura ou 64 de altura, já com o movimento, pede 2. Há 6 modelos de animação prontos: baú abrindo, fogo, porta, moeda girando, brilho e alavanca.

## O que já foi testado

Folhas de objetos e de ícones, e o baú abrindo em 8 quadros numa imagem só, certo na primeira geração. Esse baú é do tamanho 128. Em 32, 48 e 64 a folha saiu certa na primeira, e o baú também em 32 e 48. O de 64 precisou de uma segunda geração, porque o fecho pulou para cima da tampa; o pedido foi corrigido. A tocha acesa saiu certa na primeira, no tamanho 128. A moeda girando acertou o giro na primeira, mas precisou de mais duas gerações para o contorno, a luz e o aro ficarem iguais nos 8 quadros; o pedido foi corrigido. Porta, brilho e alavanca usam o mesmo método, mas ainda não foram testados com imagem do Gemini, nem as animações em duas metades. Por isso ela ainda é beta.

## Limites

- No máximo 12 itens por folha. Um grupo grande vira várias folhas.
- Os manequins do baú e da porta são de frente. Na vista isométrica, essas duas animações saem com caixas no lugar deles, em 4 quadros.
- O Gemini às vezes desenha com pixel mais fino que o pedido, e o item sai com o dobro do tamanho. O Claude avisa e diz como usar ou refazer.
- Fogo, magia e explosão ficam melhores na [`nb3-particle`](nb3-particle.md).

## Detalhes

[`SKILL.md`](../../skills/nb3-objects-beta/SKILL.md) tem o método, e [`PROMPTS.md`](../../skills/nb3-objects-beta/PROMPTS.md) explica a ficha dos itens. Os pedidos completos do baú e da moeda estão em [`cards/exemplos`](../../skills/nb3-objects-beta/cards/exemplos).
