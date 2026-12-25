"""As ações do manequim: um arquivo JSON com alguns quadros-chave vira a animação inteira.

Quem escreve a ação (a partir do que o usuário descreveu) diz a pose só nos quadros que importam; os do meio saem por
interpolação, as pernas e os braços se resolvem sozinhos e o corpo assenta no chão. ACOES.md explica cada campo.
"""

import itertools
import json
import math
import os
import re

import numpy as np

import manequim as M

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(SKILL, "acoes")

# posturas prontas: só atalhos para números de manequim.NEUTRAL; qualquer campo escrito junto passa por cima
POSTURAS = {
    "em_pe": {},
    "passo": {"pe_d": (0, 0, -4.5), "pe_e": (0, 0, 4.5), "baixa": 1.0},
    "base_larga": {"pe_d": (3.4, 0, -2.5), "pe_e": (3.4, 0, 2.5), "baixa": 2.2},
    "sentado": {"baixa": 7.6, "frente": -4.6, "pe_d": (0.4, 0, 6.4), "pe_e": (0.4, 0, 3.6)},
    "sentado_chao": {"baixa": 17.2, "frente": -6.0, "pe_d": (0.6, 0, 12.0), "pe_e": (0.6, 0, 8.4)},
    "pernas_cruzadas": {"baixa": 17.0, "frente": -2.0, "pe_d": (-3.0, 0.6, 7.0), "pe_e": (-3.4, 0.6, 5.0), "joelho_d": 78, "joelho_e": 78},
    "agachado": {"baixa": 10.5, "frente": -2.6, "tronco": 20, "cabeca": -8, "pe_d": (1.6, 0, 1.4), "pe_e": (1.6, 0, 0), "joelho_d": 30, "joelho_e": 30},
    "ajoelhado": {"baixa": 8.8, "pe_d": (0, 0, -7.0), "pe_e": (0.6, 0, 6.0), "ponta_d": -60},
    "ajoelhado_dois": {"baixa": 8.9, "pe_d": (0.4, 0, -6.8), "pe_e": (0.4, 0, -11.0), "ponta_d": -60, "ponta_e": -60},
    "sentado_calcanhares": {"baixa": 13.4, "frente": -3.0, "pe_d": (0.2, 0, -2.0), "pe_e": (0.2, 0, -6.2), "ponta_d": -70, "ponta_e": -70},
    "deitado_costas": {"deita": -90, "pe_d": (0.4, -0.5, -1.2), "pe_e": (0.4, -0.5, -1.2), "ponta_d": -22, "ponta_e": -22},
    "deitado_lado": {"deita": -90, "rola": -62, "pe_d": (0, 4.0, 5.5), "pe_e": (0, 3.0, 1.0)},
    "deitado_frente": {"deita": 90, "pe_d": (0.4, -0.5, 0.8), "pe_e": (0.4, -0.5, 0.8), "ponta_d": -50, "ponta_e": -50},
}
NUMS = tuple(k for k, v in M.NEUTRAL.items() if not isinstance(v, tuple))
VECS = tuple(k for k, v in M.NEUTRAL.items() if isinstance(v, tuple))
HAND = ("mao_d", "mao_e")
STEP = ("objeto_d", "objeto_e", "olhos")            # não se interpolam: valem a partir do quadro em que aparecem
AXIS = ("eixo_d", "eixo_e")
META = ("quadro", "postura", "texto", "ritmo", "maos", "nota")
OLHOS = ("abertos", "fechados", "sem")
RITMOS = {"suave": lambda t: 0.5 - 0.5 * math.cos(math.pi * t), "linear": lambda t: t,
          "acelera": lambda t: t * t, "freia": lambda t: 1 - (1 - t) ** 2, "segura": lambda t: 0.0}
TOP = {"nome", "titulo", "en", "quadros", "ms", "repete", "direcoes", "base", "chaves", "respira", "zero_en", "quadros_4", "ms_4", "maos_en"}


def die(path, msg):
    raise SystemExit(f"{path}: {msg}")


def library():
    return sorted(f[:-5] for f in os.listdir(LIB) if f.endswith(".json"))


def load(path):
    try:
        a = json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as e:
        die(path, f"o JSON tem um erro na linha {e.lineno}: {e.msg}")
    a["_path"] = os.path.abspath(path)
    validate(a, path)
    return a


