"""Leitura da grade de pixels do desenho numa imagem: o tamanho do pixel e onde a grade começa.

As funções de amostragem e de fundo vêm de tools/nb3/extract_nb3_strip.py da skill nb3-humanoid, que vem da
nb3-pixel-character-craft (licença MIT; o aviso completo está em LICENSE-nb3, que acompanha esta cópia).
Aqui elas recebem a grade da folha planejada, em vez da grade fixa de um formato de personagem.
"""

import math

import numpy as np
from PIL import Image


def components(mask):
    """Rótulos de componentes ligados (vizinhança de 4) de uma máscara pequena; devolve (rótulos, tamanhos)."""
    lab = np.zeros(mask.shape, int)
    sizes = [0]
    h, w = mask.shape
    n = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        lab[y0, x0] = n
        st, cnt = [(y0, x0)], 0
        while st:
            y, x = st.pop()
            cnt += 1
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = n
                    st.append((ny, nx))
        sizes.append(cnt)
    return lab, sizes


def pixel_rhythm(a, lo, hi):
    """O ritmo das bordas nas colunas e nas linhas: (tamanho do pixel do desenho em px da imagem, se o ritmo é claro).
    Bordas a cada p px também batem em p/2 e p/3, nunca em 2p: vale o maior período com um pico de verdade."""
    a = a.astype(float)
    freq = np.linspace(1.0 / (hi * 1.08), 1.0 / (lo * 0.92), 900)
    power = np.zeros(len(freq))
    for axis in (1, 0):
        prof = np.minimum(np.abs(np.diff(a, axis=axis)).sum(2), 200).sum(1 - axis)
        prof = prof - prof.mean()
        wave = np.exp(-2j * np.pi * freq[:, None] * np.arange(len(prof))[None])
        power += 0.5 * np.abs(wave @ prof) / math.sqrt(max(1e-9, float((prof ** 2).sum()) * len(prof)))
    peak = (power >= np.roll(power, 1)) & (power >= np.roll(power, -1))
    peak &= (freq >= 1.0 / hi) & (freq <= 1.0 / lo)
    if not peak.any():
        return 0.0, False
    top = power[peak].max()
    clear = top >= max(0.2, 2.6 / math.sqrt(min(a.shape[:2])))
    return float(1.0 / freq[np.nonzero(peak & (power >= 0.75 * top))[0][0]]), bool(clear)


def native_phase(a, per):
    """Onde começa a grade do desenho: (x, y) da primeira emenda, em px da imagem, de -per/2 a per/2."""
    a = a.astype(float)
    out = []
    for axis in (1, 0):
        prof = np.minimum(np.abs(np.diff(a, axis=axis)).sum(2), 200).sum(1 - axis)
        n = np.arange(len(prof)) + 1.0                  # a borda entre i e i+1 fica na posição i+1
        z = ((prof - prof.mean()) * np.exp(2j * np.pi * n / per)).sum()
        ph = float(np.angle(z)) / (2 * np.pi) * per
        out.append(ph)
    return tuple(out)


