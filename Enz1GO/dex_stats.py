
from __future__ import annotations

import argparse
import struct
from pathlib import Path


DEFAULT_ROOT = (
    Path(__file__).resolve().parent
    / "unpacked"
    / "apk_contents"
    / "com.sandboxol.blockymods-5821"
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Read class-definition counts from DEX headers.")
    parser.add_argument("directory", nargs="?", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    root = args.directory.resolve()
    files = sorted(
        root.glob("classes*.dex"),
        key=lambda path: int(path.stem[7:]) if path.stem[7:].isdigit() else 1,
    )
    if not files:
        parser.error(f"No classes*.dex files found in {root}")
    total = 0
    for path in files:
        data = path.read_bytes()
        if len(data) < 100 or not data.startswith(b"dex\n"):
            print(f"{path.name:16} invalid DEX header")
            continue
        count = struct.unpack_from("<I", data, 96)[0]
        total += count
        print(f"{path.name:16} {count:6} classes {len(data):>12,} bytes")
    print("TOTAL_CLASSES", total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())