def hand_target(v, where):
    """As formas de dizer onde fica a mão, todas levadas ao alvo de manequim.solve."""
    if v in (None, "lado", "solto"):
        return {"ang": None}
    if isinstance(v, str):
        v = {"em": v}
    if isinstance(v, (list, tuple)):
        if len(v) == 4 and isinstance(v[0], str):
            v = {"em": v[0], "mais": list(v[1:])}
        elif len(v) == 3 and all(isinstance(x, (int, float)) for x in v):
            v = {"em": [float(x) for x in v]}
        else:
            raise SystemExit(f"{where}: use \"boca\", [\"boca\", fora, cima, frente], [fora, cima, frente] ou um objeto")
    if any(k in v for k in ("ergue", "abre", "cotovelo")):
        bad = set(v) - {"ergue", "abre", "cotovelo"}
        if bad:
            raise SystemExit(f"{where}: campo que não existe: {', '.join(sorted(bad))}")
        return {"ang": (float(v.get("ergue", 0)), float(v.get("abre", 0)), float(v.get("cotovelo", 16)))}
    bad = set(v) - {"em", "mais", "dobra", "no_cabo"}
    if bad or "em" not in v:
        raise SystemExit(f"{where}: " + (f"campo que não existe: {', '.join(sorted(bad))}" if bad else "falta \"em\""))
    if isinstance(v["em"], str) and v["em"] not in M.HANDS and v["em"] not in ("outra", "cabo"):
        raise SystemExit(f"{where}: lugar '{v['em']}' não existe. Há: lado, {', '.join(M.HANDS)}, outra, cabo")
    return dict(v)


def expand(raw, where):
    """Uma chave já com a postura e os atalhos resolvidos."""
    bad = set(raw) - set(NUMS) - set(VECS) - set(HAND) - set(STEP) - set(AXIS) - set(META)
    if bad:
        raise SystemExit(f"{where}: campo que não existe: {', '.join(sorted(bad))} (veja ACOES.md)")
    post = raw.get("postura", "em_pe")
    if post not in POSTURAS:
        raise SystemExit(f"{where}: postura '{post}' não existe. Há: {', '.join(POSTURAS)}")
    k = {n: M.NEUTRAL[n] for n in NUMS + VECS}
    k.update(POSTURAS[post])
    if "maos" in raw:
        k["mao_d"] = k["mao_e"] = raw["maos"]
    for n, v in raw.items():
        if n in META:
            continue
        k[n] = v
    for n in NUMS:
        if not isinstance(k[n], (int, float)):
            raise SystemExit(f"{where}: {n} é um número")
    for n in VECS:
        if not (isinstance(k[n], (list, tuple)) and len(k[n]) == 3):
            raise SystemExit(f"{where}: {n} é [fora, cima, frente]")
        k[n] = tuple(float(x) for x in k[n])
    for n in HAND:
        k[n] = hand_target(k.get(n), f"{where}, {n}")
    if k.get("olhos", "abertos") not in OLHOS:
        raise SystemExit(f"{where}: olhos é {', '.join(OLHOS)}")
    if raw.get("ritmo", "suave") not in RITMOS:
        raise SystemExit(f"{where}: ritmo é {', '.join(RITMOS)}")
    k["_postura"], k["_ritmo"], k["_texto"] = post, raw.get("ritmo", "suave"), raw.get("texto", "")
    return k


