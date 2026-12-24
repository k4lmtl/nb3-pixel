# Other actions

[← Back to the start](../../README.md) · [All skills](README.md)

<img src="../img/nb3-complement.gif" width="480" alt="Two grey mannequins, one toasting and the other waving, each next to the character in the same pose">

`nb3-complement`

Makes the character do anything else. First comes an animated grey mannequin, made with code, so you can approve the movement. Then Gemini draws your character over it.

It uses the same character folder as [`nb3-humanoid`](nb3-humanoid.md), so what you already approved there works here.

## What to ask for

```text
Make my character fish.
```

```text
I want just the mannequin of a hammer blow, in 4 frames.
```

## What you get

- the mannequin GIF, to approve before spending images
- the action's sprite sheet and its GIF
- a GIF with the mannequin and the character side by side

## How many Gemini images

From 1 to 4 per direction:

- **1** at 32 and 48 px;
- **2** at 64 and 128 px;
- **3 or 4** at 128 px, when the action is wide, such as a sword swing.

The count is for 8 frames. With 4 frames, 64 and 128 px take half as many. Claude tells you the exact number before starting. The mannequin alone takes none.

## The 31 ready-made actions

- **Everyday:** opening a door, waving, clapping, celebrating, talking, dancing, arguing, stretching, reading, picking something up, bowing, praying, playing the flute
- **Eating and resting:** snacking while standing, toasting with tea, eating from a bowl, napping at the table, sleeping
- **Work:** chopping wood, pushing, mining, fishing, watering, searching with a lantern
- **Combat:** attacking with a sword, casting with a staff, taking damage, falling dead
- **Emotion:** being startled, sighing, trembling with fear

Any other action comes from your description.

## What has been tested

Toasting at 64 px and waving at 128 px, both on the diagonal and in the image above. The toast took more than one try in Gemini to get the pixel size, the cup, the eyes in one frame and the skirt in the second half right. All 31 mannequins are ready, but the other actions have not been dressed with a character yet.

## Limits

- It doesn't draw furniture or scenery. A character who sits, sits on air, and the chair belongs to the game.
- It doesn't do the side view used in platformers.
- With two images per direction, the clothes may change slightly halfway through. The skill doesn't fix that with code: it measures the difference, says which part of which frame stands out and writes the correction request for you to paste into Gemini.

## Details

[`SKILL.md`](../../skills/nb3-complement/SKILL.md) has the method, and [`ACOES.md`](../../skills/nb3-complement/ACOES.md) teaches how to write a new action.
