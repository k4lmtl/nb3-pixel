# O estilo do projeto e a ordem de uso

[← Voltar ao início](../README.md)

## Um arquivo para o jogo inteiro

O `pixel_estilo.json` fica na pasta do seu jogo e guarda o que tudo nele tem em comum:

- o formato e a vista dos personagens, e o tamanho do tile;
- a paleta, em palavras e em cores travadas (`palette_hex`);
- a direção da luz, o contorno e quantos tons de sombra;
- a imagem âncora, que é o visual que você aprovou.

As skills leem esse arquivo sozinhas. Você não precisa escrevê-lo: depois do primeiro personagem aprovado, o Claude oferece criar. Sem ele, tudo funciona com os padrões: luz de cima à esquerda, contorno escuro e 3 tons.

A `nb3-light` é a exceção. Ela parte de uma folha pronta e não precisa do arquivo.

## Uma ordem que funciona

Cada skill funciona sozinha, e dá para começar por qualquer uma. Para um jogo inteiro, esta ordem evita refazer:

1. **Direção de arte**, se quiser decidir tudo antes, com a [`nb3-bible`](skills/nb3-bible.md).
2. **O primeiro personagem**, com a [`nb3-humanoid`](skills/nb3-humanoid.md). Quando você aprova a folha de poses, a skill oferece guardar a paleta e o visual dele no estilo.
3. **Os outros personagens e as criaturas**, que herdam esse estilo. As ações especiais vêm da [`nb3-complement`](skills/nb3-complement.md), sem refazer a folha de poses.
4. **Objetos e ícones**, com a [`nb3-objects-beta`](skills/nb3-objects-beta.md). Se o jogo começa por eles, é ela que cria o estilo.
5. **Cenário**, com a [`nb3-scene`](skills/nb3-scene.md). Uma folha de objetos aprovada ajuda a deixar o chão e as paredes parecidos com o resto.
6. **Efeitos**, com a [`nb3-particle`](skills/nb3-particle.md): a magia, o golpe, a poeira do pouso.
7. **Luz**, com a [`nb3-light`](skills/nb3-light.md), se o jogo tem luzes de verdade.

> [!TIP]
> Se o seu jogo vai ter luzes, diga isso antes do primeiro personagem. Com `"light": "front"` no estilo, o desenho sai sem sombra pintada de um lado, e a luz do jogo não briga com ela.

## Comandos

O Claude roda estes comandos por você. Eles ficam aqui para quem quer mexer direto. Cada skill leva a sua cópia do mesmo código, em `tools/estilo.py`.

| Skill | Ver ou criar o estilo |
| :- | :- |
| `nb3-humanoid` | `walk.py style` |
| `nb3-complement` | `comp.py style` |
| `nb3-non-humanoid` | `cria.py style` |
| `nb3-objects-beta` | `obj.py style` |
| `nb3-scene` | `cena.py style` |
| `nb3-particle` | `fx.py style` |
| `nb3-bible` | `bible.py style` |

Sem opção, o comando mostra o estilo que achou. Com `--new <pasta do jogo>`, cria um.
