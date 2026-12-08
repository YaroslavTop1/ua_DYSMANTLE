"""Screen game strings for meaning loss with local back-translation."""

import argparse
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from translate_game_text import MASK, TOKEN, translate_many


STOP = set("a an and are as at be by can do for from had has have i if in is it its my of on or "
           "our that the their them then there this to was were will with would you your".split())


def words(text):
    return [word for word in re.findall(r"[a-z0-9]+", text.casefold()) if word not in STOP]


def similarity(source, target):
    en, back = words(source), words(target)
    if not en or not back:
        return float(not en and not back)
    overlap = sum((Counter(en) & Counter(back)).values())
    return max(2 * overlap / (len(en) + len(back)),
               difflib.SequenceMatcher(None, " ".join(en), " ".join(back)).ratio())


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

    tokenizer_file, = args.model.glob("*.spm")
    tokenizer = sentencepiece.SentencePieceProcessor(model_file=str(tokenizer_file))
    model = ctranslate2.Translator(str(args.model), device="cpu", compute_type="int8", intra_threads=4)
    rows = [json.loads(line) for line in args.draft.read_text(encoding="utf-8").splitlines()]
    inputs = [TOKEN.sub(" ", row["uk"]).strip() for row in rows]
    cache_file = args.out.with_name("reverse-cache.json")
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    pending = list(dict.fromkeys(text for row, text in zip(rows, inputs)
                                if row["method"] != "literal" and text and text not in cache))
    cache.update(translate_many(pending, model, tokenizer))
    cache_file.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    counts = Counter()
    with args.out.open("w", encoding="utf-8", newline="\n") as stream:
        for row, text in zip(rows, inputs):
            issues = list(row["review_flags"])
            english = TOKEN.sub(" ", row["en"]).strip()
            back = cache.get(text, "")
            score = similarity(english, back) if back and row["method"] != "literal" else None
            if row["method"] == "machine":
                if score is not None and (len(words(english)) >= 4 and score < .45):
                    issues.append("low_back_translation_agreement")
                if len(words(english)) >= 5 and len(text) * 2 < len(english):
                    issues.append("translation_very_short")
                if Counter(re.findall(r"\d+", english)) - Counter(re.findall(r"\d+", text)):
                    issues.append("numeric_value_check")
                if re.search(r"\b[a-zA-Z]{2,}\b", text) and re.search("[А-Яа-яІіЇїЄєҐґ]", text):
                    issues.append("mixed_latin_cyrillic_check")
                if MASK.search(text) or TOKEN.findall(row["en"]) != TOKEN.findall(row["uk"]):
                    issues.append("control_check")
            counts.update(issues)
            row.update({"back_en": back, "similarity": round(score, 4) if score is not None else None,
                        "review_flags": list(dict.fromkeys(issues))})
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"screened_rows": len(rows), "review_flags": counts}, ensure_ascii=False))


if __name__ == "__main__":
    main()
