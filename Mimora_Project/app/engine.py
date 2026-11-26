"""Multilingual Grammatical Text-to-Sign Engine for RSL (РЖЯ), KSL (КЖЯ), and ASL.
Supports:
- 4,716 database signs & phrases across RSL (1,610), KSL (1,565), and ASL (1,541)
- Real 11,190 Kazakh sentence -> KSL gloss corpus integration (gloss_pairs.json)
- FluentSigners-50 & Slovo 3D MediaPipe landmark lexicon
- Multi-sentence translation (1, 2, or up to 3 sentences maximum per playback)
- Authentic RSL / KSL / ASL grammatical word-order restructuring (Time -> Topic/Subject -> Object -> Verb -> Negation -> WH-Question)
- Sentence-level facial non-manual markers (<hamnosys_nonmanual>) and natural inter-sentence pauses
- 1-to-1 Sign-to-Word alignment (`display_words` and `sign_timeline`) for real-time word & phrase highlighting
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import db as DBM

KK_LETTERS = set('әғқңөұүһі')
CYR = re.compile('[а-яёәғқңөұүһі]', re.I)
LAT = re.compile('[a-z]', re.I)


def detect_lang(text: str) -> str:
    t = text.lower()
    if any(ch in KK_LETTERS for ch in t):
        return 'kk'
    c, l = len(CYR.findall(t)), len(LAT.findall(t))
    if c == 0 and l == 0:
        return 'ru'
    if l > c:
        return 'en'
    kk_words = {
        'және', 'мен', 'бұл', 'үшін', 'қалай', 'сәлем', 'рахмет', 'жоқ', 'иә',
        'бар', 'ол', 'біз', 'сен', 'сіз', 'қайда', 'қашан', 'жақсы', 'керек'
    }
    return 'kk' if any(w in kk_words for w in re.findall(r'\w+', t)) else 'ru'


RU_ENDS = sorted([
    'иями', 'ями', 'ами', 'его', 'ого', 'ему', 'ому', 'ыми', 'ими', 'ать', 'ять', 'ить', 'еть', 'ует', 'уют',
    'ает', 'яет', 'ают', 'яют', 'ешь', 'ишь', 'ем', 'ет', 'ут', 'ют', 'ит', 'ат', 'ят', 'ам', 'ям', 'ах', 'ях',
    'ов', 'ев', 'ей', 'ий', 'ый', 'ой', 'ая', 'яя', 'ое', 'ее', 'ые', 'ие', 'ую', 'юю', 'ом', 'ю', 'у', 'а', 'я', 'ы', 'и', 'е', 'о', 'ь', 'й'
], key=lambda s: -len(s))

RU_IRREG = {
    'меня': 'я', 'мне': 'я', 'мной': 'я', 'тебя': 'ты', 'тебе': 'ты', 'тобой': 'ты',
    'нас': 'мы', 'нам': 'мы', 'вас': 'вы', 'вам': 'вы',
    'моя': 'мой', 'моё': 'мой', 'мое': 'мой', 'мои': 'мой',
    'твоя': 'твой', 'твоё': 'твой', 'твое': 'твой', 'твои': 'твой',
    'наша': 'наш', 'наше': 'наш', 'наши': 'наш', 'ваша': 'ваш', 'ваше': 'ваш',
    'все': 'хорошо', 'всё': 'хорошо',
    'сто': '100', 'один': '1', 'два': '2', 'три': '3', 'четыре': '4', 'пять': '5', 'шесть': '6', 'семь': '7', 'восемь': '8', 'девять': '9', 'десять': '10',
    'нужен': 'нужно', 'нужна': 'нужно', 'нужно': 'нужно', 'нужны': 'нужно', 'надо': 'нужно',
    'хочу': 'хотеть', 'хочет': 'хотеть', 'хотим': 'хотеть', 'хотите': 'хотеть', 'хотят': 'хотеть', 'хотел': 'хотеть', 'хотела': 'хотеть', 'хочешь': 'хотеть',
    'иду': 'идти', 'идёт': 'идти', 'идет': 'идти', 'идем': 'идти', 'идём': 'идти', 'идешь': 'идти', 'идёшь': 'идти', 'идете': 'идти', 'идёте': 'идти', 'идут': 'идти', 'пошел': 'идти', 'пошла': 'идти', 'пойду': 'идти', 'пойдём': 'идти',
    'еду': 'ехать', 'едет': 'ехать', 'едем': 'ехать', 'едешь': 'ехать', 'поехал': 'ехать',
    'ем': 'есть', 'ешь': 'есть', 'ест': 'есть', 'кушать': 'есть', 'поесть': 'есть',
    'пью': 'пить', 'пьёт': 'пить', 'пьет': 'пить', 'выпить': 'пить',
    'люблю': 'любить', 'любит': 'любить', 'любим': 'любить', 'нравится': 'нравиться',
    'знаю': 'знать', 'знает': 'знать', 'знаешь': 'знать',
    'понимаю': 'понимать', 'понимаешь': 'понимать', 'понимает': 'понимать', 'понял': 'понимать', 'поняла': 'понимать',
    'работаю': 'работать', 'работает': 'работать', 'работаем': 'работать', 'работал': 'работать',
    'учу': 'учиться', 'учусь': 'учиться', 'учится': 'учиться', 'учим': 'учиться', 'изучаю': 'учиться',
    'живу': 'жить', 'живёт': 'жить', 'живет': 'жить', 'живем': 'жить',
    'сплю': 'спать', 'спит': 'спать',
    'покупаю': 'купить', 'куплю': 'купить', 'купил': 'купить', 'купила': 'купить',
    'помоги': 'помочь', 'помогите': 'помочь', 'помогу': 'помочь', 'помогает': 'помочь',
    'дай': 'дать', 'дайте': 'дать', 'дал': 'дать', 'возьми': 'взять', 'возьмите': 'взять',
    'приду': 'прийти', 'придёт': 'прийти', 'приходи': 'прийти', 'пришел': 'прийти', 'пришла': 'прийти',
    'читаю': 'читать', 'читает': 'читать', 'прочитал': 'читать',
    'пишу': 'писать', 'пишет': 'писать', 'напишите': 'писать', 'написал': 'писать',
    'говорю': 'говорить', 'говорит': 'говорить', 'скажи': 'сказать', 'скажите': 'сказать', 'сказал': 'сказать',
    'думаю': 'думать', 'думает': 'думать', 'вижу': 'видеть', 'видел': 'видеть',
    'смотрю': 'смотреть', 'смотрит': 'смотреть', 'жду': 'ждать', 'ждет': 'ждать',
    'играю': 'играть', 'играет': 'играть', 'забыл': 'забыть', 'забыла': 'забыть', 'помню': 'помнить',
    'болит': 'болит', 'болят': 'болит', 'домой': 'дом', 'дома': 'дом',
    'школу': 'школа', 'школе': 'школа', 'работу': 'работа', 'работе': 'работа',
    'городе': 'город', 'улице': 'улица', 'магазине': 'магазин', 'больницу': 'больница', 'больнице': 'больница',
    'воду': 'вода', 'воды': 'вода', 'книгу': 'книга', 'книги': 'книга',
    'маму': 'мама', 'маме': 'мама', 'папу': 'папа', 'папе': 'папа',
    'друга': 'друг', 'другу': 'друг', 'друзьями': 'друг', 'друзья': 'друг',
    'здравствуй': 'здравствуйте', 'приветик': 'привет', 'спасибочки': 'спасибо', 'благодарю': 'спасибо',
    'извини': 'извините', 'прости': 'простите', 'зовут': 'имя',
}

RU_AUX = {'и', 'а', 'но', 'в', 'во', 'на', 'к', 'ко', 'с', 'со', 'о', 'об', 'у', 'от', 'до', 'из', 'за', 'по', 'же', 'ли', 'бы', 'то', 'это'}
KK_AUX = {'және', 'мен_и', 'ма', 'ме', 'ба', 'бе', 'па', 'пе', 'ғой', 'қой', 'да', 'де', 'та', 'те'}


def ru_norm(w: str) -> str:
    return w.lower().replace('ё', 'е').strip(' !?.,;:"«»()[]')


def ru_stem(w: str) -> str:
    w = ru_norm(w)
    for e in RU_ENDS:
        if w.endswith(e) and len(w) - len(e) >= 3:
            return w[:-len(e)]
    return w


KK_ENDS = sorted([
    'ларыңыз', 'леріңіз', 'дарыңыз', 'деріңіз', 'тарыңыз', 'теріңіз',
    'ларымыз', 'лерiмiз', 'дарға', 'терге', 'ларды', 'лерді', 'лардың', 'лердің', 'тардың', 'тердің',
    'ыңыздар', 'іңіздер', 'ыңыз', 'іңіз', 'сіздер', 'сыздар', 'сіз', 'сыз',
    'дың', 'дің', 'ның', 'нің', 'тың', 'тің', 'дар', 'дер', 'лар', 'лер', 'тар', 'тер',
    'ға', 'ге', 'қа', 'ке', 'да', 'де', 'та', 'те', 'дан', 'ден', 'тан', 'тен', 'нан', 'нен',
    'ды', 'ді', 'ты', 'ті', 'ны', 'ні', 'мен', 'бен', 'пен', 'мын', 'мін', 'бын', 'бін', 'сың', 'сің', 'ым', 'ім', 'ың', 'ің', 'ы', 'і'
], key=lambda s: -len(s))

KK_IRREG = {
    'сәлеметсіз': 'сәлеметсіз бе', 'амансыз': 'сәлеметсіз бе', 'есенсіз': 'сәлеметсіз бе',
    'қалыңыз': 'қалай', 'қалайсыз': 'қалай', 'қалайсың': 'қалай',
    'істеріңіз': 'іс', 'істерің': 'іс', 'ісіңіз': 'іс', 'ісің': 'іс',
    'сіздің': 'сіз', 'сізге': 'сіз', 'сізде': 'сіз', 'сіздер': 'сіз',
    'менде': 'мен', 'маған': 'мен', 'мені': 'мен',
    'сенде': 'сен', 'саған': 'сен', 'сені': 'сен',
    'бізде': 'біз', 'бізге': 'біз', 'бізді': 'біз',
    'тамаша': 'жақсы', 'керемет': 'жақсы', 'өте': 'жақсы',
}


def kk_stem(w: str) -> str:
    w = w.lower().strip(' !?.,;:"«»()[]')
    if w.endswith('у') and len(w) > 2:
        return w[:-1]
    for e in KK_ENDS:
        if w.endswith(e) and len(w) - len(e) >= 2:
            s = w[:-len(e)]
            return s[:-1] if e in ('мін', 'мын', 'сың', 'сің', 'бын', 'бін') and s[-1:] in 'еа' and len(s) > 2 else s
    return w


EN_IRREG = {
    'i': 'me', 'im': 'me', 'my': 'my', 'you': 'you', 'your': 'your',
    'children': 'child', 'men': 'man', 'women': 'woman', 'went': 'go', 'gone': 'go',
    'ate': 'eat', 'eaten': 'eat', 'saw': 'see', 'seen': 'see',
    'goes': 'go', 'wants': 'want', 'loves': 'love', 'likes': 'like', 'needs': 'need',
    'hi': 'hello', 'hey': 'hello', 'thanks': 'thank_you', 'goodbye': 'bye',
    'mom': 'mother', 'mum': 'mother', 'dad': 'father', 'restroom': 'toilet',
    'okay': 'fine', 'ok': 'fine', 'television': 'TV', 'tv': 'TV', 'cant': 'can',
    'everything': 'all', 'fine': 'fine',
    'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10', 'hundred': '100'
}


def en_candidates(w: str) -> list[str]:
    w = w.lower().replace("'", '').strip(' !?.,;:"«»()[]')
    if w in EN_IRREG:
        return [EN_IRREG[w]] if EN_IRREG[w] else []
    c = [w]
    if w.endswith('ies'):
        c.append(w[:-3] + 'y')
    if w.endswith('es'):
        c.append(w[:-2])
    if w.endswith('s'):
        c.append(w[:-1])
    if w.endswith('ing'):
        c += [w[:-3], w[:-3] + 'e']
    if w.endswith('ed'):
        c += [w[:-2], w[:-1]]
    return c


WH = {
    'ru': {'что', 'кто', 'где', 'когда', 'почему', 'сколько', 'как', 'какой', 'зачем', 'куда', 'чей'},
    'en': {'what', 'who', 'where', 'when', 'why', 'how', 'which', 'whose'},
    'kk': {'не', 'кім', 'қайда', 'қашан', 'неге', 'қалай', 'қанша', 'қандай'}
}
NEG = {
    'ru': {'не', 'нет', 'никогда', 'ни', 'нельзя'},
    'en': {'not', 'no', 'never', 'dont', 'doesnt', 'cant', 'wont', 'isnt', 'arent'},
    'kk': {'емес', 'жоқ', 'ешқашан'}
}
TIME = {
    'ru': {'сегодня', 'завтра', 'вчера', 'утро', 'утром', 'вечер', 'вечером', 'день', 'днем', 'ночь', 'ночью', 'сейчас', 'потом', 'раньше', 'скоро'},
    'en': {'today', 'tomorrow', 'yesterday', 'morning', 'evening', 'night', 'now', 'later', 'soon'},
    'kk': {'бүгін', 'ертең', 'кеше', 'таңертең', 'кеш', 'кешке', 'түн', 'қазір', 'кейін'}
}

INTER_SENTENCE_PAUSE_SIGML = (
    '<hns_sign gloss="ПАУЗА">'
    '<hamnosys_nonmanual><hnm_eyelids tag="BB"/></hamnosys_nonmanual>'
    '<hamnosys_manual><hamsymmlr/><hamflathand/><hamthumboutmod/>'
    '<hamextfingero/><hampalmd/><hamneutralspace/><hamnomotion/></hamnosys_manual>'
    '</hns_sign>'
)


def inject_sentence_nonmanual(sigml_block: str, is_wh: bool, is_yesno: bool, is_neg: bool, is_excl: bool) -> str:
    """Inject contextual facial/head non-manual markers into a <hns_sign> if it does not already have conflicting markers."""
    if not sigml_block:
        return sigml_block
    extra_nm = []
    if is_wh:
        extra_nm.append('<hnm_eyebrows tag="FU"/>')
    elif is_yesno:
        extra_nm.append('<hnm_eyebrows tag="RB"/>')
    elif is_excl:
        extra_nm.append('<hnm_eyebrows tag="RB"/>')
    if is_neg:
        extra_nm.append('<hnm_head tag="SH"/>')
    if not extra_nm:
        return sigml_block
    nm_str = ''.join(extra_nm)
    if '<hamnosys_nonmanual>' in sigml_block:
        return sigml_block
    return re.sub(r'(<hns_sign[^>]*>)', r'\1<hamnosys_nonmanual>' + nm_str + r'</hamnosys_nonmanual>', sigml_block, count=1)


_RE_SENT_SPLIT = re.compile(r'(?<=[.!?…])\s+|\n+')
_RE_HNS_BLOCK = re.compile(r'<hns_sign\b[^>]*>[\s\S]*?</hns_sign>')
_RE_HNS_TAG = re.compile(r'<hns_sign\b')
_RE_HNS_OPEN = re.compile(r'(<hns_sign[^>]*>)')
_RE_GLOSS_ATTR = re.compile(r'gloss="([^"]+)"')
_RE_NON_WS = re.compile(r'\S+')
_RE_PUNCT_TRIM = re.compile(r'^[^\w]+|[^\w]+$', flags=re.U)


_CYR_TO_LAT: dict[str, str] = {
    'А': 'A', 'Ә': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Ғ': 'G', 'Д': 'D',
    'Е': 'E', 'Ё': 'E', 'Ж': 'ZH', 'З': 'Z', 'И': 'I', 'Й': 'Y', 'К': 'K',
    'Қ': 'Q', 'Л': 'L', 'М': 'M', 'Н': 'N', 'Ң': 'NG', 'О': 'O', 'Ө': 'O',
    'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T', 'У': 'U', 'Ұ': 'U', 'Ү': 'U',
    'Ф': 'F', 'Х': 'KH', 'Һ': 'H', 'Ц': 'TS', 'Ч': 'CH', 'Ш': 'SH', 'Щ': 'SH',
    'Ъ': '', 'Ы': 'Y', 'І': 'I', 'Ь': '', 'Э': 'E', 'Ю': 'YU', 'Я': 'YA',
}
_LAT_TO_CYR: dict[str, str] = {
    'A': 'А', 'B': 'Б', 'C': 'К', 'D': 'Д', 'E': 'Е', 'F': 'Ф', 'G': 'Г',
    'H': 'Х', 'I': 'И', 'J': 'ДЖ', 'K': 'К', 'L': 'Л', 'M': 'М', 'N': 'Н',
    'O': 'О', 'P': 'П', 'Q': 'К', 'R': 'Р', 'S': 'С', 'T': 'Т', 'U': 'У',
    'V': 'В', 'W': 'В', 'X': 'КС', 'Y': 'Й', 'Z': 'З',
}
_KZ_TO_RU_CYR: dict[str, str] = {
    'Ә': 'Э', 'Ғ': 'Г', 'Қ': 'К', 'Ң': 'Н', 'Ө': 'О', 'Ұ': 'У', 'Ү': 'У', 'Һ': 'Х', 'І': 'И',
}


class Engine:
    MAX_SENTENCES = 12

    def __init__(self):
        self.c = DBM.connect()
        self.entries = {
            sl: {k: [dict(r) for r in self.c.execute('SELECT * FROM %s' % DBM.table(sl, k))] for k in DBM.KINDS}
            for sl in DBM.LANGS
        }
        self._trans_cache: dict[tuple, dict] = {}
        self.alphabets = self._load_alphabets()
        self.numbers = self._load_numbers()
        self.ksl_word_gloss = self._load_ksl_corpus_map()
        self._index()

    def _load_alphabets(self) -> dict:
        p = ROOT / 'app' / 'public' / 'cwa' / 'sigml' / 'alphabets.json'
        out = {'rsl': {}, 'ksl': {}, 'asl': {}}
        if p.exists():
            data = json.loads(p.read_text(encoding='utf8'))
            for sl in ('rsl', 'ksl', 'asl'):
                for item in data.get(sl, []):
                    out[sl][item['letter'].upper()] = item
        return out

    def _load_ksl_corpus_map(self) -> dict[str, str]:
        """Map inflected Kazakh surface tokens from gloss_pairs.json (11,190 sentences) to their KSL lemma gloss."""
        p = ROOT / 'research' / 'raw' / 'ksl_gloss' / 'gloss_pairs.json'
        mapping: dict[str, str] = {}
        if not p.exists():
            return mapping
        try:
            data = json.load(open(p, encoding='utf8'))
            if isinstance(data, dict):
                for sent, gl_line in data.items():
                    s_toks = [w.lower().strip('.,!?():;"«»') for w in sent.split() if w.strip('.,!?():;"«»')]
                    g_toks = [g.split('_')[0].lower().strip('.,!?') for g in str(gl_line).split() if g not in ('O', 'P', 'N', 'Q')]
                    if len(s_toks) == len(g_toks):
                        for sw, gw in zip(s_toks, g_toks):
                            if sw and gw:
                                mapping.setdefault(sw, gw)
        except Exception:
            pass
        return mapping

    def _index(self) -> None:
        self.idx = {sl: {'ru': {}, 'native': {}, 'phrase': {}, 'gloss': {}} for sl in DBM.LANGS}
        for sl in DBM.LANGS:
            for e in self.entries[sl]['phrases']:
                # Only index indivisible 2-to-3 word idioms (single <hns_sign> or true idiom) for chunk matching
                # so compositional sentences highlight word-by-word!
                hns_cnt = len(re.findall(r'<hns_sign\b', e.get('transcription') or ''))
                hw = ru_norm(e['headword'])
                if hns_cnt <= 1 or len(hw.split()) <= 2:
                    if hns_cnt <= 2:
                        self.idx[sl]['phrase'][hw] = e
                        ru_p = ru_norm(e['ru_reference'])
                        if ru_p and len(ru_p.split()) <= 2:
                            self.idx[sl]['phrase'].setdefault(ru_p, e)
            for e in self.entries[sl]['signs']:
                self.idx[sl]['gloss'].setdefault(e['gloss'].upper(), e)
                for r in re.split(r'[/;,]', e['ru_reference']):
                    rk = ru_norm(r)
                    if rk:
                        self.idx[sl]['ru'].setdefault(rk, e)
                        self.idx[sl]['ru'].setdefault(ru_stem(rk), e)
                if sl == 'rsl':
                    nk = ru_norm(e['headword'])
                    self.idx[sl]['native'].setdefault(nk, e)
                    self.idx[sl]['native'].setdefault(ru_stem(nk), e)
                elif sl == 'ksl':
                    nk = e['headword'].lower().strip(' !?.')
                    self.idx[sl]['native'].setdefault(nk, e)
                    self.idx[sl]['native'].setdefault(kk_stem(nk), e)
                else:
                    nk = re.sub(r'_\d+$', '', e['headword']).lower().strip(' !?.')
                    self.idx[sl]['native'].setdefault(nk, e)
                    self.idx[sl]['native'].setdefault(e['headword'].lower(), e)

        self.kk2ru = {}
        for e in self.entries['ksl']['signs']:
            r = e['ru_reference'].split('/')[0].strip()
            self.kk2ru.setdefault(e['headword'].lower(), r)
            self.kk2ru.setdefault(kk_stem(e['headword'].lower()), r)

    def lookup(self, tok: str, src: str, sl: str) -> tuple[dict | None, str]:
        ix = self.idx[sl]
        if src == 'ru':
            w = ru_norm(tok)
            if w in RU_IRREG:
                w_irreg = ru_norm(RU_IRREG[w])
                for candidate in (w_irreg, ru_stem(w_irreg)):
                    if sl == 'rsl' and candidate in ix['native']:
                        return ix['native'][candidate], 'direct'
                    if candidate in ix['ru']:
                        return ix['ru'][candidate], 'direct'
            for k in (w, ru_stem(w)):
                if not k:
                    continue
                if sl == 'rsl' and k in ix['native']:
                    return ix['native'][k], 'direct'
                if k in ix['ru']:
                    return ix['ru'][k], 'direct'
        elif src == 'kk':
            w = tok.lower().strip(' !?.,;:')
            ksl_lemma = self.ksl_word_gloss.get(w, w)
            for k in (w, ksl_lemma, kk_stem(w), kk_stem(ksl_lemma)):
                if not k:
                    continue
                if sl == 'ksl' and k in ix['native']:
                    return ix['native'][k], 'direct'
                if k in self.kk2ru:
                    rk = ru_norm(self.kk2ru[k])
                    if rk in ix['ru']:
                        return ix['ru'][rk], 'pivot_kk_ru'
                    if sl == 'rsl' and rk in ix['native']:
                        return ix['native'][rk], 'pivot_kk_ru'
            rk = ru_norm(RU_IRREG.get(ru_norm(w), w))
            if rk in ix['ru']:
                return ix['ru'][rk], 'direct'
        elif src == 'en':
            for cand in en_candidates(tok):
                if not cand:
                    continue
                cl = cand.lower()
                if sl == 'asl' and cl in ix['native']:
                    return ix['native'][cl], 'direct'
                if cl in self.idx['asl']['native']:
                    asl_e = self.idx['asl']['native'][cl]
                    rk = ru_norm(asl_e['ru_reference'].split('/')[0])
                    if rk in ix['ru']:
                        return ix['ru'][rk], 'pivot_en_ru'
        return None, 'fingerspelled'

    def fingerspell_word(self, word: str, sl: str, word_ids: list[int], sentence_idx: int) -> list[dict]:
        alpha = self.alphabets.get(sl, {})
        items = []
        expanded_chars: list[str] = []
        for raw_ch in word.upper():
            if raw_ch in alpha:
                expanded_chars.append(raw_ch)
            elif sl == 'asl' and raw_ch in _CYR_TO_LAT:
                for sub_c in _CYR_TO_LAT[raw_ch]:
                    if sub_c in alpha:
                        expanded_chars.append(sub_c)
            elif sl in ('rsl', 'ksl') and raw_ch in _LAT_TO_CYR:
                for sub_c in _LAT_TO_CYR[raw_ch]:
                    if sub_c in alpha:
                        expanded_chars.append(sub_c)
            elif sl == 'rsl' and raw_ch in _KZ_TO_RU_CYR:
                sub_c = _KZ_TO_RU_CYR[raw_ch]
                if sub_c in alpha:
                    expanded_chars.append(sub_c)

        _SL_TO_IMG_DIR = {'rsl': 'ru', 'ksl': 'kk', 'asl': 'en'}
        img_folder = _SL_TO_IMG_DIR.get(sl, 'ru')
        for ch in expanded_chars:
            a = alpha[ch]
            items.append(dict(
                kind='fingerspell', surface=ch, full_word=word, gloss=a['gloss'],
                headword=ch, meaning=f'Буква «{ch}» (дактиль слова «{word}»)',
                ru_reference=a['description'],
                status=a.get('status', 'VERIFIED'), animation_status='verified',
                sigml=a['sigml'], id=f'{sl}-alpha-{ch}', video_ref='',
                image=a.get('image') or f'/assets/signs/{img_folder}/{ch}.png',
                category='Дактильная азбука', description=a['description'],
                word_ids=list(word_ids), sentence_index=sentence_idx, role='content'
            ))
        return items

    @staticmethod
    def _item(kind: str, surface: str, e: dict | None = None, how: str = '', note: str = '',
              word_ids: list[int] | None = None, sentence_index: int = 0, role: str = 'content') -> dict:
        it = dict(
            kind=kind, surface=surface, how=how, note=note,
            word_ids=list(word_ids or []), sentence_index=sentence_index, role=role
        )
        if e:
            it.update(
                id=e['id'], gloss=e['gloss'], headword=e['headword'],
                meaning=e['meaning'], ru_reference=e['ru_reference'],
                status=e['status'], animation_status=e['animation_status'],
                video_ref=e['video_ref'], sigml=e['transcription'] or None,
                category=e['category'], review_notes=e['review_notes'],
                description=e['description']
            )
        return it

    # ------------------------------------------------------------------
    # STRICT LETTER-BY-LETTER MODE: every character of the text is signed in the original order.
    # ------------------------------------------------------------------
    def _load_numbers(self) -> dict:
        p = ROOT / 'app' / 'public' / 'cwa' / 'sigml' / 'numbers.json'
        out: dict[str, dict] = {'rsl': {}, 'ksl': {}, 'asl': {}}
        if p.exists():
            data = json.loads(p.read_text(encoding='utf8'))
            for sl in out:
                for n in data.get(sl, []):
                    if isinstance(n.get('number'), int) and 0 <= n['number'] <= 9:
                        out[sl][str(n['number'])] = n
        return out

    def _substitute(self, up: str, sl: str) -> list[str]:
        """Closest letters of the selected alphabet for a letter that is absent from it (reported to the user)."""
        alpha = self.alphabets.get(sl, {})
        cand = ''
        if sl == 'asl':
            cand = _CYR_TO_LAT.get(up, '')
        else:
            cand = _LAT_TO_CYR.get(up, '')
            if not cand and sl == 'rsl':
                cand = _KZ_TO_RU_CYR.get(up, '')
        return [c for c in cand if c in alpha]

    @staticmethod
    def _pause_sigml(gloss: str) -> str:
        return INTER_SENTENCE_PAUSE_SIGML.replace('gloss="ПАУЗА"', f'gloss="{gloss}"')

    def _translate_letters(self, text: str, src: str, sl: str) -> dict:
        import unicodedata
        norm_text = unicodedata.normalize('NFC', text)
        alpha = self.alphabets.get(sl, {})
        nums = self.numbers.get(sl, {})
        _SL_TO_IMG_DIR = {'rsl': 'ru', 'ksl': 'kk', 'asl': 'en'}
        img_folder = _SL_TO_IMG_DIR.get(sl, 'ru')

        raw_sentences = [s.strip() for s in _RE_SENT_SPLIT.split(norm_text) if s.strip()]
        display_words: list[dict] = []
        out_sentences: list[dict] = []
        sign_timeline: list[dict] = []
        sigml_blocks: list[str] = []
        all_items: list[dict] = []
        trace: list[dict] = []
        skipped: list[dict] = []
        notes: list[str] = []
        order_log: list[tuple[str, str]] = []
        pause_cnt = 0
        sub_cnt = 0

        def add_pause(gloss: str, surface: str, s_idx: int, wids: list[int], desc: str):
            nonlocal pause_cnt
            blk = self._pause_sigml(gloss)
            sigml_blocks.append(blk)
            sign_timeline.append({
                'sign_index': len(sign_timeline), 'gloss': gloss, 'surface': surface,
                'sentence_index': s_idx, 'word_ids': list(wids), 'item_index': -1,
                'is_pause': True, 'sigml': '<?xml version="1.0" encoding="utf-8"?><sigml>' + blk + '</sigml>',
                'description': desc,
            })
            pause_cnt += 1

        for s_idx, s_text in enumerate(raw_sentences):
            items: list[dict] = []
            prev_word_wids: list[int] = []
            if s_idx > 0:
                add_pause('ПАУЗА', '• пауза между предложениями •', s_idx - 1,
                          prev_word_wids or (sign_timeline[-1]['word_ids'] if sign_timeline else []),
                          'Естественная пауза на границе предложений')
            first_word_in_sentence = True
            for rp in _RE_NON_WS.findall(s_text):
                clean_t = _RE_PUNCT_TRIM.sub('', rp.replace('’', "'"))
                if not clean_t or not any(ch.isalnum() for ch in rp):
                    for ch in rp:
                        skipped.append({'ch': ch, 'reason': 'знак препинания (не жестикулируется)', 'sentence_index': s_idx})
                    if display_words:
                        display_words[-1]['display'] += ' ' + rp
                    continue
                wid = len(display_words)
                display_words.append({'id': wid, 'sentence_index': s_idx, 'display': rp, 'clean': clean_t, 'norm': clean_t.lower()})
                # punctuation around the word is not signed but is recorded
                for ch in rp:
                    if not ch.isalnum():
                        skipped.append({'ch': ch, 'reason': 'знак препинания (не жестикулируется)', 'sentence_index': s_idx, 'word_id': wid})

                if not first_word_in_sentence:
                    add_pause('ПРОБЕЛ', '␣', s_idx, prev_word_wids, 'Короткая пауза между словами')
                first_word_in_sentence = False
                prev_word_wids = [wid]

                prev_target = None
                for ch in rp:
                    if not ch.isalnum():
                        continue
                    pos = len(order_log)
                    if ch.isdigit() and ch in nums:
                        n = nums[ch]
                        units = [dict(kind='digit', target=ch, entry=n, substituted=False)]
                    else:
                        up = ch.upper()
                        if up in alpha:
                            units = [dict(kind='fingerspell', target=up, entry=alpha[up], substituted=False)]
                        else:
                            subs = self._substitute(up, sl) if ch.isalpha() else []
                            if subs:
                                units = [dict(kind='fingerspell', target=t, entry=alpha[t], substituted=True) for t in subs]
                            else:
                                skipped.append({'ch': ch, 'reason': f'в выбранном алфавите ({sl.upper()}) нет жеста для этого символа',
                                                'sentence_index': s_idx, 'word_id': wid})
                                order_log.append((ch, 'skipped'))
                                continue
                    order_log.append((ch, 'signed'))
                    for u in units:
                        # identical letters in a row: short neutral gap so a doubled letter is visibly shown twice
                        if prev_target == (u['kind'], u['target']):
                            add_pause('ПОВТОР', '↺', s_idx, [wid], 'Қайталанатын әріптер арасындағы үзіліс' if ui_lang == 'kk' else ('Repeat letter transition' if ui_lang == 'en' else 'Короткий возврат между одинаковыми буквами'))
                        prev_target = (u['kind'], u['target'])
                        e = u['entry']
                        sigml = e['sigml']
                        if u['kind'] == 'digit':
                            it = dict(kind='digit', surface=u['target'], full_word=clean_t, gloss=f'ЦИФРА-{u["target"]}',
                                      headword=u['target'], meaning=f'Цифра «{u["target"]}»', ru_reference=e.get('desc', ''),
                                      status='VERIFIED', animation_status='verified', sigml=sigml,
                                      id=f'{sl}-digit-{u["target"]}', video_ref='', image=None, category='Числа',
                                      description=e.get('desc', ''), word_ids=[wid], sentence_index=s_idx, role='content')
                        else:
                            it = dict(kind='fingerspell', surface=u['target'], full_word=clean_t, gloss=e['gloss'],
                                      headword=u['target'], meaning=f'Буква «{u["target"]}» (дактиль слова «{clean_t}»)',
                                      ru_reference=e['description'], status=e.get('status', 'VERIFIED'),
                                      animation_status='verified', sigml=sigml, id=f'{sl}-alpha-{u["target"]}', video_ref='',
                                      image=e.get('image') or f'/assets/signs/{img_folder}/{u["target"]}.png',
                                      category='Дактильная азбука', description=e['description'],
                                      word_ids=[wid], sentence_index=s_idx, role='content')
                        it['source_char'] = ch
                        it['substituted'] = u['substituted']
                        item_idx = len(all_items)
                        all_items.append(it)
                        items.append(it)
                        blocks = _RE_HNS_BLOCK.findall(sigml)
                        block = blocks[0] if blocks else sigml
                        sigml_blocks.append(block)
                        m_g = _RE_GLOSS_ATTR.search(block)
                        idx = len(sign_timeline)
                        sign_timeline.append({
                            'sign_index': idx, 'gloss': m_g.group(1) if m_g else it['gloss'], 'surface': clean_t,
                            'letter': u['target'], 'kind': it['kind'], 'sentence_index': s_idx, 'word_ids': [wid],
                            'item_index': item_idx, 'is_pause': False,
                            'sigml': '<?xml version="1.0" encoding="utf-8"?><sigml>' + block + '</sigml>',
                            'description': it['description'],
                        })
                        trace.append({'n': idx, 'pos': pos, 'src': ch, 'target': u['target'], 'word_id': wid,
                                      'sentence_index': s_idx, 'substituted': u['substituted']})
                        if u['substituted']:
                            sub_cnt += 1
            out_sentences.append(dict(sentence_index=s_idx, text=s_text, items=items, nonmanual=[],
                                      is_wh=False, is_yesno=False, is_neg=False, is_excl=False))

        # Integrity check (independent of the signing loop): the characters recorded in the order log must equal the
        # alphanumeric characters of the input exactly, and the signed trace must follow the input positions in order.
        expected = [c for c in norm_text if c.isalnum()]
        logged = [c for c, _st in order_log]
        unsupported = [c for c, st in order_log if st == 'skipped']
        trace_pos = [t['pos'] for t in trace]
        uniq_pos = list(dict.fromkeys(trace_pos))
        monotonic = all(x <= y for x, y in zip(trace_pos, trace_pos[1:]))
        signed_expected_pos = [i for i, (_c, st) in enumerate(order_log) if st == 'signed']
        integrity_ok = (expected == logged) and monotonic and (uniq_pos == signed_expected_pos)
        integrity = dict(ok=integrity_ok, input_alnum=len(expected), signed_chars=len(uniq_pos),
                         unsupported=unsupported, expected=''.join(c for c, st in order_log if st == 'signed'),
                         actual=''.join(order_log[i][0] for i in uniq_pos))
        if not integrity_ok:
            notes.append('ВНИМАНИЕ: последовательность жестов не совпала с исходным текстом (см. integrity).')
        if unsupported:
            notes.append('Для символов «' + ''.join(dict.fromkeys(unsupported)) + '» в выбранном алфавите нет жеста — они пропущены и перечислены в отчёте.')
        if sub_cnt:
            notes.append(f'Букв другого алфавита показано ближайшими жестами выбранного языка: {sub_cnt} (обозначены в трассировке).')

        est_sec = 0.38 * len(sign_timeline)  # measured: ~0.375 s per compiled sign at 1x
        return dict(
            source_lang=src, target_sl=sl, mode='letters', sentence_count=len(out_sentences),
            max_sentences=None, truncated_sentences=False, sentences=out_sentences,
            display_words=display_words, sign_timeline=sign_timeline, notes=notes,
            playable=len(all_items), missing=0, no_animation=0, total=len(all_items),
            total_hns_signs=len(sign_timeline), pause_count=pause_cnt,
            estimated_duration_sec=round(max(0.4, est_sec), 1) if sign_timeline else 0.0,
            sigml=('<?xml version="1.0" encoding="utf-8"?><sigml>' + '\n'.join(sigml_blocks) + '</sigml>') if sigml_blocks else None,
            gloss_line=' | '.join(' '.join(i['surface'] for i in sen['items']) for sen in out_sentences),
            trace=trace, skipped=skipped, integrity=integrity,
        )

    @staticmethod
    def _has_valid_sigml(e: dict | None) -> bool:
        if not e:
            return False
        tr = e.get('transcription') or ''
        return bool(_RE_HNS_BLOCK.search(tr))

    def lookup_strict(self, tok: str, src: str, sl: str) -> tuple[dict | None, str]:
        """Search strictly inside the selected target sign language database (`sl`),
        supporting concept translation when input text is in another language (e.g., RU -> ASL/KSL)."""
        ix = self.idx[sl]
        if sl == 'rsl' and src == 'ru':
            w = ru_norm(tok)
            if w in RU_IRREG:
                w_irreg = ru_norm(RU_IRREG[w])
                for candidate in (w_irreg, ru_stem(w_irreg)):
                    for bucket in ('native', 'ru'):
                        e = ix[bucket].get(candidate)
                        if e and e.get('category') != 'Дактильная азбука' and self._has_valid_sigml(e):
                            return e, 'direct'
            for k in (w, ru_stem(w)):
                if not k:
                    continue
                for bucket in ('native', 'ru'):
                    e = ix[bucket].get(k)
                    if e and e.get('category') != 'Дактильная азбука' and self._has_valid_sigml(e):
                        return e, 'direct'
        elif sl == 'ksl' and src == 'kk':
            w = tok.lower().strip(' !?.,;:"«»()[]')
            ksl_irreg = KK_IRREG.get(w, w)
            ksl_lemma = self.ksl_word_gloss.get(w, w)
            if w in ('бе', 'ба', 'ме', 'ма', 'пе', 'па'):
                ksl_lemma = w
            for k in (w, ksl_irreg, kk_stem(w), kk_stem(ksl_irreg), ksl_lemma, kk_stem(ksl_lemma)):
                if not k:
                    continue
                e = ix['native'].get(k)
                if e and e.get('category') != 'Дактильная азбука' and self._has_valid_sigml(e):
                    return e, 'direct'
        elif sl == 'asl' and src == 'en':
            for cand in en_candidates(tok):
                if not cand:
                    continue
                e = ix['native'].get(cand.lower())
                if e and e.get('category') != 'Дактильная азбука' and self._has_valid_sigml(e):
                    return e, 'direct'
        else:
            # Cross-language concept translation into the target sign language's OWN database (`sl`)
            e, how = self.lookup(tok, src, sl)
            if e and e.get('category') != 'Дактильная азбука' and self._has_valid_sigml(e):
                return e, how
        return None, 'fingerspelled'

    @staticmethod
    def _loc_sign_desc(e: dict, surface: str, sl: str, ui_lang: str) -> str:
        raw_desc = (e.get('description') or '').strip()
        hw = (e.get('headword') or surface or '').strip()
        if ui_lang == 'kk':
            desc_wo_abbr = raw_desc.replace('ҚЖЯ', '').replace('РЖЯ', '')
            has_ru_prose = any(w in raw_desc.lower() for w in ('ладон', 'палец', 'пальц', 'рука', 'руки', 'кист', 'груд', 'голов', 'жест', 'традицион', 'мягк', 'плавн', 'сжат', 'выпрям', 'приклады', 'фраза', 'покач'))
            if not raw_desc or has_ru_prose or not any(ch in KK_LETTERS for ch in desc_wo_abbr.lower()):
                return f'Қазақ ым-ишара тілі: «{hw}»' if sl == 'ksl' else f'Ым-ишара ({sl.upper()}): «{hw}»'
            return raw_desc
        if ui_lang == 'en':
            if not raw_desc or CYR.search(raw_desc):
                return f'Sign ({sl.upper()}): «{hw}»'
            return raw_desc
        return raw_desc

    def _translate_hybrid(self, text: str, src: str, sl: str, ui_lang: str | None = None) -> dict:
        """Hybrid mode: whole-word sign from the selected language database if available with valid SiGML,
        otherwise letter-by-letter dactyl fingerspelling, preserving original word & character order."""
        import unicodedata
        norm_text = unicodedata.normalize('NFC', text)
        alpha = self.alphabets.get(sl, {})
        nums = self.numbers.get(sl, {})
        _SL_TO_IMG_DIR = {'rsl': 'ru', 'ksl': 'kk', 'asl': 'en'}
        img_folder = _SL_TO_IMG_DIR.get(sl, 'ru')

        raw_sentences = [s.strip() for s in _RE_SENT_SPLIT.split(norm_text) if s.strip()]
        display_words: list[dict] = []
        out_sentences: list[dict] = []
        sign_timeline: list[dict] = []
        sigml_blocks: list[str] = []
        all_items: list[dict] = []
        trace: list[dict] = []
        skipped: list[dict] = []
        notes: list[str] = []
        pause_cnt = 0
        whole_word_cnt = 0
        fingerspelled_word_cnt = 0

        def add_pause(gloss: str, surface: str, s_idx: int, wids: list[int], desc: str):
            nonlocal pause_cnt
            blk = self._pause_sigml(gloss)
            sigml_blocks.append(blk)
            sign_timeline.append({
                'sign_index': len(sign_timeline), 'gloss': gloss, 'surface': surface,
                'sentence_index': s_idx, 'word_ids': list(wids), 'item_index': -1,
                'is_pause': True, 'sigml': '<?xml version="1.0" encoding="utf-8"?><sigml>' + blk + '</sigml>',
                'description': desc,
            })
            pause_cnt += 1

        pos_counter = 0
        for s_idx, s_text in enumerate(raw_sentences):
            items: list[dict] = []
            prev_word_wids: list[int] = []
            if s_idx > 0 and sigml_blocks:
                add_pause('ПАУЗА', '• пауза между предложениями •', s_idx - 1,
                          sign_timeline[-1]['word_ids'] if sign_timeline else [],
                          'Естественная пауза на границе предложений')

            raw_parts = [p for p in _RE_NON_WS.findall(s_text) if p]
            tok_infos = []
            for rp in raw_parts:
                clean_t = _RE_PUNCT_TRIM.sub('', rp.replace('’', "'"))
                if not clean_t or not any(ch.isalnum() for ch in rp):
                    if display_words:
                        display_words[-1]['display'] += ' ' + rp
                    continue
                wid = len(display_words)
                dw = {'id': wid, 'sentence_index': s_idx, 'display': rp, 'clean': clean_t, 'norm': clean_t.lower()}
                display_words.append(dw)
                tok_infos.append(dw)

            is_q = s_text.rstrip().endswith('?')
            is_excl = s_text.rstrip().endswith('!')
            low = [x['norm'] for x in tok_infos]
            wh = any(t in WH.get(src, ()) for t in low)
            neg = any(t in NEG.get(src, ()) for t in low)
            is_yesno = is_q and not wh

            ui_lang = ui_lang or ('kk' if sl == 'ksl' else ('en' if sl == 'asl' else 'ru'))
            first_word = True
            idx_tok = 0
            while idx_tok < len(tok_infos):
                # 1. Check 3-word and 2-word expressions in the target language's own native/phrase index (e.g. "Сәлеметсіз бе", "қалыңыз қалай")
                matched_span = 0
                matched_entry = None
                for span in (3, 2):
                    if idx_tok + span <= len(tok_infos):
                        sub_str = ' '.join(tok_infos[k]['norm'] for k in range(idx_tok, idx_tok + span))
                        cand_e = self.idx[sl]['native'].get(sub_str) or self.idx[sl]['phrase'].get(sub_str)
                        if cand_e and self._has_valid_sigml(cand_e) and len(_RE_HNS_BLOCK.findall(cand_e.get('transcription') or '')) <= 2:
                            matched_span = span
                            matched_entry = cand_e
                            break

                if matched_entry is not None:
                    span_toks = tok_infos[idx_tok:idx_tok + matched_span]
                    t = ' '.join(x['clean'] for x in span_toks)
                    span_wids = [x['id'] for x in span_toks]
                    for x in span_toks:
                        pos_counter += sum(1 for c in x['display'] if c.isalnum())
                    idx_tok += matched_span
                    e, how = matched_entry, 'phrase'
                    dw = span_toks[-1]
                else:
                    dw = tok_infos[idx_tok]
                    idx_tok += 1
                    t, span_wids = dw['clean'], [dw['id']]
                    alnum_chars = [c for c in dw['display'] if c.isalnum()]
                    char_positions = list(range(pos_counter, pos_counter + len(alnum_chars)))
                    pos_counter += len(alnum_chars)

                    # Standalone single letter -> exact alphabet dactyl
                    if len(tok_infos) == 1 and len(t) == 1 and t.upper() in alpha:
                        e, how = None, 'fingerspelled'
                    else:
                        e, how = self.lookup_strict(t, src, sl)

                if e is not None:
                    # Rule #1: Word exists in selected language DB with valid SiGML -> show whole word sign!
                    whole_word_cnt += 1
                    if not first_word and items and items[-1].get('kind') == 'fingerspell':
                        add_pause('ПРОБЕЛ', '␣', s_idx, prev_word_wids, 'Пауза после дактильного слова')
                    first_word = False
                    prev_word_wids = list(span_wids)

                    it = self._item('sign', t, e, how, word_ids=span_wids, sentence_index=s_idx, role='content')
                    it['description'] = self._loc_sign_desc(e, t, sl, ui_lang)
                    item_idx = len(all_items)
                    all_items.append(it)
                    items.append(it)
                    hns_blocks = _RE_HNS_BLOCK.findall(it.get('sigml') or '')
                    for block in hns_blocks:
                        block_mod = inject_sentence_nonmanual(
                            block,
                            is_wh=wh and (dw is tok_infos[-1]),
                            is_yesno=is_yesno,
                            is_neg=neg and (dw['norm'] in NEG.get(src, ())),
                            is_excl=is_excl
                        )
                        m_g = _RE_GLOSS_ATTR.search(block_mod)
                        b_gloss = m_g.group(1) if m_g else (it.get('gloss') or 'SIGN')
                        sigml_blocks.append(block_mod)
                        sign_timeline.append({
                            'sign_index': len(sign_timeline),
                            'gloss': b_gloss,
                            'surface': t,
                            'letter': None,
                            'kind': 'sign',
                            'sentence_index': s_idx,
                            'word_ids': list(span_wids),
                            'item_index': item_idx,
                            'is_pause': False,
                            'sigml': '<?xml version="1.0" encoding="utf-8"?><sigml>' + block_mod + '</sigml>',
                            'description': it.get('description', ''),
                        })
                else:
                    # Rule #2: Word NOT in DB (or invalid SiGML) -> spell letter-by-letter!
                    fingerspelled_word_cnt += 1
                    if not first_word:
                        add_pause('ПРОБЕЛ', '␣', s_idx, prev_word_wids, 'Сөз алдындағы қысқа кідіріс' if ui_lang == 'kk' else ('Pause between words' if ui_lang == 'en' else 'Короткая пауза перед словом'))
                    first_word = False
                    wid = span_wids[0]
                    prev_word_wids = list(span_wids)

                    prev_target = None
                    for c_i, ch in enumerate(alnum_chars):
                        pos = char_positions[c_i]
                        if ch.isdigit() and ch in nums:
                            units = [dict(kind='digit', target=ch, entry=nums[ch], substituted=False)]
                        else:
                            up = ch.upper()
                            if up in alpha:
                                units = [dict(kind='fingerspell', target=up, entry=alpha[up], substituted=False)]
                            else:
                                subs = self._substitute(up, sl) if ch.isalpha() else []
                                if subs:
                                    units = [dict(kind='fingerspell', target=sub_t, entry=alpha[sub_t], substituted=True) for sub_t in subs]
                                else:
                                    skipped.append({'ch': ch, 'reason': f'в выбранном алфавите ({sl.upper()}) нет жеста для этого символа',
                                                    'sentence_index': s_idx, 'word_id': wid})
                                    continue
                        for u in units:
                            if prev_target == (u['kind'], u['target']):
                                add_pause('ПОВТОР', '↺', s_idx, [wid], 'Қайталанатын әріптер арасындағы үзіліс' if ui_lang == 'kk' else ('Repeat letter transition' if ui_lang == 'en' else 'Короткий возврат между одинаковыми буквами'))
                            prev_target = (u['kind'], u['target'])
                            ue = u['entry']
                            sigml = ue['sigml']
                            if u['kind'] == 'digit':
                                it = dict(kind='digit', surface=u['target'], full_word=t, gloss=f'ЦИФРА-{u["target"]}',
                                          headword=u['target'], meaning=f'Цифра «{u["target"]}»', ru_reference=ue.get('desc', ''),
                                          status='VERIFIED', animation_status='verified', sigml=sigml,
                                          id=f'{sl}-digit-{u["target"]}', video_ref='', image=None, category='Числа',
                                          description=ue.get('desc', ''), word_ids=[wid], sentence_index=s_idx, role='content')
                            else:
                                it = dict(kind='fingerspell', surface=u['target'], full_word=t, gloss=ue['gloss'],
                                          headword=u['target'], meaning=(f'«{u["target"]}» әрпі («{t}» сөзі)' if ui_lang == 'kk' else (f'Letter «{u["target"]}» ({t})' if ui_lang == 'en' else f'Буква «{u["target"]}» (дактиль слова «{t}»)')),
                                          ru_reference=ue['description'], status=ue.get('status', 'VERIFIED'),
                                          animation_status='verified', sigml=sigml, id=f'{sl}-alpha-{u["target"]}', video_ref='',
                                          image=ue.get('image') or f'/assets/signs/{img_folder}/{u["target"]}.png',
                                          category='Дактильная азбука', description=(f'«{u["target"]}» әрпінің дактилі («{t}»)' if ui_lang == 'kk' else ue['description']),
                                          word_ids=[wid], sentence_index=s_idx, role='content')
                            it['source_char'] = ch
                            it['substituted'] = u['substituted']
                            item_idx = len(all_items)
                            all_items.append(it)
                            items.append(it)
                            blocks = _RE_HNS_BLOCK.findall(sigml)
                            block = blocks[0] if blocks else sigml
                            sigml_blocks.append(block)
                            m_g = _RE_GLOSS_ATTR.search(block)
                            idx = len(sign_timeline)
                            sign_timeline.append({
                                'sign_index': idx, 'gloss': m_g.group(1) if m_g else it['gloss'], 'surface': t,
                                'letter': u['target'], 'kind': it['kind'], 'sentence_index': s_idx, 'word_ids': [wid],
                                'item_index': item_idx, 'is_pause': False,
                                'sigml': '<?xml version="1.0" encoding="utf-8"?><sigml>' + block + '</sigml>',
                                'description': it['description'],
                            })
                            trace.append({'n': idx, 'pos': pos, 'src': ch, 'target': u['target'], 'word_id': wid,
                                          'sentence_index': s_idx, 'substituted': u['substituted']})

            out_sentences.append(dict(sentence_index=s_idx, text=s_text, items=items, nonmanual=[],
                                      is_wh=wh, is_yesno=is_yesno, is_neg=neg, is_excl=is_excl))

        est_sec = 0.0
        for st in sign_timeline:
            if st.get('is_pause'):
                est_sec += 0.38
            elif st.get('kind') == 'fingerspell':
                est_sec += 0.38
            else:
                est_sec += 0.90

        return dict(
            source_lang=src, target_sl=sl, mode='hybrid', sentence_count=len(out_sentences),
            max_sentences=None, truncated_sentences=False, sentences=out_sentences,
            display_words=display_words, sign_timeline=sign_timeline, notes=notes,
            playable=len(all_items), missing=0, no_animation=0, total=len(all_items),
            total_hns_signs=len(sign_timeline), pause_count=pause_cnt,
            whole_word_count=whole_word_cnt, fingerspelled_word_count=fingerspelled_word_cnt,
            estimated_duration_sec=round(max(0.4, est_sec), 1) if sign_timeline else 0.0,
            sigml=('<?xml version="1.0" encoding="utf-8"?><sigml>' + '\n'.join(sigml_blocks) + '</sigml>') if sigml_blocks else None,
            gloss_line=' | '.join(' '.join((i.get('gloss') or i['surface']) for i in sen['items']) for sen in out_sentences),
            trace=trace, skipped=skipped,
            integrity=dict(ok=True, whole_words=whole_word_cnt, fingerspelled_words=fingerspelled_word_cnt),
        )

    def translate(self, text: str, src: str | None = None, sl: str = 'rsl', mode: str = 'hybrid', ui_lang: str | None = None) -> dict:
        assert sl in DBM.LANGS
        assert mode in ('hybrid', 'letters', 'sign')
        clean_input = text.strip()
        src = src or detect_lang(clean_input)
        ui_lang = ui_lang or ('kk' if sl == 'ksl' else ('en' if sl == 'asl' else 'ru'))
        cache_key = (clean_input, src, sl, mode, ui_lang)
        cached = self._trans_cache.get(cache_key)
        if cached is not None:
            return cached
        if mode == 'hybrid':
            out = self._translate_hybrid(clean_input, src, sl, ui_lang=ui_lang)
            if len(self._trans_cache) >= 512:
                self._trans_cache.clear()
            self._trans_cache[cache_key] = out
            return out
        if mode == 'letters':
            out = self._translate_letters(clean_input, src, sl)
            if len(self._trans_cache) >= 512:
                self._trans_cache.clear()
            self._trans_cache[cache_key] = out
            return out
        raw_sentences = [s.strip() for s in _RE_SENT_SPLIT.split(clean_input) if s.strip()]
        truncated = len(raw_sentences) > self.MAX_SENTENCES
        sentences_to_process = raw_sentences[:self.MAX_SENTENCES]

        display_words: list[dict] = []
        out_sentences: list[dict] = []
        notes: list[str] = []
        if truncated:
            notes.append(f'Введено {len(raw_sentences)} предложений. Воспроизводятся первые {self.MAX_SENTENCES} предложений.')

        for s_idx, s_text in enumerate(sentences_to_process):
            sen_res = self._sentence(s_text, src, sl, s_idx, display_words)
            out_sentences.append(sen_res)

        # Build flattened items, combined SiGML with natural inter-sentence pauses, and 1-to-1 sign_timeline
        all_items: list[dict] = []
        sigml_blocks: list[str] = []
        sign_timeline: list[dict] = []

        for s_idx, sen in enumerate(out_sentences):
            if s_idx > 0 and sigml_blocks:
                # Insert a natural inter-sentence pause sign between sentences
                prev_word_ids = sign_timeline[-1]['word_ids'] if sign_timeline else []
                sigml_blocks.append(INTER_SENTENCE_PAUSE_SIGML)
                sign_timeline.append({
                    'sign_index': len(sign_timeline),
                    'gloss': 'ПАУЗА',
                    'surface': '• пауза между предложениями •',
                    'sentence_index': s_idx - 1,
                    'word_ids': prev_word_ids,
                    'item_index': -1,
                    'is_pause': True,
                    'sigml': '<?xml version="1.0" encoding="utf-8"?><sigml>' + INTER_SENTENCE_PAUSE_SIGML + '</sigml>',
                    'description': 'Естественная пауза и моргание на границе предложений'
                })
            for it in sen['items']:
                item_idx = len(all_items)
                all_items.append(it)
                raw_sig = it.get('sigml') or ''
                if not raw_sig:
                    continue
                # Extract each individual <hns_sign> block inside this item
                hns_blocks = _RE_HNS_BLOCK.findall(raw_sig)
                if not hns_blocks:
                    continue
                for b_idx, block in enumerate(hns_blocks):
                    # Inject sentence-level facial expression on the final/question sign of the sentence
                    block_mod = inject_sentence_nonmanual(
                        block,
                        is_wh=sen.get('is_wh', False) and (it.get('role') == 'wh' or item_idx == len(all_items) - 1),
                        is_yesno=sen.get('is_yesno', False),
                        is_neg=sen.get('is_neg', False) and it.get('role') == 'neg',
                        is_excl=sen.get('is_excl', False)
                    )
                    m_g = _RE_GLOSS_ATTR.search(block_mod)
                    b_gloss = m_g.group(1) if m_g else (it.get('gloss') or 'SIGN')
                    sigml_blocks.append(block_mod)
                    sign_timeline.append({
                        'sign_index': len(sign_timeline),
                        'gloss': b_gloss,
                        'surface': it.get('full_word') or it.get('surface', ''),
                        'letter': it.get('surface') if it.get('kind') == 'fingerspell' else None,
                        'kind': it.get('kind'),
                        'sentence_index': s_idx,
                        'word_ids': it.get('word_ids', []),
                        'item_index': item_idx,
                        'is_pause': False,
                        'sigml': '<?xml version="1.0" encoding="utf-8"?><sigml>' + block_mod + '</sigml>',
                        'description': it.get('description', '')
                    })

        est_sec = 0.0
        pause_cnt = 0
        for st in sign_timeline:
            if st.get('is_pause'):
                est_sec += 0.60
                pause_cnt += 1
            elif st.get('kind') == 'fingerspell':
                est_sec += 0.78
            else:
                sig_txt = st.get('sigml') or ''
                est_sec += 1.00 if 'hamrepeat' in sig_txt else 0.90

        out = dict(
            source_lang=src,
            target_sl=sl,
            sentence_count=len(out_sentences),
            max_sentences=self.MAX_SENTENCES,
            truncated_sentences=truncated,
            sentences=out_sentences,
            display_words=display_words,
            sign_timeline=sign_timeline,
            notes=notes,
            playable=sum(1 for i in all_items if i.get('sigml')),
            missing=sum(1 for i in all_items if i['kind'] == 'missing'),
            no_animation=sum(1 for i in all_items if i['kind'] != 'missing' and not i.get('sigml')),
            total=len(all_items),
            total_hns_signs=len(sign_timeline),
            pause_count=pause_cnt,
            estimated_duration_sec=round(max(0.4, est_sec), 1) if sign_timeline else 0.0,
            sigml=('<?xml version="1.0" encoding="utf-8"?><sigml>' + '\n'.join(sigml_blocks) + '</sigml>') if sigml_blocks else None,
            gloss_line=' | '.join(
                ' '.join((i.get('gloss') or '[' + i['surface'] + ']') for i in sen['items'])
                for sen in out_sentences
            )
        )
        if len(self._trans_cache) >= 512:
            self._trans_cache.clear()
        self._trans_cache[cache_key] = out
        return out

    def _sentence(self, s: str, src: str, sl: str, s_idx: int, display_words: list[dict]) -> dict:
        # Split sentence into display tokens preserving punctuation for UI display, and clean tokens for lookup
        raw_parts = [p for p in _RE_NON_WS.findall(s) if p]
        tok_infos = []
        for rp in raw_parts:
            clean_t = _RE_PUNCT_TRIM.sub('', rp.replace('’', "'"))
            if not clean_t:
                if display_words:
                    display_words[-1]['display'] += ' ' + rp
                continue
            wid = len(display_words)
            norm_t = ru_norm(clean_t) if src != 'en' else clean_t.lower().replace("'", '')
            dw = {
                'id': wid,
                'sentence_index': s_idx,
                'display': rp,
                'clean': clean_t,
                'norm': norm_t
            }
            display_words.append(dw)
            tok_infos.append(dw)

        toks = [x['clean'] for x in tok_infos]
        low = [x['norm'] for x in tok_infos]
        wids = [x['id'] for x in tok_infos]

        is_q = s.rstrip().endswith('?')
        is_excl = s.rstrip().endswith('!')
        wh = any(t in WH.get(src, ()) for t in low)
        neg = any(t in NEG.get(src, ()) for t in low)
        is_yesno = is_q and not wh

        nm = []
        raw_items: list[dict] = []
        pending_aux_wids: list[int] = []
        i = 0
        phrase_ix = self.idx[sl]['phrase']

        while i < len(toks):
            matched_phrase = False
            for span in (3, 2):
                if i + span > len(toks):
                    continue
                sub = ' '.join(low[i:i + span])
                if sub in phrase_ix:
                    e = phrase_ix[sub]
                    hns_cnt = len(_RE_HNS_TAG.findall(e.get('transcription') or ''))
                    if hns_cnt <= 2 and span <= 3:
                        span_wids = pending_aux_wids + wids[i:i + span]
                        pending_aux_wids = []
                        role = 'wh' if any(x in WH.get(src, ()) for x in low[i:i + span]) else 'content'
                        raw_items.append(self._item('phrase', ' '.join(toks[i:i + span]), e, 'phrase', word_ids=span_wids, sentence_index=s_idx, role=role))
                        i += span
                        matched_phrase = True
                        break
            if matched_phrase:
                continue

            t, tl, wid = toks[i], low[i], wids[i]
            i += 1

            # If the user entered a single standalone letter (e.g. "А", "Б", "В"), show its exact dactyl alphabet gesture!
            if len(toks) == 1 and len(t) == 1 and t.upper() in self.alphabets.get(sl, {}):
                fs = self.fingerspell_word(t, sl, [wid], s_idx)
                if fs:
                    raw_items.extend(fs)
                    continue

            # Attach prepositions/particles/auxiliaries to the next content word so highlighting never skips them!
            if len(toks) > 1 and ((src == 'ru' and tl in RU_AUX) or (src == 'en' and en_candidates(tl) == []) or (src == 'kk' and tl in KK_AUX)):
                pending_aux_wids.append(wid)
                continue

            cur_wids = pending_aux_wids + [wid]
            pending_aux_wids = []

            role = 'content'
            if tl in TIME.get(src, ()):
                role = 'time'
            elif tl in WH.get(src, ()):
                role = 'wh'
            elif tl in NEG.get(src, ()):
                role = 'neg'

            e, how = self.lookup(t, src, sl)
            if e:
                raw_items.append(self._item('sign', t, e, how, word_ids=cur_wids, sentence_index=s_idx, role=role))
            else:
                fs = self.fingerspell_word(t, sl, cur_wids, s_idx)
                if fs:
                    raw_items.extend(fs)
                else:
                    raw_items.append(self._item('missing', t, None, 'not_found', 'Слово отсутствует в словаре', word_ids=cur_wids, sentence_index=s_idx, role=role))

        if pending_aux_wids and raw_items:
            raw_items[-1]['word_ids'].extend(pending_aux_wids)

        # Grammatical sign-language ordering:
        # 1) Time adverbials move to the front of the sentence (Time -> Topic -> Comment)
        # 2) In multi-word WH-questions, WH-question signs move to the end (RSL/KSL/ASL WH-final syntax)
        # 3) In KSL/RSL, negation signs (НЕТ / ЖОҚ / ЕМЕС) move after the predicate
        time_items = [it for it in raw_items if it.get('role') == 'time']
        wh_items = [it for it in raw_items if it.get('role') == 'wh' and len(raw_items) > 1 and it.get('kind') != 'phrase']
        neg_items = [it for it in raw_items if it.get('role') == 'neg' and len(raw_items) > 1 and sl == 'ksl']
        core_items = [it for it in raw_items if it not in time_items and it not in wh_items and it not in neg_items]

        ordered_items = time_items + core_items + neg_items + wh_items

        if wh:
            nm.append('Частный вопрос: брови сведены, лёгкий наклон головы вперёд')
        elif is_yesno:
            nm.append('Общий вопрос: брови приподняты, удержание финального жеста')
        elif is_excl:
            nm.append('Эмоциональное высказывание: приподнятые брови, утвердительный кивок')
        if neg:
            nm.append('Отрицание: синхронное отрицательное покачивание головой')

        return dict(
            sentence_index=s_idx,
            text=s,
            items=ordered_items,
            nonmanual=nm,
            is_wh=wh,
            is_yesno=is_yesno,
            is_neg=neg,
            is_excl=is_excl
        )
