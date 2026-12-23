"""O acabamento do desenho em fios (fios.py): a luz é acertada forma por forma, antes de virar cor. A silhueta não muda.

- raio: branco só no miolo, e daí para fora um tom por vez até a cor fria da beira;
- cristal: a quina acesa, a ponta um tom abaixo dela e o lado escuro em dois tons;
- símbolo (a cruz): a beira de sombra fica um tom abaixo do corpo, não dois;
- riscos de luz que sobem: o miolo de baixo acende;
- lâmina: um fio branco na beira de fora, de ponta a ponta;
- estrela: o claro se junta perto do centro; explosão: a beira de cada ramo cai um tom."""

import numpy as np

import manequim as M


def _viz(b):
    p = np.pad(b, 1)
    return p[:-2, 1:-1].astype(int) + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]


def _formas(m, T, k):
    """Por pixel: a forma que está por cima (índice em fs, -1 fora) e o (u, v) dela."""
    h, w = T.shape
    Y, X = np.mgrid[:h, :w] + 0.5
    X, Y = (X - w / 2) / k, (Y - h / 2) / k
    fs = M.formas_de(m, m["cheio"])
    dono, U, V, certo = np.full((h, w), -1), np.zeros((h, w)), np.zeros((h, w)), np.zeros((h, w), bool)
    for n, (i, ch, o, _) in enumerate(fs):
        den, ext, u, v = o.uv(X, Y)
        cc = M.corta(m, i, ch[0], Y)
        a = (den | (ext & ~certo)) & cc
        dono[a], U[a], V[a] = n, u[a], v[a]
        certo |= den & cc
    return fs, dono, U, V


def retoca(m, T):
    """Os tons da guia com a luz acertada. A silhueta não muda."""
    k = T.shape[1] / M.GRADE[0]
    cf = m.get("fios") or {}
    if m.get("quadro_a_quadro") or cf.get("tipo") == "orbita":
        return T
    T0, T = T, T.copy()
    cheio = T0 >= 0
    beira = cheio & (_viz(cheio) < 4)
    if cf.get("tipo") == "estouro":                                        # explosão: a beira de cada ramo esfria um tom
        a = beira & (T0 >= 2) & (T0 <= 3)
        T[a] = T0[a] - 1
        return T
    fs, dono, U, V = _formas(m, T0, k)
    dentro, c = np.zeros(T.shape, int), cheio                              # a quantos pixels da beira
    while c.any():
        dentro, c = dentro + c, c & (_viz(c) == 4)
    maior = dentro.copy()                                                  # e a grossura ali: o maior valor por perto
    for _ in range(3):
        q = np.pad(maior, 1)
        maior = np.max([q[1:-1, 1:-1], q[:-2, 1:-1], q[2:, 1:-1], q[1:-1, :-2], q[1:-1, 2:]], 0) * cheio
    muito = (T0 == 4).sum() > 0.3 * cheio.sum()                            # claro demais: a luz se espalhou
    for n, (i, ch, o, tom) in enumerate(fs):
        p = (dono == n) & cheio
        if not p.any():
            continue
        f = {**cf, **(m["partes"][i]["formas"][ch[0]].get("fios") or {})}
        if isinstance(o, M.Raio):
            a = p & (T0 >= 2) & (dentro <= 6)
            T[a] = np.where(maior >= 3, np.minimum(5, dentro + 1 + (dentro > 1) * (maior < 5)), np.minimum(4, dentro + 1 + (dentro > 1)))[a]
        elif isinstance(o, M.Gota) and f.get("facetas"):
            T[p & (T0 == 5)] = 4
            esq = p & (T0 >= min(5, tom + 1))
            quina = p & ~esq & (T0 >= tom) & (T0 > 1) & np.pad(esq, 1)[1:-1, :-2]      # onde a face clara encontra a do meio
            T[esq & (U < 0.42) & (T0 == 4)] = 3
            T[quina] = 5
            claro = p & (T0 >= 2)
            for _ in range(2):                                             # o lado escuro ganha um tom junto da face do meio
                claro = claro | (p & (T0 == 1) & np.pad(claro, 1)[1:-1, :-2])
            T[claro & (T0 == 1)] = 2
        elif isinstance(o, M.Poligono) and f.get("facetas"):
            T[p & (T0 == max(1, tom - 2))] = tom - 1
        elif isinstance(o, M.Arco) and o.d:
            fio = p & (T0 == 4) & (V > 1.0 - 1.2 / np.maximum(o._t(U) * k, 1.2)) & (U < 0.72)
            T[fio] = 5
        elif isinstance(o, M.Estrela) and muito:
            T[p & (T0 == 4) & (V > 0.45)] = 3
        if isinstance(o, M.Gota) and not f.get("facetas") and o.p != "chama" and m["repete"] and not m.get("desfaz"):
            T[p & (U < 0.5) & ~beira & (T0 == 3)] = 4                      # riscos de luz
    return T
