"""Os bonecos cinza das criaturas, desenhados por código, e as poses deles em palavras.

A nb3-humanoid tem bonecos de gente prontos; para bichos e assombrações não há. Aqui cada corpo (quadrúpede,
voador, muitas patas, flutuante) é um boneco de formas simples (elipses, círculos e traços grossos), desenhado
direto na grade da carta, em três vistas: de frente (S), de lado olhando para a direita (E, R) e de costas (N).
Cada quadro de cada ciclo é um conjunto de números (pernas, asas, corpo) e uma frase em inglês que o prompt usa.

O boneco não precisa ser bonito: ele dá ao site a pose, o lugar e o tamanho da criatura em cada quadro.
"""

import re

import numpy as np
from PIL import Image, ImageDraw

# camadas do boneco: o que fica atrás (mais escuro), o corpo, o que fica na frente (mais claro), detalhe e contorno
EMPTY, FAR, BODY, NEAR, MARK, LINE = 0, 1, 2, 3, 4, 5
COLORS = {FAR: (100, 104, 112), BODY: (124, 128, 136), NEAR: (150, 154, 162), MARK: (70, 72, 80), LINE: (52, 54, 62)}
# os tons dos bonecos da nb3-humanoid, que os bonecos gerados no Gemini usam: claro na frente (corpo e partes do lado de
# perto), escuro atrás (partes do lado de longe), cinza médio na cabeça, contorno quase preto separando cada parte
HUMANO = {LINE: (18, 18, 22), FAR: (94, 98, 107), BODY: (156, 160, 166), NEAR: (216, 220, 227), MARK: (18, 18, 22)}

BODIES = {
    "quadrupede": {"nome": "quadrúpede (rato, gato, cão, lobo)", "apoio": "chao",
                   "tamanhos": {"pequeno": (32, 24), "medio": (48, 32), "grande": (64, 48)}},
    "voador": {"nome": "voador (morcego, corvo, mariposa)", "apoio": "ar",
               "tamanhos": {"pequeno": (32, 32), "medio": (48, 40), "grande": (64, 56)}},
    "patas": {"nome": "muitas patas (aranha, inseto, caranguejo)", "apoio": "chao",
              "tamanhos": {"pequeno": (32, 24), "medio": (48, 32), "grande": (64, 48)}},
    "flutuante": {"nome": "flutuante sem pernas (fantasma, slime, olho)", "apoio": "ar",
                  "tamanhos": {"pequeno": (32, 32), "medio": (48, 56), "grande": (64, 64)}},
}

# ciclos: quadros, tempo por quadro e se repete (a morte para no último quadro)
CYCLES = {
    "idle": {"nome": "parado", "ms": 166, "loop": True},
    "move": {"nome": "mover", "ms": 111, "loop": True},
    "attack": {"nome": "atacar", "ms": 100, "loop": False},
    "hurt": {"nome": "dano", "ms": 100, "loop": False},
    "death": {"nome": "morte", "ms": 130, "loop": False},
}
CYCLE_ORDER = ("idle", "move", "run", "attack", "hurt", "death")   # o correr só existe nos corpos que têm (8 quadros)


def default_cycles(body, apoio):
    """Os ciclos que uma criatura gera quando a ficha não diz. Quem flutua no ar (fantasma, olho) não anda: desliza,
    e o jogo move o parado, que já balança; por isso fica sem o mover. No chão (slime), o mover é o pulinho e fica."""
    have = [c for c in CYCLE_ORDER if c in POSES.get(body, {})]
    if body == "flutuante" and apoio == "ar":
        return [c for c in have if c not in ("move", "run")]
    return have

# direção -> vista do boneco. A diagonal (SE, só na folha de poses) usa o boneco de lado estreitado (SQUASH_3Q):
# o boneco dá o lugar e o tamanho, e o prompt diz a vista 3/4.
VIEW_OF = {"S": "front", "E": "side", "N": "back", "R": "side", "SE": "side"}
SQUASH_3Q = 0.72


# ---------------------------------------------------------------- desenho
_FIT = (1.0, 0.0, 0.0, 0)   # escala, deslocamento x e y, margem: o ajuste do boneco à caixa (fit)


class Canvas:
    """Uma grade w x h de camadas, com escala e deslocamento em volta de um pivô (para encolher, esticar, afundar)."""

    def __init__(self, w, h, sx=1.0, sy=1.0, dx=0.0, dy=0.0, pivot=None):
        self.w, self.h = w, h
        gs, gx, gy, pad = _FIT
        self.gs, self.gx, self.gy, self.pad = gs, gx, gy, pad
        self.im = Image.new("L", (w + 2 * pad, h + 2 * pad), EMPTY)
        self.d = ImageDraw.Draw(self.im)
        self.sx, self.sy, self.dx, self.dy = sx * gs, sy * gs, dx, dy
        self.px, self.py = pivot if pivot else (w / 2, h - 1)

    def T(self, x, y):
        x = self.px + (x - self.px) * (self.sx / self.gs) + self.dx
        y = self.py + (y - self.py) * (self.sy / self.gs) + self.dy
        # o ajuste da caixa: escala em volta do pé do meio e deslocamento, para todo boneco caber com folga
        return ((x - self.w / 2) * self.gs + self.w / 2 + self.gx + self.pad,
                (y - (self.h - 1)) * self.gs + (self.h - 1) + self.gy + self.pad)

    def ell(self, cx, cy, rx, ry, v):
        x, y = self.T(cx, cy)
        rx, ry = max(0.6, rx * self.sx), max(0.6, ry * self.sy)
        self.d.ellipse([round(x - rx), round(y - ry), round(x + rx), round(y + ry)], fill=v)

    def poly(self, pts, v):
        self.d.polygon([tuple(round(c) for c in self.T(*p)) for p in pts], fill=v)

    def line(self, pts, width, v):
        q = [tuple(round(c) for c in self.T(*p)) for p in pts]
        wd = max(1, round(width * (self.sx + self.sy) / 2))
        self.d.line(q, fill=v, width=wd, joint="curve")
        r = wd / 2
        if wd >= 2:
            for x, y in q:   # pontas redondas, para a pata não terminar em bico
                self.d.ellipse([round(x - r + 0.5), round(y - r + 0.5), round(x + r - 0.5), round(y + r - 0.5)], fill=v)

    def dot(self, x, y, v, size=1):
        x, y = self.T(x, y)
        x, y = round(x), round(y)
        self.d.rectangle([x, y, x + size - 1, y + size - 1], fill=v)

    def array(self):
        return np.asarray(self.im).copy()


