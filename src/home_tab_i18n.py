"""Safe, JSON-only localization for Fusion 360's local Home Tab Webpack bundle.

Only rewrites the self-contained `JSON.parse('{"text":{...}}')` dictionary literal
inside `FusionCDEHostApps/fusion-home-tab/*.js`—never touching executable JS code.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

HOME_TAB_AR: dict[str, str] = {
    "greeting.title.firstSession": "مرحبًا بك في Fusion، {userName}",
    "greeting.title.returning": "مرحبًا {userName}",
    "greeting.editTooltip": "تحديث ملف My Fusion والتفضيلات الأساسية.",
    "welcome.getStarted": "خطوات البداية السريعة",
    "welcome.takeTour": "جولة سريعة للتعرّف على الواجهة",
    "welcome.openSamples": "فتح نماذج جاهزة لاستكشاف التصاميم المكتملة",
    "welcome.followTutorials": "متابعة الدروس التعليمية خطوة بخطوة",
    "welcome.accordionHeader": "الأدوات المصغّرة",
    "topSection.sectionTitle": "ابدأ العمل",
    "topSection.newDesign": "جديد",
    "topSection.newProject": "مشروع جديد",
    "topSection.openDesign": "فتح",
    "topSection.uploadDesign": "رفع",
    "topSection.offlineTooltip": "غير متاح دون اتصال بالإنترنت",
    "topSection.basicAccessTooltip": "غير متاح في وضع الوصول الأساسي",
    "topSection.newDefaultDoc.Design": "تصميم جديد",
    "topSection.newDefaultDoc.PartDesign": "تصميم جزء جديد",
    "topSection.newDefaultDoc.AssemblyDesign": "تصميم تجميع جديد",
    "topSection.newDefaultDoc.HybridDesign": "تصميم هجين جديد",
    "topSection.newDefaultDoc.ElectronicsDesign": "تصميم إلكترونيات جديد",
    "topSection.newDefaultDoc.ElectronicsLibrary": "مكتبة إلكترونيات جديدة",
    "recents.sectionTitle": "الملفات الأخيرة",
    "recommendations.sectionTitle": "طرق الاستكشاف",
    "recommendations.youtube.title": "قناة YouTube",
    "recommendations.youtube.description": "شاهد مقاطع تشرح الميزات ومسارات العمل والتحديثات.",
    "recommendations.selfPacedLearning.title": "التعلّم الذاتي",
    "recommendations.selfPacedLearning.description": "تابع سلاسل فيديو منظمة بالسرعة التي تناسبك.",
    "recommendations.solidworksTransition.title": "دليل الانتقال من SOLIDWORKS",
    "recommendations.solidworksTransition.description": "شاهد سلسلة مخصصة لبدء العمل في Fusion.",
    "recommendations.tutorials.title": "الدروس التعليمية",
    "recommendations.tutorials.description": "تابع الشروحات المكتوبة في وثائق البرنامج.",
    "recommendations.forums.title": "المنتديات",
    "recommendations.forums.description": "اطرح الأسئلة وتعلّم من مستخدمي Fusion الآخرين.",
    "recommendations.blog.title": "المدونة",
    "recommendations.blog.description": "ابقَ على اطلاع بأحدث أخبار ونصائح Fusion.",
    "recommendations.appStore.title": "متجر التطبيقات",
    "recommendations.appStore.description": "اكتشف الإضافات المصمّمة لبرنامج Fusion.",
    "recommendations.marketplace.title": "سوق التصميم والتصنيع",
    "recommendations.marketplace.description": "اكتشف التطبيقات المصمّمة لبرنامج Fusion.",
    "entitlement.title.trial": "نسخة Fusion التجريبية",
    "entitlement.title.trial.short": "تجريبي",
    "entitlement.title.commercial": "اشتراك Fusion",
    "entitlement.title.commercial.short": "اشتراك",
    "entitlement.title.education": "Fusion للتعليم",
    "entitlement.title.education.short": "تعليمي",
    "entitlement.title.personal": "Fusion للاستخدام الشخصي",
    "entitlement.title.personal.short": "شخصي",
    "entitlement.title.startup": "Fusion للشركات الناشئة",
    "entitlement.title.startup.short": "ناشئة",
    "entitlement.title.flex": "Fusion",
    "entitlement.title.flex.short": "Flex",
    "entitlement.badge.expiring": "تنتهي قريبًا",
    "entitlement.badge.expired": "منتهية الصلاحية",
    "entitlement.badge.lowTokenBalance": "رصيد توكينات منخفض",
    "entitlement.badge.noTokensLeft": "لا توجد توكينات متبقية",
    "entitlement.subtitle.flex": "تصل إلى Fusion عبر <LINK:flex>Autodesk Flex<END>.",
    "entitlement.subtitle.subscriptionAndExtensions": "يتضمن جميع وظائف Fusion والوصول إلى كافة <LINK:extensions>الإضافات<END> خلال الفترة التجريبية.",
    "entitlement.subtitle.expired": "أنت الآن في وضع <LINK:access>الوصول الأساسي<END> للقراءة فقط.",
    "entitlement.subtitle.expiredTrial": "أنت الآن في وضع <LINK:access>الوصول الأساسي<END> للقراءة فقط. اشترك لاستعادة الوصول الكامل.",
    "entitlement.subtitle.advancedCapabilities": "وسّع قدرات التصميم والتصنيع باستخدام <LINK:extensions>الميزات المتقدمة<END>.",
    "entitlement.status.expiring": "تنتهي في {date}",
    "entitlement.status.expired": "انتهت في {date}",
    "entitlement.status.autoRenew": "تُجدَّد تلقائيًا في {date}",
    "entitlement.action.openPlansAndPricing": "عرض الخطط والأسعار",
    "entitlement.action.openAccount": "الانتقال إلى حسابي",
    "entitlement.action.renewEntitlement": "تجديد",
    "entitlement.action.confirmEducationEligibility": "تأكيد الأهلية",
    "entitlement.action.buyTokens": "شراء توكينات",
    "entitlement.action.extensions": "عرض الإضافات",
    "entitlement.trial.daysDenominator": "30 يومًا",
    "whatsNew.title": "ما الجديد في Fusion",
    "whatsNew.subTitle": "استكشف التحديثات والتحسينات في أحدث إصدار.",
    "whatsNew.subTitle.highlight": "استكشف هذه الميزة الرئيسية والمزيد في أحدث إصدار.",
    "whatsNew.actionLabel": "اعرف المزيد",
    "whatsNew.highlight.refreshedHome": "تجربة محدثة لصفحة البداية",
    "whatsNew.highlight.constructionGeometry": "تحديثات الهندسة الإنشائية",
    "whatsNew.highlight.threadsLibrary": "مكتبة اللوالب المرتبطة بالمركز",
    "whatsNew.highlight.electronicsImport": "دعم جديد لاستيراد الإلكترونيات",
    "whatsNew.highlight.clearingToolpath": "استراتيجية جديدة لمسار التفريغ",
    "whatsNew.fy27july.b1": "تجربة محدثة لصفحة البداية",
    "whatsNew.fy27july.d1": "تحديثات الهندسة الإنشائية",
    "whatsNew.fy27july.d2": "مكتبة اللوالب المرتبطة بالمركز",
    "whatsNew.fy27july.m1": "استراتيجية جديدة لمسار التفريغ",
    "whatsNew.fy27july.m2": "تحسين التشغيل المائل (Ramp)",
    "whatsNew.fy27july.e1": "دعم جديد لاستيراد الإلكترونيات",
    "whatsNew.fy27july.e2": "تبسيط قيود النحاس",
    "whatsNew.fy27sept.b1": "أمثلة متكاملة لمسارات العمل",
    "whatsNew.fy27sept.d1": "تحليل خريطة البيئة",
    "whatsNew.fy27sept.d2": "تحديثات الهندسة الإنشائية",
    "whatsNew.fy27sept.d3": "تحسين التوصيل المقطعي المغلق",
    "whatsNew.fy27sept.d4": "إضاءة المشهد في التصيير",
    "whatsNew.fy27sept.m1": "إنشاء حوامل الأدوات من المجسمات الصلبة",
    "whatsNew.fy27sept.m2": "تحسينات التشغيل القطبي",
    "whatsNew.fy27sept.m3": "تحسينات تحليل الشرائح",
    "whatsNew.fy27sept.m4": "تشذيب حركات الثقب المتصادمة",
    "whatsNew.fy27sept.e1": "تأليف الناقلات للوحدات",
    "whatsNew.fy27sept.e2": "الثقوب المطلية في لوحات PCB",
    "whatsNew.fy27sept.e3": "تحديثات بيانات المكوّنات",
    "whatsNew.fy27sept.e4": "التوجيه التلقائي للمخططات",
    "hub.inviteMembers": "دعوة أعضاء",
    "hub.switchHub": "تبديل المركز",
    "hub.offlineTooltip": "غير متاح دون اتصال بالإنترنت",
}

_MARKER = 'JSON.parse(\'{"text":'
_PH_BRACE_RE = re.compile(r"\{[A-Za-z0-9_]+\}")


def _same_placeholders(en: str, ar: str) -> bool:
    return sorted(_PH_BRACE_RE.findall(en)) == sorted(_PH_BRACE_RE.findall(ar))


def find_home_tab_bundle(fusion_root: Path) -> Path | None:
    ht_dir = fusion_root / "FusionCDEHostApps/fusion-home-tab"
    if not ht_dir.exists():
        return None
    for p in sorted(ht_dir.glob("*.js")):
        if p.stat().st_size < 1_000_000:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if _MARKER in txt and '"topSection.sectionTitle"' in txt:
            return p
    return None


def find_fcdr_home_tab_bundles(fcdr_base: Path | None = None) -> list[Path]:
    """Locate live FCDR Release Home Tab JS bundles under %APPDATA%/Autodesk/Neutron Platform/fcdr."""
    if fcdr_base is None:
        appdata = os.environ.get("APPDATA", "")
        if not appdata:
            return []
        fcdr_base = Path(appdata) / "Autodesk/Neutron Platform/fcdr"
    if not fcdr_base.exists():
        return []
    hits: list[Path] = []
    for p in sorted(fcdr_base.glob("*/fcdr/fusion-home-tab/*/Release/fusion-home-tab/*.js")):
        if p.stat().st_size < 1_000_000:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if _MARKER in txt and '"topSection.sectionTitle"' in txt:
            hits.append(p)
    return hits


def _matches_locale(text_map: dict, target_locale: str) -> bool:
    section_title = text_map.get("topSection.sectionTitle")
    new_design = text_map.get("topSection.newDefaultDoc.Design")
    if target_locale == "en":
        return section_title == "Start working" or new_design == "New Design"
    if target_locale == "tr":
        return section_title == "Çalışmaya başla" or new_design == "Yeni Tasarım"
    return False


def patch_home_tab_bytes(raw_bytes: bytes, target_locale: str = "en") -> tuple[bytes, int]:
    """Safely patch only the target locale's `JSON.parse('{"text":{...}}')` block inside Home Tab JS."""
    txt = raw_bytes.decode("utf-8")
    search_pos = 0
    while True:
        idx = txt.find('"topSection.sectionTitle"', search_pos)
        if idx == -1:
            return raw_bytes, 0
        search_pos = idx + 1

        m_start = txt.rfind(_MARKER, max(0, idx - 30000), idx)
        if m_start == -1:
            continue

        lit_start = m_start + len("JSON.parse('")
        i = lit_start
        while i < len(txt):
            if txt[i] == "\\":
                i += 2
                continue
            if txt[i] == "'":
                break
            i += 1
        if i >= len(txt):
            continue

        raw_js_str = txt[lit_start:i]
        json_str = raw_js_str.replace("\\'", "'")
        try:
            data = json.loads(json_str)
        except Exception:
            continue
        text_map = data.get("text")
        if not isinstance(text_map, dict) or not _matches_locale(text_map, target_locale):
            continue

        replaced = 0
        for k, orig_val in list(text_map.items()):
            ar_val = HOME_TAB_AR.get(k)
            if ar_val and isinstance(orig_val, str) and _same_placeholders(orig_val, ar_val):
                text_map[k] = ar_val
                replaced += 1

        # Re-serialize cleanly back into a single-quoted JS string literal for JSON.parse('...')
        new_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        # Escape backslashes and single quotes for JS single-quoted string literal
        new_js_str = new_json.replace("\\", "\\\\").replace("'", "\\'")
        # Round-trip sanity check before returning bytes
        roundtrip = json.loads(new_js_str.replace("\\'", "'").replace("\\\\", "\\"))
        assert len(roundtrip["text"]) == len(text_map)

        out_txt = txt[:lit_start] + new_js_str + txt[i:]
        return out_txt.encode("utf-8"), replaced
