"""Package reviewed voice assets into the standalone Windows installer."""

import argparse
import csv
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from catalog_voices import ogg_metadata


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ".ua-dysmantle.sha256"


def manifest(files):
    return "".join(f"{hashlib.sha256(data).hexdigest()}\t{name}\n"
                   for name, data in sorted(files.items())).encode("utf-8")


def write_archive(path, files):
    with zipfile.ZipFile(path, mode="w") as bundle:
        for name, data in sorted(files.items()):
            bundle.writestr(name, data)


def mod_info(title, version, description):
    root = ET.Element("root")
    info = ET.SubElement(root, "array", {"id": "INFO"})
    items = {
        "required_program_id": "DYSMANTLE", "required_mod_api_version": "1",
        "mod_version": version, "title": title, "author": "DYSMANTLE UA",
        "description": description, "tags": "STANDALONE,LOCALIZATION", "load_priority": "0",
    }
    for key, value in items.items():
        ET.SubElement(info, "node", {"id": key, "value": value})
    ET.indent(root, space="  ")
    # The Mods list renders this metadata before the mod's language and fonts load.
    body = ET.tostring(root, encoding="unicode").encode("ascii")
    return b'<?xml version="1.0" encoding="iso-8859-1"?>\n' + body + b"\n"


def localization_files(directory):
    from translate_game_text import SOURCE, markup

    required = ("language.xml", "info.xml", "icon.png", "fonts/small.mft", "fonts/medium.mft")
    files = {f"localizations/uk/{name}": (directory / name).read_bytes() for name in required}
    array = ".//array[@id='STRINGS']/node"
    original = ET.parse(SOURCE).findall(array)
    localized = ET.fromstring(files["localizations/uk/language.xml"]).findall(array)
    if not original or [row.get("id") for row in original] != [row.get("id") for row in localized]:
        raise ValueError("The Ukrainian XML must retain the English string IDs, duplicates, and order")
    for left, right in zip(original, localized):
        english, ukrainian = left.get("to", ""), right.get("to", "")
        allowed_whitespace = left.get("id") == "THOUSANDS_SEPARATOR" and ukrainian.isspace()
        if (english.strip() and not ukrainian.strip() and not allowed_whitespace) or markup(english) != markup(ukrainian):
            raise ValueError(f"Missing text or changed control tokens: {left.get('id')!r}")
    info = ET.fromstring(files["localizations/uk/info.xml"])
    if not any(n.get("id") == "name_localized" and n.get("value") == "Українська" for n in info.iter("node")):
        raise ValueError("The language must identify itself as Українська")
    if not files["localizations/uk/icon.png"].startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("The language icon is not a PNG")
    for size in ("small", "medium"):
        if not files[f"localizations/uk/fonts/{size}.mft"].startswith(b"MEG_Font_v8\x00UTF-8\x00"):
            raise ValueError(f"Invalid Nexus {size} font")
    files["notices/OFL-NotoSans.txt"] = (directory / "OFL-NotoSans.txt").read_bytes()
    return files, len(localized)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--partial", action="store_true", help="Package only completed audio and label it as partial")
    parser.add_argument("--language", type=Path, help="Validated Ukrainian language folder")
    parser.add_argument("--text-draft", action="store_true", help="Flag text that has not passed complete editorial review")
    parser.add_argument("--voice-options-game", type=Path, help="Build the optional in-game voice controller against this DYSMANTLE installation")
    parser.add_argument("--voice-controller", type=Path, help="Directory containing the standalone voice controller and notices")
    args = parser.parse_args()
    if args.text_draft and not args.language:
        parser.error("--text-draft requires --language")
    if args.voice_controller and not args.voice_options_game:
        parser.error("--voice-controller requires --voice-options-game")
    version = re.fullmatch(r"([0-9]+(?:\.[0-9]+){1,3})(?:[-+][0-9A-Za-z.+-]+)?", args.version)
    if not version:
        parser.error("--version must start with two to four numeric components")
    version_parts = [int(part) for part in version[1].split(".")]
    if any(part >= 65535 for part in version_parts):
        parser.error("Windows version components must be less than 65535")
    windows_version = ".".join(map(str, (version_parts + [0] * 4)[:4]))
    with (ROOT / "voice_corpus/catalog.tsv").open(encoding="utf-8-sig", newline="") as stream:
        expected = {row["asset"]: row for row in csv.DictReader(stream, dialect="excel-tab")
                    if row["audio_class"] == "speech"}
    files = {path.relative_to(args.audio).as_posix(): path for path in args.audio.rglob("*.ogg")}
    if not files or files.keys() - expected.keys():
        parser.error("Audio folder is empty or contains unknown asset paths")
    if not args.partial and files.keys() != expected.keys():
        parser.error(f"Release is incomplete: {len(expected.keys() - files.keys())} required clips are missing")

    suffix = " (Partial)" if args.partial else ""
    description = f"Ukrainian voice clips: {len(files)}/{len(expected)}. Voices synthesized with ElevenLabs."
    package_files = {
        "mod-info.xml": mod_info("DYSMANTLE UA - Ukrainian Voice" + suffix, args.version, description),
        "preview.jpg": (ROOT / "installer/assets/preview.jpg").read_bytes(),
        "CREDITS.txt": ("Українські голосові записи синтезовано за допомогою ElevenLabs.\n"
                        "Сайт: https://elevenlabs.io/\n").encode("utf-8"),
    }
    for asset, path in files.items():
        data = path.read_bytes()
        channels, rate, frames = ogg_metadata(data)
        # FFmpeg's timestamp conversion can round the final Vorbis granule by one frame.
        if (channels, rate) != (1, 44100) or abs(frames - int(expected[asset]["sample_frames"])) > 1:
            parser.error(f"Unexpected audio format or timing for {asset}")
        source = ROOT / "voice_corpus/audio" / asset
        if data == source.read_bytes():
            parser.error(f"Original game audio cannot be packaged: {asset}")
        package_files[asset] = data
    if args.voice_options_game:
        from build_voice_options import build_voice_options
        package_files.update(build_voice_options(args.voice_options_game))
    if args.voice_controller:
        helper = "DYSMANTLE-UA-VoiceController.exe"
        controller = (args.voice_controller / helper).read_bytes()
        if not controller.startswith(b"MZ"):
            parser.error("The voice controller is not a Windows executable")
        package_files[f"voice-controller/{helper}"] = controller
        for notice in ("Frida-COPYING.txt", "PyInstaller-COPYING.txt", "Python-LICENSE.txt"):
            package_files[f"notices/{notice}"] = (args.voice_controller / "notices" / notice).read_bytes()
        package_files["CREDITS.txt"] += (
            "Контролер гучності використовує Frida, CPython і PyInstaller. Ліцензії в папці notices.\n"
            "Вихідні коди: https://github.com/frida/frida · https://github.com/python/cpython · "
            "https://github.com/pyinstaller/pyinstaller\n"
        ).encode("utf-8")
    voice_metadata = {}
    if args.language:
        voice_metadata = {name: package_files[name] for name in ("mod-info.xml", "CREDITS.txt")}
        voice_metadata[MANIFEST] = manifest(package_files)
        text_files, text_count = localization_files(args.language)
        status = "Draft Ukrainian text" if args.text_draft else "Ukrainian text"
        package_files.update(text_files)
        package_files["mod-info.xml"] = mod_info("DYSMANTLE UA - Ukrainian Localization" + suffix,
                                                 args.version, f"{description} {status}: {text_count} strings.")
        package_files["CREDITS.txt"] += (
            "Шрифти Noto — The Noto Project Authors, SIL OFL 1.1.\n"
            "Чернетка перекладу: HPLT project, CC BY 4.0, https://hplt-project.org/\n"
            "Перетворення ваг у CTranslate2: Mova project, mults/hplt-translate-en-uk-ct2-int8.\n"
        ).encode("utf-8")
    package_files[MANIFEST] = manifest(package_files)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    csc = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    banner = ROOT / "installer/assets/banner.png"
    icon = ROOT / "installer/assets/installer.ico"
    app_manifest = ROOT / "installer/application.manifest"
    with tempfile.TemporaryDirectory(dir=args.out.parent) as folder:
        work = Path(folder).resolve()
        payload = work / "mod.zip"
        write_archive(payload, package_files)
        resources = [f"/resource:{payload},DYSMANTLE.Ukrainian.Payload",
                     f"/resource:{banner},DYSMANTLE.Ukrainian.Banner",
                     f"/resource:{icon},DYSMANTLE.Ukrainian.Icon"]
        if voice_metadata:
            voice_payload = work / "voice-metadata.zip"
            write_archive(voice_payload, voice_metadata)
            resources.append(f"/resource:{voice_payload},DYSMANTLE.Ukrainian.VoiceMetadata")
        assembly_info = work / "AssemblyInfo.cs"
        description = ("Інсталятор української озвучки та текстової локалізації DYSMANTLE" if args.language
                       else "Інсталятор української озвучки DYSMANTLE")
        assembly_info.write_text(
            "using System.Reflection;\n"
            '[assembly: AssemblyProduct("DYSMANTLE UA")]\n'
            f'[assembly: AssemblyTitle("{description}")]\n'
            '[assembly: AssemblyDescription("Українська локалізація базової гри та трьох доповнень.")]\n'
            f'[assembly: AssemblyVersion("{windows_version}")]\n'
            f'[assembly: AssemblyFileVersion("{windows_version}")]\n'
            f'[assembly: AssemblyInformationalVersion("{args.version}")]\n', encoding="utf-8",
        )
        executable = work / args.out.name
        subprocess.run(
            [str(csc), "/nologo", "/target:winexe", "/codepage:65001", "/utf8output",
             f"/out:{executable}", *resources, f"/win32manifest:{app_manifest}", f"/win32icon:{icon}",
             "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", "/r:System.Xml.Linq.dll",
             "/r:System.IO.Compression.dll", str(assembly_info), str(ROOT / "installer/ModInstaller.cs")],
            check=True,
        )
        os.replace(executable, args.out)
        payload_output = args.out.with_suffix(".mod.zip")
        os.replace(payload, payload_output)
    print(f"Packaged {len(files)}/{len(expected)} audio assets in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
