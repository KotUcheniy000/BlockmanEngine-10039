
from __future__ import annotations

import argparse
import re
from pathlib import Path


DEFAULT_ROOT = Path(__file__).resolve().parent / "unpacked" / "apk_contents"
PATTERN = re.compile(
    rb'(?i)(?:https?|wss?)://[^\x00\s"\'<>]{4,220}|'
    rb'(?:centrifuge|centrifugo|websocket|protobuf|game.?server|blockman|sandboxol)[^\x00\r\n]{0,100}'
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan extracted native libraries for network-related strings.")
    parser.add_argument("directory", nargs="?", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    root = args.directory.resolve()
    if not root.is_dir():
        parser.error(f"Extracted APK directory not found: {root}")
    found = False
    for path in root.glob("config.*/lib/*/*.so"):
        data = path.read_bytes()
        hits = []
        for match in PATTERN.finditer(data):
            value = match.group(0).decode("utf-8", "replace")
            if value not in hits:
                hits.append(value)
        if hits:
            found = True
            print(f"\n### {path.name} size={len(data)}")
            for value in hits[:35]:
                print(value[:220])
    if not found:
        print("No matching strings found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())