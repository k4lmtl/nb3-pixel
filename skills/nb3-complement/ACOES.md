# Como escrever uma ação

Uma ação é um arquivo `acao.json`. Você diz a pose só nos quadros que importam; os do meio a ferramenta interpola, os braços e as pernas se dobram sozinhos e o corpo assenta no chão.

```json
{
  "nome": "brindar_cha",
  "titulo": "Brindar com chá, sentado",
  "en": "a seated tea toast: raises the cup in a toast, drinks, lowers it",
  "quadros": 8, "quadros_4": [1, 3, 6, 7], "ms": 170, "repete": true, "direcoes": ["SE"],
  "base": {"postura": "sentado", "objeto_e": "xicara", "mao_d": "joelho"},
  "chaves": [
    {"quadro": 1, "mao_e": ["barriga", 1, 0.5, 1], "texto": "holds the cup in front of the belly"},
    {"quadro": 3, "mao_e": ["frente", 0.5, 7, 1], "tronco": -3, "texto": "arm stretched out, offering the cup in a toast"},
    {"quadro": 6, "mao_e": "boca", "cabeca": -10, "olhos": "fechados", "texto": "drinks from the cup, eyes closed"}
  ]
}
```

## O arquivo

| Campo | O que diz |
|---|---|
| `nome` | o nome da pasta |
| `titulo` | a ação em português, para o usuário |
| `en` | a ação inteira numa frase em inglês; vai no prompt do site |
| `quadros` | em quantos quadros a ação está escrita: 8 (o padrão), 4, 12 ou 16. Escreva em 8: quem usa a ação escolhe 4 ou 8 depois, com `--frames` |
| `quadros_4` | opcional: quais 4 dos quadros contam a ação inteira na versão de 4, a começar pelo 1 (começo, ponto alto, volta). Sem ele, a ferramenta escolhe os mais diferentes entre si, com preferência pelos que têm `texto` |
| `ms_4` | opcional: milissegundos por quadro na versão de 4. Sem ele, uma vez e meia o `ms` |
| `ms` | milissegundos por quadro: gesto calmo 150 a 200, golpe 70 a 100, respirar 210 a 260. Use múltiplos de 10: o GIF não guarda menos que isso |
| `repete` | `true` se o fim emenda no começo (a ferramenta volta da última chave para a primeira); `false` se toca uma vez e para no último quadro |
| `direcoes` | as que se geram: `S`, `SE`, `E`, `NE`, `N` |
| `base` | o que vale em todos os quadros |
| `chaves` | a pose de cada quadro-chave; a primeira é a do quadro 1. O que uma chave não diz vem da `base`, e o que a base não diz é o corpo parado |
| `respira` | opcional: quantos blocos o corpo sobe e desce no ciclo (1 é discreto) |
| `maos_en` | opcional: o formato da mão, em inglês (aberta, punho, palma com palma), quando ele faz a ação. Vai no prompt só no `heroic_128`, onde a mão tem tamanho para isso; sem ele, o site costuma fechar a mão |
| `zero_en` | opcional: o que não desenhar, em inglês (`no door`), quando a ação sugere muito um móvel ou objeto |

## A pose

As medidas são em blocos do `studio_64` (o personagem de pé tem 57 de altura; o antebraço, 7) e em graus. Nos outros formatos a ferramenta converte.

| Campo | O que faz |
|---|---|
| `postura` | um ponto de partida: `em_pe`, `passo`, `base_larga`, `sentado`, `sentado_chao`, `pernas_cruzadas`, `agachado`, `ajoelhado`, `ajoelhado_dois`, `sentado_calcanhares`, `deitado_costas`, `deitado_lado`, `deitado_frente`. Qualquer campo escrito junto passa por cima |
| `tronco`, `tronco_lado`, `tronco_gira` | inclina para a frente (negativo, para trás), tomba para a esquerda dele, torce para a esquerda dele |
| `cabeca`, `cabeca_lado`, `cabeca_gira` | abaixa (negativo, levanta), tomba, vira; somam-se à do tronco |
| `baixa`, `frente`, `lado` | o quadril desce (dobra os joelhos), vai para a frente, vai para a esquerda dele |
| `folego` | o peito e a barriga cheios de ar, em blocos (1,7 é uma respiração calma): a frente do tronco cresce e a mão apoiada nele vai junto; o resto do corpo fica parado. É a respiração de quem está deitado; em pé, use `respira` |
| `ar` | o corpo todo sai do chão (pulo) |
| `pe_d`, `pe_e` | cada pé, `[fora, cima, frente]`, contado do lugar dele parado |
| `ponta_d`, `ponta_e` | a ponta do pé para cima (negativo, para baixo) |
| `joelho_d`, `joelho_e` | o joelho abre para fora (0 para a frente, 90 de lado) |
| `deita`, `rola`, `tomba`, `giro` | o corpo inteiro: −90 de costas, 90 de bruços; rola no próprio eixo; tomba de lado; vira |
| `mao_d`, `mao_e`, `maos` | onde fica cada mão (ou as duas) |
| `objeto_d`, `objeto_e` | o que está na mão, a partir daquele quadro |
| `eixo_d`, `eixo_e` | para onde um objeto comprido aponta: `[ergue, abre]`, em que ergue 0 é para baixo, 90 à frente, 180 para cima, mais de 180 para trás; abre positivo vai para fora |
| `olhos` | `abertos`, `fechados` ou `sem`, a partir daquele quadro |
| `ritmo` | como sai desta chave para a próxima: `suave` (o padrão), `linear`, `acelera` (antes de um golpe), `freia`, `segura` (fica até a próxima) |
| `texto` | o que acontece naquele quadro, em inglês; vai no prompt junto com os fatos que a ferramenta lê da pose |

