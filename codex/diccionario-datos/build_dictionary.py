"""Compatibility entry point; rebuilds both Codex data artifacts."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).resolve().parents[1] / "build_codex_data.py"), run_name="__main__")
