"""O visual da pintura: como o prompt pede o traço, os tons e o tamanho do pixel.

- energia (padrão): efeito pequeno de pixel grosso, fitas rasgadas em poucas cores chapadas e fortes, quase preto entre elas.
- pintado: efeito grande de pixel fino, com volume, dobras e muitos tons por parte.

As cores são outra escolha: qualquer rampa de cores.py entra em qualquer visual. No 'energia' o texto das cores sai das rampas, e
o traço vem da guia rasgada (fios.py)."""

import cores as C

VISUAIS = ("energia", "pintado")
GRADES = {"energia": {"16:9": (112, 63), "4:3": (96, 72), "1:1": (64, 64)},
          "pintado": {"16:9": (192, 108), "4:3": (144, 108), "1:1": (128, 128)}}
CORES = {"energia": 14, "pintado": 32}         # no máximo tantas cores depois de ler a pintura

# cada rampa em palavras: quase preto, escuro, corpo, aceso, realce, o ponto mais claro
EN = {
    "neon": ["near-black violet", "very dark purple", "electric violet", "hot magenta", "light neon pink", "near-white pink"],
    "eletrico": ["near-black navy", "very dark blue", "electric blue", "bright azure", "light icy cyan", "near-white blue"],
    "brasa": ["near-black wine", "dark blood red", "vermilion", "hot orange", "golden yellow", "near-white cream"],
    "ouro": ["near-black brown", "dark bronze", "deep amber", "bright gold", "pale yellow", "near-white cream"],
    "sangue": ["near-black red", "dark wine", "crimson", "bright scarlet", "light coral", "near-white peach"],
    "rosa": ["near-black plum", "dark purple", "deep fuchsia", "hot pink", "light pink", "near-white pink"],
    "violeta": ["near-black indigo", "dark purple", "violet", "bright lavender-violet", "pale lilac", "near-white lilac"],
    "azul": ["near-black navy", "dark blue", "royal blue", "bright sky blue", "pale blue", "near-white blue"],
    "gelo": ["near-black blue", "dark steel blue", "cold blue", "bright icy cyan", "pale aqua", "near-white aqua"],
    "aqua": ["near-black teal", "dark teal", "deep sea green", "bright mint", "pale mint", "near-white mint"],
    "veneno": ["near-black green", "dark forest green", "poison green", "acid lime", "pale yellow-lime", "near-white lime"],
    "fumaca": ["near-black gray", "dark gray", "smoke gray", "mid gray", "light gray", "off-white"],
    "poeira": ["dark umber", "brown", "tan brown", "sand", "light sand", "cream"],
    "sombra": ["near-black violet", "very dark purple", "dusky purple", "muted violet", "dull lavender", "pale lavender"],
}


def grade_de(visual, formato):
    return list(GRADES[visual][formato])


def _tons(spec):
    hx = ["#%02X%02X%02X" % tuple(int(round(v)) for v in c) for c in C.rampa(spec)]
    nomes = EN.get(spec) if isinstance(spec, str) else None
    return [f"{n} {h}" for n, h in zip(nomes, hx)] if nomes else hx


def cor_en(cores, onde="The parts farthest from the hottest spot change"):
    """As cores do efeito em inglês, tiradas das rampas: o papel de cada tom, e onde a segunda família entra."""
    fam = list(cores.values())
    t = _tons(fam[0])
    s = (f"filling the space between the strands, everywhere: {t[1]}; {t[0]} only in the deepest shadow or in a dark core; "
         f"most of the strands: {t[2]}; lit strands: {t[3]}; "
         f"thin highlights: {t[4]}; and {t[5]} ONLY in the one hottest spot")
    if len(fam) > 1:
        u = _tons(fam[1])
        s += (f". {onde} to a second family, in clean flat steps: {u[1]}, {u[2]}, {u[3]} "
              f"and {u[4]}")
    return s
