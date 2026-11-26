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
with open(RAW / 'slovo_annotations.csv', encoding='utf-8') as f:
    for r in csv.DictReader(f, delimiter='\t'):
        att_to_word[r['attachment_id']] = r['text']

print("Total Slovo annotations:", len(att_to_word), "unique classes:", len(set(att_to_word.values())))

# Let's check Content-Length of slovo_mediapipe.json and stream chunks until we cover all 1000 classes!
url = 'https://rndml-team-cv.obs.ru-moscow-1.hc.sbercloud.ru/datasets/slovo/slovo_mediapipe.json'
t0 = time.time()
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Range': 'bytes=0-31457279'}) # 30 MB
with urllib.request.urlopen(req, context=ctx, timeout=45) as r:
    content_range = r.headers.get('Content-Range', '')
    data = r.read().decode('utf-8', errors='ignore')
dt = time.time() - t0
print(f"Content-Range: {content_range}, fetched {len(data)} bytes in {dt:.2f}s")

# Parse each entry: "uuid": [...]
uuid_re = re.compile(r'"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"\s*:\s*(\[.*?\])\s*(?=,\s*"[0-9a-f]{8}-|\}$)', re.DOTALL)
class_samples = {}
count = 0
for m in uuid_re.finditer(data):
    uid = m.group(1)
    w = att_to_word.get(uid)
    if not w:
        continue
    count += 1
    if w not in class_samples:
        try:
            frames = json.loads(m.group(2))
            if frames and len(frames) >= 5:
                class_samples[w] = {"attachment_id": uid, "frames": frames}
        except Exception:
            pass

print(f"Parsed {count} video landmark sequences, covering {len(class_samples)} / 1001 unique Slovo classes!")
