# Working on the repository

[← Back to the start](../README.md)

## Structure

```text
nb3-pixel/
├── .claude-plugin/
│   ├── plugin.json        the plugin
│   └── marketplace.json   the marketplace with that plugin
├── skills/                one folder per skill, complete on its own
│   ├── nb3-bible/         SKILL.md, MODELO.md, exemplos/, tools/
│   ├── nb3-humanoid/      SKILL.md, PROMPTS.md, cards/, tools/
│   ├── nb3-complement/    SKILL.md, ACOES.md, PROMPTS.md, acoes/, cards/, tools/
│   ├── nb3-non-humanoid/  SKILL.md, PROMPTS.md, cards/, tools/
│   ├── nb3-object/        SKILL.md, PROMPTS.md, cards/, tools/
│   ├── nb3-scene/         SKILL.md, PROMPTS.md, FUNDO.md, cards/, tools/
│   ├── nb3-particle/      SKILL.md, DESENHO.md, IMAGEM.md, EFEITOS.md, quadros/, modelos/, exemplos/, tools/
│   └── nb3-light/         SKILL.md, GODOT.md, godot/, exemplos/, tools/
├── docs/                  the pages for users, with their images in docs/img/
├── scripts/
│   ├── build_zips.py      one ZIP per skill
│   └── pack_cards.py      packs the nb3-humanoid cards into a few images
└── README.md
```

`SKILL.md` is what Claude reads. The pages in `docs/` are for people, and they don't go into the skill ZIPs.

## Repeated files

Each skill carries its own copy of `tools/estilo.py`, `tools/palette.py`, `tools/doctor.py` and, in the ones that clean images, `tools/snap.py`. The five that check Gemini images also share `tools/aceite.py`, which records what the user accepted. If you change one copy, change the others. `build_zips.py` stops if they differ.

## Creating a new skill

1. Create `skills/<name>/` with a `SKILL.md` whose `name` equals `<name>`.
2. If it reads the style, copy the `tools/` files above from a skill that already has them.
3. Write a short page in `docs/skills/<name>.md` and add the skill to the gallery and the tables in the [README](../README.md).
4. Run `python scripts/build_zips.py <name>`.

The plugin finds the new skill by itself, with no change to `plugin.json`.

## What `build_zips.py` checks

- a `name` equal to the folder's, and a `description`;
- at most 200 files per skill, which is what claude.ai accepts in a ZIP;
- no compressed files inside the skill (`.zip`, `.tar`...), which claude.ai rejects;
- the repeated files being identical in all of them.

Because of the file limit, `nb3-humanoid` packs its cards into `cards/<format>/<view>_<cycle>.png`, with `cards/atlas.json`. `scripts/pack_cards.py` rebuilds those atlases from the loose cards.

## Not done yet

Isometric scenery, and others the game may call for.
