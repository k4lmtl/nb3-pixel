"""O prompt da pintura única para o site grátis, montado do efeito.json. Em inglês, como nas outras skills nb3."""

import numpy as np

import chave as K
import cores as C
import visual as V


def _hex(c):
    return "#%02X%02X%02X" % tuple(int(v) for v in c)


def _proibe(ch, dist, cores):
    """As cores vizinhas do fundo também não entram, a menos que o efeito precise delas."""
    if ch == "ciano":                                                      # o verde de um veneno e o azul de um raio ficam
        rs = np.concatenate([C.rampa(v) for v in cores.values()])
        viz = " and ".join("no " + K.EN[c] for c in ("verde", "azul") if K.distancia(rs, c) > 45)
    else:
        viz = {"magenta": "no pure pink-violet", "verde": "no other green", "azul": "no other blue"}[ch]
    return f"No {K.EN[ch]}" + (f", {viz}" if viz and dist >= 75 else "") + " inside the effect itself."


def pintura(e, ch, dist, px, estilo_txt="", man=None):
    """O pedido do visual 'pintado', com o manequim liso ou só com texto."""
    gw, gh = e["grade"]
    w, h = e["ocupa"]
    cinza = {}
    if man:
        import manequim as M
        for p in man["partes"]:
            tons = sorted({int(f.get("tom", p["tom"])) for f in p["formas"]})
            cinza[p["nome"]] = "small " + M.CINZA_EN[tons[-1]] + " blocks" if all(f["forma"] == "pedacos" for f in p["formas"]) else M.CINZA_EN[p["tom"]]
    partes = "\n".join(f"{i}. {p['nome_en'].upper()}" + (f" ({cinza[p['nome']]} in Image 1)" if p["nome"] in cinza else "") + f": {p['en'].strip().rstrip('.')}."
                       for i, p in enumerate(e["partes"], 1))
    guia = "" if not man else """

IMAGE 1 is a plain gray placeholder. It is NOT artwork and NOT a style to follow. Take ONLY these from it:
- the place, size and direction of the effect in the image, and its overall proportions
- which part goes where: each flat gray shape marks one part (see THE PARTS)
Throw away everything else: its grays, its flat fills, its simple smooth outlines, its emptiness. Repaint the whole thing from nothing, in full color, much richer than the placeholder: break the simple outlines into living shapes, and fill every part with strokes, folds, light and shadow. No gray from Image 1 may remain, and nobody should be able to tell a placeholder was used."""
    onde = "at the same place as in Image 1; nothing touches the image border" if man else "centered, with plenty of empty background on all sides"
    regras = "".join(f"\n- {r.strip().rstrip('.')}." for r in e.get("regras_en") or [])
    if regras:
        regras = "\n\nWHAT MAKES IT GOOD (learned from the reference):" + regras
    quando = ("" if e["repete"] else
              "\nIt shows the PEAK moment: the biggest, fullest, brightest instant. Not the start, not the smoke at the end.")
    corte = ("It will be cut into separate parts and each part will be animated, so every part must be easy to tell apart by its COLOR and by the DIRECTION of its brushwork, never by empty space."
             if e["repete"] else
             "It will be animated from this one image: it grows into this moment, then opens, cools down and breaks up.")
    return f"""Create a NEW {e['formato']} image: ONE single large pixel-art painting of {e['en'].strip().rstrip('.')}, a visual effect for a game. One drawing only, no frames, no sequence, no variations.{quando}{guia}

Paint it freely and richly, like a master pixel artist: this is a hero effect, the best-looking thing in the game. {corte}

THE PARTS (all of them visible, each with its own shape and brushwork):
{partes}

ONE SOLID EFFECT: the parts touch, overlap and flow into each other like one continuous thing. NO empty strips, NO holes and NO background showing between them.{regras}

COLOR:
- {e['cor_en'].strip().rstrip('.')}.
- At least 6 tones from dark to light inside every part. The light comes from inside: NO white, light or black outline around any shape.
- NO soft glow, NO haze, NO transparency, NO gradient blur: the game adds the glow later.{estilo_txt}

STRICT GRID LOCK:
- The whole image is ONE {gw}x{gh} grid of coarse virtual pixel blocks: each block is about {px:.0f}x{px:.0f} image pixels, a crisp solid square. ZERO sub-pixel lines, no detail smaller than one block, ZERO anti-aliasing, ZERO blur.
- The whole effect is about {w} blocks wide and {h} blocks tall, {onde}.
- 100% flat solid {_hex(K.CHAVES[ch])} {K.EN[ch]} background, only AROUND the effect, never inside it. {_proibe(ch, dist, e["cores"])}
- ZERO stars, ZERO scenery, ZERO characters, ZERO ground, ZERO frame borders, ZERO text or numbers."""


