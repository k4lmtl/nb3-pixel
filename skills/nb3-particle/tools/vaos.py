"""Fecha os vãos vazios que o site deixou entre o núcleo e o que gira em volta dele, com fios nas cores da própria pintura."""

import math

import numpy as np

import anima as N
import cores as C
import pintura as Z

TAU = 2 * math.pi


def buracos(q, c, r):
    """Os pedaços de fundo presos dentro do desenho, perto do núcleo (c, r): uma máscara para cada um."""
    lab, tam = Z.G.components(q[..., 3] == 0)
    borda = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    y, x = np.mgrid[:q.shape[0], :q.shape[1]] + 0.5
    rr = np.hypot(x - c[0], y - c[1])
    return [lab == i for i in range(1, len(tam)) if i not in borda and tam[i] >= 8 and r * 0.9 < rr[lab == i].mean() < 1.8 * r]


def _ruido(u, n, s):
    g = np.random.default_rng(s).random(n)
    u = (u % 1) * n
    i = np.floor(u).astype(int)
    f = u - i
    f = f * f * (3 - 2 * f)
    return g[i % n] * (1 - f) + g[(i + 1) % n] * f


def _por_angulo(t, v, fn, n=180):
    """v resumido por fn em n fatias de ângulo; as fatias vazias saem das vizinhas. Devolve a função do ângulo."""
    k = np.floor((t % TAU) / TAU * n).astype(int) % n
    cheio = np.unique(k)
    val = np.array([fn(v[k == i]) for i in cheio])
    centro = (cheio + 0.5) / n * TAU
    return lambda a: np.interp(a, centro, val, period=TAU)


def fecha(q, mascaras, c, semente=5):
    """A pintura com cada máscara cheia de fios de 1 px que acompanham o círculo: mais claros para fora, escuros junto do aro. A cor
    é a que a pintura tem no mesmo ângulo. Onde ela muda (do dourado ao rosa), cada fio muda num ponto diferente e passa pelas
    cores do meio, para não aparecer um corte."""
    T = N.Tinta(q)
    h, w = q.shape[:2]
    y, x = np.mgrid[:h, :w] + 0.5
    rr, th = np.hypot(x - c[0], y - c[1]), np.arctan2(y - c[1], x - c[0])
    out = q.copy()
    todos = np.any(mascaras, 0)
    L = T.lab[..., 0]
    for m_i, m in enumerate(mascaras):
        d, t = rr[m], th[m]
        dentro, fora = _por_angulo(t, d, np.min)(t) - 0.5, _por_angulo(t, d, np.max)(t) + 0.5
        prof, esp = np.maximum(d - dentro, 0), np.maximum(fora - dentro, 1)
        k, f, u = np.floor(d - d.min()).astype(int), np.clip(prof / esp, 0, 1), t / TAU
        z, desvio = np.zeros(len(d)), np.zeros(len(d))
        for i in np.unique(k):
            e, s = k == i, semente + 86 * m_i + 7 * int(i)
            z[e] = 0.6 * _ruido(u[e], 7, s) + 0.4 * _ruido(u[e], 19, s + 3)
            desvio[e] = np.random.default_rng(s + 5).uniform(-1, 1)          # onde este fio troca de cor
        luz = 0.36 + 0.20 * f ** 1.3 + np.where(k % 2 == 1, 0.30 * np.clip(z - 0.22, 0, 1) * (0.8 + 0.5 * f) + 0.03, -0.05 + 0.10 * z)
        # o rumo da cor em cada ângulo, tirado do que está pintado logo por fora do vão
        perto = T.op & ~todos & (rr > d.min()) & (rr < d.max() + 14) & (L > 0.3) & (L < 0.85)
        ab, tp = T.lab[perto][:, 1:], th[perto]
        ab = ab / np.maximum(np.hypot(ab[:, 0], ab[:, 1]), 1e-6)[:, None]
        g = np.linspace(-math.pi, math.pi, 181)[:-1]
        dist = (tp[None] - g[:, None] + math.pi) % TAU - math.pi
        p = np.exp(-0.5 * (dist / LARGO) ** 2)
        v = p @ ab / np.maximum(p.sum(1), 1e-6)[:, None]
        puro = np.hypot(v[:, 0], v[:, 1])                                   # baixo onde duas cores se encontram
        a = t + 1.5 * LARGO * desvio
        rumo = np.stack([np.interp(a, g, v[:, i], period=TAU) for i in (0, 1)], 1)
        meio = np.clip(1 - np.interp(a, g, puro, period=TAU), 0, 0.5)
        luz = luz + 0.16 * meio                                            # o coral e o laranja só existem mais claros
        rumo = rumo / np.maximum(np.hypot(rumo[:, 0], rumo[:, 1]), 1e-6)[:, None]
        alvo = np.concatenate([luz[:, None], rumo * (0.055 + 0.16 * luz)[:, None]], 1)
        ys, xs = np.nonzero(m)
        cor = T.acha_ali(alvo, T.daqui(ys, xs, 26), 0.0009, 1.9)
        out[ys, xs, :3] = np.round(C.de_lab(cor)).clip(0, 255)
        out[ys, xs, 3] = 255
    return out


LARGO = 0.20                                                              # em radianos: a largura da passagem de uma cor à outra
