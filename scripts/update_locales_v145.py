"""Applies v1.4.5 UI/UX polish keys (rainbow dot guide, pastel opacity/saturation, Stage 1 steps, case badges) across all 14 locales."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Dict, Set

ROOT = Path(__file__).resolve().parent.parent
LOCALES_DIR = ROOT / "locales"
PLACEHOLDER = re.compile(r"\{(\w+)\}")

V145_PACKS: Dict[str, Dict[str, str]] = {
    "en": {
        "fg_style_minimal": "Guide: Animated Rainbow Dot",
        "set_mastery_opacity": "Accuracy Key Color Opacity:",
        "set_mastery_saturation": "Accuracy Key Color Saturation:",
        "act_s1_fj": "Index Anchor Keys (F · J)",
        "act_s1_dk": "Index + Middle Keys (D · F · J · K)",
        "act_s1_sl": "Add Ring Fingers (S · D · F · J · K · L)",
        "act_s1_all8": "Full 8-Finger Anchor Check (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "[UPPERCASE · Shift]",
        "gaze_case_lower_badge": "[lowercase]",
    },
    "ko": {
        "fg_style_minimal": "가이드: 무지개 점 애니메이션",
        "set_mastery_opacity": "정확도 키 색상 불투명도:",
        "set_mastery_saturation": "정확도 키 색상 채도:",
        "act_s1_fj": "검지 기준 자리 (F · J)",
        "act_s1_dk": "검지 + 중지 확장 (D · F · J · K)",
        "act_s1_sl": "약지 확장 (S · D · F · J · K · L)",
        "act_s1_all8": "기본 8손가락 전체 점검 (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "【대문자 · Shift】",
        "gaze_case_lower_badge": "[소문자]",
    },
    "tr": {
        "fg_style_minimal": "Rehber: Hareketli Gökkuşağı Nokta",
        "set_mastery_opacity": "Doğruluk Tuş Rengi Opaklığı:",
        "set_mastery_saturation": "Doğruluk Tuş Rengi Doygunluğu:",
        "act_s1_fj": "İşaret Parmağı Temel Tuşları (F · J)",
        "act_s1_dk": "İşaret + Orta Parmak (D · F · J · K)",
        "act_s1_sl": "Yüzük Parmağı Ekleme (S · D · F · J · K · L)",
        "act_s1_all8": "8 Parmak Temel Yer Kontrolü (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "[BÜYÜK HARF · Shift]",
        "gaze_case_lower_badge": "[küçük harf]",
    },
    "de": {
        "fg_style_minimal": "Führung: Animierter Regenbogenpunkt",
        "set_mastery_opacity": "Deckkraft der Genauigkeitsfarben:",
        "set_mastery_saturation": "Sättigung der Genauigkeitsfarben:",
        "act_s1_fj": "Zeigefinger-Leittasten (F · J)",
        "act_s1_dk": "Zeige- + Mittelfinger (D · F · J · K)",
        "act_s1_sl": "Ringfinger erweitern (S · D · F · J · K · L)",
        "act_s1_all8": "8-Finger-Grundstellung prüfen (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "[GROSSBUCHSTABE · Shift]",
        "gaze_case_lower_badge": "[Kleinbuchstabe]",
    },
    "fr": {
        "fg_style_minimal": "Guide : Point arc-en-ciel animé",
        "set_mastery_opacity": "Opacité des couleurs de précision :",
        "set_mastery_saturation": "Saturation des couleurs de précision :",
        "act_s1_fj": "Repères des index (F · J)",
        "act_s1_dk": "Index + majeurs (D · F · J · K)",
        "act_s1_sl": "Ajouter les annulaires (S · D · F · J · K · L)",
        "act_s1_all8": "Bilan des 8 doigts de base (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "[MAJUSCULE · Shift]",
        "gaze_case_lower_badge": "[minuscule]",
    },
    "es": {
        "fg_style_minimal": "Guía: Punto arcoíris animado",
        "set_mastery_opacity": "Opacidad del color de precisión:",
        "set_mastery_saturation": "Saturación del color de precisión:",
        "act_s1_fj": "Teclas guía de índices (F · J)",
        "act_s1_dk": "Índices + medios (D · F · J · K)",
        "act_s1_sl": "Añadir anulares (S · D · F · J · K · L)",
        "act_s1_all8": "Prueba de 8 dedos base (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "[MAYÚSCULA · Shift]",
        "gaze_case_lower_badge": "[minúscula]",
    },
    "it": {
        "fg_style_minimal": "Guida: Punto arcobaleno animato",
        "set_mastery_opacity": "Opacità colore precisione:",
        "set_mastery_saturation": "Saturazione colore precisione:",
        "act_s1_fj": "Tasti guida indici (F · J)",
        "act_s1_dk": "Indici + medi (D · F · J · K)",
        "act_s1_sl": "Aggiungi anulari (S · D · F · J · K · L)",
        "act_s1_all8": "Verifica 8 dita base (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "[MAIUSCOLA · Shift]",
        "gaze_case_lower_badge": "[minuscola]",
    },
    "pt": {
        "fg_style_minimal": "Guia: Ponto arco-íris animado",
        "set_mastery_opacity": "Opacidade da cor de precisão:",
        "set_mastery_saturation": "Saturação da cor de precisão:",
        "act_s1_fj": "Teclas guia dos indicadores (F · J)",
        "act_s1_dk": "Indicadores + médios (D · F · J · K)",
        "act_s1_sl": "Adicionar anelares (S · D · F · J · K · L)",
        "act_s1_all8": "Teste dos 8 dedos base (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "[MAIÚSCULA · Shift]",
        "gaze_case_lower_badge": "[minúscula]",
    },
    "ru": {
        "fg_style_minimal": "Подсказка: Радужная точка (анимация)",
        "set_mastery_opacity": "Непрозрачность цвета точности:",
        "set_mastery_saturation": "Насыщенность цвета точности:",
        "act_s1_fj": "Опорные клавиши указательных (F · J)",
        "act_s1_dk": "Указательные + средние (D · F · J · K)",
        "act_s1_sl": "Добавить безымянные (S · D · F · J · K · L)",
        "act_s1_all8": "Проверка всех 8 опорных клавиш (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "[ЗАГЛАВНАЯ · Shift]",
        "gaze_case_lower_badge": "[строчная]",
    },
    "ar": {
        "fg_style_minimal": "الدليل: نقطة قوس قزح متحركة",
        "set_mastery_opacity": "عتامة لون الدقة:",
        "set_mastery_saturation": "تشبع لون الدقة:",
        "act_s1_fj": "مفاتيح ارتكاز السبابة (F · J)",
        "act_s1_dk": "السبابة والوسطى (D · F · J · K)",
        "act_s1_sl": "إضافة البنصر (S · D · F · J · K · L)",
        "act_s1_all8": "اختبار 8 أصابع أساسية (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "[حرف كبير · Shift]",
        "gaze_case_lower_badge": "[حرف صغير]",
    },
    "zh-CN": {
        "fg_style_minimal": "引导：动态彩虹圆点",
        "set_mastery_opacity": "准确率按键颜色不透明度:",
        "set_mastery_saturation": "准确率按键颜色饱和度:",
        "act_s1_fj": "食指基准键位 (F · J)",
        "act_s1_dk": "食指 + 中指扩展 (D · F · J · K)",
        "act_s1_sl": "无名指扩展 (S · D · F · J · K · L)",
        "act_s1_all8": "8指基准键位综合检测 (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "【大写 · Shift】",
        "gaze_case_lower_badge": "[小写]",
    },
    "zh-TW": {
        "fg_style_minimal": "引導：動態彩虹圓點",
        "set_mastery_opacity": "準確率按鍵顏色不透明度:",
        "set_mastery_saturation": "準確率按鍵顏色飽和度:",
        "act_s1_fj": "食指基準鍵位 (F · J)",
        "act_s1_dk": "食指 + 中指擴展 (D · F · J · K)",
        "act_s1_sl": "無名指擴展 (S · D · F · J · K · L)",
        "act_s1_all8": "8指基準鍵位綜合檢測 (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "【大寫 · Shift】",
        "gaze_case_lower_badge": "[小寫]",
    },
    "ja": {
        "fg_style_minimal": "ガイド：レインボードットアニメーション",
        "set_mastery_opacity": "正確率キー色の不透明度:",
        "set_mastery_saturation": "正確率キー色の彩度:",
        "act_s1_fj": "人差し指ホーム基準 (F · J)",
        "act_s1_dk": "人差し指＋中指 (D · F · J · K)",
        "act_s1_sl": "薬指を追加 (S · D · F · J · K · L)",
        "act_s1_all8": "基本8指ホーム総点検 (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "【大文字 · Shift】",
        "gaze_case_lower_badge": "[小文字]",
    },
    "nl": {
        "fg_style_minimal": "Gids: Geanimeerde regenboogstip",
        "set_mastery_opacity": "Dekking nauwkeurigheidskleur:",
        "set_mastery_saturation": "Verzadiging nauwkeurigheidskleur:",
        "act_s1_fj": "Wijsvinger-basistoetsen (F · J)",
        "act_s1_dk": "Wijs- + middelvingers (D · F · J · K)",
        "act_s1_sl": "Ringvingers toevoegen (S · D · F · J · K · L)",
        "act_s1_all8": "Controle alle 8 basisvingers (A · S · D · F · J · K · L · Ş)",
        "gaze_case_upper_badge": "[HOOFDLETTER · Shift]",
        "gaze_case_lower_badge": "[kleine letter]",
    },
}


def collect_static_i18n_keys() -> Set[str]:
    used: Set[str] = set()
    for sub in ("ui", "core", "games"):
        for py in (ROOT / sub).rglob("*.py"):
            tree = ast.parse(py.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    fn = node.func
                    is_t = (isinstance(fn, ast.Name) and fn.id == "t") or (
                        isinstance(fn, ast.Attribute) and fn.attr == "t"
                    )
                    if is_t and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                        used.add(node.args[0].value)
    return used


def main() -> None:
    en_keys = set(V145_PACKS["en"].keys())
    for lang, pack in V145_PACKS.items():
        assert set(pack.keys()) == en_keys, f"Key mismatch in V145_PACKS[{lang}]"
        fp = LOCALES_DIR / f"{lang}.json"
        data = json.loads(fp.read_text(encoding="utf-8"))
        data.update(pack)
        fp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    en_full = json.loads((LOCALES_DIR / "en.json").read_text(encoding="utf-8"))
    for fp in sorted(LOCALES_DIR.glob("*.json")):
        loc = json.loads(fp.read_text(encoding="utf-8"))
        missing = set(en_full.keys()) - set(loc.keys())
        assert not missing, f"{fp.name} missing keys: {missing}"
        for k, en_v in en_full.items():
            assert set(PLACEHOLDER.findall(en_v)) == set(PLACEHOLDER.findall(loc[k])), (
                f"Placeholder mismatch in {fp.name}[{k}]"
            )

    used = collect_static_i18n_keys()
    missing_used = sorted(k for k in used if k not in en_full and not k.startswith("finger_"))
    assert not missing_used, f"Static t(...) keys missing from en.json: {missing_used}"
    print(f"Updated all {len(V145_PACKS)} locales cleanly ({len(en_full)} keys each, 0 missing static keys).")


if __name__ == "__main__":
    main()
