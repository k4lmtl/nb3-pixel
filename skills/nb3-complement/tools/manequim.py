"""
O manequim da nb3-complement: um boneco de gente articulado, desenhado por código, em qualquer pose.

O corpo, as cores, o desenho por elipsoides com profundidade, o contorno e as dobras vêm de
tools/build_mannequin_library.py do repositório nb3-pixel-character-craft
(https://github.com/cayden970207/nb3-pixel-character-craft), o mesmo código que desenhou os bonecos da
nb3-humanoid, licença MIT:

    Copyright (c) 2026 nb3-pixel-character-craft contributors

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

O que a nb3-complement acrescentou: a pose livre (tronco, cabeça, quadril, braços por ângulo ou pela mão, pernas pelo
pé, corpo sentado, ajoelhado ou deitado), as partes giradas em 3D, os olhos que seguem a cabeça e os objetos de mão.
Parado, em qualquer direção, ele sai igual ao da nb3-humanoid, pixel por pixel (comp.py doctor confere).

Coordenadas do corpo: x para a ESQUERDA do personagem, y para cima, z para a frente. O lado DIREITO dele (x < 0) é o
claro, o ESQUERDO é o escuro, a cabeça e a cintura são o cinza médio, como na nb3-humanoid.
"""

import math

import numpy as np
from PIL import Image

OUTLINE = (18, 18, 22, 255)
LEFT = (94, 98, 107, 255)
MID = (156, 160, 166, 255)
RIGHT = (216, 220, 227, 255)
PROP = (244, 246, 250, 255)         # o objeto de mão: quase branco, com contorno próprio
PROP_MID = (176, 180, 187, 255)     # a parte escura do objeto (o chá na xícara, o cabo)
PROP_TONES = {"claro": PROP, "medio": PROP_MID, "escuro": LEFT}

P_HEAD, P_CHEST, P_WAIST, P_RARM, P_LARM, P_RLEG, P_LLEG, P_PROP_R, P_PROP_L = 1, 2, 3, 4, 5, 6, 7, 20, 21
P_NECK = 8                          # só no heroic_128, que tem pescoço à mostra

# a câmera de cada vista e o giro do corpo em cada direção (os da nb3-humanoid)
PITCH = {"iso8": 0.4472, "topdown4": 0.50}
YAW = {"S": (0, 0.0), "SE": (1, 45.0), "E": (2, 90.0), "NE": (3, 135.0), "N": (4, 180.0),
       "NW": (5, 225.0), "W": (6, 270.0), "SW": (7, 315.0)}

BODIES = {
    "chibi_32": {
        "cell": 32, "foot_y": 27.0, "head_rx": 5.3, "head_ry": 4.9, "head_rz": 4.9, "head_y": 19.0, "neck_r": 0.0,
        "chest_rx": 3.7, "chest_ry": 2.9, "chest_rz": 3.1, "chest_y": 11.9, "waist_rx": 3.6, "waist_ry": 1.9,
        "waist_rz": 3.0, "waist_y": 9.1, "hip_y": 7.2, "hip_x": 1.95, "sh_y": 12.8, "sh_x": 3.9, "upper_arm": 2.8,
        "fore_arm": 2.6, "arm_ra": 1.55, "arm_rb": 1.4, "hand_r": 1.5, "leg_ra": 1.8, "leg_rb": 1.6, "foot_r": 1.6,
        "toe_len": 1.2, "ankle_y0": 1.65, "idle_stagger": 0.85, "crease_dz": 3.6, "eye_h": 2, "eye_w": 1,
        "eye_rel": {0: [(-2, 1), (2, 1)], 1: [(1, 1), (3, 0)], 2: [(3, 0)], 6: [(-3, 0)], 7: [(-1, 1), (-3, 0)]},
    },
    "cozy_48": {
        "cell": 48, "foot_y": 40.5, "head_rx": 6.8, "head_ry": 6.4, "head_rz": 6.3, "head_y": 27.6, "neck_r": 0.0,
        "chest_rx": 5.0, "chest_ry": 3.9, "chest_rz": 4.1, "chest_y": 17.8, "waist_rx": 4.8, "waist_ry": 2.6,
        "waist_rz": 4.0, "waist_y": 13.7, "hip_y": 10.7, "hip_x": 2.65, "sh_y": 19.2, "sh_x": 5.2, "upper_arm": 4.0,
        "fore_arm": 3.6, "arm_ra": 2.15, "arm_rb": 1.85, "hand_r": 1.95, "leg_ra": 2.55, "leg_rb": 2.2,
        "foot_r": 2.1, "toe_len": 1.75, "ankle_y0": 2.0, "idle_stagger": 1.25, "crease_dz": 2.7, "eye_h": 2,
        "eye_w": 1,
        "eye_rel": {0: [(-2, 1), (2, 1)], 1: [(1, 1), (4, 0)], 2: [(4, 0)], 6: [(-4, 0)], 7: [(-1, 1), (-4, 0)]},
    },
    "studio_64": {
        "cell": 64, "foot_y": 57.9, "head_rx": 9.25, "head_ry": 8.95, "head_rz": 8.85, "head_y": 50.1, "neck_r": 0.0,
        "chest_rx": 7.45, "chest_ry": 6.7, "chest_rz": 6.15, "chest_y": 33.8, "waist_rx": 7.1, "waist_ry": 4.4,
        "waist_rz": 5.95, "waist_y": 26.1, "hip_y": 20.8, "hip_x": 4.05, "sh_y": 36.4, "sh_x": 7.7,
        "upper_arm": 7.45, "fore_arm": 6.9, "arm_ra": 3.35, "arm_rb": 2.75, "hand_r": 2.9, "leg_ra": 3.9,
        "leg_rb": 3.3, "ankle_r": 2.7, "foot_r": 3.05, "toe_len": 3.1, "ankle_y0": 3.1, "idle_stagger": 2.1,
        "crease_dz": 2.5, "eye_h": 3, "eye_w": 2,
        "eye_rel": {0: [(-3, 1), (2, 1)], 1: [(1, 1), (5, 0)], 2: [(5, 0)], 6: [(-6, 0)], 7: [(-2, 1), (-6, 0)]},
    },
    # 3,7 cabeças, com pescoço e ombros caídos. "reta": de pé a perna fica reta, como nos bonecos deste formato na
    # nb3-humanoid (dobrada de leve, o site desenhava o personagem agachado). "folga": quanto as medidas de roupa, cabelo
    # e divisa crescem em relação ao studio_64 (emenda.py)
    "heroic_128": {
        "cell": 128, "foot_y": 110.0, "head_rx": 9.8, "head_ry": 11.0, "head_rz": 9.6, "head_y": 78.5, "neck_r": 3.8,
        "chest_rx": 8.3, "chest_ry": 9.8, "chest_rz": 6.0, "chest_y": 57.5, "waist_rx": 6.6, "waist_ry": 5.4,
        "waist_rz": 5.3, "waist_y": 44.5, "hip_y": 38.5, "hip_x": 4.7, "sh_y": 61.5, "sh_x": 9.0, "upper_arm": 12.6,
        "fore_arm": 11.8, "arm_ra": 3.05, "arm_rb": 2.5, "hand_r": 2.7, "leg_ra": 4.25, "leg_rb": 3.25,
        "ankle_r": 2.55, "foot_r": 3.05, "toe_len": 4.4, "ankle_y0": 3.4, "stance_x": 0.4, "idle_stagger": 0.0,
        "crease_dz": 2.6, "eye_h": 3, "eye_w": 2, "reta": True, "folga": 1.5,
        "eye_rel": {0: [(-4, 1), (2, 1)], 1: [(1, 1), (5, 0)], 2: [(6, 0)], 6: [(-7, 0)], 7: [(-2, 1), (-6, 0)]},
    },
}


