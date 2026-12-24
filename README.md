<h1 align="center">nb3-pixel</h1>

<p align="center">
  <strong>Arte em pixel para o seu jogo, conversando com o Claude.</strong><br>
  Você pede. O Claude monta o prompt, confere a imagem que o Gemini desenhou e entrega a folha de sprites pronta.
</p>

<p align="center">
  <img src="docs/img/capa.gif" width="768" alt="Uma menina de cabelo preto, suéter azul e mochila anda por uma caverna, passa por um caixote, tochas acesas, um baú que se abre e um vaso, e chega a um portal azul e roxo">
</p>

<p align="center">
  <sub>Personagem da nb3-humanoid, objetos da nb3-objects-beta, caverna da nb3-scene e portal da nb3-particle.</sub>
</p>

<p align="center">
  <a href="#o-que-dá-para-fazer">O que dá para fazer</a> ·
  <a href="#como-funciona">Como funciona</a> ·
  <a href="#instalar">Instalar</a> ·
  <a href="#primeiro-uso">Primeiro uso</a> ·
  <a href="#o-que-já-foi-testado">O que já foi testado</a> ·
  <a href="#perguntas-comuns">Perguntas comuns</a>
</p>

O nb3-pixel é um conjunto de 8 skills do Claude para quem está fazendo um jogo e precisa de arte em pixel. Você não precisa saber desenhar nem programar, e não precisa de API paga: as imagens saem do site do Gemini (o Nano Banana), no plano grátis. Os efeitos e os mapas de luz nem passam por ele, porque são feitos por código.

## O que dá para fazer

Toque numa imagem para abrir a página da skill.

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-humanoid.md"><img src="docs/img/nb3-humanoid.gif" width="100%" alt="Quatro personagens andando lado a lado, nos tamanhos 32, 48, 64 e 128 px"></a><br>
      <strong><a href="docs/skills/nb3-humanoid.md">Personagens</a></strong> · <code>nb3-humanoid</code><br>
      Andar, correr e ficar parado, em 4 ou 8 direções.
    </td>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-complement.md"><img src="docs/img/nb3-complement.gif" width="100%" alt="Dois manequins cinza, um brindando e outro acenando, cada um ao lado do personagem na mesma pose"></a><br>
      <strong><a href="docs/skills/nb3-complement.md">Outras ações</a></strong> · <code>nb3-complement</code><br>
      31 ações prontas, como lutar, pescar e dormir, ou a que você descrever.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-non-humanoid.md"><img src="docs/img/nb3-non-humanoid.gif" width="100%" alt="Raposa andando, gavião voando, aranha andando e slime pulando, cada um embaixo do seu boneco cinza"></a><br>
      <strong><a href="docs/skills/nb3-non-humanoid.md">Criaturas</a></strong> · <code>nb3-non-humanoid</code><br>
      Bichos, monstros e fantasmas, com ataque, dano e morte.
    </td>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-objects-beta.md"><img src="docs/img/nb3-objects-beta.gif" width="100%" alt="Ícones de espada, escudo, moeda girando, chave, diamante e pergaminho, e objetos: tocha acesa, barril, baú abrindo e fechando, vaso e poção"></a><br>
      <strong><a href="docs/skills/nb3-objects-beta.md">Objetos e ícones</a></strong> · <code>nb3-objects-beta</code> (beta)<br>
      Até 12 itens numa imagem só, e animações curtas.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-scene.md"><img src="docs/img/nb3-scene.gif" width="100%" alt="Caverna azulada com quatro camadas que se movem em velocidades diferentes"></a><br>
      <strong><a href="docs/skills/nb3-scene.md">Cenário</a></strong> · <code>nb3-scene</code><br>
      Chão e parede que repetem sem junta, e fundos com parallax.
    </td>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-particle.md"><img src="docs/img/nb3-particle.gif" width="100%" alt="Oito efeitos animados: fogo, portal, raio, cura, gelo, energia, buraco negro e explosão"></a><br>
      <strong><a href="docs/skills/nb3-particle.md">Efeitos</a></strong> · <code>nb3-particle</code><br>
      15 efeitos prontos, em qualquer cor, ou um novo. Sem Gemini.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-light.md"><img src="docs/img/nb3-light.gif" width="100%" alt="A mesma personagem com uma luz girando em volta: sem o mapa ela clareia por igual, com o mapa só o lado da luz acende"></a><br>
      <strong><a href="docs/skills/nb3-light.md">Luz e volume</a></strong> · <code>nb3-light</code><br>
      A tocha do jogo acende só o lado certo do sprite. Sem Gemini.
    </td>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-bible.md"><img src="docs/img/nb3-bible.png" width="100%" alt="Resumo de uma direção de arte: formato, tile, luz, contorno e uma cor para coletar, curar, perigo e minerar"></a><br>
      <strong><a href="docs/skills/nb3-bible.md">Direção de arte</a></strong> · <code>nb3-bible</code><br>
      Decide o estilo do jogo e lista as artes que faltam. Opcional.
    </td>
  </tr>
