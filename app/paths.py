import sys
from pathlib import Path

BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def res_path(rel: str) -> Path:
    return BASE_DIR / rel