<h1 align="center">nb3-pixel</h1>

<p align="center">
  <strong>Pixel art for your game, made by chatting with Claude.</strong><br>
  You ask. Claude writes the prompt, checks the image Gemini drew and hands you a finished sprite sheet.
</p>

<p align="center">
  <img src="docs/img/capa.gif" width="768" alt="A girl with black hair, a blue sweater and a backpack walks through a cave, past a crate, lit torches, a chest that opens and a vase, and reaches a blue and purple portal">
</p>

<p align="center">
  <sub>Character by nb3-humanoid, objects by nb3-object, cave by nb3-scene and portal by nb3-particle.</sub>
</p>

<p align="center">
  <a href="#what-you-can-make">What you can make</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#install">Install</a> ·
  <a href="#first-use">First use</a> ·
  <a href="#what-has-been-tested">What has been tested</a> ·
  <a href="#common-questions">Common questions</a>
</p>

nb3-pixel is a set of 8 Claude skills for people who are making a game and need pixel art. You don't need to know how to draw or code, and you don't need a paid API: the images come from the Gemini website (Nano Banana), on the free plan. Effects and light maps don't even go through it, because they are made with code.

## What you can make

Tap an image to open that skill's page.

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-humanoid.md"><img src="docs/img/nb3-humanoid.gif" width="100%" alt="Four characters walking side by side, in the 32, 48, 64 and 128 px sizes"></a><br>
      <strong><a href="docs/skills/nb3-humanoid.md">Characters</a></strong> · <code>nb3-humanoid</code><br>
      Walking, running and standing idle, in 4 or 8 directions.
    </td>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-complement.md"><img src="docs/img/nb3-complement.gif" width="100%" alt="Two grey mannequins, one toasting and the other waving, each next to the character in the same pose"></a><br>
      <strong><a href="docs/skills/nb3-complement.md">Other actions</a></strong> · <code>nb3-complement</code><br>
      31 ready-made actions, such as fighting, fishing and sleeping, or any you describe.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-non-humanoid.md"><img src="docs/img/nb3-non-humanoid.gif" width="100%" alt="A fox walking, a hawk flying, a spider walking and a slime hopping, each below its grey puppet"></a><br>
      <strong><a href="docs/skills/nb3-non-humanoid.md">Creatures</a></strong> · <code>nb3-non-humanoid</code><br>
      Animals, monsters and ghosts, with attack, hurt and death.
    </td>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-object.md"><img src="docs/img/nb3-object.gif" width="100%" alt="Icons of a sword, a shield, a spinning coin, a key, a diamond and a scroll, and objects: a lit torch, a barrel, a chest opening and closing, a vase and a potion"></a><br>
      <strong><a href="docs/skills/nb3-object.md">Objects and icons</a></strong> · <code>nb3-object</code><br>
      Up to 12 items in a single image, and short animations.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-scene.md"><img src="docs/img/nb3-scene.gif" width="100%" alt="A bluish cave with four layers moving at different speeds"></a><br>
      <strong><a href="docs/skills/nb3-scene.md">Scenery</a></strong> · <code>nb3-scene</code><br>
      Floors and walls that tile with no seams, and parallax backgrounds.
    </td>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-particle.md"><img src="docs/img/nb3-particle.gif" width="100%" alt="Eight animated effects: fire, portal, lightning, healing, ice, energy, black hole and explosion"></a><br>
      <strong><a href="docs/skills/nb3-particle.md">Effects</a></strong> · <code>nb3-particle</code><br>
      15 ready-made effects, in any color, or a new one. No Gemini needed.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-light.md"><img src="docs/img/nb3-light.gif" width="100%" alt="The same character with a light circling around her: without the map she brightens evenly, with the map only the side facing the light is lit"></a><br>
      <strong><a href="docs/skills/nb3-light.md">Light and volume</a></strong> · <code>nb3-light</code><br>
      The torch in your game lights only the side of the sprite facing it. No Gemini needed.
    </td>
    <td width="50%" valign="top">
      <a href="docs/skills/nb3-bible.md"><img src="docs/img/nb3-bible.png" width="100%" alt="Summary of an art direction: format, tile, light, outline and one color each for collecting, healing, danger and mining"></a><br>
      <strong><a href="docs/skills/nb3-bible.md">Art direction</a></strong> · <code>nb3-bible</code><br>
      Settles the look of the game and lists the art that is missing. Optional.
    </td>
  </tr>
</table>

### Which skill to use

You don't need to memorize the names: describe what you want, and Claude picks the skill. The table shows how much work each request takes, because every Gemini image is one you generate on the website. The count assumes you don't redo any.

