# Scenery

[← Back to the start](../../README.md) · [All skills](README.md)

<img src="../img/nb3-scene.gif" width="480" alt="A bluish cave with four layers moving at different speeds">

`nb3-scene`

Makes two kinds of scenery:

- **textures that tile with no seams**, to build the map: floor, wall in bands (wallpaper, wainscoting, baseboard), ceiling, door, window, and variations with stains and wear. They work for a tilemap seen from above and for the walls of a 3D game;
- **the whole background of a side-view level**, split into layers that move at different speeds (parallax).

If something is wrong with an image, Claude says what it is and what fixing it costs, and asks if you want to fix it or keep it. A correction goes in the same Gemini conversation, and the earlier image is kept.

## What to ask for

```text
Make a stone floor and a brick wall in 32 px tiles, with 3 variations of the floor.
```

```text
Create a background of a city at night, with 4 parallax layers, for a platformer.
```

## What you get

- the individual tiles, and all of them together in one image with a JSON
- a test room with your character inside, to see the scale
- for a level background: each layer as a PNG, a GIF of the camera moving and a Godot scene with `Parallax2D`

## How many Gemini images

1 per surface, plus 1 for its variations. If the seam shows and you want it repaired, 1 more. A background with 4 layers takes 5.

## What has been tested

A wooden floor and a papered wall with wainscoting, with a door, a window and stains, and the cave in the image above, with 4 layers on a 256×144 screen.

## Limits

- It doesn't do isometric scenery, or a whole painted scene seen from above.
- Furniture and objects belong to [`nb3-object`](nb3-object.md).
- Gemini sometimes draws with finer pixels than requested. The skill measures this and stops before it extracts anything, because the detail would be lost. You can generate the image again, keep a surface as a tile twice as large, or accept the blurred size.
- The recommended screen size for the background is 256×144, close to the maximum. In a bigger game, scale it up in the engine.
- The ready-made Godot scene needs version 4.3 or later. In another engine, the JSON gives the order and speed of each layer.

## Details

[`SKILL.md`](../../skills/nb3-scene/SKILL.md) covers the textures, [`FUNDO.md`](../../skills/nb3-scene/FUNDO.md) covers the parallax, and [`PROMPTS.md`](../../skills/nb3-scene/PROMPTS.md) explains the spec files.
