"""Validate Paco's native v1 atlas and regenerate its README animation."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image, ImageChops, UnidentifiedImageError

PET = Path(__file__).resolve().with_name("paco-grumpydev")
PREVIEW = PET.with_name("paco-preview.gif")
CELL = (192, 208)
COLUMNS = 8
FRAMES = (6, 8, 8, 4, 5, 8, 6, 6, 6)
ATLAS_SIZE = (CELL[0] * COLUMNS, CELL[1] * len(FRAMES))
PREVIEW_FRAMES = [(0, col) for col in range(FRAMES[0])] + [(4, col) for col in range(FRAMES[4])] + [(0, 0)]
PREVIEW_MS = [330, 150, 150, 150, 150, 210, 120, 120, 120, 120, 150, 300]


def atlas_path(folder):
    manifest = json.loads((folder / "pet.json").read_text(encoding="utf-8"))
    for name in ("id", "displayName", "description", "spritesheetPath"):
        value = manifest.get(name) if isinstance(manifest, dict) else None
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"pet.json requires a non-empty {name}")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", manifest["id"]):
        raise ValueError("pet.json id must use lowercase letters, digits and hyphens")

    filename = manifest["spritesheetPath"]
    if not re.fullmatch(r"[\w.-]+\.webp", filename):
        raise ValueError("spritesheetPath must name a WebP file inside the pet folder")
    sheet = folder / filename
    if sheet.resolve().parent != folder.resolve():
        raise ValueError("spritesheetPath resolves outside the pet folder")
    if not sheet.is_file():
        raise ValueError(f"missing sprite atlas: {filename}")
    return sheet


def cell(image, row, column):
    width, height = CELL
    x, y = column * width, row * height
    return image.crop((x, y, x + width, y + height))


def decode_atlas(data):
    try:
        with Image.open(BytesIO(data), formats=["WEBP"]) as image:
            if image.size != ATLAS_SIZE:
                raise ValueError(f"expected a 1536×1872 WebP atlas, got {image.width}×{image.height}")
            if image.mode != "RGBA" or getattr(image, "is_animated", False):
                raise ValueError("expected a single RGBA WebP atlas with alpha")
            atlas = image.copy()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("sprite atlas is not a decodable WebP") from error

    red, green, blue, alpha = atlas.split()
    hidden = alpha.point([255] + [0] * 255)
    rgb = ImageChops.lighter(red, ImageChops.lighter(green, blue))
    if ImageChops.multiply(hidden, rgb).getbbox():
        raise ValueError("fully transparent pixels must have zero RGB")
    for row, count in enumerate(FRAMES):
        for column in range(COLUMNS):
            visible = cell(alpha, row, column).getbbox() is not None
            if visible != (column < count):
                raise ValueError(f"unexpected alpha coverage at atlas row {row + 1}, column {column + 1}")
    return atlas


def load_atlas(folder=PET):
    return decode_atlas(atlas_path(folder).read_bytes())


def preview_bytes(folder=PET):
    data = atlas_path(folder).read_bytes()
    with decode_atlas(data) as atlas:
        frames = []
        for row, column in PREVIEW_FRAMES:
            canvas = Image.new("RGB", (256, 256), "#161922")
            frame = cell(atlas, row, column)
            canvas.paste(frame, ((256 - CELL[0]) // 2, (256 - CELL[1]) // 2), frame)
            frames.append(canvas)

    output = BytesIO()
    frames[0].save(output, "GIF", save_all=True, append_images=frames[1:],
                   duration=PREVIEW_MS, loop=0, disposal=2, optimize=False,
                   comment=f"atlas-sha256:{sha256(data).hexdigest()}".encode("ascii"))
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the committed GIF with a fresh render")
    args = parser.parse_args()
    preview = preview_bytes()
    if args.check:
        if not PREVIEW.is_file() or PREVIEW.read_bytes() != preview:
            parser.exit(1, "Paco GIF is stale. Run python pet/visual.py.\n")
        print("Paco GIF matches the sprite atlas.")
    else:
        PREVIEW.write_bytes(preview)
        print(f"Generated {PREVIEW}")


if __name__ == "__main__":
    main()
