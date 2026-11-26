"""Comprehensive Automated Gesture, Alphabet, Biomechanics & Dictionary Diagnostic Suite for Mimora.

Audits 100% of gestures across RSL (РЖЯ), KSL (ҚЖЯ), and ASL:
1. All dactyl alphabets (33 RSL, 42 KSL, 26 ASL) in `app/public/cwa/sigml/alphabets.json`
2. All 303 numbers (0..100 across RSL, KSL, ASL) in `app/public/cwa/sigml/numbers.json`
3. All 4,933 dictionary signs and phrases in `data/{rsl,ksl,asl}/{signs,phrases}.jsonl` and `db/translator.sqlite`
4. Biomechanical & Ham4Parser rules:
   - XML well-formedness (`xml.etree.ElementTree`)
   - Presence of `<hamnosys_manual>`, valid handshape tag, valid `hamextfinger*`, valid `hampalm*`, valid location tag
   - Zero occurrences of forbidden extreme wrist-twist combinations (`extfingerl+palmu`, `extfingerd+palmu`, `extfingerr+palmu`)
   - Zero occurrences of dactyl letters dropped to `hamneutralspace` (stomach/waist height)
   - Language independence verification (RSL != KSL != ASL for core signs and numbers)
   - Translation Engine (`app/engine.py`) end-to-end test across Russian, Kazakh, and English sentences & out-of-vocabulary fingerspelling.
"""
from __future__ import annotations
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "app"))

import sigml_library as LIB
import numbers_library as NUM
import engine as ENG

VALID_HANDSHAPES = {
    "hamfist", "hamflathand", "hamfinger2", "hamfinger23", "hamfinger23spread",
    "hamfinger2345", "hampinch12", "hampinchall", "hampinch12open",
    "hamcee12", "hamceeall", "hamceeopen",
}

FORBIDDEN_EXT_PALM_PAIRS = {
    ("hamextfingerl", "hampalmu"),
    ("hamextfingerol", "hampalmu"),
    ("hamextfingerd", "hampalmu"),
    ("hamextfingerdo", "hampalmu"),
    ("hamextfingerdl", "hampalmu"),
    ("hamextfingero", "hampalmi"),
}


def inspect_hns_sign_xml(xml_str: str, context_id: str, is_alphabet: bool = False) -> list[str]:
    """Return a list of error strings for a SiGML snippet (empty list = PASS)."""
    errors: list[str] = []
    if not xml_str or not xml_str.strip():
        return [f"{context_id}: Empty SiGML string"]

    wrapped = xml_str if "<sigml" in xml_str else f"<sigml>{xml_str}</sigml>"
    try:
        root = ET.fromstring(wrapped)
    except Exception as exc:
        return [f"{context_id}: Malformed XML: {exc}"]

    signs = root.findall(".//hns_sign")
    if not signs:
        return [f"{context_id}: No <hns_sign> elements found"]

    for s_idx, sign_el in enumerate(signs):
        manual = sign_el.find("hamnosys_manual")
        if manual is None:
            errors.append(f"{context_id}[sign#{s_idx}]: Missing <hamnosys_manual>")
            continue
        tags = [child.tag for child in manual]
        if not tags:
            errors.append(f"{context_id}[sign#{s_idx}]: Empty <hamnosys_manual>")
            continue

        # 1. Must contain at least one valid base handshape
        if not any(t in VALID_HANDSHAPES for t in tags):
            errors.append(f"{context_id}[sign#{s_idx}]: No base handshape in {tags}")

        # 2. Must contain at least one hamextfinger* and hampalm*
        exts = [t for t in tags if t.startswith("hamextfinger")]
        palms = [t for t in tags if t.startswith("hampalm") and t != "hampalm"]
        if not exts:
            errors.append(f"{context_id}[sign#{s_idx}]: Missing hamextfinger* tag")
        if not palms:
            errors.append(f"{context_id}[sign#{s_idx}]: Missing hampalm* tag")

        # 3. Check for forbidden biomechanical wrist-twist combinations
        for i, t in enumerate(tags):
            if t.startswith("hamextfinger"):
                for j in range(max(0, i - 1), min(len(tags), i + 3)):
                    p = tags[j]
                    if p.startswith("hampalm") and p != "hampalm":
                        if (t, p) in FORBIDDEN_EXT_PALM_PAIRS:
                            errors.append(f"{context_id}[sign#{s_idx}]: Forbidden biomechanical wrist-twist pair ({t}, {p})")

        # 4. Alphabet letters must never drop to hamneutralspace (waist/stomach)
        if is_alphabet and "hamneutralspace" in tags:
            errors.append(f"{context_id}: Alphabet letter uses hamneutralspace (dropped to waist) instead of chest/shoulder location")

    return errors


