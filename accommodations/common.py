"""Local accommodation paths and shared helpers."""

from pathlib import Path

from shared.common import geography as geography
from shared.common import save as save

ROOT = Path(__file__).resolve().parent
RAW, OUT, REPORT = ROOT / "data/raw", ROOT / "exports", ROOT / "reports"
RAW.mkdir(parents=True, exist_ok=True)
