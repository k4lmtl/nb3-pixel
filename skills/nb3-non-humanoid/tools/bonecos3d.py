"""
Bonecos por código dos outros corpos da nb3-non-humanoid: voador (morcego, ave), muitas patas (aranha) e flutuante
(fantasma no ar, slime no chão). Usam o mesmo motor do quadrúpede (tools/quad3d.py, adaptado do
nb3-pixel-character-craft, licença MIT; o aviso está lá): partes em elipsoides e cápsulas com profundidade, a
câmera de cima a 3/4, o contorno e as dobras, e os 4 cinzas (perto claro, longe escuro, cabeça e cauda médios).

Coordenadas do bicho: x para a esquerda dele, y para cima, z para a frente. O lado direito (x < 0) é o claro: de lado
(E) é o que fica perto da câmera, como nos quadrúpedes.

Uso:
  python3 tools/bonecos3d.py --body voador --out cards/bonecos --gif /pasta/voador.gif
  python3 tools/bonecos3d.py --body todos --out cards/bonecos
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quad3d as Q  # noqa: E402

LIGHT, DARK, MID = Q.COL_RIGHT, Q.COL_LEFT, Q.COL_MID
DIRS = Q.NB3_DIRS
GROUND = 0.0
CYCLES = {
    "voador": ("idle", "move", "run", "attack", "hurt", "death"),
    "voador_passaro": ("idle", "move", "run", "attack", "hurt", "death"),
    "voador_gaviao": ("idle", "move", "run", "attack", "hurt", "death"),
    "patas": ("idle", "move", "run", "attack", "hurt", "death"),
    "flutuante": ("idle", "move", "run", "attack", "hurt", "death"),   # no ar o mover existe, a criatura escolhe
    "flutuante_grande": ("idle", "move", "run", "attack", "hurt", "death"),
    "flutuante_chao": ("idle", "move", "run", "attack", "hurt", "death"),
}


class Parts:
    """Uma lista de partes a desenhar num quadro."""

    def __init__(self):
        self.items = []
        self.head_c = (0.0, 20.0, 0.0)
        self.foot_y = 51.0      # a linha do chão na célula de 64 (o fantasma grande desce um pouco para caber a cabeça)
        self.eye_preset = None  # o mapa de olhos de quad3d.EYE_MAPS a usar (com o nariz do original)
        self.eyes = None        # olhos próprios por direção {0: [(dx, dy)], 1: [...], 2: [...]} (cabeças pequenas)

    def ell(self, c, r, pid, col, zb=0.0):
        self.items.append(("e", c, r, pid, col, zb))

    def cap(self, a, b, ra, rb, pid, col, zb=0.0, steps=10):
        self.items.append(("c", a, b, ra, rb, pid, col, zb, steps))

    def render(self, dnum, yaw_deg, foot_y=None):
        yaw = math.radians(yaw_deg)
        cv = Q.QuadPixelZCanvas(Q.CELL, foot_y or self.foot_y, Q.PITCH_SIN)
        for it in self.items:
            if it[0] == "e":
                _, c, r, pid, col, zb = it
                cv.draw_ellipsoid(c, r[0], r[1], r[2], yaw, pid, col, z_bias=zb)
            else:
                _, a, b, ra, rb, pid, col, zb, steps = it
                cv.draw_capsule(a, b, ra, rb, yaw, pid, col, z_bias=zb, steps=steps)
        if self.eyes is None:
            keep = Q.EYE_PRESET
            Q.EYE_PRESET = self.eye_preset
            try:
                return cv.finalize_pixel_art(dnum, self.head_c, yaw)
            finally:
                Q.EYE_PRESET = keep
        im = cv.finalize_pixel_art(dnum, (0.0, -500.0, 0.0), yaw)     # sem os olhos do original: os daqui
        out = np.array(im)
        cx, cy = cv.head_px(self.head_c, yaw)
        for e in self.eyes.get(dnum, []):
            dx, dy = e[0], e[1]
            w, h = (e[2], e[3]) if len(e) == 4 else (2, 2)      # (dx, dy) é um olho 2x2; (dx, dy, w, h) uma boca
            w, h = cv.feature(w), cv.feature(h)
            x, y = cx + cv.off(dx), cy + cv.off(dy)
            reg = cv.pbuf[y:y + h, x:x + w]
            if reg.shape == (h, w) and (reg > 0).all():
                out[y:y + h, x:x + w] = Q.COL_OUTLINE
        return Image.fromarray(out, "RGBA")


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


# ---------------------------------------------------------------------------------------------- voador
def voador(kind, k, tipo="morcego"):
    ang = 2 * math.pi * k / 8
    y, dz, theta, fold, head_dz, head_dy, lean, ear = 24.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    lying = False
    if kind == "idle":
        theta = 0.85 * math.cos(ang)
        y += -1.0 * math.sin(ang)
    elif kind == "move":
        theta = 1.0 * math.cos(ang)
        y += -0.8 * math.sin(ang)
        dz, lean, head_dy = 1.0, 1.0, -1.0
    elif kind == "run":         # voo rápido: duas batidas por ciclo, inclinado para a frente
        theta = 1.15 * math.cos(2 * ang)
        fold = 0.25 * max(0.0, -math.cos(2 * ang))
        y += -1.0 * math.sin(2 * ang) - 1.0
        dz, lean, head_dy, ear = 2.0, 1.6, -1.6, 0.8
    elif kind == "attack":
        dzs = [0.0, -1.5, -2.2, 0.5, 3.0, 3.4, 1.8, 0.4]
        ths = [0.6, 1.2, 1.35, 0.2, -0.5, -0.6, 0.3, 0.7]
        fds = [0.0, 0.0, 0.0, 0.3, 0.5, 0.5, 0.2, 0.0]
        dz, theta, fold = dzs[k], ths[k], fds[k]
        y += [0, 1.0, 1.6, 0.0, -2.0, -2.2, -1.0, 0][k]
        head_dz = [0, -0.6, -1.0, 0.8, 2.2, 2.6, 1.0, 0.2][k]
        lean = [0, -0.5, -0.8, 0.5, 1.2, 1.2, 0.6, 0][k]
    elif kind == "hurt":
        dz = [0.0, -2.0, -2.6, -2.0, -1.4, -0.8, -0.3, 0.0][k]
        theta = [0.3, -0.7, -0.8, -0.4, 0.2, 0.6, 0.5, 0.4][k]
        fold = [0.0, 0.6, 0.7, 0.5, 0.3, 0.1, 0.0, 0.0][k]
        y += [0, 1.2, 0.8, -0.6, -1.0, -0.6, -0.2, 0][k]
        head_dy, ear = [0, 1.0, 1.2, 0.8, 0.4, 0.2, 0, 0][k], [0, 1, 1, 0.8, 0.5, 0.3, 0.1, 0][k]
    elif kind == "death":
        f = [0.0, 0.08, 0.2, 0.4, 0.62, 0.84, 0.97, 1.0][k]
        y = 24.0 + (4.6 - 24.0) * ease(f)
        fold = [0.0, 0.5, 0.8, 0.9, 0.9, 0.6, 0.35, 0.3][k]
        theta = [0.3, -0.5, -0.9, -1.0, -0.8, -0.2, 0.0, 0.0][k]
        head_dy = -1.5 * f
        dz = -0.5 * f
        ear = 1.2 * f
        lying = f > 0.95
    if tipo != "morcego":
        return ave(AVES[tipo], kind, k, y, dz, theta, fold, head_dz, head_dy, lean, lying)
    P = Parts()
    body = (0.0, y, dz)
    P.ell(body, (4.4, 4.2, 4.8), Q.PID_CHEST, LIGHT)
    hc = (0.0, y + 3.0 + head_dy - 0.6 * lean, dz + 4.6 + head_dz + 0.4 * lean)
    P.ell(hc, (3.9, 3.7, 3.7), Q.PID_HEAD, MID, zb=0.35)
    P.head_c = hc
    P.eyes = {0: [(-3, 0), (1, 0)], 1: [(-1, 0), (2, -1)], 2: [(2, -1)]}
    for side, pid, col in ((-1.0, Q.PID_R_EAR, LIGHT), (1.0, Q.PID_L_EAR, DARK)):
        a = (side * 2.0, hc[1] + 2.6, hc[2] - 0.6)
        b = (side * 3.0, hc[1] + 6.0 - 1.5 * ear, hc[2] - 1.4 - 1.6 * ear)
        P.cap(a, b, 1.6, 0.8, pid, col, zb=0.25)
    # asas: borda da frente do ombro ao cotovelo e à ponta; a membrana em leque até a borda de trás
    span = 11.0 * (1 - 0.62 * fold)
    for side, pid, col in ((-1.0, Q.PID_RF_LEG, LIGHT), (1.0, Q.PID_LF_LEG, DARK)):
        sh = (side * 3.2, y + 1.2, dz + 1.0)
        th = theta if not lying else 0.0
        elbow = (side * (3.2 + 0.5 * span * math.cos(th)), y + 1.2 + 0.5 * span * math.sin(th), dz + 1.6)
        tip = (side * (3.2 + span * math.cos(th)), y + 1.2 + span * math.sin(th) * 0.95, dz - 0.5 - 2.0 * fold)
        back = (side * (3.2 + 0.62 * span * math.cos(th)), y + 1.2 + 0.62 * span * math.sin(th) - 6.5 * (1 - 0.5 * fold),
                dz - 4.8 + 1.8 * fold)       # a membrana desce do braço (de frente e de costas a asa se vê aberta)
        P.cap(sh, elbow, 1.3, 1.1, pid, col, zb=0.2)
        P.cap(elbow, tip, 1.1, 0.8, pid, col, zb=0.2)
        for u in (0.15, 0.35, 0.55, 0.75, 0.95):
            pt = tuple(tip[i] + (back[i] - tip[i]) * u for i in range(3))
            P.cap(sh, pt, 1.5, 1.2, pid, col, zb=0.18)
        P.cap(back, (side * 2.4, y - 2.6, dz - 3.4), 1.4, 1.2, pid, col, zb=0.17)
        P.cap(sh, (side * 2.4, y - 2.6, dz - 3.4), 1.5, 1.3, pid, col, zb=0.17)
    # pezinhos
    for side, pid, col in ((-1.0, Q.PID_RR_LEG, LIGHT), (1.0, Q.PID_LR_LEG, DARK)):
        P.cap((side * 1.6, y - 3.4, dz - 1.0), (side * 1.8, y - 5.6, dz - 1.6), 1.0, 0.9, pid, col, zb=0.1)
    return P


# Aves: o mesmo bater de asas do morcego, com corpo comprido, bico, cauda em leque e asas de penas (a borda de trás
# vai para trás, não para baixo). O pássaro é o médio; o gavião, o grande: asas largas com as pontas abertas em
# "dedos", bico curvo, cauda larga e garras, e bate as asas mais devagar (plana mais).
AVES = {
    "passaro": {"S": 1.0, "span": 12.0, "back_dz": -6.0, "down": -4.6, "beak": 2.8, "hook": 0.0, "tail": 6.0,
                "fan": 1.8, "flap": 1.0, "fingers": False, "talon": False},
    "gaviao": {"S": 1.3, "span": 17.0, "back_dz": -7.0, "down": -5.0, "beak": 2.6, "hook": 1.3, "tail": 7.6,
               "fan": 2.8, "flap": 0.72, "fingers": True, "talon": True},
}


def ave(a, kind, k, y, dz, theta, fold, head_dz, head_dy, lean, lying):
    S = a["S"]
    if kind != "death":
        theta *= a["flap"]
    else:
        y = max(y, 4.6 * S)                  # caída: deitada no chão, do tamanho dela
    P = Parts()
    P.ell((0.0, y, dz - 0.6 * S), (4.0 * S, 3.8 * S, 6.0 * S), Q.PID_CHEST, LIGHT)
    hc = (0.0, y + 3.0 * S + head_dy - 0.6 * lean, dz + 5.4 * S + head_dz + 0.4 * lean)
    P.ell(hc, (3.3 * S, 3.2 * S, 3.4 * S), Q.PID_HEAD, MID, zb=0.35)
    P.head_c = hc
    e = 2 if S < 1.15 else 3
    P.eyes = {0: [(-e - 1, -1), (e - 1, -1)], 1: [(0, -1), (e + 1, -1)], 2: [(1, -1)]}
    tip = (0.0, hc[1] - 0.4 * S - a["hook"], hc[2] + 3.0 * S + a["beak"])
    P.cap((0.0, hc[1] - 0.2 * S, hc[2] + 2.4 * S), tip, 1.5 * S, 0.7, Q.PID_MUZZLE, LIGHT, zb=0.4)
    for j, xo in enumerate((-1.0, 0.0, 1.0)):          # cauda em leque
        P.cap((0.0, y + 0.4 * S, dz - 5.0 * S),
              (xo * a["fan"] * S, y + 0.8 * S - 0.6 * abs(xo), dz - (5.0 + a["tail"]) * S + 0.8 * abs(xo)),
              1.8 * S, 1.3 * S, Q.PID_TAIL, MID, zb=0.08 + 0.01 * j)
    span = a["span"] * (1 - 0.62 * fold)
    for side, pid, col in ((-1.0, Q.PID_RF_LEG, LIGHT), (1.0, Q.PID_LF_LEG, DARK)):
        th = theta if not lying else 0.0
        sh = (side * 3.0 * S, y + 1.4 * S, dz + 1.4 * S)
        elbow = (side * (3.0 * S + 0.45 * span * math.cos(th)), y + 1.4 * S + 0.45 * span * math.sin(th), dz + 2.0 * S)
        wtip = (side * (3.0 * S + span * math.cos(th)), y + 1.4 * S + span * math.sin(th) * 0.95, dz - 1.0 - 2.0 * fold)
        back = (side * (3.0 * S + 0.6 * span * math.cos(th)), y + 1.4 * S + 0.6 * span * math.sin(th) + a["down"] * S,
                dz + a["back_dz"] * S * (1 - 0.4 * fold))
        root = (side * 2.2 * S, y + 0.2 * S, dz - 3.6 * S)
        P.cap(sh, elbow, 1.4 * S, 1.2 * S, pid, col, zb=0.2)
        P.cap(elbow, wtip, 1.2 * S, 0.8 * S, pid, col, zb=0.2)
        for u in (0.12, 0.3, 0.5, 0.7, 0.88):
            pt = tuple(wtip[i] + (back[i] - wtip[i]) * u for i in range(3))
            P.cap(sh, pt, 1.6 * S, 1.2 * S, pid, col, zb=0.18)
        P.cap(back, root, 1.4 * S, 1.3 * S, pid, col, zb=0.17)
        P.cap(sh, root, 1.6 * S, 1.4 * S, pid, col, zb=0.17)
        if a["fingers"] and fold < 0.5:              # as penas da ponta abertas
            for j in range(3):
                f0 = tuple(wtip[i] + (back[i] - wtip[i]) * (0.1 + 0.18 * j) for i in range(3))
                f1 = (f0[0] + side * 3.0 * S * math.cos(th), f0[1] + 3.0 * S * math.sin(th), f0[2] - 1.2 * j)
                P.cap(f0, f1, 1.0 * S, 0.6, pid, col, zb=0.19)
    for side, pid, col in ((-1.0, Q.PID_RR_LEG, LIGHT), (1.0, Q.PID_LR_LEG, DARK)):
        foot = (side * 1.6 * S, y - 5.4 * S, dz - 0.6 * S + (2.0 * S if kind == "attack" and 3 <= k <= 5 else 0.0))
        P.cap((side * 1.4 * S, y - 2.8 * S, dz - 0.4 * S), foot, 1.0 * S, 0.8 * S, pid, col, zb=0.1)
        if a["talon"]:
            for xo in (-0.8, 0.8):
                P.cap(foot, (foot[0] + xo * S, foot[1] - 0.8 * S, foot[2] + 1.4 * S), 0.8, 0.6, pid, col, zb=0.11)
    return P


# ---------------------------------------------------------------------------------------------- muitas patas
LEG_Z = (3.6, 1.6, -0.4, -2.4)            # onde cada perna sai do corpo da frente (z)
FOOT_Z = (12.0, 5.0, -3.6, -11.0)         # onde cada pé fica no chão (z)
FOOT_X = (9.0, 13.5, 14.0, 10.5)          # e o quanto se abre para o lado (as do meio mais abertas)


def patas(kind, k):
    ang = 2 * math.pi * k / 8
    y, dz, spread, rear_up, curl, stride, liftmax, front_up = 7.2, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0
    bob = 0.0
    if kind == "idle":
        bob = 0.5 * math.sin(ang)
        front_up = 0.6 * max(0.0, math.sin(2 * ang))
    elif kind == "move":
        stride, liftmax = 2.6, 2.4
        bob = 0.4 * abs(math.sin(ang))
    elif kind == "run":         # correria: passos mais longos e altos, o corpo baixo e adiantado
        stride, liftmax = 3.6, 3.4
        bob = 0.6 * abs(math.sin(ang)) - 0.6
        dz = 1.0
    elif kind == "attack":
        rear_up = [0.0, 0.5, 1.0, 1.0, 0.4, 0.2, 0.1, 0.0][k]
        dz = [0.0, -1.0, -1.6, 1.0, 3.0, 3.0, 1.4, 0.3][k]
        front_up = [0.0, 1.0, 1.6, 1.2, 0.2, 0.0, 0.2, 0.0][k]
    elif kind == "hurt":
        dz = [0.0, -2.0, -2.6, -2.0, -1.3, -0.7, -0.3, 0.0][k]
        spread = [1.0, 0.78, 0.74, 0.8, 0.88, 0.95, 0.98, 1.0][k]
        bob = [0, -1.0, -1.4, -1.0, -0.6, -0.3, -0.1, 0][k]
    elif kind == "death":
        f = [0.0, 0.08, 0.2, 0.4, 0.62, 0.84, 0.97, 1.0][k]
        curl = ease(f)
        bob = -3.2 * ease(f)
        dz = -0.6 * f
    y += bob
    P = Parts()
    ab = (0.0, y + 1.0 + 1.6 * rear_up * -0.6, dz - 5.6)
    P.ell(ab, (6.0, 5.0, 6.6), Q.PID_RUMP, LIGHT)
    ce = (0.0, y + 2.2 * rear_up, dz + 2.4)
    P.ell(ce, (4.6, 3.6, 4.8), Q.PID_HEAD, MID, zb=0.3)
    P.head_c = (ce[0], ce[1] + 0.6, ce[2] + 1.2)
    P.eyes = {0: [(-3, -1), (1, -1)], 1: [(-1, -1), (2, -1)], 2: [(2, -1)]}
    sets = {(-1, 0): 0, (1, 1): 0, (-1, 2): 0, (1, 3): 0}      # trípode alternado: grupo 0 e grupo 1
    for side, pf, pr, col in ((-1.0, Q.PID_RF_LEG, Q.PID_RR_LEG, LIGHT), (1.0, Q.PID_LF_LEG, Q.PID_LR_LEG, DARK)):
        for i in range(4):
            grp = sets.get((int(side), i), 1)
            ph = ang + (0.0 if grp == 0 else math.pi)
            fz = FOOT_Z[i] + stride * math.cos(ph)
            lift = liftmax * max(0.0, -math.sin(ph))       # a pata sobe quando vai para a frente e pisa quando volta
            hip = (side * 3.6, ce[1] + 0.2, dz + LEG_Z[i] + (ce[2] - dz - 2.4))
            fx = side * FOOT_X[i] * spread * (1 - 0.65 * curl)
            fy = GROUND + 0.6 + lift + (front_up * 6.0 + rear_up * 5.0 if i == 0 else 0.0) + 5.5 * curl
            foot = (fx, fy, dz + fz * (1 - 0.6 * curl) + (2.5 * rear_up if i == 0 else 0.0))
            knee = (side * (abs(hip[0]) + 0.62 * (abs(fx) - abs(hip[0]))), max(hip[1], fy) + 5.6 - 2.0 * curl,
                    hip[2] + 0.6 * (foot[2] - hip[2]))
            pid = pf if i < 2 else pr
            P.cap(hip, knee, 1.25, 1.05, pid, col, zb=0.12)
            P.cap(knee, foot, 1.05, 0.85, pid, col, zb=0.14)
    return P


# ---------------------------------------------------------------------------------------------- flutuante
def fantasma(kind, k):
    ang = 2 * math.pi * k / 8
    y, dz, s, arm_up, sq, lean, wave = 24.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0
    if kind == "idle":
        y += 1.3 * math.sin(ang)
    elif kind == "move":
        y += 0.8 * math.sin(2 * ang)
        lean, dz = 1.0, 0.6
        wave = 1.5
    elif kind == "run":         # disparada: bem inclinado, esticado, a barra voando para trás
        y += 0.6 * math.sin(2 * ang) - 0.5
        lean, dz, wave, sq = 2.0, 1.6, 2.4, 0.92
    elif kind == "attack":
        dz = [0.0, -1.4, -2.0, 0.8, 3.2, 3.2, 1.6, 0.4][k]
        arm_up = [0.0, 0.8, 1.0, 1.0, 0.6, 0.4, 0.2, 0.0][k]
        sq = [1.0, 1.06, 1.1, 0.92, 0.88, 0.9, 0.96, 1.0][k]
        lean = [0, -0.6, -0.8, 0.6, 1.4, 1.2, 0.6, 0][k]
    elif kind == "hurt":
        dz = [0.0, -2.2, -2.8, -2.2, -1.4, -0.8, -0.3, 0.0][k]
        sq = [1.0, 0.82, 0.8, 0.88, 0.95, 1.04, 1.02, 1.0][k]
        y += [0, 0.8, 0.6, 0.2, 0, 0, 0, 0][k]
    elif kind == "death":
        f = [0.0, 0.08, 0.2, 0.38, 0.58, 0.78, 0.92, 1.0][k]
        s = 1.0 - 0.55 * ease(f)
        y = 24.0 - 13.0 * ease(f)
        sq = 1.0 - 0.25 * f
    P = Parts()
    hc = (0.0, y + 2.0 * s * sq, dz + 0.4 * lean)
    P.ell(hc, (7.0 * s / math.sqrt(sq), 7.2 * s * sq, 6.4 * s / math.sqrt(sq)), Q.PID_HEAD, LIGHT, zb=0.3)
    P.head_c = (hc[0], hc[1] + 0.5 * s, hc[2] + 1.0 * s)
    prev = (0.0, y - 2.0 * s, dz)
    for i in range(3):          # a barra que desce do corpo, ondulando
        u = (i + 1) / 3
        sway = wave * 1.2 * s * u * math.sin(ang * 2 - 1.3 * u)
        c = (sway, y - (2.0 + 2.6 * (i + 1)) * s * sq, dz - (0.8 + 1.4 * lean) * (i + 1) * 0.6 * s)
        P.cap(prev, c, (6.4 - 0.5 * i) * s, (6.0 - 0.6 * i) * s, Q.PID_TAIL, MID, zb=0.1 + 0.02 * i)
        prev = c
    for j, xo in enumerate((-4.4, 0.0, 4.4)):     # a beira ondulada: três pontas
        ph = ang * 2 + 2.1 * j
        tip = (prev[0] + xo * s, prev[1] - (6.0 + 1.4 * math.sin(ph)) * s * sq, prev[2] - 0.6 * lean * s)
        P.cap((prev[0] + 0.6 * xo * s, prev[1] - 1.0 * s, prev[2]), tip, 2.6 * s, 1.2 * s, Q.PID_TAIL, MID, zb=0.12)
    for side, pid, col in ((-1.0, Q.PID_RF_LEG, LIGHT), (1.0, Q.PID_LF_LEG, DARK)):
        a = (side * 6.0 * s, y - 0.5 * s, dz + 1.0 * s)
        b = (side * (9.6 - 2.0 * arm_up) * s, y + (-3.0 + 7.5 * arm_up) * s, dz + (2.0 + 2.5 * arm_up) * s)
        P.cap(a, b, 2.3 * s, 2.0 * s, pid, col, zb=0.35)
    return P


def fantasma_grande(kind, k):
    """O fantasma de grande porte, do tamanho de um personagem da nb3-humanoid: cabeça, ombros e tronco, braços
    compridos com mãos e uma barra longa que afina até perto do chão, ondulando."""
    ang = 2 * math.pi * k / 8
    b, dz, s, arm_up, sq, lean, wave = 0.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0
    reach = 0.0
    if kind == "idle":
        b += 1.2 * math.sin(ang)
    elif kind == "move":
        b += 0.8 * math.sin(2 * ang)
        lean, dz, wave = 1.0, 0.8, 1.5
    elif kind == "run":
        b += 0.6 * math.sin(2 * ang) - 0.6
        lean, dz, wave, sq = 2.0, 2.0, 2.4, 0.94
    elif kind == "attack":
        dz = [0.0, -1.6, -2.4, 0.8, 3.6, 3.6, 1.8, 0.4][k]
        arm_up = [0.0, 0.8, 1.0, 0.6, 0.2, 0.2, 0.4, 0.0][k]
        reach = [0.0, 0.0, 0.0, 0.7, 1.0, 1.0, 0.5, 0.1][k]
        lean = [0, -0.8, -1.0, 0.6, 1.6, 1.4, 0.6, 0][k]
        sq = [1.0, 1.04, 1.06, 0.96, 0.94, 0.95, 0.98, 1.0][k]
    elif kind == "hurt":
        dz = [0.0, -2.6, -3.2, -2.6, -1.6, -0.9, -0.3, 0.0][k]
        sq = [1.0, 0.86, 0.84, 0.9, 0.96, 1.03, 1.01, 1.0][k]
        b += [0, 1.0, 0.8, 0.3, 0, 0, 0, 0][k]
        lean = [0, -1.2, -1.4, -1.0, -0.6, -0.3, -0.1, 0][k]
    elif kind == "death":
        f = [0.0, 0.08, 0.2, 0.38, 0.58, 0.78, 0.92, 1.0][k]
        s = 1.0 - 0.55 * ease(f)
        b = -4.0 * ease(f)          # some encolhendo quase no lugar (a caixa fica do tamanho do fantasma)
        sq = 1.0 - 0.2 * f
    P = Parts()
    P.foot_y = 57.0
    # na diagonal o segundo olho do mapa do original caía fora da cabeça: aqui ele fica à direita do primeiro, igual
    P.eye_preset = "fantasma_grande"
    Y = lambda v: b + v * s * sq          # alturas do corpo, encolhendo com s e sq
    tz = dz + 0.5 * lean * s
    chest = (0.0, Y(36.0), tz)
    P.ell(chest, (6.4 * s, 6.0 * s * sq, 5.0 * s), Q.PID_CHEST, LIGHT)
    hc = (0.0, Y(45.5), tz + 1.0 * lean * s)
    P.ell(hc, (6.0 * s, 6.2 * s * sq, 5.6 * s), Q.PID_HEAD, LIGHT, zb=0.35)
    P.head_c = (hc[0], hc[1] + 0.3 * s, hc[2] + 1.0 * s)
    prev = (0.0, Y(31.0), dz)
    for i in range(5):                        # a barra comprida que afina e ondula
        u = (i + 1) / 5
        sway = wave * 1.6 * s * u * math.sin(ang * 2 - 1.3 * u)
        c = (sway, Y(31.0 - 4.6 * (i + 1)), dz - (0.6 + 1.2 * lean) * (i + 1) * 0.5 * s)
        P.cap(prev, c, (6.6 - 0.2 * i) * s, (6.4 - 0.25 * i) * s, Q.PID_TAIL, MID, zb=0.1 + 0.02 * i)
        prev = c
    for j, xo in enumerate((-5.0, -1.7, 1.7, 5.0)):  # a beira em quatro pontas soltas
        ph = ang * 2 + 1.6 * j
        tip = (prev[0] + xo * s, prev[1] - (5.5 + 1.4 * math.sin(ph)) * s * sq, prev[2] - 0.6 * lean * s)
        P.cap((prev[0] + 0.6 * xo * s, prev[1] - 1.0 * s, prev[2]), tip, 2.4 * s, 1.1 * s, Q.PID_TAIL, MID, zb=0.12)
    for side, pid, col in ((-1.0, Q.PID_RF_LEG, LIGHT), (1.0, Q.PID_LF_LEG, DARK)):
        sh = (side * 6.2 * s, Y(38.5), tz + 0.5 * s)
        # braços de fantasma: soltos para a frente e um pouco abertos, as mãos caídas (sem o braço de gente ao lado
        # do corpo); no ataque sobem e avançam com as garras
        el = (side * (9.4 - 1.0 * reach) * s, Y(34.0 + 7.0 * arm_up), tz + (3.0 + 3.0 * reach + 2.0 * arm_up) * s)
        ha = (side * (10.4 - 3.0 * reach - 1.0 * arm_up) * s, Y(30.5 + 11.0 * arm_up + 6.0 * reach),
              tz + (6.5 + 6.0 * reach + 2.0 * arm_up) * s)
        P.cap(sh, el, 2.2 * s, 1.9 * s, pid, col, zb=0.36)
        P.cap(el, ha, 1.9 * s, 1.6 * s, pid, col, zb=0.37)
        P.ell(ha, (2.0 * s, 2.0 * s, 2.0 * s), pid, col, zb=0.38)
    return P


def slime(kind, k):
    ang = 2 * math.pi * k / 8
    sx, sy, y0, dz = 1.0, 1.0, 0.0, 0.0
    if kind == "idle":
        sy = 1.0 + 0.07 * math.sin(ang)
        sx = 1.0 / math.sqrt(sy)
    elif kind == "move":
        hop = [0.0, 0.0, 0.0, 2.6, 4.2, 2.6, 0.0, 0.0][k]
        sy = [0.8, 0.72, 1.18, 1.22, 1.08, 1.12, 0.78, 0.88][k]
        sx = 1.0 / math.sqrt(sy)
        y0, dz = hop, [0, 0, 0.3, 0.8, 1.0, 0.8, 0.3, 0][k]
    elif kind == "run":         # pulos longos e baixos, esticado para a frente
        hop = [0.0, 0.0, 2.6, 3.6, 2.6, 0.0, 0.0, 0.0][k]
        sy = [0.74, 1.12, 0.96, 0.92, 0.96, 0.8, 0.7, 0.82][k]
        sx = 1.0 / math.sqrt(sy)
        y0, dz = hop, [0, 0.6, 1.6, 2.2, 1.6, 0.6, 0, 0][k]
    elif kind == "attack":
        sy = [1.0, 0.78, 0.7, 1.15, 0.85, 0.82, 0.92, 1.0][k]
        sx = 1.0 / math.sqrt(sy)
        dz = [0.0, -1.0, -1.4, 1.2, 3.4, 3.2, 1.4, 0.3][k]
        y0 = [0, 0, 0, 1.6, 0.6, 0, 0, 0][k]
    elif kind == "hurt":
        sy = [1.0, 0.66, 0.7, 0.82, 0.94, 1.06, 1.02, 1.0][k]
        sx = 1.0 / math.sqrt(sy)
        dz = [0.0, -2.0, -2.6, -2.0, -1.3, -0.7, -0.3, 0.0][k]
    elif kind == "death":
        f = [0.0, 0.08, 0.2, 0.4, 0.62, 0.84, 0.97, 1.0][k]
        sy = 1.0 - 0.7 * ease(f)
        sx = 1.0 + 0.55 * ease(f)
    P = Parts()
    ry = 6.4 * sy
    c = (0.0, GROUND + ry + y0 - 0.4, dz)
    P.ell(c, (8.2 * sx, ry, 7.6 * sx), Q.PID_HEAD, LIGHT, zb=0.3)
    P.head_c = (0.0, c[1] + 0.8 * sy, dz + 1.8 * sx)
    P.ell((0.0, c[1] - 0.62 * ry, dz), (8.5 * sx, 0.42 * ry, 7.9 * sx), Q.PID_WAIST, MID, zb=0.05)   # a base
    return P


BUILDERS = {"voador": voador, "voador_passaro": lambda c, k: voador(c, k, "passaro"),
            "voador_gaviao": lambda c, k: voador(c, k, "gaviao"),
            "patas": patas, "flutuante": fantasma, "flutuante_grande": fantasma_grande, "flutuante_chao": slime}


def build_set(name):
    fn = BUILDERS[name]
    out = {}
    for d in ("SE", "S", "N", "E"):
        dnum, yaw = DIRS[d]
        out[f"pose_{d}"] = fn("idle", 0).render(dnum, yaw)
    for cyc in CYCLES[name]:
        for d in ("S", "E", "N"):
            dnum, yaw = DIRS[d]
            for k in range(8):
                out[f"{cyc}_{d}_{k}"] = fn(cyc, k).render(dnum, yaw)
    return out


def save_gif(frames, cycles, path, scale=4):
    pad = 4
    W = len(cycles) * (Q.CELL + pad) + pad
    H = 3 * (Q.CELL + pad) + pad
    shots = []
    for k in range(8):
        im = Image.new("RGBA", (W, H), (40, 38, 46, 255))
        for r, d in enumerate(("S", "E", "N")):
            for ci, c in enumerate(cycles):
                im.alpha_composite(frames[f"{c}_{d}_{k}"], (pad + ci * (Q.CELL + pad), pad + r * (Q.CELL + pad)))
        shots.append(im.convert("RGB").resize((W * scale, H * scale), Image.NEAREST))
    shots[0].save(path, save_all=True, append_images=shots[1:], duration=130, loop=0)
    print(f"prévia: {path}")


# Retoques à mão na caixa da carta, depois de pôr o boneco na caixa (rig.set_frame): {quadro: {"LxA": [[x, y, l, a,
# camada], ...]}}, aplicados em ordem. Na diagonal do fantasma grande, na caixa 40x64, o segundo olho fica onde o
# usuário o pôs (21/12): um bloco acima e um à direita de onde a escala o deixava, 2x2 como o primeiro.
RETOQUES = {"flutuante_grande": {"pose_SE": {"40x64": [[19, 13, 2, 2, "NEAR"], [20, 12, 2, 2, "LINE"]]}}}


def main():
    p = argparse.ArgumentParser(description="Bonecos por código: voador, muitas patas e flutuante (no ar e no chão)")
    p.add_argument("--body", required=True, choices=list(BUILDERS) + ["todos"])
    p.add_argument("--out", help="pasta onde gravar <corpo>.png e <corpo>.json (cards/bonecos na skill)")
    p.add_argument("--gif", help="prévia animada (com --body todos, uma por corpo: <gif>_<corpo>.gif)")
    a = p.parse_args()
    names = list(BUILDERS) if a.body == "todos" else [a.body]
    for n in names:
        frames = build_set(n)
        if a.out:
            Q.save_set(frames, a.out, body=n, preset=n, extra={"retoques": RETOQUES[n]} if n in RETOQUES else None)
        if a.gif:
            path = a.gif if len(names) == 1 else a.gif.replace(".gif", f"_{n}.gif")
            save_gif(frames, CYCLES[n], path)
    if not a.out and not a.gif:
        p.error("diga --out e/ou --gif")


if __name__ == "__main__":
    main()
