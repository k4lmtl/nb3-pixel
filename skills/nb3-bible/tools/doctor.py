"""Conferência do ambiente, para rodar no começo de uma sessão nova (walk.py doctor, obj.py doctor).

Só usa a biblioteca padrão até confirmar que pillow e numpy existem, para que um Python sem eles
ainda mostre o que falta em vez de quebrar na importação. Cada skill passa as conferências dela.
O mesmo arquivo vai nas duas skills; scripts/build_zips.py confere que as cópias são iguais.
"""

import importlib
import os
import sys
import tempfile

MIN_PY = (3, 8)
MODULES = (("numpy", "numpy"), ("PIL", "pillow"))


def _writable(path):
    try:
        os.makedirs(path, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path):
            pass
        return True
    except OSError:
        return False


def style_check():
    """O estilo do projeto (pixel_estilo.json) a partir da pasta de trabalho: não ter ainda é normal."""
    import estilo as ES
    path = ES.find(os.getcwd())
    if not path:
        return True, f"nenhum {ES.FILE} ainda (crie com o subcomando style --new)", ""
    ES.load(path)
    return True, path, ""


def run(skill, checks):
    """checks: lista de (nome, função). A função devolve (ok, detalhe, como resolver) e só roda
    se pillow e numpy importaram, porque é ali que as skills os usam."""
    sys.stdout.reconfigure(encoding="utf-8")
    problems = []

    def line(ok, label, detail="", fix=""):
        print(("ok     " if ok else "FALTA  ") + label + (f": {detail}" if detail else ""))
        if not ok:
            problems.append(label)
            if fix:
                print("       -> " + fix)

    v = sys.version_info
    line(v[:2] >= MIN_PY, "python", f"{v[0]}.{v[1]}.{v[2]}",
         f"use Python {MIN_PY[0]}.{MIN_PY[1]} ou mais novo")
    missing = []
    for mod, pkg in MODULES:
        try:
            m = importlib.import_module(mod)
            line(True, pkg, getattr(m, "__version__", "instalado"))
        except ImportError:
            missing.append(pkg)
            line(False, pkg, "não instalado")
    if missing:
        print(f"       -> rode: {sys.executable} -m pip install {' '.join(missing)}")
    cwd = os.getcwd()
    line(_writable(cwd), "pasta de trabalho gravável", cwd,
         "rode as ferramentas a partir de uma pasta onde dá para criar arquivos")
    if missing:
        print("(as conferências dos bonecos e das imagens precisam de pillow e numpy; rode o doctor de novo depois de instalar)")
    else:
        for label, fn in checks:
            try:
                ok, detail, fix = fn()
            except BaseException as e:  # SystemExit das ferramentas também conta como falha
                ok, detail, fix = False, str(e) or type(e).__name__, ""
            line(ok, label, detail, fix)
    if problems:
        print(f"DOCTOR: {len(problems)} problema(s) em {skill}: " + ", ".join(problems))
        sys.exit(1)
    print(f"DOCTOR OK ({skill})")
