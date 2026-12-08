"""Run the optional mixer for one explicitly selected DYSMANTLE instance."""

import argparse
import csv
import ctypes
from ctypes import wintypes
import hashlib
import json
import logging
import os
from pathlib import Path
import sys
from threading import Event
from time import monotonic, sleep


ROOT = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
EXPECTED = {
    "DYSMANTLE.exe": "4b06756231f7608a1e327e9d7d3255ad7a8fcbd616ee267c83178d33e1104f5e",
    "prog.dll": "ef935364055f2a2c6c6a2a1ff923e31543fd5412500b210431e5ca9fdf1a4115",
}


def image_path(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = wintypes.DWORD, wintypes.BOOL, wintypes.DWORD
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel.OpenProcess(0x1000, False, pid)  # Query-only; Frida manages its own session.
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        buffer = ctypes.create_unicode_buffer(32768)
        length = wintypes.DWORD(len(buffer))
        if not kernel.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(length)):
            raise ctypes.WinError(ctypes.get_last_error())
        return Path(buffer.value).resolve()
    finally:
        kernel.CloseHandle(handle)


def check_game(directory):
    for name, expected in EXPECTED.items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Непідтримувана збірка DYSMANTLE: {name}")


def game_pids():
    class ProcessEntry(ctypes.Structure):
        _fields_ = [
            ("size", wintypes.DWORD), ("usage", wintypes.DWORD), ("pid", wintypes.DWORD),
            ("heap", ctypes.c_size_t), ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
            ("parent", wintypes.DWORD), ("priority", wintypes.LONG), ("flags", wintypes.DWORD),
            ("name", wintypes.WCHAR * 260),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = wintypes.DWORD, wintypes.DWORD
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    first, following = kernel.Process32FirstW, kernel.Process32NextW
    for read in (first, following):
        read.argtypes = wintypes.HANDLE, ctypes.POINTER(ProcessEntry)
        read.restype = wintypes.BOOL
    snapshot = kernel.CreateToolhelp32Snapshot(0x00000002, 0)  # TH32CS_SNAPPROCESS
    if snapshot == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        entry = ProcessEntry()
        entry.size = ctypes.sizeof(entry)
        pids = []
        found = first(snapshot, ctypes.byref(entry))
        while found:
            if entry.name.casefold() == "dysmantle.exe":
                pids.append(entry.pid)
            found = following(snapshot, ctypes.byref(entry))
        if ctypes.get_last_error() != 18:  # ERROR_NO_MORE_FILES
            raise ctypes.WinError(ctypes.get_last_error())
        return pids
    finally:
        kernel.CloseHandle(snapshot)


def wait_for_game(target, seconds):
    deadline = monotonic() + seconds
    while monotonic() < deadline:
        for pid in game_pids():
            try:
                if image_path(pid) == target:
                    return pid
            except OSError:
                continue  # The game may exit while its process list is queried.
        sleep(0.75)
    raise RuntimeError("Steam не запустив DYSMANTLE з вибраної папки за відведений час.")


def voice_assets():
    with (ROOT / "voice_corpus/catalog.tsv").open(encoding="utf-8-sig", newline="") as stream:
        files = [row["asset"] for row in csv.DictReader(stream, dialect="excel-tab") if row["audio_class"] == "speech"]
    if len(set(files)) != 542 or len(files) != 542:
        raise ValueError("Каталог озвучки пошкоджений.")
    return files


def read_gain(path):
    if not path.is_file():
        return 1.0
    value = json.loads(path.read_text(encoding="utf-8"))["gain"]
    if type(value) not in (int, float) or not 0 <= value <= 1:
        raise ValueError("Збережена гучність озвучки поза діапазоном 0–1.")
    return value


def run_session(pid, config, assets):
    import frida

    shutdown = Event()
    runtime_errors = []
    initial = read_gain(config)
    session = frida.get_local_device().attach(pid)
    session.on("detached", lambda *_: shutdown.set())
    script = session.create_script(Path(__file__).with_name("engine.js").read_text(encoding="utf-8"), name="DYSMANTLE-UA-Voice")

    def on_message(message, _):
        try:
            if message["type"] == "error":
                detail = message.get("stack") or message.get("description") or "Невідома помилка Frida."
                runtime_errors.append(detail)
                logging.error("%s", detail)
                shutdown.set()
            elif message["type"] == "send" and message["payload"].get("event") == "gain":
                value = message["payload"]["value"]
                if type(value) not in (int, float) or not 0 <= value <= 1:
                    raise ValueError("Некоректна гучність озвучки.")
                pending = config.with_name(f"{config.name}.{pid}.tmp")
                pending.write_text(json.dumps({"gain": value}) + "\n", encoding="utf-8")
                pending.replace(config)
        except (OSError, ValueError, KeyError):
            logging.exception("Не вдалося зберегти гучність.")

    script.on("message", on_message)
    try:
        script.load()
        deadline = monotonic() + 15
        while not script.exports_sync.ready():
            if monotonic() >= deadline or shutdown.wait(0.25):
                raise RuntimeError("Ігровий модуль prog.dll не завантажився.")
        script.exports_sync.start(assets, initial)
        logging.info("Регулятор озвучки підключено до DYSMANTLE 1.4.1.8")
        if sys.stdout is not None:
            print("Регулятор озвучки підключено. Відкрий налаштування звуку в грі.", flush=True)
        shutdown.wait()
        if runtime_errors:
            raise RuntimeError("Контролер гучності зупинився через помилку. Подробиці в журналі.")
    except KeyboardInterrupt:
        pass
    finally:
        if not session.is_detached:
            session.detach()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pid", type=int)
    mode.add_argument("--wait", type=int, metavar="SECONDS")
    args = parser.parse_args()
    if os.name != "nt" or (args.pid is not None and args.pid <= 0) or (args.wait is not None and args.wait <= 0):
        parser.error("Потрібні Windows і додатний PID або час очікування.")
    target = (args.game / "DYSMANTLE.exe").resolve(strict=True)
    check_game(target.parent)
    import frida
    assets = voice_assets()

    import msvcrt

    config = Path(os.environ["LOCALAPPDATA"]) / "DYSMANTLE-Ukrainian-Voice/voice-volume.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=config.with_name("voice-volume.log"), encoding="utf-8", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    logging.info("Контролер готовий. Frida %s, голосових ресурсів %d.", frida.__version__, len(assets))
    with config.with_name("voice-controller.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise RuntimeError("Контролер озвучки вже запущено.") from error
        pid = args.pid if args.pid is not None else wait_for_game(target, args.wait)
        if image_path(pid) != target:
            raise ValueError("PID не відповідає DYSMANTLE.exe з указаної папки.")
        run_session(pid, config, assets)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        config_dir = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DYSMANTLE-Ukrainian-Voice"
        try:
            config_dir.mkdir(parents=True, exist_ok=True)
            with (config_dir / "voice-volume.log").open("a", encoding="utf-8") as log:
                print(str(error), file=log)
        except OSError:
            pass
        if sys.stderr is not None:
            print(str(error), file=sys.stderr)
        sys.exit(1)
