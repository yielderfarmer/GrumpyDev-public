# Paco pets

The [Claude Code mod and status line](../README.md#animated-pet) draw Paco with text frames. They run from this repository and use the user's local Claude Code session or terminal.

The [cover illustration](../assets/grumpydev-cover.jpeg) depicts Paco. A native visual pet uses its host's manifest and sprite atlas and is installed separately from the Claude Code mod and personality.

## Visual Paco

![Idle and jump animation from the shipped sprite sheet](paco-preview.gif)

The [pet package](paco-grumpydev/) contains the [manifest](paco-grumpydev/pet.json) and [WebP sprite sheet](paco-grumpydev/spritesheet.webp). The v1 atlas has 57 frames across nine states. The preview uses its idle and jump frames.

[Download the native pet ZIP](https://github.com/yielderfarmer/GrumpyDev-public/releases/latest/download/Paco-GrumpyDev-native-pet.zip) · [All releases](https://github.com/yielderfarmer/GrumpyDev-public/releases)

Download `Paco-GrumpyDev-native-pet.zip` under **Assets** on a release with a visual pet. The first published copy, `v0.3.1-beta.2`, includes the original lossless atlas. The repository ships a smaller WebP with 32 levels per colour channel, lossless encoding, and the same 1536×1872 grid and pixel-identical alpha channel.

### Regenerate the preview

Run from the repository root with the development dependencies installed:

```sh
python -m pip install -r requirements-dev.txt
python pet/visual.py
python pet/visual.py --check
```

The generator takes the idle and jump cells from the bundled WebP. CI checks the GIF against a fresh render.

### Animation state

The Claude Code band keeps mood and frame in separate reactive values. A mood transition can write both. Claude Code coalesces redraws when updates arrive faster than the redraw limit. The current documented state API writes one value at a time. See [Claude Code's redraw and state guidance](https://code.claude.com/docs/en/plugins/mods/interface#how-often-a-site-can-redraw).
