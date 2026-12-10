"""Build end-user Fusion360-Arabic Standard and Pro release directories and ZIP archives."""

import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from build_arabic_pack import CACHE_PATH, build_cache, find_fusion_root, resolve_translation
from terminology import export_catalog_json

WORKSPACE = Path(__file__).resolve().parent.parent
DIST_DIR = WORKSPACE / "dist"
HASHED_REPO_DICT = WORKSPACE / "translations/translations_ar_hashed.json"


def hash_key(src: str) -> str:
    return hashlib.sha256(src.encode("utf-8")).hexdigest()[:16]


def make_install_bat(default_mode: str) -> str:
    if default_mode == "pro":
        mode_arg = "-Mode pro -HomeTab -Splash "
    elif default_mode == "standard":
        mode_arg = "-Mode standard -HomeTab -Splash "
    else:
        mode_arg = ""
    return (
        "@echo off\r\n"
        "setlocal\r\n"
        "if not exist \"%~dp0data\\installer.ps1\" (\r\n"
        "    echo [ERROR] Missing data\\installer.ps1.\r\n"
        "    echo Please extract all files from the ZIP archive before running Install-Arabic.bat.\r\n"
        "    pause\r\n"
        "    exit /b 1\r\n"
        ")\r\n"
        "set \"PS_EXE=powershell.exe\"\r\n"
        "if exist \"%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe\" set \"PS_EXE=%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe\"\r\n"
        "set \"F360_DATA_DIR=%~dp0data\"\r\n"
        "\"%PS_EXE%\" -NoProfile -Command \"Get-ChildItem -LiteralPath $env:F360_DATA_DIR -Recurse -ErrorAction SilentlyContinue | Unblock-File -ErrorAction SilentlyContinue\" >nul 2>&1\r\n"
        f"\"%PS_EXE%\" -NoProfile -STA -WindowStyle Hidden -ExecutionPolicy Bypass -File \"%~dp0data\\installer.ps1\" {mode_arg}%*\r\n"
        "if errorlevel 1 (\r\n"
        "    echo.\r\n"
        "    echo [ERROR] Failed to launch or complete installer.ps1 ^(exit code %ERRORLEVEL%^).\r\n"
        "    echo If Windows blocked the script, check SmartScreen or PowerShell ExecutionPolicy.\r\n"
        "    pause\r\n"
        "    exit /b %ERRORLEVEL%\r\n"
        ")\r\n"
        "exit /b 0\r\n"
    )


UNINSTALL_BAT = (
    "@echo off\r\n"
    "setlocal\r\n"
    "if not exist \"%~dp0data\\installer.ps1\" (\r\n"
    "    echo [ERROR] Missing data\\installer.ps1.\r\n"
    "    echo Please extract all files from the ZIP archive before running Uninstall-Arabic.bat.\r\n"
    "    pause\r\n"
    "    exit /b 1\r\n"
    ")\r\n"
    "set \"PS_EXE=powershell.exe\"\r\n"
    "if exist \"%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe\" set \"PS_EXE=%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe\"\r\n"
    "set \"F360_DATA_DIR=%~dp0data\"\r\n"
    "\"%PS_EXE%\" -NoProfile -Command \"Get-ChildItem -LiteralPath $env:F360_DATA_DIR -Recurse -ErrorAction SilentlyContinue | Unblock-File -ErrorAction SilentlyContinue\" >nul 2>&1\r\n"
    "\"%PS_EXE%\" -NoProfile -STA -WindowStyle Hidden -ExecutionPolicy Bypass -File \"%~dp0data\\installer.ps1\" -Uninstall %*\r\n"
    "if errorlevel 1 (\r\n"
    "    echo.\r\n"
    "    echo [ERROR] Failed to launch or complete uninstaller ^(exit code %ERRORLEVEL%^).\r\n"
    "    pause\r\n"
    "    exit /b %ERRORLEVEL%\r\n"
    ")\r\n"
    "exit /b 0\r\n"
)

