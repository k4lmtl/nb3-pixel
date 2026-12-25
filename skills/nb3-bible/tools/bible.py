"""Ferramentas da skill nb3-bible: a direção de arte do jogo, em docs/art-bible.md, para as skills nb3.

A bible é um texto que o usuário lê e aprova. As ferramentas só fazem o que é conta ou conferência: medir a arte que já
existe, pôr no arquivo a parte das skills nb3, levar as decisões ao pixel_estilo.json (que todas as skills nb3 já leem) e
montar o pedido de cada arte que falta. Nada é apagado nem trocado sem aparecer antes na tela.

    python bible.py doctor                                  (confere o ambiente; primeiro passo numa sessão nova)
    python bible.py scan    --game <jogo> [--sheet x.png]   (mede a arte, o motor e o que as skills nb3 já fizeram)
    python bible.py new     --game <jogo>                   (cria docs/art-bible.md, ou põe só a parte nb3 numa que já existe)
    python bible.py check   --game <jogo>                   (o que falta decidir, o que não bate, a arte nova sem registro)
    python bible.py apply   --game <jogo> [--write] [--replace light,outline]   (a tabela Estilo -> pixel_estilo.json)
    python bible.py status  --game <jogo>                   (o que falta fazer e quantas imagens são geradas à mão)
    python bible.py brief   --game <jogo> --item "Morcego"  (o pedido de uma arte: a skill, o comando e o que respeitar)
    python bible.py style   --from <jogo> [--palette-from x.png] [--anchor x.png]   (igual ao das outras skills nb3)
"""

import argparse
import json
import math
import os
import re
import shutil
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import doctor as DOC  # noqa: E402

if "doctor" not in sys.argv[1:2]:
    import numpy as np  # noqa: E402
    from PIL import Image  # noqa: E402

    import estilo as ES  # noqa: E402
    import palette as PAL  # noqa: E402

BIBLE = os.path.join("docs", "art-bible.md")
MODELO = os.path.join(HERE, "..", "MODELO.md")
SECAO = "Conjunto nb3"
IMAGENS = (".png", ".gif", ".webp", ".bmp", ".jpg", ".jpeg")
PULA = {".git", ".godot", ".import", "node_modules", "addons", "Library", "Temp", "__pycache__", "venv", ".venv"}
VAZIO = {"", "-", "—", "…", "...", "?", "a decidir", "(a decidir)", "vazio", "(vazio)"}

# campos da tabela Estilo: os que vão para o pixel_estilo.json e os que ficam só na bible
NO_JSON = ("arch", "view", "tile", "palette", "light", "outline", "shading", "palette_hex", "anchor")
SO_BIBLE = {"direcoes": ("4", "8", "2"), "quadros": ("4", "8"), "luz_do_jogo": ("sim", "não")}
FACA = {"nb3-humanoid": "walk.py", "nb3-non-humanoid": "cria.py", "nb3-object": "obj.py", "nb3-scene": "cena.py",
        "nb3-complement": "comp.py", "nb3-particle": "fx.py", "nb3-light": "luz.py"}
# skills que mudaram de nome: uma bible escrita antes continua valendo
NOMES_ANTIGOS = {"nb3-objects": "nb3-object", "nb3-objects-beta": "nb3-object"}
# opções que a coluna Opções pode levar, por skill (as do comando que cria a arte)
FLAGS = {"nb3-humanoid": {"--arch", "--view"}, "nb3-non-humanoid": {"--body", "--tipo", "--size", "--view"},
         "nb3-object": {"--kind", "--view", "--arch"}, "nb3-scene": {"--tile", "--view", "liso"},
         "nb3-complement": {"--frames", "--dirs"}, "nb3-light": {"--faces", "--strength"},
         "nb3-particle": {"--from", "--colors", "--frames", "--size", "--lock"}}
ESTADOS = ("feito", "falta", "futuro", "sugestão")

# direções que se geram (as outras são espelhos), pela quantidade
DIRS = {1: "R", 3: "S,E,N", 5: "S,SE,E,NE,N"}

CICLOS_GENTE = {"andar": "walk", "walk": "walk", "correr": "run", "run": "run", "parado": "idle", "idle": "idle"}
CICLOS_BICHO = {"parado": "idle", "idle": "idle", "mover": "move", "andar": "move", "voar": "move", "move": "move",
                "correr": "run", "run": "run", "atacar": "attack", "ataque": "attack", "attack": "attack", "dano": "hurt",
                "levar dano": "hurt", "hurt": "hurt", "morte": "death", "morrer": "death", "death": "death"}


