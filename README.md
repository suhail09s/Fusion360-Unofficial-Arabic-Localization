# تعريب برنامج Autodesk Fusion 360 — حزمة مجتمعية غير رسمية
# Unofficial Arabic Localization for Autodesk Fusion 360

<p align="center">
  <img src="assets/fusion_splash_ar.jpg" alt="شاشة الإقلاع المعرّبة — أوتوديسك فيوجن 360" width="760" />
  <br/>
  <sub><b>شاشة الإقلاع المعرّبة (أوتوديسك فيوجن 360) / Localized Launch Splash Screen</b></sub>
</p>

> [!CAUTION]
> **إخلاء مسؤولية قانوني / Legal Disclaimer:**  
> هذه أداة تعريب مجتمعية **غير رسمية** ومجانية، **وليست تابعة لشركة Autodesk, Inc. أو معتمدة أو مدعومة منها**. لا يحتوي هذا المستودع على أي ملفات تنفيذية أو مكتبات أو نصوص إنجليزية مملوكة لشركة Autodesk (حيث يستخدم القاموس مفاتيح تجزئة SHA-256 تُطابق محليًا على جهاز المستخدم). استخدام هذه الأداة يتم **على مسؤوليتك الشخصية**.  
> *This is an **unofficial community tool**, **not affiliated with, endorsed by, or sponsored by Autodesk, Inc.** No Autodesk binaries, proprietary resources, or verbatim Autodesk English text strings are stored in this repository (translations are keyed by truncated SHA-256 hashes matched locally at runtime). Use at your own risk.*

---

## نظرة عامة ومعاينة / Overview & Preview

حزمة تعريب شاملة لواجهة **Autodesk Fusion 360** تغطي القوائم والأوامر (التصميم الصلب والسطحي والصفائح المعدنية والشبكات، التصنيع CAM360، الرسم الهندسي Drawing، الإلكترونيات EAGLE، محرر المواد، الوحدات، والتفضيلات) بنسبة تغطية تفوق **95%–99%** من عناصر الواجهة المكتبية، مع تبويب مخصص لاختيار **المصطلحات الشائعة** حسب أسلوبك (تقني فصيح أو مصطلحات الورش الدارجة).

<p align="center">
  <img src="assets/fusion_design_3d.png" alt="واجهة التصميم مع مجسم ثلاثي الأبعاد" width="900" />
  <br/>
  <sub><b>واجهة التصميم ثلاثية الأبعاد وشجرة المتصفح بالعربية / 3D Design Workspace &amp; Browser</b></sub>
</p>

<p align="center">
  <img src="assets/fusion_design_toolbar.png" alt="شريط أدوات التصميم بالعربية" width="900" />
  <br/>
  <sub><b>شريط أدوات التصميم الكامل / Full Arabic Design Ribbon</b></sub>
</p>

| قائمة التعديل (Modify) | أداة القياس (Measure) | المظهر والمواد (Appearance) |
| :---: | :---: | :---: |
| <img src="assets/fusion_modify_menu.png" alt="قائمة التعديل (Modify)" height="380" /><br/><sub><b>قائمة التعديل مع الاختصارات / Modify Menu &amp; Shortcuts</b></sub> | <img src="assets/fusion_measure_dialog.png" alt="نافذة القياس (Measure)" height="380" /><br/><sub><b>أداة القياس والنتائج الهندسية / Measure Tool &amp; Geometry Results</b></sub> | <img src="assets/fusion_appearance_dialog.png" alt="نافذة المظهر والمواد (Appearance)" height="380" /><br/><sub><b>نافذة المظهر والمواد / Appearance &amp; Materials Dialog</b></sub> |

| نافذة البثق (Extrude) | رسائل التنبيه والأخطاء (Errors &amp; Diagnostics) |
| :---: | :---: |
| <img src="assets/fusion_extrude_dialog.png" alt="نافذة البثق (Extrude)" width="340" /><br/><sub><b>نافذة أمر البثق (Extrude) / Extrude Dialog</b></sub> | <img src="assets/fusion_error_message.png" alt="رسائل التنبيه والأخطاء الهندسية" width="380" /><br/><sub><b>تعريب رسائل التنبيه والأخطاء التفصيلية / Localized Error &amp; Diagnostic Messages</b></sub> |