README_AR = """<details>
<summary>English Technical Summary (Click to expand)</summary>

- **Scope:** Localizes ~50,000+ UI strings across Autodesk Fusion 360 (`StringTable`, `CAM360`, `FusionDocAcad`, `AdMaterialUI.qm`, `AdCoreUnitsUI.qm`, `AdUICore.qm`, `ContentServiceUIImp.qm`, `eagle_*.qm`, `Walkthrough`, and `qtbase_*.qm`).
- **Two Modes (inside one installer):**
  - **Complete (`-Mode pro`, default):** Deploys into `en-US` and dynamically patches the single UTF-16LE `en-US -> en` locale-table entry in `Applications\\CAM360\\NaNeuCAM10.dll` so the **Manufacture (CAM)** workspace is also localized in Arabic.
  - **Safe / Limited (`-Mode standard`):** Deploys into `en-US` without modifying any `.exe` or `.dll` binaries (100% Windows Smart App Control compatible). The **only difference** from Complete is that **Manufacture (CAM)** stays in English; ViewCube and cloud-hosted UI remain in English in both modes.
- **Layout:** Keeps outer Qt layout direction `LTR` by default for 3D viewport/toolbar stability (`-Rtl` flag available for experimental Qt mirroring).
- **Reversible:** Tracks SHA-256 checksums and newly created files per Fusion build hash in `%LOCALAPPDATA%\\Fusion360-Arabic\\backups\\<build>\\manifest.json`.
- **Customizable Terminology:** Context-scoped (`when_en`) user keyword overrides via `%LOCALAPPDATA%\\Fusion360-Arabic\\terminology_prefs.json` and the **Common Keywords** UI tab (38 frequent Fusion 360 terms with Technical Arabic and Workshop presets).

</details>

# تعريب برنامج Autodesk Fusion 360

حزمة تعريب شاملة لبرنامج **Autodesk Fusion 360** تغطي القوائم والأوامر، التصميم الصلب والسطحي والصفائح المعدنية، التصنيع (CAM)، الرسم الهندسي، الإلكترونيات، محرر المواد، الوحدات، والتفضيلات، مع تبويب خاص لتخصيص **المصطلحات الشائعة** حسب أسلوبك المفضّل.

## مقارنة الوضعين المتاحين داخل المثبّت

| الميزة | النسخة الآمنة / المحدودة (**Safe / Limited**) | النسخة الكاملة (**Complete — الافتراضية**) |
| :--- | :--- | :--- |
| تعريب قوائم التصميم والرسم والإلكترونيات والمواد | كامل | كامل |
| تعريب بيئة التصنيع (**Manufacture / CAM**) | تبقى **بالإنجليزية** (بدون تعديل DLL) | **كامل بالعربية** (عبر `NaNeuCAM10.dll`) |
| تعديل ملفات البرنامج (`.dll`) | لا يُعدِّل أي ملف تنفيذي | تعديل ديناميكي وحيد في `NaNeuCAM10.dll` |
| التوافق مع Smart App Control | متوافق 100% | قد يتطلب السماح للـ DLL المعدّل |
| النصوص السحابية و ViewCube والمساعد | تظهر **بالإنجليزية** | تظهر **بالإنجليزية** |

> **ملاحظة:** الفرق الوحيد بين الوضعين هو تعريب بيئة **التصنيع (Manufacture)**؛ أما **ViewCube** والنصوص السحابية فتظهر بالإنجليزية في كلتا النسختين.

## التثبيت السريع

1. فك ضغط ملف الأرشيف (`Fusion360-Arabic.zip`) في مجلد مستقل (لا تشغّل الملفات من داخل الضغط مباشرة).
2. أغلق برنامج **Autodesk Fusion 360** إذا كان مفتوحًا.
3. شغّل **`Install-Arabic.bat`**.
4. اختر الوضع المناسب من النافذة (**الكاملة Complete** افتراضيًا، أو **الآمنة / المحدودة Safe**) ثم اضغط **تثبيت / تحديث التعريب**.
5. افتح **Fusion 360** كالمعتاد.

## الإزالة والاستعادة

- شغّل **`Uninstall-Arabic.bat`** لاستعادة جميع الملفات الأصلية (بما في ذلك `NaNeuCAM10.dll` في النسخة الكاملة) وإعداد اللغة السابق.

## التحديثات المستقبلية للبرنامج

عند تحديث Fusion 360 تلقائيًا، يُنشئ البرنامج مجلدًا جديدًا للإصدار. أعد تشغيل **`Install-Arabic.bat`** فقط لتطبيق التعريب على الإصدار الجديد خلال ثوانٍ.

---

## إخلاء مسؤولية قانوني

هذه أداة تعريب مجتمعية **غير رسمية** ولا تتبع لشركة Autodesk Inc. ولا تعتمدها. لا تتضمّن الحزمة أي ملفات أو ثنائيات مملوكة لشركة Autodesk، وتُستخدم على مسؤوليتك الشخصية.

## خيارات متقدمة (سطر الأوامر)

يمكن تمرير الخيارات التالية إلى `Install-Arabic.bat` أو `data\\installer.ps1`:

- `-Mode pro|standard` : تحديد النسخة الكاملة (`pro` — افتراضي) أو الآمنة / المحدودة (`standard`).
- `-Silent` : تثبيت أو إزالة صامتة بدون نافذة.
- `-Rtl` : تفعيل عكس اتجاه النوافذ بالكامل (RTL) في Qt (تجريبي).
- `-UpdateIfChanged` : التحديث التلقائي فقط إذا تغيّر إصدار `Fusion360.exe` أو تعدّلت الملفات.
- `-Force` : فرض إعادة التثبيت عند وجود نسخة احتياطية تالفة أو ناقصة.
- `-Uninstall` : إزالة التعريب واستعادة الأصل.
"""


