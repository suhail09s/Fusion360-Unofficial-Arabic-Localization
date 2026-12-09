# تعريب برنامج Autodesk Fusion 360 — حزمة مجتمعية غير رسمية
# Unofficial Arabic Localization for Autodesk Fusion 360

> [!CAUTION]
> **إخلاء مسؤولية قانوني / Legal Disclaimer:**  
> هذه أداة تعريب مجتمعية **غير رسمية** ومجانية، **وليست تابعة لشركة Autodesk, Inc. أو معتمدة أو مدعومة منها**. لا يحتوي هذا المستودع على أي ملفات تنفيذية أو مكتبات أو نصوص إنجليزية مملوكة لشركة Autodesk (حيث يستخدم القاموس مفاتيح تجزئة SHA-256 تُطابق محليًا على جهاز المستخدم). استخدام هذه الأداة يتم **على مسؤوليتك الشخصية**.  
> *This is an **unofficial community tool**, **not affiliated with, endorsed by, or sponsored by Autodesk, Inc.** No Autodesk binaries, proprietary resources, or verbatim Autodesk English text strings are stored in this repository (translations are keyed by truncated SHA-256 hashes matched locally at runtime). Use at your own risk.*

---

## نظرة عامة ومعاينة / Overview & Preview

حزمة تعريب شاملة لواجهة **Autodesk Fusion 360** تغطي القوائم والأوامر (التصميم الصلب والسطحي والصفائح المعدنية والشبكات، التصنيع CAM360، الرسم الهندسي Drawing، الإلكترونيات EAGLE، محرر المواد، الوحدات، والتفضيلات) بنسبة تغطية تفوق **95%–99%** من عناصر الواجهة المكتبية، مع تبويب مخصص لاختيار **المصطلحات الشائعة** حسب أسلوبك (تقني فصيح أو مصطلحات الورش الدارجة).

![واجهة التصميم مع مجسم ثلاثي الأبعاد](assets/fusion_design_3d.png)
![نافذة البثق (Extrude)](assets/fusion_extrude_dialog.png)
![نافذة المظهر والمواد (Appearance)](assets/fusion_appearance_dialog.png)
![التثبيت والإعدادات](assets/installer_tab0.png)
![المصطلحات الشائعة](assets/installer_tab1.png)

> [!NOTE]
> **ملاحظة حول النصوص السحابية / Note on Cloud-Fetched Text:**  
> بعض النصوص المحدودة داخل Fusion 360 لا تُخزَّن محليًا على جهازك بل تُجلب مباشرةً عبر الإنترنت من خوادم Autodesk (مثل محتوى تبويب Home، والمساعد Autodesk Assistant، وبعض إشعارات/لوحات البيانات السحابية)، ولذلك لا يمكن تعريبها محليًا. تبقى هذه النصوص محدودة جدًا (تظهر بالإنجليزية في نسخة **Pro** أو بالتركية في نسخة **Standard**) ولا تؤثر إطلاقًا على تجربة التصميم أو التصنيع أو الاستخدام اليومي.  
> *A small number of strings in Fusion 360 are not stored locally and are fetched directly from Autodesk's servers over the internet (such as Home feed panels, Autodesk Assistant, announcement banners, and cloud Data Panel hubs), so they cannot be localized locally. This remaining portion is minimal (falling back to English in **Pro** or Turkish in **Standard**) and does not affect the core CAD/CAM experience.*

---

## مقارنة النسختين المتوفرتين / Standard vs. Pro Edition

| الميزة / Feature | النسخة القياسية (**Standard**) | النسخة المعدّلة (**Pro — موصى بها**) |
| :--- | :--- | :--- |
| تعريب القوائم وأوامر التصميم والتصنيع | كامل | كامل |
| تعديل ملفات البرنامج (`.dll`) | لا يُعدِّل أي ملف تنفيذي أو مكتبة | تعديل ديناميكي محلي وحيد في `NaNeuCAM10.dll` |
| التوافق مع Smart App Control | متوافق 100% | قد يتطلب السماح للـ DLL المعدّل محليًا |
| النصوص السحابية و ViewCube والمساعد | تظهر باللغة التركية | تظهر **بالإنجليزية** بدل التركية |

---

## المميزات / Features

