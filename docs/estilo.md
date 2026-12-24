# The project style and the order of use

[← Back to the start](../README.md)

## One file for the whole game

`pixel_estilo.json` lives in your game's folder and stores what everything in it has in common:

- the format and view of the characters, and the tile size;
- the palette, in words and in locked colors (`palette_hex`);
- the direction of the light, the outline and how many shading tones;
- the anchor image, which is the look you approved.

The skills read this file on their own. You don't need to write it: after the first approved character, Claude offers to create it. Without it, everything works with the defaults: light from the top left, a dark outline and 3 tones.

`nb3-light` is the exception. It starts from a finished sheet and doesn't need the file.

## An order that works

Each skill works on its own, and you can start with any of them. For a whole game, this order avoids redoing work:

1. **Art direction**, if you want to settle everything first, with [`nb3-bible`](skills/nb3-bible.md).
2. **The first character**, with [`nb3-humanoid`](skills/nb3-humanoid.md). When you approve the pose sheet, the skill offers to save its palette and look in the style.
3. **The other characters and the creatures**, which inherit that style. Special actions come from [`nb3-complement`](skills/nb3-complement.md), without redoing the pose sheet.
4. **Objects and icons**, with [`nb3-object`](skills/nb3-object.md). If the game starts with them, this is the skill that creates the style.
5. **Scenery**, with [`nb3-scene`](skills/nb3-scene.md). An approved object sheet helps the floor and walls match the rest.
6. **Effects**, with [`nb3-particle`](skills/nb3-particle.md): the magic, the hit, the landing dust.
7. **Light**, with [`nb3-light`](skills/nb3-light.md), if the game has real lights.

> [!TIP]
> If your game will have lights, say so before the first character. With `"light": "front"` in the style, the drawing comes out without shading painted on one side, and the game's light doesn't clash with it.

## Commands

Claude runs these commands for you. They are here for anyone who wants to use them directly. Each skill carries its own copy of the same code, in `tools/estilo.py`.

| Skill | See or create the style |
| :- | :- |
| `nb3-humanoid` | `walk.py style` |
| `nb3-complement` | `comp.py style` |
| `nb3-non-humanoid` | `cria.py style` |
| `nb3-object` | `obj.py style` |
| `nb3-scene` | `cena.py style` |
| `nb3-particle` | `fx.py style` |
| `nb3-bible` | `bible.py style` |

With no option, the command shows the style it found. With `--new <game folder>`, it creates one.