def _write_edition(package_name: str, default_mode: str, hashed_map: dict[str, str], ps1_text: str) -> Path:
    rel_dir = DIST_DIR / package_name
    zip_path = DIST_DIR / f"{package_name}.zip"
    if rel_dir.exists():
        shutil.rmtree(rel_dir, ignore_errors=True)
    data_out = rel_dir / "data"
    data_out.mkdir(parents=True, exist_ok=True)

    # Pure ASCII + CRLF + NO BOM .bat entrypoints
    (rel_dir / "Install-Arabic.bat").write_bytes(make_install_bat(default_mode).encode("ascii"))
    (rel_dir / "Uninstall-Arabic.bat").write_bytes(UNINSTALL_BAT.encode("ascii"))
    (rel_dir / "README.md").write_text(README_AR.strip() + "\n", encoding="utf-8")

    # data/ payloads (PowerShell script MUST have a single UTF-8 BOM for PS 5.1)
    (data_out / "installer.ps1").write_bytes(ps1_text.encode("utf-8-sig"))
    for fname in ["apply_pack.py", "qm_codec.py", "cad_glossary.py", "terminology.py", "home_tab_i18n.py", "splash_overlay.ps1"]:
        shutil.copy2(WORKSPACE / "src" / fname, data_out / fname)
    # Ensure splash_overlay.ps1 has UTF-8 BOM for PowerShell 5.1
    sp_dst = data_out / "splash_overlay.ps1"
    sp_dst.write_bytes(sp_dst.read_text(encoding="utf-8-sig").encode("utf-8-sig"))
    license_src = WORKSPACE / "LICENSE"
    if license_src.exists():
        shutil.copy2(license_src, data_out / "LICENSE.txt")
    export_catalog_json(data_out / "terminology_catalog.json")
    (data_out / "translations_ar.json").write_text(
        json.dumps(hashed_map, ensure_ascii=False), encoding="utf-8"
    )

    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in sorted(rel_dir.rglob("*")):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(rel_dir).as_posix())

    size_mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"Built {package_name} ZIP: {zip_path} ({size_mb:.2f} MB, {len(hashed_map)} hashed translations)")
    return zip_path


def build_release() -> list[Path]:
    hashed_map: dict[str, str] = {}
    if CACHE_PATH.exists():
        root = find_fusion_root()
        sources, seg_cache = build_cache(root)
        resolved: dict[str, str] = {}
        for src, hint in sources.items():
            ar = resolve_translation(src, hint, seg_cache)
            if ar and ar != src:
                resolved[src] = ar
        for src, ar in resolved.items():
            hk = hash_key(src)
            if hk in hashed_map and hashed_map[hk] != ar:
                raise RuntimeError(f"Hash collision on {hk} for {src!r}")
            hashed_map[hk] = ar
        HASHED_REPO_DICT.parent.mkdir(parents=True, exist_ok=True)
        HASHED_REPO_DICT.write_text(json.dumps(hashed_map, ensure_ascii=False), encoding="utf-8")
    elif HASHED_REPO_DICT.exists():
        hashed_map = json.loads(HASHED_REPO_DICT.read_text(encoding="utf-8"))
    else:
        raise FileNotFoundError(f"Neither {CACHE_PATH} nor {HASHED_REPO_DICT} exists.")

    ps1_text = (WORKSPACE / "src/installer.ps1").read_text(encoding="utf-8-sig")
    # Clean legacy two-edition artifacts if present
    for legacy in [
        DIST_DIR / "Fusion360-Arabic-Release",
        DIST_DIR / "Fusion360-Arabic-Standard",
        DIST_DIR / "Fusion360-Arabic-Pro",
        DIST_DIR / "Fusion360-Arabic-Standard.zip",
        DIST_DIR / "Fusion360-Arabic-Pro.zip",
    ]:
        if legacy.is_dir():
            shutil.rmtree(legacy, ignore_errors=True)
        elif legacy.is_file():
            legacy.unlink()

    zips = [
        _write_edition("Fusion360-Arabic", "pro", hashed_map, ps1_text),
    ]
    sums_lines = []
    for zp in zips:
        digest = hashlib.sha256(zp.read_bytes()).hexdigest()
        sums_lines.append(f"{digest}  {zp.name}")
    (DIST_DIR / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")
    print(f"Wrote checksums: {DIST_DIR / 'SHA256SUMS.txt'}")
    return zips


if __name__ == "__main__":
    build_release()
