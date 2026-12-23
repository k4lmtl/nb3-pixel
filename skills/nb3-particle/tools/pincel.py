"""O pincel dos efeitos: as peças com que os 15 aprovados foram desenhados, prontas para um efeito novo.

Um efeito é um desenho.py com uma função quadro(t) que devolve os tons de um quadro: uma grade de 144x96 em que -1 é vazio, 1 é o tom mais
escuro, 5 o quase branco e 0 o quase preto (só para núcleo de buraco negro e portal). A hora t vai de 0 a 8 no que repete (8 é o 0 de novo)
e de 0 a 7 no que toca uma vez. Cada quadro é desenhado de novo; nada é esticado nem girado depois de pronto.

O jeito, comum a todas as peças: manchas chapadas de uns 3 pixels de grossura, mais compridas que largas, deitadas no rumo do movimento;
um claro só, junto; o escuro por fora; borda em blocos; e a matéria que anda leva junto o ruído dela, então nada treme nem fica parado.
O guia de uso é DESENHO.md.
"""

import math

import numpy as np

import camadas as K
from imagem import comp8

W, H = 144, 96                                                             # a tela, a mesma dos 15: o tamanho do pixel também é
CX, CY = 72.0, 48.0
TAU = 2 * math.pi
Y, X = np.mgrid[:H, :W] + 0.5
S, R = K._sorte, K.ruido


# ---------------------------------------------------------------- base
def tela():
    return np.full((H, W), -1)


def sorte(*k):
    """Um número de 0 a 1, sempre o mesmo para os mesmos inteiros."""
    return float(S(*k))


def pose(t, *v):
    """O valor na hora t, dados os valores nas horas 0, 1, 2..."""
    return float(np.interp(t, range(len(v)), v))


def suave(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def vizinhos4(b):
    p = np.pad(b, 1).astype(int)
    return p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]


def cresce(m, n=1):
    for _ in range(n):
        p = np.pad(m, 1)
        m = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def polar(cx, cy, achata=1.0):
    """(distância, ângulo em graus) de cada pixel; achata < 1 deita o círculo no chão."""
    return np.hypot(X - cx, (Y - cy) / achata), np.degrees(np.arctan2((Y - cy) / achata, X - cx))


def eixo(cx, cy, rumo):
    """(para trás, de lado): coordenadas de quem voa no rumo dado, em graus (0 direita, -90 cima)."""
    c, s = math.cos(math.radians(rumo)), math.sin(math.radians(rumo))
    return -((X - cx) * c + (Y - cy) * s), -(X - cx) * s + (Y - cy) * c


def manchas_de(T):
    """[(tom, [(linha, coluna)...])]: as manchas de um tom só, com vizinhança 4."""
    lab, out = np.zeros(T.shape, bool), []
    for y, x in zip(*np.nonzero(T >= 0)):
        if lab[y, x]:
            continue
        c, st, p = T[y, x], [(y, x)], []
        lab[y, x] = True
        while st:
            a, b = st.pop()
            p.append((a, b))
            for i, j in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= i < T.shape[0] and 0 <= j < T.shape[1] and T[i, j] == c and not lab[i, j]:
                    lab[i, j] = True
                    st.append((i, j))
        out.append((int(c), p))
    return out


def junta(T, menor=4, some=3):
    """A limpeza que dá o acabamento: mancha com menos de 'menor' pixels segue o vizinho, pedaço solto com menos de 'some' sai, furo de 1 fecha."""
    T = T.copy()
    for c, p in manchas_de(T):
        if len(p) < menor:
            v = {}
            for a, b in p:
                for d, e in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    i, j = a + d, b + e
                    if 0 <= i < H and 0 <= j < W and T[i, j] >= 0 and T[i, j] != c:
                        v[int(T[i, j])] = v.get(int(T[i, j]), 0) + 1
            if v:
                n = max(v, key=lambda k: (v[k], k))
                for a, b in p:
                    T[a, b] = n
    o = T >= 0
    lab, tam = comp8(o)
    for k in range(1, len(tam)):
        if tam[k] < some:
            T[lab == k] = -1
    fura = (T < 0) & (vizinhos4(o) == 4)
    p = np.pad(T, 1, constant_values=-1)
    T[fura] = p[1:-1, :-2][fura]
    return T


def por_cima(T, *outras):
    for O in outras:
        T = np.where(O >= 0, O, T)
    return T


def por_baixo(T, *outras):
    for O in outras:
        T = np.where(T >= 0, T, O)
    return T


def pinta_em(T, novo):
    """Troca os tons de T pelos de 'novo' e devolve T: toda peça escreve na tela que recebeu."""
    T[:] = novo
    return T


def fio(s, c, longo, grosso, voltas, d, sem, nc=0):
    """O ruído em fios, de uns -1 a 1: compridos em s, com 'grosso' pixels em c. Com d de 0 a 1 eles andam 'voltas' x 'longo' pixels em s e
    fecham o ciclo; 8 quadros e 2 voltas de 8 pixels dão 2 pixels por quadro, a velocidade de quase todos os aprovados."""
    a = R([s / longo - voltas * d, c / grosso], [voltas, nc], sem) + 0.4 * (R([2 * (s / longo - voltas * d), c / grosso * 1.7], [2 * voltas, 0], sem + 1) - 0.5)
    return np.tanh(1.15 * (a - 0.5) / 0.2)


def tiras(faixa, s, sem, cheio=0.48, passo=16):
    """Línguas estreitas lado a lado, cada uma com a sua fase: de -1 a 1.9, claras no corpo da língua. faixa: em que tira cada pixel está (1 por
    tira, uns 2 a 3 pixels de largura); s: pixels no rumo contrário ao do movimento, já somado o que andou; 'passo' é o que cabe numa volta."""
    k0 = np.floor(faixa).astype(int)
    m0, f = faixa - k0 - 0.5, np.full((H, W), -1.0)
    for g in (-1, 0, 1):
        k = k0 + g
        fa, al = (k * 0.618 + 0.13 * S(k, 1, 520 + sem)) % 1, S(k, 2, 520 + sem)
        q = (s / passo + fa) % 1                                           # 0 na ponta da língua, cresce para o pé dela
        gr = (0.12 + 0.30 * np.minimum(1, q / 0.28)) * (q < cheio + 0.17 * al)
        f = np.maximum(f, np.clip((gr - np.abs(m0 - g)) / 0.22 + 0.35, 0, 1) * (1.0 + 0.9 * al) - 1.0 + 0.35 * (1 - np.abs(q - 0.3)))
    return f


def onda(a, l, p):
    """Uma língua de luz numa volta p de 0 a 1: acende de repente em a - l e apaga aos poucos até a."""
    w = (a - p) % 1
    return np.where(w < l, 1 - (w / l) ** 1.5, 0) * np.minimum(1, w / 0.06)


# ---------------------------------------------------------------- traços pequenos
def bloco(T, x, y, l, a, tom, canto=True, cima=False):
    """Um pedacinho de l por a pixels, com um canto comido se for de 4 ou mais."""
    x, y = int(math.floor(x)), int(math.floor(y))
    for e in range(a):
        for g in range(l):
            if canto and l * a >= 4 and (e, g) == (0, 0):
                continue
            if 0 <= y + e < H and 0 <= x + g < W and (cima or T[y + e, x + g] < 0):
                T[y + e, x + g] = tom


def linha(pts):
    """Os pixels de uma linha quebrada, de 1 pixel de grossura."""
    pts = [(int(round(x)), int(round(y))) for x, y in pts]
    l = []
    for (a, b), (c, d) in zip(pts, pts[1:]):
        n = max(abs(c - a), abs(d - b))
        l += [(int(round(a + (c - a) * i / n)), int(round(b + (d - b) * i / n))) for i in range(n)]
    return l + [pts[-1]]


