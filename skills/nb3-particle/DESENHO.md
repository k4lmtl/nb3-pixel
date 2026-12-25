# Desenhar um efeito novo

`fx.py start --effect pixel_efeitos/<nome> --from <modelo>` põe na pasta um `desenho.py`: o código do modelo, curto, com as medidas em cima. Mude-o e rode `fx.py make`. Os 15 modelos de `modelos/` foram escritos com as mesmas peças e são os melhores exemplos; copie trechos de mais de um.

## O arquivo

```python
from pincel import *

TITULO, REPETE, MS = "Orbe de fogo", True, 800   # MS: o tempo inteiro
CORES = {"principal": "brasa"}                    # uma rampa (fx.py effects) ou seis hex; "segunda" vale para o que está longe do miolo
CENTRO = (72, 48)                                 # o ponto que fica no alvo
ANDA = (-2, 0)                                    # se a matéria corre num rumo só: pixels por quadro em x e y
# GIRA = 1                                        # se gira em volta de um eixo em pé: 1, a frente vai para a direita; -1, para a esquerda

def quadro(t):
    return voador(tela(), t, c=(93, 48), r=12, cauda=56)
```

`quadro(t)` devolve os tons: uma grade de **144x96** em que -1 é vazio, 1 o tom mais escuro e 5 o quase branco. `x` vai para a direita, `y` para baixo, o meio é (72, 48). No que **repete**, `t` vai de 0 a 8 e a hora 8 é igual à 0. No que **toca uma vez**, de 0 a 7; aí diga também `CHEIO` (a hora do maior quadro) e `QUADROS_4` (as quatro horas que contam a história). `BRILHO = {"raio": 0.2, "forca": 1.7}` é a luz em volta (`forca` 0 desliga: poeira, pedra). O que é parado ou escuro **de propósito** se declara, em elipses (centro x, y, meia largura, meia altura): `NUCLEO = (72, 48, 5, 8)`, `PARADO = [(72, 80, 20, 4)]`. `ACEITA = ("PARECIDO",)` cala um aviso, com o motivo num comentário: é de propósito, ou o usuário aceitou.

## As peças

Todas recebem a tela `T` primeiro, escrevem nela e a devolvem; o que vem depois fica por cima (`racha`, `esfarela` e `junta` devolvem outra: `T = junta(T)`). As medidas são pixels do jogo, os ângulos graus (0 direita, 90 baixo, -90 cima), `sem` (um número) muda o sorteio. `fx.py pieces [nome ...]` mostra os campos de cada uma.

| Para | Peças |
|---|---|
| o que voa | `voador` (cabeça e cauda numa luz só, em qualquer `rumo`; `linguas`, `abre`, `afina`; `brasa=True`: a bola se lê, como no cometa) |
| chama, aura, tocha | `chama`, `fagulhas` (em qualquer `rumo`) |
| energia no lugar | `esfera`, `sugados` (riscos que entram em espiral), `vortice`, `aro`, `orbita` |
| o que gira em pé: tornado, coluna de vento | `giro` (o funil **e** a poeira do pé, cada um com a sua forma), `orbita` com `sentido=-1` |
| chão | `anel_no_chao`, `feixes` (riscos que sobem), `poca`, `gotas`, `bolhas`, `bolha`, `estoura_bolha` |
| raio | `raio` (o tronco, que afina), `galho`, `correntes` (só no chão), `faisca` (no ponto do toque) |
| estouro | `clarao` (um quadro), `flor` (massas), `brasas` (o miolo que se desfaz), `voam` (pedaços), `anel_de_choque`, `raios_estrela` |
| golpe, matéria dura, nuvem | `lamina`, `cristal`, `racha` (parte **qualquer** desenho em cacos), `lasca`, `nuvem`, `rolo` |
| sinais | `cruz`, `brilho4` |
| sumir | `esfarela` (dissipa **qualquer** desenho pela beira, em pedacinhos) |

**Uma forma que nenhuma peça faz** (asa, espinho, corrente, letra) você desenha com máscaras: `X` e `Y` são as coordenadas de cada pixel, `polar(cx, cy)` dá raio e ângulo, `eixo(cx, cy, rumo)` dá "para trás" e "de lado" de quem voa. O tom sai de uma conta e do ruído que anda com a matéria:

- `fio(s, c, longo, grosso, voltas, t / 8, sem)`: fios compridos em `s`, `grosso` pixels em `c`, de -1 a 1. Andam `voltas` x `longo` pixels por ciclo: `fio(s, c, 8, 2.4, 2, t / 8, 1)` são 2 por quadro. Em volta de um círculo, `s = angulo_de_0_a_1 * n * longo`, com `n` múltiplo de `voltas`.
- `tiras(faixa, s, sem)`: línguas lado a lado, cada uma na sua hora; some 2 * t a `s` para subirem 2 pixels por quadro.
- `bloco`, `linha`, `fio_fino`, `por_cima`, `por_baixo`, `pose(t, v0, v1, ...)`, `sorte(...)`, `suave(a, b, x)`.
- No fim, **`junta(T)`**: é o acabamento. Junta manchas de menos de 4 pixels às vizinhas e tira o farelo solto.

