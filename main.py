"""Entrypoint for the Astral Age Sprint entry.

Copies the pre-made still sheet (keyframes.jpg) next to this file to
the make.fun output directory as entry.png and prints its path.

Pure standard library, no arguments needed, works from any directory.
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
