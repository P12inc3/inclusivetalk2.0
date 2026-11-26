import urllib.request
import json
import pathlib
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

RAW = pathlib.Path('research/raw')
RAW.mkdir(parents=True, exist_ok=True)

def fetch_url(url, dest=None, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as r:
            data = r.read()
            if dest:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                print(f"  [SAVED] {dest} ({len(data)} bytes)")
            return data
    except Exception as e:
        print(f"  [ERR] {url}: {e}")
        return None

# 1. FluentSigners-50 (KRSL)
fetch_url("https://raw.githubusercontent.com/krslproject/FluentSigners-50/main/gloss_annotation.csv", RAW / "fluentsigners50" / "gloss_annotation.csv")
fetch_url("https://raw.githubusercontent.com/krslproject/FluentSigners-50/main/russian_translation.csv", RAW / "fluentsigners50" / "russian_translation.csv")
fetch_url("https://raw.githubusercontent.com/plumiume/cslrtools-fluentsigners50/main/README.md", RAW / "fluentsigners50" / "cslrtools_README.md")

# 2. Kazakh Text-to-Gloss (Bekbo01/kazakh-text-to-gloss, Apache-2.0)
fetch_url("https://raw.githubusercontent.com/Bekbo01/kazakh-text-to-gloss/main/README.md", RAW / "ksl_gloss" / "README.md")
fetch_url("https://raw.githubusercontent.com/Bekbo01/kazakh-text-to-gloss/main/gloss_pairs.json", RAW / "ksl_gloss" / "gloss_pairs.json")

# 3. KRSL Recognition (kurshakuz/krsl-recogniton, Apache-2.0)
fetch_url("https://raw.githubusercontent.com/kurshakuz/krsl-recogniton/master/README.md", RAW / "krsl" / "README.md")
fetch_url("https://raw.githubusercontent.com/kurshakuz/krsl-recogniton/master/sign-prediction/label.txt", RAW / "krsl" / "label.txt")
fetch_url("https://raw.githubusercontent.com/kurshakuz/krsl-recogniton/master/sign-prediction/labels_phrases.txt", RAW / "krsl" / "labels_phrases.txt")
fetch_url("https://raw.githubusercontent.com/kurshakuz/krsl-recogniton/master/sign-prediction/parse.py", RAW / "krsl" / "parse.py")
# Sample real landmark trajectories from KRSL
for sample_sign in ["gde/P1-gde1.txt", "kak/P1-kak1.txt", "kto/P1-kto1.txt", "kuda/P1-kuda1.txt", "skolko/P1-skolko1.txt", "what/P1-what1.txt", "zachem/P1-zachem1.txt"]:
    url = f"https://raw.githubusercontent.com/kurshakuz/krsl-recogniton/master/sign-prediction/V2-videos-5signers-isolated-signs-out/Absolute/{sample_sign}"
    fetch_url(url, RAW / "krsl" / "samples" / sample_sign.replace("/", "_"))

# 4. MS-ASL
fetch_url("https://raw.githubusercontent.com/iamgarcia/msasl-video-downloader/master/MSASL_classes.json", RAW / "msasl" / "MSASL_classes.json")
fetch_url("https://raw.githubusercontent.com/iamgarcia/msasl-video-downloader/master/MSASL_test.json", RAW / "msasl" / "MSASL_test.json")
fetch_url("https://raw.githubusercontent.com/iamgarcia/msasl-video-downloader/master/README.md", RAW / "msasl" / "README.md")

# Search for MSASL_synonym.json, MSASL_val.json, MSASL_train.json and How2Sign files
for repo in ["ezgigungor/Sign-Language-Recognition", "imatge-upc/slt_how2sign_wicv2023", "how2sign/how2sign.github.io"]:
    info_data = fetch_url(f"https://api.github.com/repos/{repo}")
    if info_data:
        info = json.loads(info_data.decode('utf-8', errors='ignore'))
        branch = info.get("default_branch", "main")
        tree_data = fetch_url(f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1")
        if tree_data:
            tree = json.loads(tree_data.decode('utf-8', errors='ignore')).get("tree", [])
            print(f"\n=== {repo} ===")
            for it in tree:
                if it.get("type") == "blob" and it.get("size", 0) < 15_000_000:
                    p = it.get("path", "")
                    if any(p.endswith(ext) for ext in (".json", ".csv", ".tsv", ".txt", ".md", ".html")):
                        print(f"  {p} ({it.get('size')} bytes)")