def validate(a, path="ação"):
    bad = {k for k in a if not k.startswith("_")} - TOP
    if bad:
        die(path, f"campo que não existe: {', '.join(sorted(bad))} (veja ACOES.md)")
    for k in ("nome", "en", "chaves"):
        if not a.get(k):
            die(path, f"falta \"{k}\"")
    n = a.setdefault("quadros", 8)
    if n not in (4, 8, 12, 16):
        die(path, "quadros é 8 (o padrão), 4, 12 ou 16")
    a.setdefault("ms", 150)
    a.setdefault("repete", True)
    a.setdefault("direcoes", ["SE"])
    for d in a["direcoes"]:
        if d not in ("S", "SE", "E", "NE", "N"):
            die(path, f"direção '{d}': gere S, SE, E, NE ou N; as da esquerda (SW, W, NW) são espelhos")
    qs = [k.get("quadro") for k in a["chaves"]]
    if any(not isinstance(q, int) or not 1 <= q <= n for q in qs) or qs != sorted(set(qs)):
        die(path, f"cada chave tem um \"quadro\" de 1 a {n}, em ordem e sem repetir")
    if qs[0] != 1:
        die(path, "a primeira chave é a do quadro 1")
    q4 = a.get("quadros_4")
    if q4 is not None and not (isinstance(q4, list) and len(q4) == 4 and all(isinstance(q, int) and 1 <= q <= n for q in q4)
                               and q4 == sorted(set(q4)) and q4[0] == 1):
        die(path, f"quadros_4 são 4 quadros de 1 a {n}, em ordem, a começar pelo 1")


# ------------------------------------------------------------------------------------------------ 4 ou 8 quadros
def auto_pick(a, n):
    """Os n quadros que contam a ação inteira: o primeiro, o último se ela toca uma vez, e entre os outros a escolha em
    que os quadros vizinhos ficam mais diferentes, com preferência pelos que têm chave."""
    poses = solve_all(a, M.BODIES["studio_64"])
    names = ("cabeca", "mao_d", "mao_e", "pe_d", "pe_e", "quadril")
    pts = np.array([[p.j[k] for k in names] for p in poses])
    dist = lambda i, j: float(np.sqrt(((pts[i] - pts[j]) ** 2).sum(-1)).max())
    keyed = {q - 1: bool(k["_texto"]) for q, k in keys_of(a)}
    total = len(poses)
    fixed = [0] if a["repete"] else [0, total - 1]
    best = None
    for mid in itertools.combinations([i for i in range(total) if i not in fixed], n - len(fixed)):
        ks = sorted(fixed + list(mid))
        pairs = list(zip(ks, ks[1:])) + ([(ks[-1], ks[0])] if a["repete"] else [])
        ds = [dist(i, j) for i, j in pairs]
        gaps = [(j - i) % total for i, j in pairs]
        score = min(ds) + 0.35 * sum(ds) / len(ds) + 0.8 * sum(1.0 if keyed.get(k) else 0.3 if k in keyed else 0 for k in mid) \
            - 0.5 * (max(gaps) - total / n)
        if best is None or score > best[0]:
            best = (score, ks)
    return best[1]


