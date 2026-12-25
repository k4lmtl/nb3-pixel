# Objects and icons

[← Back to the start](../../README.md) · [All skills](README.md)

<img src="../img/nb3-object.gif" width="480" alt="Icons of a sword, a shield, a spinning coin, a key, a diamond and a scroll, and objects: a lit torch, a barrel, a chest opening and closing, a vase and a potion">

`nb3-object`

Makes world objects and inventory icons, several in a single image. It works in the same four sizes as the characters: 32, 48, 64 and 128 px. It also animates an object from the sheet in 8 frames, such as a chest opening.

<img src="../img/bau_abrindo.gif" width="215" alt="An oak chest opening its lid and closing it again"> <img src="../img/tocha_acesa.gif" width="75" alt="A lit iron torch with its flame swaying"> <img src="../img/moeda_girando.gif" width="100" alt="A gold coin with a star, spinning in place">

## What to ask for

```text
Make a chest, a barrel, a crate and a torch at 32 px, with the same light as the characters.
```

```text
Animate the chest opening.
```

```text
Animate the coin spinning.
```

```text
I want 12 icons of 16 px for the inventory: 4 potions, 4 ores and 4 foods.
```

## The four sizes

Say how big your character is, and the skill picks the measurements of each object, the pixel size of the images and the final frame.

| Size | Closed chest | Barrel | Door | Chest opening |
|---|---|---|---|---|
| 32 | 24×20 | 18×24 | 22×32 | 1 image |
| 48 | 30×25 | 22×30 | 30×46 | 1 image |
| 64 | 36×30 | 26×35 | 42×62 | 1 image |
| 128 | 43×36 | 31×42 | 56×104 | 1 image |

These are starting measurements; you can ask for others, up to 128×128.

<img src="../img/bau_abrindo_32.gif" width="192" alt="A green 32 px chest opening its lid and closing it again"> <img src="../img/bau_abrindo_48.gif" width="192" alt="A red 48 px chest opening its lid and closing it again"> <img src="../img/bau_abrindo_64.gif" width="192" alt="A brown 64 px chest with a padlock opening its lid and closing it again">

## The four steps

1. **The sheet.** You see an example sheet, get the image of the grey boxes and the request, and create your own objects in Gemini.
2. **The movement.** Claude makes 8 mannequins with the colors and details of the object you approved, and shows them in a GIF. You approve the movement before spending an image.
3. **The animation.** The object cut out from your sheet and the mannequins go to Gemini. If the 8 frames don't fit in one image, they go in parts, and each part waits for you to approve the one before.
4. **The assembly.** Claude cuts out the frames, checks each one and builds the strip and the GIF.

If something is wrong with an image, Claude says what it is and what fixing it costs, and asks if you want to fix it or keep it. A correction goes in the same Gemini conversation, and the earlier image is kept.

## What you get

- one PNG per item, with a transparent background, in the game's frame (32×32, 48×48, 64×64 or 128×128)
- the sheet with all the items, to approve
- per animation, the 8-frame strip, the GIF and a JSON with the timing; the chest, the door and the lever go back with the same frames in reverse

## How many Gemini images

1 for up to 12 items, plus 1 per animation. An object more than 56 px wide or 64 px tall, movement included, takes 2, and one that passes both takes 4. There are 6 ready-made animation models: chest opening, fire, door, spinning coin, sparkle and lever.

## What has been tested

Object and icon sheets, and the chest opening in 8 frames in a single image, right on the first generation. That chest is the 128 size. At 32, 48 and 64 the sheet came out right the first time, and so did the chest at 32 and 48. The one at 64 needed a second generation, because the clasp jumped on top of the lid; the request was corrected. The 64 px chest was made again with the mannequins in the colors of the approved object, and came out right the first time. The other tests here used grey mannequins. The lit torch came out right the first time, at the 128 size. The spinning coin got the turn right the first time, but needed two more generations for the outline, the light and the rim to match in all 8 frames; the request was corrected. The door, sparkle and lever use the same method, but have not been tested with a Gemini image yet, and neither have animations in two halves.

## Limits

- At most 12 items per sheet. A large group becomes several sheets.
- The chest and door mannequins face the front. In the isometric view, those two animations use boxes instead.
- Gemini sometimes draws with finer pixels than requested. The skill measures this and stops before it extracts anything, because the detail would be lost. You can generate the sheet again, or keep the drawing at its own pixel size, about twice as large.
- Fire, magic and explosions work better in [`nb3-particle`](nb3-particle.md).

## Details

[`SKILL.md`](../../skills/nb3-object/SKILL.md) has the method, and [`PROMPTS.md`](../../skills/nb3-object/PROMPTS.md) explains the items' spec file. The full requests for the chest and the coin are in [`cards/exemplos`](../../skills/nb3-object/cards/exemplos).
