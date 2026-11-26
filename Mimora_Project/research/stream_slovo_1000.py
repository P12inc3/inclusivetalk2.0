import urllib.request
import ssl
import time
import re
import csv
import json
import pathlib
import math
from concurrent.futures import ThreadPoolExecutor

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

RAW = pathlib.Path('research/raw')
att_to_word = {}
att_to_meta = {}
with open(RAW / 'slovo_annotations.csv', encoding='utf-8') as f:
    for idx, r in enumerate(csv.DictReader(f, delimiter='\t')):
        uid = r['attachment_id']
        att_to_word[uid] = r['text']
        att_to_meta[uid] = {
            'row': idx,
            'width': int(float(r['width'])),
            'height': int(float(r['height'])),
            'length': int(float(r['length'])),
        }

url = 'https://rndml-team-cv.obs.ru-moscow-1.hc.sbercloud.ru/datasets/slovo/slovo_mediapipe.json'
START_BYTE = 955_000_000
END_BYTE = 1_258_257_324
OVERLAP = 524_288  # 512 KB overlap so no record is cut
NUM_CHUNKS = 8
chunk_size = (END_BYTE - START_BYTE) // NUM_CHUNKS

ranges = []
for i in range(NUM_CHUNKS):
    s = START_BYTE + i * chunk_size
    e = END_BYTE if i == NUM_CHUNKS - 1 else min(END_BYTE, s + chunk_size + OVERLAP)
    ranges.append((i, s, e))

# Also include the first 12 MB (rows 0..250) to make sure all 33 alphabet letters at the very start are included
ranges.insert(0, (-1, 0, 12_582_911))

def fetch_chunk(args):
    idx, s, e = args
    t0 = time.time()
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Range': f'bytes={s}-{e}'})
    with urllib.request.urlopen(req, context=ctx, timeout=90) as r:
        data = r.read().decode('utf-8', errors='ignore')
    print(f"  Chunk {idx}: {len(data)/1e6:.1f} MB in {time.time()-t0:.1f}s")
    return data

print("Streaming Slovo MediaPipe 3D hand landmarks in parallel...")
t_start = time.time()
with ThreadPoolExecutor(max_workers=4) as ex:
    chunks = list(ex.map(fetch_chunk, ranges))

uuid_re = re.compile(r'"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"\s*:\s*(\[.*?\])\s*(?=,\s*"[0-9a-f]{8}-|\}$)', re.DOTALL)

best_per_class = {}  # word -> (score, uid, frames)
total_parsed = 0

for data in chunks:
    for m in uuid_re.finditer(data):
        uid = m.group(1)
        w = att_to_word.get(uid)
        if not w or w == 'no_event':
            continue
        try:
            frames = json.loads(m.group(2))
        except Exception:
            continue
        if not frames:
            continue
        total_parsed += 1
        # Score by number of frames that actually have "hand 1" or "hand 2"
        valid_frames = [fr for fr in frames if isinstance(fr, dict) and ('hand 1' in fr or 'hand 2' in fr or 'left_hand' in fr or 'right_hand' in fr)]
        score = len(valid_frames)
        if score == 0:
            continue
        if w not in best_per_class or score > best_per_class[w][0]:
            best_per_class[w] = (score, uid, valid_frames)

print(f"Parsed {total_parsed} video landmark sequences in {time.time()-t_start:.1f}s, covering {len(best_per_class)} unique Slovo classes!")

# Save compact representation (5 key frames + trajectory summary per class)
out_data = {}
for w, (score, uid, vframes) in best_per_class.items():
    n = len(vframes)
    idxs = sorted(set([0, n // 4, n // 2, (3 * n) // 4, n - 1]))
    keyframes = [vframes[i] for i in idxs]
    # Also compute trajectory of wrist (landmark 0) across all valid frames
    h1_traj = []
    h2_traj = []
    two_hand_count = 0
    for fr in vframes:
        if 'hand 1' in fr and len(fr['hand 1']) >= 21:
            p0 = fr['hand 1'][0]
            h1_traj.append([round(p0['x'], 4), round(p0['y'], 4), round(p0['z'], 4)])
        if 'hand 2' in fr and len(fr['hand 2']) >= 21:
            p0 = fr['hand 2'][0]
            h2_traj.append([round(p0['x'], 4), round(p0['y'], 4), round(p0['z'], 4)])
        if 'hand 1' in fr and 'hand 2' in fr:
            two_hand_count += 1
    out_data[w] = {
        "attachment_id": uid,
        "num_valid_frames": n,
        "two_hand_ratio": round(two_hand_count / max(1, n), 3),
        "keyframes": keyframes,
        "h1_wrist_traj": h1_traj,
        "h2_wrist_traj": h2_traj,
    }

out_path = RAW / 'slovo_landmarks_1000.json'
out_path.write_text(json.dumps(out_data, ensure_ascii=False), encoding='utf-8')
print(f"Saved {out_path} ({out_path.stat().st_size / 1e6:.2f} MB) with {len(out_data)} classes!")
