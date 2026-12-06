"""Inspect a local, authorized CTCE8 backup header without unpacking it."""
import argparse
from pathlib import Path
import struct


# Mirrors CTCE8_HEADER_PART1 in src/main.rs; this is a prefix check only.
PREFIX = struct.pack(">18I", 0x99999999, 0x44444444, 0x55555555,
                     0xAAAAAAAA, 0, 0, 0x04000000, *([0] * 8),
                     0x40000000, 0x02000000, 0x80000000)


def inspect_file(path):
    path = Path(path)
    if not path.is_file():
        raise ValueError("Expected a local regular file")
    with path.open("rb") as stream:
        return stream.read(len(PREFIX)) == PREFIX


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        ok = inspect_file(args.file)
    except (OSError, ValueError):
        print("Cannot read the selected local file.")
        return 2
    print("CTCE8 first header matches; full integrity is not verified." if ok else
          "CTCE8 first header does not match this project's supported format.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