def fio_fino(T, pts, tons, falha=0, sem=0):
    """Uma linha de 1 pixel com os tons da raiz à ponta; falha: quanto dela some em trechos."""
    l = linha(pts)
    for i, (x, y) in enumerate(l):
        u = i / len(l)
        if falha and sorte(sem, i // 5, 143) < falha * (0.35 + u):
            continue
        if 0 <= y < H and 0 <= x < W:
            T[y, x] = max(T[y, x], tons[min(len(tons) - 1, int(u * len(tons)))])


def lasca(T, x, y, ang, comp, larg, tons):
    """Um caco comprido, apontado para o ângulo (em graus): lado de cima claro, de baixo escuro."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    al, tr = (X - x) * c + (Y - y) * s, -(X - x) * s + (Y - y) * c
    u = (al + comp / 2) / comp
    m = (u >= 0) & (u <= 1) & (np.abs(tr) <= larg * np.minimum(1, np.minimum(u * 3.2, (1 - u) * 1.5)) + 0.35)
    T[m] = np.where(tr[m] * (1 if c >= 0 else -1) < 0.15 * larg, tons[0], tons[1])


def brilho4(T, x, y, r, tom, claro=5):
    """Uma estrelinha de quatro pontas, com a metade de baixo e da direita um tom abaixo."""
    x, y = int(x), int(y)
    for e in range(-r, r + 1):
        for g in range(-r, r + 1):
            d = abs(e) + abs(g)
            if (e == 0 or g == 0) and d <= r or (r >= 3 and max(abs(e), abs(g)) <= max(0, (r - 2) // 2) and d <= max(1, r // 2)):
                if 0 <= y + e < H and 0 <= x + g < W:
                    T[y + e, x + g] = claro if d <= max(1, r // 2) and e <= 0 and g <= 0 else (tom if e <= 0 and g <= 0 else max(1, tom - 1))


def cruz(T, x, y, braco, grossura, esfria=0):
    """Uma cruz sempre em pé e inteira, com um fio de sombra embaixo e à direita. Símbolo não se rasga nem entorta: sobe, encolhe em passos e some."""
    x, y, b, g = int(round(x)), int(round(y)), braco, grossura
    n = 2 * b + g
    c = np.zeros((n + 1, n + 1), bool)
    c[b:b + g, :n] = c[:n, b:b + g] = True
    som = np.zeros_like(c)
    som[1:, 1:] = c[:-1, :-1]
    dentro = c & ~(np.roll(c, -1, 0) & np.roll(c, -1, 1) & np.roll(np.roll(c, -1, 0), -1, 1))
    dentro[-1] = False
    for i in range(n + 1):
        for j in range(n + 1):
            a, q = y - n // 2 + i, x - n // 2 + j
            if 0 <= a < H and 0 <= q < W:
                if c[i, j]:
                    T[a, q] = max(1, (4 if dentro[i, j] and g > 1 else 5) - esfria)
                elif som[i, j] and g > 1:
                    T[a, q] = 2


# ---------------------------------------------------------------- voa: cabeça e cauda numa energia só
def voador(T, t, c=(93, 48), r=12.5, cauda=52, rumo=0, linguas=3, abre=0.35, afina=0.25, brasa=False, sem=0):
    """Projétil, cometa, flecha de energia: a cabeça e a cauda são a mesma luz, que nasce na ponta da frente e corre para trás 2 pixels por
    quadro. A cauda se divide em 'linguas', se rasga e acaba em pedaços; 'abre' é quanto elas se afastam e 'afina' (0 a 1) quanto a cauda estreita. Sem contorno escuro em volta da bola.
    brasa: a bola é uma esfera quente que se lê sozinha (cometa), em vez de energia (projétil)."""
    d, q = t / 8, r / 12.5
    tras, lado = eixo(c[0], c[1], rumo)
    x, y = -tras / q, lado / q                                             # medidas da cabeça do aprovado
    rho = np.hypot(x, y)
    # a cauda: línguas que saem da bola, cada uma com o seu comprimento, e um rasgo que cresce para trás
    u = tras / max(1.0, cauda)
    anda = tras * (1 - 0.22 * np.clip(u, 0, 1))                            # mais longe, mais depressa
    corre = fio(anda, lado, 8, 2.4, 2, d, 700 + sem)
    bal = 0.9 * np.sin(anda * TAU / 16 - TAU * d + sem)
    f = tiras((lado + bal * np.clip(3 * u, 0, 1)) / 2.7 + 40.5, 16 * d - anda, sem + 7, 0.62)
    n = max(1, linguas)
    melhor = np.full((H, W), 9.0)
    for j in range(n):
        z = [sorte(sem, j, e, 720) for e in range(4)]
        k = (j - (n - 1) / 2) / max(1, (n - 1) / 2) if n > 1 else 0.0      # de -1 a 1
        comp = 1.0 - (0.10 + 0.34 * z[0]) * (k != 0)
        meio = r * (0.50 * k * (1 - afina * np.clip(u * 1.6, 0, 1)) + abre * k * np.clip(u, 0, 1.2) ** 0.8 * 1.9) + 1.8 * np.sin(TAU * (tras / 48 - d + z[2])) * np.clip(u * 2.4, 0, 1)
        lar = r * (0.92 if n == 1 else 0.62 - 0.12 * abs(k) + 0.16 * z[3]) * (1 - np.clip(u / comp, 0, 1) ** 1.5) ** 0.8 * (1 - afina * np.clip(u * 1.6, 0, 1)) + 0.8
        melhor = np.minimum(melhor, np.where((u > -0.12) & (u < comp), np.abs(lado - meio) / lar, 9))
    atras_da_bola = np.clip((tras - 0.25 * r) / max(1.0, cauda - 0.25 * r), 0, 1)
    rasgo = np.interp(atras_da_bola, [0.02, 0.16, 0.42, 0.70, 1.0], [-3, -1.0, 0.0, 0.70, 1.15])
    corpo = (melhor < 1 + 0.30 * corre) & (np.abs(lado) < r * (0.93 + 0.13 * corre - 0.10 * np.sin(anda * TAU / 16 - TAU * d + (lado > 0) * 2.4) * np.clip(tras / r, 0, 1) + 0.5 * abre * np.clip((tras - 0.4 * r) / r, 0, 9))) & (f + 0.22 * corre > rasgo) & ((tras > 0) | (np.hypot(tras, lado) < 0.92 * r))
    tom = 3.3 - 1.7 * np.clip(u, 0, 1) - 0.9 * np.minimum(melhor, 1) ** 2 + (1.0 + 0.5 * np.clip(u, 0, 1)) * np.clip(f, -1, 1.5) + 0.3 * corre
    C = np.where(corpo, np.clip(np.round(tom), 1, 4), -1).astype(int)
    # a cabeça: frentes em arco, do feitio da ponta, que andam para trás na mesma velocidade da cauda
    if brasa:
        rr = r * 0.86
        a, b = -tras / rr, lado / rr
        ro = np.hypot(a, b)
        cc = np.sqrt(np.maximum(1 - ro * ro, 0))
        s = np.arccos(np.clip((a * 0.90 + cc * 0.436) / np.maximum(1, ro), -1, 1)) * rr
        fi = np.arctan2(b, a * 0.436 - cc * 0.90) / TAU % 1
        fz = fi * 11 + 0.25 * np.sin(s / 6.0 + fi * TAU * 2)
        jj, fr = np.floor(fz).astype(int) % 11, 2 * np.abs(fz % 1 - 0.5)
        p = (s / 16.0 + S(jj, 161 + sem) - d) % 1
        ling = 1.0 - 1.9 * np.abs(p - 0.12) - 0.9 * fr ** 2 * (0.4 + p)
        f8 = R([fi * 13, (s - 2.0 * t) / 8.0], [13, 2], 163 + sem) - 0.5
        v = 5.25 - 3.1 * (s / (26.0 * rr / 10.6)) ** 0.95 + (1.35 * ling + 0.3 * f8) * np.clip((s - 4.5) / 6, 0, 1)
        cab, topo = ro <= np.where(tras < 0, 1.06, 1.0), 5
    else:
        frente = (14.0 - x) - y * y / 26.0
        torto = 3.2 * (R([frente * q / 8 - 2 * d, y / 5.0], [2, 0], 410 + sem) - 0.5) * np.clip(np.abs(y) / 5, 0, 1) + 1.2 * np.sin(y / 3.1) * np.clip(np.abs(y) / 6, 0, 1)
        p = ((frente * q + torto) / 16 - d) % 1
        luz = np.maximum(onda(0.60, 0.50, p), 0.8 * onda(1.0, 0.34, p))
        f = fio(frente * q, y, 8, 2.6, 2, d, 420 + sem)
        comprido = fio(frente * q, y * (1 + 0.35 * np.clip(-x / 14, 0, 1)), 16, 2.2, 1, d, 431 + sem)
        atras = np.clip((5 - x) / 14, 0, 1)
        nuc = np.hypot((x - 4.5 - 0.8 * np.cos(TAU * d)) / 1.25, y - 0.5 * np.sin(TAU * d))
        foco = 2.55 * np.clip(1 - nuc / 8.5, 0, 1) ** 0.9                  # o clarão da frente respira com a luz que passa
        v = 2.4 + foco + 1.1 * (2 * luz - 1) * (1 - 0.25 * np.clip(1 - nuc / 5, 0, 1)) * (1 - 0.6 * atras) + 0.5 * f * (1 - 0.4 * atras) + 1.05 * atras * comprido
        v = np.where(nuc > 5.5, np.minimum(v, 4.4), v) - 0.2 * (y < -3)
        cab, topo = rho <= 12.6 + 0.9 * luz * (x > 0) + 0.5 * f, 5
    k = suave(-0.15 * r, 0.62 * r, tras)                                   # a passagem da cabeça para a cauda é aos poucos: sem divisa
    if brasa:
        k = k * (ro > 0.93)
    dentro = cab & (tras < 0.75 * r)
    mist = np.where(C >= 1, tom, 1.6)
    N = junta(np.where(dentro, np.clip(np.round((1 - k) * v + k * mist), 1, topo), C).astype(int), 4, 3)
    # junto da bola nenhum vazio fechado entre ela e a cauda, e nada solto em volta; na cauda, nenhum vazio fechado grande
    lab, tam = comp8(N < 0)
    for j in range(1, len(tam)):
        m = lab == j
        if not (m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()) and (tras[m].min() < 1.5 * r or tam[j] > 26):
            N[m] = np.clip(np.round(tom[m]), 1, 3).astype(int)
    lab, tam = comp8(N >= 0)
    for j in range(1, len(tam)):
        m = lab == j
        if tam[j] < max(tam) and tras[m].min() < 1.3 * r:
            N[m] = -1
    return pinta_em(T, por_cima(T, junta(N, 4, 3)))


# ---------------------------------------------------------------- fica no lugar: chama
def chama(T, t, cx=72, pe=76, alto=56, largo=19, linguas=5, inclina=0.0, sem=0, claro=1.0):
    """Fogo, aura, tocha: o pé é firme e a ponta viva. Tudo sobe 2 pixels por quadro, inclusive os fios de dentro e o pé, sem mancha lisa nem
    pixel parado. alto e largo em pixels (largo é a metade da largura); inclina empurra a ponta para o lado, em pixels."""
    d = t / 8
    h = (pe - Y) / alto
    hc = np.clip(h, 0, 1)
    eixo_x = cx + inclina * hc ** 1.4 + 0.16 * largo * hc ** 1.1 * np.sin(TAU * (hc * 1.15 - d) + sem)
    x = X - eixo_x
    # a silhueta: gota de base curva, com línguas de alturas diferentes que nascem no ombro e sobem
    lado = x > 0
    fase = np.where(lado, 0.15, 0.62)
    p = ((Y + 2.0 * t) / 16 + fase) % 1                                    # 0 na ponta de cada língua, cresce para o pé dela
    lic = np.where(p < 0.72, (p / 0.72) ** 0.8, (1 - p) / 0.28)
    w = largo * np.interp(hc, [0, 0.05, 0.16, 0.30, 0.5, 0.68, 0.84, 1.0], [0.60, 0.88, 1.0, 1.0, 0.76, 0.46, 0.22, 0.0])
    borda = R([x / 3.0 + 30, (Y + 2.0 * t) / 8.0], [0, 2], 740 + sem) - 0.5
    w = w * (0.88 + 0.20 * lic * np.clip(h * 5, 0.2, 1)) + 1.8 * borda * np.clip(h * 6, 0.15, 1)
    base = pe - 0.13 * alto * np.clip(np.abs(x) / largo, 0, 1.2) ** 2
    a = np.abs(x) / np.maximum(w, 0.3)
    f = tiras(x / np.maximum(np.maximum(w, 4) / (linguas + 0.2), 2.1) + 0.35 * np.sin((Y + 2 * t) * TAU / 16) + 40, Y + 2.0 * t, sem)
    f = (f - f.mean()) / f.std()
    n = R([x / 2.6 + 3, (Y + 2.0 * t) / 8.0], [0, 2], 131 + sem) - 0.5
    rasgo = np.interp(h, [0.45, 0.7, 0.9, 1.05], [-9, -1.15, 0.1, 1.1])
    corpo = (a < 1) & (Y <= base + 1.2 * n) & (h < 1.12) & (0.7 * f + 2.2 * n > rasgo)
    quente = np.clip(1 - a ** 1.7, 0, 1) ** 0.75 * np.interp(h, [0, 0.10, 0.28, 0.55, 0.8, 1], [0.66, 0.92, 1.0, 0.66, 0.34, 0.18])
    v = 1.15 + 3.05 * claro * quente + (0.80 + 0.25 * quente) * np.clip(f, -1.3, 1.6) + 1.0 * n
    N = np.where(corpo, np.clip(np.round(v), 1, 5), -1).astype(int)
    return pinta_em(T, por_cima(T, junta(N, 3, 4)))


def fagulhas(T, t, cx=72, y0=52, sobe=30, abre=14, n=7, tom=4, sem=0, rumo=-90):
    """Pedacinhos que se soltam, andam no rumo do efeito, encolhem e somem perto dele. Fecham o ciclo."""
    c, s = math.cos(math.radians(rumo)), math.sin(math.radians(rumo))
    for j in range(n):
        z = [sorte(j, e, 760 + sem) for e in range(5)]
        v = (t / 8 + (j + 0.6 * z[0]) / n) % 1
        if v > 0.86:
            continue
        de_lado = (z[1] - 0.5) * 2 * abre * (1 - 0.35 * v) + 1.6 * math.sin(TAU * (v + z[2]))
        anda = sobe * (0.15 + v) * (0.75 + 0.35 * z[3])
        l, a = ((2, 2), (1, 2), (2, 1))[j % 3] if v < 0.55 else (1, 1 + (v < 0.7))
        if abs(c) > abs(s):
            l, a = a, l
        bloco(T, cx + c * anda - s * de_lado, y0 + s * anda + c * de_lado, l, a, max(1, tom - int(v * 2.6)), False)
    return T


# ---------------------------------------------------------------- fica no lugar: energia que gira, esfera, poça, bolhas
def esfera(T, t, c=(72, 48), r=12, sem=0):
    """Uma esfera de energia em degraus que fervem, com o claro no alto à esquerda e um aro que se lê. Para carregar, orbe, núcleo de magia."""
    x, y = X - c[0], Y - c[1]
    rho, an = np.hypot(x, y) / r, np.arctan2(y, x) / TAU % 1
    m1 = fio(an * 54 + 10 * rho, rho * r, 9, 2.6, 3, t / 8, 94 + sem)
    d = np.hypot(x + 0.16 * r, y + 0.20 * r) / r
    v = np.clip(np.round(5.75 - 3.6 * d ** 1.25 + 0.40 * m1 * (d > 0.42)), 2, 5)
    den = rho <= 1.0
    aro = den & (rho > 1 - 1.3 / r)
    v[aro] = np.where((x + y)[aro] < 0, 4, 3)
    T[den] = v[den].astype(int)
    return T


def sugados(T, t, c=(72, 48), perto=14, longe=30, n=11, comp=10, grosso=2.4, giro=1.1, sem=0):
    """Riscos de luz que entram em espiral e acabam na borda de uma esfera: a ponta de dentro é a acesa. giro negativo inverte o lado."""
    for j in range(n):
        z = [sorte(j, e, 770 + sem) for e in range(3)]
        v = (t / 8 + j * 0.382) % 1
        dd = longe - (longe - perto) * v ** 1.3
        g = TAU * (j + 0.5 * z[0]) / n + giro * v
        l = comp * min(1, 0.3 + 1.6 * v) * min(1, (1.04 - v) * 5) * (0.8 + 0.4 * z[1])
        if l < 1.5:
            continue
        # o risco segue o caminho que acabou de fazer
        for i in range(int(l * 2)):
            u = i / (l * 2)
            dr = dd + l * u * 0.80
            ga = g - giro * 0.55 * l * u / max(dr, 1) * (longe / 24)
            e = max(1, int(round(grosso * min(1, 0.55 + v) * (1 - u) ** 0.6 * min(1, 0.6 + u * 4))))
            bloco(T, c[0] + dr * math.cos(ga) - e / 2 + 0.5, c[1] + dr * math.sin(ga) - e / 2 + 0.5, e, e, max(1, int(round(5.3 - 4.4 * u ** 0.7))), e > 2)
    return T


def vortice(T, t, c=(72, 48), r=(15.75, 23.9), bracos=3, torce=0.95, centro=0.24, sem=3):
    """Braços de luz que giram para dentro de um miolo escuro e parado. A volta fecha em 1/bracos de giro. Para portal, redemoinho, sugador."""
    x, y = (X - c[0]) / r[0], (Y - c[1]) / r[1]
    p, an = np.hypot(x, y), np.arctan2(y, x) / TAU
    lp = np.log(np.clip(p, 0.08, 2))
    q = bracos * an - torce * lp - t / 8 + 0.10 * np.sin(TAU * bracos * an + 9 * p)
    fr = q % 1.0
    f = R([fr * 7, lp * 2.2 + 30], [7, 0], sem) - 0.5
    v = 1 + (np.clip(1.15 - 1.55 * fr, 0, 1) + 0.55 * f) * (0.9 + 2.9 * np.clip((p - 0.15) / 0.75, 0, 1))
    den = p <= 1
    T[den] = np.clip(np.round(v), 1, 4).astype(int)[den]
    frente = den & (fr < 0.10 + 0.05 * p) & (p > 0.34)
    T[frente] = np.where(p > 0.62, 5, 4)[frente]
    T[den & (fr > 0.90) & (p > 0.25)] = 1
    if centro:
        n = R([(an % 1) * 12 - 4 * t / 8, an * 0], [4, 0], sem + 31)
        T[p <= centro * (0.86 + 0.3 * n)] = 0
    return T


def aro(T, t, c=(72, 48), r=(16.3, 24.5), esp=4.7, sem=65):
    """O aro de energia em volta de um vórtice ou de uma barreira: não sai do lugar, a luz corre nele e línguas pequenas correm por fora."""
    m = max(r)
    x, y = (X - c[0]) / r[0] * m, (Y - c[1]) / r[1] * m
    d, an = np.hypot(x, y) - m, (np.arctan2(y, x) / TAU) % 1
    pq = np.full(an.shape, t / 8 * 4)
    a = R([an * 20 - 5 * t / 8, an * 0], [5, 0], sem) * 0.55 + 0.45 * R([an * 13, pq], [13, 4], sem + 1)
    b = R([an * 28 - 7 * t / 8, an * 0], [7, 0], sem + 2) * 0.6 + 0.4 * R([an * 17, pq], [17, 4], sem + 3)
    e = esp / 2
    lingua = R([(an - 0.018 * np.clip(d, 0, 9)) * 32 - 8 * t / 8, pq], [8, 4], sem + 4)
    fora = e * (0.35 + 1.1 * a) + e * 3.4 * np.clip(lingua * (0.6 + 0.8 * a) - 0.46, 0, 1)
    den = e * (0.45 + 1.0 * b)
    ok = (d <= fora) & (d >= -den)
    z = np.where(d > 0, d / np.maximum(fora, 0.5), -d / np.maximum(den, 0.5))
    v = np.where(z < 0.12 + 1.2 * b * a, 5, np.where(z < 0.66, 4, 3))
    v = np.where((d > 0) & (d > 0.45 * e), np.where(d > 1.05 * e, 2, 3), v)
    T[ok] = v[ok]
    return T


def giro(T, t, forma, pe, alto, achata=0.24, passo=7.0, frente=True, sem=0, tom=3.2, rasga=None):
    """Uma superfície que gira em volta de um eixo em pé: tornado, funil, coluna de vento, saia de poeira, redemoinho visto de lado. Na frente
    a matéria vai para a direita, atrás para a esquerda, meia volta por ciclo. forma(h, t) dá (centro, meia largura) na altura h, de 0 no pé a
    1 no alto; pe é o y do chão e alto a altura em pixels. Desenhe a de trás (frente=False, tom menor) e depois a da frente. Tudo o que o
    vento carrega sai da mesma peça, com outra forma: a poeira do pé gira nas mesmas faixas. rasga: ([alturas], [de -1 inteiro a 1 vazio])."""
    d = t / 8
    cx, w = forma((pe - Y) / alto, t)
    q = np.clip((X - cx) / w, -1, 1)
    funda = np.sqrt(1 - q * q) * (1 if frente else -1)                     # 1 bem na frente, -1 bem atrás
    h = (pe - Y + achata * w * funda) / alto                               # a altura do anel deitado que passa neste pixel
    cx, w = forma(h, t)
    q = (X - cx) / np.maximum(w, 1)
    an = np.arctan2(funda, q) / TAU
    s, sobe = (an % 1) * 72, (h * passo + an) * 8.0                        # as faixas sobem em espiral
    n, m = fio(-s, sobe, 12, 2.6, 3, d, 21 + sem), fio(-s, sobe, 24, 4.0, 3, d, 31 + sem)
    c = fio(-s, sobe, 6, 2.2, 6, d, 61 + sem)                              # fios curtos, para nenhuma faixa ficar lisa
    den = (np.abs(q) <= 0.93 + 0.10 * n) & (h >= 0) & (h <= 0.94 + 0.06 * fio(-s, 0 * s, 6, 1, 3, d, 41 + sem))
    if rasga is not None:
        den &= 0.7 * n + 0.8 * c > np.interp(h, *rasga)
    elif frente:
        den &= n + 0.4 * m > -0.75                                         # entre as faixas da frente vê-se o lado de trás
    v = tom + (-1.0 * q - 1.5 * np.abs(q) ** 3 if frente else -0.4 * np.abs(q)) + 1.0 * n + 0.4 * m + 0.6 * c
    return pinta_em(T, np.where(den, np.clip(np.round(v), 1, 5), T).astype(int))


def orbita(T, t, c=(72, 48), pecas=((38, 0.10, 3, 1, 4), (33, 0.31, 2, 2, 3), (41, 0.22, 2, 1, 2)), achata=0.56, inclina=-11, pares=2, sentido=1):
    """Pedaços soltos que dão a volta de verdade, no sentido da luz. pecas: (raio, lugar de 0 a 1, largura, altura, tom), cada uma repetida
    'pares' vezes em volta; 1/pares de volta fecha o ciclo. sentido 1: na frente vão para a esquerda; -1: para a direita. Tem de ser o da luz."""
    a = math.radians(inclina)
    for rr, g0, l, al, tom in pecas:
        for k in range(pares):
            g = TAU * (g0 + (k + sentido * t / 8) / pares)
            x, y = rr * math.cos(g), rr * achata * math.sin(g)
            bloco(T, c[0] + x * math.cos(a) - y * math.sin(a) - l / 2 + 0.5, c[1] + x * math.sin(a) + y * math.cos(a) - al / 2 + 0.5, l, al, tom)
    return T


def bolha(T, x, y, r, tom=2):
    """Uma bolha redonda: miolo escuro, aro claro, um brilho no alto. O centro cai sempre no pixel ou na divisa: sai simétrica."""
    r = round(2 * r) / 2
    if r < 1:
        return T
    m = 0.5 if (2 * r) % 2 else 0.0
    cx, cy = round(x - m) + m, round(y - m) + m
    x, y = X - cx, Y - cy
    d = np.hypot(x, y)
    den = d <= r + 0.12
    if r < 2:
        T[den] = tom + 1
        return T
    beira, l = den & (d > r - 1.05), 0.6 * x + 0.8 * y
    T[den] = max(1, tom - 1)
    T[den & ~beira & (l > 0.28 * r)] = tom
    T[beira] = tom + 1
    T[beira & (l > 0.45 * r)] = max(1, tom - 1)
    if r >= 3:
        a = max(1, round(0.3 * r))
        T[den & (np.abs(x + 0.42 * r) <= a / 2) & (np.abs(y + 0.45 * r) <= a / 2 + 0.01)] = 5
        T[den & ~beira & (np.abs(x - 0.38 * r) <= 0.6) & (np.abs(y - 0.42 * r) <= 0.6)] = tom + 1
    else:
        T[den & (np.abs(x + 0.5) <= 0.5) & (np.abs(y + 0.5) <= 0.5)] = 5
    return T


def estoura_bolha(T, x, y, r, idade, tom=2, sem=0):
    """O aro da bolha que se parte em 3 ou 4 pedaços grossos, que abrem e caem. idade de 0 a 1 (uns 2 quadros)."""
    if not 0 <= idade < 1:
        return T
    rr = max(2.4, r)
    d = rr * (1 + 0.42 * idade) + 0.4
    dy = Y - y - 1.6 * idade * idade
    n = 4 if rr > 3.6 else 3
    fr = (np.arctan2(dy, X - x) / TAU % 1 * n + 0.31 * sem) % 1
    m = (np.abs(np.hypot(X - x, dy) - d) < (2.5 if rr > 3.6 else 1.9) * (1 - 0.30 * idade) / 2 + 0.12) & (fr < 0.74 - 0.30 * idade) & (T < 0)
    T[m] = np.where(fr < 0.34, min(5, tom + 2), tom + 1)[m] - (idade > 0.6)
    return T


def bolhas(T, t, cx=72, largo=26, y0=66, topo=22, n=6, r=(3.2, 6.0), tom=2, balanca=2.0, sem=0):
    """Bolhas que nascem em y0, incham, sobem no passo de cada uma e estouram em alturas diferentes. Fecham o ciclo."""
    for j in range(n):
        z = [sorte(j, e, 780 + sem) for e in range(5)]
        v = (t / 8 + (j + 0.35 * z[0]) / n) % 1                            # uma de cada vez, e longe da anterior
        rr = r[0] + (r[1] - r[0]) * z[1]
        x0 = cx + largo * (((j * 0.618 + 0.2 * z[2]) % 1) * 2 - 1)
        fim = topo + (y0 - topo) * 0.35 * z[3]
        vive = 1 - 1.5 / 8
        onde = lambda v: (x0 + balanca * math.sin(TAU * (v + z[4])), y0 - (y0 - fim) * v / vive)
        if v < vive:
            bolha(T, *onde(v), rr * min(1, 0.35 + 2.6 * v), tom)
        else:
            estoura_bolha(T, *onde(vive), rr, (v - vive) / (1 - vive), tom, j)
    return T


def poca(T, t, cx=72, cy=68, rx=31, ry=7, tom=2, manchas=7, sem=0):
    """Líquido grosso no chão: beira desigual, fio de luz partido na frente, manchas que respiram cada uma na sua hora e sombra no pé."""
    u, v = (X - cx) / rx, (Y - round(cy)) / ry
    an, rho = np.arctan2(v, u), np.hypot(u, v)
    lim = 0.95 + 0.035 * np.sin(3 * an + 0.7) + 0.030 * np.sin(5 * an + 2.1 + 0.5 * math.sin(TAU * t / 8)) + 0.02 * np.sin(9 * an + 0.4)
    den = rho <= lim
    T[den] = tom
    dentro = den & (rho / lim < 0.80 + 0.06 * np.sin(4 * an + 1.0))
    T[dentro] = tom + 1
    for j in range(manchas):
        z = [sorte(sem + 103, j, e) for e in range(4)]
        g = TAU * (j * 0.382 + 0.1 * z[0])
        raio = 0.6 * math.sqrt((j + 0.6) / 7)
        px, py = raio * math.cos(g), raio * math.sin(g)
        inch = 0.75 + 0.35 * math.sin(TAU * (t / 8 + z[1]))
        T[dentro & (np.hypot((u - px) / (0.13 + 0.12 * z[2]), (v - py) / 0.17) < inch)] = tom + 2
    pe = den & (v > 0.1) & ~np.roll(den, -1, 0)
    luz = den & (v > 0.1) & ~pe & np.roll(pe, -1, 0)
    falha = R([X / 4.0 + 48, np.full((H, W), t / 8 * 4)], [0, 4], sem + 1)
    T[luz & (falha > 0.30)] = tom + 2
    T[luz & (falha > 0.74) & (np.abs(u) < 0.7)] = min(5, tom + 3)
    T[pe] = 1
    return T


def gotas(T, t, cx=72, cy=68, rx=27, n=4, salta=9, tom=3, sem=0):
    """Respingos vivos: saltam da beira da poça, caem ao lado, achatam e voltam para ela. Nada fica parado em volta."""
    for j in range(n):
        lado = -1 if j % 2 == 0 else 1
        z = [sorte(j, e, 790 + sem) for e in range(3)]
        w, dist, alt = (t + 8 * (j * 0.382 + 0.1 * z[0])) % 8, 6 + 4 * z[1], salta * (0.65 + 0.45 * z[2])
        G = tela()
        if w < 4.4:
            u = w / 4.4
            x, y = cx + lado * (rx + dist * u), cy - 2 - alt * 4 * u * (1 - u) + 2 * u
            bloco(G, x - 1, y - 1, 2, 3 if u < 0.25 or u > 0.8 else 2, tom, False)
        elif w < 5.4:
            x = cx + lado * (rx + dist)
            bloco(G, x - 2.5, cy + 0.5, 5, 1, tom, False)
            bloco(G, x - 1.5, cy - 0.5, 3, 1, tom + 1, False)
        elif w < 7.6:
            bloco(G, cx + lado * (rx + dist - 2.2 * (w - 5.0)) - 2, cy + 0.5, 4 if w < 6.6 else 3, 1, tom, False)
        pinta_em(T, por_baixo(T, G))
    return T


def anel_no_chao(T, t, c=(72, 68), r=26, achata=0.34, esp=5.2, tom=4, sem=0):
    """Um anel mágico deitado no chão: a luz corre nele e ele respira; não sai do lugar."""
    pul = 0.5 - 0.5 * math.cos(TAU * t / 8)
    ra, rb, g = r + 1.8 * pul, r * achata, esp + 0.23 * esp * pul
    x, y = (X - c[0]) / ra, (Y - c[1]) / rb
    rho, an = np.hypot(x, y), np.arctan2(y, x) / TAU % 1
    d = (rho - 1) * rb * (1 + (ra / rb - 1) * np.abs(np.cos(TAU * an)) * 0.55)
    e = g / 2 * (0.72 + 0.42 * np.abs(np.sin(TAU * an)))
    casas = 3 * max(1, int(round(TAU * r / 33)))                           # o desenho se repete a cada 3 casas: a luz anda 3 por volta e fecha
    m1 = fio(an * casas * 11, d, 11, 1.8, 3, t / 8, 92 + sem)
    k = np.abs(d) < e * (1 + 0.22 * m1)
    T[k] = np.clip(np.round(tom - 0.75 - 1.5 * np.abs(d / np.maximum(e, 0.5) + 0.15) + 1.0 * m1 + 0.5 * pul), 1, 4)[k]
    return T


def feixes(T, t, c=(72, 68), rx=25.5, ry=8.0, n=11, alto=22, sobe=34, onde="todos", sem=0):
    """Riscos de luz que nascem num anel do chão, sobem, se soltam e somem afinando. onde: 'tras' (antes do anel), 'frente' ou 'todos'."""
    for j in range(n):
        z = [sorte(j, e, 91 + sem) for e in range(5)]
        g = TAU * (j + 0.5) / n
        y0 = c[1] + ry * math.sin(g)
        if onde != "todos" and (y0 < c[1]) != (onde == "tras"):
            continue
        x = c[0] + rx * math.cos(g)
        v = (t / 8 + j * 0.382) % 1
        comp = alto * (0.77 + 0.55 * z[1]) * min(1, v * 3.2) * min(1, (1.02 - v) * 2.4)
        pe = y0 - sobe * max(0, v - 0.28) ** 1.15
        w = (5, 4, 6, 4, 5, 4)[j % 6] * min(1, 0.5 + 2.6 * min(v, 1 - v) * 2)
        for i in range(int(comp)):
            u = i / max(1, comp)
            l = max(1, int(round(w * (1 - u) ** 0.42 * min(1, 0.55 + u * 5))))
            yy, xx = int(pe - i), int(round(x - l / 2))
            for e in range(l):
                if 0 <= yy < H and 0 <= xx + e < W:
                    b = 3 if u < 0.42 else 2 if u < 0.78 else 1
                    T[yy, xx + e] = max(1, (b + 1 if e == (l - 1) // 2 and l >= 3 and u < 0.62 else b if e <= l // 2 else b - 1) - (v > 0.72))
    return T


# ---------------------------------------------------------------- toca uma vez: raio
def raio(T, t, pts, grosso=4.4, forca=1.0, de=0.0, ate=1.0, sem=0):
    """O tronco de um raio em zigue-zague, que afina de 'grosso' (metade, no alto) até um pixel no fim. de/ate: o trecho que se vê, de 0 a 1."""
    P = np.array(pts, float)
    d0 = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    s = np.arange(0, d0[-1], 0.4)
    P = np.c_[np.interp(s, d0, P[:, 0]), np.interp(s, d0, P[:, 1])]
    d, q = np.full((H, W), 99.0), np.zeros((H, W), int)
    for i in range(len(P)):
        e = np.hypot(X - P[i, 0], Y - P[i, 1])
        m = e < d
        d[m], q[m] = e[m], i
    i2, i1 = np.minimum(q + 3, len(P) - 1), np.maximum(q - 3, 0)
    d = d * np.where((X - P[q, 0]) * (P[i2, 1] - P[i1, 1]) - (Y - P[q, 1]) * (P[i2, 0] - P[i1, 0]) >= 0, 1, -1)
    u, N = q / len(P), tela()
    liga = (u < (1.1 if ate >= 1 else ate)) & (u > (de if de > 0 else -0.05))
    afina = np.interp(u, [0, 0.25, 0.5, 0.75, 1], [grosso, 0.75 * grosso, 0.523 * grosso, 0.341 * grosso, 0.75]) * forca
    m1 = fio(u * 66 - 1.5 * t, d, 10, 1.7, 50, 0, 46 + sem)
    deg = R([u * 24, np.sign(d) * 3 + 9.5], [0, 0], 3 + sem)
    borda = afina + (0.35 + 1.7 * deg * np.interp(u, [0, 1], [1, 0.25])) * min(1, forca)
    k = liga & (np.abs(d) < borda)
    N[k] = np.where(np.abs(d) < afina + 0.45, 2, 1)[k]
    k = liga & (np.abs(d) < afina + 0.25 * m1)
    N[k] = np.where(d + 0.6 * m1 * afina / 3 > afina * 0.30, 3, 4)[k]
    k = liga & (d < np.maximum(afina * 0.22, 0.30)) & (d > -np.maximum(afina * 0.66, 0.60))
    N[k] = 5 if t < 5 else 4
    return pinta_em(T, por_cima(T, junta(N, 4, 2)))


def galho(T, pts, vai=1.1, esfria=0, raiz=True, sem=0):
    """Um galho de 1 pixel que sai do tronco: claro na raiz, escuro na ponta. vai de 1.1 a 0: some em pedaços."""
    l = linha(pts)
    for i, (x, y) in enumerate(l):
        q = i / len(l)
        if sorte(sem, i // 6, 121) >= vai or not (0 <= y < H - 1 and 0 <= x < W):
            continue
        if T[y, x] < 0 or (T[y, x] == 1 and q < 0.2):
            T[y, x] = max(1, (4 if q < 0.40 else 3 if q < 0.74 else 2) - (not raiz) - esfria)
        if raiz and q < 0.36 and not esfria and T[y + 1, x] < 0 and (x, y + 1) not in l:
            T[y + 1, x] = 1
    return T


def correntes(T, t, cx=71, chao=77, largo=37, forca=1.0, sem=0, sobre=2):
    """Eletricidade que corre deitada no chão, diferente a cada quadro. Não sobe: fica de 4 pixels acima a 6 abaixo da linha do chão."""
    i, F = int(t), tela()
    tons = [(5, 4, 4, 3, 3, 2), (4, 4, 3, 3, 2, 2), (3, 3, 2, 2, 1), (2, 2, 1)][0 if t < 3 else 1 if t < 5 else 2 if t < 7 else 3]
    for j, (lado, fundo, cp) in enumerate(((-1, 0.0, 1.0), (1, 0.6, 1.03), (-1, 4.6, 0.78), (1, 5.0, 0.81), (-1, -2.8, 0.68), (1, -3.0, 0.65))):
        s0 = 19 * i + j + 977 * sem
        if t >= 4 and j >= 2 and sorte(s0, 1, 181) > (0.80 if t < 6 else 0.45):
            continue
        solta = 0 if j < 2 and t < 4 or sorte(s0, 2, 181) < 0.60 else 5 + int(7 * sorte(s0, 3, 181))
        comp, P = round(largo * cp) * forca * (0.78 + 0.30 * sorte(s0, 4, 181)), []
        x, k, s = float(solta), 0, 1 if sorte(s0, 5, 181) > 0.5 else -1
        while x < comp:
            z = fundo * min(1, x / 16) ** 0.8 + s * (0.5 + 0.9 * sorte(s0, k, 182)) * min(1, x / 4)
            P.append((int(round(cx + lado * x)), int(np.clip(round(chao + z), chao - 4, chao + 6))))
            s, x, k = -s, x + 4 + 4.5 * sorte(s0, k, 183), k + 1
        if len(P) < 2:
            continue
        fio_fino(F, P, tons, 0 if t < 4 else 0.22 + 0.10 * (t - 4), s0)
        if len(P) > 3 and t < 6.5:
            a, g = P[1 + int(sorte(s0, 6, 181) * (len(P) - 2))], 1 if fundo >= 0 else -1
            b = [a]
            for e in range(3):
                b.append((int(b[-1][0] + lado * (3 + 3 * sorte(s0, e, 184))), int(np.clip(b[-1][1] + g * (e % 2 == 0) + (e == 2) * g, chao - 4, chao + 6))))
            fio_fino(F, b, tons[2:], 0, s0)
    if t < 4.5:
        F[chao, cx - 3:cx + 4] = np.maximum(F[chao, cx - 3:cx + 4], 5 if t < 3 else 4)
    return pinta_em(T, np.where((F > 0) & (T <= sobre), np.maximum(T, F), T))


def faisca(T, cx, chao, i, forca=1.0):
    """A estrelinha de riscos curtos no ponto em que algo bate no chão, diferente a cada quadro i. Curta: não vira corrente que sobe."""
    F = tela()
    base = ((-5, -3), (5, -5), (0, 2), (-3, 2)) if i % 2 else ((-6, -4), (6, -4), (0, 3), (3, 2))
    for a, b in base[:3 + (i % 3 == 0)]:
        l = linha([(cx, chao), (cx + round(a * forca), chao + round(b * forca))])
        for k, (x, y) in enumerate(l):
            F[y, x] = max(F[y, x], 5 if k < len(l) * 0.6 else 4)
    for a, b in ((-8, -4 + i % 2), (8, -5 + i % 3)):
        F[chao + b, cx + a] = 4
    return pinta_em(T, np.where(F > T, F, T))


# ---------------------------------------------------------------- toca uma vez: estouro, anel de choque, estrela
def clarao(T, c=(72, 48), r=23, pontas=10, dentro=8, sem=66):
    """O quadro branco: uma estrela de pontas desiguais, quase toda no tom 5. Dura um quadro só."""
    rho, an = polar(*c)
    an = an / 360 % 1
    p = np.abs((an * pontas + 0.1) % 1 - 0.5) * 2
    lim = dentro + (r - dentro) * (0.45 + 0.55 * S(np.floor(an * pontas + 0.1).astype(int), sem)) * (1 - p) ** 1.1
    T[rho < lim + 1.6], T[rho < lim] = 4, 5
    return T


def flor(T, c=(72, 48), e=1.0, oco=0.0, gasto=-9.0, frio=0.0, sobe=0.0, n=11, comp=33.5, sem=0):
    """O estouro de fogo ou energia: massas desiguais para fora, claras no meio e escuras na ponta. e: tamanho; oco: raio já vazio no meio;
    gasto (-9 a 1): quanto se rasgou; frio: tons a menos; sobe: pixels para cima."""
    f_ = lambda *k: sorte(*k[:-1], k[-1] + sem)
    ang = np.array([(j + 0.62 * (f_(j, 61) - 0.5)) / n for j in range(n)])
    tam = e * comp / 33.5 * np.array([22 + 11.5 * (1 if j % 3 == 0 else 0.75 * f_(j, 62)) for j in range(n)])
    larg = np.array([0.044 + 0.016 * f_(j, 63) for j in range(n)]) * 11 / n
    dx, dy = X - c[0], (Y - c[1] + sobe) * 1.08
    rho, an = np.hypot(dx, dy), np.arctan2(dy, dx) / TAU % 1
    e = e * comp / 33.5
    best, dono = np.full((H, W), 9.0), np.zeros((H, W), int)
    for j in range(n):
        da, q = np.abs((an - ang[j] + 0.5) % 1 - 0.5), rho / tam[j]
        w = larg[j] * (1.35 - 0.35 * q) * np.where(q < 0.62, 1.0, np.clip((1.04 - q) / 0.42, 0, 1) ** 0.8) * np.clip(1 + 0.9 * (0.5 - q), 1, 2.2)
        v = np.where(q < 1.04, da / np.maximum(w, 0.002), 9)
        m = v < best
        best[m], dono[m] = v[m], j
    q, lado = rho / tam[dono], ((an - ang[dono] + 0.5) % 1 - 0.5) * rho / e * TAU
    m1, m2 = fio(rho / e + 7 * dono, lado, 11, 3.0, 40, 0, 64 + sem), fio(rho / e + 5 * dono, lado, 9, 3.6, 40, 0, 69 + sem)
    den = ((best < 1) | (rho < 15 * e)) & (rho > oco * (1 + 0.22 * m2)) & (m2 > gasto + 0.5 * (1 - q))
    N = np.where(den, np.clip(np.round(5.9 - 4.7 * q ** 0.85 - 0.8 * np.minimum(best, 1) ** 2 + 1.05 * m1 - frio), 1, 5).astype(int), -1)
    N[den & (vizinhos4(den) < 4) & (N > 2) & (rho > 14)] -= 1
    if not oco:
        N[rho < 8.5 * e + 2.2 * R([an * 9, 0 * an], [9, 0], 65 + sem)] = 5
    return pinta_em(T, por_cima(T, junta(N, 5, 3 if gasto < -1 else 5)))


def brasas(T, c, s, raio, lim, tom, sobe=0.0, sem=0):
    """O miolo de um estouro que se desfaz em massas grandes e pequenas, em vez de sobrar um anel vazio. s: quanto já abriu; lim: de -1.4 a 1.5."""
    xx, yy = (X - c[0]) / s, (Y - c[1] + sobe) / s
    rho, an = np.hypot(xx, yy), np.arctan2(yy, xx) / TAU % 1
    n = 0.36 * R([xx / 6.5 + 20, yy / 6.5 + 20], [0, 0], 201 + sem) + 0.40 * R([xx / 2.7 + 40, yy / 2.7 + 40], [0, 0], 202 + sem) + 0.36 * R([an * 9, rho / 6.5], [9, 0], 203 + sem)
    n = (n - n[rho < 20].mean()) / n[rho < 20].std()
    borda = np.clip((rho - 15) / 7, 0, 1)
    lim = lim + 1.5 * borda
    den = (n > lim) & (rho < 22) & (np.hypot(X - c[0], Y - c[1] + sobe) < raio + 2.0 * n)
    v = np.clip(np.round(tom + 0.75 * np.minimum(n - lim, 1.4) - 1.0 * borda), 1, 4).astype(int)
    return pinta_em(T, por_baixo(T, junta(np.where(den, v, -1), 5, 5 if tom > 1.8 else 3)))


def voam(T, t, c, n=20, perto=27, vai=11, abre=360, rumo=0, tons=(3, 2, 4, 2, 3), nasce=1.0, peso=0.12, sem=68):
    """Pedaços jogados para fora que freiam, encolhem, escurecem e somem cada um na sua hora."""
    v = t - nasce
    if v < 0:
        return T
    for j in range(n):
        z = [sorte(j, q, sem) for q in range(5)]
        g = TAU * (j + 0.7 * z[0]) / n if abre >= 360 else math.radians(rumo + (z[0] - 0.5) * abre)
        if v > 2.2 + 3.8 * z[3]:
            continue
        d = (perto + 9 * z[1]) * 0.76 + vai * v ** 0.7 * (0.5 + 0.5 * z[2])
        l, a = ((3, 2), (2, 2), (2, 3), (2, 1), (4, 2))[j % 5]
        if v > 2.4:
            l, a = max(1, l - 1), max(1, a - 1)
        bloco(T, c[0] + d * math.cos(g) * 1.08 - 1, c[1] + d * math.sin(g) * 0.92 + peso * v * v - 0.3 * v, l, a, max(1, tons[j % len(tons)] - (v > 1.5) - (v > 3)))
    return T


def raios_estrela(T, c, pontas, dentro=0.0, fora=1.0, esfria=0):
    """Uma estrela de faces chapadas. pontas: [(ângulo em graus, comprimento, meia largura na base)], desiguais. dentro/fora: o trecho de cada
    ponta que existe; suba 'dentro' de 0 a 1 para ela se apagar do centro para fora."""
    for g, L, w in pontas:
        a = math.radians(g)
        al, tr = (X - c[0]) * math.cos(a) + (Y - c[1]) * math.sin(a), -(X - c[0]) * math.sin(a) + (Y - c[1]) * math.cos(a)
        u = al / L
        m = (u >= dentro) & (u <= fora) & (np.abs(tr) < w * (1 - u) * np.where(u < 0.16, 0.55 + 2.8 * u.clip(0), 1))
        luz = (tr * math.cos(a) < 0) if abs(math.cos(a)) > 0.5 else (tr * math.sin(a) > 0)
        v = np.where(luz, np.where(u < 0.50, 4, 3), np.where(u < 0.62, 2, 1))
        v = np.where((np.abs(tr) < 0.62) & (u < 0.80) & (w > 1.6), np.where(u < 0.62, 5, 4), v)
        T[m] = np.maximum(1, v - esfria)[m]
    return T


def anel_de_choque(T, t, c=(72, 48), raio=(0, 20, 28, 34, 38, 40.5, 42, 43), grosso=(0, 0, 9.5, 7.6, 6.4, 5.4, 4.6, 3.8), partes=9, a0=None, a1=None, achata=1.0, sem=0):
    """Uma onda que abre rápido, racha em 'partes' pedaços e se esfarela pela beira de fora até sumir, cada pedaço no seu ritmo. raio e grosso:
    um valor por hora, de 0 a 7. a0, a1 (graus): só um trecho do anel. achata 0.35 deita a onda no chão."""
    f = lambda *v: pose(t, *v)
    S_, g = f(*raio), f(*grosso)
    if g < 0.5 or S_ < 2:
        return T
    rho, an = polar(c[0], c[1], achata)
    a = an / 360 % 1
    q9 = 0.55 * R([a * 9, 0 * a], [9, 0], 623 + sem)
    z = a * partes + q9 + 0.5
    casa, u = np.floor(z).astype(int) % partes, np.abs(z % 1 - 0.5) * 2    # em que pedaço, e onde nele: 0 no meio, 1 na ponta
    rit = np.array([sorte(j, 1, 630 + sem) for j in range(partes)])[casa]
    g = g * (0.62 + 0.75 * R([a * 7, 0 * a], [7, 0], 621 + sem))
    d = S_ + 2.6 * (R([a * 13, 0 * a], [13, 0], 622 + sem) - 0.5) - rho    # 0 na beira de fora, cresce para dentro
    larg = g * (0.25 + 0.75 * np.clip(1 - u ** f(9, 9, 9, 7, 4.5, 3.2, 2.6, 2.2), 0, 1))
    q = d / np.maximum(larg, 0.1)
    s = a * TAU * 40
    n = 0.55 * R([s / 4.2, (rho - S_) / 2.6 + 20], [60, 0], 631 + sem) + 0.37 * R([s / 2.0, (rho - S_) / 1.7 + 30], [126, 0], 632 + sem) + 0.08 * S(X.astype(int), Y.astype(int), 633)
    n = (n - n.mean()) / n.std()
    vao = f(0, 0, 0.05, 0.08, 0.12, 0.16, 0.20, 0.24) * (0.35 + 1.3 * R([casa, 0 * a], [partes, 0], 625 + sem)) * 2
    fim = np.clip((u - 0.45) / np.maximum(1 - vao - 0.45, 0.05), 0, 1.2)
    come = f(-9, -9, -9, -2.5, -1.9, -1.2, -0.4, 0.5) + (rit - 0.5) * f(0, 0, 0, 0.4, 1.1, 1.7, 2.0, 1.8)
    come = come + f(0, 0, 1.0, 1.9, 2.4, 2.5, 2.2, 1.8) * fim ** 1.8 + f(0, 0, 1.0, 1.8, 2.5, 2.7, 2.3, 1.8) * np.clip(1 - q * 2.2, 0, 1)
    m = (d >= -0.6) & (d < larg) & (n > come) & (u < 1 - vao)
    if a0 is not None:
        m &= ((an - a0) % 360) <= (a1 - a0)
    m |= ~m & (vizinhos4(m) == 4)
    b = f(5, 5, 5, 5, 4.2, 3.4, 2.8, 2.1)
    v = np.where(q < 0.24, b - 1.6, np.where(q < 0.70, b, b - 0.9)) - 0.8 * np.clip((Y - c[1]) / S_ - 0.15, 0, 1) - 0.8 * u ** 3 - np.where(n - come < 0.45, 0.8, 0) - (rit - 0.5) * f(0, 0, 0, 0, 0.6, 0.9, 1, 0.8)
    A = junta(np.where(m, np.clip(np.round(v), 1, 5), -1).astype(int), 1, 3)
    # o farelo: nasce na beira de fora e nas pontas, sai no rumo da onda, encolhe e apaga perto dela
    for j in range(210):
        z = [sorte(j, e, 634 + sem) for e in range(7)]
        nasce, vive = 2.6 + 3.6 * z[0], 1.5 + 1.7 * z[1]
        v_ = (t - nasce) / vive
        gr = z[2] * 360
        if not 0 <= v_ < 1 or (a0 is not None and ((gr - a0) % 360) > (a1 - a0)):
            continue
        uu = float(np.abs((z[2] * partes + 0.55 * R([np.array([z[2] * 9.0]), np.array([0.0])], [9, 0], 623 + sem)[0] + 0.5) % 1 - 0.5) * 2)
        if uu < 0.5 and z[3] > 0.55:
            continue
        s0 = pose(nasce, *raio)
        r_ = s0 - 1.2 + (S_ - s0) * 0.8 + (1.6 + 3.6 * z[4]) * (1 - (1 - v_) ** 1.6)
        g_ = math.radians(gr)
        w, h = 2 if v_ < 0.65 and z[6] < 0.85 else 1, 2 if v_ < 0.35 and z[6] < 0.45 else 1
        if abs(math.sin(g_)) > 0.72:
            w, h = h, w
        bloco(A, round(c[0] + r_ * math.cos(g_) - 0.5), round(c[1] + r_ * math.sin(g_) * achata - 0.5), w, h, max(1, int(round(f(5, 5, 5, 4.6, 4, 3.4, 2.8, 2.2) - 1.9 * v_))), False)
    return pinta_em(T, por_cima(T, A))


# ---------------------------------------------------------------- toca uma vez: lâmina, cristal, nuvem
def lamina(T, c=(72, 60), r=34, a0=-170, a1=-10, grosso=11, de=0.0, ate=1.0, gasto=0.0, frio=0.0, achata=0.8, sem=0):
    """Um golpe em lua: o gume de fora é um fio claro e exato, o corpo é em listras e o lado de dentro se rasga. O desenho não anda: suba 'ate'
    de 0 a 1 em 3 quadros para a lâmina o descobrir, e depois 'de' (a cauda) para ele sumir no mesmo sentido, abrindo em riscos; 'gasto'
    (0 a 1) abre os riscos."""
    rho, an = polar(c[0], c[1], achata)
    u = ((an - a0) % 360) / (a1 - a0)
    e = grosso * np.sin(math.pi * u.clip(0, 1) ** 1.35) ** 0.75            # mais cheia perto do fim do golpe
    d = r - rho
    s = u * (a1 - a0) * r * math.pi / 180
    m1, m2 = fio(s, d, 20, 1.6, 60, 0, 81 + sem), fio(s, d, 14, 1.8, 60, 0, 85 + sem)
    cauda = np.clip((u - de) / 0.30, 0, 1)                                 # perto da cauda sobram só riscos
    m = (u <= min(1, ate)) & (u >= de) & (d >= -0.3) & (d < e * (0.95 + 0.32 * m2)) & (m1 > np.interp(cauda, [0, 1], [0.35, -9]) * (de > 0) - 9 * (de <= 0)) & (m1 > -1.35 + 1.3 * gasto - (d < 1.4) * 0.5)
    q = d / np.maximum(e, 0.5) + 0.22 * m1
    v = np.where(d < max(1.2, 0.20 * grosso), 5, np.where(q < 0.36, 4, np.where(q < 0.66, 3, np.where(q < 0.92, 2, 1)))) - frio - 0.9 * (1 - cauda) * (de > 0)
    return pinta_em(T, por_cima(T, junta(np.where(m, np.clip(np.round(v), 1, 5), -1).astype(int), 4, 3)))


def cristal(T, x, y, ang=-90, comp=34, meia=6, tom=0, ombro=0.76):
    """Um prisma de lados retos, com três faces chapadas e a ponta cortada em facetas. (x, y) é o pé; ang para onde cresce; tom -1 escurece."""
    a = math.radians(ang)
    al, tr = (X - x) * math.cos(a) + (Y - y) * math.sin(a), -(X - x) * math.sin(a) + (Y - y) * math.cos(a)
    if math.cos(a) < -0.1:
        tr = -tr
    u = al / max(comp, 1)
    larg = meia * np.where(u < ombro, 0.84 + 0.16 * u / ombro, np.clip((1 - u) / (1 - ombro), 0, 1))
    m = (u >= 0) & (u <= 1) & (np.abs(tr) <= larg + 0.2)
    v_ = tr / max(meia, 1)
    fac = np.where(v_ < -0.34, 4, np.where(v_ < 0.30, 3, 2)) - (u < 0.16)
    ponta = u > ombro - 0.10 * np.abs(v_) * 1.5
    fac = np.where(ponta, np.where(v_ < 0.02, 5, 3), fac)
    quina = (np.abs(tr + 0.34 * meia) < 0.55) & ~ponta & (u > 0.15) & (meia >= 3)
    veio = (np.abs((al - 1.3 * tr) % 11 - 5) < 0.8) & (v_ > -0.34) & (v_ < 0.30) & ~ponta & (meia >= 4)
    fac = np.where(quina, 5, np.where(veio, 4, fac))
    T[m] = np.clip(fac + tom, 1, 5).astype(int)[m]
    return T


def racha(T, v, n=26, c=None, voa=11.0, cai=4.2, chao=80, sobe=6.0, sem=0):
    """Um desenho inteiro que se parte em n cacos da própria figura. v: quadros desde que rachou (0 ou menos devolve o desenho). Cada caco anda
    em pixels inteiros, sem girar nem esticar, cai com peso, para no chão e encolhe. Para gelo, pedra, vidro, metal."""
    if v <= 0:
        return T
    yy, xx = np.nonzero(T >= 0)
    if not len(yy):
        return T
    cx, cy = c or (xx.mean(), yy.max())
    k = np.argsort(S(np.arange(len(yy)), 800 + sem))
    sem_y, sem_x = [], []                                                  # sementes espalhadas: cada uma longe das outras
    afasta = 0.72 * math.sqrt(len(yy) / n)
    for i in k:
        if all(math.hypot(yy[i] - a, xx[i] - b) > afasta for a, b in zip(sem_y, sem_x)):
            sem_y.append(yy[i])
            sem_x.append(xx[i])
        if len(sem_y) == n:
            break
    P, Q = np.array(sem_y, float), np.array(sem_x, float)
    dd = np.abs(yy[:, None] - P) + np.abs(xx[:, None] - Q)                 # distância em losango: quinas retas, cacos pontudos
    dono, dist = dd.argmin(1), dd.min(1)
    O = tela()
    for j in range(len(P)):
        z = [sorte(j, e, 810 + sem) for e in range(4)]
        dx, dy = Q[j] - cx, P[j] - cy
        l = math.hypot(dx, dy) + 1e-6
        ms = dono == j
        vel = voa * (0.55 + 0.6 * z[0])
        ox = dx / l * vel * v ** 0.8
        oy = dy / l * vel * v ** 0.8 * 0.6 - sobe * (0.4 + 0.6 * z[1]) * v * 0.55 + cai * 0.5 * v * v
        ox, oy = int(round(ox)), int(round(oy))
        pe = yy[ms].max()
        no_chao = pe + oy >= chao
        oy = min(oy, chao - pe)
        fica = dist[ms] <= dist[ms].max() * max(0.0, 1.05 - 0.26 * v - 0.12 * no_chao - 0.14 * z[2])
        a, b = yy[ms][fica] + oy, xx[ms][fica] + ox
        ok = (a >= 0) & (a < H) & (b >= 0) & (b < W)
        O[a[ok], b[ok]] = np.maximum(1, T[yy[ms][fica], xx[ms][fica]] - (v > 2.2))[ok]
    return junta(O, 1, 2)


def nuvem(T, x, y, r, tom=3, some=0.0, fora=0.0, sem=0):
    """Um gomo de nuvem: topo claro e barriga escura. some de 0 a 1 rói por baixo, do lado de 'fora' (-1 ou 1), até sobrar uma casca."""
    if r < 0.7:
        return T
    x0, y0 = X - round(2 * x) / 2, Y - round(2 * y) / 2
    rho, an = np.hypot(x0, y0) / r, np.arctan2(y0, x0)
    den = rho <= 0.90 + 0.10 * np.abs(np.sin(an * (2 + sem % 2) + sem))
    n = R([x0 / max(1.6, 0.42 * r) + 20, y0 / max(1.6, 0.42 * r) + 20], [0, 0], sem) - 0.5
    l = -0.10 * x0 / r - 0.96 * y0 / r + 0.6 * n
    v = np.where(l > 0.46, tom + 1, np.where(l > -0.10, tom, np.where(l > -0.56, tom - 1, tom - 2)))
    if some > 0:
        g = 0.2 + 2.2 * sorte(sem, 77)
        bx, by, br = -math.copysign(math.cos(g), fora or 1) * r * (1.15 - 0.75 * some), math.sin(g) * r * (1.15 - 0.75 * some), 1.32 * some * r
        den &= np.hypot(x0 - bx, y0 - by) + 1.1 * (R([x0 / 1.8 + 40, y0 / 1.8 + 40], [0, 0], sem + 3) - 0.5) > br
        v = np.where(np.hypot(x0 - bx, y0 - by) < br + 1.3, np.minimum(v, tom - 1), v) - (some > 0.54)
    T[den] = np.clip(v, 1, 5).astype(int)[den]
    return T


def rolo(T, t, cx=72, chao=66, vai=36, alto=20, lado=1, n=11, tom=3, sem=0):
    """Uma nuvem de poeira que sai do ponto do pouso, rola para um lado, sobe um pouco e se desfaz. O pé é feito de gomos também: sem recorte
    reto no chão. Toca uma vez, de t 0 a 7."""
    freia = 1 - (1 - min(1, (t + 0.55) / 7)) ** 2.6
    some = pose(t, 0, 0, 0, 0.10, 0.28, 0.42, 0.55, 0.68)
    inch = pose(t, 0.55, 0.9, 1, 1.04, 1.05, 0.95, 0.76, 0.5)
    g = []
    for j in range(n):
        z = [sorte(j, e, 820 + sem) for e in range(4)]
        pe = j >= n - 3
        x = (j % 4 + 0.5 + 0.6 * z[0]) / 4.4 if not pe else (0.42, 0.68, 0.94)[n - 1 - j]
        h = 0.0 if pe else 0.86 * (1 - abs(x - 0.55) * 1.5) * (0.35 + 0.65 * ((j // 4) / max(1, (n - 4) // 4)))
        r = (0.17 + 0.10 * z[1]) * alto * 1.35 if not pe else (0.23, 0.27, 0.30)[n - 1 - j] * alto
        g.append((pe, h, x, r, z))
    for pe, h, x, r, z in sorted(g, key=lambda q: (q[0], -q[1])):
        nuvem(T, cx + lado * (3 + vai * x * freia), chao - r * inch * 0.7 - alto * h * (0.55 + 0.45 * freia) - 1.2 * t * h, r * inch, tom - pe, some, lado, int(z[3] * 97) + sem)
    return T


# ---------------------------------------------------------------- sumir: serve a qualquer desenho
def esfarela(T, v, rumo=None, c=None, anda=1.2, sem=0):
    """Um desenho que se dissipa: a beira se come em pedacinhos, que saem no rumo dado (graus) ou para fora de c, encolhem e escurecem até
    sumir. v de 0 (inteiro) a 1 (nada). É o fim de quase tudo que toca uma vez."""
    if v <= 0:
        return T
    o = T >= 0
    if not o.any():
        return T
    cx, cy = c or (X[o].mean(), Y[o].mean())
    fundo, m = np.zeros((H, W)), o.copy()                                  # quantos pixels para dentro da beira
    while m.any():
        m = m & (vizinhos4(m) == 4)
        fundo += m
    fundo = fundo / max(1.0, fundo.max())
    n = 0.62 * R([X / 2.7 + 9, Y / 2.7 + 9], [0, 0], 830 + sem) + 0.38 * R([X / 6.5 + 5, Y / 6.5 + 5], [0, 0], 831 + sem)
    n = (n - n[o].min()) / max(1e-6, np.ptp(n[o]))
    dura = 0.55 * n + 0.45 * fundo                                         # a hora de cada pixel: a beira primeiro
    dura = (np.argsort(np.argsort(np.where(o, dura, 9).ravel())).reshape(H, W) + 1) / o.sum()
    O = np.where(o & (dura > v), T, -1)
    O[(O > 1) & (dura < v + 0.16)] -= 1
    for y, x in zip(*np.nonzero(o & (dura <= v) & (dura > v - 0.30))):     # o que acabou de cair ainda voa um pouco
        if S(x, y, 832 + sem) > 0.24:
            continue
        idade = (v - dura[y, x]) / 0.30
        g = math.radians(rumo) if rumo is not None else math.atan2(y - cy, x - cx)
        g += 0.7 * (sorte(x, y, 833) - 0.5)
        l = anda * (2 + 7 * idade)
        bloco(O, x + l * math.cos(g), y + l * math.sin(g), 2 if idade < 0.45 else 1, 1, max(1, int(T[y, x] - 1 - 2 * idade)), False)
    return junta(O, 3, 1)
