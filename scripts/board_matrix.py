#!/usr/bin/env python3
"""Discover board packages automatically for CI lint matrices.

Any directory boards/<board>/<revision>/board.json (not starting with '_')
is picked up, together with every profile declared in that board.json.
"""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def discover(boards_dir=None):
    boards_dir = Path(boards_dir) if boards_dir else ROOT / "boards"
    entries = []
    for board_dir in sorted(boards_dir.iterdir()):
        if not board_dir.is_dir() or board_dir.name.startswith("_"):
            continue
        for rev_dir in sorted(board_dir.iterdir()):
            manifest = rev_dir / "board.json"
            if not manifest.is_file():
                continue
            data = json.loads(manifest.read_text(encoding="utf-8-sig"))
            for profile in sorted(data.get("profiles", {})):
                entries.append({
                    "board": board_dir.name,
                    "revision": rev_dir.name,
                    "profile": profile,
                })
    return entries


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--matrix", action="store_true", help="print GitHub Actions matrix JSON")
    parser.add_argument("--names", action="store_true", help="print board directory names")
    parser.add_argument("--boards-dir", type=Path)
    args = parser.parse_args()
    entries = discover(args.boards_dir)
    if args.names:
        for name in sorted({e["board"] for e in entries}):
            print(name)
    else:
        print(json.dumps({"include": entries}, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