| I want... | Skill | Gemini images |
| :- | :- | :- |
| a character that walks | `nb3-humanoid` | 1 pose sheet, plus 3 to 6 to walk in 4 directions |
| that character fighting, fishing, sitting | `nb3-complement` | 1 or 2 per direction; up to 4 at 128 px with a long weapon |
| an animal, a monster or a ghost | `nb3-non-humanoid` | 1 pose sheet, plus 3 per animation, or 1 in a side-view game |
| a chest, a potion, inventory icons | `nb3-object` | 1 for up to 12 items, plus 1 per animation |
| a floor, a wall or a level background | `nb3-scene` | 1 per surface, plus 1 for its variations; 5 for a 4-layer background |
| fire, magic, an explosion, a portal | `nb3-particle` | none |
| the game's light to give a sprite volume | `nb3-light` | none |
| to settle the look of the game before starting | `nb3-bible` | none |

The skills that draw all read the same style file from your game, `pixel_estilo.json`. That is why characters, objects, scenery and effects come out with the same pixel size, the same outline and the same colors. [How the style works](docs/estilo.md).

## How it works

<table>
  <tr>
    <td width="50%"><img src="docs/img/passo-1.png" width="100%" alt="Four grey mannequins in walking poses on a magenta background"></td>
    <td width="50%"><strong>1. Claude prepares</strong><br>It makes the mannequins that show each pose and lets you approve the movement in a GIF. Then it gives you the finished prompt and the images that go with it.</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/passo-2.png" width="100%" alt="The character drawn by Gemini in the same four poses, on a magenta background"></td>
    <td width="50%"><strong>2. You generate in Gemini</strong><br>In a new conversation on the website, attach the images, paste the prompt and send the result back to Claude.</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/passo-3.gif" width="100%" alt="The character walking, already cut out from the background"></td>
    <td width="50%"><strong>3. Claude assembles</strong><br>It checks the image, removes the background, fixes the pixels and colors, and hands you the sheet and the GIF. If something came out wrong, it tells you what and asks if you want to fix it or keep it.</td>
  </tr>
</table>

Step 2 repeats until the animation is complete. Before animating, you always approve the character standing still, so you don't waste generations.

## Install

**Before you start**, you need:

