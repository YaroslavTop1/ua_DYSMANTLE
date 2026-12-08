"""Build the standalone Windows voice controller and copy its license notices."""

import argparse
from importlib.metadata import distribution
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def license_file(package):
    dist = distribution(package)
    notice, = (item for item in dist.files if item.name in ("COPYING", "COPYING.txt"))
    return dist.locate_file(notice)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as temporary:
        work = Path(temporary)
        name = "DYSMANTLE-UA-VoiceController"
        subprocess.run([
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--noconsole",
            "--noupx", "--name", name, "--distpath", str(work), "--workpath", str(work / "build"),
            "--specpath", str(work), "--icon", str(ROOT / "installer/assets/installer.ico"),
            "--add-data", f"{ROOT / 'voice_controls/engine.js'}:.",
            "--add-data", f"{ROOT / 'voice_corpus/catalog.tsv'}:voice_corpus",
            str(ROOT / "voice_controls/run.py"),
        ], check=True, cwd=work)
        shutil.copyfile(work / f"{name}.exe", out / f"{name}.exe")
    notices = out / "notices"
    notices.mkdir(exist_ok=True)
    sources = {
        "Frida-COPYING.txt": license_file("frida"),
        "PyInstaller-COPYING.txt": license_file("pyinstaller"),
        "Python-LICENSE.txt": Path(sys.base_prefix) / "LICENSE.txt",
    }
    for name, source in sources.items():
        shutil.copyfile(source, notices / name)


if __name__ == "__main__":
    main()
