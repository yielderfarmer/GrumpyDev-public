"""Build Paco's two portable release packages and their SHA-256 checksums."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from pet.visual import PET, atlas_path, decode_atlas

SKILL = Path(__file__).resolve().parent / "skills" / "paco"


def build(output):
    sheet = atlas_path(PET)
    pet_data = sheet.read_bytes()
    decode_atlas(pet_data).close()
    packages = (
        ("Paco-GrumpyDev-native-pet.zip", PET, [PET / "pet.json", sheet]),
        ("paco-skill.zip", SKILL, sorted(p for p in SKILL.rglob("*") if p.is_file())),
    )
    output.mkdir(parents=True, exist_ok=True)
    checksums = []
    for name, folder, files in packages:
        target = output / name
        with ZipFile(target, "w") as archive:
            for file in files:
                entry = ZipInfo(file.relative_to(folder.parent).as_posix())
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                data = pet_data if file == sheet else file.read_bytes()
                archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        checksums.append(f"{sha256(target.read_bytes()).hexdigest()}  {name}\n")
    (output / "SHA256SUMS.txt").write_text("".join(checksums), encoding="ascii", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="directory for the ZIP files and SHA256SUMS.txt")
    build(parser.parse_args().output)