- a **Claude** account with code execution turned on (on claude.ai, under **Settings > Capabilities**), or **Claude Code** with Python 3, `pillow` and `numpy` on your computer;
- a **[Gemini](https://gemini.google.com)** account, for the skills that use images from the website.

### On claude.ai

This installs all 8 at once and keeps them updated.

1. Open the **[Plugins](https://claude.ai/customize/plugins)** page.
2. Choose **Add > Add marketplace**.
3. Type `k4lmtl/nb3-pixel`. If Claude asks, connect your GitHub account.
4. Pick **nb3 pixel** from the list and add it.

<details>
<summary><strong>Without connecting GitHub to Claude</strong></summary>
<br>

1. On this page, open the green **Code** button and choose **Download ZIP**.
2. On the [Plugins](https://claude.ai/customize/plugins) page, choose **Add > Upload plugin** and upload that file without unzipping it.

To update, repeat with a new ZIP.

</details>

### In Claude Code

Inside Claude Code, one command at a time:

```text
/plugin marketplace add k4lmtl/nb3-pixel
```

```text
/plugin install nb3-pixel@nb3-pixel
```

Want just one skill, or need to update, remove or fix something? See [Installation in detail](docs/instalar.md).

## First use

Start with an effect. It doesn't use Gemini, so it shows right away whether the installation worked:

```text
Make a pixel art portal,
in blue and purple, for my game.
```

You get a GIF and the sprite sheet. Then make your first character:

```text
I want a 64 px pixel art character,
seen from above, walking in 4 directions.
He is a mailman with a red cap and a leather bag.
The game is calm and colorful.
```

Claude confirms the colors and the face and gives you the first prompt. From there, just follow the conversation. More requests to copy:

```text
Make this mailman wave and then sleep.
```

```text
I need 24 px inventory icons:
letter, key, coin, apple and lantern.
```

```text
Create a forest background, with 4 parallax
layers, for a platformer.
```

> [!TIP]
> Generate each new image in a **new Gemini conversation**. In the same conversation, it tends to return the previous image. Only a correction goes back to the conversation that made the image, and Claude tells you when.

## What has been tested

The set is new. This table shows what has actually been through the Gemini website. Anything under "not yet" may work, but look at the first image more carefully.

| Skill | Tested | Not yet |
| :- | :- | :- |
| `nb3-humanoid` | 4-pose sheet, diagonal walk and diagonal run, at 32, 48, 64 and 128 px | the other directions and standing idle; the walk with the dressed mannequins |
| `nb3-complement` | a sword swing and a toast at 64 px, and waving at 128 px, all on the diagonal | the other actions and directions, and 32 and 48 px (all 31 mannequins are ready) |
| `nb3-non-humanoid` | 4-pose sheets of the 11 example creatures; a 64 px dog running sideways; with an earlier version, the fox, hawk, spider and slime moving sideways | the other animations and directions, and frames bigger than 64 px |
| `nb3-object` | object and icon sheets, and the chest opening in 8 frames, at 32, 48, 64 and 128; the lit torch at 128; the spinning coin | the other three animation models: door, sparkle and lever |
| `nb3-scene` | floor and wall with variations; a cave with 4 parallax layers | screens of other sizes |
| `nb3-particle` | the 15 effects, which come out identical to the examples | new effects vary: look at the frames before using them |
| `nb3-light` | Godot 4.6.3, in 2D and 3D, with the Compatibility renderer | the Forward+ and Mobile renderers; other engines |
| `nb3-bible` | a made-up test game, with and without it | Gemini images made from it |

**What the set doesn't do:** humanoid characters seen from the side, for platformers (creatures, objects and backgrounds do have that view); isometric scenery; and sound.

## Common questions

<details>
<summary><strong>Do I have to pay anything for the images?</strong></summary>
<br>

There is no paid API: you generate on the Gemini website, with your own account. The free plan has a daily image limit, which Google changes from time to time. The images column in [Which skill to use](#which-skill-to-use) helps you plan.

</details>

<details>
<summary><strong>Does it work with my game engine?</strong></summary>
<br>

Yes. Everything comes as PNG with a transparent background, with a JSON that gives the size and timing of each frame. Godot 4 also gets ready-made scenes for the parallax and the lighting.

</details>

<details>
<summary><strong>Can I start from my own drawing or a sprite I already have?</strong></summary>
<br>

Yes. `nb3-humanoid` starts from a sprite in your game, a drawing or photo, or just a description. `nb3-light` accepts any PNG with a transparent background, and `nb3-particle` animates the image of an effect you already have.

</details>

<details>
<summary><strong>Gemini returned the same image, or drew it wrong. Now what?</strong></summary>
<br>

Send the image to Claude anyway. It checks the image, tells you what is wrong and what fixing it costs, and asks if you want to fix it or keep it as it is. If you want it fixed, you get a short request to paste in the same conversation. If Gemini returned the same image, you try again in a new one. Redoing a few is normal.

</details>

<details>
<summary><strong>Can I use just the animated mannequin?</strong></summary>
<br>

Yes. Ask for "just the mannequin" of an action, and `nb3-complement` gives you the sheet and the GIF of the grey figure, without going through Gemini.

</details>

<details>
<summary><strong>Where do my game's files go?</strong></summary>
<br>

Into clearly named folders inside your project: `pixel_chars/`, `pixel_acoes/`, `pixel_criaturas/`, `pixel_objetos/`, `pixel_cenario/`, `pixel_efeitos/` and `pixel_luz/`. In a Godot project, Claude puts a `.gdignore` in them, and you bring only the finished sheets into the game.

</details>

## Going further

- [A short page for each skill](docs/skills/README.md), with what to ask for and what you get
- [The project style and the order of use](docs/estilo.md)
- [Installation in detail](docs/instalar.md)
- [Working on the repository or creating a new skill](docs/desenvolver.md)

## Credits and license

nb3-pixel would not exist without these projects:

- **[nb3-pixel-character-craft](https://github.com/cayden970207/nb3-pixel-character-craft)**, by cayden970207: the reference puppets (CC0), and the extraction tools and puppet generator that were adapted here (MIT).
- **[Sprite Fusion Pixel Snapper](https://github.com/Hugo-Dz/spritefusion-pixel-snapper)**, by Hugo Duprez: the pixel grid cleanup (MIT).
- **[nb3-pixel-scene-craft](https://github.com/cayden970207/nb3-pixel-scene-craft)**, by cayden970207: method ideas for the scenery, with no code or images copied.

The rest of nb3-pixel is under the [MIT license](LICENSE): you can use it, change it and sell what you make with it, as long as copies of the skills keep the copyright notice. Each skill has its own `LICENSE`, which says where each part came from, and the summary is in [CREDITS.md](CREDITS.md). The characters, objects and scenery in the images on this page are original, made with the skills themselves.
