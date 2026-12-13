#!/usr/bin/env python3
import os
import sys

script = os.path.realpath(__file__)
base = os.path.dirname(script)
candidates = [
    os.path.join(base, "src"),
    os.path.join(os.path.expanduser("~/.local/share/makki-tweaks"), "src"),
    os.path.join("/usr/share/makki-tweaks", "src"),
]
for path in candidates:
    if os.path.isdir(path) and path not in sys.path:
        sys.path.insert(0, path)
        break

from controller.app import run

if __name__ == "__main__":
    sys.exit(run())