| التثبيت والإعدادات (Installer) | تخصيص المصطلحات (Terminology) |
| :---: | :---: |
| <img src="assets/installer_tab0.png" alt="التثبيت والإعدادات" width="420" /><br/><sub><b>المثبّت الرسومي (Standard و Pro وخيار شاشة الإقلاع) / Installer GUI</b></sub> | <img src="assets/installer_tab1.png" alt="المصطلحات الشائعة" width="420" /><br/><sub><b>تبويب تخصيص المصطلحات الشائعة / Custom CAD/CAM Terminology Tab</b></sub> |

> [!NOTE]
> **ملاحظة حول النصوص السحابية وأمان النظام / Note on Cloud-Fetched Text & Windows Security:**  
> هذه الأداة تهدف إلى **أمان النظام أولاً** وتجنّب أي تعديل حساس على بيانات النظام، لذلك تبقى النصوص السحابية المحدودة و**ViewCube** بالإنجليزية في كلتا النسختين (**الكاملة Complete** و**الآمنة / المحدودة Safe**)، بينما تبقى القوائم الجانبية في الصفحة الرئيسية (`فتح...`، `جديد...`، `بلدي فيوجن`، `مشاريعنا`، `عينات`، `آخر فتح`) مُعرَّبة بالكامل مع تعريب الحزمة المحلية لصفحة البداية (`102` نص لوضع عدم الاتصال).  
> *Some UI surfaces in Fusion 360 are fetched dynamically over HTTPS from Autodesk's servers when online (such as the inner **Home Tab** WebView, Autodesk Assistant, and cloud notifications). Forcing full translation on that online WebView would require HTTPS interception (local root CA/proxy) or injecting unsigned native DLLs, which conflicts with **Windows security and Smart App Control**. This tool's priority is staying **as safe as possible and avoiding system data modifications**, so those minimal cloud strings and **ViewCube** remain cleanly in English in both **Complete** and **Safe / Limited** modes, while native Home controls (`Open...`, `New...`, `My Fusion`, `Our Projects`, `Samples`, `Last Opened`) and the local offline Home Tab bundle (`102` keys) are localized cleanly.*

---

## مقارنة الوضعين داخل المثبّت / Safe (Limited) vs. Complete Mode

> **الفرق الوحيد بين الوضعين هو تعريب بيئة التصنيع (Manufacture / CAM فقط)** — كلا الوضعين متضمنان داخل ملف تحميل واحد (`Fusion360-Arabic.zip`)، وكلاهما يُبقي **ViewCube** والنصوص السحابية بالإنجليزية.

| الميزة / Feature | النسخة الآمنة / المحدودة (**Safe / Limited**) | النسخة الكاملة (**Complete — الافتراضية**) |
| :--- | :--- | :--- |
| تعريب قوائم التصميم والرسم والإلكترونيات والمواد | كامل (`en-US`) | كامل (`en-US`) |
| تعريب بيئة التصنيع (**Manufacture / CAM360**) | تبقى **بالإنجليزية** (بدون تعديل DLL) | **كامل بالعربية** (عبر `NaNeuCAM10.dll`) |
| تعريب صفحة البداية المحلية (**Home Tab — 102 نص لوضع عدم الاتصال**) | **مفعّل افتراضيًا** (مع خيار الإيقاف) | **مفعّل افتراضيًا** (مع خيار الإيقاف) |
| تعديل ملفات البرنامج (`.dll`) | لا يُعدِّل أي ملف تنفيذي أو مكتبة | تعديل ديناميكي محلي وحيد في `NaNeuCAM10.dll` |
| التوافق مع Smart App Control | متوافق 100% | قد يتطلب السماح للـ DLL المعدّل محليًا |
| النصوص السحابية و ViewCube والمساعد | تظهر **بالإنجليزية** | تظهر **بالإنجليزية** |

---

## المميزات / Features

