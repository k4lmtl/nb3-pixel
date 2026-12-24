# Installation in detail

[← Back to the start](../README.md)

The short way is on the [home page](../README.md#install). This page covers the other ways, and what to do when something goes wrong.

## What you need

| Where you use it | What it needs |
| :- | :- |
| claude.ai | code execution turned on, under **Settings > Capabilities** |
| Claude Code | Python 3 with `pillow` and `numpy` (`pip install pillow numpy`) |
| The skills that use Gemini | a [Gemini](https://gemini.google.com) account |

This page uses the English names of the claude.ai buttons. If yours is in another language, they appear translated. In some accounts, the **Plugins** page is inside **Customize**.

## One skill at a time, on claude.ai

This is for anyone who wants just one or two. Each skill goes in a ZIP with its folder inside.

**Without a terminal:** download the repository with **Code > Download ZIP**, unzip it and, inside `skills/`, compress the folder you want, for example `nb3-particle`. Compress the folder itself, not the files inside it.

**With a terminal,** in the repository folder:

```bash
python scripts/build_zips.py                # all 8, in dist/
python scripts/build_zips.py nb3-particle   # just one
```

Then upload the ZIP to claude.ai under **Plugins > Add > Upload plugin**. If your menu shows **Customize > Skills**, use **+ > Create skill > Upload a skill**.

> [!IMPORTANT]
> Use only one way. If you install the plugin and also upload the skills one by one, you end up with two of each. When you switch, delete the old ones first.

## From the terminal, in Claude Code

The same as the `/plugin` commands, without opening a session:

```bash
claude plugin marketplace add k4lmtl/nb3-pixel
claude plugin install nb3-pixel@nb3-pixel
```

## Checking that it worked

In Claude Code, type `/nb3-pixel` and see the 8 skills in the list. In either one, ask:

```text
Run the nb3-particle doctor.
```

The expected result is `DOCTOR OK`. Each `FALTA` ("missing") line says what to install.

## Updating

- **claude.ai, through the marketplace:** changes arrive through the plugin itself. To get them right away, use **Check for updates**.
- **claude.ai, by ZIP:** delete the old version and upload a new ZIP.
- **Claude Code,** in the terminal, and then open a new session:

```bash
claude plugin marketplace update nb3-pixel
claude plugin update nb3-pixel@nb3-pixel
```

## Removing

- **claude.ai:** open the plugin on the **Plugins** page and choose **Remove**.
- **Claude Code:** `claude plugin uninstall nb3-pixel@nb3-pixel`

Your game's art folders are not deleted.

## When something goes wrong

| What you see | What to do |
| :- | :- |
| Claude Code can't clone the repository | The repository is private. Run `gh auth login` and `gh auth setup-git`, with an account that has access to it, and try again. |
| claude.ai says it can't find the repository | Connect GitHub and give the Claude app access to `nb3-pixel`, or use **Download ZIP**. |
| claude.ai rejects a skill's ZIP | The ZIP must have the skill's folder inside, with the same name, and not the loose files. |
| `FALTA pillow` or `FALTA numpy` | In Claude Code: `pip install pillow numpy`. |
| Claude doesn't use the skill | Say its name in the request: "use nb3-humanoid". |
