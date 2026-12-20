# Cena inteira e parallax (`fundo.py`)

Um fundo de jogo de lado pintado de uma vez, do tamanho de uma tela do jogo, como o fundo de uma fase (uma caverna, uma floresta, uma rua). A cena inteira já serve sozinha como fundo parado. Para o parallax, cada camada sai da cena aprovada: o site recebe a cena e devolve só uma camada. A mais longe vem inteira, completando o que as coisas da frente escondiam; as outras vêm com magenta em volta, que vira transparente. No jogo, cada camada anda numa velocidade (o `fator`): as de longe devagar, a do chão junto com a câmera, a da frente mais rápido, por cima do personagem. É isso que dá a impressão de profundidade.

Ferramentas: `python <pasta desta skill>/tools/fundo.py <comando>`, com `--help` em cada comando. Um fundo mora numa pasta (`pixel_cenario/<fundo>/`) com `ficha.json` (`"tipo": "fundo"`), `plan.json`, `cards/`, `raw/`, `camadas/`, `out/` e `export/`. A entrega de cada geração no chat é a mesma do SKILL.md ("Entrega de cada geração"), com `fundo.py prompt`.

## O que serve e o que não serve

- **Serve:** fundo de jogo de lado (plataforma, corrida, beat 'em up, auto-batalha com cenário fixo), com 1 a 6 camadas. Uma camada só é a cena parada, sem parallax.
- **Tela:** de 128 a 268 pixels de largura em 16:9 (256x144, 240x135, 192x108) ou de 110 a 230 em 4:3 (192x144, 160x120). Cada pixel do jogo vira um bloco da imagem do site, com 5 a 10,5 pixels da imagem; 256x144 é o maior (5,25), e 192x108 dá o pixel mais grosso e limpo (7). Num jogo de resolução maior (480x270, por exemplo), pinte na metade e amplie 2x no jogo.
- **Não serve:** cenário top-down ou isométrico, fase com mais de uma tela de largura numa camada só, nem o tilemap da fase (o chão onde o personagem pisa de verdade num jogo de plataforma é das superfícies da `cena.py`).

## Passos

1. **Ficha.** `fundo.py new --set pixel_cenario/<fundo> [--tela 256x144] [--camadas 4]` cria a ficha com as camadas de exemplo e os fatores. Combine com o usuário a cena, a atmosfera, a faixa do chão e o que fica em cada camada, e preencha seguindo [PROMPTS.md](PROMPTS.md) ("Ficha do fundo"). Pronto quando a ficha não tem campo vazio.
2. **Plano.** `fundo.py plan --set <pasta>` desenha a carta da cena (a tela em xadrez cinza, a faixa do chão num cinza mais escuro e, com `escala_boneco`, um vulto do tamanho do personagem) e lista as gerações: `cena`, depois uma por camada, da mais longe para a mais perto.
3. **A cena.** Entregue com `fundo.py prompt --gen cena` (Imagem 1: o visual do projeto; Imagem 2: a carta) e, na volta, `fundo.py check --gen cena --extract`. O extract leva a cena ao pixel da tela, tira dela a paleta (até 32 cores, juntando com a do projeto) e grava na ficha, para as camadas usarem as mesmas cores. Mostre `out/cena_preview.png` e, se a ficha tem `repete`, `out/cena_repete.png` (a cena duas vezes lado a lado). Pronto quando sai `EXTRACT OK` e o usuário aprova a cena.
   - `GRADE`: o site desenhou com pixel menor que o da tela. Acima de 50% do desenho, gere de novo; entre 20 e 50%, o extract leva ao pixel e o detalhe fino some (olhe a prévia).
   - `FUNDO` (magenta numa camada que enche a tela), `CAIXA CINZA` (a carta ficou no desenho), `CÓPIA` e `TAMANHO` funcionam como nas superfícies.
   - Imagem errada: `fundo.py plan --redo cena` e gere numa conversa nova; `fundo.py pick --gen cena --from <N>` volta a uma tentativa.
4. **As camadas.** Para cada camada, `fundo.py prompt --gen <camada>` (a Imagem 1 é a cena aprovada) e `fundo.py check --gen <camada> --extract`. A camada mais longe enche a tela; as outras ficam transparentes onde o site pintou magenta. Cores que a cena não tem entram na paleta da ficha, até 6 por geração.
   - `VAZIO`: a camada saiu sem nada. `CENA INTEIRA`: o site devolveu a cena toda em vez de separar a camada. Os dois pedem outra geração.
   - `FRENTE CHEIA`: a camada da frente cobre mais de 45% da tela e vai esconder o jogo; olhe a prévia do parallax antes de decidir.
   - `EMENDA`: a junta lado a lado salta mais de 2,5 vezes o salto médio entre colunas, e vai aparecer quando a camada repetir. Olhe `out/<camada>_repete.png` (a camada duas vezes lado a lado, com a junta no meio). Para tirar: `fundo.py emenda --camada <camada>` prepara `<camada>_e1`, com a camada deslocada meia tela; o site redesenha só uma faixa de 1/10 da tela de cada lado da junta, e o extract usa só essa faixa. A cena parada também leva emenda (`--camada cena`), quando ela vai repetir sozinha.
5. **Parallax.** `fundo.py parallax --set <pasta> [--boneco <folha da nb3-humanoid>]` monta `out/parallax_parado.png` (as camadas juntas, com o personagem em pé na linha do chão), `out/camadas.png` (as camadas abertas, da mais longe para a mais perto) e `out/parallax.gif` (a câmera andando duas telas, cada camada no seu fator). Mostre o GIF ao usuário e pergunte da velocidade de cada camada e do que a frente esconde. Mudar um fator é só mudar a ficha e rodar de novo. Pronto quando o usuário aprova.
6. **Entregar.** `fundo.py exportar --set <pasta> [--res res://<pasta do projeto>]` grava em `export/`: a cena parada (`<nome>_cena.png`), cada camada numerada da mais longe para a mais perto (`<nome>_1_fundo.png`...), um JSON com a ordem, o fator e a repetição de cada uma, e uma cena do Godot (`<nome>_parallax.tscn`) com um `Parallax2D` por camada (`scroll_scale` igual ao fator, `repeat_size` da largura da tela, filtro Nearest e as camadas da frente com `z_index` 10, por cima do personagem). Sem `--res`, a cena do Godot acha as imagens pelo caminho relativo, se ficarem na mesma pasta que ela. O `Parallax2D` existe no Godot 4.3 ou mais novo; num motor sem ele, o JSON tem tudo para montar à mão. `fundo.py status` resume o que falta.

## Medidas que ajudam

- **Fatores:** 0 fica parado (um céu), 0,1 a 0,3 é o fundo distante, 0,4 a 0,6 o meio, 1 a camada do jogo (anda com o chão), 1,2 a 1,5 a frente. Diferenças pequenas entre camadas vizinhas (0,45 e 0,5) quase não se notam.
- **Quantas camadas:** 3 ou 4 dão profundidade sem pesar; 5 ou 6 só com céu aberto ou paisagem longa. Cada camada é uma geração e uma conferência.
- **Faixa do chão:** em 256x144, 30 a 40 px de chão deixam o personagem de 48 a 64 px em pé com folga. O `pe` (a altura dos pés, contada de cima) fica no meio da faixa, se a ficha não disser outro.
- **Atmosfera:** a cor para onde as camadas de longe puxam (névoa azulada, poeira quente, escuro da caverna). Com ela, o site separa melhor os planos, e as camadas saem com valores diferentes, que é o que deixa o parallax legível.
- **Frente esparsa:** pedras, raízes ou pilastras só nos cantos e embaixo. Uma frente cheia esconde o personagem e cansa a vista quando anda rápido.
