"""Entrypoint for the Astral Age Sprint entry (V2 — "Astral Dawn").

Copies the pre-made still sheet (keyframes.jpg) next to this file to
the make.fun output directory as entry.png and prints its path.

Pure standard library, no arguments needed, works from any directory.

V2 changes vs V1: the sheet is regenerated from eight new stills —
close-up traveller opening with a glowing sigil, one distinct palette
per shot, a chrome-sun retro-grid scene, and the brightest shot at
the climax before a bookend closing on the same cliff.
"""

import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    shutil.copyfile(os.path.join(here, "keyframes.jpg"), out)
    print(out)


if __name__ == "__main__":
    main()
