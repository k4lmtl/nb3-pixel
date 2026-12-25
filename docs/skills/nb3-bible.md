# Art direction

[← Back to the start](../../README.md) · [All skills](README.md)

<img src="../img/nb3-bible.png" width="480" alt="Summary of an art direction: format, tile, light, outline and one color each for collecting, healing, danger and mining">

`nb3-bible`

Helps you settle the look of the game before drawing. Claude studies the project and proposes each choice with its reason, and you accept or change it: the size of the characters, the camera, the palette, the light, the outline and the color of each function, such as danger and healing.

It also lists the art that is missing and how many images each piece costs. It is optional: the other skills work without it.

## What to ask for

```text
Do the art direction for my game and list the missing sprites.
```

```text
What art is still missing from the project, and where do I start?
```

## What you get

- `docs/art-bible.md`, with each decision and its reason
- `pixel_estilo.json`, which the other skills read
- the list of missing art, with its cost in images

## How many Gemini images

None. It doesn't draw: the other skills make the art.

## What has been tested

A made-up test game, with and without it. It has not yet been tested with Gemini images made from it.

## Limits

- It doesn't delete or replace a decision already written unless you choose to. When something in the game goes against one, it asks if you want to fix it or keep it.

## Details

[`SKILL.md`](../../skills/nb3-bible/SKILL.md) has the method. [This example](../../skills/nb3-bible/exemplos/art-bible.md) is a completed art direction for a made-up game.
