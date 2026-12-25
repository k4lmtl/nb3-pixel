# Characters

[← Back to the start](../../README.md) · [All skills](README.md)

<img src="../img/nb3-humanoid.gif" width="480" alt="Four characters walking, in the 32, 48, 64 and 128 px sizes">

`nb3-humanoid`

Creates a humanoid character and animates it walking, running and standing idle, in 8 frames. It starts from a sprite the game already has, a drawing or photo, or just a description.

First comes a sheet with the character standing in 4 poses. You adjust and approve that sheet, and only then comes the animation.

Before each animation, the skill dresses 8 mannequins with the character you approved: the helmet, hat or hair, the sleeves and gloves, the skirt, the boots and the eyes, each one in the place and size it has on the sheet. You see them moving in a GIF and say if the movement is right. Changing it at that point takes no Gemini image. After your yes, Gemini draws the character over the mannequins.

If something is wrong with an image, Claude says what it is and what fixing it costs, and asks if you want to fix it or keep it. A correction goes in the same Gemini conversation, and the earlier image is kept.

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
| `studio_64` | 64×64 | 1 | 3 |
| `heroic_128` | 128×128 | 1 | 6 |

The left side is a mirror of the right and takes no image. With 8 directions, there are 5 sides to generate instead of 3. At 64 px, the 8 frames come in a single image whenever they fit. If they don't, for example with a very tall hat, the skill splits that direction into two halves of 4 frames, which takes 2 images instead of 1. Running and standing idle cost the same as walking.

## What has been tested

The 4-pose sheet, the diagonal walk and the diagonal run, in all 4 sizes. At 64 px, also the run seen from the side and from the front.

The run was made with the dressed mannequins, with the same knight in every size. This is what the diagonal took in Gemini in each size:

| Size | Images generated for the run | Corrections |
| :- | :- | :- |
| 32 px | 1, with all 8 frames | none |
| 48 px | 1, with all 8 frames | none |
| 64 px | 1, with all 8 frames | none |
| 128 px | 1 per half | 1 per half, for the eye color, a sleeve and a skirt that looked like shorts in one frame |

The side and the front, at 64 px, took 1 image each, with all 8 frames and no correction. In the front view, the lower boot came out with a pointed toe in 6 frames, copied from the mannequins, and it was kept that way. The mannequins now have a round toe, which hasn't been through the website yet.

It is only one character, so don't expect every one to come out right the first time.

The walk was tested earlier, with a different character in each size: the four in the image above. Those mannequins carried only the character's head:

| Size | Images generated for the walk | Corrections |
| :- | :- | :- |
| 32 px | 2: the first one didn't follow the mannequins | none |
| 48 px | 2: the first one didn't follow the mannequins | 1, for an extra knot on a headband in one frame |
| 64 px, in two halves | 1 for the first half and 2 for the second, whose first try came out with smaller pixels | 1 per half, for hair that changed shape between frames |
| 128 px | 1 per half | none |

At 64 px, that table was made with a plain round head on the mannequins. For characters with long hair, the mannequin then got the outline of the top of the hair, taken from the approved sheet. The same 64 px character was generated again, once per half and with no correction: the top of the hair kept its shape in 7 of the 8 frames, against 2 before. Those frames weren't perfect: one head came out 2 pixels too high, one face 1 pixel too high, and the eyes changed color between the two halves.

The pose sheet uses the same standard mannequins for every character, in each size: bald, checkered, with marked shoes and both feet on the ground. Each size was tested with one good image, so check the result every time. At 64 and 128 px, the character's face picked up details from the style reference image, such as white in the eyes and a mouth the request asked not to draw.

After the first tries at 32 and 48 px, the request itself was changed. Expect to generate some images twice. The skill checks each one and says when to generate it again or what to correct.

The back, the back diagonal and standing idle have not been through the website yet in any size, and neither have the side and the front at 32, 48 and 128 px or walking. The walk hasn't been through it with the dressed mannequins, and at 64 px it has only been tested in two halves.

## Limits

- It doesn't do the side view used in platformers.
- Jumping and any other action belong to [`nb3-complement`](nb3-complement.md).
- The face and hair may change slightly from one frame to the next. The skill doesn't fix that with code: it compares the 8 frames, says which one stands out and writes the correction request for you to paste into Gemini.
- At 128 px, Gemini draws the head at almost the same height in every frame, so the bounce in the walk may come out smaller than the mannequin's.

## Details

[`SKILL.md`](../../skills/nb3-humanoid/SKILL.md) has the whole method, and [`PROMPTS.md`](../../skills/nb3-humanoid/PROMPTS.md) explains the character's spec file.
