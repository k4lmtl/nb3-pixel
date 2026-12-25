"""O manequim de uma ação vestido de acordo com a folha aprovada do personagem.

vestir.py (o mesmo da nb3-humanoid) mede as peças na folha: capacete, cabelo, olhos, armadura, saia, luva, bota. Lá os quadros vêm
de cartas prontas, com o corpo sempre de pé. Aqui a pose é livre, e quem sabe onde está cada parte é o motor do manequim: cada
pixel dele diz de que parte é e a que distância está da câmera. Por isso o braço erguido passa na frente ou atrás do capacete como
deve, a luva e a bota seguem o osso, a saia cai do quadril e a cabeça gira com a dele.

Só sai manequim: cada peça é uma mancha de uma cor só, em xadrez de 1 bloco. Nenhum traço do desenho passa para cá.
"""

import math
import re
import sys

import numpy as np

import formats as F
import grade
import manequim as M

sys.modules.setdefault("walk", grade)       # regua.py e vestir.py são os da nb3-humanoid, onde a medida do pixel mora em walk.py
import regua as R  # noqa: E402
import vestir as V  # noqa: E402

CLARO, ESCURO, MEIO, LINHA, VAZIO = R.CLARO, R.ESCURO, R.MEIO, R.LINHA, R.VAZIO
OBJETO = {"claro": 11, "medio": 12, "escuro": 13}       # os três tons do objeto da mão
OLHAR = ("S", "SE", "E", "NE", "N", "NW", "W", "SW")
DE_PE = 0.45            # até onde o quadril e a coxa podem deitar para a saia ainda ser a da folha, inteira
GIRA = 9.0              # inclinação, em graus, a partir da qual a cabeça ou o tronco da folha se inclina junto; menos só serrilha
MEMBROS = {"perna_d": M.P_RLEG, "perna_e": M.P_LLEG, "braco_d": M.P_RARM, "braco_e": M.P_LARM}


def _eixo(pose, pid):
    """Os trechos do osso de um membro: [(a, b, raio a, raio b)], do tronco para a ponta."""
    return [(q[1], q[2], q[3], q[4]) for q in pose.parts if q[0] == "c" and q[5] == pid]


def _ao_longo(cv, Y, segs, mask, pe):
    """Para cada pixel do membro, a distância até a ponta (o tornozelo ou a mão) andando pelo osso, em blocos."""
    t = np.full(mask.shape, np.inf)
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return t
    best, val = np.full(len(ys), np.inf), np.zeros(len(ys))
    rest = 0.0
    for i in range(len(segs) - 1, -1, -1):
        a, b, ra, rb = segs[i]
        size = float(np.linalg.norm(b - a))
        ax, ay, _ = cv.project(Y @ a)
        bx, by, _ = cv.project(Y @ b)
        dx, dy = bx - ax, by - ay
        u = np.clip(((xs + 0.5 - ax) * dx + (ys + 0.5 - ay) * dy) / max(1e-6, dx * dx + dy * dy), 0, 1)
        far = np.hypot(xs + 0.5 - ax - u * dx, ys + 0.5 - ay - u * dy) - (ra + (rb - ra) * u)
        got = far < best - 1e-6
        foot = pe and i == len(segs) - 1
        val[got] = 0.0 if foot else (rest + (1 - u[got]) * size)
        best[got] = far[got]
        rest += 0.0 if foot else size
    t[ys, xs] = val
    return t