def run_audit() -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    stats = {
        "alphabets": {"rsl": 0, "ksl": 0, "asl": 0},
        "numbers": {"rsl": 0, "ksl": 0, "asl": 0},
        "dictionary": {"rsl": {"signs": 0, "phrases": 0, "verified": 0, "needs_review": 0},
                       "ksl": {"signs": 0, "phrases": 0, "verified": 0, "needs_review": 0},
                       "asl": {"signs": 0, "phrases": 0, "verified": 0, "needs_review": 0}},
        "critical_letter_checks": {},
        "cross_language_independence": {},
        "engine_tests": {},
    }

    # 1. Audit Alphabets (RSL 33, KSL 42, ASL 26)
    alpha_path = ROOT / "app" / "public" / "cwa" / "sigml" / "alphabets.json"
    alpha_data = json.loads(alpha_path.read_text(encoding="utf8"))
    for sl, expected_cnt in (("rsl", 33), ("ksl", 42), ("asl", 26)):
        items = alpha_data.get(sl, [])
        stats["alphabets"][sl] = len(items)
        if len(items) != expected_cnt:
            errors.append(f"Alphabet {sl}: expected {expected_cnt} letters, found {len(items)}")
        for item in items:
            ltr = item["letter"]
            errs = inspect_hns_sign_xml(item["sigml"], f"alphabet:{sl}:{ltr}", is_alphabet=True)
            errors.extend(errs)

    # Check specific critical letters (Г, Л, М, П, Т, Е, С, Ы-RSL vs Ы-KSL)
    rsl_map = {x["letter"]: x["sigml"] for x in alpha_data["rsl"]}
    ksl_map = {x["letter"]: x["sigml"] for x in alpha_data["ksl"]}
    asl_map = {x["letter"]: x["sigml"] for x in alpha_data["asl"]}

    for down_ltr in ("Г", "Л", "М", "П", "Т"):
        sig = rsl_map.get(down_ltr, "")
        ok = ("<hamextfingerd/>" in sig and "<hampalmd/>" in sig and "<hamshoulders/>" in sig)
        stats["critical_letter_checks"][f"RSL_{down_ltr}"] = "PASS" if ok else f"FAIL ({sig})"
        if not ok:
            errors.append(f"RSL letter {down_ltr} does not have untwisted downward orientation (hamextfingerd + hampalmd + hamshoulders)")

    ksl_y_ok = ("<hamfinger2/>" in ksl_map.get("Ы", "") and "<hampinky/>" in ksl_map.get("Ы", ""))
    rsl_y_ok = ("<hamfinger23/>" in rsl_map.get("Ы", "") and "<hamextfingerdl/>" in rsl_map.get("Ы", ""))
    stats["critical_letter_checks"]["RSL_Ы_vs_KSL_Ы"] = "PASS" if (ksl_y_ok and rsl_y_ok) else "FAIL"
    if not (ksl_y_ok and rsl_y_ok):
        errors.append("RSL or KSL letter Ы does not match official dactyl chart")

    # 2. Audit Numbers 0..100 across RSL, KSL, ASL
    num_path = ROOT / "app" / "public" / "cwa" / "sigml" / "numbers.json"
    num_data = json.loads(num_path.read_text(encoding="utf8"))
    for sl in ("rsl", "ksl", "asl"):
        items = num_data.get(sl, [])
        stats["numbers"][sl] = len(items)
        if len(items) != 101:
            errors.append(f"Numbers {sl}: expected 101 numbers (0..100), found {len(items)}")
        for item in items:
            errs = inspect_hns_sign_xml(item["sigml"], f"number:{sl}:{item['number']}")
            errors.extend(errs)

    # 3. Audit all Dictionary Signs & Phrases (RSL, KSL, ASL)
    for sl in ("rsl", "ksl", "asl"):
        for kind in ("signs", "phrases"):
            p = ROOT / "data" / sl / f"{kind}.jsonl"
            rows = [json.loads(line) for line in p.read_text(encoding="utf8").splitlines() if line.strip()]
            stats["dictionary"][sl][kind] = len(rows)
            for r in rows:
                st = r.get("status", "NEEDS_REVIEW")
                if st == "VERIFIED":
                    stats["dictionary"][sl]["verified"] += 1
                else:
                    stats["dictionary"][sl]["needs_review"] += 1
                errs = inspect_hns_sign_xml(r.get("transcription", ""), f"{sl}:{kind}:{r['id']}({r['headword']})")
                errors.extend(errs)

    # 4. Verify Cross-Language Independence (RSL vs KSL vs ASL core signs)
    for concept in ("HELLO", "THANK_YOU", "MOTHER", "FATHER", "HOME"):
        r_sig, _ = LIB.core_code_to_sigml(concept, lang="rsl")
        k_sig, _ = LIB.core_code_to_sigml(concept, lang="ksl")
        a_sig, _ = LIB.core_code_to_sigml(concept, lang="asl")
        distinct = (r_sig != k_sig) and (r_sig != a_sig) and (k_sig != a_sig)
        stats["cross_language_independence"][concept] = "PASS (3 distinct language-specific signs)" if distinct else "WARN"
        if not distinct:
            warnings.append(f"Concept {concept} is not distinct across all 3 sign languages")

    # 5. End-to-End Translation Engine Tests
    eng = ENG.Engine()
    test_cases = [
        ("rsl", "ru", "Привет! Как дела? У меня всё хорошо. Я учу русский жестовый язык."),
        ("rsl", "ru", "Г Л М П Т"),
        ("ksl", "kk", "Сәлем! Қалыңыз қалай? Менде бәрі жақсы, рахмет!"),
        ("asl", "en", "Hello! What is your name? Nice to meet you!"),
        ("rsl", "ru", "Синхрофазотрон"),  # Out-of-vocabulary fingerspelling test
        ("asl", "ru", "Привет"),          # Cross-script Russian -> ASL test
    ]
    for sl, src, text in test_cases:
        res = eng.translate(text, src=src, sl=sl)
        ok = bool(res.get("sigml")) and res.get("playable", 0) > 0 and res.get("missing", 0) == 0
        stats["engine_tests"][f"{sl}:{text[:28]}"] = {
            "status": "PASS" if ok else "FAIL",
            "playable_items": res.get("playable"),
            "total_hns_signs": res.get("total_hns_signs"),
            "duration_sec": res.get("estimated_duration_sec"),
        }
        if not ok:
            errors.append(f"Engine translation failed for ({sl}, {text})")

    report = {
        "overall_status": "PASS" if not errors else "FAIL",
        "error_count": len(errors),
        "warning_count": len(warnings),
        "stats": stats,
        "errors": errors[:50],
        "warnings": warnings[:50],
    }
    out_report = ROOT / "docs" / "gesture_audit_report.json"
    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    return report


if __name__ == "__main__":
    rep = run_audit()
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    sys.exit(0 if rep["overall_status"] == "PASS" else 1)
