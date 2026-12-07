#!/usr/bin/env python3
"""Reject SDK/runtime ELF files requiring glibc newer than Ubuntu 22.04."""

import re
import subprocess
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 2:
        raise SystemExit(f"usage: {sys.argv[0]} <root> [<root> ...]")
    checked = 0
    failures = []
    for argument in sys.argv[1:]:
        root = Path(argument)
        if not root.is_dir():
            raise SystemExit(f"missing archive root: {root}")
        root_count = 0
        for path in sorted(root.rglob("*")):
            if path.is_symlink() or not path.is_file():
                continue
            with path.open("rb") as binary:
                if binary.read(4) != b"\x7fELF":
                    continue
            result = subprocess.run(
                ["readelf", "--wide", "--version-info", str(path)],
                check=True,
                capture_output=True,
                text=True,
            )
            versions = re.findall(r"Name: GLIBC_([0-9]+(?:\.[0-9]+)+)", result.stdout)
            maximum = max(
                versions,
                key=lambda value: tuple(map(int, value.split("."))),
                default="0.0",
            )
            print(f"{path}: GLIBC_{maximum}")
            if tuple(map(int, maximum.split("."))) > (2, 35):
                failures.append(str(path))
            checked += 1
            root_count += 1
        if not root_count:
            raise SystemExit(f"no ELF files found in {root}")
    if failures:
        raise SystemExit("glibc 2.35 baseline exceeded: " + ", ".join(failures))
    print(f"Checked {checked} ELF files against the glibc 2.35 baseline")


if __name__ == "__main__":
    main()
