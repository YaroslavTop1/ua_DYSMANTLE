"""Generate selected translated lines with ElevenLabs and fit them to Nexus OGG slots."""

import argparse
import concurrent.futures
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

import imageio_ffmpeg


VOICES = {
    "narrator": "JBFqnCBsd6RMkjVDRZzb",
    "broadcaster": "onwK4e9ZLuTAKqWW03F9",
    "don": "iP95p4xoKVk53GoZ742B",
    "jonah": "CwhRBWXzGAHq8TQ4Fs17",
    "iris_ad": "Xb7hH8MSUJpSbSDYk0k2",
    "myth": "pFZP5JQG7iQjIQuC4Bku",
    "pet_hub": "EXAVITQu4vr4xnSDxMaL",
    "abby": "hpp4J3VqNfWAUOO0d1Us",
    "ark": "nPczCjzI2devNBz1zQrb",
}


def decode_request(path, key, payload=None):
    headers = {"xi-api-key": key}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(
        "https://api.elevenlabs.io/v1/" + path,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None,
        headers=headers,
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"ElevenLabs HTTP {error.code} ({path.split('?', 1)[0]})") from None
    except urllib.error.URLError:
        raise RuntimeError("ElevenLabs connection failed") from None


def convert(ffmpeg, source, output, frames, role):
    wav = source.with_suffix(".wav")
    if not wav.exists():
        subprocess.run(
            [ffmpeg, "-nostdin", "-v", "error", "-n", "-i", str(source),
             "-ar", "44100", "-ac", "1", str(wav)],
            capture_output=True, check=True,
        )
    with wave.open(str(wav), "rb") as decoded:
        generated_frames = decoded.getnframes()
    ratio = max(1.0, generated_frames / frames)
    if ratio > 1.45:
        # Very short slots may otherwise be occupied mostly by synthesized trailing silence.
        trimmed = source.with_suffix(".trimmed.wav")
        if not trimmed.exists():
            remove_edge = "silenceremove=start_periods=1:start_duration=0.01:start_threshold=-42dB"
            subprocess.run(
                [ffmpeg, "-nostdin", "-v", "error", "-n", "-i", str(wav),
                 "-af", f"{remove_edge},areverse,{remove_edge},areverse", "-ar", "44100", "-ac", "1",
                 str(trimmed)], capture_output=True, check=True,
            )
        with wave.open(str(trimmed), "rb") as decoded:
            generated_frames = decoded.getnframes()
        if generated_frames < 2205:
            raise ValueError(f"{output.name}: generated take contains too little speech")
        wav = trimmed
        ratio = max(1.0, generated_frames / frames)
    if ratio > 1.45:
        # Multi-sentence takes can contain long pauses that were not present in the game clip.
        compacted = source.with_suffix(".compacted.wav")
        if not compacted.exists():
            remove_pauses = (
                "silenceremove=stop_periods=-1:stop_duration=0.18:"
                "stop_threshold=-42dB:stop_silence=0.07"
            )
            subprocess.run(
                [ffmpeg, "-nostdin", "-v", "error", "-n", "-i", str(wav),
                 "-af", remove_pauses, "-ar", "44100", "-ac", "1", str(compacted)],
                capture_output=True, check=True,
            )
        with wave.open(str(compacted), "rb") as decoded:
            compact_frames = decoded.getnframes()
        if 2205 <= compact_frames < generated_frames:
            wav = compacted
            ratio = max(1.0, compact_frames / frames)
    # The Pet Hub statues use especially brief, fast exchanges.
    tempo_limit = 1.70 if role == "pet_hub" else 1.45
    if ratio > tempo_limit:
        raise ValueError(f"{output.name}: generated take requires {ratio:.2f}× speed; shorten or rerecord")
    effects = [
        f"atempo={ratio:.8f}",
        *(["highpass=f=270", "lowpass=f=3300"] if role == "broadcaster" else []),
        "loudnorm=I=-19:LRA=7:TP=-2",
        "aresample=44100",
        "apad",
        f"atrim=end_sample={frames}",
        "asetpts=N/SR/TB",
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".new.ogg")
    try:
        subprocess.run(
            [ffmpeg, "-nostdin", "-v", "error", "-y", "-i", str(wav),
             "-af", ",".join(effects), "-ac", "1", "-ar", "44100", "-c:a", "libvorbis",
             "-q:a", "5", str(temporary)], capture_output=True, check=True,
        )
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--translations", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default="eleven_v4")
    parser.add_argument("--budget", type=int, required=True)
    args = parser.parse_args()
    if args.budget < 0 or not re.fullmatch(r"eleven_[a-z0-9_]+", args.model):
        parser.error("Use a nonnegative budget and a valid ElevenLabs model ID")
    with Path("voice_corpus/catalog.tsv").open(encoding="utf-8-sig", newline="") as stream:
        known = {row["asset"]: row for row in csv.DictReader(stream, dialect="excel-tab")}
    with args.translations.open(encoding="utf-8-sig", newline="") as stream:
        translations = list(csv.DictReader(stream, dialect="excel-tab"))
    assets = [row["asset"] for row in translations]
    if not assets or len(assets) != len(set(assets)):
        parser.error("The translations must contain unique original assets")
    jobs = []
    for row in translations:
        asset, role, text = row["asset"], row["role"], row["text_uk"].strip()
        if asset not in known or known[asset]["audio_class"] != "speech" or role not in VOICES or not text:
            parser.error(f"Invalid translation row for {asset}")
        payload = {"text": text, "model_id": args.model, "language_code": "uk"}
        cache_key = hashlib.sha256(json.dumps(
            [VOICES[role], payload], sort_keys=True, ensure_ascii=False,
        ).encode("utf-8")).hexdigest()
        jobs.append((asset, role, payload, args.cache / (cache_key + ".mp3")))
    uncached = {
        cache: (role, payload) for _, role, payload, cache in jobs if not cache.is_file()
    }
    pending = sum(len(payload["text"]) for _, payload in uncached.values())
    if pending > args.budget:
        raise RuntimeError(f"{pending} uncached characters exceed this run's budget of {args.budget}")
    if pending:
        fields = {}
        for line in Path("elevenlabs.local.env").read_text(encoding="utf-8-sig").splitlines():
            if "=" in line:
                name, value = line.split("=", 1)
                fields[name.strip()] = value.strip().strip('"').strip("'")
        key = fields.get("ELEVENLABS_API_KEY", "")
        if not key:
            raise RuntimeError("ElevenLabs API key is missing")
        account = json.loads(decode_request("user/subscription", key))
        if pending > account["character_limit"] - account["character_count"]:
            raise RuntimeError(f"Account quota is insufficient for {pending} uncached characters")
        args.cache.mkdir(parents=True, exist_ok=True)

        def generate(item):
            cache, (role, payload) = item
            path = f"text-to-speech/{VOICES[role]}?output_format=mp3_44100_128"
            for attempt in range(3):
                try:
                    audio = decode_request(path, key, payload)
                    break
                except RuntimeError as error:
                    if "HTTP 429" not in str(error) or attempt == 2:
                        raise
                    time.sleep(2 ** attempt)
            temporary = cache.with_suffix(".new.mp3")
            temporary.write_bytes(audio)
            os.replace(temporary, cache)

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as workers:
            for completed, _ in enumerate(workers.map(generate, uncached.items()), 1):
                if completed % 10 == 0:
                    print(f"Generated {completed}/{len(uncached)} new takes", flush=True)

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    errors = 0
    for asset, role, payload, cache in jobs:
        try:
            convert(ffmpeg, cache, args.out / asset, int(known[asset]["sample_frames"]), role)
        except (ValueError, subprocess.CalledProcessError) as error:
            print(f"Review needed for {asset}: {error}", file=sys.stderr)
            errors += 1
        else:
            print(f"Ready: {asset}", flush=True)
    print(f"Translated assets rendered: {len(jobs) - errors}/{len(jobs)}; uncached characters: {pending}")
    return bool(errors)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