def as_frames(a, n):
    """A mesma ação, inteira, com n quadros (4 ou 8). Menos quadros: ficam os que contam a ação (quadros_4, ou os que a
    ferramenta escolhe). Mais: as chaves se espalham e os do meio saem por interpolação. O tempo de cada quadro muda junto."""
    total = a["quadros"]
    if n is None or n == total:
        return a
    if n not in (4, 8):
        raise SystemExit("os quadros são 4 ou 8")
    b = {k: v for k, v in a.items() if k not in ("quadros_4", "ms_4")}
    b["quadros"] = n
    b["ms"] = a["ms_4"] if n == 4 and a.get("ms_4") else int(round(a["ms"] * (total / n) ** 0.585 / 10.0)) * 10
    if n < total:
        b["_inteira"] = a
        b["_quais"] = [q - 1 for q in a["quadros_4"]] if n == 4 and a.get("quadros_4") else auto_pick(a, n)
    else:
        span = (lambda q: (q - 1) * n // total + 1) if a["repete"] else (lambda q: 1 + round((q - 1) * (n - 1) / (total - 1)))
        b["chaves"] = [dict(k, quadro=span(k["quadro"])) for k in a["chaves"]]
    return b


def keys_of(a):
    out = []
    for raw in a["chaves"]:
        merged = {**a.get("base", {}), **raw}
        if "maos" in raw:                       # as mãos da chave passam por cima das da base
            for h in HAND:
                if h not in raw:
                    merged.pop(h, None)
        elif "maos" in a.get("base", {}) and any(h in raw for h in HAND):
            for h in HAND:
                merged.setdefault(h, a["base"]["maos"])
            merged.pop("maos")
        out.append((raw["quadro"], expand(merged, f"{a['nome']}, quadro {raw['quadro']}")))
    return out


def frame_params(a):
    """Os quadros da ação: uma lista de poses com os números interpolados entre as chaves."""
    if "_quais" in a:                           # a versão com menos quadros: a ação inteira, só com os escolhidos
        full = frame_params(a["_inteira"])
        return [full[k] for k in a["_quais"]]
    n, loop = a["quadros"], a["repete"]
    keys = keys_of(a)
    sticky = {}
    for _, k in keys:                           # objeto e olhos valem até a próxima chave que os mudar
        for s in STEP:
            if s in k:
                sticky[s] = k[s]
            elif s in sticky:
                k[s] = sticky[s]
    out = []
    for f in range(1, n + 1):
        i = max(j for j, (q, _) in enumerate(keys) if q <= f)
        qa, ka = keys[i]
        if i + 1 < len(keys):
            qb, kb = keys[i + 1]
        elif loop:
            qb, kb = n + 1, keys[0][1]
        else:
            qb, kb = n + 1, ka
        t = RITMOS[ka["_ritmo"]]((f - qa) / float(qb - qa)) if qb > qa else 0.0
        p = {m: ka[m] + (kb[m] - ka[m]) * t for m in NUMS}
        p.update({m: tuple(x + (y - x) * t for x, y in zip(ka[m], kb[m])) for m in VECS})
        for h in HAND:
            p[h] = [(1.0, ka[h])] if t < 1e-6 or ka[h] == kb[h] else [(1 - t, ka[h]), (t, kb[h])]
        for s in STEP:
            if s in ka:
                p[s] = ka[s]
        for s in AXIS:
            va, vb = ka.get(s), kb.get(s)
            if va is not None and vb is not None:
                p[s] = tuple(x + (y - x) * t for x, y in zip(va, vb))
            elif va is not None:
                p[s] = tuple(va)
        if a.get("respira"):
            p["baixa"] += float(a["respira"]) * (0.5 - 0.5 * math.cos(2 * math.pi * (f - 1) / n))
        p["_chave"] = ka if f == qa else None
        p["_postura"] = ka["_postura"] if t < 0.5 else kb["_postura"]
        out.append(p)
    return out


def solve_all(a, body):
    poses = []
    for p in frame_params(a):
        s = M.solve(body, p)
        s.olhos = p.get("olhos", "abertos")
        s.p = p
        poses.append(s)
    return poses


# ------------------------------------------------------------------------------------------------ conferência
def report(a, body, poses):
    """Os problemas que dá para medir: mão ou pé que não alcança o alvo, salto entre quadros, ação parada, pé que
    escorrega. Devolve (avisos, linhas de informação)."""
    kl, ka, _ = M.scales(body)
    warn, info = [], []
    n = len(poses)
    for i, p in enumerate(poses, 1):
        for k, m in p.miss.items():
            who = {"mao_d": "a mão direita", "mao_e": "a mão esquerda", "pe_d": "o pé direito", "pe_e": "o pé esquerdo"}[k]
            warn.append(f"quadro {i}: {who} não alcança o alvo (faltam {m:.0f} blocos); aproxime o alvo ou mova o tronco")
    pairs = [(i, i + 1) for i in range(n - 1)] + ([(n - 1, 0)] if a["repete"] else [])
    names = ("cabeca", "mao_d", "mao_e", "pe_d", "pe_e", "quadril")
    biggest = 0.0
    top = 20 if n > 4 else 32                   # com 4 quadros cada passo é maior por natureza
    for i, j in pairs:
        for k in names:
            d = float(np.linalg.norm(poses[i].j[k] - poses[j].j[k])) / ka
            biggest = max(biggest, d)
            if d > top:
                what = {"cabeca": "a cabeça", "mao_d": "a mão direita", "mao_e": "a mão esquerda", "pe_d": "o pé direito",
                        "pe_e": "o pé esquerdo", "quadril": "o quadril"}[k]
                warn.append(f"do quadro {i + 1} para o {j + 1} {what} salta {d:.0f} blocos; num golpe é normal, num gesto calmo"
                            + (" ponha uma chave no meio" if n > 4 else " escolha outros quadros em quadros_4, ou use 8"))
    if biggest < 0.4:
        warn.append("quase nada se move (menos de meio bloco por quadro): a animação vai parecer parada")
    info.append(f"maior movimento entre dois quadros: {biggest:.0f} blocos")
    return warn, info


# ------------------------------------------------------------------------------------------------ a pose em palavras
def _height(y, body, pose):
    """A altura de um ponto no corpo daquele quadro, medida contra as juntas do próprio quadro."""
    j = pose.j
    hy, hr = j["cabeca"][1], body["head_ry"]
    if y > hy + hr * 0.85:
        return "above the head"
    if y > hy + hr * 0.15:
        return "at eye and forehead height"
    if y > hy - hr * 0.75:
        return "at mouth height"
    if y > j["peito"][1] + body["chest_ry"] * 0.35:
        return "at shoulder height"
    if y > j["cintura"][1] + body["waist_ry"] * 0.7:
        return "at chest height"
    if y > j["quadril"][1] - 1.5 * body["cell"] / 64:
        return "at waist height"
    if y > 6.0 * body["cell"] / 64:
        return "below the hips"
    return "down at the ground"


NAMED = {"cintura": "resting on the hip, elbow out", "boca": "at the mouth", "queixo": "on the chin", "olhos": "over the eyes",
         "testa": "on the forehead", "orelha": "at the ear", "cabeca": "on top of the head", "nuca": "behind the head",
         "ombro_oposto": "folded across the chest", "juntas": "joined with the other hand in front of the chest",
         "barriga": "in front of the belly", "peito": "close in front of the chest", "joelho": "resting on the knee",
         "outra": "together with the other hand", "cabo": "gripping the same handle as the other hand",
         "chao": "touching the ground in front"}


def _hand_words(body, pose, side):
    tg = pose.p[f"mao_{side}"]
    if len(tg) == 1 and "ang" in tg[0][1] and tg[0][1]["ang"] is None:
        return "hanging relaxed at the side"
    if len(tg) == 1 and isinstance(tg[0][1].get("em"), str) and tg[0][1]["em"] in NAMED \
            and max(abs(float(x)) for x in tg[0][1].get("mais", (0,))) <= 3.2 \
            and (tg[0][1]["em"] != "cabeca" or sum(abs(float(x)) for x in tg[0][1].get("mais", (0,))) <= 4):   # ao lado da cabeça não é em cima dela
        return NAMED[tg[0][1]["em"]]
    s = -1.0 if side == "d" else 1.0
    kc = M.scales(body)[1] if body.get("reta") else body["cell"] / 64.0     # no heroic_128 o braço é curto para o quadro
    Bi = getattr(pose, "Hroot", np.eye(3)).T
    v = Bi @ (pose.j[f"mao_{side}"] - pose.j[f"ombro_{side}"])
    fwd, out = v[2] / kc, s * v[0] / kc
    words = [_height(pose.j[f"mao_{side}"][1], body, pose)]
    if fwd > 10:
        words.append("arm stretched forward")
    elif fwd > 5:
        words.append("in front of the body")
    elif fwd < -4:
        words.append("behind the body")
    if out > 8:
        words.append("out to the side")
    elif out < -5:
        words.append("across the body")
    return ", ".join(words)


POSTURE_EN = {
    "sentado": "seated upright on an INVISIBLE seat, knees bent, feet on the floor",
    "sentado_chao": "sitting on the ground, legs out in front", "pernas_cruzadas": "sitting cross-legged on the ground",
    "agachado": "crouching low, knees bent", "ajoelhado": "kneeling on the right knee, left foot forward",
    "ajoelhado_dois": "kneeling upright on both knees", "sentado_calcanhares": "sitting back on the heels, knees on the ground",
    "deitado_costas": "lying on the back", "deitado_lado": "lying on one side", "deitado_frente": "lying face down",
}


def _prop_words(pose, side):
    """O objeto na mão e, se for comprido, para onde ele aponta."""
    p = pose.p
    if not p.get(f"objeto_{side}"):
        return ""
    spec = M.prop_spec(p, side)
    name = re.sub(r"\s*\(.*?\)", "", spec["en"])
    long = any(q[0] == "cabo" and q[2] - q[1] >= 6 for q in spec["pecas"])
    if not long:
        return f" holding {name}"
    ang = p.get(f"eixo_{side}") or spec.get("eixo") or (90, 0)
    e = ang[0] % 360
    i = int(((e + 22.5) % 360) // 45)
    where = ("straight down", "forward and down", "straight forward", "forward and up", "straight up", "up and back",
             "straight back", "back and down")[i]
    if abs(ang[1]) > 40 and 30 < e < 150:
        where += ", turned across the body" if ang[1] < 0 else ", turned outward"
    return f" holding {name}, its far end pointing {where}"


def describe(a, body, pose, k):
    """A linha de um quadro no prompt: o que a ação diz dele (o texto da chave) e os fatos lidos das juntas."""
    p = pose.p
    kc = M.scales(body)[0] if body.get("reta") else body["cell"] / 64.0
    parts = []
    key = p.get("_chave")
    post = POSTURE_EN.get(p["_postura"])
    if post:
        parts.append(post)
    if p["deita"] > -60 and p["deita"] < 60:
        if p["tronco"] >= 60:
            parts.append(f"torso bent far forward, about {round(p['tronco'] / 5) * 5} degrees")
        elif p["tronco"] >= 9:
            parts.append(f"torso leaning forward about {round(p['tronco'] / 5) * 5} degrees")
        elif p["tronco"] <= -7:
            parts.append(f"torso leaning back about {round(-p['tronco'] / 5) * 5} degrees")
        if abs(p["tronco_lado"]) >= 8:
            parts.append("torso tilted to the character's " + ("LEFT" if p["tronco_lado"] > 0 else "RIGHT"))
        if abs(p["tronco_gira"]) >= 14:
            parts.append("chest twisted to the character's " + ("LEFT" if p["tronco_gira"] > 0 else "RIGHT"))
    if p["cabeca"] >= 12:
        parts.append("head bowed, looking down")
    elif p["cabeca"] <= -10:
        parts.append("head tipped back, looking up")
    if abs(p["cabeca_gira"]) >= 18:
        parts.append("face turned to the character's " + ("LEFT" if p["cabeca_gira"] > 0 else "RIGHT"))
    r, l = _hand_words(body, pose, "d"), _hand_words(body, pose, "e")
    r, l = r + _prop_words(pose, "d"), l + _prop_words(pose, "e")
    if r == l:
        parts.append(f"both hands {r}")
    else:
        parts.append(f"RIGHT hand (Bright Silver arm) {r}; LEFT hand (Deep Slate arm) {l}")
    if p["_postura"] in ("em_pe", "passo", "base_larga"):
        air = p["ar"]
        lr, ll = p["pe_d"][1], p["pe_e"][1]
        gap = (p["pe_e"][2] - p["pe_d"][2])
        if air >= 2:
            parts.append(f"both feet in the air, about {round(air * kc)} blocks off the ground")
        elif lr >= 2 or ll >= 2:
            parts.append(("RIGHT" if lr > ll else "LEFT") + f" foot lifted about {round(max(lr, ll) * kc)} blocks")
        if abs(gap) >= 5:
            parts.append(("LEFT" if gap > 0 else "RIGHT") + " foot well forward")
        if p["baixa"] >= 4:
            parts.append("knees bent, body lowered")
    if p.get("olhos") == "fechados":
        parts.append("eyes closed")
    line = "; ".join(parts)
    said = (key or {}).get("_texto", "")
    if said:
        line = said.strip().rstrip(".") + ". Exactly: " + line
    return f"- Frame {k}: {line[0].upper()}{line[1:]}."


def straight_legs(pose):
    """As pernas que estão retas na pose: as letras dos lados (d, e)."""
    out = ""
    for side in "de":
        h, k, a = pose.legs[side][:3]
        u, v = k - h, a - k
        c = float(u @ v) / max(1e-6, float(np.linalg.norm(u) * np.linalg.norm(v)))
        if c > math.cos(math.radians(8)):
            out += side
    return out


def props_used(a):
    """Os objetos de mão da ação, em inglês, sem repetir."""
    out = []
    for _, k in keys_of(a):
        for s in ("objeto_d", "objeto_e"):
            o = k.get(s)
            if o:
                en = o["en"] if isinstance(o, dict) else M.PROPS[o]["en"]
                hand = "RIGHT" if s.endswith("d") else "LEFT"
                if (en, hand) not in out:
                    out.append((en, hand))
    return out