def outline(a):
    """Contorno de 1 bloco por fora do boneco."""
    fill = a > 0
    out = np.zeros_like(fill)
    out[1:] |= fill[:-1]
    out[:-1] |= fill[1:]
    out[:, 1:] |= fill[:, :-1]
    out[:, :-1] |= fill[:, 1:]
    a = a.copy()
    a[out & ~fill] = LINE
    return a


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- quadrúpede
def quadrupede(view, W, H, p):
    c = Canvas(W, H, p.get("sx", 1), p.get("sy", 1), p.get("dx", 0) * W, p.get("bob", 0) * H)
    G = H - 1.5                      # chão
    lie = p.get("lie", 0.0)
    lw = max(2, round(min(W, H) / 12))
    legs = p.get("legs", (0, 0, 0, 0))   # avanço de cada pata: perto-frente, longe-frente, perto-trás, longe-trás
    lift = p.get("lift", (0, 0, 0, 0))   # quanto cada pata sobe (fração da altura)
    crouch = p.get("crouch", 0.0)
    reach = p.get("reach", 0.0)          # cabeça para a frente (ataque)
    mouth = p.get("mouth", False)
    tail = p.get("tail", 0.0)
    if view == "side":
        L, bh, ll = 0.56 * W, 0.30 * H, 0.34 * H
        ll_now = ll * (1 - 0.35 * crouch)
        cx = 0.42 * W
        cy = lerp(G - ll_now - bh / 2, G - bh / 2, lie)
        hr = 0.16 * H
        hx = cx + L / 2 - hr * 0.3 + reach * 0.08 * W
        hy = lerp(cy - bh * 0.45 + crouch * 0.06 * H, G - hr, lie)
        # patas de trás (longe) primeiro
        for k, (bx, dirn) in enumerate(((cx + 0.30 * L, 1), (cx + 0.30 * L, 1), (cx - 0.30 * L, -1), (cx - 0.30 * L, -1))):
            near = k in (0, 2)
            off = 0 if near else 2
            hip = (bx + off, cy + bh * 0.2)
            foot_y = G - lift[k] * H
            foot_x = bx + off + legs[k] * ll * 0.55
            if lie:
                foot_x = lerp(foot_x, bx + off + ll * 0.9, lie)
                foot_y = lerp(foot_y, cy + bh * 0.1 - (2 if near else 0), lie)
            if not near:
                c.line([hip, (foot_x, foot_y)], lw, FAR)
        # rabo
        tx, ty = cx - L / 2, cy - bh * 0.15
        c.line([(tx + 1, ty), (tx - 0.10 * W, ty - (0.16 - tail) * H * (1 - lie))], max(1, lw - 1), FAR)
        c.ell(cx, cy, L / 2, bh / 2, BODY)
        c.ell(hx, hy, hr, hr * 0.9, BODY)
        c.poly([(hx, hy - hr * 0.2), (hx + hr * 1.6, hy + hr * 0.1), (hx + hr * 1.6, hy + hr * 0.6), (hx, hy + hr * 0.7)], BODY)
        c.poly([(hx - hr * 0.6, hy - hr * 0.5), (hx - hr * 0.2, hy - hr * 1.6), (hx + hr * 0.2, hy - hr * 0.6)], BODY)
        if mouth:
            c.line([(hx + hr * 0.3, hy + hr * 0.45), (hx + hr * 1.6, hy + hr * 0.75)], 1, EMPTY)
        c.dot(hx + hr * 0.3, hy - hr * 0.2, MARK)
        for k, (bx, dirn) in enumerate(((cx + 0.30 * L, 1), (cx + 0.30 * L, 1), (cx - 0.30 * L, -1), (cx - 0.30 * L, -1))):
            if k not in (0, 2):
                continue
            hip = (bx, cy + bh * 0.2)
            foot_y = G - lift[k] * H
            foot_x = bx + legs[k] * ll * 0.55
            if lie:
                foot_x = lerp(foot_x, bx + ll * 0.9, lie)
                foot_y = lerp(foot_y, cy + bh * 0.1 - 2, lie)
            c.line([hip, (foot_x, foot_y)], lw, NEAR)
    else:
        front = view == "front"
        rx, ry, ll = 0.20 * W, 0.22 * H, 0.34 * H
        cx = W / 2
        by = G - ll - 0.18 * H + crouch * 0.08 * H
        hr = 0.13 * min(W, 1.4 * H)
        if lie:
            rx, ry = lerp(rx, 0.36 * W, lie), lerp(ry, 0.15 * H, lie)
            by = lerp(by, G - ry, lie)
        if front:
            hx = lerp(cx, cx - rx * 0.9, lie)
            hy = lerp(by + ry * 0.55 + reach * 0.08 * H, G - hr * 0.8, lie)
            hr2 = hr * (1 + 0.15 * reach)
            # patas de trás e rabo atrás do corpo
            for s, k in ((-1, 2), (1, 3)):
                c.line([(cx + s * rx * 0.8, by), (lerp(cx + s * rx * 0.9, cx + 0.2 * W, lie), G - 0.10 * H - lift[k] * H)], lw, FAR)
            c.line([(cx + 1, by - ry * 0.8), (cx + 2 + tail * W, by - ry - 0.10 * H * (1 - lie))], max(1, lw - 1), FAR)
            c.ell(cx, by, rx, ry, BODY)
            for s, k in ((-1, 0), (1, 1)):
                top = (cx + s * hr2 * 0.75, hy)
                foot = (lerp(cx + s * hr2 * 0.8, cx + 0.25 * W + s, lie), lerp(G - lift[k] * H, G - 1, lie))
                c.line([top, foot], lw, NEAR)
            for s in (-1, 1):
                c.poly([(hx + s * hr2 * 0.2, hy - hr2 * 0.7), (hx + s * hr2 * 0.9, hy - hr2 * 1.5), (hx + s * hr2 * 0.9, hy - hr2 * 0.3)], NEAR)
            c.ell(hx, hy, hr2, hr2 * 0.95, NEAR)
            c.dot(hx - hr2 * 0.4, hy - hr2 * 0.15, MARK)
            c.dot(hx + hr2 * 0.4 - 1, hy - hr2 * 0.15, MARK)
            if mouth:
                c.ell(hx, hy + hr2 * 0.45, hr2 * 0.35, hr2 * 0.25, MARK)
        else:
            hx, hy = cx, lerp(by - ry * 0.85, G - hr * 0.5, lie)
            if lie:
                hx = lerp(cx, cx - rx * 0.9, lie)
            for s, k in ((-1, 0), (1, 1)):
                c.line([(cx + s * rx * 0.7, by), (cx + s * rx * 0.75, G - 0.12 * H - lift[k] * H)], lw, FAR)
            hr2 = hr * 0.8
            for s in (-1, 1):
                c.poly([(hx + s * hr2 * 0.2, hy - hr2 * 0.6), (hx + s * hr2 * 0.9, hy - hr2 * 1.4), (hx + s * hr2 * 0.9, hy - hr2 * 0.2)], FAR)
            c.ell(hx, hy, hr2, hr2 * 0.9, FAR)
            c.ell(cx, by, rx, ry, BODY)
            for s, k in ((-1, 2), (1, 3)):
                c.line([(cx + s * rx * 0.55, by + ry * 0.3), (lerp(cx + s * rx * 0.6, cx + 0.25 * W, lie), lerp(G - lift[k] * H, G - 1, lie))], lw, NEAR)
            c.line([(cx, by + ry * 0.7), (cx + tail * W * 1.5, lerp(G - 0.06 * H, by + ry, lie))], max(1, lw - 1), NEAR)
    return c.array()


# ---------------------------------------------------------------- muitas patas (aranha)
# joelho e pé de cada pata, de trás (0) para a frente (3), em frações da caixa
SIDE_KNEE = ((-0.26, -0.22), (-0.10, -0.29), (0.08, -0.29), (0.22, -0.22))
SIDE_FOOT = (-0.40, -0.18, 0.18, 0.38)
FRONT_KNEE = ((0.25, -0.27), (0.33, -0.16), (0.34, -0.03), (0.25, 0.09))
FRONT_FOOT = ((0.38, -0.13), (0.45, 0.02), (0.44, 0.15), (0.30, 0.27))


