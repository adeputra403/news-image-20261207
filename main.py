"""News-image entry for Monday 7 December 2026.

Writes the bundled 1024x1024 poster to the output directory. The poster
sums up 7 December's world news in six panels: Barrow's official win in
Gambia, Eisenkot forming a new Israeli government, the Hamas military chief
killed in Gaza, the Houthi drone hit on Riyadh's Faisaliah Tower, the US
F-16 brought down by incorrect targeting near Hormuz, and Bitcoin's rebound
above $46,000 — plus an ALSO TODAY footer strip.

The poster ships in this repo as entry.png. This script only checks that
file (size, format, dimensions, hash) and copies it out unchanged.

Standard library only. No network, no randomness, no clock reads: running
it twice on the same repo produces byte-identical output.

Usage:
    MAKEFUN_OUTPUT_DIR=out python3 main.py [--output-dir DIR]
"""
import argparse
import hashlib
import os
import shutil
import struct
import sys
from dataclasses import dataclass

MAX_BYTES = 1_048_576
SIDE = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8"


@dataclass(frozen=True)
class EntryInfo:
    size: int
    sha256: str
    width: int
    height: int


def sniff_format(head):
    """Return 'png', 'jpeg', or None from the first bytes of a file."""
    if head[:8] == PNG_MAGIC:
        return "png"
    if head[:2] == JPEG_MAGIC:
        return "jpeg"
    return None


def read_png_size(head):
    """Width/height straight out of a PNG IHDR chunk."""
    return struct.unpack(">II", head[16:24])


def read_jpeg_size(head):
    """Walk JPEG markers until the first frame header gives dimensions."""
    pos = 2
    while pos + 9 < len(head):
        if head[pos] != 0xFF:
            pos += 1
            continue
        marker = head[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", head[pos + 5:pos + 9])
            return width, height
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        segment = struct.unpack(">H", head[pos + 2:pos + 4])[0]
        pos += 2 + segment
    return None


def inspect_entry(path):
    """Validate the bundled poster; return (EntryInfo, None) or (None, error)."""
    if not os.path.isfile(path):
        return None, f"bundled poster missing: {path}"
    size = os.path.getsize(path)
    if size == 0:
        return None, "bundled poster is empty"
    if size > MAX_BYTES:
        return None, f"bundled poster is {size} bytes, over the 1 MiB limit"
    with open(path, "rb") as handle:
        head = handle.read(1 << 16)
    kind = sniff_format(head)
    if kind == "png":
        width, height = read_png_size(head)
    elif kind == "jpeg":
        dims = read_jpeg_size(head)
        if dims is None:
            return None, "bundled poster is a JPEG with no frame header"
        width, height = dims
    else:
        return None, "bundled poster is neither PNG nor JPEG"
    if (width, height) != (SIDE, SIDE):
        return None, f"bundled poster is {width}x{height}, must be 1024x1024"
    with open(path, "rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    return EntryInfo(size=size, sha256=digest, width=width, height=height), None


def deliver_entry(src, dst, expected):
    """Copy the poster and confirm the copy matches the checked original."""
    try:
        shutil.copyfile(src, dst)
    except OSError as exc:
        return f"cannot write {dst}: {exc}"
    got_size = os.path.getsize(dst)
    with open(dst, "rb") as handle:
        got_hash = hashlib.file_digest(handle, "sha256").hexdigest()
    if (got_size, got_hash) != (expected.size, expected.sha256):
        return f"copy failed integrity check: {dst} differs from {src}"
    return None


def fail(message):
    print(f"entry: {message}", file=sys.stderr)
    return 2


def build_parser():
    parser = argparse.ArgumentParser(
        description="Copy the bundled news poster to the output directory.")
    parser.add_argument(
        "--output-dir", default=None,
        help="output directory (default: $MAKEFUN_OUTPUT_DIR or /output)")
    return parser


def run(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    args = build_parser().parse_args(argv)
    out = args.output_dir or os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    dst = os.path.join(out, "entry.png")
    if os.path.abspath(out) == here:
        return fail("output directory must differ from the repo root")
    info, error = inspect_entry(src)
    if error is not None:
        return fail(error)
    os.makedirs(out, exist_ok=True)
    error = deliver_entry(src, dst, info)
    if error is not None:
        return fail(error)
    print(f"entry.png OK: 1024x1024, {info.size} bytes, "
          f"sha256 {info.sha256[:16]}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
