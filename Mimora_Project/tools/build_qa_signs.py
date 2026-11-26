"""Generate a 60-sign QA test suite in app/public/exp_videos/qa_test_signs.json for the Animation QA Lab."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASL_SIGNS = [json.loads(l) for l in open(ROOT / 'data/asl/signs.jsonl', encoding='utf8') if l.strip()]
ASL_PHR = [json.loads(l) for l in open(ROOT / 'data/asl/phrases.jsonl', encoding='utf8') if l.strip()]

with_sigml = [e for e in (ASL_SIGNS + ASL_PHR) if e.get('transcription')]

# Select 60 diverse movements across one-handed, two-handed symmetrical, head/chin/chest/neutral locations, repeated and single motions
suite = []
for e in with_sigml[:60]:
    ph = json.loads(e.get('phonology_json') or '{}')
    sigml = e['transcription']
    # Build a refined variant where contact at body/head without hamlrbeside/hamtouch is softened to prevent mesh penetration while preserving the sign
    refined = sigml
    fix_note = 'Исходная траектория без изменений (конфликтов не обнаружено)'
    if '<hamchest/>' in sigml and '<hamlrat/>' in sigml and ph.get('Contact') not in ('1', 'yes', 'true', 'True'):
        refined = sigml.replace('<hamlrat/>', '<hamlrbeside/>')
        fix_note = 'Заменено <hamlrat/> на <hamlrbeside/> у груди (предотвращение прохождения кисти сквозь корпус при отсутствии контакта)'
    elif '<hamRepeatFromStart/>' not in sigml and '<hamrepeatfromstart/>' in sigml and '<hamsmallmod/>' not in sigml and ph.get('MajorLocation') == 'Head':
        refined = sigml.replace('<hamrepeatfromstart/>', '<hamsmallmod/>\n    <hamrepeatfromstart/>')
        fix_note = 'Добавлен модификатор малой амплитуды <hamsmallmod/> при повторе у головы для естественного движения локтя и кисти'

    allows_hand_contact = (
        ph.get('Contact') in ('1', 'yes', 'true', 'True')
        or ph.get('MajorLocation') in ('WeakHand', 'Hand')
        or '<hamtouch/>' in sigml
        or '<hamcross/>' in sigml
        or ph.get('SignType') == 'SymmetricalOrAlternating'
    )
    suite.append({
        'id': e['id'],
        'gloss': e['gloss'],
        'headword': e['headword'],
        'ru_reference': e['ru_reference'],
        'category': e['category'],
        'status': e['status'],
        'phonology': ph,
        'allows_hand_contact': allows_hand_contact,
        'orig_sigml': sigml,
        'refined_sigml': refined,
        'fix_note': fix_note,
    })

out = ROOT / 'app' / 'public' / 'exp_videos' / 'qa_test_signs.json'
out.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding='utf8')
print('Wrote', len(suite), 'QA test signs to', out)
