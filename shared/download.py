"""Fetch publicly accessible listing pages once, with a bounded request rate."""

import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

RAW = Path(__file__).resolve().parent / "data/raw"
RAW.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "AlgeriaTourismCatalog/1.0 (public tourism research)"}


def page(key, url):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", key):
        raise ValueError("Unexpected page identifier")
    path = RAW / (key + ".html")
    if not path.exists():
        time.sleep(0.85)
        response = requests.get(url, headers=HEADERS, timeout=(10, 28))
        response.raise_for_status()
        if response.status_code != 200 or not response.content:
            raise ValueError(f"No page at {url}")
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".html.part")
        temp.write_bytes(response.content)
        temp.replace(path)
    return BeautifulSoup(path.read_bytes(), "lxml", from_encoding="utf-8")
