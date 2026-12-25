"""O GIF e a fila dos manequins de uma animação, para o usuário aprovar o movimento antes de gastar uma geração no Gemini.

O mesmo arquivo em todas as skills nb3 que animam com manequim.
"""

import os

import numpy as np
from PIL import Image

FUNDO = (72, 70, 82)
VAO = 4


def _limpa(rgb):
    """O magenta da carta vira o fundo da prévia."""
    a = rgb[..., :3].astype(int)
    out = a.copy()
    out[(a[..., 0] > 240) & (a[..., 1] < 20) & (a[..., 2] > 240)] = FUNDO
    if rgb.shape[2] == 4:
        out[rgb[..., 3] == 0] = FUNDO
    return out.astype(np.uint8)


def grava(fileiras, pasta, nome, ms, repete=True, lado=1000):
    """fileiras: uma lista de quadros (altura x largura x 3 ou 4, 1 pixel por bloco) por direção. Grava <nome>.gif, com as direções lado a lado, e
    <nome>.png, com todos os quadros em fila. Devolve os dois caminhos."""
    os.makedirs(pasta, exist_ok=True)
    fs = [[_limpa(q) for q in fila] for fila in fileiras]
    n = max(len(f) for f in fs)
    alto, largo = max(q.shape[0] for f in fs for q in f), max(q.shape[1] for f in fs for q in f)

    def tela(cols, rows):
        t = np.zeros((rows * (alto + VAO) + VAO, cols * (largo + VAO) + VAO, 3), np.uint8)
        t[:] = FUNDO
        return t

    def poe(t, q, r, k):
        y, x = VAO + r * (alto + VAO), VAO + k * (largo + VAO)
        t[y:y + q.shape[0], x:x + q.shape[1]] = q

    fila = tela(n, len(fs))
    for r, f in enumerate(fs):
        for k, q in enumerate(f):
            poe(fila, q, r, k)
    png = os.path.join(pasta, f"{nome}.png")
    s = max(1, 1800 // fila.shape[1])
    Image.fromarray(fila).resize((fila.shape[1] * s, fila.shape[0] * s), Image.NEAREST).save(png)
    shots = []
    for k in range(n):
        t = tela(len(fs), 1)
        for r, f in enumerate(fs):
            poe(t, f[min(k, len(f) - 1)], 0, r)
        shots.append(t)
    s = max(2, min(8, lado // max(shots[0].shape[:2])))
    pal = Image.fromarray(np.concatenate(shots)).quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    qs = [Image.fromarray(t).resize((t.shape[1] * s, t.shape[0] * s), Image.NEAREST).quantize(palette=pal, dither=Image.Dither.NONE) for t in shots]
    tempos = [ms] * n
    if not repete:
        tempos[-1] = max(ms, 900)
    gif = os.path.join(pasta, f"{nome}.gif")
    qs[0].save(gif, save_all=True, append_images=qs[1:], duration=tempos, loop=0, disposal=1)
    return gif, png
