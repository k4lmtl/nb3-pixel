"""Ler e gravar folhas: qualquer .meta.json das skills nb3 vira a mesma grade (quadro, colunas, linhas, ms)."""

import json
import os

import numpy as np
from PIL import Image


class Grade:
    def __init__(self, w, h, colunas, linhas, ms=120, repete=True, nomes=None):
        self.w, self.h, self.colunas, self.linhas = int(w), int(h), int(colunas), int(linhas)
        self.ms, self.repete = int(round(ms)), bool(repete)
        self.nomes = list(nomes) if nomes else [str(i + 1) for i in range(self.linhas)]

    def caixas(self):
        for r in range(self.linhas):
            for c in range(self.colunas):
                yield r, c, slice(r * self.h, (r + 1) * self.h), slice(c * self.w, (c + 1) * self.w)


def abre(caminho):
    """A imagem em RGBA, com o alfa em 0 ou 255. Fundo magenta de carta não entra aqui: a folha já vem recortada."""
    im = np.array(Image.open(caminho).convert("RGBA"))
    im[..., 3] = np.where(im[..., 3] > 127, 255, 0)
    im[im[..., 3] == 0] = 0
    return im


def acha_meta(folha):
    base = os.path.splitext(folha)[0]
    for c in (base + ".meta.json", base + ".json"):
        if os.path.isfile(c):
            return c
    return None


def le_grade(folha, im, meta=None, quadro=None):
    """meta: caminho do JSON (acha sozinho ao lado da folha). quadro: (w, h) à mão. Sem nada, a imagem é um quadro só."""
    H, W = im.shape[:2]
    if quadro:
        w, h = quadro
        g = Grade(w, h, W // w, H // h)
    else:
        meta = meta or acha_meta(folha)
        if not meta:
            return Grade(W, H, 1, 1), None
        d = json.load(open(meta, encoding="utf-8"))
        if "cellSize" in d:                                   # nb3-humanoid
            w, h = d["cellSize"]
            ms = d.get("frameDurationMs", 120)
            g = Grade(w, h, d.get("cols", W // w), H // h, ms, d.get("loop", True), d.get("rows"))
        elif "frameWidth" in d:                               # nb3-objects-beta, nb3-non-humanoid, nb3-complement
            w, h = d["frameWidth"], d["frameHeight"]
            nomes = d.get("rows") if isinstance(d.get("rows"), list) else None
            g = Grade(w, h, d.get("framesPerRow") or d.get("frames") or W // w, H // h, d.get("frameDurationMs", 120), d.get("loop", True), nomes)
        elif "quadro" in d:                                   # nb3-particle
            w, h = d["quadro"]
            g = Grade(w, h, d.get("colunas", W // w), d.get("linhas", H // h), d.get("ms", 100), d.get("repete", True))
        else:
            raise SystemExit(f"não reconheci a grade em {meta}: passe --frame LARGURAxALTURA")
    if g.w * g.colunas != W or g.h * g.linhas != H:
        raise SystemExit(f"a folha tem {W}x{H} e a grade {g.colunas}x{g.linhas} de {g.w}x{g.h} não fecha: confira o meta ou passe --frame LARGURAxALTURA")
    if len(g.nomes) != g.linhas:
        g.nomes = [str(i + 1) for i in range(g.linhas)]
    return g, meta


def grava(im, caminho):
    os.makedirs(os.path.dirname(os.path.abspath(caminho)), exist_ok=True)
    Image.fromarray(im).save(caminho)
    return caminho
