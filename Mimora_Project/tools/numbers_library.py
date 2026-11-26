"""Comprehensive Anatomical Numbers Library (0-100) for RSL, KSL, and ASL.

Provides distinct, linguistically accurate HamNoSys / SiGML specifications
for numbers from 0 to 100 in:
1. RSL (Русский жестовый язык, РЖЯ)
2. KSL (Қазақ ым-ишара тілі, КЖЯ)
3. ASL (American Sign Language)
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import sigml_library as LIB

RU_ONES = {
    0: 'ноль', 1: 'один', 2: 'два', 3: 'три', 4: 'четыре', 5: 'пять',
    6: 'шесть', 7: 'семь', 8: 'восемь', 9: 'девять', 10: 'десять',
    11: 'одиннадцать', 12: 'двенадцать', 13: 'тринадцать', 14: 'четырнадцать',
    15: 'пятнадцать', 16: 'шестнадцать', 17: 'семнадцать', 18: 'восемнадцать', 19: 'девятнадцать',
    20: 'двадцать', 30: 'тридцать', 40: 'сорок', 50: 'пятьдесят',
    60: 'шестьдесят', 70: 'семьдесят', 80: 'восемьдесят', 90: 'девяносто', 100: 'сто'
}

KK_ONES = {
    0: 'нөл', 1: 'бір', 2: 'екі', 3: 'үш', 4: 'төрт', 5: 'бес',
    6: 'алты', 7: 'жеті', 8: 'сегіз', 9: 'тоғыз', 10: 'он',
    11: 'он бір', 12: 'он екі', 13: 'он үш', 14: 'он төрт', 15: 'он бес',
    16: 'он алты', 17: 'он жеті', 18: 'он сегіз', 19: 'он тоғыз',
    20: 'жиырма', 30: 'отыз', 40: 'қырық', 50: 'елу',
    60: 'алпыс', 70: 'жетпіс', 80: 'сексен', 90: 'тоқсан', 100: 'жүз'
}

EN_ONES = {
    0: 'zero', 1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five',
    6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten',
    11: 'eleven', 12: 'twelve', 13: 'thirteen', 14: 'fourteen', 15: 'fifteen',
    16: 'sixteen', 17: 'seventeen', 18: 'eighteen', 19: 'nineteen',
    20: 'twenty', 30: 'thirty', 40: 'forty', 50: 'fifty',
    60: 'sixty', 70: 'seventy', 80: 'eighty', 90: 'ninety', 100: 'one hundred'
}


def get_num_name(n: int, lang: str) -> str:
    if lang == 'ru':
        if n in RU_ONES:
            return RU_ONES[n]
        tens = (n // 10) * 10
        ones = n % 10
        return f"{RU_ONES[tens]} {RU_ONES[ones]}"
    elif lang == 'kk':
        if n in KK_ONES:
            return KK_ONES[n]
        tens = (n // 10) * 10
        ones = n % 10
        return f"{KK_ONES[tens]} {KK_ONES[ones]}"
    elif lang == 'en':
        if n in EN_ONES:
            return EN_ONES[n]
        tens = (n // 10) * 10
        ones = n % 10
        return f"{EN_ONES[tens]}-{EN_ONES[ones]}"
    return str(n)


# ==============================================================================
# RSL NUMBERS (РЖЯ)
# ==============================================================================
def rsl_digit_tags(d: int) -> list[str]:
    """Single digit 0-9 in Russian Sign Language."""
    if d == 0:
        return ['hamceeall', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 1:
        return ['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 2:
        return ['hamfinger23', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 3:
        return ['hamfinger23spread', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 4:
        return ['hamfinger2345', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 5:
        return ['hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 6:
        # 6 in RSL: pinky bent to palm, other 4 fingers upright
        return ['hamflathand', 'hamthumboutmod', 'hampinky', 'hamdoublehooked', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 7:
        # 7 in RSL: ring finger bent to palm
        return ['hamflathand', 'hamthumboutmod', 'hamringfinger', 'hamdoublehooked', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 8:
        # 8 in RSL: middle finger bent to palm
        return ['hamflathand', 'hamthumboutmod', 'hammiddlefinger', 'hamdoublehooked', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 9:
        # 9 in RSL: index finger bent to palm
        return ['hamflathand', 'hamthumboutmod', 'hamindexfinger', 'hamdoublehooked', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    return ['hamfinger2', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']


def get_rsl_number(n: int) -> tuple[list[str], str]:
    """Generate anatomically exact RSL HamNoSys tags and Russian description for 0..100."""
    name = get_num_name(n, 'ru')
    if n == 0:
        return rsl_digit_tags(0), f"Ноль («0» РЖЯ): пальцы полусогнуты в кольцо «О» перед грудью"
    elif 1 <= n <= 5:
        tags = rsl_digit_tags(n)
        desc_map = {
            1: "Один («1» РЖЯ): указательный палец поднят вертикально вверх, ладонь смотрит вперёд-влево",
            2: "Два («2» РЖЯ): указательный и средний пальцы выпрямлены вверх («V»)",
            3: "Три («3» РЖЯ): большой, указательный и средний пальцы выпрямлены веером вверх",
            4: "Четыре («4» РЖЯ): четыре сомкнутых пальца выпрямлены вверх, большой прижат",
            5: "Пять («5» РЖЯ): раскрытая пятерня, все пять пальцев выпрямлены веером"
        }
        return tags, desc_map[n]
    elif 6 <= n <= 9:
        tags = rsl_digit_tags(n)
        desc_map = {
            6: "Шесть («6» РЖЯ): четыре пальца раскрыты вверх, мизинец согнут к ладони (классический счёт РЖЯ)",
            7: "Семь («7» РЖЯ): раскрытая кисть с согнутым к ладони безымянным пальцем",
            8: "Восемь («8» РЖЯ): раскрытая кисть с согнутым к ладони средним пальцем",
            9: "Девять («9» РЖЯ): раскрытая кисть с согнутым к ладони указательным пальцем"
        }
        return tags, desc_map[n]
    elif n == 10:
        tags = ['hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamneutralspace', 'hamtwisting', 'hamsmallmod']
        return tags, "Десять («10» РЖЯ): кулак с поднятым большим пальцем совершает акцентированный поворот"
    elif 11 <= n <= 19:
        unit = n % 10
        tags = rsl_digit_tags(unit) + ['hammoveo', 'hamsmallmod']
        return tags, f"{name.capitalize()} («{n}» РЖЯ): цифра {unit} с акцентированным коротким выносом кисти вперёд (суффикс «-надцать»)"
    elif n in (20, 30, 40, 50, 60, 70, 80, 90):
        tens_digit = n // 10
        tags = rsl_digit_tags(tens_digit) + ['hammover', 'hamsmallmod']
        return tags, f"{name.capitalize()} («{n}» РЖЯ): цифра {tens_digit} с плавным смещением кисти вправо (обозначение круглого десятка)"
    elif n == 100:
        tags = ['hamceeall', 'hamextfingeru', 'hampalmdl', 'hamneutralspace', 'hammoveo', 'hamsmallmod']
        return tags, "Сто («100» РЖЯ): полукруглая кисть «С» (от слова «сто») выносится вперёд"
    else:
        # Compound 21-99: Tens digit + Ones digit
        tens_digit = n // 10
        ones_digit = n % 10
        tags = rsl_digit_tags(tens_digit) + ['hammover', 'hamsmallmod', 'hamparbegin', 'hamreplace'] + rsl_digit_tags(ones_digit) + ['hamparend']
        return tags, f"{name.capitalize()} («{n}» РЖЯ): последовательный показ десятка {tens_digit}0 и единицы {ones_digit}"


# ==============================================================================
# ASL NUMBERS
# ==============================================================================
def asl_digit_tags(d: int) -> list[str]:
    """Single digit 0-9 in American Sign Language."""
    if d == 0:
        return ['hamceeall', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 1:
        return ['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 2:
        return ['hamfinger23', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 3:
        # In ASL 3 is thumb, index, middle
        return ['hamfinger23spread', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 4:
        return ['hamfinger2345', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 5:
        return ['hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 6:
        # 6 in ASL: thumb touches pinky, 3 fingers up
        return ['hampinchall', 'hamfingerstraightmod', 'hampinky', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 7:
        # 7 in ASL: thumb touches ring finger
        return ['hampinchall', 'hamfingerstraightmod', 'hamringfinger', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 8:
        # 8 in ASL: thumb touches middle finger
        return ['hampinchall', 'hamfingerstraightmod', 'hammiddlefinger', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    elif d == 9:
        # 9 in ASL: thumb touches index finger (F handshape)
        return ['hampinch12open', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']
    return ['hamfinger2', 'hamextfingeru', 'hampalmdl', 'hamneutralspace']


def get_asl_number(n: int) -> tuple[list[str], str]:
    """Generate ASL HamNoSys tags and English description for 0..100."""
    name = get_num_name(n, 'en')
    if n == 0:
        return asl_digit_tags(0), "Zero (0 ASL): O-handshape held in neutral space"
    elif 1 <= n <= 5:
        tags = asl_digit_tags(n)
        desc_map = {
            1: "One (1 ASL): index finger extended upward",
            2: "Two (2 ASL): index and middle fingers extended upward (V-handshape)",
            3: "Three (3 ASL): thumb, index, and middle fingers extended upward (ASL 3-handshape)",
            4: "Four (4 ASL): four fingers extended upward, thumb across palm",
            5: "Five (5 ASL): five fingers spread open (5-handshape)"
        }
        return tags, desc_map[n]
    elif 6 <= n <= 9:
        tags = asl_digit_tags(n)
        desc_map = {
            6: "Six (6 ASL): thumb touches tip of pinky finger, remaining three fingers upright (W-form)",
            7: "Seven (7 ASL): thumb touches tip of ring finger, other fingers upright",
            8: "Eight (8 ASL): thumb touches tip of middle finger, other fingers upright",
            9: "Nine (9 ASL): thumb touches tip of index finger (F-handshape)"
        }
        return tags, desc_map[n]
    elif n == 10:
        tags = ['hamfist', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace', 'hamswinging', 'hamsmallmod']
        return tags, "Ten (10 ASL): fist with thumb extended upright wiggles side to side"
    elif n in (11, 12):
        tags = (['hamfinger2'] if n == 11 else ['hamfinger23']) + ['hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace', 'hamflick', 'hamsmallmod']
        return tags, f"{name.capitalize()} ({n} ASL): finger(s) flick upward from behind thumb"
    elif 13 <= n <= 15:
        base_h = ['hamfinger23spread', 'hamthumboutmod'] if n == 13 else (['hamfinger2345', 'hamthumbacrossmod'] if n == 14 else ['hamfinger2345', 'hamthumboutmod'])
        tags = base_h + ['hamextfingeru', 'hampalmdl', 'hamneutralspace', 'hamnodding', 'hamsmallmod']
        return tags, f"{name.capitalize()} ({n} ASL): fingers bend toward signer twice"
    elif 16 <= n <= 19:
        unit = n % 10
        tags = ['hamfist', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace', 'hamparbegin', 'hamtwisting', 'hamsmallmod', 'hamreplace'] + asl_digit_tags(unit) + ['hamparend']
        return tags, f"{name.capitalize()} ({n} ASL): 10 handshape twists into digit {unit}"
    elif n == 20:
        tags = ['hampinch12open', 'hamextfingero', 'hampalml', 'hamneutralspace', 'hampinch12', 'hamsmallmod', 'hamrepeatfromstart']
        return tags, "Twenty (20 ASL): L-handshape index and thumb tap closed twice"
    elif n == 21:
        tags = ['hamfinger2', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamneutralspace', 'hamthumb', 'hamnodding', 'hamsmallmod']
        return tags, "Twenty-one (21 ASL): gun shape (L), thumb bends down twice"
    elif n == 22:
        tags = ['hamfinger23', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace', 'hammover', 'hamsmallmod', 'hamrepeatfromstart']
        return tags, "Twenty-two (22 ASL): 2-handshape bounces slightly to the right (double digit)"
    elif n in (30, 40, 50, 60, 70, 80, 90):
        tens_digit = n // 10
        tags = asl_digit_tags(tens_digit) + ['hamparbegin', 'hammover', 'hamsmallmod', 'hamreplace', 'hamceeall', 'hamparend']
        return tags, f"{name.capitalize()} ({n} ASL): digit {tens_digit} transitions into O (zero)"
    elif n == 100:
        tags = ['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamneutralspace', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hamceeall', 'hamparend']
        return tags, "One hundred (100 ASL): 1 handshape transitions forward into C handshape (Roman 100)"
    else:
        # Compound 23-99
        tens_digit = n // 10
        ones_digit = n % 10
        tags = asl_digit_tags(tens_digit) + ['hammover', 'hamsmallmod', 'hamparbegin', 'hamreplace'] + asl_digit_tags(ones_digit) + ['hamparend']
        return tags, f"{name.capitalize()} ({n} ASL): digit {tens_digit} followed by digit {ones_digit}"


# ==============================================================================
# KSL NUMBERS (КЖЯ)
# ==============================================================================
def ksl_digit_tags(d: int) -> list[str]:
    """Single digit 0-9 in Kazakh Sign Language (KRSL)."""
    return rsl_digit_tags(d)


def get_ksl_number(n: int) -> tuple[list[str], str]:
    """Generate KSL HamNoSys tags and Kazakh description for 0..100."""
    name = get_num_name(n, 'kk')
    if n == 0:
        return ksl_digit_tags(0), f"Нөл («0» КЖЯ): дөңгелек «О» пішінді қол кеуде алдында"
    elif 1 <= n <= 5:
        tags = ksl_digit_tags(n)
        desc_map = {
            1: "Бір («1» КЖЯ): сұқ саусақ тік жоғары көтерілген, алақан алға-солға бағытталған",
            2: "Екі («2» КЖЯ): сұқ және ортаңғы саусақтар жоғары көтерілген («V» пішіні)",
            3: "Үш («3» КЖЯ): бас бармақ, сұқ және ортаңғы саусақтар жоғары жайылған",
            4: "Төрт («4» КЖЯ): төрт саусақ тік жоғары, бас бармақ алақанға бүгілген",
            5: "Бес («5» КЖЯ): бес саусақ толықтай ашылып, жайылған"
        }
        return tags, desc_map[n]
    elif 6 <= n <= 9:
        tags = ksl_digit_tags(n)
        desc_map = {
            6: "Алты («6» КЖЯ): төрт саусақ ашық, шынашақ алақанға қарай бүгілген (КЖЯ классикалық санау жүйесі)",
            7: "Жеті («7» КЖЯ): ашық қолдың аты жоқ саусағы бүгілген",
            8: "Сегіз («8» КЖЯ): ашық қолдың ортаңғы саусағы бүгілген",
            9: "Тоғыз («9» КЖЯ): ашық қолдың сұқ саусағы бүгілген"
        }
        return tags, desc_map[n]
    elif n == 10:
        tags = ['hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamneutralspace', 'hamtwisting', 'hamsmallmod']
        return tags, "Он («10» КЖЯ): бас бармағы жоғары көтерілген жұдырықтың екпінді бұрылысы"
    elif 11 <= n <= 19:
        unit = n % 10
        tags = ksl_digit_tags(unit) + ['hammoveo', 'hamsmallmod']
        return tags, f"{name.capitalize()} («{n}» КЖЯ): {unit} саны алға қарай екпінді серпіліспен жасалады"
    elif n in (20, 30, 40, 50, 60, 70, 80, 90):
        tens_digit = n // 10
        tags = ksl_digit_tags(tens_digit) + ['hammover', 'hamsmallmod']
        return tags, f"{name.capitalize()} («{n}» КЖЯ): {tens_digit} саны оңға қарай жылжиды (дөңгелек ондық)"
    elif n == 100:
        tags = ['hampinchall', 'hamfingerstraightmod', 'hamextfingeru', 'hampalml', 'hamneutralspace', 'hammoveo', 'hamarcu', 'hamsmallmod']
        return tags, "Жүз («100» КЖЯ): «Ж» конфигурациясы (үш саусақ ашық) алға қарай доға жасайды"
    else:
        tens_digit = n // 10
        ones_digit = n % 10
        tags = ksl_digit_tags(tens_digit) + ['hammover', 'hamsmallmod', 'hamparbegin', 'hamreplace'] + ksl_digit_tags(ones_digit) + ['hamparend']
        return tags, f"{name.capitalize()} («{n}» КЖЯ): ондық ({tens_digit}0) және бірлік ({ones_digit}) бірізді көрсетіледі"
