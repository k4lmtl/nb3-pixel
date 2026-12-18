#!/usr/bin/env python3
"""Junta as cartas soltas da nb3-character em atlas, uma imagem por formato, vista e ciclo.

O claude.ai aceita no máximo 200 arquivos por skill e recusa zip dentro do zip, por isso as
cartas (216 PNGs) vão juntas em poucas imagens, empilhadas uma embaixo da outra, com
cards/atlas.json dizendo o nome e o retângulo de cada uma. tools/formats.py recorta a carta
pedida e guarda no cache na primeira vez.

Uso (só para quem mexe nas cartas):
    python scripts/pack_cards.py <pasta com <formato>/<vista>/*.png> [--skill skills/nb3-character]

Confere no fim que cada recorte sai idêntico, pixel a pixel, à carta solta.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parent.parent
Image.MAX_IMAGE_PIXELS = None


def cycle_of(name):
    # ref2_<ciclo>_<dir>_<sufixo>.png ou ref_pose_idle_R.png
    parts = Path(name).stem.split("_")
    return parts[2] if parts[0] == "ref" and parts[1] == "pose" else parts[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("--skill", type=Path, default=REPO / "skills" / "nb3-character")
    a = ap.parse_args()
    cards = a.skill / "cards"
    index = {}
    for arch in sorted(p.name for p in a.src.iterdir() if p.is_dir()):
        for view in sorted(p.name for p in (a.src / arch).iterdir() if p.is_dir()):
            groups = {}
            for f in sorted((a.src / arch / view).glob("*.png")):
                groups.setdefault(cycle_of(f.name), []).append(f)
            for cyc, files in groups.items():
                ims = [np.asarray(Image.open(f).convert("RGB")) for f in files]
                packed = [(x[..., 0].astype(np.uint32) << 16) | (x[..., 1].astype(np.uint32) << 8) | x[..., 2] for x in ims]
                pal = np.unique(np.concatenate([np.unique(p) for p in packed]))
                if len(pal) > 256:
                    sys.exit(f"{arch}/{view}/{cyc}: mais de 256 cores, não cabe numa paleta")
                colors = [((int(c) >> 16) & 255, (int(c) >> 8) & 255, int(c) & 255) for c in pal]
                W = max(x.shape[1] for x in ims)
                H = sum(x.shape[0] for x in ims)
                atlas = np.zeros((H, W), np.uint8)
                rel = f"{arch}/{view}_{cyc}.png"
                y = 0
                for f, x, pk in zip(files, ims, packed):
                    h, w = x.shape[:2]
                    atlas[y:y + h, :w] = np.searchsorted(pal, pk).astype(np.uint8)
                    index[f"{arch}/{view}/{f.name}"] = {"atlas": rel, "x": 0, "y": y, "w": w, "h": h}
                    y += h
                out = Image.fromarray(atlas, "P")
                out.putpalette([v for c in colors for v in c])
                (cards / arch).mkdir(parents=True, exist_ok=True)
                out.save(cards / rel)
                print(f"{rel}: {len(files)} cartas, {W}x{H}, {len(colors)} cores")
    (cards / "atlas.json").write_text(json.dumps(index, indent=1, sort_keys=True), encoding="utf-8")
    # conferência: cada recorte igual à carta solta
    opened = {}
    for key, r in index.items():
        if r["atlas"] not in opened:
            opened[r["atlas"]] = Image.open(cards / r["atlas"]).convert("RGB")
        crop = np.asarray(opened[r["atlas"]].crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"])))
        orig = np.asarray(Image.open(a.src / key).convert("RGB"))
        if crop.shape != orig.shape or (crop != orig).any():
            sys.exit(f"recorte diferente da carta solta: {key}")
    print(f"{len(index)} cartas conferidas pixel a pixel em {len(opened)} atlas")


if __name__ == "__main__":
    main()