class _Quadro:
    """Um quadro do motor, sem a cabeça: de que parte é cada pixel, a que distância, e os números de regua.py."""

    def __init__(self, body, pose, d, view, w, h, dy):
        self.pose, self.d = pose, d
        cam = F.cam(view, d)
        parts = pose.parts
        pose.parts = [q for q in parts if not (q[0] == "e" and q[4] == M.P_HEAD)]
        try:
            cv, dcode, yaw = M.draw_parts(body, pose, d, cam, w, h, dy=dy)
        finally:
            pose.parts = parts
        self.cv, self.Y = cv, M.ry(yaw)
        rgba = cv.finish(dcode)
        self.pb, self.z = cv.pbuf, cv.zbuf
        full = rgba[..., 3] > 0
        self.linha = full & (np.abs(rgba[..., :3].astype(int) - np.array(M.OUTLINE[:3])).sum(2) == 0)
        self.tom = rgba
        self._some_ponta()
        self.t = {n: _ao_longo(cv, self.Y, _eixo(pose, pid), self.pb == pid, n.startswith("perna")) for n, pid in MEMBROS.items()}
        self.cut = cv.cut

    def _some_ponta(self):
        """A ponta do cabo que sobra em cima da mão vira um furo no desenho do site: uma lasca do objeto cercada pelo braço vira braço."""
        arm = np.isin(self.pb, (M.P_RARM, M.P_LARM))
        g, sizes = R._manchas(self.pb >= M.P_PROP_R)
        for i, n in enumerate(sizes, 1):
            m = g == i
            ring = R.cresce8(R.cresce8(m)) & ~m
            if n > max(3, self.pb.shape[0] // 12) or arm[ring].mean() < 0.5:
                continue
            hand = self.pb[ring & arm]
            near = R.cresce(m) & self.linha & (R.cresce(arm & ~self.linha) | m)
            self.pb[m] = np.bincount(hand).argmax()
            self.linha[near & (np.isin(self.pb, (M.P_RARM, M.P_LARM)))] = False

    def ponto(self, p):
        x, y, z = self.cv.project(self.Y @ np.asarray(p, float))
        return np.array([x, y]), z

    def olhar(self):
        """(direção da folha que mais mostra a cabeça deste quadro, inclinação dela na imagem em graus)."""
        H = self.Y @ self.pose.Hd
        cam = np.array([0, self.cv.psin, self.cv.pcos])
        c = H.T @ cam
        k = int(round((math.degrees(math.atan2(-c[0], c[2])) % 360) / 45.0)) % 8
        return OLHAR[k], self._giro(H[:, 1])

    def _giro(self, up):
        return math.degrees(math.atan2(up[0], up[1] * self.cv.pcos - up[2] * self.cv.psin))

    def tronco(self):
        j = self.pose.j
        return self._giro(self.Y @ M.unit(j["pescoco"] - j["quadril"], (0, 1, 0)))


def _leva(src, de, para, graus, tamanho, vazio):
    """A mancha src (um mapa de números) com o ponto de no ponto para, inclinada graus para a direita da imagem."""
    h, w = tamanho
    out = np.full((h, w), vazio, src.dtype)
    if abs(graus) < GIRA:
        dy, dx = (int(math.floor(para[1] - de[1] + 0.5)), int(math.floor(para[0] - de[0] + 0.5)))
        ys, xs = np.nonzero(src != vazio)
        ok = (ys + dy >= 0) & (ys + dy < h) & (xs + dx >= 0) & (xs + dx < w)
        out[ys[ok] + dy, xs[ok] + dx] = src[ys[ok], xs[ok]]
        return out
    r = math.radians(graus)
    c, s = math.cos(r), math.sin(r)
    Y, X = np.mgrid[:h, :w]
    x, y = X + 0.5 - para[0], Y + 0.5 - para[1]
    sx, sy = np.floor(c * x + s * y + de[0]).astype(int), np.floor(-s * x + c * y + de[1]).astype(int)
    ok = (sx >= 0) & (sx < src.shape[1]) & (sy >= 0) & (sy < src.shape[0])
    out[ok] = src[sy[ok], sx[ok]]
    return out


class Acao:
    """O personagem vestido numa direção de uma ação. low: a folha aprovada, 1 pixel por bloco."""

    def __init__(self, arch, view, low, sheet, d, tons=None):
        self.arch, self.view, self.low, self.sheet, self.d = arch, view, low, sheet, d
        self.body = M.BODIES[arch]
        self.cell = self.body["cell"]
        self.tons = tons or {}
        self.idle = M.solve(self.body, {})
        self.roupas, self.parados = {}, {}
        self.r = self._roupa(d)
        if self.r is None:
            return
        q = self.parado(d)
        rule = self._regua("S")
        far = lambda seq, h: seq[min(len(seq) - 1, max(0, int(round(h)) - 1))] + 0.7 if seq else h + 1.0
        med = self.r.med
        self.manga = [(v, far(rule["braco"], h)) for v, h in med["manga"]]
        self.perna = [(v, far(rule["perna"], h)) for v, h in med["perna"]]
        self.barra_t = None
        if self.r.nome_saia:                            # em que ponto da perna a barra bate, na pose parada desta direção
            here = [t[self.r.barra][np.isfinite(t[self.r.barra])] for t in (q.t["perna_d"], q.t["perna_e"])]
            here = [float(np.median(t)) for t in here if len(t)]
            self.barra_t = max(here) + 0.5 if here else np.inf

    def _roupa(self, d):
        if d not in self.roupas:
            r = self.roupas[d] = V.prepara(self.arch, self.view, self.low, self.sheet, d)
            if r is not None:                           # o braço que a folha mostra ao lado do corpo não é do peito: nesta pose ele está em outro lugar
                near = self._torso(d)
                for _ in range(max(1, self.cell // 32)):
                    near = R.cresce(near)
                r.peito[~near] = V.NADA
                r.peito[(r.peito >= 0) & R.cresce(~near) & ~self._torso(d)] = V.RISCO
            if r is not None:                           # um retalho da manga que a pose parada punha na frente do peito não é do peito
                main = r.peito[r.peito >= 0]
                main = int(np.bincount(main).argmax()) if len(main) else None
                for v in [v for v in np.unique(r.peito) if v >= 0 and v != main]:
                    g, sizes = R._manchas(r.peito == v)
                    for i, n in enumerate(sizes, 1):
                        if n < max(4, self.cell // 4):
                            r.peito[g == i] = main
        return self.roupas[d]

    def _torso(self, d):
        """O peito e a cintura do boneco parado, sem os braços na frente."""
        parts = self.idle.parts
        self.idle.parts = [q for q in parts if q[0] == "e" and q[4] in (M.P_CHEST, M.P_WAIST, M.P_NECK)]
        try:
            cv, _, _ = M.draw_parts(self.body, self.idle, d, F.cam(self.view, d), self.cell, self.cell)
        finally:
            self.idle.parts = parts
        return cv.pbuf > 0

    def parado(self, d):
        if d not in self.parados:
            self.parados[d] = _Quadro(self.body, self.idle, d, self.view, self.cell, self.cell, 0)
        return self.parados[d]

    def _regua(self, d):
        """A distância à ponta em cada altura do membro parado, de frente, onde as peças foram medidas."""
        q, out = self.parado(d), {}
        for name in ("perna", "braco"):
            t = min((q.t[f"{name}_{s}"] for s in "de"), key=lambda t: -np.isfinite(t).sum())
            m = np.isfinite(t)
            seq = []
            ys = np.nonzero(m.any(1))[0]
            for y in range(int(ys[-1]), int(ys[0]) - 1, -1):
                v = float(np.median(t[y][m[y]])) if m[y].any() else 0.0
                seq.append(max(v, seq[-1] if seq else 0.0))
            out[name] = seq
        return out

    # -------------------------------------------------------------------------------------------- um quadro
    def quadro(self, pose, w, h, dy=0):
        """O quadro vestido, em números de regua.py, numa tela w x h."""
        r, cell = self.r, self.cell
        q = _Quadro(self.body, pose, self.d, self.view, w, h, dy)
        base = self.parado(self.d)
        size = (h, w)
        code = lambda v, dark=False: (V.PRIMEIRA + 2 * v + int(dark)) if v is not None and v >= 0 and r.tints.get(v) else None
        fundo = code(r.fundo)
        o = np.zeros(size, int)
        pb = q.pb
        o[pb == M.P_CHEST] = fundo or CLARO
        o[pb == M.P_WAIST] = fundo or MEIO
        o[pb == M.P_NECK] = MEIO
        saia = code(r.med["saia"]) if r.nome_saia else None
        cobre = bool(saia and getattr(r, "cobre", False))
        for side, tone in (("d", CLARO), ("e", ESCURO)):
            dark = side == "e"
            m, t = pb == MEMBROS[f"perna_{side}"], q.t[f"perna_{side}"]
            o[m] = tone
            last = -1.0
            for n, (v, end) in enumerate(self.perna):
                k = code(v, dark)
                if k:
                    o[m & (t > last) & ((t <= end) | (n == len(self.perna) - 1))] = k
                last = end
            if cobre:
                o[m & (t > self.barra_t)] = saia
            m, t = pb == MEMBROS[f"braco_{side}"], q.t[f"braco_{side}"]
            o[m] = tone
            last = -1.0
            for v, end in self.manga + [(r.fundo, np.inf)]:
                k = code(v, dark)
                if k:
                    o[m & (t > last) & (t <= end)] = k
                last = end
        prop = pb >= M.P_PROP_R
        for name, col in M.PROP_TONES.items():
            o[prop & (np.abs(q.tom[..., :3].astype(int) - np.array(col[:3])).sum(2) == 0)] = OBJETO[name]
        o[q.linha] = LINHA
        arm = np.isin(pb, (M.P_RARM, M.P_LARM)) | prop

        def frente(z):
            """O braço e o objeto que passam na frente de uma peça a essa distância da câmera, com o contorno deles."""
            m = arm & (q.z > z)
            return m | (R.cresce(m) & q.linha)

        def poe(s, where):
            for v in np.unique(s):
                m = (s == v) & where
                if v == V.RISCO:
                    o[m] = LINHA
                elif v == V.PELE:
                    o[m] = MEIO
                elif v >= 0:
                    o[m] = code(v) or MEIO

        nada = V.NADA
        j, j0 = pose.j, self.idle.j
        tilt = q.tronco() - base.tronco()
        # o peito e as costas, com a roupa de cima, seguem o tronco
        zc = q.ponto(j["peito"])[1]
        peito = _leva(r.peito, base.ponto(j0["peito"])[0], q.ponto(j["peito"])[0], tilt, size, nada)
        poe(peito, ~frente(zc))
        for side in "de":                               # o braço e o peito da mesma cor: a linha entre os dois vai da axila até perto do ombro
            m, t = pb == MEMBROS[f"braco_{side}"], q.t[f"braco_{side}"]
            if not m.any():
                continue
            low_arm = m & (t < 0.86 * t[m].max()) & (o != LINHA) & (q.z > zc)
            seam = R.cresce(low_arm) & ~arm & np.isin(pb, (M.P_CHEST, M.P_WAIST)) & (o != LINHA) & ~q.linha
            same = np.zeros(size, bool)
            for ax, by in ((0, 1), (0, -1), (1, 1), (1, -1)):
                same |= np.roll(np.where(low_arm, o, -1), by, ax) // 2 == o // 2
            o[seam & same & (o >= V.PRIMEIRA)] = LINHA
        # a saia cai do quadril
        if saia:
            self._veste_saia(o, q, base, saia, cobre, frente, size)
        if r.ombreira is not None:
            s = _leva(r.ombreira[0].astype(int), base.ponto(j0["ombro_d"])[0], q.ponto(j["ombro_d"])[0], 0, size, 0) > 0
            mao = (q.t["braco_d"] < 12) | frente(q.ponto(j["ombro_d"])[1] + self.body["arm_ra"] + 1)
            o[R.cresce(s) & ~s & (o > 0) & ~mao] = LINHA
            o[s & ~mao] = code(r.ombreira[1]) or CLARO
        # a cabeça
        look, roll = q.olhar()
        own = look == self.d or r is None
        flip = look in F.MIRROR
        face = r if own else (self._roupa(F.MIRROR.get(look, look)) or r)
        qd = base if own else self.parado(F.MIRROR.get(look, look))
        roll -= qd.olhar()[1] * (-1 if flip else 1)
        de = qd.ponto(j0["cabeca"])[0]
        turn = (lambda m: m[:, ::-1]) if flip else (lambda m: m)
        if flip:
            de = np.array([cell - de[0], de[1]])
        para, zh = q.ponto(j["cabeca"])
        roll = (roll + 180) % 360 - 180
        go = lambda m, vazio: _leva(turn(m), de, para, roll, size, vazio)
        # o cabelo que cai: por trás do corpo, ou por cima do peito
        solta, mecha = face.solta, face.mecha
        s = np.where(solta, mecha, nada)
        if own and abs(roll) < GIRA and face.queda > 1:   # o cabelo comprido sai da cabeça e pousa nas costas: a ponta anda com o tronco
            d_head = para - de
            d_back = q.ponto(j["peito"])[0] - base.ponto(j0["peito"])[0]
            fall = np.full(size, nada)
            for y in np.nonzero((s != nada).any(1))[0]:
                w_ = min(1.0, max(0.0, (y - face.b.neck) / max(1.0, face.queda - 1.0)))
                line = np.full(s.shape, nada)
                line[y] = s[y]
                part = _leva(line, np.zeros(2), np.array([d_head[0] * (1 - w_) + d_back[0] * w_, d_head[1]]), 0, size, nada)
                fall = np.where(part != nada, part, fall)
            s = fall
        else:
            s = go(s, nada)
        loose = (o == LINHA) & ~R.cresce((o > 0) & (o != LINHA) & ((o < V.PRIMEIRA) | arm))
        poe(s, (o == VAZIO) | loose & (s >= 0))
        zs = max(zc + self.body["chest_rz"], q.ponto(j["ombro_d"])[1] + self.body["arm_ra"]) + 0.6
        poe(go(np.where(solta, nada, mecha), nada), ~frente(zs) & ((o != VAZIO) | True))
        # a cabeça, com o que ela veste
        head = go(face.cabeca, nada)
        rx, ry = self.body["head_rx"], self.body["head_ry"]
        Yy, Xx = np.mgrid[:h, :w]
        k = 1 - ((Xx + 0.5 - para[0]) / rx) ** 2 - ((Yy + 0.5 - para[1]) / ry) ** 2
        zhead = zh + 0.45 + self.body["head_rz"] * np.sqrt(np.clip(k, 0, 1))
        hands = frente(zhead)
        hands &= (o > 0)
        poe(head, ~hands)
        rows = np.nonzero((head != nada).any(1))[0]
        self.topo = int(rows[0]) if len(rows) else 0    # a linha do alto da cabeça, para o texto do pedido
        # os olhos
        e = go(face.eye, 0)
        mode = getattr(pose, "olhos", "abertos")
        if mode == "fechados" and (e > 0).any():
            shut = np.zeros_like(e)
            g, sizes = R._manchas(e > 0)
            for i in range(1, len(sizes) + 1):
                ys, xs = np.nonzero(g == i)
                shut[ys.max(), xs.min():xs.max() + 1] = LINHA
            o[(e > 0) & ~hands] = MEIO
            e = shut
        elif mode == "sem":
            o[(e > 0) & ~hands] = MEIO
            e = np.zeros_like(e)
        e = np.where(hands, 0, e)
        o[e > 0] = e[e > 0]
        self.cut = q.cut
        return self._limpa(o, e, arm)

    def _veste_saia(self, o, q, base, k, cobre, frente, size):
        """A saia, o avental ou o casaco: de pé, a forma da folha presa ao quadril; sentado ou deitado, ela segue a coxa."""
        r, j, j0 = self.r, q.pose.j, self.idle.j
        legs = (q.pb == M.P_RLEG) | (q.pb == M.P_LLEG)
        body = legs | (q.pb == M.P_WAIST)
        para, z = q.ponto(j["quadril"])
        solto = ~frente(z)
        down = lambda s: M.unit(j[f"joelho_{s}"] - j["quadril"])[1]
        up = M.unit(j["pescoco"] - j["quadril"], (0, 1, 0))[1]
        if min(-down("d"), -down("e")) < DE_PE or up < 0.6:
            return
        s = _leva(r.saia, base.ponto(j0["quadril"])[0], para, 0, size, V.NADA)
        on = s >= 0
        if not on.any():
            return
        rows = np.nonzero(on.any(1))[0]
        top, low = int(rows[0]), int(rows[-1])
        under = R.cresce(on) & ~on & (o > 0)
        m = on & solto
        o[m] = k
        edge = (s == V.RISCO) & solto & (o == VAZIO)
        o[edge] = LINHA
        for x in np.nonzero(on.any(0))[0]:              # a perna não aparece entre o cinto e a saia
            first = int(np.nonzero(on[:, x])[0][0])
            gap = body[top:first, x] & solto[top:first, x]
            o[top:first, x][gap] = k
        torso = np.isin(q.pb, (M.P_WAIST, M.P_CHEST)) & solto
        torso[:top + 1] = False
        o[torso & (o != LINHA)] = k
        top_code = self.r.fundo if self.r.fundo is not None and self.r.fundo >= 0 else None
        if top_code is not None and top_code != self.r.med["saia"]:     # a beirada do peito que passa do cinto, ao lado da saia
            left = (o == V.PRIMEIRA + 2 * top_code) & solto & ~np.isin(q.pb, (M.P_RARM, M.P_LARM))
            left[:top + 1] = False
            left[low:] = False
            o[left] = np.where(q.pb[left] > 0, k, VAZIO)
        if cobre:                                       # a perna que vai à frente leva a saia junto, e a barra fica inteira entre as duas
            for y in range(top, low + 1):
                xs = np.nonzero((o[y] == k) & solto[y])[0]
                if len(xs) > 1:
                    row = np.zeros(o.shape[1], bool)
                    row[xs[0]:xs[-1] + 1] = True
                    o[y][row & solto[y]] = k
                    if y == low:
                        under[y + 1] |= row
        hem = under & solto
        hem[:low] = False
        o[hem] = LINHA

    def _limpa(self, o, e, arm):
        """Os retoques de vestir.py: blocos sozinhos, lascas soltas na beirada e o contorno de fora fechado."""
        cell = self.cell
        H, W = o.shape
        prop = np.isin(o, list(OBJETO.values()))        # a ponta do objeto: um bloco preso de lado, que não é o fim dela, volta desenhado
        ys, xs = np.nonzero(prop)
        if len(ys) > 12:
            c = np.stack([ys - ys.mean(), xs - xs.mean()])
            along = np.linalg.eigh(c @ c.T)[1][:, 1] @ c
            pad = np.pad(prop, 1)
            near = (pad[:-2, 1:-1].astype(int) + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:])[ys, xs]
            end = (along >= along.max() - 0.1) | (along <= along.min() + 0.1)
            for y, x in zip(ys[(near == 1) & ~end], xs[(near == 1) & ~end]):
                if not ((o[max(0, y - 1):y + 2, max(0, x - 1):x + 2] > 0) & ~prop[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
                        & (o[max(0, y - 1):y + 2, max(0, x - 1):x + 2] != LINHA)).any():
                    o[y, x] = VAZIO
        for y, x in zip(*np.nonzero(o >= V.PRIMEIRA)):
            if not (0 < y < H - 1 and 0 < x < W - 1):
                continue
            around = [int(n) for n in (o[y - 1, x], o[y + 1, x], o[y, x - 1], o[y, x + 1])]
            if o[y, x] not in around and max(map(around.count, around)) >= 3 and max(around, key=around.count) >= V.PRIMEIRA:
                o[y, x] = max(around, key=around.count)
        for v in np.unique(o[o >= V.PRIMEIRA]):
            g, sizes = R._manchas((o == v) | (o == v + 1 - 2 * (v % 2)), diag=False)
            for i, n in enumerate(sizes, 1):
                if n > max(1, cell // 40):
                    continue
                m = g == i
                if (R.cresce(m) & ~m & ((o == LINHA) | (o == VAZIO))).sum() >= 2 and (R.cresce8(m) & (o == VAZIO)).any():
                    o[m] = VAZIO
        g, sizes = R._manchas(o == VAZIO, diag=False)   # um furo de poucos blocos volta do site como uma peça solta: fecha
        for i, n in enumerate(sizes, 1):
            if n <= max(2, cell // 6):
                o[g == i] = LINHA
        fill = (o > 0) & (o != LINHA)
        o[(o == LINHA) & ~R.cresce8(fill) & (e == 0)] = VAZIO
        o[R.cresce(fill) & (o == VAZIO)] = LINHA
        return o

    # -------------------------------------------------------------------------------------------- as cores
    def cores(self):
        out = self.r.cores()
        for name, k in OBJETO.items():
            out[k] = tuple(self.tons.get(name) or M.PROP_TONES[name][:3])
        return out

    def pinta(self, o, X, Y):
        return R.pinta(o, X, Y, R.TOUCA_COR, R.SAPATO_COR, self.cores())

    def lista(self):
        """O que o manequim já veste, em inglês, com a medida (o texto é o de vestir.py)."""
        return V.lista(self.r, self.d)

    def fatos(self):
        """O que o texto do pedido diz da folha: a altura, o rosto, os olhos e o sapato, em blocos."""
        p = R.PoseDaFolha(self.low, F.POSE_FOR[self.d], self.sheet, self.cell)
        if self.r.pec.eyes and not p.eyes:
            p.eyes = self.r.pec.eyes
        conta = R.conta(p, self.sheet)
        own = self.sheet.get("medidas") or {}
        if self.r.med["perna"] and "each shoe" not in own:
            conta["each shoe"] = f"{self.r.med['perna'][0][1]} tall"
        keep = ("face", "each eye", "the eye", "each shoe")
        return {"altura": p.height, "conta": {k: v for k, v in conta.items() if k in keep or k in own}, "olhos": p.eyes}


def recorte(low, grid, chao):
    """A folha aprovada na grade da animação: as 4 poses, cada uma no meio do seu quarto, com o mesmo bloco dos manequins e sem o fundo do site.
    Cada bloco fica com a cor do miolo dele; nenhuma cor é trocada. low: a folha com 1 pixel por bloco; chao: a linha da sola."""
    gw, gh = grid
    out = np.zeros((gh, gw, 3), np.uint8)
    out[:] = F.MAGENTA
    if low.shape[1] == gw and low.shape[0] == gh:
        m = low[..., 3] > 0
        out[m] = low[..., :3][m]
        return out
    w = low.shape[1] // 4
    sole = max(int(np.nonzero(low[:, k * w:(k + 1) * w, 3].any(1))[0][-1]) for k in range(4))
    for k in range(4):
        f = low[:, k * w:(k + 1) * w]
        ys, xs = np.nonzero(f[..., 3])
        dy = min(chao, gh - 3) - sole
        dx = int(round((k + 0.5) * gw / 4 - (xs.min() + xs.max() + 1) / 2.0))
        y, x = ys + dy, xs + dx
        ok = (y >= 0) & (y < gh) & (x >= 0) & (x < gw)
        out[y[ok], x[ok]] = f[ys[ok], xs[ok], :3]
    return out


def alturas(tops):
    """A frase da altura da cabeça nos quadros da imagem; tops: a linha do alto de cada cabeça."""
    words = lambda ks: f"frame {ks[0]}" if len(ks) == 1 else "frames " + ", ".join(map(str, ks[:-1])) + f" and {ks[-1]}"
    levels = sorted(set(tops))
    if len(levels) == 1:
        return "the same in every frame"
    return ", ".join(["highest in " + words([i + 1 for i, t in enumerate(tops) if t == levels[0]])]
                     + [f"{t - levels[0]} block{'s' if t - levels[0] > 1 else ''} lower in " + words([i + 1 for i, u in enumerate(tops) if u == t])
                        for t in levels[1:]])