def patas(view, W, H, p):
    c = Canvas(W, H, p.get("sx", 1), p.get("sy", 1), p.get("dx", 0) * W, p.get("bob", 0) * H)
    G = H - 1.5
    lie = p.get("lie", 0.0)          # 0 de pé, 1 de costas com as patas encolhidas
    lw = max(1, round(min(W, H) / 20))
    lift = p.get("lift", (0,) * 8)   # 4 patas de cada lado (perto, depois longe), de trás para a frente
    raise_ = p.get("raise", 0.0)     # patas da frente erguidas (ataque)
    strike = p.get("strike", 0.0)    # patas da frente batendo para a frente e para baixo
    curl = lie
    if view == "side":
        cy = lerp(G - 0.30 * H, G - 0.16 * H, lie)
        tilt = raise_ * 0.06 * H
        hx, hy = 0.55 * W + strike * 0.05 * W, cy + 0.03 * H - tilt
        ax, ay = 0.28 * W, cy + tilt * 0.5

        def leg(i, near):
            ox, oy = (0, 0) if near else (0.03 * W, 0.03 * H)
            base = (hx - 0.04 * W + i * 0.03 * W + ox, hy + oy)
            kx, ky = SIDE_KNEE[i]
            knee = (hx + kx * W + ox, cy + ky * H + oy)
            foot = (hx + SIDE_FOOT[i] * W + ox, G - lift[i + (0 if near else 4)] * H)
            if i >= 2:
                knee = (lerp(knee[0], hx + 0.12 * W + ox, raise_), lerp(knee[1], cy - 0.44 * H, raise_))
                foot = (lerp(foot[0], hx + 0.30 * W + ox, raise_), lerp(foot[1], cy - 0.36 * H, raise_))
                if strike:
                    knee = (lerp(knee[0], hx + 0.22 * W + ox, strike), lerp(knee[1], cy - 0.22 * H, strike))
                    foot = (lerp(foot[0], hx + 0.38 * W + ox, strike), lerp(foot[1], G, strike))
            if curl:
                knee = (lerp(knee[0], hx + kx * W * 0.5 + ox, curl), lerp(knee[1], cy - 0.30 * H, curl))
                foot = (lerp(foot[0], hx + kx * W * 0.15 + ox, curl), lerp(foot[1], cy - 0.20 * H, curl))
            c.line([base, knee, foot], lw, NEAR if near else FAR)

        for i in range(4):
            leg(i, False)
        c.ell(ax, ay, 0.21 * W, 0.22 * H, BODY)
        c.ell(hx, hy, 0.11 * W, 0.12 * H, BODY)
        c.dot(hx + 0.06 * W, hy - 0.03 * H, MARK)
        for i in range(4):
            leg(i, True)
    else:
        front = view == "front"
        cx = W / 2
        cy = lerp(G - 0.32 * H, G - 0.22 * H, lie)
        big_y, small_y = (cy - 0.10 * H, cy + 0.07 * H) if front else (cy + 0.04 * H, cy - 0.13 * H)

        def side_leg(i, s):
            j = i if front else 3 - i
            kx, ky = FRONT_KNEE[j]
            fx, fy = FRONT_FOOT[j]
            base = (cx + s * 0.06 * W, cy + (j - 1.5) * 0.03 * H)
            knee = (cx + s * kx * W, cy + ky * H)
            foot = (cx + s * fx * W, min(G, cy + fy * H) - lift[i + (0 if s < 0 else 4)] * H)
            if front and i == 3:
                knee = (lerp(knee[0], cx + s * 0.18 * W, raise_), lerp(knee[1], cy - 0.40 * H, raise_))
                foot = (lerp(foot[0], cx + s * 0.12 * W, raise_), lerp(foot[1], cy - 0.30 * H, raise_))
                if strike:
                    knee = (lerp(knee[0], cx + s * 0.22 * W, strike), lerp(knee[1], cy - 0.02 * H, strike))
                    foot = (lerp(foot[0], cx + s * 0.14 * W, strike), lerp(foot[1], G, strike))
            if curl:
                knee = (lerp(knee[0], cx + s * kx * 0.45 * W, curl), lerp(knee[1], cy - 0.16 * H, curl))
                foot = (lerp(foot[0], cx + s * fx * 0.20 * W, curl), lerp(foot[1], cy - 0.22 * H, curl))
            near = (j >= 2)
            c.line([base, knee, foot], lw, NEAR if near else FAR)

        for i in range(4):
            j = i if front else 3 - i
            if j < 2:
                for s in (-1, 1):
                    side_leg(i, s)
        if front:
            c.ell(cx, big_y, 0.19 * W, 0.20 * H, BODY)
            c.ell(cx, small_y, 0.11 * W, 0.12 * H, BODY)
            if not lie:
                c.dot(cx - 0.05 * W, small_y, MARK)
                c.dot(cx + 0.05 * W - 1, small_y, MARK)
        else:
            c.ell(cx, small_y, 0.11 * W, 0.12 * H, BODY)
            c.ell(cx, big_y, 0.20 * W, 0.21 * H, BODY)
        for i in range(4):
            j = i if front else 3 - i
            if j >= 2:
                for s in (-1, 1):
                    side_leg(i, s)
    return c.array()


# ---------------------------------------------------------------- voador
def voador(view, W, H, p):
    c = Canvas(W, H, p.get("sx", 1), p.get("sy", 1), p.get("dx", 0) * W, p.get("bob", 0) * H, pivot=(W / 2, H / 2))
    G = H - 1.5
    wing = p.get("wing", 0.0)        # -1 asa embaixo, 0 no meio, 1 em cima
    fold = p.get("fold", 0.0)        # asa recolhida (queda)
    ground = p.get("ground", 0.0)    # caído no chão (fim da morte)
    claws = p.get("claws", 0.0)      # garras para a frente (ataque)
    lean = p.get("lean", 0.0)        # inclina para a frente (voando)
    span = 1 - 0.6 * fold
    if view == "side":
        cx, cy = 0.50 * W, lerp(0.46 * H, G - 0.10 * H, ground)
        rx, ry = 0.20 * W, 0.15 * H
        hx, hy = cx + rx * 0.95, cy - ry * 0.55 + lean * 0.04 * H
        sh = (cx - 0.02 * W, cy - ry * 0.4)
        a = lerp(wing, 0.0, ground)

        def wing_poly(off, amp):
            tip = (sh[0] - 0.26 * W * span + off, sh[1] - a * amp * H * span - (0.08 * H if ground else 0))
            mid = (sh[0] - 0.12 * W + off, sh[1] - a * amp * 0.6 * H * span + 0.06 * H)
            if ground:
                tip = (cx - 0.42 * W, G - 0.06 * H)
                mid = (cx - 0.20 * W, G - 0.02 * H)
            return [(sh[0] + 0.07 * W + off, sh[1]), tip, mid, (cx - 0.12 * W + off, cy + ry * 0.2)]

        c.poly(wing_poly(2, 0.34), FAR)
        c.poly([(cx - rx, cy - ry * 0.3), (cx - rx - 0.12 * W, cy - ry * 0.1), (cx - rx - 0.10 * W, cy + ry * 0.6), (cx - rx * 0.6, cy + ry * 0.5)], BODY)
        c.ell(cx, cy, rx, ry, BODY)
        c.ell(hx, hy, 0.11 * min(W, H), 0.11 * min(W, H), BODY)
        r = 0.11 * min(W, H)
        c.poly([(hx + r * 0.7, hy - r * 0.3), (hx + r * 1.8, hy + r * 0.1), (hx + r * 0.7, hy + r * 0.5)], BODY)
        c.dot(hx + r * 0.2, hy - r * 0.3, MARK)
        fx = cx + 0.04 * W + claws * 0.14 * W
        fy = cy + ry + 0.06 * H - claws * 0.02 * H
        c.line([(cx, cy + ry * 0.6), (fx, fy)], max(1, round(min(W, H) / 20)), NEAR)
        if not ground:
            c.poly(wing_poly(0, 0.40), NEAR)
    else:
        front = view == "front"
        cx, cy = W / 2, lerp(0.46 * H, G - 0.10 * H, ground)
        rx, ry = 0.13 * W, 0.17 * H
        a = lerp(wing, -0.2, ground)
        r = 0.12 * min(W, H)
        hy = cy - ry * (0.95 if front else 0.85)
        if not front:
            c.ell(cx, hy, r, r, FAR)
            for s in (-1, 1):
                c.poly([(cx + s * r * 0.2, hy - r * 0.6), (cx + s * r * 0.9, hy - r * 1.6), (cx + s * r * 0.9, hy - r * 0.2)], FAR)
        for s in (-1, 1):
            sh = (cx + s * rx * 0.7, cy - ry * 0.4)
            tip = (cx + s * 0.47 * W * span, cy - a * 0.34 * H * span - 0.04 * H)
            low = (cx + s * 0.30 * W * span, cy + 0.10 * H - a * 0.12 * H)
            if ground:
                tip = (cx + s * 0.46 * W, G - 0.04 * H)
                low = (cx + s * 0.24 * W, G)
            c.poly([sh, tip, low, (cx + s * rx * 0.5, cy + ry * 0.4)], NEAR if front else BODY)
        c.ell(cx, cy, rx, ry, BODY)
        if front:
            c.ell(cx, hy, r, r, NEAR)
            for s in (-1, 1):
                c.poly([(cx + s * r * 0.2, hy - r * 0.6), (cx + s * r * 0.9, hy - r * 1.6), (cx + s * r * 0.9, hy - r * 0.2)], NEAR)
            c.dot(cx - r * 0.45, hy - r * 0.1, MARK)
            c.dot(cx + r * 0.45 - 1, hy - r * 0.1, MARK)
        else:
            c.poly([(cx - rx * 0.6, cy + ry * 0.8), (cx, cy + ry * 1.5), (cx + rx * 0.6, cy + ry * 0.8)], BODY)
        for s in (-1, 1):
            c.line([(cx + s * rx * 0.4, cy + ry * 0.8), (cx + s * rx * 0.5, cy + ry * 1.1 + 0.04 * H + claws * 0.06 * H)],
                   1, NEAR)
    return c.array()


