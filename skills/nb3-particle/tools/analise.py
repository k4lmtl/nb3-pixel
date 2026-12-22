"""A análise de quadros: o que um efeito de referência faz, medido quadro a quadro, para virar regra antes de criar.

Serve para um GIF, uma folha de quadros, uma pasta de imagens ou uma captura parada, e também para o efeito desenhado aqui
(comando medir), com as mesmas contas. As medidas são de forma, tempo e cor; nada do desenho da referência é copiado.
"""

import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageSequence

import cores as C
import grade as G

MAX_QUADROS = 48


# ---------------------------------------------------------------- ler
def _natural(s):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", s)]


def abrir(ref, colunas=0, linhas=0, recorte=None):
    """([quadros RGBA], [ms] ou None). Uma imagem só, sem colunas, é um quadro."""
    ms = None
    if os.path.isdir(ref):
        nomes = sorted((f for f in os.listdir(ref) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))), key=_natural)
        if not nomes:
            raise SystemExit(f"não há imagens em {ref}")
        qs = [np.asarray(Image.open(os.path.join(ref, f)).convert("RGBA")) for f in nomes]
        if len({q.shape for q in qs}) > 1:
            raise SystemExit("os quadros da pasta têm tamanhos diferentes")
    else:
        if not os.path.exists(ref):
            raise SystemExit(f"não achei a referência: {ref}")
        try:
            im = Image.open(ref)
        except OSError:
            raise SystemExit(f"{ref} não é uma imagem. De um vídeo, traga um GIF ou capturas dos quadros")
        if getattr(im, "n_frames", 1) > 1:
            qs, ms = [], []
            for fr in ImageSequence.Iterator(im):
                qs.append(np.asarray(fr.convert("RGBA")))
                ms.append(int(fr.info.get("duration", 100)))
        else:
            qs = [np.asarray(im.convert("RGBA"))]
    if recorte:
        x, y, w, h = recorte
        qs = [q[y:y + h, x:x + w] for q in qs]
        if not qs[0].size:
            raise SystemExit("o recorte fica fora da imagem")
    if len(qs) == 1 and (colunas or linhas):
        colunas, linhas = max(1, colunas), max(1, linhas)
        H, W = qs[0].shape[:2]
        w, h = W // colunas, H // linhas
        qs = [qs[0][r * h:(r + 1) * h, c * w:(c + 1) * w] for r in range(linhas) for c in range(colunas)]
        while len(qs) > 1 and qs[-1][..., 3].max() == 0:
            qs.pop()
    if len(qs) > MAX_QUADROS:
        raise SystemExit(f"{len(qs)} quadros; corte o trecho do efeito (até {MAX_QUADROS})")
    return qs, ms


