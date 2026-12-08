"""Prepare a traceable English-to-Ukrainian DYSMANTLE language file."""

import argparse
import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "localization/text/source/localizations/en/language.xml"
UTF8_XML_DECLARATION = b'<?xml version="1.0" encoding="UTF-8"?>\n'
TOKEN = re.compile(
    r"\|(?:#[a-fA-F0-9]{6,8}|img\b[^|]*|[A-Za-z_]+\s+[^|]*)\|"
    r"|\[(?=[A-Z_]{2,}[0-9]*(?:[.=_:\s-]|\]))(?:[^\[\]]|\[[^\[\]]*\])*\]"
    r"|\{[^{}\r\n]+\}|%(?:\d+\$)?[-+#0-9.]*[diufsxX]"
    r"|<[/!?]?[A-Za-z][^<>]*>|\\[nrt]|[\r\n]+"
)
ENGLISH_WORD = re.compile(r"[A-Za-z]{2,}")
UK_LETTER = re.compile("[А-ЩЬЮЯҐЄІЇа-щьюяґєії]")
PROTECTED = {"THOUSANDS_SEPARATOR", "SPECIAL_CHARACTERS", "TIME_FORMAT"}
MASK = re.compile(r"QTZX(\d+)J")
STYLE_START = re.compile(r"\[(?:GREEN|ORANGE|YELLOW|RED|BLUE|CYAN|GRAY|GREY|PINK)\]|\|#[A-Fa-f0-9]{6,8}\|")
MODEL_TERMS = (
    (r"\blink towers\b", "communication towers"),
    (r"\blink tower\b", "communication tower"),
    (r"\blink relays\b", "communication relays"),
    (r"\blink relay\b", "communication relay"),
    (r"\bsmelters\b", "smelting furnaces"),
    (r"\bsmelter\b", "smelting furnace"),
    (r"\brecyclers\b", "recycling machines"),
    (r"\brecycler\b", "recycling machine"),
    (r"\bbeam gun\b", "beam cannon"),
    (r"\bcampfires\b", "bonfires"),
    (r"\bcampfire\b", "bonfire"),
    (r"\bgrandfather clock\b", "floor-standing clock"),
)


def markup(text):
    return TOKEN.findall(text)


def normalize(text):
    text = text.replace("’", "'").replace("ʼ", "'")
    return " ".join(text.split())


def model_input(text):
    for pattern, replacement in MODEL_TERMS:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text


def voice_memory():
    with (ROOT / "voice_corpus/catalog.tsv").open(encoding="utf-8-sig", newline="") as stream:
        catalog = {row["asset"]: row["text_en"] for row in csv.DictReader(stream, dialect="excel-tab")}
    candidates = defaultdict(set)
    for path in sorted((ROOT / "localization").glob("*.tsv")):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream, dialect="excel-tab"):
                if "text_uk" not in row:
                    continue
                english = catalog.get(row["asset"], "")
                ukrainian = row["text_uk"]
                if english and not markup(english) and not markup(ukrainian):
                    candidates[normalize(english)].add(ukrainian)
    return {key: next(iter(values)) for key, values in candidates.items() if len(values) == 1}


def translate_many(texts, model, tokenizer):
    results = {}
    for start in range(0, len(texts), 128):
        batch = texts[start:start + 128]
        predictions = model.translate_batch(
            [tokenizer.encode(text, out_type=str) for text in batch],
            beam_size=4, max_batch_size=16, max_decoding_length=600, disable_unk=True,
        )
        for text, prediction in zip(batch, predictions):
            results[text] = tokenizer.decode(prediction.hypotheses[0]).strip()
        if start % 512 == 0:
            print(f"Translated {start + len(batch)}/{len(texts)} segments", flush=True)
    return results


def segments(text):
    end = 0
    for m in TOKEN.finditer(text):
        yield text[end:m.start()], False
        yield m[0], True
        end = m.end()
    yield text[end:], False


def preserve_whitespace(source, translated):
    start = len(source) - len(source.lstrip())
    end = len(source) - len(source.rstrip())
    return source[:start] + translated.strip() + (source[-end:] if end else "")


def mask_controls(text):
    controls = list(TOKEN.finditer(text))
    if not controls or "\n" in text or len(ENGLISH_WORD.findall(TOKEN.sub("", text))) < 3:
        return None
    builder = []
    end = 0
    for index, match in enumerate(controls):
        builder.extend((text[end:match.start()], f" QTZX{index}J "))
        end = match.end()
    builder.append(text[end:])
    return "".join(builder).strip()


