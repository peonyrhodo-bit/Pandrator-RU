"""Package the built interface against the official Pandrator 0.13.0 wheel."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from update import digest, inventory

WHEEL_CHECKSUM = "e5794a13bd5736c5e1336a19ddc4d17cf287f97f7c7ef6b85cde89603fb22042"
STATIC = "pandrator/web/static/"


def build(wheel, static, output):
    if digest(wheel) != WHEEL_CHECKSUM:
        raise ValueError("The reference wheel must match the official PyPI release.")
    with ZipFile(wheel) as reference:
        original = {
            name.removeprefix(STATIC): hashlib.sha256(reference.read(name)).hexdigest()
            for name in reference.namelist()
            if name.startswith(STATIC) and not name.endswith("/")
        }
        api = hashlib.sha256(reference.read("pandrator/web/api.py")).hexdigest()
    localized = inventory(static)
    if "index.html" not in localized or localized == original:
        raise ValueError("Build the localized web interface before creating the update.")
    scripts = Path(__file__).parent
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=9) as package:
        package.writestr("manifest.json", json.dumps({
            "api": api, "original": original, "localized": localized,
        }, indent=2, sort_keys=True))
        for name in ("Install.cmd", "Restore.cmd", "Launch.ps1", "update.py", "README.txt"):
            if name.endswith(".cmd"):
                script = (scripts / name).read_text(encoding="ascii")
                package.writestr(name, script.replace("\n", "\r\n").encode("ascii"))
            else:
                package.write(scripts / name, name)
        for name in sorted(localized):
            package.write(static / name, "static/" + name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("wheel", type=Path)
    parser.add_argument("static", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.wheel, args.static, args.output)
