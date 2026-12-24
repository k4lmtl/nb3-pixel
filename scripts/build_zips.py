#!/usr/bin/env python3
"""Monta um zip por skill, pronto para subir no claude.ai.

Uso:
    python scripts/build_zips.py                 # todas as skills, em dist/
    python scripts/build_zips.py nb3-object      # só uma
    python scripts/build_zips.py --out ~/zips    # outra pasta de saída

Cada zip tem a pasta da skill na raiz (nb3-humanoid/SKILL.md, nb3-humanoid/tools/...),
sem __pycache__, .pyc nem .DS_Store. Antes de montar, confere:
- que cada SKILL.md tem name igual ao nome da pasta e uma description;
- que nenhuma skill passa de 200 arquivos, o máximo que o claude.ai aceita num zip;
- que nenhuma skill tem arquivo compactado dentro (.zip, .tar, .gz...), que o claude.ai recusa;
- que os arquivos compartilhados (tools/estilo.py, tools/palette.py, tools/doctor.py, tools/snap.py) são
  iguais em todas as skills que os têm, porque cada skill leva a sua cópia.
Só usa a biblioteca padrão do Python.
"""
import argparse
import filecmp
import re
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SHARED = ["tools/estilo.py", "tools/palette.py", "tools/doctor.py", "tools/snap.py", "tools/LICENSE-pixel-snapper"]
# a paleta nova da nb3-humanoid ainda não foi para as outras skills; quando for, esvazie isto
OWN_COPY = {"tools/palette.py": {"nb3-humanoid"}}
SKIP_DIRS = {"__pycache__", ".git"}
SKIP_FILES = {".DS_Store", "Thumbs.db"}
SKIP_SUFFIXES = {".pyc", ".pyo"}
MAX_FILES = 200   # o claude.ai recusa zips com mais arquivos
ARCHIVES = (".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar")   # e zip dentro do zip


def frontmatter(skill_md):
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def check_skill(folder):
    erros = []
    md = folder / "SKILL.md"
    if not md.is_file():
        return [f"{folder.name}: falta SKILL.md"]
    fm = frontmatter(md)
    if fm.get("name") != folder.name:
        erros.append(f"{folder.name}: name no SKILL.md é {fm.get('name')!r}, "
                     f"devia ser {folder.name!r}")
    if not fm.get("description"):
        erros.append(f"{folder.name}: SKILL.md sem description")
    files = [rel for _, rel in files_of(folder)]
    if len(files) > MAX_FILES:
        erros.append(f"{folder.name}: {len(files)} arquivos, o claude.ai aceita no máximo {MAX_FILES}; "
                     f"junte imagens parecidas numa só (veja scripts/pack_cards.py)")
    packed = [rel.as_posix() for rel in files if rel.name.lower().endswith(ARCHIVES)]
    if packed:
        erros.append(f"{folder.name}: arquivo compactado dentro da skill, que o claude.ai recusa: " + ", ".join(packed))
    return erros


def check_shared(folders):
    erros = []
    for rel in SHARED:
        com = [f for f in folders if (f / rel).is_file() and f.name not in OWN_COPY.get(rel, ())]
        for f in com[1:]:
            if not filecmp.cmp(com[0] / rel, f / rel, shallow=False):
                erros.append(f"{rel} diferente entre {com[0].name} e {f.name}: "
                             f"copie a versão certa para as duas")
    return erros


def files_of(folder):
    for p in sorted(folder.rglob("*")):
        rel = p.relative_to(folder)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.is_dir() or p.name in SKIP_FILES or p.suffix in SKIP_SUFFIXES:
            continue
        yield p, rel


def build(folder, out_dir):
    dest = out_dir / f"{folder.name}.zip"
    tmp = dest.with_suffix(".zip.tmp")
    n = 0
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for p, rel in files_of(folder):
            z.write(p, f"{folder.name}/{rel.as_posix()}")
            n += 1
    with zipfile.ZipFile(tmp) as z:
        if f"{folder.name}/SKILL.md" not in z.namelist():
            tmp.unlink()
            raise SystemExit(f"{dest.name}: SKILL.md não ficou na raiz da pasta")
    tmp.replace(dest)
    return dest, n


def main():
    ap = argparse.ArgumentParser(description="Monta um zip por skill.")
    ap.add_argument("skills", nargs="*", help="nomes das skills (padrão: todas)")
    ap.add_argument("--skills-dir", type=Path, default=REPO / "skills",
                    help="pasta com uma subpasta por skill (padrão: skills/)")
    ap.add_argument("--out", type=Path, default=REPO / "dist",
                    help="pasta dos zips (padrão: dist/)")
    a = ap.parse_args()

    todas = sorted(d for d in a.skills_dir.iterdir()
                   if d.is_dir() and (d / "SKILL.md").is_file())
    if not todas:
        raise SystemExit(f"nenhuma skill em {a.skills_dir}")
    if a.skills:
        nomes = {d.name: d for d in todas}
        faltam = [s for s in a.skills if s not in nomes]
        if faltam:
            raise SystemExit("skill não encontrada: " + ", ".join(faltam))
        escolhidas = [nomes[s] for s in a.skills]
    else:
        escolhidas = todas

    erros = [e for d in escolhidas for e in check_skill(d)] + check_shared(todas)
    if erros:
        print("\n".join("ERRO: " + e for e in erros), file=sys.stderr)
        raise SystemExit(1)

    a.out.mkdir(parents=True, exist_ok=True)
    for d in escolhidas:
        dest, n = build(d, a.out)
        print(f"{dest}  ({n} arquivos, {dest.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