def restore_controls(original, translated):
    controls = list(TOKEN.finditer(original))
    markers = list(MASK.finditer(translated))
    if [m[1] for m in markers] != [str(i) for i in range(len(controls))]:
        return None
    for i, marker in enumerate(controls[:-1]):
        if STYLE_START.fullmatch(marker[0]):
            prior = original[marker.end():controls[i + 1].start()]
            after = translated[markers[i].end():markers[i + 1].start()]
            if ENGLISH_WORD.search(prior) and not UK_LETTER.search(after):
                return None
    before_first = translated[:markers[0].start()]
    original_before = original[:controls[0].start()]
    if not original_before.endswith(" "):
        before_first = before_first.rstrip(" ")
    output = [before_first]
    for i, marker in enumerate(controls):
        next_original = controls[i + 1].start() if i + 1 < len(controls) else len(original)
        next_new = markers[i + 1].start() if i + 1 < len(markers) else len(translated)
        original_span = original[marker.end():next_original]
        span = translated[markers[i].end():next_new]
        if not original_span or not original_span[0].isspace():
            span = span.lstrip(" ")
        if not original_span or not original_span[-1].isspace():
            span = span.rstrip(" ")
        output.extend((marker[0], span))
    result = preserve_whitespace(original, "".join(output))
    return result if markup(original) == markup(result) else None


def canonicalize(text):
    replacements = [
        (r"\b[Лл]інк[- ](?:тауерс|Тауерс)\b", "вежі зв’язку"),
        (r"\bЛінк[- ]Тауер\b", "Вежа зв’язку"),
        (r"\bлінк[- ]тауер\b", "вежа зв’язку"),
        (r"\bшвидкі подорожі\b", "швидке переміщення"),
        (r"(?<=[А-Яа-яІіЇїЄєҐґ])['ʼ](?=[А-Яа-яІіЇїЄєҐґ])", "’"),
    ]
    for pattern, replacement in replacements:
        text = re.sub(pattern, replacement, text)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--libraries", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--draft", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.libraries.resolve()))
    import ctranslate2
    import sentencepiece

    tokenizer = sentencepiece.SentencePieceProcessor(model_file=str(args.model / "model.en-uk.spm"))
    model = ctranslate2.Translator(str(args.model), device="cpu", compute_type="int8", intra_threads=4)
    parser_with_comments = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    tree = ET.parse(SOURCE, parser=parser_with_comments)
    nodes = tree.findall(".//array[@id='STRINGS']/node")
    overrides = json.loads((ROOT / "localization/text/interface-overrides.json").read_text(encoding="utf-8"))
    memory = voice_memory()
    rows = []
    model_text = {}
    for index, node in enumerate(nodes, 1):
        key, english = node.attrib["id"], node.attrib.get("to", "")
        if key in overrides:
            ukrainian, method = overrides[key], "editorial"
        elif key in PROTECTED or not ENGLISH_WORD.search(english):
            ukrainian, method = english, "literal"
        elif normalize(english) in memory:
            ukrainian, method = memory[normalize(english)], "voice_script"
        else:
            ukrainian, method = None, "machine"
            masked = mask_controls(english)
            if masked:
                model_text[model_input(masked)] = None
            for part, token in segments(english):
                if not token and ENGLISH_WORD.search(part):
                    model_text[model_input(part.strip())] = None
        rows.append((index, key, english, ukrainian, method))
    cache_file = args.draft.with_name("model-cache.json")
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    required = [part for part in model_text if part not in cache]
    cache.update(translate_many(required, model, tokenizer))
    args.draft.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    counts = Counter()
    flags = Counter()
    with args.draft.open("w", encoding="utf-8", newline="\n") as output:
        for node, (index, key, english, ukrainian, method) in zip(nodes, rows):
            if ukrainian is None:
                masked = mask_controls(english)
                ukrainian = restore_controls(english, canonicalize(cache[model_input(masked)])) if masked else None
                if ukrainian is None:
                    translated = []
                    for part, token in segments(english):
                        if token or not ENGLISH_WORD.search(part):
                            translated.append(part)
                        else:
                            translated.append(preserve_whitespace(part, canonicalize(cache[model_input(part.strip())]) or part))
                    ukrainian = "".join(translated)
            if markup(english) != markup(ukrainian):
                raise ValueError(f"{index}: control token sequence changed ({key!r})")
            issues = []
            if method == "machine":
                if normalize(english).casefold() == normalize(ukrainian).casefold():
                    issues.append("unchanged")
                if ENGLISH_WORD.search(TOKEN.sub("", ukrainian)) and not UK_LETTER.search(ukrainian):
                    issues.append("no_ukrainian_letters")
                if re.search("[ыъэёЫЪЭЁ]", TOKEN.sub("", ukrainian)):
                    issues.append("russian_only_letter")
                if re.search(r"<unk>|\ufffd|\u202a|\u202b|\u202d|\u202e", ukrainian):
                    issues.append("invalid_character")
                if masked and MASK.search(ukrainian):
                    issues.append("unrestored_control")
            counts[method] += 1
            flags.update(issues)
            node.set("to", ukrainian)
            output.write(json.dumps({"row": index, "id": key, "en": english, "uk": ukrainian,
                                     "method": method, "review_flags": issues},
                                    ensure_ascii=False) + "\n")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(UTF8_XML_DECLARATION + ET.tostring(tree.getroot(), encoding="UTF-8"))
    print(json.dumps({"rows": len(rows), "methods": counts, "review_flags": flags}, ensure_ascii=False))


if __name__ == "__main__":
    main()