O jeito é sempre este: manchas chapadas de uns 3 pixels de grossura e 3 a 5 vezes mais compridas, deitadas no rumo do movimento; o salto de um tom ao outro é forte; tom = claridade do lugar (de 1 a 5) + ruído (perto de 1); borda = distância + ruído.

## As regras

Cada uma nasceu de uma correção num efeito que já parecia pronto. O `make` mede as marcadas com o nome que ele mostra em `REFAÇA`; enquanto houver uma, o efeito não está pronto para mostrar. Num efeito que o usuário já viu, um erro que já estava lá se avisa e se pergunta antes de corrigir.

1. **Tudo anda junto** (`SENTIDO`, `PARADO`). Dentro da bola, em volta dela e na cauda, a luz corre no mesmo rumo e na mesma velocidade, uns 2 pixels por quadro. Diga o rumo em `ANDA` sempre que houver um: sem ele, nada disso é medido.
   **O acompanhamento também** (`GIRO`): a poeira no pé de um tornado, o respingo, o anel no chão são levados pela mesma matéria. Saem da mesma peça, com as mesmas faixas, no mesmo sentido, e ligados ao corpo; bolotas redondas ao lado de faixas parecem de outro efeito. Num efeito que gira em pé, diga `GIRA`.
2. **O núcleo não se destaca demais** (`MIOLO PRETO`). Bola, luz e cauda são uma energia só, sem contorno nem bola preta. Só buraco negro e portal têm miolo escuro.
3. **Nada de vão entre o núcleo e a luz** (`VÃO`). Ela nasce colada nele, e o que vem de trás não passa por cima da bola: desenhe a bola por último.
4. **Nada parado destoando** (`SOLTO PARADO`). Respingo, faísca e pé de chama também se mexem. Quem gira em volta dá a volta de verdade, no sentido da luz.
5. **Nada de mancha lisa, bloco escuro nem recorte reto** (`MANCHA LISA`, `BLOCO ESCURO`, `RECORTE RETO`, `CORTADO`). O pé de uma nuvem é feito de gomos da mesma nuvem, não de uma linha.
6. **Pedacinhos ficam perto do corpo** (`SOLTOS LONGE`), saem dele no rumo do movimento, encolhem e somem.
7. **O que toca uma vez abre rápido e se dissipa** (`DEMORA`, `NÃO SOME`, `SOME INTEIRO`): clarão de um quadro, auge entre os quadros 2 e 5, e a beira se esfarela, cada pedaço no seu ritmo. Num estouro, o miolo também se rasga: não sobra um anel vazio.
8. **Raio** afina do alto para o chão, tem galhos de 1 pixel e só amarelos; no chão, correntes deitadas, que não sobem, e uma faísca curta no toque.
9. **Matéria dura não entorta**: gelo racha em cacos retos da própria figura; lâmina não anda, é descoberta e apagada no mesmo sentido; cruz e símbolo ficam sempre inteiros.
10. **Um efeito não se parece com outro** (`PARECIDO`). Duas estrelas que abrem são o mesmo efeito em outra cor: mude a forma e o movimento, não só a rampa.
11. **Mesmo pixel e espaço parecido** (`TAMANHO`). O corpo fica entre 32 e 75 pixels no lado maior; para mudar o tamanho, mude raios e comprimentos.
12. **O ciclo fecha** (`NÃO FECHA`): tudo o que depende de `t` dá um número inteiro de voltas até 8.

## A lista de olhar

O que não se mede. Abra `out/quadros.png` e o GIF e responda uma a uma; um "não" volta ao `desenho.py`:

- Em tamanho pequeno e sem legenda, a silhueta diz o que é? Diga em voz alta o que ela parece. Cauda com duas pontas iguais vira peixe; raios iguais em volta de uma bola viram sol; círculo claro dentro de escuro vira olho; riscos largos e verdes sobre um disco viram capim; cristais curvos viram planta; funil em pé num disco vira taça. Deixe os lados desiguais.
- O claro está junto, num lugar só, e o escuro por fora?
- Tape o corpo e olhe só o que está em volta (o pé, a poeira, as lascas): ainda é o mesmo efeito, com o mesmo traço e o mesmo giro?
- Algum pedaço se mexe num ritmo que não é o do resto, ou tem outro feitio (bloco onde há línguas, linha onde há massa)?
- Dá para ver a divisa entre duas peças? Se dá, uma não nasce da outra: sobreponha mais, ou passe os tons aos poucos com `suave`.
- No fim, ele se desfaz ou é apagado?
- As cores são as da coisa? Neon só no que é mágico ou quando pedirem.
- Lado a lado com os prontos (`exemplos/`), parece do mesmo conjunto?
