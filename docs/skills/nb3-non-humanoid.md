# Creatures

[← Back to the start](../../README.md) · [All skills](README.md)

<img src="../img/criaturas.png" width="820" alt="The 11 example creatures: dog, cat, pig, fox, bat, bird, hawk, spider, slime, ghost and large ghost">

`nb3-non-humanoid`

Creates animals, monsters and spirits. Each body has its own grey puppet, made with code, that gives Gemini the poses:

- **quadrupeds:** dog, cat, pig, fox, and similar ones such as wolf and rat;
- **flyers:** bat, bird, hawk;
- **many legs:** spider, insect, crab;
- **floaters:** ghost, floating eye, slime.

Each creature can have up to 6 animations of 8 frames: idle, move, run, attack, take damage and die.

## What to ask for

```text
Create a grey wolf with yellow eyes, seen from above, that walks, attacks and dies.
```

```text
I need a blue slime for a side-view game, idle and hopping.
```

## What you get

- the sheet of the creature standing still, to approve
- one sprite sheet per animation, with a JSON of each frame's timing
- the GIFs

## How many Gemini images

1 for the pose sheet. Then, per animation, **6** in a game seen from above (3 directions) or **2** in a side-view game. A small creature may take fewer, because the directions fit together.

## What has been tested

The sheets of the 11 creatures in the image above came from Gemini. The current way of animating, with the whole sheet as a reference, was tested with four of them (fox, hawk, spider and slime) moving sideways, with 8 frames per image. The other animations and directions have not been tested yet. Look carefully at the first image of each animation, especially the size of the flyers.

## Limits

- There is no isometric view.
- Gemini tends to draw animals bigger than requested. The skill measures and reduces everything at the same scale.
- When the drawing has more detail than the frame can hold, because its pixels are too fine or the animal came out 1.5 times bigger or more, the skill stops before it extracts anything. You can generate the image again, keep the detailed frames in a separate file, or accept the blurred size.
- Ghosts and floating eyes have no "move" by default: the game uses the idle animation, which already sways.

## Details

[`SKILL.md`](../../skills/nb3-non-humanoid/SKILL.md) has the method, and [`PROMPTS.md`](../../skills/nb3-non-humanoid/PROMPTS.md) explains the creature's spec file.
