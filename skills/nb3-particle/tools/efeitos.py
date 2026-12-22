"""Um efeito num arquivo JSON: ler, conferir e desenhar os quadros. As camadas são as de camadas.py; veja EFEITOS.md."""

import json
import os

import numpy as np

import camadas as K
import cores as C

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(SKILL, "efeitos")
QUADROS = (4, 8, 12, 16)
LADO = (8, 128)

MODELO = {
    "nome": "", "titulo": "", "en": "", "w": 48, "h": 48, "centro": [0.5, 0.5], "quadros": 8, "duracao": 640, "repete": True,
    "cores": {"principal": "brasa", "segunda": "violeta"}, "brilho": {"raio": 0.14, "forca": 0.8}, "contorno": False,
    "regras": [], "regras_en": [], "momentos_en": [], "aceita": [], "camadas": [],
}
# o que cada camada aceita além de tipo, cor, cor2, mistura, contraste, tons, luz, ini, fim, x, y e semente
CAMPOS = {
    "nucleo": "r r2 cheio aro reflexo lado pulso voltas achatado",
    "disco": "r inclina achatado parte simetria voltas sentido fios fio torce lado doppler rasgo",
    "espiral": "r inclina achatado bracos torce voltas sentido vao claro abre",
    "anel": "r inclina achatado grosso rasgo tremor casas parado simetria voltas freia parte",
    "clarao": "r em pontas miolo",
    "corte": "r angulo varre grosso",
    "particulas": "n move forma tam vida r angulo inclina achatado gira cai altura balanca peso espalha voltas sentido grosso parte",
}
COMUNS = "depois tipo cor cor2 mistura contraste tons luz ini fim x y semente nota".split()


def biblioteca():
    return sorted(f[:-5] for f in os.listdir(LIB) if f.endswith(".json")) if os.path.isdir(LIB) else []


def problemas(e):
    out = []
    for k in ("w", "h"):
        if not (isinstance(e.get(k), int) and LADO[0] <= e[k] <= LADO[1]):
            out.append(f"{k} é o tamanho do quadro em pixels do jogo, de {LADO[0]} a {LADO[1]}")
    if e.get("quadros") not in QUADROS:
        out.append(f"quadros: {', '.join(map(str, QUADROS))}")
    if not e.get("camadas"):
        out.append("o efeito não tem camadas (veja EFEITOS.md, ou parta de um pronto com --from)")
    for nome, r in (e.get("cores") or {}).items():
        try:
            C.rampa(r)
        except SystemExit as x:
            out.append(f"cores.{nome}: {x}")
    if "principal" not in (e.get("cores") or {}):
        out.append("cores precisa de 'principal'")
    for i, c in enumerate(e.get("camadas") or [], 1):
        t = c.get("tipo")
        if t not in K.TIPOS:
            out.append(f"camada {i}: tipo '{t}' não existe: {', '.join(K.TIPOS)}")
            continue
        extra = set(c) - set(COMUNS) - set(CAMPOS[t].split())
        if extra:
            out.append(f"camada {i} ({t}): campo que ela não lê: {', '.join(sorted(extra))}. Lê: {CAMPOS[t]}")
        if e.get("repete") and float(c.get("voltas", 1)) != int(c.get("voltas", 1)):
            out.append(f"camada {i} ({t}): voltas tem de ser um número inteiro num efeito que repete, senão a volta não fecha")
        for k in ("cor", "cor2"):
            v = c.get(k)
            if isinstance(v, str) and v not in (e.get("cores") or {}) and v not in C.RAMPAS:
                out.append(f"camada {i} ({t}): {k} '{v}' não está em cores nem é uma rampa: {', '.join(C.RAMPAS)}")
        formas = c.get("forma", "ponto")
        for f in [formas] if isinstance(formas, str) else formas:
            if f not in K.FORMAS:
                out.append(f"camada {i}: forma '{f}' não existe: {', '.join(K.FORMAS)}")
    return out


def ler(ref):
    """Um efeito pela pasta (efeito.json dentro), pelo arquivo ou pelo nome de um pronto."""
    p = ref
    if os.path.isdir(p):
        p = os.path.join(p, "efeito.json")
    elif not os.path.exists(p):
        p = os.path.join(LIB, ref + ".json")
    if not os.path.exists(p):
        raise SystemExit(f"não achei o efeito '{ref}'. Prontos: {', '.join(biblioteca())}")
    try:
        e = json.load(open(p, encoding="utf-8"))
    except json.JSONDecodeError as x:
        raise SystemExit(f"{p} não é um JSON válido: {x}")
    e = {**json.loads(json.dumps(MODELO)), **e}
    e["_path"] = os.path.abspath(p)
    ruim = problemas(e)
    if ruim:
        raise SystemExit(f"o efeito {p} tem problemas:\n  " + "\n  ".join(ruim))
    return e


def ms(e, n):
    """O tempo de cada quadro: a duração é a mesma em 4, 8, 12 ou 16 quadros. GIF anda de 10 em 10 ms."""
    return max(40, int(round(e["duracao"] / n / 10)) * 10)


def tamanho(e, tam=None):
    """(w, h) do quadro; tam muda o lado maior e o resto acompanha."""
    if not tam:
        return e["w"], e["h"]
    f = tam / max(e["w"], e["h"])
    return max(LADO[0], round(e["w"] * f)), max(LADO[0], round(e["h"] * f))


def rampas(e):
    return {k: C.rampa(v) for k, v in e["cores"].items()}


def desenha(e, n=None, tam=None, camadas=None):
    """[(quadro RGBA, brilho RGBA)] de todos os quadros."""
    n = n or e["quadros"]
    w, h = tamanho(e, tam)
    R = min(w, h) / 2 * e.get("regua", 1.0)
    T = K.Tela(w, h, e["centro"][0] * w, e["centro"][1] * h, R, rampas(e))
    out = []
    quando = next((c.get("em", 0.0) for c in e["camadas"] if c["tipo"] == "clarao"), None)
    for i in range(n):
        t = K.Tempo(i, n, e["repete"], quando)
        q = K.Quadro(w, h)
        for c in e["camadas"] if camadas is None else camadas:
            K.TIPOS[c["tipo"]](T, q, c, t)
        if e.get("contorno"):
            K.contorna(q, rampas(e)["principal"][0].astype(np.uint8))
        b = e.get("brilho") or {}
        halo = K.brilho(q, max(0.8, b.get("raio", 0.14) * R), b.get("forca", 0.8)) if b.get("forca", 0.8) else np.zeros((h, w, 4), np.uint8)
        im = np.zeros((h, w, 4), np.uint8)
        im[..., :3][q.a] = q.rgb[q.a]
        im[..., 3][q.a] = 255
        out.append((im, halo))
    return out
