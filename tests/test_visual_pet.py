import hashlib
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PET = ROOT / "pet" / "paco-grumpydev"


class VisualPetTests(unittest.TestCase):
    def test_shipped_atlas_and_preview(self):
        from pet.visual import load_atlas, preview_bytes, PREVIEW

        with load_atlas(PET) as atlas:
            self.assertEqual(atlas.size, (1536, 1872))
            self.assertEqual(atlas.mode, "RGBA")
        rendered = preview_bytes(PET)
        with Image.open(BytesIO(rendered)) as preview, Image.open(PREVIEW) as saved:
            self.assertEqual(preview.n_frames, 12)
            self.assertEqual(preview.info["comment"], saved.info["comment"])

    def test_invalid_packages(self):
        from pet.visual import load_atlas

        manifest = json.loads((PET / "pet.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            config = folder / "pet.json"
            sheet = folder / "spritesheet.webp"
            for patch, error in (
                ({"displayName": ""}, "displayName"),
                ({"spritesheetPath": "../spritesheet.webp"}, "inside"),
                ({}, "missing"),
            ):
                with self.subTest(patch=patch):
                    config.write_text(json.dumps({**manifest, **patch}), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, error):
                        load_atlas(folder)
            sheet.write_bytes(b"not an image")
            with self.assertRaisesRegex(ValueError, "WebP"):
                load_atlas(folder)
            Image.new("RGBA", (16, 16)).save(sheet, "WEBP")
            with self.assertRaisesRegex(ValueError, "1536"):
                load_atlas(folder)

    def test_atlas_rejects_color_hidden_in_transparent_pixels(self):
        from pet.visual import atlas_path, load_atlas

        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder / "pet.json").write_bytes((PET / "pet.json").read_bytes())
            with Image.open(atlas_path(PET)) as atlas:
                atlas.putpixel((1535, 207), (1, 0, 0, 0))
                atlas.save(folder / "spritesheet.webp", "WEBP", lossless=True, exact=True)
            with self.assertRaisesRegex(ValueError, "transparent pixels"):
                load_atlas(folder)

    def test_release_packages_are_repeatable_and_match_checksums(self):
        from package_release import build

        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            first, second = Path(a), Path(b)
            build(first)
            build(second)
            for record in (first / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
                expected, name = record.split("  ")
                data = (first / name).read_bytes()
                self.assertEqual(expected, hashlib.sha256(data).hexdigest())
                self.assertEqual(data, (second / name).read_bytes())
            with ZipFile(first / "Paco-GrumpyDev-native-pet.zip") as archive:
                self.assertEqual(set(archive.namelist()), {
                    "paco-grumpydev/pet.json", "paco-grumpydev/spritesheet.webp",
                })
                self.assertEqual(archive.read("paco-grumpydev/spritesheet.webp"),
                                 (PET / "spritesheet.webp").read_bytes())
            with ZipFile(first / "paco-skill.zip") as archive:
                self.assertIn("paco/SKILL.md", archive.namelist())
                self.assertIsNone(archive.testzip())
