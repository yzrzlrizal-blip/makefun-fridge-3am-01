#!/usr/bin/env python3
"""The Fridge at 3 A.M. — one image entry.

The cake ate itself at 3 a.m. and the whole fridge knows it:
milk with the flashlight, pickles pointing, eggs gasping,
cheese unimpressed, and one very guilty halo.

Writes the committed artwork (fridge.png, 960x960) to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png),
byte for byte, using only the standard library. Before writing,
the PNG is walked chunk by chunk so a truncated or corrupt file
fails loudly here instead of silently at the gate.
"""

import binascii
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "fridge.png")
MAX_BYTES = 1024 * 1024  # gate: at most 1 MiB
MAX_SIDE = 1024  # gate: at most 1024x1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def check_whole_png(data):
    """Validate a complete PNG; return (width, height) or raise ValueError."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"image too heavy: {len(data)} bytes > {MAX_BYTES}")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("not a PNG (bad signature)")

    pos = len(PNG_SIGNATURE)
    width = height = None
    seen_iend = False
    while pos < len(data):
        if pos + 8 > len(data):
            raise ValueError("truncated chunk header")
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind = data[pos + 4 : pos + 8]
        body_start = pos + 8
        body_end = body_start + length
        crc_end = body_end + 4
        if crc_end > len(data):
            raise ValueError(f"truncated {kind!r} chunk")
        (stored_crc,) = struct.unpack(">I", data[body_end:crc_end])
        actual_crc = binascii.crc32(data[pos + 4 : body_end]) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise ValueError(f"bad CRC in {kind!r} chunk")
        if kind == b"IHDR":
            width, height = struct.unpack(">II", data[body_start : body_start + 8])
        pos = crc_end
        if kind == b"IEND":
            seen_iend = True
            break

    if not seen_iend:
        raise ValueError("no IEND chunk: PNG is not whole")
    if width is None or height is None:
        raise ValueError("no IHDR chunk")
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"image too large: {width}x{height} > {MAX_SIDE}px")
    return width, height


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    dest = os.path.join(out_dir, "entry.png")

    with open(SOURCE, "rb") as fh:
        data = fh.read()

    try:
        width, height = check_whole_png(data)
    except ValueError as err:
        print(f"fridge.png rejected: {err}", file=sys.stderr)
        return 1

    os.makedirs(out_dir, exist_ok=True)
    with open(dest, "wb") as fh:
        fh.write(data)

    with open(dest, "rb") as fh:
        written = fh.read()
    if written != data:
        print("output does not match source bytes", file=sys.stderr)
        return 1
    check_whole_png(written)

    print(f"wrote {dest}: {width}x{height}, {len(data)} bytes, whole PNG verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