- **كشف تلقائي لمسار التثبيت / Dynamic Path Detection:** يتعرف تلقائيًا على أحدث إصدار من Fusion 360 داخل `%LOCALAPPDATA%\Autodesk\webdeploy\production\` مع خيار التحديد اليدوي.
- **نسخ احتياطي واستعادة بضغطة زر / Automatic Backup & One-Click Restore:** يحفظ نسخة أصلية مع التحقق عبر SHA-256 في `%LOCALAPPDATA%\Fusion360-Arabic\backups\<build>\manifest.json` وتستعيد الإعدادات والأصل بالكامل عبر `Uninstall-Arabic.bat` أو `--restore`.
- **تخصيص المصطلحات الشائعة / Custom Terminology Tab:** 38 مصطلحًا هندسيًا شائعًا (مثل *Sketch*, *Extrude*, *Fillet*, *Toolpath*, *Thread*, *PCB*) مع استبدال مقيد بالسياق (`when_en`) يحمي المتغيرات وعلامات التنسيق.
- **آمنة للتحديثات وشفافة بالكامل / Update-Resilient & Source-First:** شيفرة مصدرية مقروءة 100% (`.py` و `.ps1` و `.bat`) بدون أي ملفات `.exe` مجمّعة لتجنب إنذارات الحماية الكاذبة.

---

## التثبيت / Installation

### روابط التحميل المباشر (الإصدار `v1.0.0`) / Direct Download Links
- **[تحميل النسخة المعدّلة Pro (موصى بها) — `Fusion360-Arabic-Pro.zip`](https://github.com/suhail09s/Fusion360-Unofficial-Arabic-Localization/releases/download/v1.0.0/Fusion360-Arabic-Pro.zip)**
- **[تحميل النسخة القياسية Standard — `Fusion360-Arabic-Standard.zip`](https://github.com/suhail09s/Fusion360-Unofficial-Arabic-Localization/releases/download/v1.0.0/Fusion360-Arabic-Standard.zip)**
- [صفحة جميع الإصدارات / Latest Releases](https://github.com/suhail09s/Fusion360-Unofficial-Arabic-Localization/releases/latest)

### للمستخدمين (عبر Releases) — العربية
1. حمّل وفك ضغط **`Fusion360-Arabic-Pro.zip`** (أو **`Fusion360-Arabic-Standard.zip`**) من صفحة **Releases** في مجلد مستقل (لا تشغّل الملفات من داخل الضغط مباشرة).
2. تأكد من **إغلاق Autodesk Fusion 360 بالكامل** قبل التثبيت.
3. شغّل **`Install-Arabic.bat`**.
4. (اختياري) انتقل إلى تبويب **المصطلحات الشائعة** لاختيار المسمّيات المفضّلة لديك أو اختيار **نمط الورش الدارج**.
5. اضغط **تثبيت / تحديث التعريب** ثم افتح Fusion 360.

### For End Users (Releases) — English
1. Download and extract **`Fusion360-Arabic-Pro.zip`** (or **`Fusion360-Arabic-Standard.zip`**) from **Releases** into its own folder.
2. **Close Autodesk Fusion 360 completely** before patching.
3. Run **`Install-Arabic.bat`**, customize common CAD/CAM terms in the second tab if desired, and click **Install / Update**.
4. Launch Fusion 360 normally.

---

## الإزالة والتحديثات / Restore & Future Updates

- **الإزالة / Restore:** شغّل **`Uninstall-Arabic.bat`** (أو من سطر الأوامر: `python src/apply_pack.py --restore`) لاستعادة جميع الملفات الأصلية (بما في ذلك `NaNeuCAM10.dll` في نسخة Pro) وإعداد اللغة السابق.
- **تحديثات Fusion 360 / Updates:** عند صدور تحديث جديد من Autodesk، يُنشئ البرنامج مجلد إصدار جديدًا؛ أعد تشغيل **`Install-Arabic.bat`** فقط لإعادة تطبيق التعريب خلال ثوانٍ.

---

## التطوير والبناء من المصدر / Build & Verify from Source

```powershell
# التثبيت المباشر من المستودع / Apply directly from repo
python src/apply_pack.py install --mode pro
python src/apply_pack.py --restore

# بناء أرشيفي الإصدار (Standard و Pro) داخل dist\
python src/package_release.py

# تشغيل جميع اختبارات التحقق الآلية على الحزمتين والواجهة
python src/verify_pack.py
```

### هيكل المشروع / Repository Structure

```text
Fusion360-Unofficial-Arabic-Localization/
├── assets/               # UI screenshots (excluded from end-user Release ZIPs)
├── src/                  # Patcher, WinForms installer, glossary, terminology, packager & verifier
├── translations/         # Hash-keyed (SHA-256[:16]) Arabic dictionary (no Autodesk English copy)
├── .gitignore            # Excludes backups, builds, caches, and any Autodesk binaries/resources
├── LICENSE               # MIT License
└── README.md             # Bilingual documentation (AR / EN)
```