def rasgada(e, ch, dist, px, man, estilo_txt=""):
    """O pedido que vai com a guia rasgada (fios.py): a guia já diz lugar, tamanho, pixel e traço; o texto só cuida de cor, contraste
    e energia. Descrever forma por forma aqui estraga: o site desenha as palavras em vez da guia."""
    f = man.get("fios") or {}
    x = (man.get("pintura") or {}).get("energia") or {}
    gw, gh = e["grade"]
    fino = gw > 150
    tam = (f"the size of the square pixels: they are {'SMALL' if fino else 'BIG'}, the whole image is one {gw}x{gh} grid of {px:.0f}x{px:.0f} blocks. "
           + ("Do not enlarge the drawing and do not make the pixels bigger" if fino else "Every block is one crisp square: no detail smaller than a block, and do not enlarge the drawing"))
    fluxo = f.get("fluxo_en", f"Turn the rough noise into clean, sharp, flowing strands of {f.get('materia', 'energy')} that run the way they already run in the sketch, "
                              "brilliant ones right against deep dark ones. Let them come loose, curl and snap at the edges.")
    fam = list(e["cores"].values())
    dele = fam == (f.get("cores") or list((x.get("cores") or (man.get("pintura") or {}).get("cores") or {}).values()))       # as frases do manequim valem com as cores dele
    outra = next((o for o in f.get("outras_cores") or [] if o["cores"] == fam), {})
    pronta = f.get("cor_en") if dele else outra.get("cor_en")
    en = ("" if dele else outra.get("en") or f.get("en_sem_cor")) or f.get("en") or e["en"].strip().rstrip(".")
    if "neon" not in fam:
        en = en.replace("neon ", "")
    if pronta:
        cor = list(pronta)
    else:
        t = V._tons(fam[0])
        cor = ([] if len(fam) > 1 else ["Six flat colors, nothing in between: " + ", ".join(t) + "."])
        cor += [f"White in the sketch becomes {t[5]}, and light gray becomes {t[4]}.",
               f"Mid grays become {t[3]} and {t[2]}: together they are most of the drawing.",
               f"Dark gray becomes {t[1]}, always clearly colored. Black stays {t[0]}."]
        if len(fam) > 1:
            u = V._tons(fam[1])
            cor.append(f"{(x.get('segunda') or 'The parts farthest from the hottest spot change')} to a second family, light for light and dark for dark: {u[4]}, {u[3]}, {u[2]}, {u[1]}.")
        cor += (f.get("onde_cor") or []) if dele else []
        cor.append("The light is uneven: the brightest zone stands out, and from there it falls off fast into the dark tones.")
    s = np.concatenate([C.matiz(C.rampa(v)[1:4])[1] for v in fam])
    if np.median(s) < 0.6:                                               # poeira, aço: pedir cor viva aqui muda a paleta
        cor.append("Keep exactly these muted colors, solid and clean, with strong contrast between light and dark. Do not make them more vivid, and leave none of the neutral gray from the sketch.")
    else:
        cor.append("Colors are saturated and glowing, never gray, never pastel all over. No gray from the sketch remains.")
    fura = f.get("furos") or any((q.get("fios") or {}).get("furos") for p in man["partes"] for q in p["formas"])
    vaos = (f"Where the sketch shows {K.EN[ch]} between the torn pieces, the {K.EN[ch]} stays: clean gaps, with hard edges." if fura else
            f"Inside the effect there is no {K.EN[ch]}: between the bright strands there is always a dark strand.")
    quando = "" if e["repete"] else " It shows the peak moment, the biggest and brightest instant."
    return f"""Repaint IMAGE 1 as a finished pixel-art game effect: {en}. Same {e['formato']} image, one single drawing.{quando}

IMAGE 1 is a gray sketch. Keep from it:
- the position, the size, the direction and the proportions of everything, with the same empty space around it
- {tam}
- the ragged outline, the torn strands and the loose bits

Improve everything else. The sketch only gives light and dark; you bring color, energy and the hand of a master pixel artist. {fluxo}

COLOR
""" + "\n".join("- " + c for c in cor) + f"""{estilo_txt}

{vaos} No outline around the shape. No blur, no soft halo, no gradient and no transparency, because the game adds the glow later.
The background stays 100% flat solid {_hex(K.CHAVES[ch])} {K.EN[ch]}, and no color of the effect comes close to it. No stars, no scenery, no characters, no text."""
