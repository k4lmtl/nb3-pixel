# Mexer no repositório

[← Voltar ao início](../README.md)

## Estrutura

```text
nb3-pixel/
├── .claude-plugin/
│   ├── plugin.json        o plugin
│   └── marketplace.json   o marketplace com esse plugin
├── skills/                uma pasta por skill, completa sozinha
│   ├── nb3-bible/         SKILL.md, MODELO.md, exemplos/, tools/
│   ├── nb3-humanoid/      SKILL.md, PROMPTS.md, cards/, tools/
│   ├── nb3-complement/    SKILL.md, ACOES.md, PROMPTS.md, acoes/, cards/, tools/
│   ├── nb3-non-humanoid/  SKILL.md, PROMPTS.md, cards/, tools/
│   ├── nb3-objects-beta/  SKILL.md, PROMPTS.md, cards/, tools/
│   ├── nb3-scene/         SKILL.md, PROMPTS.md, FUNDO.md, cards/, tools/
│   ├── nb3-particle/      SKILL.md, DESENHO.md, IMAGEM.md, EFEITOS.md, quadros/, modelos/, exemplos/, tools/
│   └── nb3-light/         SKILL.md, GODOT.md, godot/, exemplos/, tools/
├── docs/                  as páginas para quem usa, e as imagens delas em docs/img/
├── scripts/
│   ├── build_zips.py      um ZIP por skill
│   └── pack_cards.py      junta as cartas da nb3-humanoid em poucas imagens
└── README.md
```

O `SKILL.md` é o que o Claude lê. As páginas em `docs/` são para gente, e não entram nos ZIPs das skills.

## Arquivos que se repetem

Cada skill leva a sua cópia de `tools/estilo.py`, `tools/palette.py`, `tools/doctor.py` e, nas que limpam imagem, `tools/snap.py`. Quem muda uma cópia muda as outras. O `build_zips.py` para se elas estiverem diferentes.

## Criar uma skill nova

1. Crie `skills/<nome>/` com um `SKILL.md` cujo `name` é igual a `<nome>`.
2. Se ela ler o estilo, copie os arquivos de `tools/` acima de uma skill que já tem.
3. Escreva uma página curta em `docs/skills/<nome>.md` e ponha a skill na galeria e nas tabelas do [README](../README.md).
4. Rode `python scripts/build_zips.py <nome>`.

O plugin acha a skill nova sozinho, sem mudar o `plugin.json`.

## O que o `build_zips.py` confere

- o `name` igual ao da pasta, e uma `description`;
- no máximo 200 arquivos por skill, que é o que o claude.ai aceita num ZIP;
- nenhum arquivo compactado dentro da skill (`.zip`, `.tar`...), que o claude.ai recusa;
- os arquivos repetidos iguais em todas.

Por causa do limite de arquivos, a `nb3-humanoid` junta as cartas em `cards/<formato>/<vista>_<ciclo>.png`, com `cards/atlas.json`. O `scripts/pack_cards.py` refaz esses atlas a partir das cartas soltas.

## Ainda não feito

Cenário isométrico, e outras que o jogo pedir.
