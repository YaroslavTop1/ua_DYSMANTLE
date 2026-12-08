"""Export original DYSMANTLE voice assets and a production catalog."""

import argparse
import csv
import html
import re
import shutil
import struct
from collections import defaultdict
from pathlib import Path

from read_nexus_pak import read_index


VOICE_GROUPS = {
    "ark", "audio-logs-archaeological", "audio-logs-crown", "audio-logs-dlc3",
    "audio-logs-doomsday", "audio-logs-underworld", "intro", "loudspeaker",
    "myths", "outro", "pet-hub", "radio", "synth",
}
NON_SPEECH = {
    "sfx/radio/static-noise", "sfx/audio-logs-archaeological/silent_5s",
    "sfx/audio-logs-archaeological/silent_6s",
}
ATTRIBUTES = re.compile(r'([\w:.]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')')
TAGS = re.compile(r'<(/?)(array|node)\b((?:"[^"]*"|\'[^\']*\'|[^>"\'])*)>', re.S)
QUOTE = r'"((?:\\.|[^"\\])*)"'


def markup(content):
    content = re.sub(r"<!--.*?-->", "", content, flags=re.S)
    for closing, tag, body in TAGS.findall(content):
        yield closing, tag, {key: html.unescape(double or single) for key, double, single in ATTRIBUTES.findall(body)}


def ogg_metadata(data):
    offset = 0
    pcm_end = 0
    channels = rate = 0
    serial = None
    for page in range(len(data)):
        if offset == len(data):
            break
        if data[offset:offset + 5] != b"OggS\x00":
            raise ValueError(f"Invalid Ogg page {page}")
        flags, granule, current_serial, sequence = struct.unpack_from("<BQII", data, offset + 5)
        if sequence != page or (serial is not None and current_serial != serial):
            raise ValueError(f"Unexpected Ogg sequence {sequence}")
        serial = current_serial
        segments = data[offset + 26]
        payload = offset + 27 + segments
        if page == 0:
            if not flags & 2 or data[payload:payload + 7] != b"\x01vorbis":
                raise ValueError("Missing Vorbis identification packet")
            channels, rate = struct.unpack_from("<BI", data, payload + 11)
        offset = payload + sum(data[offset + 27:payload])
        if granule != 0xffffffffffffffff:
            pcm_end = max(pcm_end, granule)
    if offset != len(data) or not flags & 4 or not all((channels, rate, pcm_end)):
        raise ValueError("Invalid Vorbis metadata or missing end of stream")
    return channels, rate, pcm_end