</table>

### Qual skill usar

Você não precisa decorar os nomes: descreva o que quer, e o Claude escolhe. A tabela ajuda a saber quanto trabalho cada pedido dá, porque cada imagem do Gemini é uma que você gera no site. A conta é sem refazer nenhuma.

| Eu quero... | Skill | Imagens no Gemini |
| :- | :- | :- |
| um personagem que anda | `nb3-humanoid` | 1 folha de poses, mais 3 a 6 para andar em 4 lados |
| esse personagem lutando, pescando, sentado | `nb3-complement` | 1 ou 2 por direção; até 4 em 128 px com arma comprida |
| um bicho, um monstro ou um fantasma | `nb3-non-humanoid` | 1 folha de poses, mais 6 por animação, ou 2 em jogo de lado |
| um baú, uma poção, ícones de inventário | `nb3-objects-beta` | 1 para até 12 itens, mais 1 por animação |
| chão, parede ou fundo de fase | `nb3-scene` | 1 por superfície, mais 1 para as variações; 5 para um fundo de 4 camadas |
| fogo, magia, explosão, portal | `nb3-particle` | nenhuma |
| que a luz do jogo dê volume ao sprite | `nb3-light` | nenhuma |
| decidir o visual do jogo antes de começar | `nb3-bible` | nenhuma |

As skills que desenham leem o mesmo arquivo de estilo do seu jogo, o `pixel_estilo.json`. Por isso personagem, objeto, cenário e efeito saem com o mesmo pixel, o mesmo contorno e as mesmas cores. [Como o estilo funciona](docs/estilo.md).

## Como funciona

<table>
  <tr>
    <td width="50%"><img src="docs/img/passo-1.png" width="100%" alt="Quatro manequins cinza em poses de andar, sobre fundo magenta"></td>
    <td width="50%"><strong>1. O Claude prepara</strong><br>Ele entrega o prompt pronto e as imagens que vão junto, como os manequins que mostram cada pose.</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/passo-2.png" width="100%" alt="O personagem desenhado pelo Gemini nas mesmas quatro poses, sobre fundo magenta"></td>
    <td width="50%"><strong>2. Você gera no Gemini</strong><br>Numa conversa nova do site, anexe as imagens, cole o prompt e mande o resultado de volta ao Claude.</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/passo-3.gif" width="100%" alt="O personagem andando, já recortado do fundo"></td>
    <td width="50%"><strong>3. O Claude monta</strong><br>Ele confere, tira o fundo, acerta o pixel e as cores e entrega a folha e o GIF. Se algo saiu errado, diz o quê.</td>
  </tr>
</table>

O passo 2 se repete até a animação ficar completa. Antes de animar, você sempre aprova o personagem parado, para não gastar gerações à toa.

## Instalar

**Antes de começar**, você precisa de:

- uma conta no **Claude**, com a execução de código ligada (no claude.ai, em **Settings > Capabilities**), ou o **Claude Code** com Python 3, `pillow` e `numpy` no computador;
- uma conta no **[Gemini](https://gemini.google.com)**, para as skills que usam imagens do site;
- acesso a este repositório no GitHub, porque ele é **privado**.

### No claude.ai

Instala as 8 de uma vez e recebe as atualizações.

1. Abra a página **[Plugins](https://claude.ai/customize/plugins)**.
2. Escolha **Add > Add marketplace**.
3. Escreva `k4lmtl/nb3-pixel`. Se o Claude pedir, conecte a sua conta do GitHub e dê ao app do Claude acesso a este repositório.
4. Escolha o **nb3 pixel** na lista e adicione.

<details>
<summary><strong>Sem conectar o GitHub ao Claude</strong></summary>
<br>

1. Nesta página, abra o botão verde **Code** e escolha **Download ZIP**.
2. Na página [Plugins](https://claude.ai/customize/plugins), escolha **Add > Upload plugin** e envie esse arquivo, sem descompactar.

Para atualizar, repita com um ZIP novo.

</details>

### No Claude Code

Dentro do Claude Code, um comando de cada vez:

```text
/plugin marketplace add k4lmtl/nb3-pixel
```

```text
/plugin install nb3-pixel@nb3-pixel
```

Como o repositório é privado, o git do seu computador precisa entrar nele sem pedir senha. O jeito mais simples é rodar `gh auth login` e depois `gh auth setup-git` no terminal, uma vez.

Quer uma skill só, atualizar, remover, ou algo deu errado? Veja [Instalação em detalhe](docs/instalar.md).

## Primeiro uso

Comece por um efeito. Ele não usa o Gemini, então já mostra se a instalação deu certo:

```text
Faça um portal em pixel art,
em azul e roxo, para o meu jogo.
```

Você recebe um GIF e a folha de sprites. Depois, faça o seu primeiro personagem:

```text
Quero um personagem em pixel art de 64 px,
visto de cima, andando em 4 direções.
É um carteiro de boné vermelho e bolsa de couro.
O jogo é calmo e colorido.
```

O Claude confirma as cores e o rosto e entrega o primeiro prompt. Daí em diante, é seguir a conversa. Outros pedidos para copiar:

```text
Faça esse carteiro acenar e depois dormir.
```

```text
Preciso de ícones de inventário de 24 px:
carta, chave, moeda, maçã e lanterna.
```

```text
Crie o fundo de uma floresta, com 4 camadas
de parallax, para um jogo de plataforma.
```

> [!TIP]
> Gere cada imagem numa **conversa nova** do Gemini. Na mesma conversa, ele costuma devolver a imagem anterior.

## O que já foi testado

O conjunto é novo. Esta tabela diz o que já passou pelo site do Gemini de verdade. O que está em "ainda não" pode funcionar, mas olhe a primeira imagem com mais cuidado.

| Skill | Já testado | Ainda não |
| :- | :- | :- |
| `nb3-humanoid` | folha de 4 poses e andar na diagonal, em 32, 48, 64 e 128 px | as outras direções, correr e ficar parado |
| `nb3-complement` | brindar em 64 px; acenar na diagonal em 128 px | as outras ações no personagem (os 31 manequins já saem prontos) |
| `nb3-non-humanoid` | folha de 4 poses das 11 criaturas de exemplo; mover de lado de raposa, gavião, aranha e slime, com a folha inteira | as outras animações e direções com a folha inteira |
| `nb3-objects-beta` | folhas de objetos e de ícones, e o baú abrindo em 8 quadros, em 32, 48, 64 e 128, e a tocha acesa em 128 | os outros quatro modelos de animação; por isso ainda é **beta** |
| `nb3-scene` | chão e parede com variações; caverna com 4 camadas de parallax | telas de outros tamanhos |
| `nb3-particle` | os 15 efeitos, que saem iguais aos exemplos | efeitos novos variam: olhe os quadros antes de usar |
| `nb3-light` | Godot 4.6.3, em 2D e em 3D, no renderizador Compatibility | os renderizadores Forward+ e Mobile; outros motores |
| `nb3-bible` | um jogo de teste inventado, com e sem ela | imagens do Gemini feitas a partir dela |

**O que o conjunto não faz:** personagem humanoide visto de lado, para jogo de plataforma (criaturas, objetos e fundos têm essa vista); cenário isométrico; e som.

## Perguntas comuns

<details>
<summary><strong>Preciso pagar alguma coisa pelas imagens?</strong></summary>
<br>

Não há API paga: você gera no site do Gemini, com a sua conta. O plano grátis tem um limite de imagens por dia, que o Google muda de tempos em tempos. A coluna de imagens em [Qual skill usar](#qual-skill-usar) ajuda a planejar.

</details>

<details>
<summary><strong>Serve para o meu motor de jogo?</strong></summary>
<br>

Sim. Tudo sai em PNG com fundo transparente, com um JSON que diz o tamanho e o tempo de cada quadro. O Godot 4 ganha também cenas prontas, para o parallax e para a luz.

</details>

<details>
<summary><strong>Posso partir de um desenho meu ou de um sprite que já tenho?</strong></summary>
<br>

Sim. A `nb3-humanoid` parte de um sprite do jogo, de um desenho ou foto, ou só de uma descrição. A `nb3-light` aceita qualquer PNG com fundo transparente, e a `nb3-particle` anima a imagem de um efeito que você já tem.

</details>

<details>
<summary><strong>O Gemini devolveu a mesma imagem, ou desenhou errado. E agora?</strong></summary>
<br>

Mande a imagem para o Claude mesmo assim. Ele confere, diz o que falhou e entrega a mesma geração de novo, para você tentar numa conversa nova. É normal refazer algumas.

</details>

<details>
<summary><strong>Dá para usar só o manequim animado?</strong></summary>
<br>

Dá. Peça "só o manequim" de uma ação, e a `nb3-complement` entrega a folha e o GIF do boneco cinza, sem passar pelo Gemini.

</details>

<details>
<summary><strong>Onde ficam os arquivos do meu jogo?</strong></summary>
<br>

Em pastas com nome claro, dentro do projeto: `pixel_chars/`, `pixel_acoes/`, `pixel_criaturas/`, `pixel_objetos/`, `pixel_cenario/`, `pixel_efeitos/` e `pixel_luz/`. Num projeto Godot, o Claude põe um `.gdignore` nelas, e você leva ao jogo só as folhas prontas.

</details>

## Para ir além

- [Uma página curta para cada skill](docs/skills/README.md), com o que pedir e o que você recebe
- [O estilo do projeto e a ordem de uso](docs/estilo.md)
- [Instalação em detalhe](docs/instalar.md)
- [Mexer no repositório ou criar uma skill nova](docs/desenvolver.md)

## Créditos e licença

O nb3-pixel não existiria sem estes projetos:

- **[nb3-pixel-character-craft](https://github.com/cayden970207/nb3-pixel-character-craft)**, de cayden970207: os bonecos de referência (CC0) e as ferramentas de extração e o gerador de bonecos que foram adaptados aqui (MIT).
- **[Sprite Fusion Pixel Snapper](https://github.com/Hugo-Dz/spritefusion-pixel-snapper)**, de Hugo Duprez: a limpeza da grade de pixels (MIT).
- **[nb3-pixel-scene-craft](https://github.com/cayden970207/nb3-pixel-scene-craft)**, de cayden970207: ideias de método para o cenário, sem código nem imagem copiados.

Cada skill tem o seu `LICENSE`, que diz de onde veio cada parte. O resumo está em [LICENSE](LICENSE). Os personagens, objetos e cenários das imagens desta página são originais, feitos com as próprias skills.
