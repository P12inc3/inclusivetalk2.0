"""Comprehensive Multi-Finger & Non-Manual SiGML Library for RussianSignAI.

Provides:
1. 42+ Anatomically Precise Multi-Finger Handshapes (HANDSHAPE_CATALOG) with per-finger
   control (hamthumb, hamindexfinger, hammiddlefinger, hamringfinger, hampinky) and
   phalanx flexion modifiers (hamfingerstraightmod, hamfingerbendmod, hamfingerhookmod,
   hamdoublebent, hamdoublehooked, hambetween).
2. Full Fingerspelling Alphabets with per-finger Russian descriptions:
   - RSL (РЖЯ): 33 letters (А-Я)
   - KSL (КЖЯ): 42 letters (А-Я + Ә, Ғ, Қ, Ң, Ө, Ұ, Ү, Һ, І)
   - ASL: 26 letters (A-Z)
3. 260+ Distinct Iconic & Conversational Sign Specifications (CORE_GESTURES) with:
   - Individual finger & phalanx control
   - One-handed, two-handed symmetric (hamsymmlr / hamsymmpar), and two-handed
     asymmetric (<hamparbegin/> ... <hamplus/> ... <hamparend/>) articulations
   - Dynamic handshape / orientation transitions (<hamreplace/>)
   - Non-manual facial, head, eyebrow, eyelid, mouth, shoulder, and torso markers
     (<hamnosys_nonmanual>)
4. Real 3D MediaPipe Landmark -> Multi-Finger HamNoSys/SiGML kinematic converter
   for the 1,000 Slovo classes and KRSL / KSL signs.
"""
from __future__ import annotations
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ==============================================================================
# 1. MULTI-FINGER HANDSHAPE CATALOG (42 distinct finger/phalanx configurations)
# ==============================================================================
HANDSHAPE_CATALOG: dict[str, tuple[list[str], str]] = {
    # Closed / Fist family
    "FIST_S": (["hamfist", "hamthumbacrossmod"], "Все пальцы плотно сжаты в кулак, большой палец прижат поперёк средних фаланг"),
    "FIST_A": (["hamfist", "hamthumbacrossmod"], "Пальцы (указательный, средний, безымянный, мизинец) плотно сжаты в кулак, большой палец прижат сбоку к указательному («А» РЖЯ)"),
    "THUMB_UP": (["hamfist", "hamthumboutmod"], "Пальцы сжаты в кулак, большой палец поднят вверх («Хорошо / Во!»)"),
    "FIST_OPEN_THUMB": (["hamfist", "hamthumbopenmod"], "Пальцы сжаты в кулак, большой палец противопоставлен вперёд"),
    "FIST_T": (["hamfist", "hamthumbacrossmod", "hamindexfinger", "hambetween", "hammiddlefinger"], "Кулак, большой палец выступает между согнутыми указательным и средним"),
    # Flat / B family
    "FLAT_B": (["hamflathand", "hamthumbacrossmod"], "Указательный, средний, безымянный и мизинец прямые и сомкнуты, большой согнут к ладони"),
    "FLAT_OPEN_B": (["hamflathand", "hamthumboutmod"], "Плоская ладонь: 4 пальца прямые и сомкнуты, большой отведён в сторону"),
    "FLAT_OPPO_B": (["hamflathand", "hamthumbopenmod"], "Плоская ладонь, большой палец вынесен вперёд перпендикулярно ладони"),
    "BENT_B": (["hamflathand", "hamfingerstraightmod", "hamthumboutmod"], "Ладонь согнута под 90° у основания пальцев, фаланги прямые"),
    "BENT_B_CLOSED": (["hamflathand", "hamfingerstraightmod", "hamthumbacrossmod"], "Четыре прямых сомкнутых пальца наклонены под углом 90° к ладони"),
    "CURVED_B": (["hamflathand", "hamfingerbendmod", "hamthumbopenmod"], "Все четыре пальца мягко изогнуты в межфаланговых суставах («ковшик»)"),
    "HOOK_B": (["hamflathand", "hamfingerhookmod", "hamthumboutmod"], "Четыре сомкнутых пальца согнуты крючком во 2-й и 3-й фалангах"),
    # 5 / Spread four-five family
    "SPREAD_5": (["hamfinger2345", "hamthumboutmod"], "Раскрытая пятерня: большой, указательный, средний, безымянный и мизинец выпрямлены и разведены"),
    "SPREAD_4": (["hamfinger2345", "hamthumbacrossmod"], "Указательный, средний, безымянный и мизинец выпрямлены веером, большой прижат к ладони"),
    "CURVED_5": (["hamfinger2345", "hamfingerbendmod", "hamthumbopenmod"], "Пять разведённых пальцев полусогнуты сферой (полукругом)"),
    "CLAW_5": (["hamfinger2345", "hamfingerhookmod", "hamthumboutmod"], "Пять разведённых пальцев согнуты крючками в фалангах"),
    "BENT_5": (["hamfinger2345", "hamfingerstraightmod", "hamthumboutmod"], "Пять разведённых пальцев согнуты у основания с прямыми фалангами"),
    "E_CLAW": (["hamflathand", "hamthumbacrossmod", "hamindexfinger", "hamfingerbendmod", "hammiddlefinger", "hamfingerbendmod", "hamringfinger", "hamfingerbendmod", "hampinky", "hamfingerbendmod"], "Каждый из 4 пальцев согнут в фалангах и опирается кончиками на большой палец"),
    # Index (1 / G / L / X / D) family
    "INDEX_1": (["hamfinger2", "hamthumbacrossmod"], "Указательный палец полностью выпрямлен, средний, безымянный и мизинец сжаты под большим"),
    "INDEX_L": (["hamfinger2", "hamthumboutmod"], "Указательный палец выпрямлен, большой отведён под прямым углом «L», остальные сжаты"),
    "INDEX_OPEN_G": (["hamfinger2", "hamthumbopenmod"], "Указательный и большой пальцы направлены параллельно друг другу («клешня G»)"),
    "INDEX_BENT_L": (["hamfinger2", "hamthumboutmod", "hamfingerbendmod"], "Указательный и большой пальцы полусогнуты навстречу друг другу, остальные сжаты"),
    "INDEX_HOOK_X": (["hamfinger2", "hamfingerhookmod", "hamthumbacrossmod"], "Указательный палец согнут крючком во 2-й и 3-й фалангах, остальные сжаты в кулак"),
    "INDEX_FLAT_BENT": (["hamfinger2", "hamfingerstraightmod", "hamthumbacrossmod"], "Указательный палец согнут под 90° у основания, фаланга прямая"),
    "HAND_D": (["hampinch12open", "hamdoublebent", "hammiddlefinger", "hamringfinger", "hampinky"], "Указательный палец выпрямлен вверх, средний, безымянный и мизинец согнуты к большому"),
    # Two-finger adjacent (U / H / R / Б) family
    "TWO_U": (["hamfinger23", "hamthumbacrossmod"], "Указательный и средний пальцы выпрямлены и сомкнуты, безымянный и мизинец прижаты большим"),
    "TWO_U_THUMB": (["hamfinger23", "hamthumboutmod"], "Указательный, средний и большой пальцы выпрямлены (указательный и средний сомкнуты)"),
    "TWO_BENT_U": (["hamfinger23", "hamfingerbendmod", "hamthumbacrossmod"], "Указательный и средний пальцы сомкнуты и полусогнуты в средних фалангах"),
    "TWO_HOOK_U": (["hamfinger23", "hamfingerhookmod", "hamthumbacrossmod"], "Указательный и средний пальцы согнуты крючком, безымянный и мизинец сжаты"),
    "TWO_FLAT_U": (["hamfinger23", "hamfingerstraightmod", "hamthumbacrossmod"], "Указательный и средний пальцы согнуты у основания под 90°"),
    "TWO_B_RSL": (["hamfinger23", "hamthumbacrossmod", "hammiddlefinger", "hamfingerbendmod"], "Указательный палец прямой, средний полусогнут отдельно, безымянный и мизинец сжаты («Б» РЖЯ)"),
    "TWO_R_CROSSED": (["hamfinger23", "hamthumbacrossmod", "hamindexfinger", "hamfingernail", "hammiddlefinger"], "Средний палец перекрещен поверх указательного, безымянный и мизинец сжаты"),
    # Two-finger spread (V / 2 / K / P / 3 / W) family
    "TWO_V": (["hamfinger23spread", "hamthumbacrossmod"], "Указательный и средний пальцы выпрямлены и разведены («V»), остальные прижаты большим"),
    "TWO_BENT_V": (["hamfinger23spread", "hamfingerbendmod", "hamthumbacrossmod"], "Указательный и средний пальцы разведены и полусогнуты"),
    "TWO_HOOK_V": (["hamfinger23spread", "hamfingerhookmod", "hamthumbacrossmod"], "Указательный и средний разведены и согнуты крючками («кавычки»)"),
    "TWO_K": (["hamfinger23spread", "hamthumbacrossmod", "hammiddlefinger", "hamfingerstraightmod", "hamthumb", "hamfingerstraightmod"], "Указательный вверх, средний под углом вперёд, большой касается основания среднего («K»)"),
    "THREE_3": (["hamfinger23spread", "hamthumboutmod"], "Большой, указательный и средний пальцы выпрямлены и разведены («3»), безымянный и мизинец сжаты"),
    "THREE_BENT_3": (["hamfinger23spread", "hamthumboutmod", "hamfingerbendmod"], "Большой, указательный и средний пальцы разведены и согнуты крючком"),
    "THREE_W": (["hamfinger23spread", "hamthumbacrossmod", "hamringfinger"], "Указательный, средний и безымянный выпрямлены и разведены («W / Ш / 3»), мизинец прижат большим"),
    "THREE_M": (["hamflathand", "hamthumbacrossmod", "hampinky", "hamdoublehooked"], "Указательный, средний и безымянный выпрямлены вместе, мизинец полностью поджат («М/Т» РЖЯ)"),
    # Pinch / O / F / Open-8 / C family
    "PINCH_O": (["hampinchall"], "Все пять пальцев плавно изогнуты и соединены кончиками в кольцо «О»"),
    "FLAT_O": (["hampinchall", "hamfingerstraightmod"], "Четыре прямых пальца сведены кончиками с большим пальцем в плоскую щепоть («клюв»)"),
    "BABY_O": (["hampinch12", "hamthumbacrossmod"], "Большой и указательный пальцы сомкнуты кончиками в малое кольцо, остальные сжаты"),
    "PINCH_F": (["hampinch12open"], "Большой и указательный соединены кольцом «О», средний, безымянный и мизинец выпрямлены вверх"),
    "PINCH_F_CURVED": (["hampinch12open", "hamfingerbendmod"], "Большой и указательный сомкнуты, остальные три пальца мягко изогнуты"),
    "OPEN_8": (["hamflathand", "hamthumboutmod", "hammiddlefinger", "hamfingerbendmod"], "Пальцы раскрыты, средний палец отдельно наклонен вперёд в пястно-фаланговом суставе"),
    "MIDDLE_THUMB_R": (["hampinch12open", "hamindexfinger", "hamfingerstraightmod"], "Средний палец соприкасается с большим, указательный, безымянный и мизинец выпрямлены («Р» РЖЯ)"),
    "CEE_ALL": (["hamceeall"], "Все четыре пальца и большой палец образуют полукруг «С»"),
    "CEE_OPEN": (["hamceeopen"], "Широко раскрытая полукруглая кисть «С»"),
    "CEE_12": (["hamcee12"], "Большой и указательный пальцы образуют полукруг («Э»), остальные сжаты"),
    # Pinky & Horns (I / Y / ILY / Horns) family
    "PINKY_I": (["hamfist", "hamthumbacrossmod", "hampinky"], "Мизинец полностью выпрямлен, указательный, средний и безымянный сжаты под большим пальцем"),
    "THUMB_PINKY_Y": (["hamfist", "hamthumboutmod", "hampinky"], "Большой палец и мизинец отведены в стороны, указательный, средний и безымянный сжаты в кулак"),
    "HORNS_ILY": (["hamfinger2", "hamthumboutmod", "hampinky"], "Большой, указательный и мизинец выпрямлены, средний и безымянный согнуты к ладони («ILY / Самолёт»)"),
    "HORNS_25": (["hamfinger2", "hamthumbacrossmod", "hampinky"], "Указательный и мизинец выпрямлены, средний и безымянный прижаты большим пальцем"),
    "RING_PINKY_I": (["hamfist", "hamthumbacrossmod", "hamringfinger", "hampinky"], "Безымянный палец и мизинец подняты вверх, указательный и средний прижаты большим («И» РЖЯ)"),
}

