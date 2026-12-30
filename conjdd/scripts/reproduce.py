"""Stable entry point; delegates to the frozen study driver without changing results."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("reproduce_ieee_revision6.py")), run_name="__main__")
