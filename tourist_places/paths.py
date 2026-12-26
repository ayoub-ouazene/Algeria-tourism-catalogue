"""Shared paths for the catalogue, independent of the working directory."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config"
DATA = ROOT / "data"
RAW = DATA / "raw"
OUT = ROOT / "exports"
REPORT = ROOT / "reports"
