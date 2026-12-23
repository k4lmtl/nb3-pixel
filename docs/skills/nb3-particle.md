# Efeitos

[← Voltar ao início](../../README.md) · [Todas as skills](README.md)

<img src="../img/efeitos.gif" width="820" alt="Os 15 efeitos prontos animados: fogo, cometa, explosão, impacto, raio, gelo, corte, coleta, cura, veneno, poeira, projétil, portal, carregar e buraco negro">

`nb3-particle`

Desenha, colore e anima efeitos por código, sem passar pelo Gemini. É a melhor skill para começar, porque a resposta já é o efeito pronto.

Os 15 da imagem acima saem em qualquer cor e tamanho. Se nenhum serve, descreva outro, e o Claude cria um com as mesmas peças.

## O que pedir

```text
Faça uma explosão de gelo em 8 quadros.
```

```text
Quero o portal pronto, em verde, com 64 px.
```

```text
Crie uma chuva de folhas secas que gira em volta do personagem.
```

## O que você recebe

- a folha de sprites, com fundo transparente
- o brilho numa folha separada, para somar atrás do efeito no jogo
- um GIF e um JSON com o tempo, o centro e o quadro do clarão

## Quantas imagens no Gemini

Nenhuma.

## O que já foi testado

Os 15 prontos saem sempre iguais aos exemplos. Um efeito novo passa por uma conferência automática, mas ela não vê se a figura está bonita: olhe os quadros e peça ajustes.

## Limites

- Efeitos prontos saem em 4 ou 8 quadros. Os novos também em 12 ou 16.
- Abaixo de uns 40 px, o efeito perde detalhe.
- Ele não abre vídeo. Para mostrar uma referência, mande um GIF ou uma captura.

## Detalhes

[`SKILL.md`](../../skills/nb3-particle/SKILL.md) tem o método, [`DESENHO.md`](../../skills/nb3-particle/DESENHO.md) ensina a criar um efeito, e [`IMAGEM.md`](../../skills/nb3-particle/IMAGEM.md) explica como animar uma imagem que você já tem.
