import urllib.request
import json
import pathlib
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

RAW = pathlib.Path('research/raw')
RAW.mkdir(parents=True, exist_ok=True)

def fetch_url(url, dest=None, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as r:
            data = r.read()
            if dest:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            return data
    except Exception as e:
        print(f"  [ERR] {url}: {e}")
        return None

repos = [
    "krslproject/FluentSigners-50",
    "plumiume/cslrtools-fluentsigners50",
    "plumiume/cslr-FluentSigners50TorchDataset",
    "Bekbo01/kazakh-text-to-gloss",
    "kurshakuz/krsl-recogniton",
    "zhannurkali/KazakhSL",
    "how2sign/how2sign-data",
    "how2sign/how2sign.github.io",
    "iamgarcia/msasl-video-downloader",
    "zrohyun/MS-ASL-Video-Dataset-Downloader",
    "ai-forever/Logos",
]

for repo in repos:
    info_data = fetch_url(f"https://api.github.com/repos/{repo}")
    if not info_data:
        continue
    info = json.loads(info_data.decode('utf-8', errors='ignore'))
    branch = info.get("default_branch", "main")
    lic = (info.get("license") or {}).get("spdx_id", "unknown")
    print(f"\n=== REPO: {repo} (branch={branch}, license={lic}) ===")
    tree_data = fetch_url(f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1")
    if not tree_data:
        continue
    tree = json.loads(tree_data.decode('utf-8', errors='ignore')).get("tree", [])
    for item in tree:
        if item.get("type") == "blob":
            p = item.get("path", "")
            sz = item.get("size", 0)
            if sz < 15_000_000 and any(p.endswith(ext) for ext in (".json", ".csv", ".tsv", ".txt", ".md", ".yaml", ".yml", ".py")):
                print(f"  {p} ({sz} bytes)")
