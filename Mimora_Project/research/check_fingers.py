"""Inspect finger bones, joints, and nonmanual morphs across all 5 CWASA avatars (anna, marc, francoise, luna, siggi),
and list all finger/hand/nonmanual tags supported by CWASA in allcsa.js."""
import zipfile, re, xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AV_DIR = ROOT / 'app' / 'public' / 'cwa' / 'avatars'

for jar_path in sorted(AV_DIR.glob('*.jar')):
    av = jar_path.stem
    with zipfile.ZipFile(jar_path, 'r') as z:
        asd_xml = z.read(f'{av}/asd.xml').decode('utf8', 'replace')
        nm_xml = z.read(f'{av}/nonmanuals.xml').decode('utf8', 'replace')
        cfg_xml = z.read(f'{av}/config.xml').decode('utf8', 'replace')
    joints = re.findall(r'<joint\s+name="([^"]+)"', asd_xml)
    finger_joints = [j for j in joints if any(k in j.upper() for k in ('THUMB', 'INDEX', 'MIDDLE', 'RING', 'PINKY', 'FING', 'LTH', 'RTH', 'LIN', 'RIN', 'LMI', 'RMI', 'LRI', 'RRI', 'LPI', 'RPI', 'HAND', 'WRIST', 'WRIS', 'ELB', 'SHL', 'NECK', 'HEAD'))]
    morphs = re.findall(r'name="([^"]+)"', nm_xml)
    print(f'=== {av.upper()} === total joints: {len(joints)} | all joints: {joints}')
    print(f'   nonmanuals entries: {len(morphs)} sample: {morphs[:15]}')

# Also inspect allcsa.js for bone 4CC names and tokenNameMap
allcsa = (ROOT / 'app' / 'public' / 'cwa' / 'allcsa.js').read_text(encoding='utf8', errors='replace')
bones_4cc = set(re.findall(r'"([LR][A-Z0-9]{3}|ROOT|SPIN|NECK|HEAD|PELV|CLAV)"', allcsa))
print('4CC bone codes in allcsa.js:', sorted(bones_4cc))
hns_tags = re.findall(r'"(ham[a-z0-9_]+)"\s*:', allcsa)
print('Total ham* tags in allcsa.js:', len(set(hns_tags)))
print('Finger-specific ham* tags:', sorted(t for t in set(hns_tags) if any(k in t for k in ('finger', 'thumb', 'pinch', 'cee', 'fist', 'flat', 'index', 'middle', 'ring', 'pinky', 'bend', 'hook', 'straight', 'spread', 'palm', 'ext', 'rot', 'twist', 'touch', 'cross', 'interlock'))))
