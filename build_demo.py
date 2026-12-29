"""Regenerate the public example without storing any raw traffic logs."""
import io
import subprocess
import sys
from pathlib import Path
from tracefold import analyze, load, render

root = Path(__file__).parent
csv_text = subprocess.check_output([sys.executable, str(root / "example.py")], text=True)
report = analyze(load(io.StringIO(csv_text)))
report["synthetic"] = True
(root / "index.html").write_text(render(report), encoding="utf-8", newline="\n")
