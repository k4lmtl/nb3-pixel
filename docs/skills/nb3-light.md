# Light and volume

[← Back to the start](../../README.md) · [All skills](README.md)

<img src="../img/nb3-light.gif" width="480" alt="The same character with a light circling around her: without the map she brightens evenly, with the map only the side facing the light is lit">

`nb3-light`

A sprite is flat, so the game's light brightens the whole drawing evenly. This skill makes the volume map (normal map), a second image that says which way each pixel is facing. With it, the torch on the left lights only the left side.

Everything is made with code, and your sheet doesn't change. If Claude finds a problem in your sheet or in a map you already saw, it tells you and asks before changing anything.

## What to ask for

```text
Make the light map of this sprite sheet for Godot.
```

```text
My character looks like a sticker on the dark scenery. Give it volume.
```

## What you get

- the map, on the same grid as the sheet
- a GIF with the light passing by, with and without the map
- for Godot 4: shaders and two test scenes, in 2D and 3D

## How many Gemini images

None. It accepts a sheet from the other skills or any PNG with a transparent background.

## What has been tested

Godot 4.6.3, with the Compatibility renderer, in 2D and 3D. Forward+, Mobile and the other engines have not been tested yet. The map follows the OpenGL standard, which Godot, Unity and Blender read.

## Limits

- The volume is a guess based on the shape, not a measurement.
- Objects with flat faces, such as a chest or a fridge, need their faces marked once. Claude shows a ruler for that.
- If the drawing already has strong shading on one side, it clashes with the game's light. Ask for the drawing with front light.

## Details

[`SKILL.md`](../../skills/nb3-light/SKILL.md) has the method, and [`GODOT.md`](../../skills/nb3-light/GODOT.md) shows how to connect the map in Godot 4.
