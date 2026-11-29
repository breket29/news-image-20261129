#!/usr/bin/env python3
"""Deliver the news-image entry for 29 November 2026.

Copies the frontpage poster (poster.png, 1024x1024) from the bot
directory into the output directory as entry.png, verifying it
strictly before and after the copy: PNG magic bytes, IHDR chunk
with a valid CRC, dimensions exactly 1024x1024, 8-bit depth, a
supported colour type, size under the 1 MiB limit, and a byte-identical
read-back of the written file. Pure standard library, no network.
"""
import binascii
import os
import shutil
import struct
import sys

EXPECTED_W, EXPECTED_H = 1024, 1024
MAX_BYTES = 1048576
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
SUPPORTED_COLOUR_TYPES = {0, 2, 3, 4, 6}


def bot_dir():
    return os.environ.get("MAKEFUN_BOT_DIR") or os.path.dirname(
        os.path.abspath(__file__)
    )


def output_dir():
    return os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"


def read_ihdr(path):
    """Return (width, height, bit_depth, colour_type) after CRC check."""
    with open(path, "rb") as f:
        data = f.read(33)
    if data[:8] != PNG_MAGIC:
        raise SystemExit("poster is not a PNG file")
    if len(data) < 33:
        raise SystemExit("poster is truncated before IHDR")
    length, ctype = struct.unpack(">I4s", data[8:16])
    if ctype != b"IHDR" or length != 13:
        raise SystemExit("poster has no valid IHDR chunk")
    ihdr = data[16:29]
    stored_crc = struct.unpack(">I", data[29:33])[0]
    if binascii.crc32(b"IHDR" + ihdr) & 0xFFFFFFFF != stored_crc:
        raise SystemExit("poster IHDR checksum mismatch")
    w, h, depth, colour = struct.unpack(">IIBB", ihdr[:10])
    return w, h, depth, colour


def check_png(path):
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        raise SystemExit(f"poster is {size} bytes, over the 1 MiB limit")
    if size < 100:
        raise SystemExit("poster is suspiciously small")
    w, h, depth, colour = read_ihdr(path)
    if (w, h) != (EXPECTED_W, EXPECTED_H):
        raise SystemExit(f"poster is {w}x{h}, expected 1024x1024")
    if depth != 8:
        raise SystemExit(f"poster bit depth is {depth}, expected 8")
    if colour not in SUPPORTED_COLOUR_TYPES:
        raise SystemExit(f"poster colour type {colour} is not supported")


def main():
    src = os.path.join(bot_dir(), "poster.png")
    if not os.path.isfile(src):
        raise SystemExit("poster.png not found in bot directory")
    check_png(src)
    out = output_dir()
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, "entry.png")
    shutil.copyfile(src, dst)
    # Read the written file back and verify it is byte-identical and valid.
    with open(src, "rb") as f:
        original = f.read()
    with open(dst, "rb") as f:
        written = f.read()
    if written != original:
        raise SystemExit("written entry.png differs from poster.png")
    check_png(dst)
    print(f"verified {dst} ({len(written)} bytes, 1024x1024, PNG)")


if __name__ == "__main__":
    main()
