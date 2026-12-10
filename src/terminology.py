"""User-customizable CAD/CAM terminology catalog and context-scoped override engine.

Follows context-scoped (`when_en`) replacement rules: a user's terminology choice
for term T is only applied when the original English source string actually matches
T's English boundary pattern, and format specifiers/HTML tags remain protected.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from cad_glossary import _HTML_TAG_RE, mask_placeholders, unmask_placeholders, validate_specifiers

AR_BOUNDARY_L = r"(?<![\u0600-\u06FF\w])"
AR_BOUNDARY_R = r"(?![\u0600-\u06FF\w])"


def _term(
    tid: str,
    en: str,
    category: str,
    freq: int,
    options: list[str],
    when_en: str,
    ar_stems: list[str],
    workshop: str | None = None,
    exact_templates: dict[str, str] | None = None,
) -> dict[str, Any]:
    return {
        "id": tid,
        "en": en,
        "category": category,
        "freq": freq,
        "default": options[0],
        "workshop": workshop or options[-1],
        "options": options,
        "when_en": when_en,
        "ar_stems": ar_stems,
        "exact_templates": exact_templates or {},
    }


TERMINOLOGY_CATALOG: list[dict[str, Any]] = [
    # 1. التصميم والنمذجة (Modeling & Design)
    _term(
        "design", "Design", "النمذجة والتصميم", 1802,
        ["تصميم", "نموذج هندسي", "مشروع تصميم"],
        r"\bdesigns?\b", ["التصميم", "تصميم"],
        workshop="تصميم",
        exact_templates={"Design": "{v}", "New Design": "{v} جديد"},
    ),
    _term(
        "body", "Body", "النمذجة والتصميم", 1598,
        ["جسم", "مجسم صلب", "كتلة"],
        r"\b(?:body|bodies)\b", ["الجسم", "جسم"],
        workshop="مجسم صلب",
        exact_templates={"Body": "{v}", "New Body": "{v} جديد", "Split Body": "تقسيم {v}"},
    ),
    _term(
        "extrude", "Extrude", "النمذجة والتصميم", 132,
        ["بثق", "سحب ثلاثي الأبعاد", "تمديد حجمي", "إكسترود (Extrude)"],
        r"\bextrud(?:e|ed|ing|es)\b|\bextrusion\b", ["البثق", "بثق"],
        workshop="إكسترود (Extrude)",
        exact_templates={"Extrude": "{v}"},
    ),
    _term(
        "revolve", "Revolve", "النمذجة والتصميم", 54,
        ["تدوير مجسم", "لف حول محور", "دوران مفرود", "ريفولف (Revolve)"],
        r"\brevolv(?:e|ed|ing|es)\b", ["تدوير مجسم", "تدوير"],
        workshop="لف حول محور",
        exact_templates={"Revolve": "{v}"},
    ),
    _term(
        "sweep", "Sweep", "النمذجة والتصميم", 72,
        ["سحب على مسار", "امتداد على مسار", "اجتياح"],
        r"\bsweeps?\b", ["سحب على مسار", "اجتياح"],
        workshop="سحب على مسار",
        exact_templates={"Sweep": "{v}"},
    ),
    _term(
        "loft", "Loft", "النمذجة والتصميم", 45,
        ["توصيل مقطعي", "انتقال متدرج", "لوفت (Loft)"],
        r"\blofts?\b", ["توصيل مقطعي"],
        workshop="لوفت (Loft)",
        exact_templates={"Loft": "{v}"},
    ),
    _term(
        "fillet", "Fillet", "النمذجة والتصميم", 163,
        ["تدوير الحواف", "شطب دائري", "قوس حافة", "فيلت (Fillet)"],
        r"\bfillets?\b", ["تدوير الحواف", "تدوير حواف"],
        workshop="فيلت (Fillet)",
        exact_templates={"Fillet": "{v}", "Rule Fillet": "{v} بالقاعدة"},
    ),
    _term(
        "chamfer", "Chamfer", "النمذجة والتصميم", 147,
        ["شطف", "شطب مائل", "كسر الحافة", "شامفر (Chamfer)"],
        r"\bchamfers?\b", ["شطف مائل", "شطف"],
        workshop="شامفر (Chamfer)",
        exact_templates={"Chamfer": "{v}"},
    ),
    _term(
        "shell", "Shell", "النمذجة والتصميم", 76,
        ["تفريغ جداري", "تجويف بقشرة", "شل (Shell)"],
        r"\bshells?\b", ["تفريغ جداري", "تفريغ"],
        workshop="تفريغ جداري",
        exact_templates={"Shell": "{v}"},
    ),
    _term(
        "draft", "Draft", "النمذجة والتصميم", 86,
        ["ميل السحب", "زاوية السحب", "سلب الجدران", "درافت (Draft)"],
        r"\bdrafts?\b", ["ميل السحب"],
        workshop="زاوية السحب",
        exact_templates={"Draft": "{v}", "Draft Analysis": "تحليل {v}"},
    ),
    _term(
        "hole", "Hole", "النمذجة والتصميم", 680,
        ["ثقب", "فتحة", "تخريم"],
        r"\bholes?\b", ["الثقب", "ثقب"],
        workshop="ثقب",
        exact_templates={"Hole": "{v}"},
    ),
    _term(
        "thread", "Thread", "النمذجة والتصميم", 522,
        ["لولب (سن)", "سن لولبي", "تسنين", "قلاووظ"],
        r"\bthreads?\b", ["لولب (سن)", "لولبة", "لولب"],
        workshop="قلاووظ",
        exact_templates={"Thread": "{v}"},
    ),
    _term(
        "surface", "Surface", "النمذجة والتصميم", 694,
        ["سطح", "قشرة سطحية", "سيرفس (Surface)"],
        r"\bsurfaces?\b", ["السطح", "سطح"],
        workshop="سطح",
        exact_templates={"Surface": "{v}", "SURFACE": "{v}"},
    ),
    _term(
        "mesh", "Mesh", "النمذجة والتصميم", 661,
        ["شبكة مثلثية", "شبكة مجسمة", "ميش (Mesh)"],
        r"\bmeshes\b|\bmesh\b", ["شبكة مثلثية", "الشبكة المثلثية"],
        workshop="ميش (Mesh)",
        exact_templates={"Mesh": "{v}", "MESH": "{v}", "Create Mesh": "إنشاء {v}", "Insert Mesh": "إدراج {v}"},
    ),
    _term(
        "sheet_metal", "Sheet Metal", "النمذجة والتصميم", 241,
        ["صفائح معدنية", "أعمال الصاج", "صاج معدني"],
        r"\bsheet\s+metal\b", ["الصفائح المعدنية", "صفائح معدنية"],
        workshop="أعمال الصاج",
        exact_templates={"Sheet Metal": "{v}", "SHEET METAL": "{v}", "Sheet Metal Rules": "قواعد {v}"},
    ),
    # 2. الرسم والقيود (Sketch & Constraints)
    _term(
        "sketch", "Sketch", "الرسم والقيود", 711,
        ["رسم ثنائي الأبعاد", "رسم تخطيطي", "سكتش (Sketch)"],
        r"\bsketch(?:es|ed|ing)?\b", ["رسم ثنائي الأبعاد", "الرسم ثنائي الأبعاد"],
        workshop="سكتش (Sketch)",
        exact_templates={
            "Sketch": "{v}",
            "SKETCH": "{v}",
            "Create Sketch": "إنشاء {v}",
            "Edit Sketch": "تحرير {v}",
            "Finish Sketch": "إنهاء {v}",
        },
    ),
    _term(
        "profile", "Profile", "الرسم والقيود", 554,
        ["مقطع", "محيط مغلق", "بروفيل (Profile)"],
        r"\bprofiles?\b", ["المقطع", "مقطع"],
        workshop="مقطع",
        exact_templates={"Profile": "{v}"},
    ),
    _term(
        "offset", "Offset", "الرسم والقيود", 658,
        ["إزاحة", "نسخ موازٍ", "أوفست (Offset)"],
        r"\boffsets?\b", ["الإزاحة", "إزاحة"],
        workshop="أوفست (Offset)",
        exact_templates={"Offset": "{v}", "Offset Plane": "مستوى {v}", "Offset Face": "{v} الوجه"},
    ),
    _term(
        "pattern", "Pattern", "الرسم والقيود", 386,
        ["تكرار", "مصفوفة تكرار", "نمط"],
        r"\bpatterns?\b", ["التكرار", "تكرار"],
        workshop="تكرار",
        exact_templates={
            "Pattern": "{v}",
            "Circular Pattern": "{v} دائري",
            "Rectangular Pattern": "{v} مستطيل",
            "Pattern on Path": "{v} على مسار",
        },
    ),
    _term(
        "mirror", "Mirror", "الرسم والقيود", 103,
        ["انعكاس", "نسخ متناظر", "مرآة"],
        r"\bmirrors?\b", ["الانعكاس", "انعكاس"],
        workshop="مرآة",
        exact_templates={"Mirror": "{v}"},
    ),
    _term(
        "constraint", "Constraint", "الرسم والقيود", 342,
        ["قيد هندسي", "تقييد", "علاقة تثبيت"],
        r"\bconstraints?\b", ["القيد الهندسي", "قيد هندسي", "القيود", "قيود"],
        workshop="تقييد",
        exact_templates={"Constraints": "{v}", "CONSTRAINTS": "{v}"},
    ),
    _term(
        "plane", "Plane", "الرسم والقيود", 683,
        ["مستوى", "سطح إسناد", "بلاين (Plane)"],
        r"\bplanes?\b", ["المستوى", "مستوى"],
        workshop="مستوى",
        exact_templates={"Plane": "{v}", "Midplane": "{v} أوسط"},
    ),
    # 3. التجميع والهيكل (Assembly & Structure)
    _term(
        "component", "Component", "التجميع والهيكل", 1716,
        ["مكوّن", "جزء مستقل", "قطعة"],
        r"\bcomponents?\b", ["المكوّن", "مكوّن"],
        workshop="جزء مستقل",
        exact_templates={"New Component": "{v} جديد", "Create Component": "إنشاء {v}"},
    ),
    _term(
        "assembly", "Assembly", "التجميع والهيكل", 449,
        ["تجميع", "تجميعة أجزاء", "تركيب"],
        r"\bassembl(?:y|ies)\b", ["التجميع", "تجميع"],
        workshop="تجميع",
        exact_templates={"Assembly": "{v}", "ASSEMBLY": "{v}"},
    ),
    _term(
        "joint", "Joint", "التجميع والهيكل", 275,
        ["مفصل", "وصلة حركة", "ربط متحرك"],
        r"\bjoints?\b", ["المفصل", "مفصل", "المفاصل"],
        workshop="وصلة حركة",
        exact_templates={"Joint": "{v}", "As-built Joint": "{v} في الموضع الحالي"},
    ),
    _term(
        "material", "Material", "التجميع والهيكل", 638,
        ["مادة", "خامة"],
        r"\bmaterials?\b", ["المادة", "مادة"],
        workshop="خامة",
        exact_templates={"Physical Material": "{v} الفيزيائية"},
    ),
    _term(
        "tolerance", "Tolerance", "التجميع والهيكل", 381,
        ["تفاوت", "سماحية", "دقة التفاوت"],
        r"\btolerances?\b", ["التفاوت", "تفاوت"],
        workshop="سماحية",
    ),
    # 4. التصنيع والمحاكاة (CAM & Simulation)
    _term(
        "manufacture", "Manufacture", "التصنيع والمحاكاة", 255,
        ["التصنيع", "التشغيل الآلي (CAM)", "الماكينات"],
        r"\bmanufactur(?:e|ing)\b", ["التصنيع"],
        workshop="التشغيل الآلي (CAM)",
        exact_templates={"Manufacture": "{v}", "Manufacturing": "{v}"},
    ),
    _term(
        "toolpath", "Toolpath", "التصنيع والمحاكاة", 444,
        ["مسار الأداة", "مسار القطع", "تولباث (Toolpath)"],
        r"\btoolpaths?\b", ["مسار الأداة"],
        workshop="تولباث (Toolpath)",
    ),
    _term(
        "milling", "Milling", "التصنيع والمحاكاة", 68,
        ["تفريز", "تشغيل بالفريزة", "فريزة CNC"],
        r"\bmilling\b", ["التفريز", "تفريز"],
        workshop="فريزة CNC",
        exact_templates={"Milling": "{v}"},
    ),
    _term(
        "turning", "Turning", "التصنيع والمحاكاة", 101,
        ["خراطة", "تشغيل بالمخرطة", "مخرطة CNC"],
        r"\bturning\b", ["الخراطة", "خراطة"],
        workshop="مخرطة CNC",
        exact_templates={"Turning": "{v}"},
    ),
    _term(
        "stock", "Stock", "التصنيع والمحاكاة", 531,
        ["خامة القطع", "المادة الخام", "كتلة التشغيل (Stock)"],
        r"\bstocks?\b", ["المخزون", "خامة القطع"],
        workshop="المادة الخام",
    ),
    _term(
        "render", "Render", "التصنيع والمحاكاة", 104,
        ["المعالجة المرئية", "معالجة مرئية", "التصيير", "الإخراج الواقعي", "رندر (Render)"],
        r"\brender(?:ing|ed|s)?\b", ["المعالجة المرئية", "معالجة مرئية", "التصيير", "تصيير"],
        workshop="المعالجة المرئية",
        exact_templates={"Render": "{v}", "RENDER": "{v}", "Rendering": "{v}"},
    ),
    _term(
        "simulation", "Simulation", "التصنيع والمحاكاة", 419,
        ["المحاكاة", "التحليل الهندسي", "اختبار الإجهاد"],
        r"\bsimulat(?:ion|e)\b", ["المحاكاة", "محاكاة"],
        workshop="المحاكاة",
        exact_templates={"Simulation": "{v}"},
    ),
    # 5. الإلكترونيات والواجهة (Electronics & UI)
    _term(
        "schematic", "Schematic", "الإلكترونيات والواجهة", 262,
        ["مخطط الدائرة", "المخطط التخطيطي", "سكيماتيك (Schematic)"],
        r"\bschematics?\b", ["مخطط الدائرة", "المخطط التخطيطي"],
        workshop="سكيماتيك (Schematic)",
    ),
    _term(
        "pcb", "PCB", "الإلكترونيات والواجهة", 350,
        ["لوحة دوائر مطبوعة", "لوحة إلكترونية", "بوردة PCB"],
        r"\bpcb\b", ["لوحة دوائر مطبوعة", "ثنائي الفينيل متعدد الكلور"],
        workshop="بوردة PCB",
        exact_templates={"PCB": "{v}", "3D PCB": "{v} ثلاثية الأبعاد"},
    ),
    _term(
        "timeline", "Timeline", "الإلكترونيات والواجهة", 149,
        ["الخط الزمني", "شريط مراحل التصميم", "تايم لاين (Timeline)"],
        r"\btimeline\b", ["الخط الزمني", "الجدول الزمني"],
        workshop="تايم لاين (Timeline)",
        exact_templates={"Timeline": "{v}"},
    ),
    _term(
        "preferences", "Preferences", "الإلكترونيات والواجهة", 139,
        ["التفضيلات", "إعدادات البرنامج"],
        r"\bpreferences?\b", ["التفضيلات"],
        workshop="إعدادات البرنامج",
        exact_templates={"Preferences": "{v}", "Preferences...": "{v}..."},
    ),
]

TERM_BY_ID: dict[str, dict[str, Any]] = {t["id"]: t for t in TERMINOLOGY_CATALOG}


def get_default_prefs_path() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Fusion360-Arabic/terminology_prefs.json"


def load_prefs(prefs_path: str | Path | None = None) -> dict[str, str]:
    """Load user terminology preferences, keeping only valid known option selections."""
    path = Path(prefs_path) if prefs_path else get_default_prefs_path()
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    if not isinstance(raw, dict):
        return {}
    cleaned: dict[str, str] = {}
    for tid, val in raw.items():
        term = TERM_BY_ID.get(tid)
        if term and isinstance(val, str) and val in term["options"] and val != term["default"]:
            cleaned[tid] = val
    return cleaned


def save_prefs(prefs: dict[str, str], prefs_path: str | Path | None = None) -> Path:
    path = Path(prefs_path) if prefs_path else get_default_prefs_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    cleaned = {
        tid: val
        for tid, val in prefs.items()
        if tid in TERM_BY_ID and isinstance(val, str) and val in TERM_BY_ID[tid]["options"]
    }
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
    return path


class TerminologyApplier:
    """Compiled context-scoped terminology rewriter."""

    def __init__(self, prefs: dict[str, str] | None = None) -> None:
        self.active_rules: list[dict[str, Any]] = []
        self.exact_map: dict[str, str] = {}
        if not prefs:
            return
        for tid, choice in prefs.items():
            term = TERM_BY_ID.get(tid)
            if not term or not choice or choice == term["default"] or choice not in term["options"]:
                continue
            for en_exact, tpl in term["exact_templates"].items():
                self.exact_map[en_exact] = tpl.format(v=choice)
            stems = sorted(term["ar_stems"], key=len, reverse=True)
            stem_alt = "|".join(re.escape(s) for s in stems)
            self.active_rules.append({
                "id": tid,
                "en_re": re.compile(term["when_en"], re.IGNORECASE),
                "ar_re": re.compile(f"{AR_BOUNDARY_L}(?:{stem_alt}){AR_BOUNDARY_R}"),
                "choice": choice,
            })

    def apply(self, en_src: str, ar_text: str) -> str:
        if not self.active_rules or not en_src or not ar_text:
            return ar_text
        stripped = en_src.strip()
        if stripped in self.exact_map:
            return self.exact_map[stripped]

        # Collect only rules whose English keyword actually appears in en_src
        matching = [r for r in self.active_rules if r["en_re"].search(en_src)]
        if not matching:
            return ar_text

        parts = _HTML_TAG_RE.split(ar_text)
        rebuilt: list[str] = []
        for part in parts:
            if not part:
                continue
            if _HTML_TAG_RE.fullmatch(part):
                rebuilt.append(part)
                continue
            masked, ph_map = mask_placeholders(part)
            cur = masked
            for rule in matching:
                cur = rule["ar_re"].sub(rule["choice"], cur)
            restored = unmask_placeholders(cur, ph_map)
            if restored is None:
                return ar_text
            rebuilt.append(restored)

        candidate = "".join(rebuilt)
        return candidate if validate_specifiers(en_src, candidate) else ar_text


def get_ui_catalog() -> dict[str, Any]:
    return {
        "terms": [
            {
                "id": t["id"],
                "en": t["en"],
                "category": t["category"],
                "freq": t["freq"],
                "default": t["default"],
                "workshop": t["workshop"],
                "options": t["options"],
            }
            for t in TERMINOLOGY_CATALOG
        ]
    }


def export_catalog_json(out_path: Path) -> None:
    out_path.write_text(json.dumps(get_ui_catalog(), ensure_ascii=False, indent=2), encoding="utf-8")
