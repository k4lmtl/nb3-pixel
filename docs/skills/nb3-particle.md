# Effects

[← Back to the start](../../README.md) · [All skills](README.md)

<img src="../img/efeitos.gif" width="820" alt="The 15 ready-made effects, animated: fire, comet, explosion, impact, lightning, ice, slash, pickup, healing, poison, dust, projectile, portal, charge and black hole">

`nb3-particle`

Draws, colors and animates effects with code, without going through Gemini. It is the best skill to start with, because the answer is already the finished effect. Once you have seen an effect, Claude tells you about a problem and asks before changing it.

The 15 in the image above come in any color and size. If none of them fits, describe another, and Claude creates one with the same building blocks.

## What to ask for

```text
Make an ice explosion in 8 frames.
```

```text
I want the ready-made portal, in green, at 64 px.
```

```text
Create a rain of dry leaves swirling around the character.
```

## What you get

- the sprite sheet, with a transparent background
- the glow on a separate sheet, to add behind the effect in the game
- a GIF and a JSON with the timing, the center and the flash frame

## How many Gemini images

None.

## What has been tested

The 15 ready-made ones always come out identical to the examples. A new effect goes through an automatic check, but the check can't see whether the picture looks good: look at the frames and ask for adjustments.

## Limits

- Ready-made effects come in 4 or 8 frames. New ones also come in 12 or 16.
- Below about 40 px, the effect loses detail.
- It doesn't open video. To show a reference, send a GIF or a screenshot.

## Details

[`SKILL.md`](../../skills/nb3-particle/SKILL.md) has the method, [`DESENHO.md`](../../skills/nb3-particle/DESENHO.md) teaches how to create an effect, and [`IMAGEM.md`](../../skills/nb3-particle/IMAGEM.md) explains how to animate an image you already have.
