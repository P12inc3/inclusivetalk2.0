import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import numbers_library as NUM
import sigml_library as LIB

out_data = {'rsl': [], 'ksl': [], 'asl': []}

for n in range(0, 101):
    # RSL
    r_tags, r_desc = NUM.get_rsl_number(n)
    r_sig = LIB.tags_to_sigml(f'ЧИСЛО-{n}', r_tags)
    out_data['rsl'].append({
        'number': n,
        'digit': str(n),
        'word': NUM.get_num_name(n, 'ru'),
        'desc': r_desc,
        'sigml': r_sig
    })

    # KSL
    k_tags, k_desc = NUM.get_ksl_number(n)
    k_sig = LIB.tags_to_sigml(f'САН-{n}', k_tags)
    out_data['ksl'].append({
        'number': n,
        'digit': str(n),
        'word': NUM.get_num_name(n, 'kk'),
        'desc': k_desc,
        'sigml': k_sig
    })

    # ASL
    a_tags, a_desc = NUM.get_asl_number(n)
    a_sig = LIB.tags_to_sigml(f'NUM-{n}', a_tags)
    out_data['asl'].append({
        'number': n,
        'digit': str(n),
        'word': NUM.get_num_name(n, 'en'),
        'desc': a_desc,
        'sigml': a_sig
    })

out_file = ROOT / 'app' / 'public' / 'cwa' / 'sigml' / 'numbers.json'
out_file.write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding='utf-8')
print(f"Generated {out_file} with {len(out_data['rsl'])} numbers for RSL, KSL, and ASL!")