- **كشف تلقائي لمسار التثبيت / Dynamic Path Detection:** يتعرف تلقائيًا على أحدث إصدار من Fusion 360 داخل `%LOCALAPPDATA%\Autodesk\webdeploy\production\` مع خيار التحديد اليدوي.
- **نسخ احتياطي واستعادة بضغطة زر / Automatic Backup & One-Click Restore:** يحفظ نسخة أصلية مع التحقق عبر SHA-256 في `%LOCALAPPDATA%\Fusion360-Arabic\backups\<build>\manifest.json` وتستعيد الإعدادات والأصل بالكامل عبر `Uninstall-Arabic.bat` أو `--restore`.
- **تخصيص المصطلحات الشائعة ومشاركتها / Custom Terminology Tab & Export/Import:** 38 مصطلحًا هندسيًا شائعًا (مثل *Sketch*, *Extrude*, *Fillet*, *Toolpath*, *Thread*, *PCB*) مع بحث فوري وأنماط جاهزة وإمكانية **تصدير/استيراد** ملف المصطلحات JSON لمشاركته بين الفرق والورش.
- **حماية النصوص المختلطة (BiDi) وفحص التثبيت / BiDi Protection & Pre-flight Checks:** عزل اختصارات لوحة المفاتيح (`Ctrl+S`) وامتدادات الملفات (`.f3d`, `.step`) بعلامة LRM لمنع انقلابها، مع فحص مساحة القرص وصلاحيات الكتابة وإغلاق Fusion تلقائيًا قبل التعديل.
- **إعادة التطبيق التلقائي بعد التحديثات / Optional Auto-Reapply Task:** خيار في المثبّت لإنشاء مهمة مجدولة عند تسجيل الدخول تتحقق من تحديثات Fusion وتعيد تطبيق التعريب تلقائيًا (`--update-if-changed`).
- **شعار عربي اختياري على شاشة الإقلاع / Optional Local Splash Overlay:** يرسم عبارة **«أوتوديسك فيوجن 360»** محليًا على شاشة الإقلاع (`forgesplash.png`) وقت التثبيت بدون تخزين أي صور مملوكة لـ Autodesk في المستودع، مع استعادة الأصل عند الإزالة.
- **آمنة للتحديثات وشفافة بالكامل / Update-Resilient & Source-First:** شيفرة مصدرية مقروءة 100% (`.py` و `.ps1` و `.bat`) بدون أي ملفات `.exe` مجمّعة، مع ملف بصمات التحقق `SHA256SUMS.txt` واختبارات GitHub Actions.

---

## التثبيت / Installation

### رابط التحميل المباشر (أحدث إصدار) / Direct Download Link
- **[تحميل حزمة التعريب الشاملة — `Fusion360-Arabic.zip`](https://github.com/suhail09s/Fusion360-Unofficial-Arabic-Localization/releases/latest/download/Fusion360-Arabic.zip)** *(تتضمّن النسخة الكاملة افتراضيًا والنسخة الآمنة/المحدودة)*
- **[بصمات التحقق `SHA256SUMS.txt`](https://github.com/suhail09s/Fusion360-Unofficial-Arabic-Localization/releases/latest/download/SHA256SUMS.txt)**
- [صفحة جميع الإصدارات / Latest Releases](https://github.com/suhail09s/Fusion360-Unofficial-Arabic-Localization/releases/latest)

### للمستخدمين (عبر Releases) — العربية
1. حمّل وفك ضغط **`Fusion360-Arabic.zip`** من صفحة **Releases** في مجلد مستقل (لا تشغّل الملفات من داخل الضغط مباشرة).
2. تأكد من **إغلاق Autodesk Fusion 360 بالكامل** قبل التثبيت.
3. شغّل **`Install-Arabic.bat`** واختر **النسخة الكاملة (Complete — الافتراضية)** أو **النسخة الآمنة / المحدودة (Safe / Limited)**.
4. (اختياري) انتقل إلى تبويب **المصطلحات الشائعة** لاختيار المسمّيات المفضّلة لديك أو اختيار **نمط الورش الدارج**.
5. اضغط **تثبيت / تحديث التعريب** ثم افتح Fusion 360.

### For End Users (Releases) — English
1. Download and extract **`Fusion360-Arabic.zip`** from **Releases** into its own folder.
2. **Close Autodesk Fusion 360 completely** before patching.
3. Run **`Install-Arabic.bat`**, choose **Complete** (default) or **Safe / Limited**, customize CAD/CAM terms in the second tab if desired, and click **Install / Update**.
4. Launch Fusion 360 normally.

---

## الإزالة والتحديثات / Restore & Future Updates

- **الإزالة / Restore:** شغّل **`Uninstall-Arabic.bat`** (أو من سطر الأوامر: `python src/apply_pack.py --restore`) لاستعادة جميع الملفات الأصلية (بما في ذلك `NaNeuCAM10.dll` في النسخة الكاملة) وإعداد اللغة السابق.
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