# ---------------------------------------------------------------- flutuante (fantasma)
def flutuante(view, W, H, p):
    c = Canvas(W, H, p.get("sx", 1), p.get("sy", 1), p.get("dx", 0) * W, p.get("bob", 0) * H, pivot=(W / 2, H * 0.55))
    wave = p.get("wave", 0.0)        # fase da barra ondulada (0..1)
    arms = p.get("arms", 0.0)        # braços erguidos e abertos (ataque)
    fade = p.get("fade", 0.0)        # desfazendo (morte): 0 inteiro, 1 quase sumiu
    lean = p.get("lean", 0.0)
    puffs = p.get("puffs", ())       # fiapos soltos: (x, y, r) em frações
    k = 1 - 0.75 * fade
    cx, cy = W / 2 + (lean * 0.06 * W if view == "side" else 0), H * 0.36
    if view == "side":
        r = 0.24 * min(W, H) * k
        top = (cx + 0.06 * W, cy - 0.04 * H)
        tail_x = cx - 0.30 * W * k - lean * 0.06 * W
        tail_y = cy + 0.50 * H * k + np.sin(wave * 2 * np.pi) * 0.04 * H
        c.poly([(top[0] - r * 0.95, top[1]), (top[0] + r * 0.95, top[1]), (top[0] + r * 0.7, top[1] + r * 2.0),
                (tail_x + 0.10 * W * k, tail_y - 0.04 * H), (tail_x, tail_y)], BODY)
        c.ell(top[0], top[1], r, r, BODY)
        ay = top[1] + r * 0.6 - arms * r * 0.9
        c.line([(top[0] + r * 0.4, top[1] + r * 0.5), (top[0] + r * (0.85 + 0.3 * arms), ay)], max(2, round(r / 3)), NEAR)
        if fade < 0.6:
            c.dot(top[0] + r * 0.45, top[1] - r * 0.15, MARK, 1 + (min(W, H) >= 48))
    else:
        front = view == "front"
        rx, ry = 0.24 * W * k, 0.20 * H * k
        hem = cy + 0.44 * H * k
        c.ell(cx, cy - 0.02 * H, rx, ry, BODY)
        c.poly([(cx - rx, cy - 0.02 * H), (cx + rx, cy - 0.02 * H), (cx + rx * 1.05, hem), (cx - rx * 1.05, hem)], BODY)
        n = 3
        for i in range(n):
            bx = cx - rx + (i + 0.5) * (2 * rx / n)
            up = np.sin((wave + i / n) * 2 * np.pi) * 0.03 * H
            c.ell(bx, hem + up, rx / n * 0.95, rx / n * 0.8, BODY)
        for s in (-1, 1):
            ax, ay = cx + s * rx * (1.0 + 0.5 * arms), cy + ry * (0.5 - 1.3 * arms)
            c.line([(cx + s * rx * 0.75, cy + ry * 0.4), (ax, ay)], max(2, round(rx / 4)), NEAR if front else FAR)
        if front and fade < 0.6:
            e = 1 + (min(W, H) >= 48)
            c.dot(cx - rx * 0.4, cy - ry * 0.1, MARK, e)
            c.dot(cx + rx * 0.4 - e + 1, cy - ry * 0.1, MARK, e)
            if arms:
                c.ell(cx, cy + ry * 0.45, rx * 0.22, ry * 0.25, MARK)
    for x, y, r in puffs:
        c.ell(x * W, y * H, max(1, r * min(W, H)), max(1, r * min(W, H)), FAR)
    return c.array()


DRAW = {"quadrupede": quadrupede, "patas": patas, "voador": voador, "flutuante": flutuante}


# ---------------------------------------------------------------- poses dos ciclos
def _q(*v):
    return tuple(v)


POSES = {
    "quadrupede": {
        "idle": [({}, "standing on all four legs, relaxed, tail low"),
                 ({"bob": -0.02, "tail": 0.04}, "standing, breathing in: body a little higher, tail swinging slightly up"),
                 ({}, "standing on all four legs, relaxed, tail low (the same as Frame 1)"),
                 ({"bob": 0.01, "tail": -0.03}, "standing, breathing out: body a little lower, tail swinging the other way")],
        "move": [({"legs": _q(0.7, -0.7, -0.7, 0.7)}, "walking: one front leg and the opposite back leg reach forward, the other two push back"),
                 ({"lift": _q(0, 0.12, 0.12, 0), "bob": -0.03}, "walking: legs passing under the body, the other front paw and back paw lifted, body a little higher"),
                 ({"legs": _q(-0.7, 0.7, 0.7, -0.7)}, "walking: the other diagonal pair reaches forward"),
                 ({"lift": _q(0.12, 0, 0, 0.12), "bob": -0.03}, "walking: legs passing under the body again, the first front paw and back paw lifted")],
        "attack": [({"crouch": 1.0, "legs": _q(-0.3, -0.3, -0.5, -0.5), "dx": -0.04}, "crouching low and pulling back, ready to pounce, ears flat"),
                   ({"reach": 1.0, "legs": _q(0.8, 0.8, -0.8, -0.8), "dx": 0.05, "mouth": True, "bob": -0.03}, "lunging forward with the head stretched out and the jaws wide open"),
                   ({"reach": 1.2, "legs": _q(0.9, 0.9, -0.6, -0.6), "dx": 0.06, "mouth": False}, "biting: head fully forward, jaws snapped shut on the target"),
                   ({"legs": _q(0.2, 0.2, -0.2, -0.2)}, "pulling back to the standing pose")],
        "hurt": [({"dx": -0.06, "crouch": 0.6, "legs": _q(-0.5, -0.5, -0.3, -0.3), "sy": 0.92}, "hit: flinching backward, body squashed low, head pulled in"),
                 ({"dx": -0.04, "crouch": 0.3, "bob": -0.02}, "still recoiling, body tense"),
                 ({}, "recovered, back in the standing pose")],
        "death": [({"dx": -0.04, "crouch": 0.4, "legs": _q(-0.4, 0.3, 0.3, -0.4)}, "staggering, legs buckling"),
                  ({"crouch": 1.0, "lie": 0.25}, "collapsing: legs give way, body sinking toward the floor"),
                  ({"lie": 0.65}, "falling over onto its side"),
                  ({"lie": 1.0}, "lying on its side on the floor, legs limp"),
                  ({"lie": 1.0, "sy": 0.95}, "lying still on its side, eyes closed (the same as Frame 4)")],
    },
    "patas": {
        "idle": [({}, "standing on its legs, body low"),
                 ({"bob": -0.03}, "body rising slightly on its legs"),
                 ({}, "standing, body low (the same as Frame 1)"),
                 ({"lift": _q(0, 0, 0, 0.06, 0, 0, 0, 0.06)}, "the front legs twitching up a little")],
        "move": [({"lift": _q(0.10, 0, 0.10, 0, 0, 0.10, 0, 0.10)}, "scuttling: every other leg lifted (one set)"),
                 ({"bob": -0.02}, "scuttling: all legs down, body a little higher"),
                 ({"lift": _q(0, 0.10, 0, 0.10, 0.10, 0, 0.10, 0)}, "scuttling: the other set of legs lifted"),
                 ({"bob": -0.02}, "scuttling: all legs down again")],
        "attack": [({"raise": 1.0}, "rearing up with the front legs raised high, fangs showing"),
                   ({"raise": 0.6, "strike": 0.5, "dx": 0.04}, "striking forward, front legs swinging down"),
                   ({"strike": 1.0, "dx": 0.06}, "front legs hitting the floor in front, body thrust forward, fangs out"),
                   ({}, "back to the standing pose")],
        "hurt": [({"dx": -0.06, "sy": 0.85}, "hit: body squashed down, legs splayed out"),
                 ({"dx": -0.03, "bob": -0.02}, "recoiling, legs pulled in"),
                 ({}, "recovered, standing")],
        "death": [({"sy": 0.85, "dx": -0.03}, "legs giving way, body dropping"),
                  ({"lie": 0.35}, "rolling over, legs starting to curl"),
                  ({"lie": 0.7}, "on its back, legs curling inward"),
                  ({"lie": 1.0}, "on its back, legs curled up tight"),
                  ({"lie": 1.0, "sy": 0.95}, "lying still on its back, legs curled (the same as Frame 4)")],
    },
    "voador": {
        "idle": [({"wing": 1.0}, "hovering in place, wings up"),
                 ({"wing": 0.0, "bob": 0.02}, "hovering, wings level"),
                 ({"wing": -1.0, "bob": 0.04}, "hovering, wings down, body a little lower"),
                 ({"wing": 0.0, "bob": 0.02}, "hovering, wings level again")],
        "move": [({"wing": 1.0, "lean": 1.0, "dx": 0.02}, "flying forward, wings raised high"),
                 ({"wing": 0.0, "lean": 1.0, "bob": 0.02}, "flying forward, wings sweeping down"),
                 ({"wing": -1.0, "lean": 1.0, "bob": 0.03}, "flying forward, wings fully down"),
                 ({"wing": 0.2, "lean": 1.0, "bob": 0.01}, "flying forward, wings rising again")],
        "attack": [({"wing": 1.0, "dx": -0.05, "bob": -0.04}, "rearing back in the air, wings raised wide"),
                   ({"wing": -0.4, "dx": 0.04, "claws": 1.0, "bob": 0.03}, "diving forward, claws thrust out"),
                   ({"wing": -1.0, "dx": 0.06, "claws": 1.0, "bob": 0.04}, "striking with the claws, wings swept down"),
                   ({"wing": 0.3}, "pulling back up to hover")],
        "hurt": [({"wing": 0.8, "dx": -0.07, "bob": -0.02, "sy": 0.9}, "hit: knocked backward, wings flung up"),
                 ({"wing": -0.5, "dx": -0.04}, "tumbling, trying to steady itself"),
                 ({"wing": 0.0}, "recovered, hovering")],
        "death": [({"wing": 1.0, "dx": -0.04}, "hit hard, wings thrown up"),
                  ({"fold": 0.6, "bob": 0.10}, "wings folding, starting to fall"),
                  ({"fold": 1.0, "bob": 0.22}, "falling, wings folded"),
                  ({"ground": 1.0}, "lying on the floor, wings spread flat"),
                  ({"ground": 1.0, "sy": 0.95}, "lying still on the floor (the same as Frame 4)")],
    },
    "flutuante": {
        "idle": [({"wave": 0.0}, "floating in place, hem rippling"),
                 ({"wave": 0.25, "bob": -0.04}, "floating, drifting up a little"),
                 ({"wave": 0.5, "bob": -0.05}, "floating at its highest, hem rippling the other way"),
                 ({"wave": 0.75, "bob": -0.02}, "floating, drifting back down")],
        "move": [({"wave": 0.0, "lean": 1.0}, "gliding forward, leaning into the motion, the tail or hem trailing behind"),
                 ({"wave": 0.25, "lean": 1.0, "bob": -0.03}, "gliding forward, drifting up"),
                 ({"wave": 0.5, "lean": 1.0}, "gliding forward, the trail rippling"),
                 ({"wave": 0.75, "lean": 1.0, "bob": 0.02}, "gliding forward, drifting down")],
        "attack": [({"sy": 1.12, "sx": 0.92, "dx": -0.04, "bob": -0.03}, "rearing back, stretched tall"),
                   ({"arms": 1.0, "sx": 1.08, "dx": 0.04}, "lunging forward, arms thrown wide, mouth gaping"),
                   ({"arms": 1.0, "sx": 1.15, "sy": 0.95, "dx": 0.06}, "at full reach, swelling out toward the target"),
                   ({"wave": 0.5}, "shrinking back to the floating pose")],
        "hurt": [({"sx": 1.12, "sy": 0.86, "dx": -0.06}, "hit: squashed flat and pushed back"),
                 ({"sx": 0.92, "sy": 1.08, "dx": -0.03}, "springing back, stretched"),
                 ({}, "recovered, floating")],
        "death": [({"sy": 1.15, "sx": 0.9, "bob": -0.04}, "stretched tall, shuddering"),
                  ({"fade": 0.25, "puffs": ((0.2, 0.25, 0.06), (0.8, 0.35, 0.05))}, "starting to come apart into wisps"),
                  ({"fade": 0.5, "puffs": ((0.18, 0.18, 0.06), (0.82, 0.25, 0.06), (0.35, 0.08, 0.05))}, "half dissolved, wisps drifting away"),
                  ({"fade": 0.8, "puffs": ((0.15, 0.10, 0.05), (0.85, 0.15, 0.05), (0.55, 0.05, 0.04))}, "almost gone, a small faint shape and scattered wisps"),
                  ({"fade": 1.0, "sx": 0.4, "sy": 0.4, "puffs": ((0.40, 0.08, 0.03), (0.65, 0.12, 0.03))}, "only a few tiny wisps left")],
    },
}