# ------------------------------------------------------------------------------------------------ contas
def rx(deg):
    """Gira em torno do eixo x: positivo inclina o alto para a FRENTE."""
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def ry(deg):
    """Gira em torno do eixo vertical: positivo vira para a ESQUERDA do personagem."""
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rz(deg):
    """Gira em torno do eixo da frente: positivo inclina o alto para a ESQUERDA do personagem."""
    r = math.radians(-deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def unit(v, fallback=(0.0, 0.0, 1.0)):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else np.asarray(fallback, float)


def ik(a, b, l1, l2, pole, stretch=1.0):
    """Dois ossos de a até b, dobrando para o lado de pole. Se b está longe demais, os ossos esticam até `stretch`
    vezes (um exagero de desenho animado, que o boneco cabeçudo precisa para pôr a mão acima da cabeça); além disso a
    ponta para antes do alvo. Devolve (junta do meio, ponta, quanto faltou)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    dist = float(np.linalg.norm(d))
    full = l1 + l2
    if dist > full * 0.996:
        k = min(stretch, dist / (full * 0.996))
        l1, l2 = l1 * k, l2 * k
    reach = (l1 + l2) * 0.996
    miss = max(0.0, dist - reach)
    u = unit(d, (0, -1, 0))
    dd = max(min(dist, reach), abs(l1 - l2) + 0.5)
    end = a + u * dd
    cos_a = max(-1.0, min(1.0, (l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd)))
    sin_a = math.sqrt(max(0.0, 1 - cos_a * cos_a))
    pole = np.asarray(pole, float)
    side = pole - u * float(pole @ u)
    if np.linalg.norm(side) < 1e-3:
        side = np.array([0, 0, 1.0]) - u * u[2]
    side = unit(side, (1, 0, 0))
    return a + u * (l1 * cos_a) + side * (l1 * sin_a), end, miss


def leg_yz(hip, ankle, l1, l2):
    """A perna da nb3-humanoid: IK no plano de lado, joelho sempre para a frente (o parado sai igual ao dela)."""
    dy, dz = ankle[1] - hip[1], ankle[2] - hip[2]
    d = math.hypot(dy, dz)
    top = (l1 + l2) * 0.996
    if d > top and d > 1e-5:
        dy, dz = dy * top / d, dz * top / d
        ankle = (ankle[0], hip[1] + dy, hip[2] + dz)
        d = top
    d = max(d, abs(l1 - l2) + 0.5)
    cos_a = max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    uy, uz = dy / d, dz / d
    py, pz = uz, -uy
    if pz < 0.0:
        py, pz = -py, -pz
    knee = (0.5 * (hip[0] + ankle[0]), hip[1] + l1 * (uy * cos_a + py * sin_a), hip[2] + l1 * (uz * cos_a + pz * sin_a))
    return np.array(knee), np.array(ankle, float)


# ------------------------------------------------------------------------------------------------ desenho
# as inclinações em que uma reta de pixels tem todos os degraus iguais; mais deitada que 1/4, um objeto deste tamanho só
# teria um ou dois degraus, que parecem uma dobra: fica reta de vez
SLOPES = (0.0, 1 / 4.0, 1 / 3.0, 1 / 2.0, 2 / 3.0, 1.0)


class Canvas:
    """A tela com profundidade: partes em elipsoides e cápsulas, contorno fechado de 1 px e dobras entre as partes."""

    def __init__(self, body, pitch_sin, w=None, h=None):
        self.w = w or body["cell"]
        self.h = h or body["cell"]
        self.cx = self.w * 0.5
        self.foot_y = body["foot_y"] + (self.h - body["cell"])
        self.psin = pitch_sin
        self.pcos = math.sqrt(1.0 - pitch_sin * pitch_sin)
        self.body = body
        self.zbuf = np.full((self.h, self.w), -1e9, np.float32)
        self.pbuf = np.zeros((self.h, self.w), np.uint8)
        self.cbuf = np.zeros((self.h, self.w, 4), np.uint8)
        self.cut = False

    def project(self, p):
        return (self.cx + p[0], self.foot_y - p[1] * self.pcos + p[2] * self.psin, p[2] * self.pcos + p[1] * self.psin)

    def ellipsoid(self, center, radii, rot, pid, col, zb=0.0):
        """center no mundo; rot leva os eixos da parte para o mundo."""
        sx0, sy0, d0 = self.project(center)
        rmax = max(radii) + 2.0
        x0, x1 = int(math.floor(sx0 - rmax)), int(math.ceil(sx0 + rmax))
        y0, y1 = int(math.floor(sy0 - rmax)), int(math.ceil(sy0 + rmax))
        x0, x1, y0, y1 = max(1, x0), min(self.w - 2, x1), max(1, y0), min(self.h - 2, y1)
        if x0 > x1 or y0 > y1:
            self.cut = True
            return
        inv = 1.0 / np.asarray(radii, float) ** 2
        v = rot.T @ np.array([0.0, self.psin, self.pcos])          # a direção da câmera nos eixos da parte
        xs = np.arange(x0, x1 + 1) + 0.5 - sx0
        ys = np.arange(y0, y1 + 1) + 0.5 - sy0
        dx, dy = np.meshgrid(xs, ys)
        world = np.stack([dx, -dy * self.pcos, dy * self.psin], -1)
        o = world @ rot                                             # = rot.T @ cada ponto
        a = float((v * v * inv).sum())
        b = 2.0 * (o * v * inv).sum(-1)
        c = (o * o * inv).sum(-1) - 1.0
        disc = b * b - 4 * a * c
        hit = disc >= 0
        if not hit.any():
            return
        t = np.zeros_like(disc)
        t[hit] = (-b[hit] + np.sqrt(disc[hit])) / (2 * a)
        z = d0 + t + zb
        sub = self.zbuf[y0:y1 + 1, x0:x1 + 1]
        up = hit & (z > sub)
        sub[up] = z[up]
        self.pbuf[y0:y1 + 1, x0:x1 + 1][up] = pid
        self.cbuf[y0:y1 + 1, x0:x1 + 1][up] = col

    def capsule(self, a, b, ra, rb, pid, col, zb=0.0, steps=14):
        a, b = np.asarray(a, float), np.asarray(b, float)
        eye = np.eye(3)
        steps = max(steps, int(np.linalg.norm(b - a) / max(0.5, min(ra, rb))))
        for i in range(steps + 1):
            u = i / float(steps)
            r = ra + (rb - ra) * u
            self.ellipsoid(a + (b - a) * u, (r, r, r), eye, pid, col, zb)

    def rod(self, o, ax, pieces):
        """Um objeto comprido e fino (espada, cajado, vara): as peças ficam numa reta só, de degraus iguais e grossura
        constante. Em cápsulas soltas a borda arredondava cada trecho para um lado e a lâmina parecia torta.
        pieces são (tipo, l0, l1, raio0, raio1, pid, cor, zb). Devolve o desvio da reta: l -> (dx, dy) em pixels."""
        x0, y0, z0 = self.project(o)
        x1, y1, z1 = self.project(o + ax)
        vx, vy, vz = x1 - x0, y1 - y0, z1 - z0          # por bloco ao longo do objeto
        flip = abs(vy) > abs(vx)
        a, b = (vy, vx) if flip else (vx, vy)
        lo, hi = min(p[1] for p in pieces), max(p[2] for p in pieces)
        if abs(a) * (hi - lo) < 5:                      # aponta para a câmera: não há reta para acertar
            return None
        m = min(SLOPES, key=lambda k: abs(k - abs(b / a)))
        sm, sa = math.copysign(m, b / a), math.copysign(1.0, a)
        a0, b0 = (y0, x0) if flip else (x0, y0)
        for l0, l1, r0, r1, pid, col, zb in (p[1:] for p in pieces):
            t0, t1 = sorted((a0 + a * l0, a0 + a * l1))
            i0, i1 = int(math.floor(t0 + 0.5)), max(int(math.floor(t0 + 0.5)), int(math.floor(t1 + 0.5)) - 1)
            wide = max(1, int(round((r0 + r1) * math.hypot(1.0, m))))
            tip = i1 if sa > 0 else i0
            last = None
            for i in range(i0, i1 + 1):
                l = (i + 0.5 - a0) / a
                n = wide - 1 if wide > 1 and i == tip and r1 < 0.8 * r0 else wide
                k0 = int(math.floor(b0 - wide / 2.0 + 0.5)) + int(math.floor((i - int(math.floor(a0))) * sm + 0.5))
                z = z0 + vz * l + max(r0, r1) + zb
                if n < wide and sm * sa < 0:                        # a ponta afina pelo lado de fora da inclinação
                    k0 += 1
                ks = list(range(k0, k0 + n))
                if n == 1 and last is not None and last != k0:      # com 1 px, o degrau não pode abrir um buraco
                    ks.append(last)
                last = k0
                for k in ks:
                    x, y = (k, i) if flip else (i, k)
                    if not (1 <= x <= self.w - 2 and 1 <= y <= self.h - 2):
                        self.cut = True
                    elif z > self.zbuf[y, x]:
                        self.zbuf[y, x], self.pbuf[y, x], self.cbuf[y, x] = z, pid, col

        def off(l):
            d = a * l * sm - b * l
            return (d, 0.0) if flip else (0.0, d)
        return off

    def finish(self, dcode):
        """Contorno e dobras, como no original; o objeto de mão ganha contorno próprio por cima do corpo."""
        pb, zbuf = self.pbuf, self.zbuf
        roll = lambda a, s, ax: np.roll(a, s, ax)
        mask = pb > 0
        nb = sum(roll(mask, s, ax).astype(int) for s in (1, -1) for ax in (0, 1))
        spur = mask & (nb <= 1) & (pb < 20)
        pb[spur], self.cbuf[spur], zbuf[spur] = 0, 0, -1e9
        mask = pb > 0
        out = self.cbuf.copy()
        ring = (roll(mask, 1, 0) | roll(mask, -1, 0) | roll(mask, 1, 1) | roll(mask, -1, 1)) & ~mask
        crease = np.zeros_like(mask)
        thr = self.body["crease_dz"]
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            pn = roll(roll(pb, dy, 0), dx, 1)
            zn = roll(roll(zbuf, dy, 0), dx, 1)
            diff = mask & (pn > 0) & (pn != pb)
            cw = ((pb == P_CHEST) & (pn == P_WAIST)) | ((pb == P_WAIST) & (pn == P_CHEST)) | \
                ((pb == P_NECK) & (pn == P_CHEST)) | ((pb == P_CHEST) & (pn == P_NECK))
            chin = (pb != P_HEAD) & (pn == P_HEAD) & (dy == -1) & (zn > zbuf + 1.0)
            # o contorno do objeto fica no corpo, em volta dele (o objeto é pequeno demais para perder pixels)
            prop = (pb < 20) & (pn >= 20) & (zn > zbuf - 1.0)
            behind = (pb >= 20) & (pn < 20) & (zn > zbuf + 0.8)     # o objeto que passa atrás de um braço ou do corpo
            limb = diff & ~cw & (pn < 20) & (pb < 20) & (zn > zbuf + thr)
            crease |= (chin & (pb < 20)) | limb | (diff & prop) | (diff & behind & (zn > zbuf + thr))
        if dcode in (0, 4):         # de frente e de costas o braço claro some no peito claro: costuras do original
            cy = np.where(pb == P_CHEST)[0]
            if len(cy):
                cut = int(cy.min()) + max(1, int(round(2.0 * self.body["cell"] / 64.0)))
                torso = (pb == P_CHEST) | (pb == P_WAIST)
                arms = (pb == P_RARM) | (pb == P_LARM)
                yy = np.arange(self.h)[:, None]
                seams = np.zeros_like(mask)
                for s in (-1, 1):
                    seams |= torso & roll(arms, s, 1) & (yy >= cut) & ~crease & ~roll(crease, s, 1)
                crease |= seams
            rl = pb == P_RLEG
            seams = np.zeros_like(mask)
            for s in (-1, 1):
                seams |= (pb == P_LLEG) & roll(rl, s, 1) & ~crease & ~roll(crease, s, 1)
            crease |= seams
        dark = ring | crease
        cn = np.zeros(mask.shape, int)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    cn += roll(roll(dark, dy, 0), dx, 1).astype(int)
        crease &= cn >= 1
        out[crease] = OUTLINE
        out[ring] = OUTLINE
        edge = np.zeros_like(mask)
        edge[:2], edge[-2:], edge[:, :2], edge[:, -2:] = True, True, True, True
        if (mask & edge).any():
            self.cut = True
        return out


# ------------------------------------------------------------------------------------------------ esqueleto
# Tudo na pose está em blocos do studio_64 (o personagem parado tem 57 de altura) e em graus. Nos outros formatos
# as medidas das pernas seguem a perna deles, e as das mãos, o braço deles.
NEUTRAL = {
    "baixa": 0.0, "frente": 0.0, "lado": 0.0,                   # o quadril: desce, vai para a frente, vai para a esquerda
    "folego": 0.0,                                              # o peito e a barriga cheios de ar: quanto crescem à frente
    "ar": 0.0,                                                  # quanto o corpo todo sai do chão (pulo)
    "giro": 0.0, "deita": 0.0, "rola": 0.0, "tomba": 0.0,       # o corpo inteiro: vira; deita (-90 de costas, 90 de
                                                                # bruços); rola no próprio eixo; tomba para a esquerda
    "tronco": 0.0, "tronco_lado": 0.0, "tronco_gira": 0.0,      # o tronco: inclina para a frente, para o lado, torce
    "cabeca": 0.0, "cabeca_lado": 0.0, "cabeca_gira": 0.0,      # a cabeça: abaixa, tomba, vira (somam-se às do tronco)
    "pe_d": (0.0, 0.0, 0.0), "pe_e": (0.0, 0.0, 0.0),           # cada pé: para fora, para cima, para a frente
    "ponta_d": 0.0, "ponta_e": 0.0,                             # a ponta do pé: positiva para cima
    "joelho_d": 0.0, "joelho_e": 0.0,                           # o joelho para fora (0 = para a frente, 90 = de lado)
}
STANCE = 2.1        # parado, o pé esquerdo fica um pouco à frente do direito (o "idle" da nb3-humanoid)

# onde a mão pode ir: (parte em que o ponto fica preso, (fora, cima, frente) em blocos do studio_64 a partir do centro
# da parte, para onde o cotovelo aponta (fora, cima, frente))
HANDS = {
    "cintura": ("cintura", (8.6, 1.2, 2.2), (1.0, 0.1, -0.5)),        # mão no quadril, cotovelo aberto
    "barriga": ("cintura", (1.8, 3.0, 9.0), (0.9, -0.6, 0.0)),
    "peito": ("peito", (2.2, 0.0, 9.0), (0.9, -0.6, 0.0)),
    "juntas": ("peito", (1.0, 0.0, 12.0), (1.0, -0.3, 0.0)),          # as duas mãos juntas à frente do peito
    "ombro_oposto": ("peito", (-4.5, 1.5, 7.6), (0.7, -0.6, 0.3)),    # braço cruzado
    "queixo": ("cabeca", (1.8, -8.0, 9.6), (0.6, -1.0, 0.2)),
    "boca": ("cabeca", (2.4, -4.6, 11.2), (0.8, -0.8, 0.2)),
    "olhos": ("cabeca", (4.2, -0.4, 10.6), (1.0, -0.4, 0.2)),
    "testa": ("cabeca", (6.4, 3.6, 9.0), (1.0, 0.0, 0.0)),
    "orelha": ("cabeca", (11.2, -1.4, 2.4), (1.0, -0.6, 0.0)),
    "cabeca": ("cabeca", (6.4, 9.4, 1.0), (1.0, 0.0, 0.0)),
    "nuca": ("cabeca", (6.0, 0.0, -8.6), (1.0, 0.2, -0.2)),
    "frente": ("ombro", (-1.5, 0.0, 15.0), (0.4, -1.0, 0.0)),         # braço estendido, na altura do ombro
    "frente_baixo": ("ombro", (-1.5, -7.0, 12.0), (0.5, -1.0, -0.2)),
    "frente_alto": ("ombro", (-1.0, 9.0, 13.5), (0.5, -1.0, 0.0)),
    "fora": ("ombro", (15.0, 0.0, 2.0), (0.0, -1.0, -0.2)),           # braço aberto de lado
    "fora_baixo": ("ombro", (11.0, -9.0, 3.0), (0.2, -0.3, -1.0)),
    "fora_alto": ("ombro", (10.5, 13.0, 1.0), (0.6, -0.8, 0.0)),
    "aceno": ("ombro", (11.5, 11.0, 2.0), (0.5, -1.0, 0.0)),           # mão ao lado da cabeça, para acenar
    "acima": ("ombro", (3.0, 17.0, 0.5), (1.0, 0.0, 0.2)),            # braço levantado para o alto
    "acima_frente": ("ombro", (1.0, 17.0, 9.0), (1.0, -0.2, 0.0)),
    "tras": ("ombro", (3.0, -8.0, -10.0), (0.6, 0.2, -1.0)),
    "mesa": ("cintura", (3.6, 4.6, 12.0), (0.9, -0.4, -0.3)),         # apoiada numa mesa à frente
    "joelho": ("joelho", (0.0, 3.6, 1.6), (0.9, 0.0, -0.3)),
    "chao": ("chao", (3.0, 3.4, 13.0), (0.9, 0.2, 0.0)),              # a mão no chão à frente do pé
}
# "lado" (o braço solto) e os ângulos entram por fora desta lista; "outra" e "cabo" seguem a outra mão


class Pose:
    """Uma pose resolvida: as juntas no mundo (sem a direção), e o que faltou alcançar."""

    def __init__(self, body):
        self.body = body
        self.j = {}
        self.parts = []          # (tipo, dados...) para desenhar
        self.miss = {}
        self.props = []

    def low(self):
        return min(p[1][1] - max(p[2]) if p[0] == "e" else min(p[1][1] - p[3], p[2][1] - p[4]) for p in self.parts if p[0] != "r")


def scales(body):
    return body["hip_y"] / 20.8, (body["upper_arm"] + body["fore_arm"]) / 14.35, body["cell"] / 64.0


def _num(p, k):
    return float(p.get(k, NEUTRAL[k]))


def _vec(p, k):
    v = p.get(k, NEUTRAL[k])
    return [float(x) for x in v]


def solve(body, p):
    """Da pose (dict) às juntas. p traz os números de NEUTRAL e, em mao_d e mao_e, o alvo já resolvido por acoes.py:
    uma lista [(peso, alvo)], em que alvo é {"ang": (ergue, abre, cotovelo)} ou {"em": nome ou [x, y, z], "mais": (fora,
    cima, frente), "dobra": (fora, cima, frente)}."""
    kl, ka, kc = scales(body)
    out = Pose(body)
    hip = np.array([_num(p, "lado") * kl, body["hip_y"] - _num(p, "baixa") * kl, _num(p, "frente") * kl])
    lean, tilt, twist = _num(p, "tronco"), _num(p, "tronco_lado"), _num(p, "tronco_gira")
    T = rx(lean) @ rz(tilt) @ ry(twist)                   # o tronco em volta do quadril
    Tn = rx(lean) @ rz(tilt)
    at = lambda x, y, z=0.0, M=T: hip + M @ np.array([x, y - body["hip_y"], z], float)
    # respirar: a frente do peito e da barriga cresce, as costas ficam no lugar; menos de 1 px não se veria
    air = _num(p, "folego") * max(ka, 0.85)
    out.air = air
    chest = at(0, body["chest_y"], air * 0.35, Tn)
    waist = at(0, body["waist_y"], air * 0.5, Tn)
    # a cabeça sai do pescoço e só segue metade da inclinação do tronco; a própria soma por cima
    nod, roll, turn = _num(p, "cabeca"), _num(p, "cabeca_lado"), _num(p, "cabeca_gira")
    neck_y = body["head_y"] - body["head_ry"] * 0.92
    neck = at(0, neck_y, 0, Tn)
    Hd = ry(twist * 0.5 + turn) @ rx(lean * 0.45 + nod) @ rz(tilt * 0.5 + roll)
    # deitado, a cabeça é mais grossa que o tronco: ela sobe um pouco no pescoço, para o corpo encostar no chão com ela
    lay = max(-1.0, min(1.0, _num(p, "deita") / 90.0))
    head = neck + Hd @ np.array([0, body["head_ry"] * 0.92, 0.0]) - Tn @ np.array([0, 0, lay * (body["head_rz"] - body["chest_rz"])])
    out.j.update(quadril=hip, peito=chest, cintura=waist, cabeca=head, pescoco=neck)
    out.Hd = Hd
    # pernas
    rest = max(4.0, body["hip_y"] - body["ankle_y0"])
    l1, l2 = rest * 0.535, rest * 0.495
    legs = {}
    for side, s, tag in (("d", -1.0, "R"), ("e", 1.0, "L")):
        hx = hip + ry(-twist * 0.45) @ np.array([s * body["hip_x"], 0, 0])
        off = _vec(p, f"pe_{side}")
        stance = body["idle_stagger"] * (1 if side == "e" else -1) * (1 - abs(lay))     # deitado, os pés ficam lado a lado
        ankle0 = (s * (body["hip_x"] + body.get("stance_x", 0.3 * kc) + off[0] * kl), body["ankle_y0"] + off[1] * kl, stance + off[2] * kl)
        out_k = _num(p, f"joelho_{side}")
        if abs(ankle0[0] - hx[0]) < 1.5 * kl and abs(out_k) < 1:
            knee, ankle = leg_yz(hx, ankle0, l1, l2)
        else:
            r = math.radians(out_k)
            knee, ankle, miss = ik(hx, ankle0, l1, l2, (s * math.sin(r), 0.15, math.cos(r)))
            if miss > 1.5 * kl:
                out.miss[f"pe_{side}"] = miss / kl
        if body.get("reta"):                    # quase esticada, a perna é uma reta; o joelho só dobra quando o corpo desce
            line = hx + (ankle - hx) * (l1 / (l1 + l2))
            slack = 1.0 - float(np.linalg.norm(ankle - hx)) / rest
            knee = line + (knee - line) * max(0.0, min(1.0, (slack - 0.015) / 0.125))
        tp = math.radians(_num(p, f"ponta_{side}"))
        yaw_foot = math.radians(out_k * 0.45) * s
        fwd = body["toe_len"] * math.cos(tp)
        toe = ankle + np.array([fwd * math.sin(yaw_foot), -0.35 + body["toe_len"] * math.sin(tp), fwd * math.cos(yaw_foot)])
        if _vec(p, f"pe_{side}")[1] >= 0 and abs(_num(p, "deita")) < 1:
            toe[1] = max(body["ankle_y0"] - 0.35, toe[1])
        legs[side] = (hx, knee, ankle, toe)
        out.j[f"joelho_{side}"], out.j[f"pe_{side}"] = knee, ankle
    out.legs = legs
    # braços
    arms = {}
    done = {}
    order = ("d", "e")
    if any(isinstance(t.get("em"), str) and t["em"].startswith(("outra", "cabo")) for _, t in p.get("mao_d", [])):
        order = ("e", "d")
    for side in order:
        s = -1.0 if side == "d" else 1.0
        sh = at(s * body["sh_x"], body["sh_y"])
        tg = p.get(f"mao_{side}") or [(1.0, {"ang": None})]
        pts, poles = [], []
        only_ang = all("ang" in t for _, t in tg)
        if only_ang:
            ang = np.zeros(3)
            for w, t in tg:
                ang += w * np.asarray(t["ang"] if t["ang"] is not None else (-5.0 if side == "e" else 5.0, 0.0, 16.0), float)
            el, hand = arm_angles(body, sh, s, ang, lean, twist, kc)
            arms[side] = (sh, el, hand)
        else:
            for w, t in tg:
                if "ang" in t:
                    ang = t["ang"] if t["ang"] is not None else (-5.0 if side == "e" else 5.0, 0.0, 16.0)
                    el, hand = arm_angles(body, sh, s, np.asarray(ang, float), lean, twist, kc)
                    pts.append((w, hand))
                    poles.append((w, unit(el - 0.5 * (sh + hand), (s, 0, -1))))
                else:
                    pt, pole = hand_point(body, out, p, side, t, sh, T, Tn, Hd, ka, kl, done)
                    pts.append((w, pt))
                    poles.append((w, unit(pole)))
            goal = sum(w * q for w, q in pts)
            pole = sum(w * q for w, q in poles)
            up = goal[1] - sh[1]
            if up > 4 * ka:                     # o ombro sobe um pouco com o braço para o alto
                sh = sh + np.array([0, min(2.2 * ka, (up - 4 * ka) * 0.25), 0])
            el, hand, miss = ik(sh, goal, body["upper_arm"], body["fore_arm"], pole, 1.30)
            if miss > 1.6 * ka:
                out.miss[f"mao_{side}"] = miss / ka
            arms[side] = (sh, el, hand)
        done[side] = arms[side]
        out.j[f"ombro_{side}"], out.j[f"cotovelo_{side}"], out.j[f"mao_{side}"] = arms[side]
    # as partes, na ordem do original
    e, c = "e", "c"
    out.parts += [
        (e, chest, (body["chest_rx"], body["chest_ry"], body["chest_rz"] + air * 0.35), Tn, P_CHEST, RIGHT, 0.0),
        (e, waist, (body["waist_rx"], body["waist_ry"], body["waist_rz"] + air * 0.5), Tn, P_WAIST, MID, 0.06),
        (e, head, (body["head_rx"], body["head_ry"], body["head_rz"]), Hd, P_HEAD, MID, 0.45)]
    if body["neck_r"] > 0:
        trap = at(0, body["sh_y"] + 2.2, 0, Tn)
        nk = at(0, body["head_y"] - body["head_ry"] + 0.4, 0, Tn)
        out.parts += [(e, trap, (body["chest_rx"] * 0.88, 3.6, body["chest_rz"] * 0.85), Tn, P_CHEST, RIGHT, 0.04),
                      (e, nk, (body["neck_r"], 3.4, body["neck_r"]), Tn, P_NECK, RIGHT, 0.08)]
    ar = body.get("ankle_r", body["foot_r"])
    for side, pid, col in (("d", P_RLEG, RIGHT), ("e", P_LLEG, LEFT)):
        h, k, a, t = legs[side]
        out.parts += [(c, h, k, body["leg_ra"], body["leg_rb"], pid, col, 0.0),
                      (c, k, a, body["leg_rb"], ar, pid, col, 0.0),
                      (c, a, t, body["foot_r"], body["foot_r"] * 0.88, pid, col, 0.0)]
    for side, pid, col in (("d", P_RARM, RIGHT), ("e", P_LARM, LEFT)):
        sh, el, hand = arms[side]
        out.parts += [(c, sh, el, body["arm_ra"], body["arm_rb"], pid, col, 0.18),
                      (c, el, hand, body["arm_rb"], body["hand_r"], pid, col, 0.22)]
    for side, pid in (("d", P_PROP_R), ("e", P_PROP_L)):
        if p.get(f"objeto_{side}"):
            add_prop(out, p, side, arms[side], pid, ka)
    # o corpo inteiro: rola, deita, tomba, vira; e assenta no chão
    M = ry(_num(p, "giro")) @ rz(_num(p, "tomba")) @ rx(_num(p, "deita")) @ ry(_num(p, "rola"))
    if not np.allclose(M, np.eye(3)):
        move(out, M, hip)
    low = min_body(out)
    floor = 0.05 * kc
    lift = _num(p, "ar") * kl
    dy = lift + (floor - low if abs(low - floor) > 0.45 * kc else 0.0)
    if dy:
        shift(out, np.array([0, dy, 0]))
    return out


def arm_angles(body, sh, s, ang, lean, twist, kc):
    """O braço pelos ângulos: ergue (0 solto, 90 à frente, 180 para o alto, negativo para trás), abre (para fora) e
    cotovelo (quanto dobra)."""
    r1 = math.radians(ang[0] + lean * 0.30)
    r2 = r1 + math.radians(ang[2])
    R = ry(twist) @ rz(s * -ang[1]) if (abs(ang[1]) > 0.01 or abs(twist) > 0.01) else np.eye(3)
    up = np.array([s * 0.45 * kc, -body["upper_arm"] * math.cos(r1), body["upper_arm"] * math.sin(r1)])
    lo = np.array([s * 0.15 * kc, -body["fore_arm"] * math.cos(r2), body["fore_arm"] * math.sin(r2)])
    el = sh + R @ up
    return el, el + R @ lo


def hand_point(body, out, p, side, t, sh, T, Tn, Hd, ka, kl, done):
    s = -1.0 if side == "d" else 1.0
    where = t["em"]
    more = np.asarray(t.get("mais", (0, 0, 0)), float) * ka
    more = np.array([s * more[0], more[1], more[2]])
    bend = t.get("dobra")
    if isinstance(where, str) and where in HANDS:
        part, off, pole = HANDS[where]
        off = np.array([s * off[0], off[1], off[2]], float)
        pole = np.asarray(bend or pole, float)
        pole = np.array([s * pole[0], pole[1], pole[2]])
        if part == "cabeca":
            # o ponto fica na superfície da cabeça deste formato
            k = np.array([body["head_rx"] / 9.25, body["head_ry"] / 8.95, body["head_rz"] / 8.85])
            return out.j["cabeca"] + Hd @ (off * k) + more, pole
        if part == "peito":
            k = np.array([body["chest_rx"] / 7.45, body["chest_ry"] / 6.7, body["chest_rz"] / 6.15])
            return out.j["peito"] + T @ (off * k + np.array([0, 0, out.air * 0.35])) + more, T @ pole
        if part == "cintura":
            k = np.array([body["waist_rx"] / 7.1, body["waist_ry"] / 4.4, body["waist_rz"] / 5.95])
            return out.j["cintura"] + T @ (off * k + np.array([0, 0, out.air * 0.5])) + more, T @ pole
        if part == "ombro":
            # o braço aponta no mundo, girado com o tronco mas sem inclinar com ele
            return sh + ry(_num(p, "tronco_gira")) @ (off * ka) + more, pole
        if part == "joelho":
            return out.j[f"joelho_{side}"] + off * kl + more, pole
        if part == "chao":
            f = out.j["pe_e" if side == "e" else "pe_d"]
            return np.array([sh[0] * 0.6 + off[0] * 0.4, off[1] * ka, max(f[2], sh[2]) + off[2] * 0.55 * ka]) + more, pole
    if isinstance(where, str):
        other = "e" if side == "d" else "d"
        if other not in done:
            raise SystemExit("as duas mãos não podem seguir uma à outra: só uma usa 'outra' ou 'cabo'")
        pole = np.asarray(bend or (0.8, -0.6, 0.0), float)
        pole = np.array([s * pole[0], pole[1], pole[2]])
        h = done[other][2]
        if where == "outra":
            return h + np.array([s * 1.6 * ka, 0, 0]) + more, pole
        axis = prop_axis(p, other, done[other])
        return h + axis * float(t.get("no_cabo", 6.0)) * ka + more, pole
    pole = np.asarray(bend or (0.7, -0.8, 0.0), float)
    return out.j["peito"] + T @ (np.array([s * where[0], where[1], where[2]], float) * ka) + more, np.array([s * pole[0], pole[1], pole[2]])


def min_body(out):
    low = 1e9
    for q in out.parts:
        if q[0] == "e":
            _, ctr, r, M = q[:4]
            low = min(low, ctr[1] - math.sqrt(float(((M[1] * np.asarray(r)) ** 2).sum())))
        elif q[0] == "c" and q[5] < 20:
            low = min(low, q[1][1] - q[3], q[2][1] - q[4])
    return low


def move(out, M, pivot):
    f = lambda q: pivot + M @ (q - pivot)
    out.j = {k: f(v) for k, v in out.j.items()}
    out.Hd = M @ out.Hd
    def part(q):
        if q[0] == "r":
            return ("r", f(q[1]), M @ q[2], q[3], [(l, part(x), t) for l, x, t in q[4]])
        return (q[0], f(q[1]), q[2], M @ q[3]) + q[4:] if q[0] == "e" else (q[0], f(q[1]), f(q[2])) + q[3:]
    out.parts = [part(q) for q in out.parts]


def shift(out, d):
    out.j = {k: v + d for k, v in out.j.items()}
    def part(q):
        if q[0] == "r":
            return ("r", q[1] + d, q[2], q[3], [(l, part(x), t) for l, x, t in q[4]])
        return (q[0], q[1] + d) + q[2:] if q[0] == "e" else (q[0], q[1] + d, q[2] + d) + q[3:]
    out.parts = [part(q) for q in out.parts]


# ------------------------------------------------------------------------------------------------ objetos de mão
# Cada objeto é uma lista de peças ao longo do eixo do objeto (l = distância da mão, em blocos do studio_64):
#   ("cabo", l0, l1, r0, r1, tom)               uma haste do ponto l0 ao l1
#   ("bola", l, (r_eixo, r_lado, r_frente), tom)    um volume no ponto l
#   ("trave", l, meio, r, tom)                  uma travessa no ponto l, de lado a lado do eixo, no plano da frente
# "eixo": o ângulo de sempre (ergue, abre): 0 para baixo, 90 à frente, 180 para cima; None segue o antebraço.
PROPS = {
    "xicara": {"en": "a small tea cup", "eixo": (180, 0), "pecas": [("cabo", -0.4, 1.6, 1.7, 2.2, "claro"), ("bola", 3.1, (1.3, 1.9, 1.9), "medio")], "fora": 1.8},
    "tigela": {"en": "a small bowl", "eixo": (180, 0), "pecas": [("cabo", -0.6, 0.6, 1.8, 2.6, "claro"), ("bola", 1.2, (2.0, 4.2, 4.2), "claro"), ("bola", 2.6, (1.3, 3.2, 3.2), "medio")], "fora": 2.4},
    "colher": {"en": "a spoon", "eixo": (40, 0), "pecas": [("cabo", -1.0, 5.6, 0.75, 0.75, "medio"), ("bola", 7.0, (2.0, 1.7, 1.5), "claro")]},
    "garrafa": {"en": "a small bottle", "eixo": (180, 0), "pecas": [("cabo", -1.5, 3.6, 2.1, 2.1, "claro"), ("cabo", 3.6, 7.0, 1.2, 1.0, "medio")], "fora": 1.2},
    "comida": {"en": "a small piece of food", "eixo": (180, 0), "pecas": [("bola", 2.2, (2.4, 2.6, 2.4), "claro")], "fora": 1.2},
    "espeto": {"en": "a snack on a skewer", "eixo": (160, 0), "pecas": [("cabo", -1, 9, 0.6, 0.6, "medio"), ("bola", 5, (1.8, 1.8, 1.8), "claro"), ("bola", 8.4, (1.8, 1.8, 1.8), "claro")]},
    "livro": {"en": "an open book", "eixo": (150, 0), "pecas": [("placa", 2.6, (4.6, 6.2, 1.0), "claro")], "fora": -3.0},
    "papel": {"en": "a sheet of paper", "eixo": (160, 0), "pecas": [("placa", 3.6, (4.4, 3.2, 0.7), "claro")]},
    "celular": {"en": "a small phone", "eixo": (170, 0), "pecas": [("placa", 2.8, (3.2, 1.9, 0.8), "claro")]},
    "lanterna": {"en": "a flashlight (switched on or off, NO light beam drawn)", "eixo": (90, 0), "pecas": [("cabo", -1.0, 5.0, 1.2, 1.2, "medio"), ("cabo", 5.0, 7.4, 1.7, 2.1, "claro")]},
    "vela": {"en": "a lit candle", "eixo": (180, 0), "pecas": [("cabo", 0, 5.4, 1.2, 1.2, "claro"), ("bola", 7.4, (1.4, 0.8, 0.8), "medio")]},
    "lampiao": {"en": "a hand lantern hanging from the hand", "eixo": (0, 0), "pecas": [("cabo", 1.5, 3.6, 0.7, 0.7, "medio"), ("cabo", 4.6, 8.6, 2.4, 2.4, "claro")]},
    "espada": {"en": "a one-handed sword", "eixo": (150, 0), "pecas": [("cabo", -3.4, 2.2, 0.9, 0.9, "escuro"), ("trave", 2.8, 2.6, 0.9, "medio"), ("cabo", 3.6, 20.0, 1.35, 0.8, "claro")]},
    "adaga": {"en": "a dagger", "eixo": (150, 0), "pecas": [("cabo", -2.2, 1.6, 0.8, 0.8, "escuro"), ("trave", 2.2, 1.8, 0.8, "medio"), ("cabo", 3.0, 9.0, 1.1, 0.7, "claro")]},
    "cajado": {"en": "a long wooden staff", "eixo": (180, 0), "pecas": [("cabo", -16, 16, 0.95, 0.95, "medio"), ("bola", 17.5, (2.2, 2.2, 2.2), "claro")]},
    "varinha": {"en": "a short magic wand", "eixo": (130, 0), "pecas": [("cabo", -1.5, 8.0, 0.8, 0.7, "claro")]},
    "machado": {"en": "a wood axe", "eixo": (150, 0), "pecas": [("cabo", -6, 13, 0.95, 0.95, "medio"), ("placa_f", 11.5, (3.0, 1.0, 3.2), "claro", 2.6)]},
    "picareta": {"en": "a pickaxe", "eixo": (150, 0), "pecas": [("cabo", -6, 13, 0.95, 0.95, "medio"), ("trave_f", 13.2, 6.4, 1.2, "claro")]},
    "enxada": {"en": "a hoe", "eixo": (150, 0), "pecas": [("cabo", -7, 15, 0.9, 0.9, "medio"), ("cabo_f", 15.0, 4.8, 1.3, "claro")]},
    "martelo": {"en": "a hammer", "eixo": (150, 0), "pecas": [("cabo", -3, 7, 0.9, 0.9, "medio"), ("trave_f", 8.2, 2.9, 1.7, "claro")]},
    "vassoura": {"en": "a broom", "eixo": (20, 0), "pecas": [("cabo", -11, 15, 0.8, 0.8, "medio"), ("cabo", 15, 21, 1.5, 3.4, "claro")]},
    "vara": {"en": "a fishing rod", "eixo": (125, 0), "pecas": [("cabo", -4, 3, 1.0, 1.0, "medio"), ("cabo", 3, 25, 0.75, 0.6, "claro")]},
    "regador": {"en": "a watering can", "eixo": (90, 0), "pecas": [("bola", 1.5, (3.4, 3.0, 3.4), "claro"), ("cabo", 3.5, 9.5, 0.9, 1.3, "claro")]},
    "flauta": {"en": "a flute", "eixo": (90, 90), "pecas": [("cabo", -5, 11, 0.9, 0.9, "claro")]},
    "bola": {"en": "a small ball", "eixo": (180, 0), "pecas": [("bola", 2.4, (2.8, 2.8, 2.8), "claro")], "fora": 0.8},
    "caixa": {"en": "a small wooden box carried in front of the body", "eixo": (180, 0), "pecas": [("bola", 3.2, (4.6, 6.4, 4.6), "claro")], "fora": -4.4},
    "chave": {"en": "a key", "eixo": (90, 0), "pecas": [("cabo", 0, 6, 0.7, 0.7, "claro"), ("bola", 6.4, (1.3, 1.5, 1.3), "claro")]},
    "escudo": {"en": "a round shield", "eixo": (180, 0), "pecas": [("placa_f", 0, (6.6, 6.0, 1.4), "claro", 2.8)]},
}


def prop_spec(p, side):
    o = p[f"objeto_{side}"]
    if isinstance(o, dict):
        return o
    if o not in PROPS:
        raise SystemExit(f"objeto '{o}' não existe: {', '.join(PROPS)}; ou descreva um com {{\"en\", \"eixo\", \"pecas\"}}")
    return PROPS[o]


def prop_axis(p, side, arm):
    s = -1.0 if side == "d" else 1.0
    ang = p.get(f"eixo_{side}")
    if ang is None:
        ang = prop_spec(p, side).get("eixo")
    if ang is None:
        return unit(arm[2] - arm[1])
    r = math.radians(ang[0])
    v = np.array([0.0, -math.cos(r), math.sin(r)])
    return ry(_num(p, "tronco_gira")) @ ry(s * ang[1]) @ v


def add_prop(out, p, side, arm, pid, ka):
    s = -1.0 if side == "d" else 1.0
    spec = prop_spec(p, side)
    ax = prop_axis(p, side, arm)
    lat = unit(np.cross(ax, (0, 0, 1.0)) if abs(ax[2]) < 0.9 else np.cross(ax, (0, 1.0, 0)))
    if lat[0] < 0:
        lat = -lat
    fr = unit(np.cross(lat, ax))
    if fr[2] < -0.2 or (abs(fr[2]) <= 0.2 and fr[1] > 0):
        fr = -fr
    B = np.stack([ax, lat, fr], 1)              # os eixos do objeto: ao longo, de lado, para a frente
    # os volumes (xícara, tigela) ficam à frente da mão, para não sumirem dentro dela
    o = arm[2] + np.array([0, 0, 1.0]) * abs(spec.get("fora", 0.0)) * ka
    if spec.get("fora", 0.0) < 0:               # carregado com as duas mãos: no meio do corpo
        o = np.array([out.j["peito"][0], o[1], o[2]])
    col = lambda t: PROP_TONES[t]
    thin = [q for q in spec["pecas"] if q[0] == "cabo" and max(q[3], q[4]) <= 1.5]
    n0 = len(out.parts)
    long = bool(thin) and max(q[2] for q in thin) - min(q[1] for q in thin) >= 8
    ls = []                                     # onde cada peça está ao longo do objeto
    for q in spec["pecas"]:
        kind = q[0]
        ls.append((q[1] + q[2]) / 2.0 * ka if kind == "cabo" else q[1] * ka)
        if kind == "cabo":
            _, l0, l1, r0, r1, t = q
            out.parts.append(("c", o + ax * l0 * ka, o + ax * l1 * ka, r0 * ka, r1 * ka, pid, col(t), 0.5))
        elif kind in ("bola", "placa"):
            _, l, r, t = q
            out.parts.append(("e", o + ax * l * ka, tuple(v * ka for v in r), B, pid, col(t), 0.5))
        elif kind == "placa_f":
            _, l, r, t, f = q
            out.parts.append(("e", o + ax * l * ka + fr * f * ka, tuple(v * ka for v in r), B, pid, col(t), 0.5))
        elif kind in ("trave", "trave_f"):
            _, l, half, r, t = q
            v = lat if kind == "trave" else fr
            out.parts.append(("c", o + ax * l * ka - v * half * ka, o + ax * l * ka + v * half * ka, r * ka, r * ka, pid, col(t), 0.5))
        elif kind == "cabo_f":
            _, l, size, r, t = q
            out.parts.append(("c", o + ax * l * ka, o + ax * l * ka + fr * size * ka, r * ka, r * ka, pid, col(t), 0.5))
        else:
            raise SystemExit(f"peça de objeto que não existe: {kind}")
    if long:                                    # vira um objeto só: a reta e o que está preso nela
        parts = out.parts[n0:]
        del out.parts[n0:]
        rods = [("cabo", q[1] * ka, q[2] * ka, q[3] * ka, q[4] * ka, pid, col(q[5]), 0.5) for q in thin]
        out.parts.append(("r", o, ax, rods, [(l, x, q in thin) for l, x, q in zip(ls, parts, spec["pecas"])]))


# ------------------------------------------------------------------------------------------------ quadro
def draw_parts(body, pose, d, view="iso8", w=None, h=None, dx=0, dy=0):
    """As partes da pose desenhadas na tela com profundidade, antes do contorno. pbuf diz de que parte é cada pixel."""
    dcode, yaw = YAW[d]
    pitch = PITCH["topdown4" if view == "topdown4" else "iso8"]
    cv = Canvas(body, pitch, w, h)
    cv.cx += dx
    cv.foot_y += dy
    Y = ry(yaw)
    def draw(q):
        if q[0] == "e":
            _, c, r, M, pid, col, zb = q
            cv.ellipsoid(Y @ c, r, Y @ M, pid, col, zb)
        else:
            _, a, b, ra, rb, pid, col, zb = q
            cv.capsule(Y @ a, Y @ b, ra, rb, pid, col, zb)

    for q in pose.parts:
        if q[0] != "r":
            draw(q)
            continue
        off = cv.rod(Y @ q[1], Y @ q[2], q[3])
        for l, x, thin in q[4]:
            if off is None:
                draw(x)
            elif not thin:                      # a guarda, a lâmina do machado: acompanham a reta
                ddx, ddy = off(l)
                cv.cx, cv.foot_y = cv.cx + ddx, cv.foot_y + ddy
                size = float(np.linalg.norm(x[2] - x[1])) if x[0] == "c" else 0.0
                if size < 8 or cv.rod(Y @ ((x[1] + x[2]) / 2), Y @ ((x[2] - x[1]) / size),
                                      [("cabo", -size / 2, size / 2, x[3], x[4], x[5], x[6], x[7])]) is None:
                    draw(x)
                cv.cx, cv.foot_y = cv.cx - ddx, cv.foot_y - ddy
    return cv, dcode, yaw


def render(body, pose, d, view="iso8", w=None, h=None, dx=0, dy=0):
    """O quadro RGBA de uma pose resolvida numa direção. Devolve (imagem, encostou na borda)."""
    cv, dcode, yaw = draw_parts(body, pose, d, view, w, h, dx, dy)
    out = cv.finish(dcode)
    eyes(cv, out, body, pose, yaw)
    return Image.fromarray(out, "RGBA"), cv.cut


def eyes(cv, out, body, pose, yaw):
    """Os olhos: com a cabeça de pé, o mapa de olhos do original na direção mais perto da que ela olha, deslocado com a
    inclinação; com a cabeça muito inclinada ou deitada, dois pontos na superfície dela."""
    mode = getattr(pose, "olhos", "abertos")
    if mode == "sem":
        return
    H = ry(yaw) @ pose.Hd
    c = ry(yaw) @ pose.j["cabeca"]
    fwd, up = H[:, 2], H[:, 1]
    cam = np.array([0, cv.psin, cv.pcos])
    sx, sy, _ = cv.project(c)
    hx, hy = int(round(sx - 0.5)), int(round(sy - 0.5))
    ew, eh = body["eye_w"], body["eye_h"]
    spots = []
    level = up[1] > math.cos(math.radians(32))
    if level:
        look = math.degrees(math.atan2(fwd[0], fwd[2])) % 360
        k = int(round(look / 45.0)) % 8
        rel = body["eye_rel"].get(k)
        if not rel:
            return
        near = ry(k * 45.0)
        ref = np.array([0, -0.08 * body["head_ry"], body["head_rz"]])
        p1, p0 = cv.project(H @ ref), cv.project(near @ ref)
        ddx, ddy = int(round(p1[0] - p0[0])), int(round(p1[1] - p0[1]))
        spots = [(hx + ex + ddx, hy + ey + ddy) for ex, ey in rel]
    else:
        for s in (-1, 1):
            q = np.array([s * 0.34 * body["head_rx"], -0.05 * body["head_ry"], 0.93 * body["head_rz"]])
            n = H @ unit(q)
            if n @ cam < 0.12:
                continue
            x, y, _ = cv.project(c + H @ q)
            if mode == "fechados":              # o traço do olho fechado gira com a cabeça: vai de um lado ao outro do rosto
                ax = H[:, 0]
                v = np.array([ax[0], -ax[1] * cv.pcos + ax[2] * cv.psin])
                v = v / max(1e-6, float(np.abs(v).max()))
                for i in range(ew + 1):
                    k = i - ew / 2.0
                    px, py = int(math.floor(x + k * v[0])), int(math.floor(y + k * v[1]))
                    if 1 <= px < cv.w - 1 and 1 <= py < cv.h - 1 and cv.pbuf[py, px] == P_HEAD:
                        out[py, px] = OUTLINE
                continue
            spots.append((int(round(x - ew / 2)), int(round(y - eh / 2))))
    for x, y in spots:
        w, h, yy = (ew, eh, y) if mode != "fechados" else (ew + 1, 1, y + eh - 1)
        if not (1 <= x < cv.w - w - 1 and 1 <= yy < cv.h - h - 1):
            continue
        if (cv.pbuf[yy:yy + h, x:x + w] == P_HEAD).all():
            out[yy:yy + h, x:x + w] = OUTLINE
        elif mode != "fechados" and (cv.pbuf[yy:yy + h, x:x + 1] == P_HEAD).all():     # o olho na beira do rosto
            out[yy:yy + h, x:x + 1] = OUTLINE
