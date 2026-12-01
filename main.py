
"""
Modern File Toolkit - entry point.

Run with:  python main.py
(after installing dependencies:  pip install -r requirements.txt)
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Populate the tool registry before the GUI reads it.
from core import tools_setup  # noqa: F401  (import triggers registration)
from gui.app import run

if __name__ == "__main__":
    run()
