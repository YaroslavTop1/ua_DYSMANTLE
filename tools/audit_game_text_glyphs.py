"""Verify text coverage and make a contact sheet from the installed-format glyph masks."""

import argparse
import json
import struct
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw

from translate_game_text import TOKEN


MAGIC = b"MEG_Font_v8\x00UTF-8\x00"
HEADER = struct.Struct("<IIIfffI")
GLYPH = struct.Struct("<IfhhBHH")
ALPHABET = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ"


def read_font(path):
    data = path.read_bytes()
    if not data.startswith(MAGIC):
        raise ValueError(f"{path}: unexpected Nexus MFT header")
    *_, pairs = HEADER.unpack_from(data, len(MAGIC))
    cursor = len(MAGIC) + HEADER.size + pairs * pairs
    count, = struct.unpack_from("<I", data, cursor)
    cursor += 4
    glyphs = {}
    for _ in range(count):
        codepoint, _, _, _, _, width, height = GLYPH.unpack_from(data, cursor)
        cursor += GLYPH.size
        end = cursor + width * height * 4
        char = chr(codepoint)
        if char in glyphs or end > len(data):
            raise ValueError(f"{path}: invalid glyph record U+{codepoint:04X}")
        glyphs[char] = Image.frombytes("L", (width, height), data[cursor + 3:end:4]) if width and height else None
        cursor = end
    if cursor != len(data):
        raise ValueError(f"{path}: unexpected data after last glyph")
    return glyphs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    nodes = ET.parse(args.language / "language.xml").findall(".//array[@id='STRINGS']/node")
    if not nodes:
        raise ValueError("No localization strings")
    values = {n.get("id"): n.get("to", "") for n in nodes}
    if values["THOUSANDS_SEPARATOR"] != " ":
        raise ValueError("The Nexus number formatter requires an ASCII space in this language pack")
    visible = "".join(TOKEN.sub("", n.get("to", "")) for n in nodes)
    invalid = {char for char in visible if char == "\ufffd" or unicodedata.category(char) in {"Cf", "Cs"}
               or (unicodedata.category(char) == "Cc" and char not in "\r\n\t")}
    if invalid:
        raise ValueError(f"Unexpected control or replacement characters: {invalid!r}")

    required = sorted(set(ALPHABET + ALPHABET.lower()) | {char for char in visible if not char.isspace()})
    result = {"rows": len(nodes), "required_printable_glyphs": len(required), "fonts": {}}
    for size in ("small", "medium"):
        glyphs = read_font(args.language / "fonts" / f"{size}.mft")
        for char in [" ", *required]:
            if char not in glyphs:
                raise ValueError(f"{size}: missing {char!r} (U+{ord(char):04X})")
            mask = glyphs[char]
            if not char.isspace() and (mask is None or mask.getextrema()[0] == mask.getextrema()[1]
                                       or mask.getextrema()[1] < 128):
                raise ValueError(f"{size}: unreadable glyph mask U+{ord(char):04X}")
        result["fonts"][size] = {"glyph_records": len(glyphs), "missing_or_empty": 0}
        columns, cell = 12, 72
        sheet = Image.new("RGB", (columns * cell, ((len(required) + columns - 1) // columns) * cell), "#21252a")
        draw = ImageDraw.Draw(sheet)
        for i, char in enumerate(required):
            x, y = (i % columns) * cell, (i // columns) * cell
            mask = glyphs[char].point(lambda value: max(0, min(255, (value - 105) * 8)))
            sheet.paste("white", (x + (cell - mask.width) // 2, y + 4), mask)
            draw.text((x + 8, y + 52), f"U+{ord(char):04X}", fill="#bdc6d0")
        sheet.save(args.out / f"glyphs-{size}.png")

    icon = Image.open(args.language / "icon.png").convert("RGBA")
    alpha = icon.getchannel("A")
    if icon.size != (147, 62) or alpha.getextrema() != (0, 255) or alpha.getbbox() in (None, (0, 0, *icon.size)):
        raise ValueError("Language icon must be a label on transparent background")
    result["language_icon"] = {"size": icon.size, "alpha_bounds": alpha.getbbox()}
    report = json.dumps(result, indent=2)
    (args.out / "glyph-audit.json").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
