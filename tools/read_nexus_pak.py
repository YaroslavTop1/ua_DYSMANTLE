"""Read uncompressed, indexed files from a local 10tons PAK V11 archive."""

import argparse
import csv
import hashlib
import re
import struct
from pathlib import Path, PurePosixPath


def read_index(stream):
    signature, index_offset, file_end = struct.unpack("<8sII", stream.read(16))
    if signature != b"PAK\0V11\0":
        raise ValueError(f"Unexpected PAK header: {signature!r}")
    if file_end != stream.seek(0, 2) or not 16 <= index_offset <= file_end - 4:
        raise ValueError("Invalid archive or index size")
    stream.seek(index_offset)
    index = stream.read()
    count, = struct.unpack_from("<I", index)
    cursor = 4
    names = set()
    for _ in range(count):
        name_end = index.index(0, cursor)
        name = index[cursor:name_end].decode("utf-8")
        offset, size, timestamp, flags = struct.unpack_from("<IIII", index, name_end + 1)
        cursor = name_end + 17
        parts = name.split("/")
        if any(part in ("", ".", "..") or re.search(r'[\\:*?"<>|\x00-\x1f]', part) for part in parts):
            raise ValueError(f"Unsafe archive path: {name!r}")
        if name.casefold() in names or not 16 <= offset <= offset + size <= index_offset:
            raise ValueError(f"Invalid archive entry: {name!r}")
        names.add(name.casefold())
        yield name, offset, size, timestamp, flags
    if cursor != len(index):
        raise ValueError("Index has trailing bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--select", help="Regular expression applied to member paths")
    args = parser.parse_args()
    if bool(args.out) != bool(args.select):
        parser.error("--out and --select must be passed together")
    selection = re.compile(args.select) if args.select else None
    with args.archive.open("rb") as stream:
        entries = list(read_index(stream))
        with args.inventory.open("x", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(("path", "offset", "size", "timestamp_raw", "flags", "sha256_extracted"))
            extracted = 0
            for name, offset, size, timestamp, flags in entries:
                digest = ""
                if selection and selection.search(name):
                    if flags:
                        raise ValueError(f"Unsupported flags {flags} for {name}")
                    stream.seek(offset)
                    payload = stream.read(size)
                    if len(payload) != size:
                        raise ValueError(f"Short read for {name}")
                    destination = args.out.joinpath(*PurePosixPath(name).parts)
                    if not destination.resolve().is_relative_to(args.out.resolve()):
                        raise ValueError(f"Path resolves outside output directory: {name!r}")
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with destination.open("xb") as member:
                        member.write(payload)
                    digest = hashlib.sha256(payload).hexdigest()
                    extracted += 1
                writer.writerow((name, offset, size, timestamp, flags, digest))
    print(f"{args.archive.name}: {len(entries)} entries, {extracted} extracted")


if __name__ == "__main__":
    main()
