"""Shared paths for the catalogue, independent of the working directory."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"
DATA = ROOT / "data"
RAW = DATA / "raw"
OUT = ROOT / "exports"
REPORT = ROOT / "reports"