def read_text(file):
    data = file.read_bytes()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("extracted", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = args.extracted
    audio = {p.relative_to(root).as_posix().removesuffix(".ogg"): p for p in (root / "sfx").rglob("*.ogg")}
    notes = defaultdict(list)

    def add(key, text, source, method):
        if key in audio and text:
            record = (text.strip(), source, method)
            if record not in notes[key]:
                notes[key].append(record)

    selectors = [
        ("radio-broadcasts", "radio"), ("ark", "ark"), ("pet-stage-praises", "pet-hub"),
        *((p.stem, p.stem) for p in sorted((root / "dysmantle").glob("audio-logs-*.xml"))),
    ]
    for name, group in selectors:
        source = f"dysmantle/{name}.xml"
        parents = []
        for closing, tag, attr in markup(read_text(root / source)):
            if tag == "array":
                if closing and parents:
                    parents.pop()
                elif not closing:
                    parents.append([attr.get("id", ""), 0])
            if tag == "node" and not closing and attr.get("text") and parents:
                parent = parents[-1]
                parent[1] += 1
                ident, index = parent
                explicit = attr.get("voiceover", "")
                inferred = f"sfx/{group}/{attr.get('id') or f'{ident}_{index}'}"
                if ident != "!PRESETS" and not attr.get("id") and inferred not in audio and index == 1:
                    inferred = f"sfx/{group}/{ident}"
                add(explicit or inferred, attr["text"], source, "xml-explicit" if explicit else "xml-sequence")

    scenes = {"intro", "outro", "myths"}
    for group in sorted(scenes):
        for p in sorted((root / "cutscenes" / group).glob("*.xml")):
            index = 0 if group == "intro" else 1
            for _, _, attr in markup(read_text(p)):
                if attr.get("action") != "VoiceoverSubtitleBegin":
                    continue
                key = attr.get("sound")
                if not key:
                    index = int(attr.get("sound_index", index))
                    key = f"sfx/{group}/{p.stem}_{index}"
                    index += 1
                add(key, attr.get("text"), p.relative_to(root).as_posix(), "cutscene")

    def scan_script(content, source):
        for match in re.finditer(r'"(sfx/(?:pet-hub|ark|loudspeaker|radio)/[\w-]+)"', content):
            key = match[1]
            before = content[max(0, match.start() - 650):match.start()]
            if re.search(r'key\.STRING\.voiceover=\s*$', before):
                texts = re.findall(r'key\.STRING:LOCALIZED\.text=' + QUOTE, before)
            elif key.startswith("sfx/pet-hub/") and "AddPhase(" in before:
                # The first string is the full caption and the second is its shorter variant.
                before = before.rsplit("AddPhase(", 1)[1]
                texts = re.findall(r'LOC_TEXT\(\s*' + QUOTE + r'\s*\)', before)[:1]
            else:
                before = before.rsplit(";", 1)[-1]
                texts = re.findall(r'LOC_TEXT\(\s*' + QUOTE + r'\s*\)', before)
            if texts:
                add(key, texts[-1].replace(r'\n', "\n").replace(r'\"', '"'), source, "script-context")

    for extension in ("*.nut", "*.xml"):
        for p in sorted(root.rglob(extension)):
            content = read_text(p)
            if "sfx/" in content:
                scan_script(html.unescape(content), p.relative_to(root).as_posix())

    with args.archive.open("rb") as stream:
        entries = list(read_index(stream))
        total_stages = 0
        for name, offset, size, _, _ in entries:
            if not name.endswith(".stage"):
                continue
            total_stages += 1
            stream.seek(offset)
            stage = stream.read(size)
            for match in re.finditer(rb'text\x00([^\x00]+)\x00\x0f\x01voiceover\x00(sfx/[\w/-]+)\x00', stage):
                value, ident = match.groups()
                add(ident.decode("ascii"), value.decode("utf-8", errors="replace"), name, "stage-key-value")
            if b"sfx/pet-hub/" in stage or b"sfx/ark/" in stage:
                scan_script(stage.decode("utf-8", errors="replace").replace("\x00", ";"), name)

    for key in audio:
        if match := re.fullmatch(r"sfx/ark/NUMBER-([0-9]+|MINUS)", key):
            add(key, match[1].lower(), "Asset name", "inferred-number")
        if match := re.fullmatch(r"sfx/synth/alphabet-(\d{2})", key):
            add(key, chr(64 + int(match[1])), "Asset name", "inferred-letter")

    args.output.mkdir(parents=True, exist_ok=False)
    fields = ("asset", "category", "audio_class", "duration_s", "channels",
              "rate_hz", "sample_frames", "text_status", "text_en", "source", "method")
    with (args.output / "catalog.tsv").open("x", encoding="utf-8-sig", newline="") as stream, \
            (args.output / "text_sources.tsv").open("x", encoding="utf-8-sig", newline="") as sources:
        rows = csv.writer(stream, dialect="excel-tab")
        rows.writerow(fields)
        alternatives = csv.writer(sources, dialect="excel-tab")
        alternatives.writerow(("asset", "text_en", "source", "method"))
        for key, p in sorted(audio.items()):
            group = key.split("/")[1]
            if group not in VOICE_GROUPS:
                continue
            kind = "speech"
            if key in NON_SPEECH:
                kind = "effect-or-silence"
            elif group == "synth":
                kind = "synth-reference"
            elif key == "sfx/radio/radio-placeholder":
                kind = "placeholder-review"
            c, rate, frames = ogg_metadata(p.read_bytes())
            target = args.output / ("audio" if kind == "speech" else "references") / (key + ".ogg")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, target)
            candidates = notes[key]
            for item in candidates:
                alternatives.writerow((key + ".ogg", *item))
            chosen = candidates[0] if candidates else ("", "", "")
            distinct = {re.sub(r"\s+", " ", re.sub(r"\[[^]]+\]", "", item[0])).casefold() for item in candidates}
            status = "review-audio"
            if len(distinct) > 1:
                status = "verify-variants"
            elif chosen[2].startswith("inferred-"):
                status = "inferred"
            elif chosen[0]:
                status = "matched"
            rows.writerow((key + ".ogg", group, kind, f"{frames / rate:.6f}", c, rate, frames, status, *chosen))
    print(f"Scanned {total_stages} stage members for voiceover links")


if __name__ == "__main__":
    main()
