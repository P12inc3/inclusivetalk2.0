import urllib.request
import ssl
import time
import re
import csv
import json
import pathlib

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

RAW = pathlib.Path('research/raw')
att_to_word = {}
att_to_idx = {}
with open(RAW / 'slovo_annotations.csv', encoding='utf-8') as f:
    for idx, r in enumerate(csv.DictReader(f, delimiter='\t')):
        att_to_word[r['attachment_id']] = r['text']
        att_to_idx[r['attachment_id']] = idx

url = 'https://rndml-team-cv.obs.ru-moscow-1.hc.sbercloud.ru/datasets/slovo/slovo_mediapipe.json'
TOTAL_SIZE = 1258257325

# Let's sample 25 chunks of 10 MB across the entire 1.25 GB file (or stream in 64 MB chunks) to get all 1000 classes!
# Wait: at 10 MB/s, streaming the whole 1.25 GB or 25 chunks of 16 MB:
# Wait why did 552 videos only have 122 classes? Let's check what words those 552 videos were!
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Range': 'bytes=0-4194303'})
with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
    data = r.read().decode('utf-8', errors='ignore')
uids = re.findall(r'"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"\s*:', data)
print("First 20 UIDs row indices in annotations.csv:", [(u[:8], att_to_idx.get(u), att_to_word.get(u)) for u in uids[:20]])
