#!/usr/bin/env python3
"""Create a new RKdev board package from boards/_template/v1.

Examples:
  python3 scripts/new-board.py --board ai-733 --name "AI733 RK3588 Board" \
      --compatible ai733,rk3588 --dts /path/to/rk3588-ai-733.dts
  python3 scripts/new-board.py --board my-board --name "My Board" --vendor myvendor
"""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "boards" / "_template" / "v1"
IDENT = re.compile(r"[a-z0-9][a-z0-9.-]{0,47}\Z")
COMPAT = re.compile(r"[a-zA-Z0-9_.-]+,[a-zA-Z0-9_.-]+\Z")


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_arg(value, sha):
    value = value.strip()
    if re.fullmatch(r"[a-f0-9]{64}", sha) is None:
        raise SystemExit(f"invalid sha256: {sha!r}")
    if value.startswith("https://"):
        return {"url": value, "sha256": sha}
    p = Path(value)
    if not p.is_file():
        raise SystemExit(f"firmware file not found: {p}")
    digest = sha256_file(p)
    if digest != sha:
        raise SystemExit(f"sha256 mismatch for {p}: {digest} != {sha}")
    return {"file": p.name, "sha256": sha}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--board", required=True, help="board directory name under boards/, e.g. ai-733")
    ap.add_argument("--revision", default="v1")
    ap.add_argument("--name", help="human readable board name (default: --board)")
    ap.add_argument("--compatible", help="DT compatible, e.g. ai733,rk3588")
    ap.add_argument("--vendor", default="custom", help="compatible vendor prefix when --compatible is omitted")
    ap.add_argument("--dts", type=Path, help="board DTS source to copy into the package")
    ap.add_argument("--uboot-overlay", type=Path, help="U-Boot dtsi overlay directory to copy")
    ap.add_argument("--rootfs-overlay", type=Path, help="extra rootfs overlay directory to merge")
    ap.add_argument("--ddr", help="DDR blob: local path or HTTPS URL (default: template)")
    ap.add_argument("--ddr-sha256", help="DDR blob sha256 (required with --ddr)")
    ap.add_argument("--bl31", help="BL31 blob: local path or HTTPS URL (default: template)")
    ap.add_argument("--bl31-sha256", help="BL31 blob sha256 (required with --bl31)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing board package")
    args = ap.parse_args()

    board = args.board
    if not IDENT.fullmatch(board) or not IDENT.fullmatch(args.revision):
        raise SystemExit("invalid --board or --revision (lowercase letters, digits, '-' and '.')")
    compatible = args.compatible or f"{args.vendor},{board}"
    if not COMPAT.fullmatch(compatible):
        raise SystemExit(f"invalid compatible: {compatible!r}")
    name = args.name or board
    dst = ROOT / "boards" / board / args.revision
    if dst.exists() and not args.force:
        raise SystemExit(f"board package already exists: {dst} (use --force to overwrite)")

    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(TEMPLATE, dst)

    old_dts = "rk3588-template-rk3588"
    new_dts = f"rk3588-{board}"
    for p in sorted(dst.rglob("*"), key=lambda x: len(x.parts), reverse=True):
        if p.is_dir():
            continue
        if old_dts in p.name:
            p.rename(p.with_name(p.name.replace(old_dts, new_dts)))
    for p in dst.rglob("*"):
        if p.is_file() and p.suffix in {".json", ".dts", ".dtsi", ".config", ".txt"}:
            s = p.read_text(encoding="utf-8")
            s = (s.replace("template-rk3588", board)
                  .replace("TEMPLATE-RK3588", name.upper().replace(" ", "-"))
                  .replace("vendor,template-rk3588", compatible)
                  .replace("TEMPLATE_REC", f"{board.upper().replace('-', '_')[:12]}_REC")
                  .replace("TEMPLATE_SYS", f"{board.upper().replace('-', '_')[:12]}_SYS"))
            p.write_text(s, encoding="utf-8")

    manifest = json.loads((dst / "board.json").read_text(encoding="utf-8"))
    manifest["board_id"] = board
    manifest["revision"] = args.revision
    manifest["name"] = name
    manifest["compatible"] = compatible
    for key, blob, sha in (("ddr", args.ddr, args.ddr_sha256),
                           ("bl31", args.bl31, args.bl31_sha256)):
        if blob:
            if not sha:
                raise SystemExit(f"--{key}-sha256 is required with --{key}")
            manifest["firmware"][key] = source_arg(blob, sha)
    if args.dts:
        shutil.copyfile(args.dts, dst / f"{new_dts}.dts")
    if args.uboot_overlay:
        target = dst / "uboot-overlay"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(args.uboot_overlay, target)
    if args.rootfs_overlay:
        for src_file in sorted(args.rootfs_overlay.rglob("*")):
            if src_file.is_file():
                rel = src_file.relative_to(args.rootfs_overlay)
                out = dst / "rootfs" / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src_file, out)
    net = dst / "rootfs" / "etc" / "rkdev-network.json"
    if net.is_file():
        data = json.loads(net.read_text(encoding="utf-8"))
        data["defaults"]["wifi"]["ssid"] = f"{name}-Recovery"
        net.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (dst / "board.json").write_text(
        json.dumps(manifest, sort_keys=True, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"created {dst}")

    rkdev = ROOT / ".rkdev" / "tools" / "rkdev.py"
    if not rkdev.is_file():
        rkdev = ROOT.parent / "RKdev" / "tools" / "rkdev.py"
    if rkdev.is_file():
        for profile in manifest["profiles"]:
            subprocess.run([sys.executable, str(rkdev), "lint", "--board", str(dst),
                            "--profile", profile], check=True)


if __name__ == "__main__":
    main()
