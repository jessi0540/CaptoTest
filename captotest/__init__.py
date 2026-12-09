"""CaptoTest: evidencia local de pruebas."""

import subprocess
import sys
from pathlib import Path

__version__ = "1.0.0"


def build_commit():
    root = Path(__file__).resolve().parent.parent
    try:
        if getattr(sys, "frozen", False):
            return (root / "commit.txt").read_text(encoding="ascii").strip()
        if (root / ".git").exists():
            return subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root, text=True,
                stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            ).strip()
    except (OSError, subprocess.CalledProcessError):
        pass
    return "N/A"
