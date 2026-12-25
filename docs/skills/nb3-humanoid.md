# Characters

[← Back to the start](../../README.md) · [All skills](README.md)

<img src="../img/nb3-humanoid.gif" width="480" alt="Four characters walking, in the 32, 48, 64 and 128 px sizes">

`nb3-humanoid`

Creates a humanoid character and animates it walking, running and standing idle, in 8 frames. It starts from a sprite the game already has, a drawing or photo, or just a description.

First comes a sheet with the character standing in 4 poses. You adjust and approve that sheet, and only then comes the animation.

## What to ask for

```text
Create a 64 px pixel art character, seen from above, walking in 4 directions.
She is a baker with a white apron and a yellow headscarf.
```

```text
I have this drawing. Turn it into a 32 px character for my game.
```

## What you get

- the approved 4-pose sheet (`entrega/folha_4_poses.png`)
- the animation's sprite sheet, with one row per direction
- a GIF of each direction
- the character's palette, which the next animations use

## How many Gemini images

| Format | Frame size | Pose sheet | Walking in 4 directions |
| :- | :- | :-: | :-: |
| `chibi_32` | 32×32 | 1 | 3 |
| `cozy_48` | 48×48 | 1 | 3 |
| `studio_64` | 64×64 | 1 | 6 |
| `heroic_128` | 128×128 | 1 | 6 |

The left side is a mirror of the right and takes no image. With 8 directions, there are 5 sides to generate instead of 3. Running and standing idle cost the same as walking.

## What has been tested

The 4-pose sheet and the diagonal walk, in all 4 sizes, with one character in each. They are the four in the image above.

At 32, 48 and 64 px, the skill now builds the walk request by itself. It measures the approved pose sheet and makes checkered mannequins, with 1 small square per pixel, and a text with the pixel count of each body part. This is what each size took in Gemini:

| Size | Images generated for the walk | Corrections |
| :- | :- | :- |
| 32 px | 2: the first one didn't follow the mannequins | none |
| 48 px | 2: the first one didn't follow the mannequins | 1, for an extra knot on a headband in one frame |
| 64 px, in two halves | 1 for the first half and 2 for the second, whose first try came out with smaller pixels | 1 per half, for hair that changed shape between frames |

That table was made with a plain round head on the mannequins. For characters with long hair, the mannequin now carries the outline of the top of the hair, taken from the approved sheet. The same 64 px character was generated again, once per half and with no correction: the top of the hair kept its shape in 7 of the 8 frames, against 2 before. Those frames weren't perfect: one head came out 2 pixels too high, one face 1 pixel too high, and the eyes changed color between the two halves.

The pose sheet uses the same standard mannequins for every character, in each size: bald, checkered, with marked shoes and both feet on the ground. Each size was tested with one good image, so check the result every time. At 64 and 128 px, the character's face picked up details from the style reference image, such as white in the eyes and a mouth the request asked not to draw.

After the first tries at 32 and 48 px, the walk request itself was changed. Expect to generate some images twice. The skill checks each one and says when to generate it again or what to correct.

The other directions, running and standing idle have not been through the website yet with the current method.

## Limits

- It doesn't do the side view used in platformers.
- Jumping and any other action belong to [`nb3-complement`](nb3-complement.md).
- The face and hair may change slightly from one frame to the next. The skill doesn't fix that with code: it compares the 8 frames, says which one stands out and writes the correction request for you to paste into Gemini.
- At 128 px, Gemini draws the head at almost the same height in every frame, so the bounce in the walk may come out smaller than the mannequin's.

## Details

[`SKILL.md`](../../skills/nb3-humanoid/SKILL.md) has the whole method, and [`PROMPTS.md`](../../skills/nb3-humanoid/PROMPTS.md) explains the character's spec file.
