#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from controller.app import run

if __name__ == "__main__":
    sys.exit(run())