FACING = {
    "S": "facing the camera (South): its face and front toward the viewer, seen from the classic 3/4 top-down game camera",
    "E": "in side profile facing RIGHT (East), seen from the classic 3/4 top-down game camera",
    "N": "seen from behind, facing away from the camera (North): no face visible",
    "R": "in flat side profile facing RIGHT, as in a 2D side-scroller",
    "SE": ("in a 3/4 front view facing DOWN-RIGHT (South-East): its face and front toward the viewer, turned to the\n"
           "  viewer's right, between the front view and the side profile, seen from the classic 3/4 top-down game camera"),
}


# ---------------------------------------------------------------- 8 quadros por ciclo
# Como a nb3-humanoid, toda animação tem 8 quadros, em duas metades de 4 (uma imagem 16:9 cada). Os ciclos de 4
# quadros acima (POSES4) continuam valendo para as criaturas feitas antes (ficha sem "quadros", ou "quadros": 4).
# POSES8: as frases do quadrúpede foram escritas quadro a quadro (o andar em 4 tempos); nos outros corpos os quadros
# de 8 saem dos de 4, com um quadro intermediário entre cada par, até cada corpo ganhar as frases dele. Os números do
# boneco desenhado por código são a média dos dois quadros vizinhos.
POSES4 = POSES
CYCLES4 = CYCLES
CYCLES8 = {
    "idle": {"nome": "parado", "ms": 166, "loop": True},
    "move": {"nome": "mover", "ms": 111, "loop": True},
    "run": {"nome": "correr", "ms": 83, "loop": True},
    "attack": {"nome": "atacar", "ms": 80, "loop": False},
    "hurt": {"nome": "dano", "ms": 70, "loop": False},
    "death": {"nome": "morte", "ms": 110, "loop": False},
}
TEXTS8 = {
    "quadrupede": {
        "idle": ["standing on all four legs, relaxed, tail low",
                 "starting to breathe in: body a tiny bit higher, tail lifting a little",
                 "breathing in: body a little higher, tail swinging slightly up",
                 "fully breathed in: body at its highest, head lifted a little, ears perked up",
                 "starting to breathe out: body coming down, head back to normal",
                 "breathing out: body a little lower than at rest, tail swinging the other way",
                 "fully breathed out: body at its lowest, tail low to the other side",
                 "settling back toward the relaxed standing pose, tail coming back to the middle"],
        "move": ["walking, step 1 of 8: the right back paw lifted high and swinging forward; the other three paws on the floor",
                 "walking, step 2 of 8: the right back paw landing forward under the belly; the right front paw starting to lift",
                 "walking, step 3 of 8: the right front paw lifted high and reaching forward; the other three paws on the floor",
                 "walking, step 4 of 8: the right front paw landing forward; both right paws now ahead of both left paws",
                 "walking, step 5 of 8: the left back paw lifted high and swinging forward; the other three paws on the floor",
                 "walking, step 6 of 8: the left back paw landing forward under the belly; the left front paw starting to lift",
                 "walking, step 7 of 8: the left front paw lifted high and reaching forward; the other three paws on the floor",
                 "walking, step 8 of 8: the left front paw landing forward; all four paws under the body again, ready for step 1"],
        "run": ["running (a bounding gallop), step 1 of 8: front legs reaching far forward, back legs stretched far back, body long and low",
                "running, step 2 of 8: front paws landing, back legs starting to swing forward",
                "running, step 3 of 8: front legs pushing back under the chest, back legs swinging forward under the belly",
                "running, step 4 of 8: all four legs gathered under the body, back arched, front paws lifting",
                "running, step 5 of 8: back paws landing ahead under the belly, front legs lifted and folded",
                "running, step 6 of 8: back legs pushing off, front legs folded high, body springing forward",
                "running, step 7 of 8: in the air, front legs unfolding forward, back legs extending back",
                "running, step 8 of 8: front legs reaching forward again, back legs stretched back, ready for step 1"],
        "attack": ["noticing the target: head low, ears forward, body tensing",
                   "crouching low and pulling back, ready to pounce, ears flat",
                   "crouched at its lowest, back legs bunched to spring",
                   "springing forward: front legs reaching out, jaws starting to open",
                   "lunging with the head stretched out and the jaws wide open",
                   "biting: head fully forward, jaws snapped shut on the target",
                   "holding the bite, then pulling the head back",
                   "pulling back to the standing pose"],
        "hurt": ["hit: flinching backward, body squashed low, head pulled in, eyes squeezed shut",
                 "knocked back a little further, front paws lifting off the floor",
                 "landing back on all four paws, body still low",
                 "still recoiling, body tense, head low",
                 "shaking it off: head turned to one side",
                 "shaking it off: head turned to the other side",
                 "rising back up, body almost at its standing height",
                 "recovered, back in the standing pose"],
        "death": ["hit hard: staggering back, head thrown up",
                  "staggering, legs buckling",
                  "front legs giving way, chest dropping toward the floor",
                  "collapsing: back legs giving way, body sinking toward the floor",
                  "falling over onto its side",
                  "hitting the floor on its side, legs limp",
                  "lying on its side on the floor, legs limp, eyes closing",
                  "lying completely still on its side, eyes closed, body a little flatter"],
    },
}
# De frente (S) e de costas (N) o andar é simétrico: o site desenha só a metade 1, com as pernas de UM lado da imagem
# dando o passo, e a metade 2 é a metade 1 espelhada (como o mirror da nb3-humanoid). Ao pedir 8 quadros de uma vez o
# site fazia um ciclo inteiro em cada metade.
MIRROR_TEXTS = {
    "quadrupede": {"move": {
        "S": ["walking toward the camera: the front leg on the LEFT side of the image starting to lift, its paw just off "
              "the floor; every other paw on the floor",
              "walking: that same front leg (LEFT side of the image) lifted high, bent at the knee, the paw well above the "
              "floor; the back leg on the same side lifting a little behind it",
              "walking: that front leg (LEFT side of the image) reaching forward and coming down, its paw lower in the image "
              "than the other front paw, closer to the camera",
              "walking: that front paw landed in front; all four paws on the floor, body a little higher as the legs pass "
              "under it"],
        "N": ["walking away from the camera: the back leg on the LEFT side of the image starting to lift, its paw just off "
              "the floor; every other paw on the floor",
              "walking: that same back leg (LEFT side of the image) lifted high, bent at the hock, the paw well above the "
              "floor; the front leg on the same side lifting a little ahead of it",
              "walking: that back leg (LEFT side of the image) swinging forward and coming down, its paw a little higher in "
              "the image than the other back paw, farther from the camera",
              "walking: that back paw landed; all four paws on the floor, body a little higher as the legs pass under it"],
    }},
}


