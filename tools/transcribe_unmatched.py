"""Draft local English transcripts for DYSMANTLE audio with uncertain captions."""

import argparse
import csv
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--libraries", type=Path, required=True)
    parser.add_argument("--model", default="base.en")
    parser.add_argument("--model-cache", type=Path, required=True)
    parser.add_argument("--ffmpeg", type=Path, required=True)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.libraries.resolve()))
    import numpy as np
    from faster_whisper import WhisperModel

    with (ROOT / "voice_corpus/catalog.tsv").open(encoding="utf-8-sig", newline="") as stream:
        jobs = [row for row in csv.DictReader(stream, dialect="excel-tab")
                if row["audio_class"] == "speech" and row["text_status"] in ("review-audio", "verify-variants")]
    model = WhisperModel(
        args.model, device="cpu", compute_type="int8",
        download_root=str(args.model_cache.resolve()), cpu_threads=4, local_files_only=args.offline,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, dialect="excel-tab")
        writer.writerow(("asset", "draft_text_en", "source_status", "avg_log_probability", "review_status"))
        for index, row in enumerate(jobs, 1):
            file = ROOT / "voice_corpus/audio" / row["asset"]
            audio = subprocess.run(
                [str(args.ffmpeg), "-nostdin", "-v", "error", "-i", str(file),
                 "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                check=True, capture_output=True,
            ).stdout
            segments, _ = model.transcribe(
                np.frombuffer(audio, dtype="<f4"), language="en", temperature=0, beam_size=3,
                condition_on_previous_text=False, vad_filter=False,
            )
            parts = list(segments)
            transcript = " ".join(part.text.strip() for part in parts).strip()
            confidence = round(sum(part.avg_logprob for part in parts) / len(parts), 3) if parts else ""
            writer.writerow((row["asset"], transcript, row["text_status"], confidence, "review-required"))
            if index % 10 == 0:
                print(f"Transcribed {index}/{len(jobs)}", flush=True)
    print(f"Draft transcripts written: {len(jobs)}")


if __name__ == "__main__":
    main()
