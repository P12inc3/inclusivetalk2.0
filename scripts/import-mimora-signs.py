#!/usr/bin/env python3
"""
Import the hand-written word signs from the Mimora project into
app/sign/lexicon.json.

Only Mimora's hand-authored core gestures (CORE_GESTURES and its ASL/KSL
overrides) are imported. Mimora's auto-generated signs (made from a hash of
the word) are deliberately left out: they are not real signs.

Usage:
    python3 scripts/import-mimora-signs.py /path/to/Mimora_Project
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'app' / 'sign' / 'lexicon.json'

HANDSHAPES = {
    'fist', 'flathand', 'finger2', 'finger23', 'finger23spread', 'finger2345',
    'pinch12', 'pinch12open', 'pinchall', 'ceeall', 'cee12',
}
SHAPE_MODS = {
    'thumboutmod', 'thumbacrossmod', 'thumbopenmod', 'fingerbendmod', 'fingerhookmod',
    'fingerstraightmod', 'indexfinger', 'middlefinger', 'ringfinger', 'pinky', 'thumb',
}
LOCATIONS = {
    'chest', 'forehead', 'chin', 'shoulders', 'cheek', 'lips', 'eyes', 'nose', 'ear', 'stomach',
    'neutralspace', 'headtop', 'palm', 'handback', 'fingertip', 'indexfinger', 'elbow', 'UpperArm',
    'elbowinside', 'thumbball', 'between', 'wristback', 'Upperarm',
}
# Inside a handshape (before the finger direction) these describe thumb contact, not a location.
CONTACT_MODS = {'fingertip', 'between'}
MOTIONS = {'swinging': 'swing', 'nodding': 'nod', 'twisting': 'twist', 'fingerplay': 'fingerplay',
           'wavy': 'wavy', 'wristpulse': 'pulse', 'nomotion': 'none'}
IGNORED = {'lrbeside', 'fast', 'slow', 'tense', 'cross', 'interlock'}


def parse_cfg(tags: list[str], i: int, stop: set[str]) -> tuple[dict, int]:
    """Handshape + modifiers + extended-finger direction + palm orientation."""
    cfg: dict = {'mods': []}
    while i < len(tags) and tags[i] not in stop:
        t = tags[i]
        if t in HANDSHAPES and 'hs' not in cfg:
            cfg['hs'] = t
        elif t in SHAPE_MODS or (t in CONTACT_MODS and 'ext' not in cfg):
            cfg['mods'].append(t)
        elif t.startswith('extfinger'):
            cfg['ext'] = t[len('extfinger'):]
        elif t.startswith('palm') and t != 'palm':
            cfg['palm'] = t[len('palm'):]
        else:
            break
        i += 1
    if not cfg['mods']:
        del cfg['mods']
    return cfg, i


def parse(raw: list[str]) -> dict:
    tags = [t[3:] if t.startswith('ham') else t for t in raw]
    sign: dict = {}
    i = 0
    if tags[i] == 'symmlr':
        sign['sym'] = True
        i += 1
    # Initial configuration: one hand, or two different hands in parbegin … plus … parend.
    if tags[i] == 'parbegin' and 'plus' in tags[i:tags.index('parend', i)]:
        sign['dom'], i = parse_cfg(tags, i + 1, {'plus'})
        sign['nd'], i = parse_cfg(tags, i + 1, {'parend'})
        i += 1
    else:
        sign['dom'], i = parse_cfg(tags, i, set())

    moves: list[dict] = []
    unknown: list[str] = []
    while i < len(tags):
        t = tags[i]
        if t in LOCATIONS and 'loc' not in sign and not moves:
            sign['loc'] = t
        elif t in ('touch', 'close'):
            sign['touch'] = True
        elif t.startswith('move'):
            moves.append({'k': 'move', 'd': t[4:]})
        elif t.startswith('arc'):
            if moves and moves[-1]['k'] == 'move':
                moves[-1]['arc'] = t[3:]
            else:
                moves.append({'k': 'arc', 'd': t[3:]})
        elif t.startswith('circle'):
            moves.append({'k': 'circle', 'd': t[6:]})
        elif t in MOTIONS:
            moves.append({'k': MOTIONS[t]})
        elif t == 'smallmod':
            sign['size'] = 's'
        elif t == 'largemod':
            sign['size'] = 'l'
        elif t == 'alternatingmotion':
            sign['alt'] = True
        elif t == 'repeatfromstart':
            sign['rep'] = 1
        elif t == 'repeatreverse':
            sign['rep'] = 2
        elif t == 'replace':
            to, i = parse_cfg(tags, i + 1, {'parend'})
            sign['to'] = to
            continue
        elif t in ('parbegin', 'parend') or t in IGNORED:
            pass
        else:
            unknown.append(t)
        i += 1
    if moves:
        sign['moves'] = moves
    sign.setdefault('loc', 'neutralspace')
    if unknown:
        sign['_unknown'] = unknown
    return sign


def literal(src: str, name: str):
    for node in ast.parse(src).body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(target, ast.Name) and target.id == name:
                return ast.literal_eval(node.value)
    raise KeyError(name)


def entry(raw: tuple) -> dict:
    sign = parse(raw[0])
    sign['desc'] = raw[1]
    nm = [x[2] for x in (raw[2] if len(raw) > 2 else []) if x[0] in ('hnm_head', 'hnm_eyebrows')]
    if nm:
        sign['nm'] = nm
    return sign


def main(mimora: Path) -> None:
    sys.path.insert(0, str(mimora / 'tools'))
    import sigml_library as lib  # noqa: E402

    catalogs = (mimora / 'tools' / 'build_catalogs.py').read_text(encoding='utf-8-sig')
    ru_words: dict[str, str] = literal(catalogs, 'RU_EXACT_CORE')
    en_words: dict[str, str] = literal(catalogs, 'EN_TO_CORE')
    kk_words: list[tuple[str, str, str]] = literal(catalogs, 'KK_CORE_WORDS')

    signs = {
        'rsl': {code: entry(v) for code, v in lib.CORE_GESTURES.items()},
        'ksl': {code: entry(v) for code, v in lib.KSL_CORE_OVERRIDES.items()},
        'asl': {code: entry(v) for code, v in lib.ASL_CORE_OVERRIDES.items()},
    }
    words = {
        'ru': {w: c for w, c in ru_words.items() if c in lib.CORE_GESTURES},
        'en': {w.replace('_', ' '): c for w, c in en_words.items() if c in lib.CORE_GESTURES},
        'kk': {},
    }
    for kk, ru, _cat in kk_words:
        code = ru_words.get(ru.lower().strip())
        if code in lib.CORE_GESTURES:
            words['kk'].setdefault(kk, code)

    unknown = sorted({t for lang in signs.values() for s in lang.values() for t in s.get('_unknown', [])})
    OUT.write_text(json.dumps({
        'source': 'Mimora hand-written core gestures (HamNoSys), imported by scripts/import-mimora-signs.py',
        'status': 'draft: not yet reviewed by native signers',
        'signs': signs,
        'words': words,
    }, ensure_ascii=False, separators=(',', ':')), encoding='utf8')
    print(f"signs: rsl {len(signs['rsl'])}, ksl overrides {len(signs['ksl'])}, asl overrides {len(signs['asl'])}")
    print(f"words: ru {len(words['ru'])}, kk {len(words['kk'])}, en {len(words['en'])}")
    print('unparsed tags:', unknown or 'none')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]).resolve())