# De lado (E) a direita e a esquerda do bicho confundem o site; as frases falam das pernas de perto (cinza claro) e de
# longe (cinza escuro), que é como as cores do boneco já separam os dois lados.
# Ao pedir 4 quadros de andar, o site desenha um ciclo inteiro; de lado não dá para espelhar (o bicho andaria de
# costas). Então a metade 1 pede justamente isso, as 4 poses-chave de um ciclo inteiro (quadros 1, 3, 5 e 7), e a
# metade 2, com a metade 1 junto, pede as 4 poses do meio (quadros 2, 4, 6 e 8). Índices: o quadro do ciclo, de 0 a 7.
SIDE_TEXTS = {
    "quadrupede": {"move": [
        "walking right, key pose: the near front paw (light grey) reaching forward to touch the floor, the near back paw "
        "pushing off behind; the far legs (dark grey) under the body",
        "halfway between Figure 1 and Figure 2 of Image 2",
        "walking right, key pose: passing; the near front leg under the body, the far front leg lifted and swinging "
        "forward, the near back leg lifted a little",
        "halfway between Figure 2 and Figure 3 of Image 2",
        "walking right, key pose: the far front paw (dark grey) reaching forward to touch the floor, the far back paw "
        "pushing off behind; the near legs (light grey) under the body",
        "halfway between Figure 3 and Figure 4 of Image 2",
        "walking right, key pose: passing; the far front leg under the body, the near front leg lifted and swinging "
        "forward, the far back leg lifted a little",
        "halfway between Figure 4 of Image 2 and Figure 1 of Image 2 (the cycle loops back)"]},
}


# O andar de lado numa imagem só, 8 figuras em duas fileiras de 4: o site desenha a passada inteira de uma vez, sem
# misturar duas gerações (as poses do meio feitas à parte não caíam no meio das poses-chave e a passada piscava).
SIDE8_TEXTS = {
    "quadrupede": {"move": [
        "walking right: the near front paw (light grey) reaching forward and touching the floor, the near back paw "
        "pushing off behind; the far legs (dark grey) under the body",
        "walking right: the near front paw planted, the body moving forward over it; the near back paw just lifting "
        "off; the far front leg starting to lift",
        "walking right, passing: the near front leg straight under the body; the far front leg lifted and swinging "
        "forward; the near back leg lifted a little, swinging forward",
        "walking right: the far front leg reaching forward, its paw almost touching the floor; the near back leg "
        "coming forward under the body",
        "walking right: the far front paw (dark grey) reaching forward and touching the floor, the far back paw pushing "
        "off behind; the near legs (light grey) under the body",
        "walking right: the far front paw planted, the body moving forward over it; the far back paw just lifting off; "
        "the near front leg starting to lift",
        "walking right, passing: the far front leg straight under the body; the near front leg lifted and swinging "
        "forward; the far back leg lifted a little, swinging forward",
        "walking right: the near front leg reaching forward, its paw almost touching the floor; the far back leg coming "
        "forward under the body (the next frame is Frame 1 again)"]},
}


def side8_texts(body, cycle):
    """As 8 frases do andar de lado numa imagem só (duas fileiras de 4), ou None."""
    if QUADROS != 8:
        return None
    return SIDE8_TEXTS.get(body, {}).get(cycle)


def side_texts(body, cycle):
    """As 8 frases de lado de um ciclo, quando há frases próprias para a vista de lado, ou None."""
    if QUADROS != 8:
        return None
    return SIDE_TEXTS.get(body, {}).get(cycle)


def mirror_texts(body, cycle, d):
    """As 4 frases da metade 1 quando a metade 2 é o espelho dela (andar de frente e de costas), ou None."""
    if QUADROS != 8:
        return None
    return MIRROR_TEXTS.get(body, {}).get(cycle, {}).get(d)


_SAME_TXT = re.compile(r"\s*\(the same as Frame \d+\)")


def _mix(x, y, t):
    if isinstance(x, bool) or isinstance(y, bool) or x is None or y is None:
        return x if t < 0.5 else y
    if isinstance(x, (int, float)) and isinstance(y, (int, float)):
        return x + (y - x) * t
    if isinstance(x, (tuple, list)) and isinstance(y, (tuple, list)) and len(x) == len(y):
        return tuple(_mix(p, q, t) for p, q in zip(x, y))
    return x if t < 0.5 else y


def _lerp(a, b, t):
    out = {}
    for k in set(a) | set(b):
        if k in a and k in b:
            out[k] = _mix(a[k], b[k], t)
        elif k in a and t < 0.5:
            out[k] = a[k]
        elif k in b and t >= 0.5:
            out[k] = b[k]
    return out


def _expand(body, cyc):
    src = POSES4[body][cyc]
    n, loop = len(src), CYCLES4[cyc]["loop"]
    texts = TEXTS8.get(body, {}).get(cyc)
    out = []
    for j in range(8):
        pos = j * n / 8 if loop else j * (n - 1) / 7
        i = int(pos)
        t = pos - i
        a, b = src[i], src[(i + 1) % n if loop else min(i + 1, n - 1)]
        ta, tb = _SAME_TXT.sub("", a[1]), _SAME_TXT.sub("", b[1])
        if texts:
            txt = texts[j]
        elif t < 0.25:
            txt = ta
        elif t > 0.75:
            txt = tb
        else:
            txt = f"in between two poses: {ta}; moving on toward: {tb}"
        out.append((_lerp(a[0], b[0], t), txt))
    return out


POSES8 = {body: {cyc: _expand(body, cyc) for cyc in POSES4[body]} for body in POSES4}
# correr (8 quadros): o galope do quadrúpede e a versão rápida do mover dos outros corpos (os bonecos prontos de
# tools/quad3d.py e tools/bonecos3d.py); o boneco de reserva desenhado pelo rig usa os números do mover
RUN_TEXT = {"voador": "flying fast, wings beating hard, body leaning forward",
            "patas": "scuttling fast, long quick steps, body low",
            "flutuante": "dashing forward fast, leaning hard into the motion, the trailing hem streaming behind"}
for _b in POSES8:
    _t = TEXTS8.get(_b, {}).get("run")
    POSES8[_b]["run"] = [(dict(POSES8[_b]["move"][j][0]),
                          _t[j] if _t else f"{RUN_TEXT[_b]}; {_SAME_TXT.sub('', POSES8[_b]['move'][j][1])}")
                         for j in range(8)]
    POSES8[_b] = {c: POSES8[_b][c] for c in CYCLE_ORDER if c in POSES8[_b]}
QUADROS = 4


def use_frames(n):
    """Quantos quadros cada ciclo tem daqui em diante: 8 (como a nb3-humanoid) ou 4 (as criaturas feitas antes)."""
    global POSES, CYCLES, QUADROS
    QUADROS = 8 if int(n) == 8 else 4
    POSES = POSES8 if QUADROS == 8 else POSES4
    CYCLES = CYCLES8 if QUADROS == 8 else CYCLES4


def frames(body, cycle):
    """Os quadros de um ciclo: (parâmetros, frase). Os parâmetros levam o ciclo e o número do quadro (_cyc, _k), que
    acham o boneco gerado no Gemini daquele quadro."""
    return [(dict(p, _cyc=cycle, _k=k), t) for k, (p, t) in enumerate(POSES[body][cycle])]


