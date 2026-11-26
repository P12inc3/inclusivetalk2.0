"""Download 5 small ASL-LEX example videos (~1.7 MB total) from OSF and build the 5-sign video->motion->SiGML comparison dataset."""
import urllib.request, json, csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VID_DIR = ROOT / 'app' / 'public' / 'exp_videos'
VID_DIR.mkdir(parents=True, exist_ok=True)

SAMPLES = [
    ('tree', 'TREE.webm', 'https://osf.io/download/w5hgy/'),
    ('book', 'BOOK.webm', 'https://osf.io/download/pr4xh/'),
    ('accept', 'ACCEPT.webm', 'https://osf.io/download/2wtev/'),
    ('a_little_bit', 'A_LITTLE_BIT.webm', 'https://osf.io/download/5ea4v/'),
    ('5_dollars', '5_DOLLARS.webm', 'https://osf.io/download/3ms79/'),
]

UA = {'User-Agent': 'Mozilla/5.0'}
for eid, fname, url in SAMPLES:
    out = VID_DIR / fname
    if not out.exists() or out.stat().st_size < 1000:
        req = urllib.request.Request(url, headers=UA)
        data = urllib.request.urlopen(req, timeout=30).read()
        out.write_bytes(data)
    print(eid, fname, out.stat().st_size, 'bytes')
