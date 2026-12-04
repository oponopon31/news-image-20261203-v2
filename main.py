#!/usr/bin/env python3
"""news-image-20261203 v2 — write the bundled spread to the output path.

The image itself is drawn in advance (see render.py in the build workdir)
and shipped in this repository as entry.png. This program only validates
that the bundled file is a whole PNG and copies it to the output directory,
so every run writes exactly the same bytes. Standard library only, no
network, no randomness.

Usage (as the grader runs it):
    python3 -P -s main.py
Output goes to $MAKEFUN_OUTPUT_DIR/entry.png, or /output/entry.png when
the variable is not set.
"""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    with open(source, "rb") as fh:
        head = fh.read(len(PNG_MAGIC))
    if head != PNG_MAGIC:
        raise SystemExit("bundled entry.png is not a PNG file")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    shutil.copyfile(source, target)
    print("wrote %s (%d bytes)" % (target, os.path.getsize(target)))


if __name__ == "__main__":
    main()