def pose_params():
    """Os parâmetros do boneco parado da folha de poses (ref1)."""
    return {"_cyc": "pose", "_k": 0}


def n_frames(body, cycle):
    return len(POSES[body][cycle])


_FITS = {}


def fit(body, W, H, apoio):
    """Uma escala só para todas as direções e um deslocamento por direção, para todas as poses de todos os ciclos
    caberem dentro da caixa com 2 blocos de folga (a borda da caixa e o contorno do boneco). No chão, o pé fica na
    última linha livre; no ar, o conjunto das poses fica no meio da caixa."""
    global _FIT
    key = (body, W, H, apoio, QUADROS)
    if key in _FITS:
        return _FITS[key]
    pad = max(W, H)
    boxes = {}
    _FIT = (1.0, 0.0, 0.0, pad)
    try:
        for d in ("S", "E", "N"):
            union = None
            for cyc in POSES[body]:
                for p, _ in POSES[body][cyc]:
                    a = DRAW[body](VIEW_OF[d], W, H, dict(p))
                    ys, xs = np.nonzero(a)
                    if not len(ys):
                        continue
                    bb = (xs.min() - pad, ys.min() - pad, xs.max() - pad, ys.max() - pad)
                    union = bb if union is None else (min(union[0], bb[0]), min(union[1], bb[1]),
                                                      max(union[2], bb[2]), max(union[3], bb[3]))
            boxes[d] = union
    finally:
        _FIT = (1.0, 0.0, 0.0, 0)
    aw, ah = W - 4, H - 4
    s = min([1.0] + [min(aw / (b[2] - b[0] + 1), ah / (b[3] - b[1] + 1)) for b in boxes.values()])
    out = {}
    for d, (x0, y0, x1, y1) in boxes.items():
        sx0, sx1 = (x0 - W / 2) * s + W / 2, (x1 - W / 2) * s + W / 2
        sy0, sy1 = (y0 - (H - 1)) * s + (H - 1), (y1 - (H - 1)) * s + (H - 1)
        gx = (W - 1) / 2 - (sx0 + sx1) / 2
        gy = (H - 3) - sy1 if apoio == "chao" else (H - 1) / 2 - (sy0 + sy1) / 2
        out[d] = (s, gx, gy)
    out["R"] = out["E"]
    out["SE"] = out["E"]   # a diagonal é o boneco de lado estreitado, no mesmo lugar
    _FITS[key] = out
    return out


def draw(body, d, W, H, params, apoio=None):
    """O boneco de um quadro, já ajustado à caixa: matriz W x H de camadas (0 vazio), com contorno. Vem do conjunto de
    bonecos gerados no Gemini (cards/bonecos/<corpo>), quando o corpo tem um; senão do desenho por código abaixo."""
    global _FIT
    apoio = apoio or BODIES[body]["apoio"]
    got = set_frame(body, d, W, H, params, apoio)
    if got is not None:
        return got
    s, gx, gy = fit(body, W, H, apoio)[d]
    _FIT = (s, gx, gy, 0)
    try:
        a = DRAW[body](VIEW_OF[d], W, H, dict(params))
    finally:
        _FIT = (1.0, 0.0, 0.0, 0)
    if d == "SE":
        a = squash_x(a, SQUASH_3Q)
    return outline(a)


def squash_x(a, f):
    """Estreita o boneco na horizontal em volta do meio dele (o boneco da diagonal sai do de lado)."""
    ys, xs = np.nonzero(a)
    if not len(xs):
        return a
    cx = (xs.min() + xs.max()) / 2
    W = a.shape[1]
    src = np.clip(np.round(cx + (np.arange(W) - cx) / f).astype(int), 0, W - 1)
    out = a[:, src].copy()
    far = np.abs(np.arange(W) - cx) / f > max(cx - xs.min(), xs.max() - cx) + 0.5
    out[:, far] = 0
    return out


def to_rgb(a, pal=None):
    out = np.zeros(a.shape + (3,), np.uint8)
    for k, c in (pal or COLORS).items():
        out[a == k] = c
    return out


def palette_of(body):
    """As cores do boneco deste corpo: as da nb3-humanoid se o conjunto dele foi gerado no Gemini nesses tons."""
    if has_set(body) and load_set(body)[0].get("paleta") == "humano":
        return HUMANO
    return COLORS


# ---------------------------------------------------------------- bonecos gerados no Gemini
# Cada corpo pode ter um conjunto de bonecos desenhados no site (tools/bonecos.py faz o plano, os prompts, confere e
# instala): cards/bonecos/<corpo>.png, um atlas com um quadro por pose, já nas cinco cores das camadas, e
# cards/bonecos/<corpo>.json, com o retângulo de cada quadro (chaves "<ciclo>_<direção>_<quadro>" e "pose_<direção>")
# e o tamanho da caixa em que foram desenhados. A escala é uma só para todos os quadros do corpo; no chão o pé vai para a
# última linha livre da caixa, no ar o conjunto fica no meio, como no desenho por código.
import json as _json  # noqa: E402
import os as _os  # noqa: E402

SETS = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "cards", "bonecos")
_SET_CACHE = {}
_SET_FITS = {}
LAYER_OF = {c: k for k, c in COLORS.items()}


def to_layers(rgb, pal=None):
    """Imagem RGB do boneco (magenta = vazio) nas camadas: cada pixel vai para o cinza mais próximo das cores."""
    pal = pal or COLORS
    rgb = rgb.astype(int)
    mag = (rgb[..., 0] > 200) & (rgb[..., 1] < 80) & (rgb[..., 2] > 200)
    keys = list(pal)
    cols = np.array([pal[k] for k in keys])
    d = np.abs(rgb[..., None, :] - cols[None, None]).sum(-1)
    out = np.array(keys)[d.argmin(-1)].astype(np.uint8)
    out[mag] = EMPTY
    return out


def has_set(body):
    return _os.path.exists(_os.path.join(SETS, f"{body}.json"))


def load_set(body):
    if body in _SET_CACHE:
        return _SET_CACHE[body]
    meta = _json.load(open(_os.path.join(SETS, f"{body}.json"), encoding="utf-8"))
    atlas = np.asarray(Image.open(_os.path.join(SETS, f"{body}.png")).convert("RGB"))
    frames_ = {}
    for key, (x, y, w, h) in meta["frames"].items():
        frames_[key] = to_layers(atlas[y:y + h, x:x + w], HUMANO if meta.get("paleta") == "humano" else COLORS)
    _SET_CACHE[body] = (meta, frames_)
    return _SET_CACHE[body]


def _set_key(params, d):
    cyc, k = params.get("_cyc"), params.get("_k", 0)
    if cyc is None:
        return None
    return f"pose_{d}" if cyc == "pose" else f"{cyc}_{d}_{k}"


def set_fit(body, W, H, apoio):
    """Escala e deslocamento por direção do conjunto do corpo numa caixa W x H, com 2 blocos de folga."""
    key = (body, W, H, apoio)
    if key in _SET_FITS:
        return _SET_FITS[key]
    meta, frames_ = load_set(body)
    union = {}
    for name, a in frames_.items():
        d = name.split("_")[1]
        ys, xs = np.nonzero(a)
        if not len(ys):
            continue
        bb = (xs.min(), ys.min(), xs.max(), ys.max())
        u = union.get(d)
        union[d] = bb if u is None else (min(u[0], bb[0]), min(u[1], bb[1]), max(u[2], bb[2]), max(u[3], bb[3]))
    aw, ah = W - 4, H - 4
    s = min(min(aw / (b[2] - b[0] + 1), ah / (b[3] - b[1] + 1)) for b in union.values())
    out = {}
    for d, (x0, y0, x1, y1) in union.items():
        gx = (W - 1) / 2 - (x0 + x1 + 1) * s / 2
        gy = (H - 2) - (y1 + 1) * s if apoio == "chao" else (H - 1) / 2 - (y0 + y1 + 1) * s / 2
        out[d] = (s, gx, gy)
    out.setdefault("R", out.get("E"))
    _SET_FITS[key] = out
    return out


TIPOS = {"quadrupede": ("cao", "gato", "porco", "raposa"),   # os tipos de boneco de cada corpo (o primeiro é o padrão)
         "voador": ("morcego", "passaro", "gaviao"),           # morcego pequeno, pássaro médio, gavião grande
         "flutuante": ("fantasma", "grande")}                  # o grande tem o tamanho de um humanoide da nb3-humanoid
TIPO = None


