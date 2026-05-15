"""Convenience wrapper around app.ml.train so users can run `python -m scripts.train_models`."""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
runpy.run_module("app.ml.train", run_name="__main__")