def reduz(qs):
    """Leva os quadros ao pixel do desenho quando eles vêm ampliados e o ritmo é claro. Devolve (quadros, pixel)."""
    H, W = qs[0].shape[:2]
    if min(H, W) < 24:
        return qs, 1.0
    meio = max(qs, key=lambda q: float(q[..., :3].std()))
    a = meio[..., :3].astype(int)
    # ampliação exata por número inteiro: blocos iguais
    for k in range(16, 1, -1):
        if H % k == 0 and W % k == 0:
            b = a.reshape(H // k, k, W // k, k, 3)
            if (np.abs(b - b[:, :1, :, :1]).max() <= 2):
                return [q[k // 2::k, k // 2::k] for q in qs], float(k)
    p, claro = G.pixel_rhythm(a, 1.8, 16)
    if not claro or p < 1.8:
        return qs, 1.0
    px, py = G.native_phase(a, p)
    nx, ny = int(W / p), int(H / p)
    xs = np.clip(((np.arange(nx) + 0.5) * p + px).astype(int), 0, W - 1)
    ys = np.clip(((np.arange(ny) + 0.5) * p + py).astype(int), 0, H - 1)
    return [q[ys][:, xs] for q in qs], float(p)


def separa(qs):
    """A máscara do efeito em cada quadro: pela transparência ou, sem ela, pela distância da cor do fundo (a da borda)."""
    if any((q[..., 3] < 250).mean() > 0.02 for q in qs):
        return [q[..., 3] > 100 for q in qs], None
    borda = np.concatenate([np.concatenate([q[0], q[-1], q[:, 0], q[:, -1]])[:, :3] for q in qs]).astype(float)
    fundo = np.median(borda, 0)
    solto = np.abs(borda - fundo).max(1)
    corte = max(38.0, float(np.percentile(solto, 90)) + 14)      # acima do brilho e do ruído do fundo
    return [np.abs(q[..., :3].astype(float) - fundo).max(-1) > corte for q in qs], fundo


# ---------------------------------------------------------------- medir
def _pedacos(m):
    """Tamanhos e centros dos pedaços soltos (vizinhança de 8)."""
    h, w = m.shape
    lab = np.zeros(m.shape, int)
    out = []
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        lab[y0, x0] = len(out) + 1
        st, sy, sx, n = [(y0, x0)], 0, 0, 0
        while st:
            y, x = st.pop()
            sy, sx, n = sy + y, sx + x, n + 1
            for yy in range(max(0, y - 1), min(h, y + 2)):
                for xx in range(max(0, x - 1), min(w, x + 2)):
                    if m[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = len(out) + 1
                        st.append((yy, xx))
        out.append((n, sx / n, sy / n))
    return sorted(out, reverse=True)


def quadro(q, m):
    n = int(m.sum())
    if n < 3:
        return {"area": 0, "branco": 0.0, "pedacos": 0, "caixa": None, "alcance": 0.0, "centro": None, "claro": 0.0}
    px = q[..., :3][m]
    h, s, v = C.matiz(px)
    ys, xs = np.nonzero(m)
    ped = _pedacos(m)
    cx, cy = float(xs.mean()), float(ys.mean())
    return {"area": n, "branco": float(((v > 0.92) & (s < 0.26)).sum() / max(3, (v > 0.5).sum()))      # o halo escuro não dilui o clarão
            , "pedacos": len(ped),
            "maior": [round(ped[0][0] / n, 3), ped[0][1], ped[0][2]],
            "caixa": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
            "centro": [cx, cy], "alcance": float(np.percentile(np.hypot(xs - cx, ys - cy), 95)), "claro": float(v.mean())}


FAIXAS = 8


def cor(qs, ms_):
    """O que a cor faz no efeito inteiro: tons, matizes, para onde a matiz anda e se há contorno claro."""
    px = np.concatenate([q[..., :3][m] for q, m in zip(qs, ms_)]) if any(m.any() for m in ms_) else np.zeros((0, 3))
    if len(px) < 10:
        return {"tons": 0, "matizes": [], "leque": 0.0, "contorno_claro": 0.0, "degrade": None}
    lum = px @ np.array([0.299, 0.587, 0.114]) / 255
    hist = np.histogram(lum, FAIXAS, (0, 1))[0] / len(lum)
    h, s, v = C.matiz(px)
    peso = np.where((s > 0.22) & (v > 0.18), s * v, 0)
    casas = np.bincount((h // 15).astype(int) % 24, weights=peso, minlength=24)
    tot = casas.sum()
    matizes, leque = [], 0.0
    if tot > 0:
        casas = casas / tot
        matizes = [int(k * 15 + 7) for k in np.argsort(-casas) if casas[k] >= 0.06]
        # o leque: o menor arco da roda que guarda 90% da cor
        melhor = 24
        for a in range(24):
            ac = 0.0
            for w in range(24):
                ac += casas[(a + w) % 24]
                if ac >= 0.9:
                    melhor = min(melhor, w)
                    break
        leque = melhor * 15.0
    # contorno claro: a borda bem mais clara que o miolo
    dif, bb = [], []
    for q, m in zip(qs, ms_):
        if m.sum() < 20:
            continue
        p = np.pad(m, 1)
        dentro = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        L = q[..., :3] @ np.array([0.299, 0.587, 0.114]) / 255
        b, d = m & ~dentro, dentro
        if d.sum() > 8:
            dif.append(float(L[b].mean() - L[d].mean()))
            bb.append(float((L[b] > 0.62).mean()))
    # degradê: em que eixo a matiz muda
    deg = None
    if leque >= 30:
        best = (0.0, None)
        for nome in ("lado", "altura", "raio"):
            r = []
            for q, m in zip(qs, ms_):
                if m.sum() < 30:
                    continue
                ys, xs = np.nonzero(m)
                hh, ss, vv = C.matiz(q[..., :3][m])
                ok = (ss > 0.22) & (vv > 0.18)
                if ok.sum() < 20:
                    continue
                e = {"lado": xs, "altura": ys, "raio": np.hypot(xs - xs.mean(), ys - ys.mean())}[nome][ok].astype(float)
                if e.std() < 1 or hh[ok].std() < 1:
                    continue
                ang = np.radians(hh[ok])
                a, b = np.corrcoef(e, np.cos(ang))[0, 1], np.corrcoef(e, np.sin(ang))[0, 1]
                r.append(max(abs(np.nan_to_num(a)), abs(np.nan_to_num(b))))
            if r and np.mean(r) > best[0]:
                best = (float(np.mean(r)), nome)
        if best[0] >= 0.4:
            deg = best[1]
    return {"tons": int((hist >= 0.03).sum()), "matizes": matizes, "leque": leque,
            "contorno_claro": round(float(np.mean(bb)) if bb else 0.0, 2), "borda_menos_miolo": round(float(np.mean(dif)) if dif else 0.0, 2),
            "degrade": deg}


def diferenca(a, ma, b, mb):
    """Quanto muda de um quadro ao outro, de 0 a 1, sobre a área dos dois."""
    u = ma | mb
    if not u.any():
        return 0.0
    d = np.where(ma != mb, 1.0, np.clip(np.abs(a[..., :3].astype(float) - b[..., :3]).sum(-1) / 200, 0, 1))
    return float(d[u].mean())


def medir(qs, ms=None, pixel=1.0):
    mk, fundo = separa(qs)
    fr = [quadro(q, m) for q, m in zip(qs, mk)]
    n = len(qs)
    dif = [diferenca(qs[i], mk[i], qs[(i + 1) % n], mk[(i + 1) % n]) for i in range(n)] if n > 1 else []
    area = np.array([f["area"] for f in fr], float)
    pico = int(area.argmax())
    brancos = [f["branco"] for f in fr]
    med = float(np.median(brancos))
    claroes = [i for i, b in enumerate(brancos) if n > 1 and b >= 0.5 and b >= med + 0.3]
    repete = bool(n > 2 and area.min() > 0.55 * area.max() and dif[-1] <= 1.6 * float(np.mean(dif[:-1])) and not claroes)
    r = {"quadros": n, "ms": ms, "pixel": round(pixel, 2), "tamanho": [qs[0].shape[1], qs[0].shape[0]], "repete": repete,
         "por_quadro": fr, "muda": [round(d, 3) for d in dif], "pico": pico, "claroes": claroes, "cor": cor(qs, mk),
         "fundo": None if fundo is None else [int(v) for v in fundo]}
    return r, mk


# ---------------------------------------------------------------- em palavras
NOMES = ((12, "vermelho"), (45, "laranja"), (68, "amarelo"), (88, "verde-limão"), (155, "verde"), (185, "ciano"), (225, "azul"),
         (262, "azul-violeta"), (290, "violeta"), (325, "magenta"), (348, "rosa"), (361, "vermelho"))


def nome_matiz(h):
    return next(nome for ate, nome in NOMES if h < ate)


def nomes_matizes(hs):
    out = []
    for h in hs:
        k = nome_matiz(h)
        if k not in out:
            out.append(k)
    return out


def _seq(v, casas=0):
    return " ".join(f"{x:.{casas}f}" for x in v)


def leitura(r):
    """O que a referência ensina, em frases curtas: [(assunto, frase)]."""
    n, fr, c = r["quadros"], r["por_quadro"], r["cor"]
    out = []
    area = [f["area"] for f in fr]
    tot = max(area) or 1
    if n > 1:
        t = f"{n} quadros" + (f", {round(float(np.median(r['ms'])))} ms cada" if r["ms"] else "")
        out.append(("tempo", t + (", em volta que se repete" if r["repete"] else ", toca uma vez")))
    if r["claroes"]:
        k = len(r["claroes"])
        out.append(("clarão", f"branco em {k} quadro{'s' if k > 1 else ''} só (quadro {', '.join(str(i + 1) for i in r['claroes'])})"))
    elif n > 1:
        out.append(("clarão", "nenhum quadro branco"))
    if n > 3 and not r["repete"]:
        base = [a if i not in r["claroes"] else 0 for i, a in enumerate(area)]          # o clarão não conta como tamanho
        cheio = max(base) or 1
        sobe = next(i for i in range(n) if base[i] >= 0.7 * cheio)
        fim = next((i for i in range(int(np.argmax(base)), n) if base[i] < 0.5 * cheio), n - 1)
        out.append(("crescimento", f"quase inteiro no quadro {sobe + 1} de {n} e pela metade no {fim + 1}"
                    + (": abre rápido e some devagar" if sobe < n * 0.4 else ": cresce devagar")))
    elif n > 3:
        cs = np.array([f["centro"] for f in fr if f["centro"]])
        anda = float(np.hypot(*(cs.max(0) - cs.min(0)))) if len(cs) else 0
        out.append(("lugar", "fica no mesmo lugar" if anda < 0.06 * max(r["tamanho"]) else f"o centro anda {anda:.0f} px"))
    ped = [f["pedacos"] for f in fr if f["area"]]
    if ped:
        lado, dxs = None, []
        for f in fr:
            if f["area"] and f["maior"][0] > 0.5 and f["pedacos"] >= 3:
                x0, _, x1, _ = f["caixa"]
                dxs.append((f["maior"][1] - (x0 + x1) / 2) / max(1, x1 - x0))
        if len(dxs) >= max(1, 0.7 * n) and abs(np.mean(dxs)) > 0.08 and (np.sign(dxs) == np.sign(np.mean(dxs))).mean() >= 0.8:
            lado = "esquerda" if np.mean(dxs) > 0 else "direita"
        fr_txt = f"de {min(ped)} a {max(ped)} pedaços separados" if n > 1 else f"{ped[0]} pedaços separados"
        if max(ped) <= 2:
            fr_txt = "uma forma só, sem pedaços soltos"
        elif lado:
            fr_txt += f", soltos para a {lado}"
        out.append(("pedaços", fr_txt))
    out.append(("tons", f"{c['tons']} faixas de claro a escuro"))
    if c["matizes"]:
        t = " e ".join(nomes_matizes(c["matizes"])[:4])
        if c["leque"] < 45:
            t = f"uma matiz só ({t})"
        else:
            t = f"a cor anda {c['leque']:.0f}° na roda ({t})"
            if c["degrade"]:
                t += {"lado": ", de um lado ao outro", "altura": ", de cima a baixo", "raio": ", do centro para fora"}[c["degrade"]]
        out.append(("matiz", t))
    if c["borda_menos_miolo"] > 0.06 and c["contorno_claro"] > 0.45:
        out.append(("contorno", "contorno claro em volta"))
    elif c["borda_menos_miolo"] < -0.06:
        out.append(("contorno", "sem contorno claro: a borda é mais escura que o miolo"))
    else:
        out.append(("contorno", "sem contorno"))
    if n > 1:
        m = r["muda"][:-1] if not r["repete"] else r["muda"]
        out.append(("movimento", f"muda {100 * float(np.mean(m)):.0f}% da área por quadro (de {100 * min(m):.0f}% a {100 * max(m):.0f}%)"))
    return out


def avisos(r, qs, mk, repete, clarao=None, aceita=()):
    """O que costuma deixar um efeito fraco. [(sigla, frase)]"""
    out = []
    c, fr, n = r["cor"], r["por_quadro"], r["quadros"]
    if c["tons"] < 3:
        out.append(("POUCOS TONS", f"só {c['tons']} faixas de claro a escuro; o efeito fica chapado"))
    if c["matizes"] and c["leque"] < 30:
        out.append(("UMA COR SÓ", "a matiz não muda do escuro ao claro nem no espaço; troque a rampa ou use cor2"))
    if c["borda_menos_miolo"] > 0.06 and c["contorno_claro"] > 0.45:
        out.append(("CONTORNO CLARO", "a borda é mais clara que o miolo quase toda; luz vem de dentro"))
    if len(r["claroes"]) > 1:
        out.append(("CLARÃO LONGO", f"branco em {len(r['claroes'])} quadros; um só já dá o impacto"))
    vazio = [i + 1 for i, f in enumerate(fr) if f["area"] < 3]
    fim = 0 if repete else max(1, n // 8)               # a que toca uma vez pode acabar em branco
    while fim and vazio and vazio[-1] == n - (max(1, n // 8) - fim):
        vazio.pop()
        fim -= 1
    if vazio:
        out.append(("VAZIO", f"quadro {', '.join(map(str, vazio))} sem desenho"))
    if n > 1:
        d = r["muda"] if repete else r["muda"][:-1]
        igual = [i + 1 for i, x in enumerate(d) if x < 0.02]
        if igual:
            out.append(("PARADO", f"o quadro {', '.join(map(str, igual))} é igual ao seguinte"))
        if repete and n > 3 and r["muda"][-1] > 1.5 * max(0.05, float(np.mean(r["muda"][:-1]))):
            out.append(("SALTO", "do último quadro ao primeiro muda bem mais que entre os outros; a volta não fecha"))
    H, W = mk[0].shape
    corta = []
    for i, m in enumerate(mk):
        if i == clarao or not m.any():
            continue
        lados = {"cima": m[0], "baixo": m[-1], "esquerda": m[:, 0], "direita": m[:, -1]}
        for nome, b in lados.items():
            seq = max((len(s) for s in "".join("1" if v else "0" for v in b).split("0")), default=0)
            if seq >= 4:
                corta.append(nome)
    if corta:
        out.append(("CORTADO", f"o desenho encosta na borda ({', '.join(dict.fromkeys(corta))}); aumente w/h, diminua regua ou o r da camada"))
    return [x for x in out if x[0] not in aceita]


# ---------------------------------------------------------------- figura
def fonte(t):
    from PIL import ImageFont
    try:
        return ImageFont.load_default(t)
    except TypeError:
        return ImageFont.load_default()


def folha_numerada(qs, caminho, textos=None, fundo=(20, 18, 30), por=8, lado=168):
    """Os quadros ampliados e numerados, para olhar um a um."""
    h, w = qs[0].shape[:2]
    z = max(1, lado // max(w, h))
    W, Hh = w * z, h * z
    por = min(por, len(qs), max(1, 1500 // (W + 8)))
    li = math.ceil(len(qs) / por)
    alt = Hh + 26
    im = Image.new("RGB", (por * (W + 8) + 8, li * alt + 8), (44, 42, 54))
    d = ImageDraw.Draw(im)
    for i, q in enumerate(qs):
        x, y = 8 + (i % por) * (W + 8), 8 + (i // por) * alt
        base = Image.new("RGBA", (w, h), tuple(fundo) + (255,))
        base.alpha_composite(Image.fromarray(q.astype(np.uint8)).convert("RGBA"))
        im.paste(base.convert("RGB").resize((W, Hh), Image.NEAREST), (x, y))
        d.text((x + 2, y + Hh + 2), str(i + 1) + (f"  {textos[i]}" if textos else ""), fill=(232, 228, 240), font=fonte(14))
    im.save(caminho)
    return caminho