### A mão

- Um lugar pelo nome: `"boca"`. Os nomes: `lado` (solta), `cintura`, `barriga`, `peito`, `juntas`, `ombro_oposto`, `queixo`, `boca`, `olhos`, `testa`, `orelha`, `cabeca`, `nuca`, `frente`, `frente_baixo`, `frente_alto`, `fora`, `fora_baixo`, `fora_alto`, `aceno`, `acima`, `acima_frente`, `tras`, `mesa`, `joelho`, `chao`.
- Um lugar com ajuste: `["boca", fora, cima, frente]`, em blocos. Fora é sempre para longe do corpo, nos dois lados.
- Ângulos: `{"ergue": 90, "abre": 10, "cotovelo": 30}` (0 solto, 90 à frente, 180 para o alto).
- Junto da outra: `"outra"`, ou `{"em": "cabo", "no_cabo": -5}` para segurar o mesmo cabo a 5 blocos da outra mão (picareta, machado, vassoura).
- `{"em": "peito", "dobra": [1, 0, 0]}` escolhe para onde o cotovelo aponta, `[fora, cima, frente]`.

### O objeto

Prontos: `xicara`, `tigela`, `colher`, `garrafa`, `comida`, `espeto`, `livro`, `papel`, `celular`, `lanterna`, `vela`, `lampiao`, `espada`, `adaga`, `cajado`, `varinha`, `machado`, `picareta`, `enxada`, `martelo`, `vassoura`, `vara`, `regador`, `flauta`, `bola`, `caixa`, `chave`, `escudo`.

Outro qualquer, descrito por peças ao longo do eixo dele (distâncias a partir da mão; tons `claro`, `medio`, `escuro`):

```json
"objeto_d": {"en": "a wooden spoon", "eixo": [150, 0],
             "pecas": [["cabo", -2, 7, 0.8, 0.8, "medio"], ["bola", 8.5, [1.8, 1.6, 1.0], "claro"]]}
```

`cabo` vai do primeiro ponto ao segundo, com o raio de cada ponta; `bola` é um volume `[ao longo, de lado, para a frente]`; `placa` é igual, para coisas chatas; `trave` é uma travessa de lado a lado (ponto, meio comprimento, raio). Menos de 0,7 de raio some.

## Escolhas que dão certo

- **A direção decide a mão.** Na diagonal (`SE`) e de lado (`E`), a mão esquerda, a escura, aparece inteira quando estica para a frente; a direita cruza por cima do corpo. Ponha o gesto principal na esquerda, ou em ações de força (espada, picareta), na direita, que fica na frente de tudo.
- **Antecipação antes do golpe.** Dois quadros recuando (tronco para trás, `ritmo: "acelera"`), um de golpe, dois segurando o fim, o resto voltando.
- **O objeto comprido não pode apontar para a câmera.** Se `eixo` o vira para quem olha, ele encurta num quadro e estica no outro, e parece entortar. Olhe a espada em `quadros.png`: o comprimento muda pouco de um quadro para o próximo na direção principal. Quando encurta, mude o segundo número de `eixo`. A reta em si a ferramenta garante.
- **O corpo acompanha a mão.** Um braço esticado com o tronco parado parece um boneco: some 5 a 15 graus de `tronco` e um pouco de `tronco_gira` e `cabeca`.
- **A versão de 4 precisa do auge.** Num golpe, os 4 são: guarda, recuo, golpe, volta. Num gesto que repete, o começo, a ida, o auge e a volta. Num gesto que vai e vem (acenar, respirar, dançar), 1, 3, 5 e 7. Se o quadro mais importante não é uma chave com `texto`, ponha uma ali.
- **Gesto que passa duas vezes pelo mesmo lugar custa metade.** Se os quadros 5 a 8 são iguais aos 1 a 4 (acenar), a segunda imagem não se gera: o `plan` avisa e o `extract` copia.
- **Deitado.** Vire o rosto para quem olha (`cabeca_gira` de -40 a -55), apoie um braço no chão, ao lado do corpo, e mova só o tronco, com `folego`. Braço que sobe sozinho parece aceno, não respiração.
- **Repetir é voltar.** Não ponha a chave final igual à primeira: o quadro 8 já é o caminho de volta ao 1.
- **Cadeira e mesa não existem.** `sentado` e `mesa` só dão a pose; se o usuário pedir o móvel, ele é um objeto do jogo (nb3-objects-beta).
