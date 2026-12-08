"""Compare a DYSMANTLE language.xml file with the installed English resource."""

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from translate_game_text import SOURCE, markup



def load_strings(file):
    root = ET.parse(file).getroot()
    strings = {}
    rows = []
    duplicates = []
    for node in root.findall(".//array[@id='STRINGS']/node"):
        key, value = node.get("id"), node.get("to")
        if key is None:
            continue
        if key in strings:
            duplicates.append(key)
        strings[key] = value or ""
        rows.append((key, strings[key]))
    if not strings:
        raise ValueError(f"No localization strings in {file}")
    return strings, duplicates, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("translation", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    english, source_duplicates, source_rows = load_strings(SOURCE)
    ukrainian, translated_duplicates, translation_rows = load_strings(args.translation)
    common = english.keys() & ukrainian.keys()
    matching_row_ids = [key for key, _ in source_rows] == [key for key, _ in translation_rows]
    result = {
        "source_rows": len(source_rows),
        "translation_rows": len(translation_rows),
        "matching_row_ids_and_order": matching_row_ids,
        "source_keys": len(english),
        "translation_keys": len(ukrainian),
        "missing_source_keys": sorted(english.keys() - ukrainian.keys()),
        "additional_keys": sorted(ukrainian.keys() - english.keys()),
        "empty_for_nonempty_source": sorted(key for key in common if english[key] and not ukrainian[key]),
        "unchanged_with_english_words_review": sorted(
            key for key in common if english[key] == ukrainian[key] and re.search(r"[A-Za-z]{2,}", english[key])
        ),
        "different_tokens_review": sorted(
            key for (key, source), (_, translation) in zip(source_rows, translation_rows)
            if markup(source) != markup(translation)
        ) if matching_row_ids else None,
        "empty_translation_rows": [
            key for (key, source), (_, translation) in zip(source_rows, translation_rows)
            if source and not translation
        ] if matching_row_ids else None,
        "source_duplicate_ids": sorted(source_duplicates),
        "translation_duplicate_ids": sorted(translated_duplicates),
    }
    if args.out:
        args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: len(value) if isinstance(value, list) else value
                      for key, value in result.items()}, indent=2))
    return not matching_row_ids or bool(result["empty_translation_rows"] or result["different_tokens_review"])


if __name__ == "__main__":
    sys.exit(main())