def use_tipo(tipo):
    """O tipo de boneco da criatura (ficha "tipo"): o quadrúpede pode ser cão, gato, porco ou raposa; o voador,
    morcego, pássaro ou gavião; o flutuante, fantasma ou grande (do tamanho de um humanoide)."""
    global TIPO
    TIPO = tipo or None


LAYER_NAMES = {"FAR": FAR, "BODY": BODY, "NEAR": NEAR, "MARK": MARK, "LINE": LINE}
LIVE_PAD = 8
_LIVE_CACHE = {}


def live_frame(name, key, k):
    """O quadro <key> do conjunto <name> desenhado de novo pelo código que fez o conjunto (quad3d ou bonecos3d), já
    na escala k da caixa, nas camadas; None se o conjunto não é feito por código aqui. Reduzir ou ampliar o quadro de
    64 pixel a pixel borra o boneco (some o olho, o contorno se parte); desenhado no tamanho certo, cada pixel do
    boneco é um bloco da grade, com o contorno inteiro. No canto (0, 0) do resultado fica o ponto (-LIVE_PAD,
    -LIVE_PAD) do quadro de 64 levado à escala, como no ajuste de set_fit."""
    ck = (name, key, round(k, 6))
    if ck in _LIVE_CACHE:
        return _LIVE_CACHE[ck]
    try:
        import quad3d as _q3
        import bonecos3d as _b3
    except ImportError:
        return None
    parts = key.split("_")
    if parts[0] == "pose":
        cyc, d, f = "pose", parts[1], 0
    else:
        cyc, d, f = parts[0], parts[1], int(parts[2])
    if d not in _q3.NB3_DIRS:
        return None
    dnum, yaw = _q3.NB3_DIRS[d]
    old = (_q3.RENDER_K, _q3.RENDER_PAD, _q3.EYE_PRESET)
    _q3.RENDER_K, _q3.RENDER_PAD = float(k), LIVE_PAD
    try:
        if name == "quadrupede" or name.startswith("quadrupede_"):
            tipo = name.split("_", 1)[1] if "_" in name else "cao"
            if tipo not in _q3.TIPOS:
                return None
            preset = _q3.TIPOS[tipo]
            _q3.EYE_PRESET = preset
            sp = _q3.apply_anatomy_sliders(_q3.SPECIES_PRESETS[preset])
            kind = "idle" if cyc == "pose" else _q3.NB3_CYCLES.get(cyc)
            if kind is None:
                return None
            im = _q3.build_quad_frame(sp, kind, f, dnum, yaw)
        elif name in _b3.BUILDERS:
            im = _b3.BUILDERS[name]("idle" if cyc == "pose" else cyc, f).render(dnum, yaw)
        else:
            return None
    finally:
        _q3.RENDER_K, _q3.RENDER_PAD, _q3.EYE_PRESET = old
    a = np.asarray(im.convert("RGBA"))
    rgb = a[..., :3].copy()
    rgb[a[..., 3] < 128] = (255, 0, 255)
    out = to_layers(rgb, HUMANO)
    _LIVE_CACHE[ck] = out
    return out


def native_size(body, apoio):
    """O quadro em que o conjunto de bonecos do corpo cabe sem reduzir nem ampliar (escala 1): o desenho do boneco
    vai para a carta pixel por pixel, com a mesma nitidez da prévia. None se o corpo não tem conjunto."""
    name = set_name(body, apoio)
    if not has_set(name):
        return None
    meta, frames_ = load_set(name)
    w = h = 0
    union = {}
    for key, a in frames_.items():
        d = key.split("_")[1]
        ys, xs = np.nonzero(a)
        if not len(ys):
            continue
        bb = (xs.min(), ys.min(), xs.max(), ys.max())
        u = union.get(d)
        union[d] = bb if u is None else (min(u[0], bb[0]), min(u[1], bb[1]), max(u[2], bb[2]), max(u[3], bb[3]))
    for x0, y0, x1, y1 in union.values():
        w, h = max(w, x1 - x0 + 1), max(h, y1 - y0 + 1)
    return [int(w) + 4, int(h) + 4]


def set_name(body, apoio):
    """O conjunto de bonecos de um corpo: o flutuante no chão (slime) tem o seu, flutuante_chao; o quadrúpede de
    outro tipo, quadrupede_<tipo> (o cão é o quadrupede)."""
    if body == "flutuante" and apoio == "chao" and has_set("flutuante_chao"):
        return "flutuante_chao"
    if TIPO and TIPO in TIPOS.get(body, ())[1:] and not (body == "flutuante" and apoio == "chao") \
            and has_set(f"{body}_{TIPO}"):
        return f"{body}_{TIPO}"
    return body


def limpa(m, menor=4):
    """O boneco sem pedaços soltos: uma mancha de até <menor> blocos no meio de outra parte, presa no contorno ou solta no fundo volta
    desenhada pelo site. Vira a parte vizinha mais comum; um ou dois blocos cercados de contorno viram contorno. Os olhos e o nariz (contorno) ficam."""
    m = m.copy()
    H, W = m.shape
    for alvo in (FAR, BODY, NEAR, EMPTY):
        seen = np.zeros((H, W), bool)
        for y0, x0 in zip(*np.nonzero(m == alvo)):
            if seen[y0, x0]:
                continue
            comp, todo, viz = [], [(y0, x0)], {}
            seen[y0, x0] = True
            while todo:
                y, x = todo.pop()
                comp.append((y, x))
                for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                    v, u = y + dy, x + dx
                    if not (0 <= v < H and 0 <= u < W):
                        viz[EMPTY] = viz.get(EMPTY, 0) + 1
                    elif m[v, u] == alvo:
                        if not seen[v, u]:
                            seen[v, u] = True
                            todo.append((v, u))
                    else:
                        viz[int(m[v, u])] = viz.get(int(m[v, u]), 0) + 1
            if len(comp) > menor or not viz:
                continue
            cor = {k: n for k, n in viz.items() if k not in (LINE, EMPTY, MARK)}
            if not cor and len(comp) > 2:       # cercado de contorno: uma pata pequena, uma ponta de asa
                continue
            novo = max(cor, key=cor.get) if cor else LINE
            for y, x in comp:
                m[y, x] = novo
    return m


def set_frame(body, d, W, H, params, apoio):
    """O quadro do conjunto de bonecos prontos (cards/bonecos), na caixa W x H; None se o corpo não tem conjunto ou
    falta o quadro."""
    name = set_name(body, apoio)
    if not has_set(name):
        return None
    meta, frames_ = load_set(name)
    dd = "E" if d == "R" else d
    cyc = params.get("_cyc")
    if meta.get("quadros", 4) == 8 and QUADROS == 4 and cyc not in (None, "pose") and cyc in CYCLES:
        n, k = n_frames(body, cyc), params.get("_k", 0)   # criatura de 4 quadros num conjunto de 8: os mais próximos
        k8 = k * 8 // n if CYCLES[cyc]["loop"] else (round(k * 7 / (n - 1)) if n > 1 else 0)
        params = dict(params, _k=k8)
    key = _set_key(params, dd)
    if key is None or key not in frames_:
        return None
    src = frames_[key]
    s, gx, gy = set_fit(name, W, H, apoio)[dd]
    live = live_frame(name, key, s)     # em qualquer escala: o conjunto pronto só dá o encaixe na caixa
    if live is not None:
        live = limpa(live)
    if live is not None:            # desenhado já no tamanho da caixa: 1 pixel do boneco = 1 bloco, sem borrar
        out = np.zeros((H, W), np.uint8)
        ox, oy = int(round(gx)) - LIVE_PAD, int(round(gy)) - LIVE_PAD
        lh, lw = live.shape
        y0, x0 = max(0, oy), max(0, ox)
        y1, x1 = min(H, oy + lh), min(W, ox + lw)
        if y1 > y0 and x1 > x0:
            out[y0:y1, x0:x1] = live[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        return out
    yy, xx = np.mgrid[0:H, 0:W]
    sy = np.floor((yy + 0.5 - gy) / s).astype(int)
    sx = np.floor((xx + 0.5 - gx) / s).astype(int)
    ok = (sy >= 0) & (sy < src.shape[0]) & (sx >= 0) & (sx < src.shape[1])
    out = np.zeros((H, W), np.uint8)
    out[ok] = src[sy[ok], sx[ok]]
    for x, y, w, h, layer in meta.get("retoques", {}).get(key, {}).get(f"{W}x{H}", []):
        out[y:y + h, x:x + w] = LAYER_NAMES[layer]      # retoque à mão nesta caixa (bonecos3d.RETOQUES)
    return out