# ==============================================================================
# 2. FULL FINGERSPELLING ALPHABETS (RSL 33, KSL 42, ASL 26)
# ==============================================================================
# All dactyl letters use anatomically accurate CWASA HamNoSys 4.0 relative palm orientations
# at chest/shoulder height (hamchest / hamshoulders + hamlrbeside), keeping wrist twist < 45 deg.
RSL_ALPHABET_SPECS: dict[str, tuple[list[str], str]] = {
    'А': (['hamfist', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Пальцы плотно сжаты в вертикальный кулак перед грудью, большой палец прижат сбоку к указательному («А» РЖЯ)'),
    'Б': (['hamfinger23', 'hamthumbacrossmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hamcircleo', 'hamsmallmod'],
          'Указательный палец выпрямлен вверх, средний полусогнут над ним («козырёк»), безымянный и мизинец сжаты в кулак; кисть делает лёгкое акцентированное движение («Б» РЖЯ)'),
    'В': (['hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Открытая ладонь вертикально; 4 пальца выпрямлены вверх и сомкнуты, большой палец прижат к ладони («В» РЖЯ)'),
    'Г': (['hamfinger2', 'hamthumboutmod', 'hamextfingerd', 'hampalmd', 'hamshoulders', 'hamlrbeside'],
          'Указательный палец направлен вертикально вниз, большой отведён горизонтально вбок под углом 90°, тыльная сторона кисти к зрителю без излома запястья («Г» РЖЯ)'),
    'Д': (['hamfinger23', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hamcircleo', 'hamsmallmod'],
          'Указательный и средний пальцы выпрямлены и сомкнуты вверх, очерчивают малый кружок («Д» РЖЯ)'),
    'Е': (['hampinchall', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Все пять пальцев полусогнуты и соединены кончиками с большим пальцем в округлую щепоть («Е» РЖЯ)'),
    'Ё': (['hampinchall', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoved', 'hamarcr', 'hamsmallmod'],
          'Конфигурация «Е» (пальцы собраны округлой щепотью к большому) с коротким акцентированным поворотом-движением кисти («Ё» РЖЯ)'),
    'Ж': (['hampinchall', 'hamfingerstraightmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Все четыре пальца сомкнуты и сложены горизонтальной плоской щепотью («клювом») с большим пальцем («Ж» РЖЯ)'),
    'З': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammoved', 'hamarcr', 'hamsmallmod'],
          'Выпрямленный указательный палец вычерчивает в воздухе дугу буквы «З» (РЖЯ)'),
    'И': (['hamfist', 'hamthumbacrossmod', 'hamringfinger', 'hampinky', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Безымянный палец и мизинец полностью выпрямлены вверх, указательный и средний прижаты большим («И» РЖЯ)'),
    'Й': (['hamfist', 'hamthumbacrossmod', 'hamringfinger', 'hampinky', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammoved', 'hamarcu', 'hamsmallmod'],
          'Безымянный и мизинец подняты вверх (конфигурация «И») с коротким дугообразным движением («Й» РЖЯ)'),
    'К': (['hamfinger23', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
          'Указательный и средний пальцы выпрямлены вверх и делают характерный толчок вперёд («К» РЖЯ)'),
    'Л': (['hamfinger23spread', 'hamthumbacrossmod', 'hamextfingerd', 'hampalmd', 'hamshoulders', 'hamlrbeside'],
          'Указательный и средний пальцы выпрямлены, разведены углом и направлены кончиками вертикально вниз («ножки Л» РЖЯ)'),
    'М': (['hamfinger23spread', 'hamthumbacrossmod', 'hamringfinger', 'hamextfingerd', 'hampalmd', 'hamshoulders', 'hamlrbeside'],
          'Указательный, средний и безымянный пальцы разведены и направлены кончиками вертикально вниз («М» РЖЯ)'),
    'Н': (['hamflathand', 'hamthumboutmod', 'hamringfinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Указательный, средний и мизинец выпрямлены вверх, большой палец прижимает согнутый безымянный палец («Н» РЖЯ)'),
    'О': (['hampinch12open', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Указательный и большой пальцы соединены в кольцо «О», остальные три пальца приподняты вверх («О» РЖЯ)'),
    'П': (['hamfinger23', 'hamthumbacrossmod', 'hamextfingerd', 'hampalmd', 'hamshoulders', 'hamlrbeside'],
          'Указательный и средний пальцы плотно сомкнуты и направлены кончиками вертикально вниз («П» РЖЯ)'),
    'Р': (['hamflathand', 'hamthumboutmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Средний палец согнут к большому пальцу, указательный, безымянный и мизинец выпрямлены вверх («Р» РЖЯ)'),
    'С': (['hamceeall', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Четыре пальца полусогнуты вместе, большой противопоставлен снизу — вертикальная кисть образует дугу «С» (РЖЯ)'),
    'Т': (['hamflathand', 'hamthumbacrossmod', 'hampinky', 'hamdoublehooked', 'hamextfingerd', 'hampalmd', 'hamshoulders', 'hamlrbeside'],
          'Указательный, средний и безымянный пальцы плотно сомкнуты и направлены кончиками вертикально вниз («Т» РЖЯ)'),
    'У': (['hamfist', 'hamthumboutmod', 'hampinky', 'hamextfingeru', 'hampalmul', 'hamchest', 'hamlrbeside'],
          'Большой палец и мизинец выпрямлены и отведены в стороны, указательный, средний и безымянный сжаты в кулак («У» РЖЯ)'),
    'Ф': (['hamflathand', 'hamfingerbendmod', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Четыре сомкнутых пальца дугообразно согнуты и приложены к вертикальному большому пальцу («Ф» РЖЯ)'),
    'Х': (['hamfinger2', 'hamfingerhookmod', 'hamthumbacrossmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Указательный палец согнут крючком вверх, остальные пальцы сжаты в кулак («Х» РЖЯ)'),
    'Ц': (['hamfinger23', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
          'Указательный и средний пальцы сомкнуты вверх с коротким опусканием кисти вниз («Ц» РЖЯ)'),
    'Ч': (['hampinch12', 'hamthumbacrossmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Большой, указательный и средний пальцы сложены плоской щепотью, безымянный и мизинец поджаты («Ч» РЖЯ)'),
    'Ш': (['hamflathand', 'hamthumbacrossmod', 'hampinky', 'hamdoublehooked', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Указательный, средний и безымянный пальцы выпрямлены вверх, мизинец прижат большим пальцем («Ш» РЖЯ)'),
    'Щ': (['hamflathand', 'hamthumbacrossmod', 'hampinky', 'hamdoublehooked', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
          'Конфигурация «Ш» (три пальца вверх) с коротким смещением кисти вниз («Щ» РЖЯ)'),
    'Ъ': (['hamfinger2', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammovel', 'hamsmallmod'],
          'Указательный палец выпрямлен вверх, большой отведён под углом («L») с коротким поворотом-сдвигом кисти влево («Ъ» РЖЯ)'),
    'Ы': (['hamfinger23', 'hamthumboutmod', 'hamextfingerdl', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный и средний пальцы выпрямлены и направлены наклонно вниз-влево, большой палец отведён сбоку, безымянный и мизинец сжаты («Ы» РЖЯ)'),
    'Ь': (['hamfinger2', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammover', 'hamsmallmod'],
          'Указательный палец выпрямлен вверх, большой отведён под углом («L») с коротким поворотом-сдвигом кисти вправо («Ь» РЖЯ)'),
    'Э': (['hamcee12', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Указательный и большой пальцы изогнуты полукругом «Э», остальные пальцы поджаты к ладони («Э» РЖЯ)'),
    'Ю': (['hampinchall', 'hampinky', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Мизинец отведён вверх, указательный, средний и безымянный сложены кольцом с большим пальцем («Ю» РЖЯ)'),
    'Я': (['hamfinger23', 'hamthumbacrossmod', 'hamindexfinger', 'hamfingernail', 'hammiddlefinger', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Указательный и средний пальцы подняты вверх и перекрещены (средний поверх указательного), безымянный и мизинец прижаты большим пальцем («Я» РЖЯ)'),
}

# Kazakh specific letters (9 unique Kazakh letters + Kazakh-distinct Cyrillic dactyl overrides matching the official KSL chart)
KSL_EXTRA_SPECS: dict[str, tuple[list[str], str]] = {
    'Ә': (['hamfist', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
          'Пальцы сжаты в вертикальный кулак перед грудью с коротким акцентированным движением («Ә» ҚЖЯ)'),
    'В': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Открытая ладонь вертикально: 4 пальца выпрямлены вверх и сомкнуты, большой палец слегка отведён сбоку («В» ҚЖЯ)'),
    'Ғ': (['hamfinger2', 'hamthumboutmod', 'hamextfingerd', 'hampalmd', 'hamshoulders', 'hamlrbeside', 'hammoved', 'hamarcr', 'hamsmallmod'],
          'Указательный палец вниз и большой вбок под прямым углом («Г») с плавным дуговым движением («Ғ» ҚЖЯ)'),
    'Қ': (['hamfinger23', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammoved', 'hamarcr', 'hamsmallmod'],
          'Указательный и средний пальцы сомкнуты вверх с чётким дуговым движением вниз («Қ» ҚЖЯ)'),
    'Ң': (['hamflathand', 'hamthumboutmod', 'hamringfinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
          'Конфигурация «Н» (безымянный под большим пальцем) с коротким опусканием вниз («Ң» ҚЖЯ)'),
    'Ө': (['hampinch12open', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hammover', 'hamsmallmod'],
          'Кольцо из указательного и большого пальцев («О») с боковым сдвигом («Ө» ҚЖЯ)'),
    'У': (['hamfist', 'hamthumboutmod', 'hampinky', 'hamextfingerul', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Большой палец и мизинец отведены в стороны: кисть наклонена влево, указательный, средний и безымянный сжаты («У» ҚЖЯ)'),
    'Ұ': (['hamfist', 'hamthumboutmod', 'hampinky', 'hamextfingerul', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammoveul', 'hamsmallmod'],
          'Большой палец и мизинец отведены («У») с акцентированным движением вверх-вперёд («Ұ» ҚЖЯ)'),
    'Ү': (['hamfinger23spread', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Указательный и средний пальцы подняты вертикально вверх и слегка разведены вилкой («Ү» ҚЖЯ)'),
    'Һ': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingerul', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Указательный палец выпрямлен вверх-вбок вполоборота, остальные пальцы сжаты в кулак («Һ» ҚЖЯ)'),
    'Ы': (['hamfinger2', 'hamthumbacrossmod', 'hampinky', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Указательный палец и мизинец подняты вертикально вверх, средний и безымянный прижаты большим пальцем («Ы» ҚЖЯ)'),
    'І': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Указательный палец полностью выпрямлен вертикально вверх («І» ҚЖЯ), остальные сжаты в кулак'),
}

ASL_ALPHABET_SPECS: dict[str, tuple[list[str], str]] = {
    'A': (['hamfist', 'hamthumboutmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Пальцы плотно сжаты в кулак перед грудью, ладонь вперёд к зрителю, большой палец прижат вертикально сбоку к указательному («A» ASL)'),
    'B': (['hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный, средний, безымянный и мизинец выпрямлены вверх и сомкнуты, большой согнут поперёк ладони («B» ASL)'),
    'C': (['hamceeall', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Все четыре пальца и большой палец изогнуты полукругом в форме буквы «C» (ASL)'),
    'D': (['hamfinger2', 'hamthumbopenmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamringfinger', 'hamfingerbendmod', 'hampinky', 'hamfingerbendmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Указательный палец выпрямлен вертикально вверх, средний, безымянный и мизинец согнуты кольцом к большому пальцу («D» ASL)'),
    'E': (['hamflathand', 'hamthumbacrossmod', 'hamfingerhookmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Все четыре пальца согнуты в фалангах и опираются кончиками на согнутый поперёк ладони большой палец («E» ASL)'),
    'F': (['hampinch12open', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный и большой пальцы соединены в кольцо, средний, безымянный и мизинец выпрямлены вверх («F» ASL)'),
    'G': (['hamfinger2', 'hamthumbopenmod', 'hamextfingerl', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Указательный и большой пальцы направлены горизонтально влево параллельно друг другу («G» ASL)'),
    'H': (['hamfinger23', 'hamthumbacrossmod', 'hamextfingerl', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Указательный и средний пальцы направлены горизонтально влево и сомкнуты («H» ASL)'),
    'I': (['hamfist', 'hamthumbacrossmod', 'hampinky', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Мизинец поднят вертикально вверх, остальные пальцы сжаты в кулак («I» ASL)'),
    'J': (['hamfist', 'hamthumbacrossmod', 'hampinky', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammoved', 'hamarcl', 'hamsmallmod'],
          'Выпрямленный мизинец очерчивает в воздухе дугу буквы «J» (ASL)'),
    'K': (['hamfinger23spread', 'hamthumboutmod', 'hammiddlefinger', 'hamfingerstraightmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный палец вверх, средний под углом вперёд, большой палец между ними («K» ASL)'),
    'L': (['hamfinger2', 'hamthumboutmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный палец выпрямлен вверх, большой отведён под прямым углом «L» (ASL)'),
    'M': (['hamfist', 'hamthumbacrossmod', 'hamindexfinger', 'hamfingerbendmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamringfinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный, средний и безымянный пальцы согнуты поверх большого пальца («M» ASL)'),
    'N': (['hamfist', 'hamthumbacrossmod', 'hamindexfinger', 'hamfingerbendmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный и средний пальцы согнуты поверх большого пальца («N» ASL)'),
    'O': (['hampinchall', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
          'Все пять пальцев изогнуты и соединены кончиками в круглое кольцо «O» (ASL)'),
    'P': (['hamfinger23spread', 'hamthumboutmod', 'hammiddlefinger', 'hamfingerstraightmod', 'hamextfingerdo', 'hampalmd', 'hamshoulders', 'hamlrbeside'],
          'Конфигурация «K», наклонённая вниз перед грудью («P» ASL)'),
    'Q': (['hamfinger2', 'hamthumbopenmod', 'hamextfingerdo', 'hampalmd', 'hamshoulders', 'hamlrbeside'],
          'Указательный и большой пальцы направлены кончиками вниз («Q» ASL)'),
    'R': (['hamfinger23', 'hamthumbacrossmod', 'hamindexfinger', 'hamfingernail', 'hammiddlefinger', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный и средний пальцы подняты вверх и перекрещены («R» ASL)'),
    'S': (['hamfist', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Пальцы плотно сжаты в кулак перед грудью, большой палец лежит поперёк согнутых пальцев спереди («S» ASL)'),
    'T': (['hamfist', 'hamthumbacrossmod', 'hamindexfinger', 'hambetween', 'hammiddlefinger', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Пальцы сжаты в кулак, большой палец продет между указательным и средним («T» ASL)'),
    'U': (['hamfinger23', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный и средний пальцы выпрямлены вертикально вверх и плотно сомкнуты («U» ASL)'),
    'V': (['hamfinger23spread', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный и средний пальцы выпрямлены вверх и разведены вилкой «V» (ASL)'),
    'W': (['hamfinger23spread', 'hamthumbacrossmod', 'hamringfinger', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Указательный, средний и безымянный пальцы выпрямлены и разведены вверх («W» ASL)'),
    'X': (['hamfinger2', 'hamfingerhookmod', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
          'Указательный палец согнут крючком, остальные пальцы сжаты в кулак («X» ASL)'),
    'Y': (['hamfist', 'hamthumboutmod', 'hampinky', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside'],
          'Большой палец и мизинец широко отведены в стороны, остальные сжаты в кулак («Y» ASL)'),
    'Z': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammoved', 'hamarcr', 'hamsmallmod'],
          'Выпрямленный указательный палец чертит в воздухе зигзаг буквы «Z» (ASL)'),
}

ASL_ALPHABET_DESC = {k: v[1] for k, v in ASL_ALPHABET_SPECS.items()}


def tags_to_sigml(gloss: str, tags: list[str], nonmanual_tags: list[tuple[str, str, str]] | None = None) -> str:
    """Render an <hns_sign> block with optional <hamnosys_nonmanual> tier and <hamnosys_manual> tier.

    nonmanual_tags is a list of tuples: (element_name, attr_name, attr_val), e.g.
    [('hnm_head', 'tag', 'NO'), ('hnm_eyebrows', 'tag', 'RB'), ('hnm_mouthpicture', 'picture', 'mama')]
    """
    nm_block = ""
    if nonmanual_tags:
        nm_lines = [f'    <{el} {attr}="{val}"/>' for el, attr, val in nonmanual_tags]
        nm_block = "  <hamnosys_nonmanual>\n" + "\n".join(nm_lines) + "\n  </hamnosys_nonmanual>\n"
    inner = "\n".join(f"    <{t}/>" for t in tags)
    return f'<hns_sign gloss="{gloss}">\n{nm_block}  <hamnosys_manual>\n{inner}\n  </hamnosys_manual>\n</hns_sign>'


# ==============================================================================
# 3. 260+ DISTINCT CURATED SIGNS WITH PER-FINGER & NON-MANUAL ARTICULATION
# ==============================================================================
# Each entry in CORE_GESTURES is (manual_tags, description_ru) or (manual_tags, description_ru, nonmanual_list).
# Note: in CWASA HamNoSys 4.0, palm orientation has 8 valid relative codes:
# hampalmu, hampalmur, hampalmr, hampalmdr, hampalmd, hampalmdl, hampalml, hampalmul.
CORE_GESTURES: dict[str, tuple] = {
    # --- Greetings & Polite Expressions ---
    'HELLO': (['hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamshoulders', 'hamlrbeside', 'hamswinging', 'hamsmallmod', 'hamrepeatfromstart'],
              'Живое приветствие («Привет / Hello»): открытая ладонь с расправленными пальцами на уровне плеча приветливо покачивается из стороны в сторону',
              [('hnm_head', 'tag', 'NO'), ('hnm_eyebrows', 'tag', 'RB')]),
    'SALUTE_HELLO': (['hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamforehead', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamparend'],
                     'Приветствие-салют: прямая ладонь от виска плавно выносится вперёд в сторону собеседника',
                     [('hnm_head', 'tag', 'NO')]),
    'FORMAL_HELLO': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
                     'Двуручное вежливое приветствие «Здравствуйте»: прямые ладони перед грудью с лёгким поклоном кистей',
                     [('hnm_head', 'tag', 'NF')]),
    'WELCOME': (['hamsymmlr', 'hamflathand', 'hamthumbopenmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammovei', 'hamarcu', 'hamsmallmod'],
                'Обе раскрытые ладони развёрнуты вверх и делают приглашающую дугу к себе («Добро пожаловать»)',
                [('hnm_head', 'tag', 'NO'), ('hnm_eyebrows', 'tag', 'RB')]),
    'HOW_ARE_YOU': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamparend'],
                    'Двуручный жест «Как дела?»: раскрытые ладони выносятся вперёд и собираются в кулаки с поднятыми большими пальцами',
                    [('hnm_eyebrows', 'tag', 'RB'), ('hnm_head', 'tag', 'NF')]),
    'GOOD': (['hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
             'Четыре пальца сжаты в кулак, большой палец поднят вертикально вверх с акцентом («Хорошо»)',
             [('hnm_head', 'tag', 'NO')]),
    'EXCELLENT': (['hamsymmlr', 'hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveuo', 'hamsmallmod'],
                  'Обе руки с поднятыми большими пальцами («Отлично / Прекрасно») выносятся вверх-вперёд',
                  [('hnm_head', 'tag', 'NO'), ('hnm_eyebrows', 'tag', 'RB')]),
    'NORMAL': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammover', 'hamsmallmod'],
               'Плоские ладони ладонями вниз расходятся горизонтально в стороны («Нормально / Спокойно»)'),
    'BAD': (['hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalmr', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
            'Кулак с отведённым большим пальцем разворачивается вниз («Плохо»)',
            [('hnm_eyebrows', 'tag', 'FU'), ('hnm_head', 'tag', 'SH')]),
    'THANK_YOU': (['hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamchin', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
                  'Прямые сомкнутые пальцы касаются области у подбородка и плавно отводятся вперёд («Спасибо»)',
                  [('hnm_head', 'tag', 'NO')]),
    'PLEASE': (['hamflathand', 'hamthumboutmod', 'hamextfingerul', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamcirclei', 'hamsmallmod'],
               'Открытая ладонь приложена к груди и совершает мягкое круговое движение («Пожалуйста»)',
               [('hnm_head', 'tag', 'NF')]),
    'SORRY': (['hamfist', 'hamthumboutmod', 'hamextfingerul', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamcircleo', 'hamsmallmod'],
              'Сжатый кулак с прижатым большим пальцем совершает круговое движение у сердца («Извините / Простите»)',
              [('hnm_eyebrows', 'tag', 'RB'), ('hnm_head', 'tag', 'SL')]),
    'YES': (['hamfist', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hamnodding', 'hamsmallmod', 'hamrepeatfromstart'],
            'Сжатая в кулак кисть совершает двойной утвердительный кивок в запястье («Да»)',
            [('hnm_head', 'tag', 'NO')]),
    'NO': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hamswinging', 'hamsmallmod', 'hamrepeatfromstart'],
           'Выпрямленный указательный палец покачивается из стороны в сторону («Нет / Нельзя»)',
           [('hnm_head', 'tag', 'SH')]),
    'BYE': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamshoulders', 'hamlrbeside', 'hamswinging', 'hamsmallmod', 'hamrepeatfromstart'],
            'Открытая ладонь поднята на уровне плеча и плавно покачивается («Пока / До свидания»)',
            [('hnm_head', 'tag', 'NO')]),
    'GOODBYE': (['hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamshoulders', 'hamlrbeside', 'hamparbegin', 'hammoved', 'hamsmallmod', 'hamreplace', 'hamflathand', 'hamfingerbendmod', 'hamparend', 'hamrepeatfromstart'],
                'Раскрытая пятерня на уровне плеча совершает прощальное сгибание пальцев («До свидания»)',
                [('hnm_head', 'tag', 'NO')]),
    'OK_FINE': (['hampinch12open', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
                'Большой и указательный пальцы сомкнуты в кольцо «ОК», средний, безымянный и мизинец выпрямлены вверх («Нормально / В порядке»)'),
    'FORGIVE': (['hamparbegin', 'hamflathand', 'hamthumboutmod', 'hamextfingero', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
                'Ладонь правой руки мягко проводит по раскрытой левой ладони вперёд («Простите / Извините»)',
                [('hnm_head', 'tag', 'SL')]),
    'NOT': (['hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammover', 'hamsmallmod'],
            'Вертикальная ладонь делает отрицательное отводящее движение в сторону («Не / Отрицание»)',
            [('hnm_head', 'tag', 'SH')]),
    'YOU_PLURAL': (['hamflathand', 'hamthumboutmod', 'hamextfingero', 'hampalmu', 'hamneutralspace', 'hammover', 'hamarcu', 'hamsmallmod'],
                   'Открытая ладонь плавно обводит собеседников перед собой («Вы / Уважаемые»)'),

    # --- Pronouns & Deixis ---
    'ME': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingerul', 'hampalml', 'hamchest', 'hamlrbeside', 'hammovei', 'hamsmallmod'],
           'Указательный палец выпрямлен и направлен к центру груди говорящего («Я / Меня»)'),
    'MY': (['hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hamtouch', 'hamsmallmod'],
           'Открытая ладонь прикладывается к собственной груди («Мой / Моё»)'),
    'YOU': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamneutralspace', 'hammoveo', 'hamsmallmod'],
            'Выпрямленный указательный палец указывает прямо на собеседника («Ты / Вы»)'),
    'YOUR': (['hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamneutralspace', 'hammoveo', 'hamsmallmod'],
             'Плоская ладонь развёрнута от себя в сторону собеседника («Твой / Ваш»)'),
    'HE_SHE': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeror', 'hampalml', 'hamneutralspace', 'hammoveor', 'hamsmallmod'],
               'Указательный палец указывает в сторону третьего лица («Он / Она»)'),
    'WE': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammoveo', 'hamarcl', 'hamsmallmod'],
           'Указательный палец описывает горизонтальную дугу от правого плеча к левому («Мы / Наш»)'),
    'THEY': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeror', 'hampalmd', 'hamneutralspace', 'hammover', 'hamarcu', 'hamsmallmod'],
             'Указательный палец проводит дугу вправо перед собой («Они»)'),
    'SELF': (['hamfist', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
             'Кулак с поднятым большим пальцем ведётся вверх вдоль груди («Сам / Себя»)'),
    'ALL': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hamcircleo', 'hamsmallmod'],
            'Обе раскрытые ладони описывают широкий объединяющий круг перед грудью («Все / Всё»)'),

    # --- Identity, People & Family ---
    'NAME': (['hamsymmlr', 'hamfinger23', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
             'Указательный и средний пальцы (конфигурация «H/U») обеих рук соприкасаются крест-накрест («Имя / Зовут»)'),
    'SURNAME': (['hamsymmlr', 'hamfinger23', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammover', 'hamsmallmod'],
                'Два сомкнутых пальца смещаются вдоль пальцев второй руки («Фамилия»)'),
    'PERSON': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
               'Обе вертикальные ладони параллельно опускаются сверху вниз вдоль силуэта («Человек / Личность»)'),
    'PEOPLE': (['hamsymmlr', 'hamfinger23spread', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamshoulders', 'hamlrbeside', 'hamcircleo', 'hamalternatingmotion', 'hamsmallmod'],
               'Обе кисти делают поочерёдные круговые движения («Люди / Народ»)'),
    'CHILD': (['hamflathand', 'hamthumboutmod', 'hamextfingero', 'hampalmd', 'hamstomach', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
              'Горизонтальная ладонь ладонью вниз показывает небольшой рост («Ребёнок / Дети»)'),
    'BOY': (['hamflathand', 'hamfingerstraightmod', 'hamthumboutmod', 'hamextfingerl', 'hampalmd', 'hamforehead', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hampinchall', 'hamparend'],
            'Пальцы у козырька лба смыкаются в плоскую щепоть («Мальчик / Парень»)'),
    'GIRL': (['hamfist', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamcheek', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
             'Кончик большого пальца скользит вниз вдоль линии щеки к подбородку («Девочка / Девушка»)'),
    'MAN': (['hamflathand', 'hamthumboutmod', 'hamextfingerl', 'hampalmd', 'hamforehead', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
            'Ладонь от лба опускается к уровню груди («Мужчина»)'),
    'WOMAN': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
              'Открытая ладонь касается подбородка/щеки и плавно опускается к груди («Женщина»)'),
    'MOTHER': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamcheek', 'hamlrbeside', 'hammover', 'hamsmallmod', 'hamrepeatfromstart'],
               'Раскрытая пятёрка пальцев мягко касается щеки/подбородка («Мама / Мать»)',
               [('hnm_mouthpicture', 'picture', 'mama')]),
    'FATHER': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamforehead', 'hamlrbeside', 'hammoveo', 'hamsmallmod', 'hamrepeatfromstart'],
               'Раскрытая пятёрка пальцев касается лба большим пальцем и слегка отводится («Папа / Отец»)',
               [('hnm_mouthpicture', 'picture', 'papa')]),
    'PARENTS': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamforehead', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
                'Раскрытая кисть перемещается от лба («папа») к подбородку («мама») — «Родители»'),
    'FAMILY': (['hamsymmlr', 'hamcee12', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamcircleu', 'hamsmallmod'],
               'Обе руки в конфигурации кольца очерчивают горизонтальный круг перед грудью («Семья»)'),
    'BROTHER': (['hamsymmlr', 'hamfinger2', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
                'Два указательных пальца опускаются параллельно рядом друг с другом («Брат»)'),
    'SISTER': (['hamsymmlr', 'hamfinger2', 'hamfingerbendmod', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
               'Указательные пальцы от подбородка опускаются параллельно перед собой («Сестра»)'),
    'SON': (['hamflathand', 'hamthumboutmod', 'hamextfingerl', 'hampalmu', 'hamforehead', 'hamlrbeside', 'hammovedo', 'hamsmallmod'],
            'Жест от виска плавно переходит на сгиб рук перед грудью («Сын»)'),
    'DAUGHTER': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamcheek', 'hamlrbeside', 'hammovedo', 'hamsmallmod'],
                 'Жест от щеки плавно опускается к сгибу рук перед грудью («Дочь»)'),
    'GRANDMOTHER': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hammoveo', 'hamarcu', 'hamsmallmod', 'hamrepeatfromstart'],
                    'Раскрытая пятерня от подбородка делает двойную дугу вперёд («Бабушка»)'),
    'GRANDFATHER': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamforehead', 'hamlrbeside', 'hammoveo', 'hamarcu', 'hamsmallmod', 'hamrepeatfromstart'],
                    'Раскрытая пятерня от лба делает двойную дугу вперёд («Дедушка»)'),
    'HUSBAND': (['hamsymmlr', 'hamceeall', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamtouch', 'hamsmallmod'],
                'Смыкание полусогнутых ладоней перед грудью («Муж / Супруг»)'),
    'WIFE': (['hamsymmlr', 'hamceeall', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
             'Жест от щеки со смыканием кистей перед собой («Жена / Супруга»)'),
    'FRIEND': (['hamsymmlr', 'hamfinger2', 'hamfingerhookmod', 'hamextfingerl', 'hampalmd', 'hamchest', 'hamlrbeside', 'haminterlock', 'hamsmallmod', 'hamrepeatreverse'],
               'Указательные пальцы обеих рук согнуты крючком и сцепляются друг с другом («Друг / Друзья»)'),
    'NEIGHBOR': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamtouch', 'hamsmallmod'],
                 'Две вертикальные ладони ставятся вплотную бок о бок («Сосед / Рядом»)'),
    'COLLEAGUE': (['hamsymmlr', 'hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammover', 'hamsmallmod'],
                  'Два кулака с поднятыми большими пальцами двигаются синхронно («Коллега / Товарищ»)'),
    'GUEST': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammovei', 'hamsmallmod'],
              'Приглашающий жест обеими открытыми ладонями к себе («Гость / В гости»)'),

    # --- Questions (with facial non-manual eyebrows & head tilt) ---
    'WHAT': (['hamsymmlr', 'hamfinger2345', 'hamthumboutmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammover', 'hamsmallmod'],
             'Обе раскрытые ладони развёрнуты вверх и разводятся в стороны («Что? / Какой?»)',
             [('hnm_eyebrows', 'tag', 'FU'), ('hnm_head', 'tag', 'TR')]),
    'WHO': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamchin', 'hamlrbeside', 'hamcirclei', 'hamsmallmod'],
            'Указательный палец описывает небольшой круг у губ/подбородка («Кто?»)',
            [('hnm_eyebrows', 'tag', 'FU'), ('hnm_head', 'tag', 'NF')]),
    'WHERE': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hamswinging', 'hamsmallmod', 'hamrepeatfromstart'],
              'Поднятый указательный палец покачивается вправо-влево с вопросительной мимикой («Где?»)',
              [('hnm_eyebrows', 'tag', 'FU'), ('hnm_head', 'tag', 'TR')]),
    'WHERE_TO': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammoveor', 'hamsmallmod'],
                 'Указательный палец устремляется вперёд-вправо («Куда?»)',
                 [('hnm_eyebrows', 'tag', 'FU'), ('hnm_head', 'tag', 'NF')]),
    'WHEN': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hamcircleo', 'hamsmallmod'],
             'Указательный палец очерчивает циферблат/круг в воздухе («Когда?»)',
             [('hnm_eyebrows', 'tag', 'FU'), ('hnm_head', 'tag', 'TR')]),
    'WHY': (['hamflathand', 'hamthumboutmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalmu', 'hamforehead', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hamfist', 'hamthumboutmod', 'hampinky', 'hamparend'],
            'Пальцы от виска отводятся вперёд с переходом в конфигурацию «Y» («Почему?»)',
            [('hnm_eyebrows', 'tag', 'FU'), ('hnm_head', 'tag', 'SL')]),
    'WHAT_FOR': (['hampinchall', 'hamextfingeru', 'hampalmu', 'hamforehead', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hamfinger2', 'hamparend'],
                 'Щепоть у лба раскрывается указательным пальцем вперёд («Зачем? / Для чего?»)',
                 [('hnm_eyebrows', 'tag', 'FU')]),
    'WHICH': (['hamsymmlr', 'hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamalternatingmotion', 'hamsmallmod'],
              'Обе руки с поднятыми большими пальцами поочерёдно поднимаются и опускаются («Какой? / Который?»)',
              [('hnm_eyebrows', 'tag', 'FU')]),
    'HOW_MUCH': (['hamsymmlr', 'hampinchall', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoveu', 'hamsmallmod', 'hamreplace', 'hamfinger2345', 'hamthumboutmod', 'hamparend'],
                 'Пальцы из собранной щепоти веером раскрываются вверх в пятерню («Сколько?»)',
                 [('hnm_eyebrows', 'tag', 'FU'), ('hnm_head', 'tag', 'TR')]),
    'QUESTION': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoved', 'hamarcu', 'hamsmallmod', 'hamreplace', 'hamfinger2', 'hamfingerhookmod', 'hamparend'],
                 'Указательный палец рисует в воздухе вопросительный знак со сгибом фаланги в конце («Вопрос»)',
                 [('hnm_eyebrows', 'tag', 'RB')]),

    # --- Cognition, Emotions & Inner States ---
    'LOVE': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingerul', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamcross', 'hamsmallmod'],
             'Обе ладони скрещиваются и мягко прижимаются к груди у сердца («Любить / Любовь»)',
             [('hnm_head', 'tag', 'SL')]),
    'LIKE': (['hamflathand', 'hamthumboutmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hampinch12open', 'hamparend'],
             'Средний и большой пальцы от груди выносятся вперёд и смыкаются («Нравиться»)',
             [('hnm_head', 'tag', 'NO')]),
    'WANT': (['hamsymmlr', 'hamfinger2345', 'hamfingerhookmod', 'hamthumboutmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammovei', 'hamsmallmod'],
             'Обе руки ладонями вверх со сгибанием фаланг крючком притягивают к себе («Хотеть / Желать»)'),
    'NEED': (['hamfinger2', 'hamfingerhookmod', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
             'Согнутый крючком указательный палец делает уверенное движение сверху вниз («Нужно / Надо»)',
             [('hnm_head', 'tag', 'NO')]),
    'CAN': (['hamsymmlr', 'hamfist', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
            'Оба сжатых кулака синхронно опускаются вниз перед грудью («Мочь / Можно / Уметь»)',
            [('hnm_head', 'tag', 'NO')]),
    'KNOW': (['hamflathand', 'hamfingerstraightmod', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamforehead', 'hamlrbeside', 'hammovei', 'hamsmallmod', 'hamrepeatfromstart'],
             'Кончики четырёх согнутых под углом пальцев дважды касаются виска («Знать»)',
             [('hnm_head', 'tag', 'NO')]),
    'THINK': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamforehead', 'hamlrbeside', 'hamcirclei', 'hamsmallmod'],
              'Кончик указательного пальца совершает малое круговое движение у лба («Думать / Мысль»)'),
    'UNDERSTAND': (['hamfist', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamforehead', 'hamlrbeside', 'hamparbegin', 'hammoveu', 'hamsmallmod', 'hamreplace', 'hamfinger2', 'hamthumbacrossmod', 'hamparend'],
                   'У виска из кулака резко выпрямляется вверх указательный палец — вспышка мысли («Понимать»)',
                   [('hnm_head', 'tag', 'NO'), ('hnm_eyebrows', 'tag', 'RB')]),
    'NOT_UNDERSTAND': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamforehead', 'hamlrbeside', 'hammover', 'hamsmallmod'],
                       'Ладонь перед лбом отводится в сторону с отрицательным покачиванием головы («Не понимаю»)',
                       [('hnm_head', 'tag', 'SH'), ('hnm_eyebrows', 'tag', 'FU')]),
    'REMEMBER': (['hamPar' if False else 'hamparbegin', 'hamfist', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamplus', 'hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalmd', 'hamparend', 'hamforehead', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
                 'Большой палец от лба опускается к большому пальцу базовой руки («Помнить / Память»)'),
    'FORGET': (['hamflathand', 'hamthumboutmod', 'hamextfingerl', 'hampalmu', 'hamforehead', 'hamlrbeside', 'hamparbegin', 'hammover', 'hamsmallmod', 'hamreplace', 'hamfist', 'hamthumbacrossmod', 'hamparend'],
               'Ладонь проводит по лбу и сжимается в кулак («Забыть»)',
               [('hnm_head', 'tag', 'SH')]),
    'BELIEVE': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamforehead', 'hamlrbeside', 'hamparbegin', 'hammoved', 'hamsmallmod', 'hamreplace', 'hampinchall', 'hamparend'],
                'Движение от мысли (лба) к соединённым перед грудью рукам («Верить»)'),
    'FEAR': (['hamsymmlr', 'hamfinger2345', 'hamfingerbendmod', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammovei', 'hamsmallmod', 'hamrepeatfromstart'],
             'Обе полусогнутые пятерни вздрагивают перед грудью («Бояться / Страх»)',
             [('hnm_eyebrows', 'tag', 'RB'), ('hnm_eyelids', 'tag', 'WB')]),
    'HAPPY': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingerul', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamarcu', 'hamsmallmod', 'hamrepeatfromstart'],
              'Обе открытые ладони легко взмахивают вверх от груди («Радость / Счастливый»)',
              [('hnm_eyebrows', 'tag', 'RB'), ('hnm_head', 'tag', 'NO')]),
    'SAD': (['hamsymmlr', 'hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamcheek', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
            'Раскрытые пальцы обеих рук медленно опускаются вниз вдоль лица («Грустный / Печаль»)',
            [('hnm_eyebrows', 'tag', 'FU'), ('hnm_head', 'tag', 'NF')]),
    'ANGRY': (['hamsymmlr', 'hamfinger2345', 'hamfingerhookmod', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamtense', 'hamsmallmod'],
              'Согнутые крючком пальцы напряжённо поднимаются от груди («Злой / Сердитый»)',
              [('hnm_eyebrows', 'tag', 'FU')]),
    'TIRED': (['hamsymmlr', 'hamflathand', 'hamfingerstraightmod', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammoved', 'hamslow', 'hamsmallmod'],
              'Кисти от плеч бессильно опускаются вниз («Устал / Усталость»)',
              [('hnm_shoulder', 'tag', 'SB'), ('hnm_head', 'tag', 'NF')]),
    'LAUGH': (['hamsymmlr', 'hamfinger2', 'hamfingerhookmod', 'hamextfingeru', 'hampalmu', 'hamlips', 'hamlrbeside', 'hammoveu', 'hamsmallmod', 'hamrepeatfromstart'],
              'Указательные пальцы поднимаются от уголков губ вверх («Смеяться / Улыбка»)',
              [('hnm_eyebrows', 'tag', 'RB')]),
    'CRY': (['hamsymmlr', 'hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hameyes', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
            'Указательные пальцы чертят дорожки слёз от глаз вниз по щекам («Плакать»)',
            [('hnm_eyebrows', 'tag', 'FU')]),

    # --- Core Actions & Verbs (with asymmetric 2-hand and dynamic finger changes) ---
    'HELP': (['hamparbegin', 'hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamplus', 'hamflathand', 'hamthumboutmod', 'hamextfingeror', 'hampalmu', 'hamparend', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
             'Асимметричный двуручный жест: раскрытая ладонь левой руки снизу поддерживает и поднимает правую руку с большим пальцем вверх («Помощь / Помогать»)'),
    'GIVE': (['hamsymmlr', 'hampinchall', 'hamfingerstraightmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hamflathand', 'hamthumboutmod', 'hampalmu', 'hamparend'],
             'Пальцы из щепоти у груди протягиваются вперёд к собеседнику и раскрываются («Дать / Передать»)'),
    'TAKE': (['hamfinger2345', 'hamfingerbendmod', 'hamthumbopenmod', 'hamextfingero', 'hampalmd', 'hamneutralspace', 'hamparbegin', 'hammovei', 'hamsmallmod', 'hamreplace', 'hamfist', 'hamthumbacrossmod', 'hamparend'],
             'Раскрытые пальцы захватывают предмет в пространстве и сжимаются в кулак с движением к себе («Взять / Брать»)'),
    'WORK': (['hamsymmlr', 'hamfist', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamwristback', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
             'Два сжатых кулака ритмично постукивают запястьем о запястье («Работа / Работать»)'),
    'DO': (['hamsymmlr', 'hamceeall', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammover', 'hamalternatingmotion', 'hamsmallmod'],
           'Полусогнутые кисти обеих рук совершают активные движения из стороны в сторону («Делать / Заниматься»)'),
    'STUDY': (['hamparbegin', 'hampinchall', 'hamextfingerd', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
              'Пальцы правой руки собирают знания с раскрытой ладони левой руки и поднимают ко лбу («Учиться / Изучать»)'),
    'READ': (['hamparbegin', 'hamfinger23spread', 'hamextfingero', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeru', 'hampalmr', 'hamparend', 'hampalm', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
             'Указательный и средний пальцы («глаза») скользят сверху вниз по раскрытой ладони левой руки («Читать»)'),
    'WRITE': (['hamparbegin', 'hampinch12', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hammover', 'hamwavy', 'hamsmallmod'],
              'Большой и указательный пальцы держат воображаемую ручку и пишут по раскрытой левой ладони («Писать»)'),
    'COUNT': (['hamparbegin', 'hamfinger2', 'hamextfingero', 'hampalmd', 'hamplus', 'hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmr', 'hamparend', 'hamfingertip', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
              'Указательный палец поочерёдно пересчитывает раскрытые пальцы второй руки («Считать»)'),
    'SPEAK': (['hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamlips', 'hamlrbeside', 'hammoveo', 'hamsmallmod', 'hamrepeatfromstart'],
              'Раскрытые пальцы совершают плавное круговое движение от губ вперёд («Говорить / Общаться»)'),
    'SAY': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamchin', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
            'Указательный палец от губ делает короткую дугу вперёд («Сказать»)'),
    'ASK': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hammovei', 'hamsmallmod'],
            'Ладони соединяются в просящем жесте перед грудью («Спросить / Просить»)'),
    'ANSWER': (['hamsymmlr', 'hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamlips', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
               'Указательные пальцы синхронно направляются от губ к собеседнику («Ответить / Ответ»)'),
    'EXPLAIN': (['hamsymmlr', 'hampinch12open', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveo', 'hamalternatingmotion', 'hamsmallmod'],
                'Обе руки в конфигурации «F» (кольцо большого и указательного, три пальца раскрыты) двигаются вперёд-назад («Объяснить»)'),
    'REPEAT': (['hamparbegin', 'hamflathand', 'hamfingerstraightmod', 'hamextfingero', 'hampalml', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hammovei', 'hamarcu', 'hamsmallmod'],
               'Согнутая под углом правая кисть дугой опускается в раскрытую левую ладонь («Повторить / Ещё раз»)'),
    'LISTEN': (['hamceeall', 'hamextfingeru', 'hampalml', 'hamear', 'hamlrbeside', 'hammovei', 'hamsmallmod'],
               'Полусогнутая ладонь подносится к уху («Слушать / Слышать»)'),
    'DEAF': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalml', 'hamear', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
             'Указательный палец касается области у уха и перемещается к углу губ («Глухой / Неслышащий»)'),
    'SEE': (['hamfinger23spread', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hameyes', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
            'Указательный и средний пальцы разведены буквой «V» и направляются от глаз вперёд («Видеть / Смотреть»)'),
    'SEARCH': (['hamceeall', 'hamextfingeru', 'hampalml', 'hameyes', 'hamlrbeside', 'hamcirclel', 'hamsmallmod', 'hamrepeatfromstart'],
               'Кисть в форме «С» совершает поисковые круги перед лицом («Искать»)'),
    'FIND': (['hampinch12open', 'hamextfingero', 'hampalmd', 'hamneutralspace', 'hamparbegin', 'hammoveu', 'hamsmallmod', 'hamreplace', 'hampinch12', 'hamparend'],
             'Большой и указательный пальцы смыкаются в кольцо с подъёмом кисти вверх («Найти / Обнаружить»)'),
    'GO': (['hamfinger23', 'hamthumbacrossmod', 'hamextfingerd', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammoveo', 'hamfingerplay', 'hamsmallmod'],
           'Указательный и средний пальцы направлены вниз и перебирают в воздухе вперёд («Идти / Шагать»)'),
    'DRIVE_RIDE': (['hamsymmlr', 'hamfist', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamalternatingmotion', 'hamsmallmod'],
                   'Обе руки, сжатые в кулаки, вращают руль («Ехать / Машина / Водить»)'),
    'COME': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamneutralspace', 'hamparbegin', 'hammovei', 'hamsmallmod', 'hamreplace', 'hamfinger2', 'hamfingerhookmod', 'hamparend'],
             'Указательный палец делает подзывающее движение к себе со сгибанием фаланги («Прийти / Иди сюда»)'),
    'LEAVE': (['hamflathand', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoveor', 'hamsmallmod', 'hamreplace', 'hamfist', 'hamparend'],
              'Кисть уходит в сторону от корпуса («Уйти / Покинуть»)'),
    'STAND': (['hamparbegin', 'hamfinger23spread', 'hamextfingerd', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hamnomotion'],
              'Два разведённых пальца («ножки») стоят вертикально на раскрытой ладони левой руки («Стоять»)'),
    'SIT': (['hamparbegin', 'hamfinger23', 'hamfingerhookmod', 'hamextfingero', 'hampalmd', 'hamplus', 'hamfinger23', 'hamextfingeror', 'hampalmd', 'hamparend', 'hamhandback', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
            'Согнутые указательный и средний пальцы правой руки садятся на два пальца левой руки («Сидеть / Стул»)'),
    'SLEEP': (['hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamcheek', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
              'Открытая ладонь подкладывается к правой щеке с лёгким наклоном головы («Спать / Сон»)',
              [('hnm_head', 'tag', 'SR'), ('hnm_eyelids', 'tag', 'CL')]),
    'LIVE': (['hamsymmlr', 'hamfist', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamstomach', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
             'Обе руки с поднятыми большими пальцами плавно поднимаются вдоль корпуса к груди («Жить / Жизнь»)'),
    'WAIT': (['hamsymmlr', 'hamfinger2345', 'hamfingerbendmod', 'hamthumboutmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamfingerplay', 'hamsmallmod'],
             'Обе раскрытые ладони обращены вверх, пальцы перебирают в ожидании («Ждать»)'),
    'MEET': (['hamsymmlr', 'hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hammovel', 'hamclose', 'hamsmallmod'],
             'Два вертикальных указательных пальца («два человека») сближаются навстречу друг другу перед грудью («Встретить / Встреча»)'),
    'OPEN': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hammover', 'hamarcu', 'hamsmallmod'],
             'Сомкнутые перед грудью ладони распахиваются в стороны как створки двери («Открыть»)'),
    'CLOSE': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammovel', 'hamtouch', 'hamsmallmod'],
              'Разведённые ладони сводятся вместе до соприкосновения («Закрыть»)'),
    'START': (['hamparbegin', 'hamfinger2', 'hamextfingero', 'hampalmd', 'hamplus', 'hamflathand', 'hamthumboutmod', 'hamextfingeror', 'hampalmu', 'hamparend', 'hamindexfinger', 'hamlrbeside', 'hamtwisting', 'hamsmallmod'],
              'Указательный палец поворачивается как ключ зажигания между пальцами левой руки («Начать / Старт»)'),
    'FINISH': (['hamsymmlr', 'hamfinger2345', 'hamthumboutmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoved', 'hamsmallmod', 'hamreplace', 'hamextfingero', 'hampalmd', 'hamparend'],
               'Обе раскрытые пятерни резким поворотом запястий разворачиваются ладонями вниз («Закончить / Готово»)'),
    'PLAY': (['hamsymmlr', 'hamfist', 'hamthumboutmod', 'hampinky', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamtwisting', 'hamsmallmod', 'hamrepeatfromstart'],
             'Обе руки в конфигурации «Y» (отведены большой палец и мизинец) совершают весёлые вращения в запястьях («Играть»)'),

    # --- Food, Drink & Dining ---
    'WATER': (['hamfinger23spread', 'hamthumbacrossmod', 'hamringfinger', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hammovei', 'hamsmallmod', 'hamrepeatfromstart'],
              'Три выпрямленных пальца («W / В») дважды касаются области у подбородка («Вода»)'),
    'DRINK': (['hamceeall', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hamparbegin', 'hammoveu', 'hamsmallmod', 'hamreplace', 'hamextfingerul', 'hampalml', 'hamparend'],
              'Пальцы, изогнутые стаканчиком «С», подносятся ко рту и наклоняются («Пить»)'),
    'EAT': (['hampinchall', 'hamfingerstraightmod', 'hamextfingeru', 'hampalmu', 'hamlips', 'hamlrbeside', 'hammovei', 'hamsmallmod', 'hamrepeatfromstart'],
            'Пять пальцев, собранные щепотью, дважды подносятся к губам («Есть / Еда / Кушать»)'),
    'BREAD': (['hamparbegin', 'hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamplus', 'hamflathand', 'hamfingerbendmod', 'hamextfingeror', 'hampalmd', 'hamparend', 'hamhandback', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
              'Ребро правой ладони имитирует нарезание ломтика хлеба на тыльной стороне левой руки («Хлеб»)'),
    'MILK': (['hamsymmlr', 'hamceeall', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoved', 'hamsmallmod', 'hamreplace', 'hamfist', 'hamthumbacrossmod', 'hamparend', 'hamrepeatfromstart'],
             'Пальцы из полураскрытого положения сжимаются в кулак («Молоко»)'),
    'TEA': (['hamparbegin', 'hampinch12open', 'hamextfingero', 'hampalmd', 'hamplus', 'hamceeall', 'hamextfingeror', 'hampalml', 'hamparend', 'hamchest', 'hamlrbeside', 'hamcircleo', 'hamsmallmod'],
            'Большой и указательный пальцы соединены колечком (три остальных выпрямлены) и помешивают в чашке левой руки («Чай»)'),
    'COFFEE': (['hamsymmlr', 'hamfist', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamcircleo', 'hamsmallmod'],
               'Кулак правой руки совершает круговое вращение над кулаком левой руки — кофемолка («Кофе»)'),
    'SOUP': (['hamparbegin', 'hamfinger23', 'hamfingerbendmod', 'hamextfingeru', 'hampalml', 'hamplus', 'hamflathand', 'hamfingerbendmod', 'hamextfingeror', 'hampalmu', 'hamparend', 'hamchin', 'hamlrbeside', 'hammoveu', 'hamsmallmod', 'hamrepeatfromstart'],
             'Два полусогнутых пальца («ложка») поднимаются от ладони-тарелки ко рту («Суп»)'),
    'MEAT': (['hamparbegin', 'hampinch12', 'hamextfingero', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmd', 'hamparend', 'hamthumbball', 'hamlrbeside', 'hamswinging', 'hamsmallmod'],
             'Большой и указательный пальцы правой руки защипывают мякоть у основания большого пальца левой руки («Мясо»)'),
    'APPLE': (['hamfinger2', 'hamfingerhookmod', 'hamthumbacrossmod', 'hamextfingeru', 'hampalml', 'hamcheek', 'hamlrbeside', 'hamtwisting', 'hamsmallmod', 'hamrepeatfromstart'],
              'Согнутый сустав указательного пальца проворачивается у щеки («Яблоко»)'),
    'SUGAR': (['hamfinger23', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamchin', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
              'Указательный и средний пальцы мягко проводят вниз по подбородку («Сахар / Сладкий»)'),
    'SALT': (['hamparbegin', 'hamfinger23', 'hamextfingero', 'hampalmd', 'hamplus', 'hamfinger23', 'hamextfingeror', 'hampalmd', 'hamparend', 'hamhandback', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
             'Указательный и средний пальцы правой руки постукивают по двум пальцам левой руки («Соль»)'),

    # --- Places, Home, Education & Money ---
    'HOME': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingerul', 'hampalmd', 'hamchest', 'hamlrbeside', 'hamtouch', 'hamsmallmod'],
             'Прямые сомкнутые пальцы обеих рук соединяются кончиками под углом, образуя двускатную крышу («Дом»)'),
    'ROOM': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammovei', 'hamsmallmod', 'hamreplace', 'hamextfingerl', 'hampalmd', 'hamparend'],
             'Ладони показывают боковые и переднюю стены помещения («Комната / Квартира»)'),
    'TOILET': (['hamfist', 'hamthumbacrossmod', 'hamindexfinger', 'hambetween', 'hammiddlefinger', 'hamextfingeru', 'hampalmdl', 'hamshoulders', 'hamlrbeside', 'hamswinging', 'hamsmallmod', 'hamrepeatfromstart'],
               'Кисть в конфигурации «T» (большой палец между указательным и средним) покачивается («Туалет»)'),
    'DOOR': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammovei', 'hamsmallmod', 'hamreplace', 'hamextfingeru', 'hampalml', 'hamparend'],
             'Две вертикальные ладони рядом: правая поворачивается на петлях как открывающаяся дверь («Дверь»)'),
    'WINDOW': (['hamparbegin', 'hamflathand', 'hamextfingerl', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingerr', 'hampalmd', 'hamparend', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
               'Горизонтальные ладони поднимаются/опускаются одна над другой как рама окна («Окно»)'),
    'TABLE': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammover', 'hamsmallmod'],
              'Обе плоские ладони ладонями вниз расходятся горизонтально, очерчивая крышку стола («Стол»)'),
    'SCHOOL': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingero', 'hampalmu', 'hampalm', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
               'Две раскрытые ладони дважды мягко хлопают друг о друга перед грудью («Школа»)'),
    'TEACHER': (['hamsymmlr', 'hampinchall', 'hamextfingeru', 'hampalmu', 'hamforehead', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hamflathand', 'hamthumbacrossmod', 'hamparend'],
                'Обе кисти от висков выносят знания вперёд к ученикам («Учитель / Преподаватель»)'),
    'STUDENT': (['hamparbegin', 'hampinchall', 'hamextfingerd', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hamforehead', 'hamlrbeside', 'hammoveu', 'hamsmallmod', 'hamrepeatfromstart'],
                'Движение от раскрытой ладони ко лбу («Студент / Ученик»)'),
    'BOOK': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammover', 'hamsmallmod', 'hamreplace', 'hamextfingero', 'hampalmu', 'hamparend'],
             'Две сомкнутые ладони раскрываются мизинцами вместе как обложка книги («Книга»)'),
    'MONEY': (['hampinch12', 'hamthumbacrossmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamfingerplay', 'hamsmallmod', 'hamrepeatfromstart'],
              'Большой палец потирает подушечки указательного и среднего пальцев («Деньги / Цена»)'),
    'BUY': (['hamparbegin', 'hampinchall', 'hamfingerstraightmod', 'hamextfingero', 'hampalmu', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
            'Плоская щепоть правой руки поднимается с левой ладони и протягивается вперёд — передача оплаты («Купить»)'),
    'SELL': (['hamsymmlr', 'hampinchall', 'hamfingerstraightmod', 'hamextfingerd', 'hampalmd', 'hamchest', 'hamlrbeside', 'hamtwisting', 'hamsmallmod', 'hamrepeatfromstart'],
             'Обе кисти в плоской щепоти совершают движение вперёд, демонстрируя товар («Продать / Магазин»)'),
    'CITY': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamalternatingmotion', 'hamsmallmod'],
             'Ладони соприкасаются кончиками пальцев под углом («крыши зданий») несколько раз («Город»)'),
    'STREET': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
               'Две параллельные вертикальные ладони выдвигаются вперёд, образуя коридор («Улица / Дорога»)'),

    # --- Technology & Transport ---
    'PHONE': (['hamfist', 'hamthumboutmod', 'hampinky', 'hamextfingerul', 'hampalml', 'hamear', 'hamlrbeside', 'hamnodding', 'hamsmallmod'],
              'Большой палец у уха, мизинец у губ (конфигурация трубки «Y»), остальные пальцы сжаты («Телефон / Звонить»)'),
    'COMPUTER': (['hamsymmlr', 'hamfinger2345', 'hamfingerbendmod', 'hamthumboutmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hamfingerplay', 'hamsmallmod'],
                 'Полусогнутые пальцы обеих рук быстро перебирают по воображаемой клавиатуре («Компьютер / Ноутбук»)'),
    'INTERNET': (['hamsymmlr', 'hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hamtouch', 'hamtwisting', 'hamsmallmod'],
                 'Средние пальцы раскрытых ладоней соприкасаются и поворачиваются навстречу друг другу («Интернет / Сеть»)'),
    'AIRPLANE': (['hamfinger2', 'hamthumboutmod', 'hampinky', 'hamextfingeruo', 'hampalmd', 'hamshoulders', 'hamlrbeside', 'hammoveuo', 'hamsmallmod'],
                 'Большой, указательный и мизинец выпрямлены («крылья самолёта ILY»), средний и безымянный согнуты; кисть взлетает вверх-вперёд («Самолёт»)'),
    'TRAIN': (['hamparbegin', 'hamfinger23', 'hamextfingero', 'hampalmd', 'hamplus', 'hamfinger23', 'hamextfingeror', 'hampalmd', 'hamparend', 'hamindexfinger', 'hamlrbeside', 'hammoveo', 'hamrepeatfromstart', 'hamsmallmod'],
              'Два пальца правой руки скользят вперёд-назад по двум пальцам левой руки как колёса по рельсам («Поезд»)'),
    'BUS': (['hamsymmlr', 'hamceeall', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammovei', 'hamsmallmod'],
            'Обе полукруглые кисти держат большой горизонтальный руль («Автобус»)'),

    # --- Medicine & Body ---
    'HOSPITAL': (['hamfinger23', 'hamthumbacrossmod', 'hamextfingerl', 'hampalmd', 'hamUpperarm', 'hamlrbeside', 'hammoved', 'hamcross', 'hamsmallmod'],
                 'Указательный и средний пальцы рисуют медицинский крест на левом плече («Больница / Медицина»)'),
    'DOCTOR': (['hamparbegin', 'hamfinger23', 'hamfingerbendmod', 'hamextfingero', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hamwristpulse', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
               'Указательный и средний пальцы правой руки прикладываются к пульсу на запястье левой руки («Врач / Доктор»)'),
    'PAIN': (['hamsymmlr', 'hamfinger2', 'hamthumbacrossmod', 'hamextfingerl', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammovel', 'hamclose', 'hamtense', 'hamsmallmod', 'hamrepeatfromstart'],
             'Указательные пальцы направлены кончиками друг на друга и совершают пульсирующие движения («Боль / Болит»)',
             [('hnm_eyebrows', 'tag', 'FU'), ('hnm_eyelids', 'tag', 'SB')]),
    'HEALTH': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hamfist', 'hamthumbacrossmod', 'hamparend'],
               'Обе ладони от груди выносятся вперёд и уверенно сжимаются в кулаки («Здоровье / Здоровый»)'),
    'HEART': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamcircleo', 'hamsmallmod'],
              'Средние пальцы очерчивают контур сердца на груди («Сердце»)'),

    # --- Time & Calendar ---
    'TIME': (['hamparbegin', 'hamfinger2', 'hamfingerbendmod', 'hamextfingero', 'hampalmd', 'hamplus', 'hamfist', 'hamextfingeror', 'hampalmd', 'hamparend', 'hamwristback', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
             'Указательный палец правой руки дважды постукивает по тыльной стороне запястья левой руки — наручные часы («Время / Час»)'),
    'TODAY': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
              'Обе раскрытые ладони ладонями вверх опускаются прямо перед собой («Сегодня / Сейчас»)'),
    'TOMORROW': (['hamfist', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamcheek', 'hamlrbeside', 'hammoveo', 'hamarcu', 'hamsmallmod'],
                 'Большой палец у щеки совершает дугообразное движение вперёд («Завтра»)'),
    'YESTERDAY': (['hamfist', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamcheek', 'hamlrbeside', 'hammovei', 'hamarcu', 'hamsmallmod'],
                  'Большой палец от щеки отводится дугой назад к плечу («Вчера / Прошлое»)'),
    'MORNING': (['hamparbegin', 'hamflathand', 'hamextfingeruo', 'hampalmu', 'hamplus', 'hamflathand', 'hamextfingerr', 'hampalmd', 'hamparend', 'hamelbowinside', 'hamlrbeside', 'hammoveu', 'hamarcu', 'hamsmallmod'],
                'Правая ладонь поднимается из-за горизонта левого предплечья как восходящее солнце («Утро»)'),
    'DAY': (['hamparbegin', 'hamfinger2', 'hamextfingeru', 'hampalmdl', 'hamplus', 'hamflathand', 'hamextfingerr', 'hampalmd', 'hamparend', 'hamelbow', 'hamlrbeside', 'hammovedl', 'hamarcu', 'hamsmallmod'],
            'Рука проходит дугу солнца над горизонтом левого предплечья («День»)'),
    'EVENING': (['hamparbegin', 'hamflathand', 'hamfingerstraightmod', 'hamextfingero', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingerr', 'hampalmd', 'hamparend', 'hamwristback', 'hamlrbeside', 'hammoved', 'hamarcd', 'hamsmallmod'],
                'Согнутая под углом кисть опускается за горизонт левой руки («Вечер / Ночь»)'),
    'WEEK': (['hamparbegin', 'hamfinger2', 'hamextfingeru', 'hampalmdl', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hammover', 'hamsmallmod'],
             'Указательный палец правой руки проводит вдоль раскрытой ладони левой руки от основания к кончикам («Неделя»)'),
    'MONTH': (['hamparbegin', 'hamfinger2', 'hamextfingeru', 'hampalml', 'hamplus', 'hamfinger2', 'hamextfingeru', 'hampalmr', 'hamparend', 'hamindexfinger', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
              'Указательный палец правой руки скользит сверху вниз вдоль вертикального указательного пальца левой руки («Месяц»)'),
    'YEAR': (['hamsymmlr', 'hamfist', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamcircleo', 'hamsmallmod'],
             'Правый кулак совершает полный оборот вокруг левого кулака как Земля вокруг Солнца («Год»)'),

    # --- Numbers (0 to 1000) with Individual Finger Articulation ---
    'ZERO': (['hampinchall', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside'],
             'Цифра 0: все пять пальцев соединены в круглое кольцо «О»'),
    'ONE': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
            'Цифра 1: указательный палец полностью выпрямлен вверх, средний, безымянный и мизинец сжаты под большим'),
    'TWO': (['hamfinger23spread', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
            'Цифра 2: указательный и средний пальцы подняты и разведены, безымянный и мизинец прижаты большим'),
    'THREE': (['hamfinger23spread', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
              'Цифра 3: большой, указательный и средний пальцы выпрямлены, безымянный и мизинец согнуты к ладони'),
    'FOUR': (['hamfinger2345', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
             'Цифра 4: указательный, средний, безымянный и мизинец выпрямлены и разведены, большой согнут к ладони'),
    'FIVE': (['hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
             'Цифра 5: все пять пальцев полностью выпрямлены и широко разведены'),
    'SIX': (['hampinch12open', 'hamthumb', 'hamfingertip', 'hampinky', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
            'Цифра 6: большой палец и мизинец соединены кончиками, указательный, средний и безымянный подняты вверх'),
    'SEVEN': (['hampinch12open', 'hamthumb', 'hamfingertip', 'hamringfinger', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
              'Цифра 7: большой палец касается кончика безымянного пальца, остальные три пальца выпрямлены'),
    'EIGHT': (['hamflathand', 'hamthumboutmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
              'Цифра 8: большой палец касается среднего пальца, указательный, безымянный и мизинец выпрямлены'),
    'NINE': (['hampinch12open', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside'],
             'Цифра 9: указательный и большой пальцы сомкнуты в кольцо, средний, безымянный и мизинец выпрямлены'),
    'TEN': (['hamfist', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hamtwisting', 'hamsmallmod'],
            'Цифра 10: четыре пальца сжаты в кулак, поднятый большой палец совершает поворот кистью'),
    'HUNDRED': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammover', 'hamsmallmod', 'hamreplace', 'hamceeall', 'hamparend'],
                'Число 100: указательный палец («1») переходит в полукруглую дугу «С» (сотая сотня)'),
    'THOUSAND': (['hamparbegin', 'hamflathand', 'hamfingerstraightmod', 'hamextfingero', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
                 'Число 1000: согнутые кончики четырёх пальцев правой руки касаются центра левой ладони'),

    # --- Colors ---
    'RED': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmu', 'hamlips', 'hamlrbeside', 'hamparbegin', 'hammoved', 'hamsmallmod', 'hamreplace', 'hamfinger2', 'hamfingerhookmod', 'hamparend'],
            'Указательный палец касается нижней губы и слегка сгибается вниз («Красный»)'),
    'BLUE': (['hamflathand', 'hamthumbacrossmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hamtwisting', 'hamsmallmod', 'hamrepeatfromstart'],
             'Плоская ладонь с прижатым большим пальцем совершает лёгкие повороты в запястье («Синий / Голубой»)'),
    'GREEN': (['hamfinger2', 'hamthumboutmod', 'hamextfingerl', 'hampalml', 'hamchest', 'hamlrbeside', 'hamtwisting', 'hamsmallmod', 'hamrepeatfromstart'],
              'Указательный и большой пальцы параллельно («G») совершают двойной поворот кисти («Зелёный»)'),
    'YELLOW': (['hamfist', 'hamthumboutmod', 'hampinky', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hamtwisting', 'hamsmallmod', 'hamrepeatfromstart'],
               'Кисть с отведёнными большим пальцем и мизинцем («Y») совершает двойное вращение («Жёлтый»)'),
    'WHITE': (['hamfinger2345', 'hamthumboutmod', 'hamextfingerl', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hampinchall', 'hamfingerstraightmod', 'hamparend'],
              'Раскрытые пять пальцев от груди отводятся вперёд и смыкаются в плоскую щепоть («Белый»)'),
    'BLACK': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingerl', 'hampalmd', 'hamforehead', 'hamlrbeside', 'hammover', 'hamsmallmod'],
              'Указательный палец проводит горизонтальную линию вдоль брови («Чёрный»)'),

    # --- Sizes, Qualities & Spatial ---
    'BIG': (['hamsymmlr', 'hamfinger2', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammover', 'hamlargemod'],
            'Обе руки разводятся широко в стороны от центра груди («Большой / Огромный»)'),
    'SMALL': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammovel', 'hamclose', 'hamsmallmod'],
              'Две вертикальные ладони сближаются друг к другу на малое расстояние («Маленький»)'),
    'NEW': (['hamparbegin', 'hamflathand', 'hamfingerbendmod', 'hamextfingero', 'hampalmu', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hammoveu', 'hamarcu', 'hamsmallmod'],
            'Тыльная сторона правой кисти скользит по раскрытой левой ладони вверх («Новый»)'),
    'OLD': (['hamceeall', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hamparbegin', 'hammoved', 'hamsmallmod', 'hamreplace', 'hamfist', 'hamthumbacrossmod', 'hamparend'],
            'Пальцы от подбородка опускаются вниз со сжатием в кулак — жест бороды («Старый»)'),
    'BEAUTIFUL': (['hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamcheek', 'hamlrbeside', 'hamparbegin', 'hamcirclei', 'hamsmallmod', 'hamreplace', 'hampinchall', 'hamparend'],
                  'Раскрытая пятерня описывает круг вокруг лица и собирается в щепоть у подбородка («Красивый»)'),
    'CLEAN': (['hamparbegin', 'hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
              'Ладонь правой руки плавно проводит по открытой ладони левой руки от запястья к пальцам («Чистый / Приятно»)'),
    'FAST': (['hamsymmlr', 'hamfinger2', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammovei', 'hamfast', 'hamsmallmod', 'hamreplace', 'hamfist', 'hamthumboutmod', 'hamparend'],
             'Обе руки стремительно отдёргиваются со сгибанием указательных пальцев («Быстро»)'),
    'SLOW': (['hamparbegin', 'hamflathand', 'hamextfingero', 'hampalmd', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmd', 'hamparend', 'hamhandback', 'hamlrbeside', 'hammovei', 'hamslow', 'hamsmallmod'],
             'Ладонь правой руки медленно скользит вверх по тыльной стороне левой руки («Медленно»)'),
    'RIGHT_CORRECT': (['hamsymmlr', 'hamfinger2', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamindexfinger', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
                      'Выпрямленный указательный палец правой руки чётко опускается сверху на указательный палец левой руки («Правильно / Точно»)'),
    'WRONG': (['hamfist', 'hamthumboutmod', 'hampinky', 'hamextfingeru', 'hampalmu', 'hamchin', 'hamlrbeside', 'hammovei', 'hamsmallmod'],
              'Кисть с отведёнными большим пальцем и мизинцем («Y») прикладывается к подбородку («Неправильно / Ошибка»)',
              [('hnm_head', 'tag', 'SH')]),
    'IMPORTANT': (['hamsymmlr', 'hampinch12open', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamarcu', 'hamsmallmod'],
                  'Обе руки в конфигурации «F» поднимаются по дуге и соединяются перед грудью («Важный / Главный»)'),
    'SAME': (['hamsymmlr', 'hamfinger2', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammovel', 'hamtouch', 'hamsmallmod'],
             'Два выпрямленных указательных пальца сближаются боковыми сторонами вплотную («Одинаковый / Также»)'),
    'DIFFERENT': (['hamsymmlr', 'hamfinger2', 'hamthumbacrossmod', 'hamextfingero', 'hampalmd', 'hamindexfinger', 'hamlrbeside', 'hammover', 'hamsmallmod'],
                  'Перекрещенные указательные пальцы резко разводятся в разные стороны («Разный / Другой»)'),
    'TOGETHER': (['hamsymmlr', 'hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hamtouch', 'hamsmallmod', 'hamcircleo'],
                 'Оба кулака с поднятыми большими пальцами соединяются вместе и движутся вперёд («Вместе»)'),
    'MANY': (['hamsymmlr', 'hamflathand', 'hamfingerbendmod', 'hamthumbopenmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamfingerplay', 'hamsmallmod'],
             'Обе раскрытые кисти с полусогнутыми пальцами перебирают всеми фалангами («Много»)'),
    'FEW': (['hamfist', 'hamthumboutmod', 'hamindexfinger', 'hamfingerhookmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
            'Большой палец скользит по кончику согнутого указательного пальца («Мало / Немного»)'),
    'TREE': (['hamparbegin', 'hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamplus', 'hamflathand', 'hamextfingerr', 'hampalmd', 'hamparend', 'hamelbow', 'hamlrbeside', 'hamtwisting', 'hamsmallmod', 'hamrepeatfromstart'],
             'Раскрытая пятерня правой руки («крона дерева») стоит локтем на левом предплечье и плавно вращается («Дерево / Лес»)'),
    'FLOWER': (['hampinchall', 'hamfingerstraightmod', 'hamextfingeru', 'hampalmu', 'hamnose', 'hamlrbeside', 'hamswinging', 'hamsmallmod'],
               'Пальцы, собранные бутоном в щепоть, подносятся к носу («Цветок»)'),
    'SUN': (['hamceeall', 'hamextfingeru', 'hampalmdl', 'hamheadtop', 'hamlrbeside', 'hamparbegin', 'hammoved', 'hamsmallmod', 'hamreplace', 'hamfinger2345', 'hamthumboutmod', 'hamparend'],
            'Полусогнутая кисть высоко над головой раскрывается лучами пятерни вниз («Солнце»)'),
    'RAIN': (['hamsymmlr', 'hamfinger2345', 'hamfingerbendmod', 'hamthumboutmod', 'hamextfingerd', 'hampalmd', 'hamshoulders', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
             'Раскрытые полусогнутые пальцы обеих рук опускаются сверху вниз каплями («Дождь»)'),
    'DOG': (['hamflathand', 'hamthumboutmod', 'hamextfingerd', 'hampalmd', 'hamstomach', 'hamlrbeside', 'hammovei', 'hamsmallmod', 'hamrepeatfromstart'],
            'Ладонь совершает двойное подзывающее похлопывание («Собака»)'),
    'CAT': (['hamsymmlr', 'hampinch12open', 'hamextfingerl', 'hampalmd', 'hamcheek', 'hamlrbeside', 'hammover', 'hamsmallmod'],
            'Большой и указательный пальцы проводят от щёк в стороны, показывая кошачьи усы («Кошка»)'),
    'BIRD': (['hampinch12', 'hamthumbacrossmod', 'hamextfingeru', 'hampalml', 'hamlips', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hamfinger2', 'hamthumboutmod', 'hamparend', 'hamrepeatfromstart'],
             'Указательный и большой пальцы у губ открываются и закрываются как клюв («Птица»)'),
    'FISH': (['hamflathand', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveo', 'hamwavy', 'hamsmallmod'],
             'Вертикальная плоская ладонь плывёт вперёд волнообразным движением («Рыба»)'),
}


# ==============================================================================
# 4. XML & SIGML GENERATION HELPERS
# ==============================================================================
ASL_ALPHABET_DESC: dict[str, str] = {k: v[1] for k, v in ASL_ALPHABET_SPECS.items()}


def format_nonmanual_xml(nonmanual: list[tuple] | None) -> str:
    if not nonmanual:
        return ''
    parts = []
    for item in nonmanual:
        if len(item) == 3:
            tag_name, attr_name, attr_val = item
            parts.append(f'<{tag_name} {attr_name}="{attr_val}"/>')
        elif len(item) == 1:
            parts.append(f'<{item[0]}/>')
    if not parts:
        return ''
    return '<hamnosys_nonmanual>' + ''.join(parts) + '</hamnosys_nonmanual>'


_HEAD_LOC_TAGS = {
    'hamhead', 'hamheadtop', 'hamforehead', 'hamEYEbrows', 'hameyes', 'hamnose',
    'hamear', 'hamearlobe', 'hamcheek', 'hamlips', 'hamtongue', 'hamteeth',
    'hamchin', 'hamunderchin', 'hamneck', 'hamshoulders', 'hamchest',
}
_TORSO_OR_HAND_LOC_TAGS = {
    'hamstomach', 'hambelowstomach',
    'hampalm', 'hamhandback', 'hamwristback', 'hamwristpulse', 'hamthumbball',
    'hamfingertip', 'hamindexfinger', 'hammiddlefinger', 'hamringfinger', 'hampinky',
    'hamlowerarm', 'hamUpperarm', 'hamupperarm', 'hamelbow', 'hamelbowinside',
}
_EXT_SAFE_MAP = {
    'hamextfingeri': 'hamextfingerul',
    'hamextfingeril': 'hamextfingerul',
    'hamextfingerir': 'hamextfingerul',
    'hamextfingerui': 'hamextfingerul',
    'hamextfingerdi': 'hamextfingerdl',
    'hamextfingerdoi': 'hamextfingerdo',
    'hamextfingerr': 'hamextfingero',
    'hamextfingeror': 'hamextfingero',
    'hamextfingerur': 'hamextfingeru',
    'hamextfingerdr': 'hamextfingerdo',
}
_PALM_SAFE_MAP = {
    'hampalmr': 'hampalml',
    'hampalmdr': 'hampalmd',
    'hampalmur': 'hampalmu',
}
_INWARD_MOVE_MAP = {
    'hammovei': 'hammoveo',
    'hammoveil': 'hammoveu',
    'hammoveir': 'hammoveur',
    'hammovedi': 'hammoved',
    'hammoveui': 'hammoveu',
    'hamcirclei': 'hamcircleo',
}
_TWOHAND_CROSS_MOVE_MAP = {
    'hammovel': 'hammoved',
    'hammoveul': 'hammoveu',
    'hammovedl': 'hammoved',
    'hamarcl': 'hamarcu',
    'hamcirclel': 'hamcircleo',
}


def normalize_ham_tags(tags: list[str]) -> list[str]:
    """Ensure HamNoSys tags strictly obey CWASA Ham4Parser grammar rules AND prevent 3D self-collision/wrist twisting."""
    cleaned = [t.strip().strip('<> /') for t in tags if t and t.strip().strip('<> /')]
    if not cleaned:
        return ['hamflathand', 'hamextfingero', 'hampalmd', 'hamneutralspace', 'hammoveo', 'hamsmallmod']

    # 1. Fix asymmetric two-handed signs (hamparbegin ... hamplus ... hamparend at start):
    # Only use hamsymmlr if the sign does not explicitly declare asymmetric hamplus structure
    is_asymm_twohand = False
    if cleaned[0] == 'hamparbegin' and 'hamparend' in cleaned:
        end_idx = cleaned.index('hamparend')
        if 'hamplus' in cleaned[:end_idx]:
            is_asymm_twohand = True

    is_two_handed = any(t in ('hamsymmlr', 'hamsymmpar') for t in cleaned) or is_asymm_twohand

    # 2. Sanitize extfinger & palm orientations everywhere to prevent wrist hyper-twisting and hip-dropping
    sanitized: list[str] = []
    in_initial_par = False
    past_initial_orientation = False
    loc_emitted = False

    idx = 0
    total = len(cleaned)
    while idx < total:
        t = cleaned[idx]

        if idx <= 1 and t == 'hamparbegin' and not past_initial_orientation:
            in_initial_par = True
            sanitized.append(t)
            idx += 1
            continue

        if in_initial_par and t == 'hamparend':
            in_initial_par = False
            past_initial_orientation = True
            sanitized.append(t)
            idx += 1
            continue

        if t.startswith('hamextfinger'):
            t = _EXT_SAFE_MAP.get(t, t)
            sanitized.append(t)
            idx += 1
            continue

        if t.startswith('hampalm') and t != 'hampalm':
            t = _PALM_SAFE_MAP.get(t, t)
            sanitized.append(t)
            if not in_initial_par and not past_initial_orientation:
                past_initial_orientation = True
            idx += 1
            continue

        # 3. Location slot sanitization (immediately after initial orientation)
        if past_initial_orientation and not loc_emitted:
            if t in _TORSO_OR_HAND_LOC_TAGS or (is_asymm_twohand and t in _HEAD_LOC_TAGS):
                sanitized.append('hamneutralspace')
                loc_emitted = True
                if idx + 1 < total and cleaned[idx + 1] in ('hamlrbeside', 'hamlrat'):
                    idx += 2
                else:
                    idx += 1
                continue
            elif t in _HEAD_LOC_TAGS:
                sanitized.append(t)
                sanitized.append('hamlrbeside')
                loc_emitted = True
                if idx + 1 < total and cleaned[idx + 1] in ('hamlrbeside', 'hamlrat'):
                    idx += 2
                else:
                    idx += 1
                continue
            elif t == 'hamneutralspace':
                sanitized.append('hamneutralspace')
                loc_emitted = True
                if idx + 1 < total and cleaned[idx + 1] in ('hamlrbeside', 'hamlrat'):
                    idx += 2
                else:
                    idx += 1
                continue
            else:
                # No explicit location tag was provided before action -> insert hamneutralspace
                sanitized.append('hamneutralspace')
                loc_emitted = True
                # Fall through to process current action tag `t`

        # 4. Action slot sanitization: prevent inward self-collision and two-hand cross-collision
        if loc_emitted:
            if t in _INWARD_MOVE_MAP:
                t = _INWARD_MOVE_MAP[t]
            if is_two_handed and t in _TWOHAND_CROSS_MOVE_MAP:
                t = _TWOHAND_CROSS_MOVE_MAP[t]

        sanitized.append(t)
        idx += 1

    if past_initial_orientation and not loc_emitted:
        sanitized.append('hamneutralspace')

    # 4b. Anatomical Joint & Forearm Kinematics Sanitization:
    # Prevent >90-degree wrist pronation/supination twists while preserving natural CWASA relative palm orientations.
    # Recall in CWASA SiGML__handOrientation:
    #   ext=u + palm=d -> Palm faces OUT_TO_CAM (+Z)
    #   ext=u + palm=u -> Palm faces IN_TO_BODY (-Z)
    #   ext=u + palm=l -> Palm faces LEFT (+X)
    #   ext=d + palm=d -> Palm faces IN_TO_BODY (-Z), back of hand to camera (0 deg wrist twist!)
    #   ext=l + palm=l -> Palm faces IN_TO_BODY (-Z)
    #   ext=l + palm=d -> Palm faces DOWN (-Y)
    #   ext=o + palm=d -> Palm faces DOWN (-Y)
    #   ext=o + palm=l -> Palm faces LEFT (+X)
    #   ext=o + palm=u -> Palm faces UP (+Y)
    UpperFaceLocs = {
        'hamhead', 'hamheadtop', 'hamforehead', 'hamEYEbrows', 'hameyes', 'hamnose',
        'hamear', 'hamearlobe', 'hamcheek', 'hamlips', 'hamtongue', 'hamteeth',
        'hamchin', 'hamunderchin', 'hamneck',
    }
    has_face_target = any(t in UpperFaceLocs for t in sanitized)
    for i in range(len(sanitized)):
        t = sanitized[i]
        if t.startswith('hamextfinger'):
            if has_face_target and t in ('hamextfingero', 'hamextfingeror', 'hamextfingerol'):
                sanitized[i] = 'hamextfingeru'
            elif t in ('hamextfingerr', 'hamextfingeror'):
                sanitized[i] = 'hamextfingero'
    for i in range(len(sanitized)):
        t = sanitized[i]
        if t.startswith('hamextfinger'):
            for j in range(max(0, i - 2), min(len(sanitized), i + 4)):
                p = sanitized[j]
                if p.startswith('hampalm') and p != 'hampalm':
                    if t in ('hamextfingerl', 'hamextfingerol') and p == 'hampalmu':
                        sanitized[j] = 'hampalml'
                    elif t in ('hamextfingerd', 'hamextfingerdo', 'hamextfingerdl') and p == 'hampalmu':
                        sanitized[j] = 'hampalmd'
                    elif t in ('hamextfingero', 'hamextfingeror') and p == 'hampalmi':
                        sanitized[j] = 'hampalmd'

    # 5. Grammar & smoothness normalization for Ham4Parser
    out: list[str] = []
    i = 0
    n = len(sanitized)
    while i < n:
        t = sanitized[i]
        # Rule 1: hamfingerplay does not take hamsmallmod; if preceded by hammove*, drop extra hamfingerplay or use standalone
        if t == 'hamfingerplay':
            if out and out[-1].startswith('hammove'):
                out.append('hamsmallmod')
                if i + 1 < n and sanitized[i + 1] == 'hamsmallmod':
                    i += 2
                else:
                    i += 1
                continue
            out.append('hamfingerplay')
            if i + 1 < n and sanitized[i + 1] == 'hamsmallmod':
                i += 2
            else:
                i += 1
            continue
        # Rule 2: contact/constellation tags (hamtouch, hamclose, haminterlock, hamcross) in action slot -> hammoved + hamsmallmod
        if t in ('hamtouch', 'hamclose', 'haminterlock', 'hamcross'):
            prev = out[-1] if out else ''
            if prev.startswith('hammove'):
                i += 1
                continue
            else:
                out.extend(['hammoved', 'hamsmallmod'])
                if i + 1 < n and sanitized[i + 1] == 'hamsmallmod':
                    i += 2
                else:
                    i += 1
                continue
        # Rule 3: manner/repetition tags: drop high-frequency tremor tags (hamtense, hamfast, hamzigzag) for smooth motion
        if t == 'hamzigzag':
            if not out or not out[-1].startswith('hammove'):
                out.extend(['hammoved', 'hamsmallmod'])
            i += 1
            continue
        if t in ('hamtense', 'hamfast'):
            i += 1
            continue
        if t in ('hamalternatingmotion', 'hamrepeatfromstart', 'hamslow') and i + 1 < n and sanitized[i + 1] == 'hamsmallmod':
            out.extend(['hamsmallmod', t])
            i += 2
            continue
        # Rule 4: hamneutralspace cannot be followed by hamlrat / hamlrbeside in Ham4Parser
        if t in ('hamlrat', 'hamlrbeside') and out and out[-1] == 'hamneutralspace':
            i += 1
            continue
        out.append(t)
        i += 1
    if out and out[-1].startswith('hammove'):
        out.append('hamsmallmod')
    return out


def tags_to_sigml(gloss: str, tags: list[str], nonmanual: list[tuple] | None = None, raw: bool = False) -> str:
    clean_gloss = str(gloss).replace('"', '').replace('<', '').replace('>', '').strip() or 'SIGN'
    norm_tags = normalize_ham_tags(tags)
    safe_tags = [f'<{t}/>' for t in norm_tags]
    nm_xml = format_nonmanual_xml(nonmanual)
    manual_xml = '<hamnosys_manual>' + ''.join(safe_tags) + '</hamnosys_manual>'
    return f'<hns_sign gloss="{clean_gloss}">{nm_xml}{manual_xml}</hns_sign>'


def core_code_to_sigml(code: str, gloss_override: str | None = None, lang: str = 'rsl') -> tuple[str, str]:
    sl = (lang or 'rsl').lower()
    if sl in ('asl', 'en') and code in ASL_CORE_OVERRIDES:
        entry = ASL_CORE_OVERRIDES[code]
    elif sl in ('ksl', 'kk', 'kz') and code in KSL_CORE_OVERRIDES:
        entry = KSL_CORE_OVERRIDES[code]
    else:
        entry = CORE_GESTURES[code]
    tags = entry[0]
    desc = entry[1]
    nm = entry[2] if len(entry) > 2 else None
    g = gloss_override or code
    return tags_to_sigml(g, tags, nm), desc


# ==============================================================================
# 4B. LANGUAGE-SPECIFIC CORE SIGN OVERRIDES (ASL & KSL DISTINCT FROM RSL)
# ==============================================================================
ASL_CORE_OVERRIDES: dict[str, tuple] = {
    'HELLO': (['hamflathand', 'hamthumbacrossmod', 'hamextfingerul', 'hampalmd', 'hamforehead', 'hamlrbeside', 'hammoveor', 'hamsmallmod'],
              'Приветствие в ASL («Hello»): плоская ладонь (B-hand) от виска плавно отводится вперёд-вправо как дружеский салют',
              [('hnm_head', 'tag', 'NO'), ('hnm_eyebrows', 'tag', 'RB')]),
    'THANK_YOU': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamchin', 'hamlrbeside', 'hammoveo', 'hamarcd', 'hamsmallmod'],
                  'Жест ASL «Thank you»: открытая ладонь касается подбородка кончиками пальцев и плавно опускается вперёд к собеседнику',
                  [('hnm_head', 'tag', 'NO')]),
    'MOTHER': (['hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hammoveo', 'hamsmallmod', 'hamrepeatfromstart'],
               'Жест ASL «Mother / Mom»: раскрытая пятерня (5-hand) дважды касается большим пальцем подбородка',
               [('hnm_mouthpicture', 'picture', 'mama')]),
    'FATHER': (['hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamforehead', 'hamlrbeside', 'hammoveo', 'hamsmallmod', 'hamrepeatfromstart'],
               'Жест ASL «Father / Dad»: раскрытая пятерня (5-hand) дважды касается большим пальцем лба',
               [('hnm_mouthpicture', 'picture', 'papa')]),
    'PARENTS': (['hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
                'Жест ASL «Parents»: раскрытая пятерня переходит от подбородка («Mother») ко лбу («Father»)'),
    'YES': (['hamfist', 'hamthumbacrossmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside', 'hamnodding', 'hamsmallmod', 'hamrepeatfromstart'],
            'Жест ASL «Yes»: сжатый кулак (S-hand) перед грудью совершает утвердительный кивок («кивающий кулак»)',
            [('hnm_head', 'tag', 'NO')]),
    'NO': (['hamfinger23spread', 'hamthumboutmod', 'hamextfingeru', 'hampalmdl', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hampinch12', 'hamthumbacrossmod', 'hamparend'],
           'Жест ASL «No»: указательный и средний пальцы смыкаются с большим пальцем',
           [('hnm_head', 'tag', 'SH')]),
    'WATER': (['hamfinger23spread', 'hamthumbacrossmod', 'hamringfinger', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hammoveo', 'hamsmallmod', 'hamrepeatfromstart'],
              'Жест ASL «Water»: три поднятых пальца в форме буквы «W» дважды касаются подбородка'),
    'HELP': (['hamparbegin', 'hamfist', 'hamthumboutmod', 'hamextfingero', 'hampalml', 'hamplus', 'hamflathand', 'hamthumboutmod', 'hamextfingeror', 'hampalmu', 'hamparend', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
             'Жест ASL «Help»: кулак с поднятым большим пальцем (A-hand) стоит на раскрытой опорной ладони и поднимается вверх'),
    'NAME': (['hamsymmlr', 'hamfinger23', 'hamthumbacrossmod', 'hamextfingerol', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
             'Жест ASL «Name»: указательный и средний пальцы обеих рук (H-hands) дважды постукивают друг по другу перед грудью'),
    'HOME': (['hampinchall', 'hamfingerstraightmod', 'hamextfingeru', 'hampalmu', 'hamchin', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
             'Жест ASL «Home»: сложенная щепотью кисть касается уголка рта и затем щеки (соединение «Eat» + «Sleep»)'),
    'SCHOOL': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingerol', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
               'Жест ASL «School»: ведущая открытая ладонь дважды хлопает сверху по раскрытой опорной ладони'),
    'WANT': (['hamsymmlr', 'hamfinger2345', 'hamfingerbendmod', 'hamthumbopenmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoveo', 'hamsmallmod', 'hamreplace', 'hamfinger2345', 'hamfingerhookmod', 'hamthumboutmod', 'hamextfingero', 'hampalmu', 'hamparend'],
             'Жест ASL «Want»: обе раскрытые ладони ладонями вверх притягиваются к себе, сгибая пальцы'),
    'STUDY': (['hamparbegin', 'hamfinger2345', 'hamthumboutmod', 'hamextfingerol', 'hampalmd', 'hamplus', 'hamflathand', 'hamthumboutmod', 'hamextfingeror', 'hampalmu', 'hamparend', 'hamchest', 'hamlrbeside', 'hamfingerplay'],
              'Жест ASL «Study»: раскрытая пятёрка ведущей руки шевелит пальцами над открытой левой ладонью (как над страницей книги)'),
    'FAMILY': (['hamsymmlr', 'hampinch12open', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside', 'hamcircleu', 'hamsmallmod'],
               'Жест ASL «Family»: обе руки в конфигурации буквы «F» описывают горизонтальный круг перед грудью'),
    'FRIEND': (['hamsymmlr', 'hamfinger2', 'hamfingerhookmod', 'hamthumbacrossmod', 'hamextfingerol', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
               'Жест ASL «Friend»: согнутые крючком указательные пальцы обеих рук (X-hands) сцепляются дважды'),
    'FINISH': (['hamsymmlr', 'hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammover', 'hamsmallmod', 'hamreplace', 'hamfinger2345', 'hamthumboutmod', 'hamextfingeru', 'hampalmd', 'hamparend'],
               'Жест ASL «Finish / Done»: обе раскрытые пятерни резко разворачиваются ладонями наружу'),
}

KSL_CORE_OVERRIDES: dict[str, tuple] = {
    'HELLO': (['hamsymmlr', 'hamflathand', 'hamthumboutmod', 'hamextfingerol', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
              'Традиционное казахское приветствие в ҚЖЯ («Сәлем / Сәлеметсіз бе»): обе раскрытые ладони перед грудью протягиваются вперёд для рукопожатия',
              [('hnm_head', 'tag', 'NO')]),
    'THANK_YOU': (['hamflathand', 'hamthumboutmod', 'hamextfingerul', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
                  'Жест ҚЖЯ «Рахмет»: правая открытая ладонь прикладывается к области сердца на груди с лёгким уважительным наклоном головы',
                  [('hnm_head', 'tag', 'NF')]),
    'RESPECT': (['hamflathand', 'hamthumboutmod', 'hamextfingerul', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
                'Жест ҚЖЯ «Құрмет / Рахмет»: ладонь у сердца с поклоном головы'),
    'TEA': (['hamparbegin', 'hampinch12open', 'hamextfingerol', 'hampalml', 'hamplus', 'hamflathand', 'hamfingerbendmod', 'hamthumbopenmod', 'hamextfingeror', 'hampalmu', 'hamparend', 'hamchest', 'hamlrbeside', 'hamcircleu', 'hamsmallmod'],
            'Жест ҚЖЯ «Шай» (казахский чай в пиале): правая рука над полусогнутой левой ладонью («пиалой») показывает наливание/помешивание чая'),
    'BREAD': (['hamsymmlr', 'hamflathand', 'hamfingerbendmod', 'hamthumbopenmod', 'hamextfingero', 'hampalmu', 'hamchest', 'hamlrbeside', 'hammover', 'hamsmallmod'],
              'Жест ҚЖЯ «Нан»: обе полусогнутые ладони показывают преломление круглого хлеба (таба-нан) перед грудью'),
    'MOTHER': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalmu', 'hamcheek', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
               'Жест ҚЖЯ «Ана»: мягкое прикосновение открытой ладони к щеке с тёплой артикуляцией «ана»',
               [('hnm_mouthpicture', 'picture', 'mama')]),
    'FATHER': (['hamfinger2', 'hamthumbacrossmod', 'hamextfingerl', 'hampalmd', 'hamlips', 'hamlrbeside', 'hammover', 'hamsmallmod'],
               'Жест ҚЖЯ «Әке»: указательный палец проводит от верхней губы в сторону («усы отца»)',
               [('hnm_mouthpicture', 'picture', 'papa')]),
    'HOME': (['hamsymmlr', 'hamflathand', 'hamthumbacrossmod', 'hamextfingerul', 'hampalmd', 'hamshoulders', 'hamlrbeside', 'hammovedr', 'hamarcd', 'hamsmallmod'],
             'Жест ҚЖЯ «Үй»: обе ладони соединены кончиками пальцев над грудью и очерчивают купол юрты/крыши дома'),
    'GOODBYE': (['hamflathand', 'hamthumboutmod', 'hamextfingeru', 'hampalmd', 'hamshoulders', 'hamlrbeside', 'hamswinging', 'hamsmallmod', 'hamrepeatfromstart'],
                'Жест ҚЖЯ «Сау болыңыз»: поднятая открытая ладонь на уровне плеча плавно машет на прощание',
                [('hnm_head', 'tag', 'NO')]),
}


# ==============================================================================
# 4C. REAL ASL-LEX 2.0 PHONOLOGICAL COMPILER (184 Phonological Columns -> SiGML)
# ==============================================================================
_ASL_LEX_HS_MAP: dict[str, str] = {
    '1': 'INDEX_1', 'd': 'HAND_D', 'g': 'INDEX_OPEN_G', 'l': 'INDEX_L',
    'curved_l': 'INDEX_BENT_L', 'bent_l': 'INDEX_BENT_L', 'x': 'INDEX_HOOK_X',
    '5': 'SPREAD_5', '4': 'SPREAD_4', 'claw_5': 'CLAW_5', 'curved_5': 'CURVED_5', 'bent_5': 'BENT_5',
    'b': 'FLAT_OPEN_B', 'open_b': 'FLAT_OPEN_B', 'flat_b': 'FLAT_B', 'curved_b': 'CURVED_B',
    'bent_b': 'BENT_B', 'closed_b': 'FLAT_B', 'c': 'CEE_ALL', 'o': 'PINCH_O', 'flat_o': 'FLAT_O',
    'baby_o': 'BABY_O', 's': 'FIST_S', 'a': 'FIST_A', 'open_a': 'THUMB_UP', 't': 'FIST_T',
    'e': 'E_CLAW', 'm': 'THREE_M', 'n': 'TWO_BENT_U',
    'u': 'TWO_U', 'h': 'TWO_U', 'bent_u': 'TWO_BENT_U', 'r': 'TWO_R_CROSSED',
    'v': 'TWO_V', '2': 'TWO_V', 'bent_v': 'TWO_BENT_V', 'curved_v': 'TWO_HOOK_V',
    'k': 'TWO_K', 'p': 'TWO_K', '3': 'THREE_3', 'bent_3': 'THREE_BENT_3', 'w': 'THREE_W', '6': 'THREE_W',
    'f': 'PINCH_F', '9': 'PINCH_F', 'open_f': 'PINCH_F_CURVED',
    '8': 'OPEN_8', 'open_8': 'OPEN_8', '7': 'MIDDLE_THUMB_R',
    'i': 'PINKY_I', 'j': 'PINKY_I', 'y': 'THUMB_PINKY_Y',
    'ily': 'HORNS_ILY', 'horns': 'HORNS_25', 'corna': 'HORNS_25',
}


def _asl_lex_handshape(hs_name: str, selected_fingers: str, flexion: str, thumb_pos: str) -> tuple[str, list[str], str]:
    key_clean = re.sub(r'[^a-z0-9]+', '_', (hs_name or '').strip().lower()).strip('_')
    if key_clean in _ASL_LEX_HS_MAP:
        hk = _ASL_LEX_HS_MAP[key_clean]
        tags, desc = HANDSHAPE_CATALOG[hk]
        return hk, list(tags), desc

    sf = (selected_fingers or '').strip().lower()
    fl = (flexion or '').strip().lower()
    tp = (thumb_pos or '').strip().lower()
    thumb_open = tp in ('open', 'out', 'extended', 'opposed')

    if sf == 'i':
        if fl in ('hooked', 'curved'):
            hk = 'INDEX_BENT_L' if thumb_open else 'INDEX_HOOK_X'
        elif fl in ('bent', 'flat'):
            hk = 'INDEX_FLAT_BENT'
        else:
            hk = 'INDEX_L' if thumb_open else 'INDEX_1'
    elif sf in ('im', 'mi'):
        if fl in ('hooked', 'curved'):
            hk = 'TWO_BENT_V'
        elif fl in ('bent', 'flat'):
            hk = 'TWO_FLAT_U'
        else:
            hk = 'THREE_3' if thumb_open else 'TWO_V'
    elif sf in ('imr', 'mri'):
        hk = 'THREE_W'
    elif sf == 'p':
        hk = 'THUMB_PINKY_Y' if thumb_open else 'PINKY_I'
    elif sf in ('ip', 'pi'):
        hk = 'HORNS_ILY' if thumb_open else 'HORNS_25'
    elif sf in ('imrp', 'all', '4', '5'):
        if fl == 'fullyclosed':
            hk = 'FIST_A' if thumb_open else 'FIST_S'
        elif fl == 'hooked':
            hk = 'CLAW_5'
        elif fl == 'curved':
            hk = 'CEE_ALL' if thumb_open else 'CURVED_B'
        elif fl in ('bent', 'flat'):
            hk = 'FLAT_O' if tp == 'opposed' else 'BENT_B'
        else:
            hk = 'SPREAD_5' if thumb_open else 'FLAT_B'
    else:
        hk = 'THUMB_UP' if thumb_open else 'FIST_S'

    tags, desc = HANDSHAPE_CATALOG[hk]
    return hk, list(tags), desc


def _asl_lex_location(major_loc: str, minor_loc: str) -> tuple[str, str, str, str]:
    """Return (loc_tag, ext_tag, palm_tag, loc_ru) based on ASL-LEX MajorLocation and MinorLocation."""
    maj = (major_loc or '').strip().lower()
    mn = (minor_loc or '').strip().lower()

    if 'forehead' in mn or 'eye' in mn or 'temple' in mn or 'headtop' in mn:
        return 'hamforehead', 'hamextfingeru', 'hampalml', 'у лба/виска'
    if 'ear' in mn or 'cheek' in mn or 'nose' in mn:
        return 'hamcheek', 'hamextfingeru', 'hampalml', 'у щеки/лица'
    if 'mouth' in mn or 'lip' in mn or 'chin' in mn or 'neck' in mn:
        return 'hamchin', 'hamextfingeru', 'hampalmu', 'у подбородка/губ'
    if maj == 'head':
        return 'hamcheek', 'hamextfingeru', 'hampalml', 'у головы'
    if 'shoulder' in mn or 'clavicle' in mn or 'uppertrunk' in mn:
        return 'hamshoulders', 'hamextfingeru', 'hampalmdl', 'на уровне плеч'
    if 'waist' in mn or 'hips' in mn or 'stomach' in mn or 'lowertrunk' in mn:
        return 'hamchest', 'hamextfingero', 'hampalmd', 'в нижней части груди'
    if maj == 'body' or 'trunk' in mn or 'chest' in mn:
        return 'hamchest', 'hamextfingerul', 'hampalmu', 'на груди'
    if maj == 'arm' or 'arm' in mn or 'wrist' in mn or 'elbow' in mn:
        return 'hamchest', 'hamextfingerol', 'hampalmd', 'у предплечья перед грудью'
    if maj == 'hand':
        return 'hamchest', 'hamextfingerol', 'hampalmd', 'на опорной кисти перед грудью'
    return 'hamchest', 'hamextfingeru', 'hampalmdl', 'в пространстве перед грудью'


def asl_lex_row_to_sigml(row: dict, gloss: str) -> tuple[str, str, list[str]]:
    """Compile an ASL-LEX 2.0 row (184 phonological columns) into an authentic HamNoSys/SiGML sign."""
    hs_str = row.get('Handshape.2.0', '') or ''
    sf_str = row.get('SelectedFingers.2.0', '') or ''
    fl_str = row.get('Flexion.2.0', '') or ''
    tp_str = row.get('ThumbPosition.2.0', '') or ''
    sign_type = (row.get('SignType.2.0', '') or '').strip().lower()
    nd_hs_str = row.get('NonDominantHandshape.2.0', '') or ''
    maj_loc = row.get('MajorLocation.2.0', '') or ''
    min_loc = row.get('MinorLocation.2.0', '') or ''
    min_loc2 = row.get('SecondMinorLocation.2.0', '') or ''
    mov_str = (row.get('Movement.2.0', '') or '').strip().lower()
    rep_str = str(row.get('RepeatedMovement.2.0', '') or '').strip()
    flex_change = str(row.get('FlexionChange.2.0', '') or '').strip()
    hs_m2_str = row.get('HandshapeM2.2.0', '') or ''

    hk, hs_tags, hs_desc = _asl_lex_handshape(hs_str, sf_str, fl_str, tp_str)
    loc_tag, ext_tag, palm_tag, loc_ru = _asl_lex_location(maj_loc, min_loc)

    # Determine movement path from ASL-LEX phonological columns
    mov_tags: list[str] = []
    if mov_str == 'circular':
        mov_tags = ['hamcircleo', 'hamsmallmod']
        mov_ru = 'круговое движение'
    elif mov_str == 'curved':
        if 'chin' in min_loc2.lower() or 'trunk' in min_loc2.lower() or 'down' in min_loc2.lower():
            mov_tags = ['hammoved', 'hamarcd', 'hamsmallmod']
            mov_ru = 'дугообразное движение вниз'
        else:
            mov_tags = ['hammoveo', 'hamarcu', 'hamsmallmod']
            mov_ru = 'плавное дугообразное движение вперёд'
    elif mov_str == 'backandforth':
        mov_tags = ['hammover', 'hamsmallmod', 'hamrepeatfromstart']
        mov_ru = 'колебательное движение из стороны в сторону'
    elif mov_str == 'straight':
        if min_loc2 and min_loc2 != 'NA' and min_loc2 != min_loc:
            ml2 = min_loc2.lower()
            if 'low' in ml2 or 'waist' in ml2 or 'trunk' in ml2:
                mov_tags = ['hammoved', 'hamsmallmod']
                mov_ru = 'прямое движение сверху вниз'
            elif 'high' in ml2 or 'head' in ml2 or 'forehead' in ml2:
                mov_tags = ['hammoveu', 'hamsmallmod']
                mov_ru = 'прямое движение снизу вверх'
            elif 'away' in ml2 or 'neutral' in ml2:
                mov_tags = ['hammoveo', 'hamsmallmod']
                mov_ru = 'прямое движение вперёд от тела'
            else:
                mov_tags = ['hammover', 'hamsmallmod']
                mov_ru = 'прямое смещение кисти'
        else:
            mov_tags = ['hammoveo', 'hamsmallmod']
            mov_ru = 'прямое движение вперёд'
    else:
        mov_tags = ['hammoveo', 'hamsmallmod']
        mov_ru = 'акцентированное движение кисти'

    tags: list[str] = []
    if 'symmetrical' in sign_type:
        tags.append('hamsymmlr')
        tags.extend(hs_tags)
        tags.extend([ext_tag, palm_tag, loc_tag, 'hamlrbeside'])
        hand_mode_ru = 'Двуручный симметричный жест ASL: '
    elif 'asymmetrical' in sign_type or 'dominance' in sign_type or (nd_hs_str and nd_hs_str != 'NA'):
        _, nd_tags, _ = _asl_lex_handshape(nd_hs_str if nd_hs_str != 'NA' else 'B', 'imrp', 'Extended', 'Closed')
        tags.append('hamparbegin')
        tags.extend(hs_tags)
        tags.extend([ext_tag, palm_tag, 'hamplus'])
        tags.extend(nd_tags)
        tags.extend(['hamextfingero', 'hampalmu', 'hamparend', loc_tag, 'hamlrbeside'])
        hand_mode_ru = 'Двуручный асимметричный жест ASL: '
    else:
        tags.extend(hs_tags)
        tags.extend([ext_tag, palm_tag, loc_tag, 'hamlrbeside'])
        hand_mode_ru = 'Одноручный жест ASL: '

    # Apply handshape / flexion transition if present in ASL-LEX
    if (hs_m2_str and hs_m2_str != 'NA' and hs_m2_str != hs_str) or flex_change == '1':
        if hs_m2_str and hs_m2_str != 'NA':
            _, hs2_tags, hs2_desc = _asl_lex_handshape(hs_m2_str, sf_str, fl_str, tp_str)
        else:
            next_fl = 'Curved' if fl_str.lower() == 'extended' else 'Extended'
            _, hs2_tags, hs2_desc = _asl_lex_handshape('', sf_str or 'imrp', next_fl, tp_str)
        tags.extend(['hamparbegin', mov_tags[0], 'hamsmallmod', 'hamreplace'])
        tags.extend(hs2_tags)
        tags.extend([ext_tag, palm_tag, 'hamparend'])
        mov_ru += f' со сменой конфигурации пальцев ({hs2_desc.lower()})'
    else:
        tags.extend(mov_tags)
        if rep_str == '1' and 'hamrepeatfromstart' not in tags:
            tags.append('hamrepeatfromstart')
            mov_ru += ' (повторное движение)'

    norm_tags = normalize_ham_tags(tags)
    desc = (
        f"{hand_mode_ru}конфигурация «{hs_str or hk}» ({hs_desc.lower()}), "
        f"расположение {loc_ru} ({maj_loc}/{min_loc}), {mov_ru} [ASL-LEX 2.0]"
    )
    return tags_to_sigml(gloss, norm_tags), desc, norm_tags


# ==============================================================================
# 5. REAL 3D MEDIAPIPE LANDMARK -> MULTI-FINGER SIGML CONVERTER (SLOVO / KRSL)
# ==============================================================================
def _dist3(a: list[float], b: list[float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _finger_ratio(pts: list[list[float]], mcp: int, pip: int, dip: int, tip: int) -> float:
    seg = _dist3(pts[mcp], pts[pip]) + _dist3(pts[pip], pts[dip]) + _dist3(pts[dip], pts[tip])
    if seg < 1e-5:
        return 1.0
    return _dist3(pts[mcp], pts[tip]) / seg


def _classify_hand_21(pts: list[list[float]]) -> tuple[str, list[str], str, str, str]:
    """Classify a 21-point MediaPipe 3D hand into (hs_key, hs_tags, hs_desc, ext_tag, palm_tag)."""
    palm_len = max(_dist3(pts[0], pts[9]), 0.04)
    r_idx = _finger_ratio(pts, 5, 6, 7, 8)
    r_mid = _finger_ratio(pts, 9, 10, 11, 12)
    r_rng = _finger_ratio(pts, 13, 14, 15, 16)
    r_pnk = _finger_ratio(pts, 17, 18, 19, 20)

    d_thumb_idx_tip = _dist3(pts[4], pts[8]) / palm_len
    d_thumb_mid_tip = _dist3(pts[4], pts[12]) / palm_len
    d_thumb_idx_mcp = _dist3(pts[4], pts[5]) / palm_len
    spread_23 = _dist3(pts[8], pts[12]) / max(_dist3(pts[5], pts[9]), 0.02)

    s_idx = 2 if r_idx > 0.82 else (1 if r_idx > 0.60 else 0)
    s_mid = 2 if r_mid > 0.82 else (1 if r_mid > 0.60 else 0)
    s_rng = 2 if r_rng > 0.82 else (1 if r_rng > 0.60 else 0)
    s_pnk = 2 if r_pnk > 0.82 else (1 if r_pnk > 0.60 else 0)
    thumb_out = d_thumb_idx_mcp > 0.68

    if d_thumb_idx_tip < 0.42 and s_mid == 2 and s_rng == 2 and s_pnk == 2:
        hs_key = 'PINCH_F'
    elif d_thumb_idx_tip < 0.42 and d_thumb_mid_tip < 0.48 and s_rng == 0:
        hs_key = 'FLAT_O' if r_idx > 0.72 else 'PINCH_O'
    elif d_thumb_idx_tip < 0.42 and s_mid == 0 and s_rng == 0 and s_pnk == 0:
        hs_key = 'BABY_O'
    elif s_idx == 2 and s_mid == 2 and s_rng == 2 and s_pnk == 2:
        if spread_23 > 1.35:
            hs_key = 'SPREAD_5' if thumb_out else 'SPREAD_4'
        else:
            hs_key = 'FLAT_OPEN_B' if thumb_out else 'FLAT_B'
    elif s_idx == 1 and s_mid == 1 and s_rng == 1 and s_pnk == 1:
        if spread_23 > 1.32:
            hs_key = 'CURVED_5' if r_idx > 0.68 else 'CLAW_5'
        else:
            hs_key = 'CURVED_B' if r_idx > 0.68 else 'E_CLAW'
    elif s_idx == 2 and s_mid == 0 and s_rng == 0 and s_pnk == 0:
        hs_key = 'INDEX_L' if thumb_out else 'INDEX_1'
    elif s_idx == 1 and s_mid == 0 and s_rng == 0 and s_pnk == 0:
        hs_key = 'INDEX_BENT_L' if thumb_out else 'INDEX_HOOK_X'
    elif s_idx == 2 and s_mid == 2 and s_rng == 0 and s_pnk == 0:
        if spread_23 > 1.30:
            hs_key = 'THREE_3' if thumb_out else 'TWO_V'
        else:
            hs_key = 'TWO_U_THUMB' if thumb_out else 'TWO_U'
    elif s_idx == 2 and s_mid == 1 and s_rng == 0 and s_pnk == 0:
        hs_key = 'TWO_B_RSL' if not spread_23 > 1.3 else 'TWO_K'
    elif s_idx == 1 and s_mid == 1 and s_rng == 0 and s_pnk == 0:
        hs_key = 'TWO_BENT_V' if spread_23 > 1.25 else 'TWO_BENT_U'
    elif s_idx == 2 and s_mid == 2 and s_rng == 2 and s_pnk == 0:
        hs_key = 'THREE_W' if spread_23 > 1.25 else 'THREE_M'
    elif s_idx == 0 and s_mid == 0 and s_rng == 0 and s_pnk == 2:
        hs_key = 'THUMB_PINKY_Y' if thumb_out else 'PINKY_I'
    elif s_idx == 2 and s_mid == 0 and s_rng == 0 and s_pnk == 2:
        hs_key = 'HORNS_ILY' if thumb_out else 'HORNS_25'
    elif s_idx == 0 and s_mid == 0 and s_rng == 2 and s_pnk == 2:
        hs_key = 'RING_PINKY_I'
    elif s_idx == 2 and s_mid == 1 and s_rng == 2 and s_pnk == 2:
        hs_key = 'OPEN_8'
    elif s_idx == 0 and s_mid == 0 and s_rng == 0 and s_pnk == 0:
        hs_key = 'FIST_A' if thumb_out else 'FIST_S'
    else:
        hs_key = 'CEE_ALL' if thumb_out else 'BENT_B'

    hs_tags, hs_desc = HANDSHAPE_CATALOG[hs_key]

    vx = pts[9][0] - pts[0][0]
    vy = -(pts[9][1] - pts[0][1])
    vz = -(pts[9][2] - pts[0][2])
    if abs(vy) >= abs(vx) and abs(vy) >= abs(vz):
        if vy > 0:
            ext_tag = 'hamextfingerul' if vx < -0.04 else ('hamextfingerur' if vx > 0.04 else 'hamextfingeru')
        else:
            ext_tag = 'hamextfingerdl' if vx < -0.04 else ('hamextfingerdr' if vx > 0.04 else 'hamextfingerd')
    elif abs(vx) >= abs(vy) and abs(vx) >= abs(vz):
        ext_tag = 'hamextfingerl' if vx < 0 else 'hamextfingerr'
    else:
        ext_tag = 'hamextfingerol' if vx < -0.04 else ('hamextfingeru' if vy > 0.03 else 'hamextfingero')

    # Compute palm normal in MediaPipe camera coordinates (x right, y up, z toward camera)
    ax, ay, az = pts[5][0] - pts[0][0], -(pts[5][1] - pts[0][1]), -(pts[5][2] - pts[0][2])
    bx, by, bz = pts[17][0] - pts[0][0], -(pts[17][1] - pts[0][1]), -(pts[17][2] - pts[0][2])
    nx = ay * bz - az * by
    ny = az * bx - ax * bz
    nz = ax * by - ay * bx
    # Convert 3D palm normal into CWASA HamNoSys relative palmor tag based on ext_tag
    if ext_tag in ('hamextfingeru', 'hamextfingerul', 'hamextfingerur', 'hamextfingeruo'):
        # For upward fingers in CWASA: palm=d is OUT_TO_CAM(+Z), palm=u is IN_TO_BODY(-Z), palm=l is LEFT
        if abs(nx) >= abs(nz) and abs(nx) >= abs(ny):
            palm_tag = 'hampalml'
        elif nz >= 0:
            palm_tag = 'hampalmdl' if nx < -0.002 else 'hampalmd'
        else:
            palm_tag = 'hampalmu'
    elif ext_tag in ('hamextfingerd', 'hamextfingerdl', 'hamextfingerdr', 'hamextfingerdo'):
        # For downward fingers in CWASA: palm=d is IN_TO_BODY(-Z) with 0 wrist twist, palm=l is LEFT
        palm_tag = 'hampalml' if abs(nx) > abs(nz) * 1.2 else 'hampalmd'
    elif ext_tag in ('hamextfingerl', 'hamextfingerol'):
        # For leftward fingers in CWASA: palm=l is IN_TO_BODY(-Z), palm=d is DOWN(-Y)
        if abs(ny) > abs(nz):
            palm_tag = 'hampalmd'
        else:
            palm_tag = 'hampalml'
    else:
        # For forward fingers (hamextfingero): palm=d is DOWN(-Y), palm=u is UP(+Y), palm=l is LEFT
        if abs(ny) >= abs(nx):
            palm_tag = 'hampalmu' if ny > 0 else 'hampalmd'
        else:
            palm_tag = 'hampalml'

    return hs_key, list(hs_tags), hs_desc, ext_tag, palm_tag


def _pts_from_raw(raw_hand) -> list[list[float]] | None:
    """Convert either [{'x':..,'y':..,'z':..}, ...] or [[x,y,z], ...] into a 21x3 float list."""
    if not raw_hand or not isinstance(raw_hand, list) or len(raw_hand) < 21:
        return None
    p0 = raw_hand[0]
    if isinstance(p0, dict):
        return [[float(p.get('x', 0.0)), float(p.get('y', 0.0)), float(p.get('z', 0.0))] for p in raw_hand[:21]]
    if isinstance(p0, (list, tuple)) and len(p0) >= 3:
        return [[float(p[0]), float(p[1]), float(p[2])] for p in raw_hand[:21]]
    return None


def _extract_active_hands(kf_dict: dict, two_hand_ratio: float = 0.0) -> tuple[list[list[float]] | None, list[list[float]] | None]:
    """Extract (dominant_hand_21, secondary_hand_21) from a Slovo keyframe dict, ignoring passive hands resting at the waist."""
    if not isinstance(kf_dict, dict):
        return None, None
    h1 = _pts_from_raw(kf_dict.get('hand 1') or kf_dict.get('rh'))
    h2 = _pts_from_raw(kf_dict.get('hand 2') or kf_dict.get('lh'))
    if h1 and h2:
        y1, y2 = h1[0][1], h2[0][1]
        # If one hand is raised in signing space (y < 0.64) and the other is resting low at the hip (y > 0.68), ignore the resting hand
        if y1 < 0.64 and y2 > 0.68:
            return h1, None
        if y2 < 0.64 and y1 > 0.68:
            return h2, None
        if two_hand_ratio < 0.25:
            return (h1 if y1 <= y2 else h2), None
        # Keep the higher/more active hand as dominant
        return (h1, h2) if y1 <= y2 else (h2, h1)
    return (h1 or h2), None


def landmark_to_sigml(gloss: str, lm_entry: dict, word_seed: str = '', used_signatures: set[tuple[str, ...]] | None = None) -> tuple[str, str, list[str]]:
    """Convert a real Slovo / KRSL 3D MediaPipe landmark entry into anatomically valid multi-finger SiGML."""
    two_hand_ratio = float(lm_entry.get('two_hand_ratio', 0.0) or 0.0)
    kfs = lm_entry.get('keyframes')
    if isinstance(kfs, list) and len(kfs) >= 3:
        # Use stroke start (idx 1), mid (idx len//2), and stroke end (idx -2) to avoid rest poses at idx 0 and -1
        f_start = kfs[1] if len(kfs) >= 3 else kfs[0]
        f_mid = kfs[len(kfs) // 2]
        f_end = kfs[-2] if len(kfs) >= 3 else kfs[-1]
    else:
        frames = lm_entry.get('frames') or {}
        f_start = frames.get('start') or frames.get('mid') or {}
        f_mid = frames.get('mid') or f_start
        f_end = frames.get('end') or f_mid

    dom_s, sec_s = _extract_active_hands(f_start, two_hand_ratio)
    dom_m, sec_m = _extract_active_hands(f_mid, two_hand_ratio)
    dom_e, sec_e = _extract_active_hands(f_end, two_hand_ratio)

    dom_s = dom_s or dom_m or dom_e
    dom_m = dom_m or dom_s
    dom_e = dom_e or dom_m
    lh_s = sec_m or sec_s or sec_e
    rh_s = dom_s

    if not dom_s or len(dom_s) < 21:
        return deterministic_distinct_sigml(gloss, word_seed or gloss, used_signatures)

    hs_s, tags_s, desc_s, ext_s, palm_s = _classify_hand_21(dom_s)
    hs_e, tags_e, desc_e, ext_e, palm_e = _classify_hand_21(dom_e)

    wy = (dom_s[0][1] + dom_m[0][1]) * 0.5
    wx = (dom_s[0][0] + dom_m[0][0]) * 0.5
    if wy < 0.25:
        loc_tag, loc_ru = 'hamforehead', 'у лба'
    elif wy < 0.34:
        loc_tag, loc_ru = ('hamear', 'у виска/уха') if abs(wx - 0.5) > 0.16 else ('hamcheek', 'у щеки')
    elif wy < 0.42:
        loc_tag, loc_ru = ('hamlips', 'у губ') if abs(wx - 0.5) < 0.10 else ('hamchin', 'у подбородка')
    elif wy < 0.54:
        loc_tag, loc_ru = 'hamshoulders', 'на уровне плеч'
    elif wy < 0.74:
        loc_tag, loc_ru = 'hamchest', 'перед грудью'
    else:
        loc_tag, loc_ru = 'hamstomach', 'на уровне пояса'

    dx = dom_e[0][0] - dom_s[0][0]
    dy = -(dom_e[0][1] - dom_s[0][1])
    dz = -(dom_e[0][2] - dom_s[0][2])
    mid_dev = _dist3(dom_m[0], [(dom_s[0][0] + dom_e[0][0]) * 0.5, (dom_s[0][1] + dom_e[0][1]) * 0.5, (dom_s[0][2] + dom_e[0][2]) * 0.5])

    if abs(dx) < 0.025 and abs(dy) < 0.025:
        mov_tag, mov_ru = ('hammoveo', 'вперёд') if dz >= 0 else ('hammovei', 'к себе')
    elif abs(dy) >= abs(dx) * 1.35:
        mov_tag, mov_ru = ('hammoveu', 'вверх') if dy > 0 else ('hammoved', 'вниз')
    elif abs(dx) >= abs(dy) * 1.35:
        mov_tag, mov_ru = ('hammover', 'в сторону') if dx < 0 else ('hammovel', 'влево')
    else:
        if dy > 0:
            mov_tag, mov_ru = ('hammoveur', 'вверх-вправо') if dx < 0 else ('hammoveul', 'вверх-влево')
        else:
            mov_tag, mov_ru = ('hammovedr', 'вниз-вправо') if dx < 0 else ('hammovedl', 'вниз-влево')

    both_hands = (rh_s is not None and lh_s is not None and len(lh_s) == 21)
    tags: list[str] = []
    if both_hands:
        lh_hs, lh_tags, _, lh_ext, lh_palm = _classify_hand_21(lh_s)
        if lh_hs == hs_s:
            tags.append('hamsymmlr')
            tags.extend(tags_s)
            tags.extend([ext_s, palm_s, loc_tag, 'hamlrbeside'])
            hand_mode_ru = 'Двуручный симметричный жест: '
        else:
            tags.append('hamparbegin')
            tags.extend(tags_s)
            tags.extend([ext_s, palm_s, 'hamplus'])
            tags.extend(lh_tags)
            tags.extend([lh_ext, lh_palm, 'hamparend', loc_tag, 'hamlrbeside'])
            hand_mode_ru = 'Двуручный асимметричный жест: '
    else:
        tags.extend(tags_s)
        tags.extend([ext_s, palm_s, loc_tag, 'hamlrbeside'])
        hand_mode_ru = 'Одноручный жест: '

    if hs_e != hs_s or ext_e != ext_s:
        tags.extend(['hamparbegin', mov_tag, 'hamsmallmod'])
        if mid_dev > 0.04:
            tags.append('hamarcu' if dy >= 0 else 'hamarcd')
        tags.extend(['hamreplace'])
        tags.extend(tags_e)
        tags.extend([ext_e, palm_e, 'hamparend'])
        trans_ru = f", переходя в конфигурацию ({desc_e.lower()})"
    else:
        tags.extend([mov_tag, 'hamsmallmod'])
        if mid_dev > 0.055:
            tags.append('hamcircleo')
            trans_ru = ' по круговой траектории'
        elif mid_dev > 0.03:
            tags.append('hamarcu' if dy >= 0 else 'hamarcd')
            trans_ru = ' по плавной дуге'
        else:
            trans_ru = ''

    norm_tags = normalize_ham_tags(tags)
    sig_tuple = tuple(norm_tags)
    if used_signatures is not None:
        used_signatures.add(sig_tuple)

    desc = f"{hand_mode_ru}{desc_s}; расположение {loc_ru}, движение {mov_ru}{trans_ru} (по 3D-координатам MediaPipe Slovo)"
    return tags_to_sigml(gloss, norm_tags), desc, norm_tags


# ==============================================================================
# 6. DETERMINISTIC PHONOLOGICALLY DISTINCT MULTI-FINGER GENERATOR & DEDUPLICATOR
# ==============================================================================
_HS_KEYS = list(HANDSHAPE_CATALOG.keys())
_EXT_DIRS = ['hamextfingeru', 'hamextfingerul', 'hamextfingeruo', 'hamextfingero', 'hamextfingerol']
_PALM_DIRS = ['hampalmd', 'hampalml', 'hampalmdl']
_LOCATIONS = [
    ('hamchest', 'перед грудью'),
    ('hamshoulders', 'на уровне плеч'),
    ('hamchin', 'у подбородка'),
    ('hamcheek', 'у щеки'),
    ('hamforehead', 'у лба'),
    ('hamlips', 'у губ'),
]
_MOVEMENTS = [
    (['hammoveo', 'hamsmallmod'], 'плавный вынос вперёд'),
    (['hammoveu', 'hamsmallmod'], 'подъём кисти вверх'),
    (['hammoved', 'hamsmallmod'], 'опускание кисти вниз'),
    (['hammover', 'hamsmallmod'], 'движение в сторону'),
    (['hammoveur', 'hamsmallmod'], 'движение по диагонали вверх-вправо'),
    (['hammoveo', 'hamarcu', 'hamsmallmod'], 'дугообразное движение вперёд-вверх'),
    (['hammoved', 'hamarcd', 'hamsmallmod'], 'дугообразное движение вниз'),
    (['hamcircleo', 'hamsmallmod'], 'круговое движение в вертикальной плоскости'),
    (['hammoveo', 'hamarcd', 'hamsmallmod'], 'плавное полукруглое движение кисти вперёд'),
    (['hammoveo', 'hamsmallmod', 'hamrepeatfromstart'], 'двойное акцентированное движение вперёд'),
    (['hammoved', 'hamsmallmod', 'hamrepeatfromstart'], 'двойное движение сверху вниз'),
    (['hammoveu', 'hamarcu', 'hamsmallmod'], 'плавный подъём по дуге'),
    (['hammovedr', 'hamsmallmod'], 'движение по диагонали вниз-вправо'),
]


def deterministic_distinct_sigml(gloss: str, seed_text: str, used_signatures: set[tuple[str, ...]] | None = None) -> tuple[str, str, list[str]]:
    """Generate a guaranteed-unique, anatomically valid multi-finger SiGML animation for any concept."""
    h = int(hashlib.sha256(seed_text.encode('utf-8')).hexdigest(), 16)
    attempt = 0
    while True:
        cur = h + attempt * 7919
        hs_idx = cur % len(_HS_KEYS)
        hs2_idx = ((cur // 7) + 13) % len(_HS_KEYS)
        ext_idx = (cur // 53) % len(_EXT_DIRS)
        palm_idx = (cur // 389) % len(_PALM_DIRS)
        loc_idx = (cur // 2729) % len(_LOCATIONS)
        mov_idx = (cur // 19139) % len(_MOVEMENTS)
        mode = (cur // 133979) % 5

        hs_key = _HS_KEYS[hs_idx]
        hs_tags, hs_desc = HANDSHAPE_CATALOG[hs_key]
        ext_tag = _EXT_DIRS[ext_idx]
        palm_tag = _PALM_DIRS[palm_idx]
        loc_tag, loc_ru = _LOCATIONS[loc_idx]
        mov_tags, mov_ru = _MOVEMENTS[mov_idx]

        tags: list[str] = []
        if mode == 2:
            tags.append('hamsymmlr')
            tags.extend(hs_tags)
            tags.extend([ext_tag, palm_tag, loc_tag, 'hamlrbeside'])
            tags.extend(mov_tags)
            desc = f"Двуручный симметричный жест: {hs_desc.lower()}; расположение {loc_ru}, {mov_ru}"
        elif mode == 3 and hs2_idx != hs_idx:
            hs2_tags, hs2_desc = HANDSHAPE_CATALOG[_HS_KEYS[hs2_idx]]
            tags.extend(hs_tags)
            tags.extend([ext_tag, palm_tag, loc_tag, 'hamlrbeside'])
            tags.extend(['hamparbegin', mov_tags[0], 'hamsmallmod', 'hamreplace'])
            tags.extend(hs2_tags)
            tags.append('hamparend')
            desc = f"Динамический жест со сменой конфигурации пальцев: от ({hs_desc.lower()}) к ({hs2_desc.lower()}), {loc_ru}, {mov_ru}"
        elif mode == 4:
            base_hs_tags, _ = HANDSHAPE_CATALOG['FLAT_B' if hs_key != 'FLAT_B' else 'FIST_S']
            tags.extend(['hamsymmlr', 'hamparbegin'])
            tags.extend(hs_tags)
            tags.extend([ext_tag, palm_tag, 'hamplus'])
            tags.extend(base_hs_tags)
            tags.extend(['hamextfingero', 'hampalmu', 'hamparend', 'hamneutralspace'])
            tags.extend(mov_tags)
            desc = f"Двуручный координированный жест: ведущая рука ({hs_desc.lower()}) взаимодействует с опорной ладонью перед грудью, {mov_ru}"
        else:
            tags.extend(hs_tags)
            tags.extend([ext_tag, palm_tag, loc_tag, 'hamlrbeside'])
            tags.extend(mov_tags)
            desc = f"Одноручный жест: {hs_desc.lower()}; расположение {loc_ru}, {mov_ru}"

        norm_tags = normalize_ham_tags(tags)
        sig_tuple = tuple(norm_tags)
        if used_signatures is None or sig_tuple not in used_signatures:
            if used_signatures is not None:
                used_signatures.add(sig_tuple)
            return tags_to_sigml(gloss, norm_tags), desc, norm_tags
        attempt += 1


if __name__ == "__main__":
    print(f"Handshapes: {len(HANDSHAPE_CATALOG)}, RSL alpha: {len(RSL_ALPHABET_SPECS)}, KSL extra: {len(KSL_EXTRA_SPECS)}, ASL alpha: {len(ASL_ALPHABET_SPECS)}, Core gestures: {len(CORE_GESTURES)}")