# ---------------------------------------------------------------- ler a bible
def plano(s):
    """Sem acento, minúsculo e sem marcação, para comparar nomes."""
    s = unicodedata.normalize("NFD", str(s))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[*`]", "", s)).strip().lower()


def slug(s, sep="_"):
    return re.sub(r"[^a-z0-9]+", sep, plano(s)).strip(sep) or "arte"


def vazio(v):
    return plano(v) in {plano(x) for x in VAZIO}


def celulas(linha):
    partes = re.split(r"(?<!\\)\|", linha.strip().strip("|") if not linha.strip().endswith("\\|") else linha.strip()[1:])
    return [p.replace("\\|", "|").strip() for p in partes]


class Bible:
    def __init__(self, path):
        self.path = path
        self.existe = os.path.exists(path)
        self.texto = open(path, encoding="utf-8").read() if self.existe else ""
        self.secoes = []   # (nível, título, [linhas])
        cerca = False
        limpo = re.sub(r"<!--.*?-->", "", self.texto, flags=re.S)
        for antigo, novo in NOMES_ANTIGOS.items():             # só na leitura: o arquivo do usuário fica como está
            limpo = re.sub(rf"\b{re.escape(antigo)}\b(?!-)", novo, limpo)
        for ln in limpo.splitlines():
            if ln.lstrip().startswith("```"):
                cerca = not cerca
            m = None if cerca else re.match(r"^(#{1,6})\s+(.*?)\s*#*$", ln)
            if m:
                self.secoes.append((len(m.group(1)), m.group(2), []))
            elif self.secoes:
                self.secoes[-1][2].append(ln)

    def indice(self, titulo, dentro=None):
        """Acha a seção pelo começo do título; dentro limita às subseções de outra."""
        ini, fim = 0, len(self.secoes)
        if dentro is not None:
            i = self.indice(dentro)
            if i is None:
                return None
            ini = i + 1
            fim = next((k for k in range(ini, len(self.secoes)) if self.secoes[k][0] <= self.secoes[i][0]), len(self.secoes))
        for k in range(ini, fim):
            if plano(self.secoes[k][1]).startswith(plano(titulo)):
                return k
        return None

    def linhas(self, titulo, dentro=None):
        i = self.indice(titulo, dentro)
        return self.secoes[i][2] if i is not None else []

    def corpo(self, titulo, dentro=None):
        return "\n".join(self.linhas(titulo, dentro)).strip()

    def tabela(self, titulo, dentro=None):
        """Lista de dicionários {coluna sem acento: valor}. Linhas sem a primeira célula ficam de fora."""
        rows = [celulas(x) for x in self.linhas(titulo, dentro) if x.strip().startswith("|")]
        if len(rows) < 2:
            return []
        cab = [plano(c) for c in rows[0]]
        out = []
        for r in rows[1:]:
            if all(re.fullmatch(r":?-{2,}:?", c) for c in r if c) and any(r):
                continue
            d = dict(zip(cab, r + [""] * (len(cab) - len(r))))
            if any(not vazio(v) for v in d.values()):
                out.append(d)
        return out

    @property
    def tem_nb3(self):
        return self.indice(SECAO) is not None

    def estilo(self):
        """A tabela Estilo: {campo: valor já no tipo certo}; só o que foi decidido."""
        out = {}
        for r in self.tabela("Estilo", SECAO):
            k, v = plano(r.get("campo", "")).replace(" ", "_"), r.get("valor", "").strip().strip("`")
            if vazio(v):
                continue
            if k in ("tile", "shading"):
                m = re.match(r"\d+", v)
                v = int(m.group()) if m else v
            elif k == "palette_hex":
                v = [h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}", v)]
            elif k == "luz_do_jogo":
                v = "sim" if plano(v).startswith("s") else "não"
            elif k in ("direcoes", "quadros"):
                v = (re.findall(r"\d+", v) or [v])[0]
            out[k] = v
        return out

    def tamanhos(self):
        return [r for r in self.tabela("Tamanhos", SECAO) if not vazio(r.get("tipo", ""))]

    def inventario(self):
        out = []
        for r in self.tabela("Inventário"):
            nome = next((r[k] for k in r if k.startswith("elemento")), "")
            if vazio(nome):
                continue
            mov = next((r[k] for k in r if k.startswith("estatico")), "")
            est = next((r[k] for k in r if k.startswith("estado")), "")
            out.append({"familia": r.get("familia", ""), "nome": nome.strip("`* "), "papel": r.get("papel no jogo", ""), "acao": mov,
                        "estado": plano(est), "arquivo": r.get("arquivo", "").strip("` "),
                        "intencao": next((r[k] for k in r if k.startswith("intencao")), "")})
        return out

    def aceitos(self):
        """O que não bate e o usuário aceitou como está, uma linha por pendência, com as palavras do check."""
        return {x.strip()[2:].strip() for x in self.linhas("Aceitos", SECAO) if x.strip().startswith("- ")}

    def regra(self, el):
        """A linha de Tamanhos de um elemento: a do nome dele, senão a da família."""
        t = {plano(r["tipo"]): r for r in self.tamanhos()}
        return t.get(plano(el["nome"])) or t.get(plano(el["familia"]))


def abre(a):
    jogo = os.path.abspath(a.game)
    if not os.path.isdir(jogo):
        raise SystemExit(f"a pasta do jogo não existe: {jogo}")
    b = getattr(a, "bible", None)
    return jogo, Bible(os.path.abspath(b) if b else os.path.join(jogo, BIBLE))


def exige(b):
    if not b.existe:
        raise SystemExit(f"ainda não há {b.path}. Crie com: bible.py new --game <jogo>")
    if not b.tem_nb3:
        raise SystemExit(f"{b.path} não tem a seção '{SECAO}'. Acrescente, sem mexer no resto, com: bible.py new --game <jogo>")


# ---------------------------------------------------------------- scan
def anda(jogo):
    for d, subs, fs in os.walk(jogo):
        subs[:] = sorted(s for s in subs if s not in PULA and not s.startswith("."))
        for f in sorted(fs):
            yield os.path.join(d, f)


def rel(jogo, p):
    return os.path.relpath(p, jogo).replace(os.sep, "/")


def mede(path):
    """Tamanho, escala do pixel, cores e contorno de uma imagem."""
    im = Image.open(path)
    a = np.asarray(im.convert("RGBA"))
    h, w = a.shape[:2]
    if h * w > 4_000_000:
        return {"w": w, "h": h, "grande": True}
    k = 1
    for n in (2, 3, 4, 5, 6, 8, 10):
        if h % n == 0 and w % n == 0 and min(h, w) // n >= 8:
            b = a[::n, ::n]
            if (np.repeat(np.repeat(b, n, 0), n, 1) == a).all():
                k = n
    a = a[::k, ::k]
    m = a[..., 3] > 127
    out = {"w": w, "h": h, "pixel": k, "transp": round(100 * float((~m).mean())), "quadros": getattr(im, "n_frames", 1)}
    if not m.any():
        return dict(out, cores=0, top=[], contorno="vazia")
    uniq, n = np.unique(a[m][:, :3], axis=0, return_counts=True)
    out["cores"] = len(uniq)
    out["top"] = [PAL.to_hex(c) for c in uniq[np.argsort(-n)][:5]]
    if out["transp"] < 3:
        out["contorno"] = "—"
        return out
    pad = np.pad(m, 1)
    viz = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    borda, miolo = m & ~viz, m & viz
    lum = a[..., :3] @ np.array([0.299, 0.587, 0.114])
    preto = float((a[borda][:, :3].max(1) <= 12).mean())
    escuro = float((lum[borda] < (np.median(lum[miolo]) if miolo.any() else 128) * 0.6).mean())
    out["contorno"] = "preto" if preto > 0.7 else "escuro" if escuro > 0.6 else "parcial" if escuro > 0.3 else "sem"
    return out


def motor(jogo):
    """O que o projeto do motor diz: tela, filtro, tile e luzes. Hoje lê Godot; nos outros, quem lê é você."""
    out, luzes, tiles = [], [], {}
    pg = os.path.join(jogo, "project.godot")
    if os.path.exists(pg):
        t = open(pg, encoding="utf-8", errors="replace").read()
        v = {k: x for k, x in re.findall(r"^([\w/]+)=(.*)$", t, re.M)}
        w, h = v.get("window/size/viewport_width"), v.get("window/size/viewport_height")
        if w and h:
            out.append(f"tela {w}x{h}")
        f = v.get("textures/canvas_textures/default_texture_filter")
        out.append("filtro padrão: " + ("Nearest" if f == "0" else "Linear (pixel art sai borrada; use Nearest)"))
    for p in anda(jogo):
        if p.endswith((".tscn", ".tres", ".gd")) and os.path.getsize(p) < 3_000_000:
            t = open(p, encoding="utf-8", errors="replace").read()
            for x, y in re.findall(r"tile_size\s*=\s*Vector2i\((\d+),\s*(\d+)\)", t):
                tiles[f"{x}x{y}"] = rel(jogo, p)
            ach = sorted(set(re.findall(r"\b(PointLight2D|DirectionalLight2D|CanvasModulate|OmniLight3D|SpotLight3D|DirectionalLight3D)\b", t)))
            if ach:
                luzes.append(f"{', '.join(ach)} em {rel(jogo, p)}")
    out += [f"tile {k} em {v}" for k, v in tiles.items()]
    return out, luzes


def feitas(jogo):
    """A arte pronta que as skills nb3 deixaram no projeto: (skill, id, arquivo)."""
    out = []
    for p in anda(jogo):
        r = rel(jogo, p)
        if not r.endswith(".png"):
            continue
        for pad, sk in ((r"(?:^|/)pixel_chars/([^/]+)/out/\1_(\w+)\.png$", "nb3-humanoid"),
                        (r"(?:^|/)pixel_chars/([^/]+)/acoes/([^/]+)/out/[^/]+\.png$", "nb3-complement"),
                        (r"(?:^|/)pixel_criaturas/([^/]+)/out/\1_(\w+)\.png$", "nb3-non-humanoid"),
                        (r"(?:^|/)pixel_objetos/[^/]+/(?:items|anims)/([^/]+)\.png$", "nb3-object"),
                        (r"(?:^|/)pixel_cenario/[^/]+/tiles/([^/]+)\.png$", "nb3-scene"),
                        (r"(?:^|/)pixel_efeitos/([^/]+)/out/\1\.png$", "nb3-particle")):
            m = re.search(pad, r)
            if m and not r.endswith(("_como_veio.png", "_fina.png")) and os.path.exists(re.sub(r"\.png$", ".meta.json", p)) or m and sk in ("nb3-object", "nb3-scene"):
                out.append((sk, m.group(1), r))
    return out


def pixellab(b):
    """O que uma art bible da pixellab-art-bible já decidiu, no nome que as skills nb3 usam. São sugestões, não decisões."""
    t = b.corpo("Fixos do elenco") + "\n" + b.corpo("Escala")
    out = []
    m = re.search(r"View:\s*\**\s*([^\n|]+)", t)
    if m:
        v = plano(m.group(1))
        alvo = "side2" if v.startswith("side") else "topdown4" if "top-down" in v else None
        out.append(("view", alvo, m.group(1).strip()))
    m = re.search(r"Outline:\s*\**\s*([^\n|]+)", t)
    if m:
        v = plano(m.group(1))
        alvo = ("black" if v.startswith("black") else "selective" if v.startswith("selective") else
                "dark" if v.startswith("single") else None)
        out.append(("outline", alvo, m.group(1).strip()))
    for r in b.tabela("Escala"):
        if "personagem" in plano(r.get("tipo", "")) or "elenco" in plano(r.get("tipo", "")):
            m = re.search(r"(\d+)\s*[x×]\s*(\d+)", r.get("tamanho", ""))
            if m:
                alvo = {32: "chibi_32", 48: "cozy_48", 64: "studio_64", 128: "heroic_128"}.get(int(m.group(2)))
                out.append(("arch", alvo, r["tamanho"]))
                break
    hexes = list(dict.fromkeys(h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}", b.corpo("Tom e paleta"))))
    if hexes:
        out.append(("palette_hex", ", ".join(hexes), f"{len(hexes)} cores em Tom e paleta"))
    return out


def estado_da_bible(jogo, b):
    if not b.existe:
        print(f"art bible: nenhuma ({BIBLE})")
    else:
        print(f"art bible: {rel(jogo, b.path)}, " + (f"com a seção '{SECAO}'" if b.tem_nb3 else
              f"sem a seção '{SECAO}'. bible.py new acrescenta só essa seção; o resto fica como está"))
        if not b.tem_nb3:
            for campo, alvo, era in pixellab(b):
                print(f"  dá para aproveitar: {campo} = {alvo or 'sem igual nas skills nb3, pergunte'}   (hoje: {era})")


def cmd_scan(a):
    jogo, b = abre(a)
    print("jogo:", jogo)
    info, luzes = motor(jogo)
    print("motor:", "; ".join(info) if info else "não é Godot: leia a tela, o tile e as luzes no projeto")
    print("luzes no jogo:", "; ".join(luzes) if luzes else "nenhuma achada")
    estado_da_bible(jogo, b)
    p = ES.find(jogo)
    print("estilo:", p or f"nenhum {ES.FILE}")
    docs = [rel(jogo, x) for x in anda(jogo) if x.lower().endswith((".md", ".txt")) and "pixel_" not in rel(jogo, x)]
    if docs:
        print("textos para ler:", ", ".join(docs[:30]) + (" ..." if len(docs) > 30 else ""))
    dados = [rel(jogo, x) for x in anda(jogo) if x.lower().endswith((".json", ".yaml", ".yml", ".csv")) and "pixel_" not in rel(jogo, x)]
    if dados:
        print("dados para ler:", ", ".join(dados[:30]) + (" ..." if len(dados) > 30 else ""))

    arte = []
    for x in anda(jogo):
        r = rel(jogo, x)
        if x.lower().endswith(IMAGENS) and not re.search(r"(^|/)pixel_\w+/", r) and not r.startswith("docs/"):
            try:
                arte.append((r, mede(x)))
            except OSError as e:
                print(f"  não abriu {r}: {e}")
    print(f"\narte solta: {len(arte)} imagens")
    for r, m in arte[:a.max]:
        if m.get("grande"):
            print(f"  {r}: {m['w']}x{m['h']}, grande demais para pixel art")
            continue
        ampl = f", ampliada {m['pixel']}x (nativa {m['w'] // m['pixel']}x{m['h'] // m['pixel']})" if m["pixel"] > 1 else ""
        print(f"  {r}: {m['w']}x{m['h']}{ampl}, {m['cores']} cores, contorno {m['contorno']}, fundo {m['transp']}% vazio, "
              + " ".join(m["top"]))
    if len(arte) > a.max:
        print(f"  ... mais {len(arte) - a.max}; --max {len(arte)} mostra todas")
    fora(arte)

    prontas = feitas(jogo)
    print(f"\narte das skills nb3: {len(prontas)}")
    for sk, i, r in prontas:
        print(f"  {sk}: {i}   {r}")
    if a.sheet and arte:
        contato(jogo, [r for r, m in arte if not m.get("grande")], a.sheet)
        print("\npara olhar de uma vez:", a.sheet)


def fora(arte):
    """Aponta o que foge do resto. É só medida: quem decide se incomoda é quem olha."""
    v = [(r, m) for r, m in arte if not m.get("grande") and m.get("cores")]
    if len(v) < 3:
        return
    for campo, nome in (("contorno", "contorno"), ("pixel", "escala do pixel")):
        w = [(r, m[campo]) for r, m in v if m[campo] not in ("—", "vazia")]
        if len(w) < 3:
            continue
        cont = {}
        for _, x in w:
            cont[x] = cont.get(x, 0) + 1
        comum = max(cont, key=cont.get)
        if cont[comum] * 2 <= len(w):
            print(f"  FOGE {nome}: não há um padrão ({', '.join(f'{k}: {n}' for k, n in cont.items())})")
            continue
        for r, x in w:
            if x != comum:
                print(f"  FOGE {nome}: {r} tem {x}, o comum é {comum}")
    for r, m in v:
        if m["cores"] > 64:
            print(f"  FOGE cores: {r} tem {m['cores']} cores (borda suave, foto ou degradê)")


def contato(jogo, nomes, out, lado=128, por=6):
    lin = math.ceil(len(nomes) / por)
    im = Image.new("RGB", (por * (lado + 8), lin * (lado + 8)), (58, 60, 70))
    for i, r in enumerate(nomes):
        s = Image.open(os.path.join(jogo, r)).convert("RGBA")
        k = lado / max(s.size)
        k = max(1, int(k)) if k >= 1 else k
        s = s.resize((max(1, round(s.width * k)), max(1, round(s.height * k))), Image.NEAREST)
        x, y = i % por * (lado + 8) + 4, i // por * (lado + 8) + 4
        im.paste(s, (x + (lado - s.width) // 2, y + (lado - s.height) // 2), s)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    im.save(out)


# ---------------------------------------------------------------- new
def modelo():
    t = open(MODELO, encoding="utf-8").read()
    m = re.search(r"````markdown\n(.*?)\n````", t, re.S)
    if not m:
        raise SystemExit(f"o modelo sumiu de {MODELO}")
    return m.group(1) + "\n"


def copia_antes(path):
    base, ext = os.path.splitext(path)
    n = 1
    while os.path.exists(f"{base}_antes{n}{ext}"):
        n += 1
    shutil.copy2(path, f"{base}_antes{n}{ext}")
    return f"{base}_antes{n}{ext}"


def aceita(b, textos):
    """Escreve em Aceitos, no fim da seção das nb3, o que o usuário aceitou. O resto do arquivo não muda. Devolve a bible relida."""
    novos = [x for x in dict.fromkeys(textos) if x not in b.aceitos()]
    if not novos:
        return b
    print("cópia de antes:", copia_antes(b.path))
    t = open(b.path, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in t else "\n"
    ls = t.splitlines()
    ini = next(i for i, x in enumerate(ls) if re.match(r"^##\s+" + re.escape(SECAO), x))
    fim = next((i for i in range(ini + 1, len(ls)) if re.match(r"^#{1,2}\s", ls[i])), len(ls))
    tit = next((i for i in range(ini, fim) if re.match(r"^###\s+Aceitos", ls[i])), None)
    if tit is not None:
        fim = next((i for i in range(tit + 1, fim) if ls[i].startswith("#")), fim)
    while not ls[fim - 1].strip():
        fim -= 1
    bloco = ([] if tit is not None else ["", "### Aceitos", ""]) + (["- " + x for x in novos])
    if tit is not None and fim == tit + 1:
        bloco = [""] + bloco
    open(b.path, "w", encoding="utf-8", newline="").write(nl.join(ls[:fim] + bloco + ls[fim:]) + nl)
    print("aceito pelo usuário, escrito em Aceitos: " + "; ".join(novos))
    return Bible(b.path)


def cmd_new(a):
    jogo, b = abre(a)
    molde = modelo()
    i = molde.index(f"## {SECAO}")
    j = molde.index("\n## ", i + 1) + 1
    if not b.existe:
        os.makedirs(os.path.dirname(b.path), exist_ok=True)
        open(b.path, "w", encoding="utf-8").write(molde)
        print("criada:", b.path)
        print("Grave cada decisão assim que o usuário aceitar. Depois: bible.py check --game <jogo>")
        return
    if b.tem_nb3:
        print(f"{b.path} já tem a seção '{SECAO}'; nada mudou. Para revisar: bible.py check")
        return
    antes = copia_antes(b.path)
    faltam = [t for t in ("Inventário", "Lições") if b.indice(t) is None]
    t = ("" if b.texto.endswith("\n") else "\n") + "\n" + molde[i:j].rstrip("\n") + "\n"
    for s in faltam:
        k = molde.index(f"## {s}")
        f = molde.find("\n## ", k + 1)
        t += "\n" + molde[k:f if f > 0 else len(molde)].rstrip("\n") + "\n"
    fim = "\r\n" if b"\r\n" in open(b.path, "rb").read() else "\n"
    with open(b.path, "a", encoding="utf-8", newline=fim) as f:   # só no fim: o que já estava lá não é regravado
        f.write(t)
    print(f"acrescentada a seção '{SECAO}' no fim de {b.path}" + (f", e também: {', '.join(faltam)}" if faltam else "")
          + "; o texto que já estava lá não mudou")
    print("cópia de antes:", antes)
    for campo, alvo, era in pixellab(b):
        print(f"  confirme com o usuário e escreva em Estilo: {campo} = {alvo or 'sem igual nas skills nb3, pergunte'}   (hoje: {era})")


# ---------------------------------------------------------------- apply
def valida(e, jogo):
    """(erros, avisos) da tabela Estilo."""
    st = {k: v for k, v in e.items() if k in NO_JSON}
    st["_path"] = os.path.join(jogo, ES.FILE)
    erros, avisos = [], []
    if e.get("view") == "topdown8":
        erros.append("view é topdown4 no estilo; as 8 direções vão em 'direcoes' = 8, e o personagem é criado com --view topdown8")
        st.pop("view")
    erros += ES.problems(st)
    for k in e:
        if k not in NO_JSON and k not in SO_BIBLE:
            avisos.append(f"o campo '{k}' não existe; os campos são {', '.join(NO_JSON + tuple(SO_BIBLE))}")
    for k, vals in SO_BIBLE.items():
        if k in e and e[k] not in vals:
            erros.append(f"{k} é {' ou '.join(vals)}, não '{e[k]}'")
    if "tile" in e and not (isinstance(e["tile"], int) and 4 <= e["tile"] <= 192):
        erros.append("tile é o lado do tile em pixels, de 4 a 192")
    if e.get("arch") and e.get("view") and (e["arch"] == "side_chibi_64") != (e["view"] == "side2"):
        erros.append(f"{e['arch']} não combina com {e['view']}: side2 usa side_chibi_64, e as vistas de cima usam os outros formatos")
    if re.search(r"\b(magenta|fuchsia|hot pink|neon pink|rosa)\b", str(e.get("palette", "")), re.I):
        avisos.append("a paleta fala em magenta ou rosa vivo: o site pinta o fundo de #FF00FF, e essas cores somem na extração. Use ciano, âmbar ou verde-limão")
    hx = e.get("palette_hex") or []
    if hx and PAL.is_magenta(PAL.from_hex(hx)[None])[0].any():
        avisos.append("palette_hex tem cor perto do magenta do fundo, que some na extração")
    if re.search(r"[ãõçáéíóúâê]", str(e.get("palette", "")), re.I):
        avisos.append("palette vai no prompt em inglês; esta está em português")
    if e.get("luz_do_jogo") == "sim" and e.get("light") not in (None, "front"):
        avisos.append(f"o jogo tem luz e light é '{e['light']}': a sombra pintada briga com a luz do jogo; o melhor é front")
    if e.get("direcoes") == "8" and e.get("view") == "side2":
        erros.append("side2 tem 2 direções")
    return erros, avisos


def compara(e, st):
    """[(campo, o que a bible diz, o que o arquivo diz, situação)]"""
    out = []
    for k in NO_JSON:
        x, y = e.get(k), (st or {}).get(k)
        x, y = x if x not in ("", None, [], 0) else None, y if y not in ("", None, [], 0) else None
        if x is None and y is None:
            continue
        sit = "igual" if x == y else "novo" if y is None else "só no arquivo" if x is None else "CONFLITO"
        out.append((k, x, y, sit))
    return out


def curto(v):
    if isinstance(v, list):
        return f"{len(v)} cores"
    s = str(v if v is not None else "(vazio)")
    return s if len(s) <= 70 else s[:67] + "..."


def conflito(k, x, y):
    """A linha de um conflito, a mesma no check e em Aceitos."""
    return f"pixel_estilo.json: {k} é {curto(y)}, e a bible diz {curto(x)} (bible.py apply)"


def cmd_apply(a):
    jogo, b = abre(a)
    exige(b)
    e = b.estilo()
    erros, avisos = valida(e, jogo)
    for x in avisos:
        print("AVISO", x)
    if erros:
        raise SystemExit("a tabela Estilo tem problemas; nada foi gravado:\n  " + "\n  ".join(erros))
    path = ES.find(jogo)
    if path and os.path.dirname(path) != jogo:
        print(f"AVISO o estilo achado fica acima da pasta do jogo e pode servir a outros projetos: {path}")
    st = ES.load(path) if path else None
    troca = {x.strip() for x in (a.replace or "").split(",") if x.strip()}
    ruim = troca - set(NO_JSON)
    if ruim:
        raise SystemExit(f"--replace não conhece: {', '.join(sorted(ruim))}. Campos: {', '.join(NO_JSON)}")
    dif = compara(e, st)
    grava = {}
    print("estilo:", path or f"{os.path.join(jogo, ES.FILE)} (ainda não existe)")
    conf = {k: conflito(k, x, y) for k, x, y, s in dif if s == "CONFLITO"}
    ja = {k for k, t in conf.items() if t in b.aceitos()}
    for k, x, y, sit in dif:
        vai = sit == "novo" or (sit == "CONFLITO" and k in troca)
        if vai:
            grava[k] = x
        print(f"  {k}: " + {"igual": f"{curto(x)} (igual)", "novo": f"{curto(x)} (novo)",
                             "só no arquivo": f"{curto(y)} (só no arquivo; escreva na bible, se for decisão)",
                             "CONFLITO": f"a bible diz {curto(x)}, o arquivo diz {curto(y)}  <- "
                             + ("troca" if vai else "já aceito pelo usuário, fica o do arquivo" if k in ja else "CONFLITO, fica o do arquivo")}[sit])
    pend = [k for k, _, _, s in dif if s == "CONFLITO" and k not in troca and k not in ja]
    if pend:
        print(f"PARE: diga ao usuário o que não bate e pergunte qual vale. Para ficar a bible: --replace {','.join(pend)}; para ficar o arquivo, corrija a bible.")
    if not grava:
        print("APPLY OK: nada a gravar" if not pend else "APPLY: só conflitos, nada gravado")
        return
    if not a.write:
        print("Nada foi gravado. Para gravar: o mesmo comando com --write")
        return
    if path:
        print("cópia de antes:", copia_antes(path))
    else:
        path = os.path.join(jogo, ES.FILE)
        st = dict({k: "" for k in ES.TEMPLATE}, name=os.path.basename(jogo), tile=0, shading="", palette_hex=[], _path=path)
    st.update(grava)
    ES.save(st)
    ES.load(path)
    print(f"gravado: {path} ({', '.join(grava)})")
    print("APPLY OK" + (", com conflito em aberto: " + ", ".join(pend) if pend else ""))


# ---------------------------------------------------------------- quanto custa
def acoes(txt):
    """As ações da coluna 'Estático ou animação (ação)'."""
    t = plano(re.sub(r"^\s*anima[çc][ãa]o\s*:?\s*", "", txt or "", flags=re.I)).strip("() ")
    if vazio(t) or t.startswith("estatic"):
        return []
    return [x.strip(" ().") for x in re.split(r",|;|\+| e ", t) if x.strip(" ().")]


def opcoes(txt):
    """--chave valor da coluna Opções; devolve ({flag: valor}, sobras)."""
    fs, sobra = {}, []
    tk = re.sub(r"[`]", "", txt or "").split()
    i = 0
    while i < len(tk):
        if tk[i].startswith("--"):
            v = tk[i + 1] if i + 1 < len(tk) and not tk[i + 1].startswith("--") else ""
            fs[tk[i]] = v
            i += 2 if v else 1
        else:
            if plano(tk[i]) == "liso":
                fs["liso"] = ""
            elif not vazio(tk[i]):
                sobra.append(tk[i])
            i += 1
    return fs, sobra


def direcoes(e, fs):
    view = fs.get("--view") or e.get("view") or "topdown4"
    if view == "side2":
        return 1, view
    if view == "iso8" or view == "topdown8" or e.get("direcoes") == "8":
        return 5, "iso8" if view == "iso8" else "topdown8"
    return 3, view


def custo(sk, e, fs, acs):
    """Quantas imagens o usuário gera no site: ({o quê: quantas}). Sem contar o que sair errado e for gerado de novo."""
    if sk in ("nb3-particle", "nb3-light"):
        return {}
    n, v_ = direcoes(e, fs)
    if sk in ("nb3-humanoid", "nb3-complement") and v_ == "side2":
        return {}
    arch = fs.get("--arch") or e.get("arch") or ""
    met = 2 if arch in ("studio_64", "heroic_128") else 1
    out = {}
    if sk == "nb3-humanoid":
        out["folha de poses"] = 1
        for x in acs:
            if x in CICLOS_GENTE:
                out[x] = n * met
            else:
                q = 4 if e.get("quadros") == "4" else 8
                out[f"{x} (nb3-complement)"] = n * (met if q == 8 else 1)
    elif sk == "nb3-complement":
        n = len(fs["--dirs"].split(",")) if fs.get("--dirs") else n
        for x in acs or ["a ação"]:
            out[x] = n * (met if (fs.get("--frames") or e.get("quadros")) != "4" else 1)
    elif sk == "nb3-non-humanoid":
        out["ref1"] = 1
        for x in acs:
            out[x] = min(n, 3) * 2
    elif sk == "nb3-object":
        for x in acs:
            out[x] = 1
    elif sk == "nb3-scene":
        if "liso" in fs:
            return {}
        out["amostra"] = 1
        if acs:
            out["variações"] = 1
    return out


def nao_faz(sk, e, fs, acs):
    """O que a skill de personagem não faz neste projeto (as imagens disso ficam fora da conta), ou []."""
    if sk not in ("nb3-humanoid", "nb3-complement"):
        return []
    if direcoes(e, fs)[1] == "side2":
        return [f"a {sk} não faz a vista de lado: faça de outro jeito, ou mude a vista do personagem"]
    return []


def folhas(n):
    """Folhas de objetos para n itens: até 12 por imagem."""
    return math.ceil(n / 12)


def cmd_status(a):
    jogo, b = abre(a)
    exige(b)
    e, inv = b.estilo(), b.inventario()
    if not inv:
        raise SystemExit("o inventário está vazio")
    cont = {k: sum(plano(k) == x["estado"] for x in inv) for k in ESTADOS}
    print("inventário:", ", ".join(f"{n} {k}" for k, n in cont.items()))
    total, itens, larga = 0, {}, False
    for x in inv:
        if x["estado"] != "falta":
            continue
        r = b.regra(x)
        sk = plano(r["skill"]) if r else ""
        if sk not in FACA:
            print(f"  {x['nome']}: " + ("a família não tem linha em Tamanhos" if not r else f"feito fora das skills nb3 ({r['skill'] or 'sem skill'})"))
            continue
        fs, _ = opcoes(r.get("opcoes", ""))
        c = custo(sk, e, fs, acoes(x["acao"]))
        if sk == "nb3-object":
            itens[x["familia"]] = itens.get(x["familia"], 0) + 1
        n = sum(c.values())
        total += n
        larga |= (fs.get("--arch") or e.get("arch")) == "heroic_128" and (any("nb3-complement" in k for k in c) or sk == "nb3-complement" and bool(c))
        for q in nao_faz(sk, e, fs, acoes(x["acao"])):
            print(f"  {x['nome']}: FORA DA CONTA, {q}")
        if sk in ("nb3-humanoid", "nb3-complement") and not c:
            continue
        det = ", ".join(f"{k} {v}" for k, v in c.items())
        print(f"  {x['nome']}: {sk}, " + ("por código, sem imagem no site" if sk in ("nb3-particle", "nb3-light") or "liso" in fs else
              "junto na folha do grupo" + (f" + {det}" if det else "") if sk == "nb3-object" else f"{n} imagens ({det})"))
    for f, n in itens.items():
        total += folhas(n)
        print(f"  folha de {f}: {folhas(n)} {'imagem' if folhas(n) == 1 else 'imagens'} para {n} {'item' if n == 1 else 'itens'}")
    if larga:
        print("  ações da nb3-complement no heroic_128: a conta é a mínima; com arma ou ferramenta comprida, ou braços abertos, são mais"
              " imagens na direção em que a pose fica larga (comp.py mannequin diz quantas)")
    print(f"IMAGENS A GERAR À MÃO: {total}, se nenhuma precisar ser refeita")


# ---------------------------------------------------------------- brief
def cmd_brief(a):
    jogo, b = abre(a)
    exige(b)
    e = b.estilo()
    alvo = [x for x in b.inventario() if plano(x["nome"]) == plano(a.item)] or \
           [x for x in b.inventario() if plano(a.item) in plano(x["nome"])]
    if not alvo:
        raise SystemExit(f"'{a.item}' não está no inventário")
    if len(alvo) > 1:
        raise SystemExit(f"'{a.item}' serve para mais de um: " + ", ".join(x["nome"] for x in alvo))
    x = alvo[0]
    r = b.regra(x)
    if not r:
        raise SystemExit(f"nem '{x['nome']}' nem a família '{x['familia']}' têm linha em Tamanhos: decida a skill e o tamanho")
    sk = plano(r["skill"])
    if sk not in FACA:
        raise SystemExit(f"{x['nome']} não é das skills nb3 (Tamanhos diz '{r['skill']}')")
    fs, sobra = opcoes(r.get("opcoes", ""))
    acs, s = acoes(x["acao"]), slug(x["nome"])
    tam = r.get("tamanho", "")
    wh = re.search(r"(\d+)\s*[x×]\s*(\d+)", tam)
    n, view = direcoes(e, fs)
    print(f"{x['nome']}  [{x['estado'] or 'sem estado'}]  {x['papel']}")
    print("skill:", sk)
    extra = " ".join(f"{k} {v}".strip() for k, v in fs.items())
    cmds, ficha, kind, liso = [], [], "", False
    if x["estado"] == "feito":
        print("já feita:", x["arquivo"])
    for q in nao_faz(sk, e, fs, acs):
        print("NÃO DÁ AQUI:", q)
    if view == "side2" and sk in ("nb3-humanoid", "nb3-complement"):
        return
    if sk == "nb3-humanoid":
        if view == "topdown8" and "--view" not in fs:
            extra = (extra + " --view topdown8").strip()
        cmds.append(f"walk.py new --char pixel_chars/{s} {extra}")
        ci = [CICLOS_GENTE[q] for q in acs if q in CICLOS_GENTE]
        if ci:
            ficha.append("ciclos: " + ", ".join(ci))
        for q in acs:
            if q not in CICLOS_GENTE:
                cmds.append(f"comp.py plan --char pixel_chars/{s} --action {slug(q)} --dirs {DIRS[n]}"
                            + (f" --frames {e['quadros']}" if e.get("quadros") else "") + "   (nb3-complement, depois da folha de poses)")
    elif sk == "nb3-complement":
        if "--dirs" not in fs:
            extra = (extra + f" --dirs {DIRS[n]}").strip()
        if e.get("quadros") and "--frames" not in fs:
            extra = (extra + f" --frames {e['quadros']}").strip()
        cmds += [f"comp.py plan --char pixel_chars/{s} --action {slug(q)} {extra}" for q in acs or ["<ação>"]]
    elif sk == "nb3-non-humanoid":
        if wh and "--size" not in fs:
            extra += f" --size {wh.group(1)}x{wh.group(2)}"
        cmds.append(f"cria.py new --dir pixel_criaturas/{s} {extra.strip()}")
        ci = [CICLOS_BICHO.get(q) for q in acs]
        if any(ci):
            ficha.append('"cycles": ' + json.dumps([c for c in ci if c]))
        if None in ci:
            ficha.append("sem ciclo pronto para: " + ", ".join(q for q, c in zip(acs, ci) if not c))
    elif sk == "nb3-object":
        g = f"pixel_objetos/{slug(x['familia'])}"
        kind = fs.pop("--kind", "objeto")
        cmds.append(f"obj.py new --set {g} --kind {kind} " + " ".join(f"{k} {v}" for k, v in fs.items())
                    + ("   (já existe: acrescente o item na ficha)" if os.path.exists(os.path.join(jogo, g, "ficha.json")) else ""))
        ficha.append("item: " + json.dumps({"id": s, "what": "<em inglês>", "w": int(wh.group(1)) if wh else 0,
                                             "h": int(wh.group(2)) if wh else 0}, ensure_ascii=False))
        ficha += [f"animação: {q}" for q in acs]
    elif sk == "nb3-scene":
        liso = fs.pop("liso", None) is not None
        extra = " ".join(f"{k} {v}".strip() for k, v in fs.items())
        cmds.append(f"cena.py new --set pixel_cenario/{slug(x['familia'])} {extra}"
                    + ("   (já existe: acrescente a superfície na ficha)"
                       if os.path.exists(os.path.join(jogo, "pixel_cenario", slug(x["familia"]), "ficha.json")) else ""))
        ficha.append('"luz": "%s"' % ("motor" if e.get("luz_do_jogo") == "sim" else "estilo"))
        ficha.append(f"superfície: {slug(x['nome'], '-')}" + (f", {tam}" if tam else "") + (", de uma cor só (liso)" if liso else ""))
        ficha += [f"variação ou peça: {q}" for q in acs]
    elif sk == "nb3-particle":
        m = re.search(r"\d+", tam)
        if m and "--size" not in fs:
            extra += f" --size {m.group()}"
        if e.get("quadros") and "--frames" not in fs:
            extra += f" --frames {e['quadros']}"
        verbo = "make" if "--from" in fs else "start"
        cmds.append(f"fx.py {verbo} --effect pixel_efeitos/{s} {extra.strip()}"
                    + ("" if "--from" in fs else "   (escolha o modelo pelo movimento, com --from)"))
    elif sk == "nb3-light":
        cmds.append(f"luz.py map --sheet {x['arquivo'] or '<folha pronta>'} {extra}")
    print("comando, a partir da pasta do jogo:")
    for c in cmds:
        print("  " + re.sub(r"  +(?! *\()", " ", c).rstrip())
    if ficha:
        print("na ficha:")
        for f in ficha:
            print("  " + f)
    if sk in ("nb3-humanoid", "nb3-complement", "nb3-non-humanoid") or sk == "nb3-object" and acs:
        print("ordem: a folha final inteira, pronta e aprovada pelo usuário (approve), antes de qualquer animação")
    if tam and sk not in ("nb3-object",):
        print("tamanho:", tam)
    if e.get("luz_do_jogo") == "sim" and kind != "icone" and sk in ("nb3-humanoid", "nb3-non-humanoid", "nb3-object"):
        print("depois de aprovada: luz.py map --sheet <folha> (nb3-light), porque o jogo tem luz")
    c = {} if liso else custo(sk, e, fs, acs)
    if sk == "nb3-object":
        print("imagens no site: junto na folha do grupo (até 12 itens por imagem)" + (f", mais {sum(c.values())} de animação" if c else ""))
    elif c:
        print(f"imagens no site: {sum(c.values())} ({', '.join(f'{k} {v}' for k, v in c.items())})")
    if sobra:
        print("nota de Opções:", " ".join(sobra))
    # o que a pessoa que escreve a ficha precisa respeitar
    for q in b.tabela("Silhouette test"):
        if plano(q.get("familia", "")) in (plano(x["familia"]), plano(x["nome"])):
            print("silhueta:", next((v for k, v in q.items() if k != "familia"), ""))
    if sk == "nb3-particle":
        for q in b.tabela("Cor por função", SECAO):
            print("cor por função: " + "; ".join(v for v in q.values() if not vazio(v)))
    v = b.corpo("Vocabulário")
    if v:
        print("vocabulário:", re.sub(r"\s*\n\s*", " / ", v))
    for ln in b.linhas("Por skill", SECAO):
        if re.match(rf"\s*[-*]\s*\**({re.escape(sk)}|todas)\b", ln, re.I) and "…" not in ln:
            print("regra:", re.sub(r"^\s*[-*]\s*|\*\*", "", ln))
    for ln in b.linhas("Lições"):
        if re.match(r"\s*[-*]\s", ln):
            ln = re.sub(r"^\s*[-*]\s*", "", ln)
            # "Item: ..." vale para a família Item; sem os dois-pontos, vale o nome citado em qualquer lugar da linha
            onde = plano(ln.split(":")[0] if ":" in ln[:80] else ln)
            if any(re.search(rf"\b{re.escape(plano(k))}\b", onde) for k in (x["nome"], x["familia"], sk, "todas") if plano(k)):
                print("lição:", ln)
    if x["intencao"] and not vazio(x["intencao"]):
        print("intenção:", x["intencao"])


# ---------------------------------------------------------------- check
def cmd_check(a):
    jogo, b = abre(a)
    exige(b)
    e, inv, tam = b.estilo(), b.inventario(), b.tamanhos()
    falta, aviso = [], []
    erros, av = valida(e, jogo)
    falta += erros
    aviso += av
    for t in ("Jogo", "Pilares visuais", "Tom e paleta", "Vocabulário", "Silhouette test"):
        if not re.sub(r"[|\-\s…:]|Família|O que a silhueta mostra", "", b.corpo(t)):
            falta.append(f"a seção '{t}' está vazia")
    for k in ("arch", "view", "tile", "palette", "light", "outline", "shading", "luz_do_jogo"):
        if k not in e:
            falta.append(f"Estilo: '{k}' sem decisão")
    for r in tam:
        sk = plano(r.get("skill", ""))
        if sk not in FACA:
            if sk.startswith("nb3"):
                falta.append(f"Tamanhos: '{r['tipo']}' cita {sk}, que não é uma das skills: {', '.join(FACA)}")
            continue
        fs, _ = opcoes(r.get("opcoes", ""))
        for f in fs:
            if f not in FLAGS[sk]:
                falta.append(f"Tamanhos: '{r['tipo']}' usa {f}, que {FACA[sk]} não tem aqui ({', '.join(sorted(FLAGS[sk]))})")
        m = re.search(r"(\d+)\s*[x×]\s*(\d+)", r.get("tamanho", ""))
        if sk == "nb3-object":
            if not m:
                falta.append(f"Tamanhos: '{r['tipo']}' sem LARGURAxALTURA")
            elif not all(4 <= int(v) <= 96 for v in m.groups()):
                falta.append(f"Tamanhos: '{r['tipo']}' com {m.group()}; a nb3-object vai de 4 a 96")
        if sk == "nb3-non-humanoid":
            if "--body" not in fs:
                falta.append(f"Tamanhos: '{r['tipo']}' sem --body em Opções (quadrupede, voador, patas ou flutuante)")
            if m and not all(16 <= int(v) <= 96 for v in m.groups()):
                falta.append(f"Tamanhos: '{r['tipo']}' com {m.group()}; a nb3-non-humanoid vai de 16 a 96")
    if not inv:
        falta.append("o inventário está vazio")
    for x in inv:
        r = b.regra(x) or {}
        for q in nao_faz(plano(r.get("skill", "")), e, opcoes(r.get("opcoes", ""))[0], acoes(x["acao"])) if x["estado"] == "falta" else []:
            aviso.append(f"'{x['nome']}': {q}")
    for x in inv:
        if x["estado"] not in {plano(s) for s in ESTADOS}:
            falta.append(f"Inventário: '{x['nome']}' com estado '{x['estado']}'; use {', '.join(ESTADOS)}")
        if x["estado"] == "feito":
            if vazio(x["arquivo"]):
                falta.append(f"Inventário: '{x['nome']}' está feito, sem o arquivo")
            elif not os.path.exists(os.path.join(jogo, x["arquivo"])):
                falta.append(f"Inventário: '{x['nome']}' está feito, mas {x['arquivo']} não existe")
        elif not b.regra(x) and x["estado"] == "falta":
            falta.append(f"Inventário: '{x['nome']}' (família '{x['familia']}') não tem linha em Tamanhos")
    # a arte que as skills fizeram depois
    ids = {}
    for x in inv:
        ids[slug(x["nome"])] = x
    novas = {}
    for sk, i, r in feitas(jogo):
        if not any(y["arquivo"] == r for y in inv) and (ids.get(slug(i)) or {}).get("estado") != "feito":
            novas.setdefault((slug(i), sk), []).append(r)
    for (i, sk), rs in novas.items():
        onde = rs[0] + (f" e mais {len(rs) - 1}" if len(rs) > 1 else "")
        x = ids.get(i)
        aviso.append(f"arte nova fora do inventário: {i} ({sk}), {onde}" if x is None else
                     f"'{x['nome']}' está '{x['estado']}', mas já há {onde} ({sk}): se o usuário aprovou, marque feito")
    p = ES.find(jogo)
    st = json.load(open(p, encoding="utf-8")) if p else None
    for k, x, y, sit in compara(e, st):
        if sit == "CONFLITO":
            falta.append(conflito(k, x, y))
        elif sit == "novo":
            falta.append(f"pixel_estilo.json: falta levar {k} (bible.py apply --write)")
        elif sit == "só no arquivo":
            aviso.append(f"pixel_estilo.json tem {k} = {curto(y)}, que a bible não registra")
    if a.aceitar:
        quer = [x for t in a.aceitar for x in falta + aviso if t.lower() in x.lower()]
        if not quer:
            raise SystemExit(f"nenhuma pendência tem o trecho {', '.join(a.aceitar)}; copie um pedaço da linha FALTA ou AVISO")
        b = aceita(b, quer)
    ja = b.aceitos()
    calado = [x for x in falta + aviso if x in ja]
    falta, aviso = [x for x in falta if x not in ja], [x for x in aviso if x not in ja]
    if calado:
        print(f"já aceito pelo usuário, não pergunte de novo ({len(calado)}): " + "; ".join(calado))
    for x in falta:
        print("FALTA", x)
    for x in aviso:
        print("AVISO", x)
    if falta or aviso:
        print("Antes de mudar o que o usuário já escreveu ou já viu, diga o que não bate e pergunte: corrigir ou aceitar como está"
              " (check --aceitar \"<trecho da linha>\"). Uma decisão que falta não é erro: é pergunta da rodada dela")
    if falta:
        print(f"BIBLE: {len(falta)} pendência(s)")
        sys.exit(1)
    print("BIBLE OK" + (f", com {len(aviso)} aviso(s)" if aviso else ""))


# ---------------------------------------------------------------- comandos
def cmd_doctor(a):
    def tem_modelo():
        ok = os.path.exists(MODELO) and "## " + SECAO in open(MODELO, encoding="utf-8").read()
        return ok, "MODELO.md", "instale a skill de novo"

    DOC.run("nb3-bible", [("modelo da bible", tem_modelo), ("estilo do projeto", DOC.style_check)])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="confere o ambiente").set_defaults(fn=cmd_doctor)

    def novo(nome, fn, ajuda):
        p = sub.add_parser(nome, help=ajuda)
        p.set_defaults(fn=fn)
        p.add_argument("--game", default=".", help="a pasta do jogo (padrão: a atual)")
        p.add_argument("--bible", help=f"outro caminho para a bible (padrão: {BIBLE} no jogo)")
        return p

    p = novo("scan", cmd_scan, "mede a arte, o motor e o que já foi feito")
    p.add_argument("--sheet", help="grava aqui uma imagem com toda a arte lado a lado")
    p.add_argument("--max", type=int, default=80, help="quantas imagens listar (padrão 80)")
    novo("new", cmd_new, "cria a bible, ou acrescenta a parte nb3 numa que já existe")
    p = novo("check", cmd_check, "o que falta decidir e o que não bate")
    p.add_argument("--aceitar", action="append", metavar="TRECHO", help="o usuário aceitou como está a pendência que tem este trecho; ela vai para Aceitos")
    p = novo("apply", cmd_apply, "leva a tabela Estilo ao pixel_estilo.json")
    p.add_argument("--write", action="store_true", help="grava (sem isto, só mostra)")
    p.add_argument("--replace", help="campos em conflito em que vale a bible: light,outline")
    novo("status", cmd_status, "o que falta fazer e quantas imagens custa")
    p = novo("brief", cmd_brief, "o pedido de uma arte do inventário")
    p.add_argument("--item", required=True, help="o nome no inventário")
    if "doctor" not in sys.argv[1:2]:
        ES.add_command(sub, ES.cmd_style)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
