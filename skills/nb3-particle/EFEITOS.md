# Efeitos em camadas

Quatro efeitos simples, descritos em camadas (`buraco_negro`, `portal`, `corte`, `carregar`), com outras cores, tamanhos e números de quadros. O caminho principal da skill é outro: `fx.py make` e [DESENHO.md](DESENHO.md).

`efeito.json` diz o tamanho, o tempo, as cores e as camadas, da de trás para a da frente. `fx.py effects` lista os prontos; leia o JSON do mais parecido antes de escrever um do zero.

## O arquivo

| Campo | O que diz |
|---|---|
| `nome`, `titulo` | o nome dos arquivos e o nome para mostrar |
| `w`, `h` | o quadro, em pixels do jogo, de 8 a 128 |
| `centro` | onde fica o ponto do efeito no quadro, de 0 a 1: `[0.5, 0.5]` no meio; `[0.5, 0.86]` perto do chão |
| `regua` | as medidas das camadas são frações de R, que é metade do lado menor vezes `regua` (padrão 1) |
| `quadros` | 4, 8, 12 ou 16 |
| `duracao` | o tempo da animação inteira, em ms, igual em qualquer número de quadros |
| `repete` | `true` fecha a volta; `false` toca uma vez |
| `cores` | rampas com nome: `principal` é obrigatória. Cada uma é o nome de uma rampa pronta ou de 3 a 8 cores hex, da mais escura à mais clara |
| `brilho` | `raio` (fração de R) e `forca` (0 desliga) |
| `contorno` | `true` põe 1 px escuro por fora, para um efeito que some num chão claro (poeira, por exemplo) |
| `regras` | o que a referência ensinou, em frases que se conferem num quadro |
| `aceita` | avisos do `draw` que são de propósito, ou que o usuário aceitou: `["UMA COR SÓ"]` |

## Toda camada

| Campo | O que diz |
|---|---|
| `tipo` | uma das sete abaixo |
| `cor`, `cor2` | uma rampa de `cores` (ou pronta); com `cor2`, a matiz anda de uma à outra em cinco degraus |
| `mistura` | por onde anda: `lado`, `altura`, `raio` ou `vida` (nas partículas) |
| `tons` | `[de, até]`, de 0 (escuro) a 5 (quase branco). `[0, 3]` manda a camada para o fundo; nas partículas, `[ao nascer, ao morrer]` |
| `ini`, `fim` | de quando a quando a camada existe, de 0 a 1 |
| `depois` | `true` começa no quadro seguinte ao do clarão. Use em tudo que nasce do impacto |
| `x`, `y` | desvio do centro, em R |
| `luz` | quanto a camada joga no brilho (1 normal, 0 nada) |
| `voltas` | quantas vezes a camada anda o ciclo dela em cada volta da animação: sempre inteiro (1 calmo, 2 rápido) |
| `semente` | outro número, outro sorteio. É o jeito mais rápido de variar |

Ângulos em graus: 0 direita, 90 baixo, 180 esquerda, -90 cima. `achatado` encolhe a altura: 0.4 é um círculo no chão, na câmera de cima.

## As camadas

- **`nucleo`**: a bola. `cheio: "escuro"` (preta, com aro de luz) ou `"claro"` (miolo quente). `r`, `r2` (cresce até), `aro` em px, `reflexo` (uma lua de luz dentro), `lado` (de onde vem a luz), `pulso`.
- **`disco`**: matéria girando em fios. `r: [dentro, fora]`, `inclina`, `achatado`, `torce`, `fio` (grossura em px), `fios`, `rasgo` (borda rota), `doppler` e `lado` (o lado mais claro), `sentido`. Para passar por trás e pela frente de um núcleo, ponha duas camadas com a mesma `semente`, uma `parte: "tras"` antes dele e outra `parte: "frente"` depois.
- **`espiral`**: braços que giram para dentro. `bracos`, `torce`, `vao` (0 cheio; acima de 1, braços soltos), `claro`, `abre` (cresce do zero até essa hora).
- **`anel`**: a onda do impacto, que abre, afina e se rasga: `r: [começo, fim]`, `grosso`, `rasgo`, `tremor`, `casas` (quantos rasgos). Com `parado: true`, um aro vivo de raio `r[1]`.
- **`clarao`**: o quadro branco, um só. `em` (a hora, de 0 a 1), `pontas`, `miolo` (0.3 fino, 0.6 gordo).
- **`corte`**: a meia-lua do golpe. `angulo: [de, até]`, `r`, `grosso`, `varre` (a parte do tempo em que a lâmina passa).
- **`particulas`**: `n`, `forma` (uma ou várias: ponto, faisca, mais, losango, estrela, bolha, caco), `tam: [ao nascer, ao morrer]`, `r`, `angulo`, `vida`, `espalha`, e `move`:
  - `radial` sai do centro (com `peso`, cai); `junta` vai para o centro.
  - `sobe` e `cai` (`altura`, `balanca`); `pisca` acende e apaga no lugar.
  - `orbita` (`inclina`, `achatado`, `gira`, `cai` para dentro, `grosso`), com `parte` como no disco.

## Rampas

brasa, ouro, sangue, rosa, violeta, azul, gelo, aqua, veneno, fumaca, poeira, sombra.

## Quando der errado

Antes de mostrar, mexa à vontade. Depois que o usuário viu, avise o que está errado e pergunte antes de mexer ("Achou um erro", no SKILL.md).

| O que se vê | O que mexer |
|---|---|
| Tudo de uma cor | `cor2`, ou uma rampa que muda de matiz |
| Estourado, tudo branco | `tons: [1, 4]` |
| Sujeira de pixels | menos partículas; `tam` a partir de 2 |
| Aro perfeito demais | `rasgo` e `tremor` maiores, `casas` menor |
| Some no chão do jogo | `contorno: true`, ou a folha de brilho |
| Pula ao recomeçar (`SALTO`) | uma camada com `ini` e `fim` num efeito que repete; tire os dois |
| Gira rápido demais | `duracao` maior, ou `simetria` maior no `disco` |
