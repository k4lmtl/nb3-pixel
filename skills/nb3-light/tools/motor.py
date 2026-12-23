"""Leva o mapa ao Godot 4: copia a folha, o mapa e os shaders, e monta duas cenas de teste já ligadas a eles."""

import os
import shutil

import folha as F

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Sem isto, o Godot comprime e borra a textura quando percebe que ela é usada em 3D, e o mapa perde a direção.
IMPORTA = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=0
compress/normal_map=2
mipmaps/generate=false
roughness/mode=1
detect_3d/compress_to=0
"""


def projeto(pasta):
    p = os.path.abspath(pasta)
    while True:
        if os.path.isfile(os.path.join(p, "project.godot")):
            return p
        acima = os.path.dirname(p)
        if acima == p:
            return None
        p = acima


def exporta(a, g, nome, mapa):
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    raiz = projeto(out)
    if not raiz:
        raiz = out
        with open(os.path.join(out, "project.godot"), "w", encoding="utf-8") as f:
            f.write('config_version=5\n\n[application]\n\nconfig/name="teste nb3-light"\nrun/main_scene="res://teste_2d.tscn"\n\n'
                    '[rendering]\n\ntextures/canvas_textures/default_texture_filter=0\n')
        print(f"projeto de teste novo: {out}")
    rel = os.path.relpath(out, raiz).replace(os.sep, "/")
    res = "res:/" if rel == "." else "res://" + rel
    fs, mp = nome + ".png", nome + "_normal.png"
    for de, para in ((a.sheet, fs), (mapa, mp)):
        alvo = os.path.join(out, para)
        if os.path.abspath(de) != alvo:
            shutil.copyfile(de, alvo)
        if not os.path.exists(alvo + ".import"):
            open(alvo + ".import", "w", encoding="utf-8").write(IMPORTA)
    troca = {"RES": res, "FOLHA": fs, "MAPA": mp, "COLUNAS": g.colunas, "LINHAS": g.linhas, "MS": g.ms, "PX": f"{a.px:.6g}",
             "MEIO": f"{g.h / 2:g}", "XE": -int(g.w * .95), "XD": int(g.w * .95), "ZOOM": max(1, min(6, 1000 // (g.w * 3)))}
    for f in sorted(os.listdir(os.path.join(SKILL, "godot"))):
        t = open(os.path.join(SKILL, "godot", f), encoding="utf-8").read()
        if f.endswith(".tscn"):
            for k, v in troca.items():
                t = t.replace("{" + k + "}", str(v))
        elif os.path.exists(os.path.join(out, f)):
            continue                                          # shader ou script que já está lá pode ter ajuste do projeto
        with open(os.path.join(out, f), "w", encoding="utf-8", newline="\n") as s:
            s.write(t)
    print(f"arquivos em {res}: {fs}, {mp}, 2 shaders, 2 cenas de teste e os scripts delas")
    print("abra o projeto no Godot e rode teste_2d.tscn e teste_3d.tscn com F6 (a cena aberta)")
