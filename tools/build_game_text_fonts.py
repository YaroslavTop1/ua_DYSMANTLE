"""Generate the Nexus fonts and language metadata for the Ukrainian text pack."""

import argparse
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from translate_game_text import UTF8_XML_DECLARATION


def language_icon(font_file, destination):
    # Nexus tints the whole bitmap with the language button's text color.
    # Match the stock icons with a white label and transparent background.
    label = "Українська"
    canvas = Image.new("RGBA", (147, 62), (255, 255, 255, 0))
    draw = ImageDraw.Draw(canvas)
    for size in range(27, 16, -1):
        font = ImageFont.truetype(str(font_file), size)
        left, top, right, bottom = draw.textbbox((0, 0), label, font=font)
        if right - left <= 137:
            break
    draw.text(((canvas.width - right - left) / 2, (canvas.height - bottom - top) / 2),
              label, font=font, fill=(255, 255, 255, 255))
    canvas.save(destination, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="DYSMANTLE modding_kit directory")
    parser.add_argument("--fonts", type=Path, required=True, help="Noto TTF files and their license")
    parser.add_argument("--language", type=Path, required=True, help="Folder containing language.xml")
    args = parser.parse_args()
    language = args.language.resolve()
    output_fonts = language / "fonts"
    output_fonts.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=language.parent) as temp:
        work = Path(temp)
        input_fonts = work / "data-localizations-src/localizations/uk/fonts"
        strings = work / "data-localizations/localizations/uk"
        input_fonts.mkdir(parents=True)
        strings.mkdir(parents=True)
        shutil.copyfile(language / "language.xml", strings / "language.xml")
        for name in ("NotoSans-Bold.ttf", "NotoSansSymbols-Regular.ttf"):
            shutil.copyfile(args.fonts / name, input_fonts / name)
        examples = args.kit / "localization_kit/data-localizations-src/localizations/mylang/fonts"
        for size in ("small", "medium"):
            config = (examples / f"{size}.mft.xml").read_text(encoding="latin-1")
            config = (config.replace("droid_sans_fallback_full.ttf", "NotoSans-Bold.ttf")
                      .replace("toxigenesis_bd.ttf", "NotoSansSymbols-Regular.ttf")
                      .replace("localizations/mylang", "localizations/uk"))
            config, count = re.subn(r'(id="SPACING"\s+value=")3(")', r'\g<1>4\2', config)
            if count != 1:
                raise ValueError(f"Unexpected Nexus {size} font spacing configuration")
            (input_fonts / f"{size}.mft.xml").write_text(config, encoding="latin-1")
            target = work / f"{size}.mft"
            command = [str(args.kit.resolve() / "tools/nx-rescaler.exe"), "--no-popups",
                       "--source", str(input_fonts / f"{size}.mft"), "--target", str(target), "--scale", "1.0"]
            result = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=60)
            diagnostics = result.stdout + result.stderr
            if result.returncode or re.search(r"\[ERROR\]|is missing!", diagnostics, flags=re.I):
                raise RuntimeError(diagnostics.strip())
            if not target.read_bytes().startswith(b"MEG_Font_v8\x00UTF-8\x00"):
                raise RuntimeError(f"Unexpected Nexus font header: {target.name}")
            shutil.copyfile(target, output_fonts / target.name)
            print(f"{target.name}: {target.stat().st_size} bytes, no missing glyph reports")
    template = args.kit / "localization_kit/data-localizations/localizations/mylang/info.xml"
    info = ET.parse(template)
    for node in info.iter("node"):
        if node.get("id") in ("name", "name_localized"):
            node.set("value", "Ukrainian" if node.get("id") == "name" else "Українська")
        if node.get("id") == "author":
            node.set("value", "Українська локалізація DYSMANTLE")
    (language / "info.xml").write_bytes(UTF8_XML_DECLARATION + ET.tostring(info.getroot(), encoding="UTF-8"))
    language_icon(args.fonts / "NotoSans-Bold.ttf", language / "icon.png")
    shutil.copyfile(args.fonts / "OFL-NotoSans.txt", language / "OFL-NotoSans.txt")


if __name__ == "__main__":
    main()
