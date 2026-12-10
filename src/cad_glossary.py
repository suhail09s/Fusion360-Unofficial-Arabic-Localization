"""Curated Arabic CAD/CAM glossary, HTML/placeholder masking, and validation."""

import re

# Curated exact translations (case-sensitive first, then case-insensitive fallback)
EXACT_GLOSSARY: dict[str, str] = {
    # Workspace & Ribbon Tabs
    "Design": "التصميم",
    "Generative Design": "التصميم التوليدي",
    "Render": "المعالجة المرئية",
    "RENDER": "المعالجة المرئية",
    "Rendering": "المعالجة المرئية",
    "Animation": "التحريك",
    "Simulation": "المحاكاة",
    "Manufacture": "التصنيع",
    "MANUFACTURE": "التصنيع",
    "Manufacturing": "التصنيع",
    "Drawing": "الرسم الهندسي",
    "Electronics": "الإلكترونيات",
    "SOLID": "صلب",
    "Solid": "صلب",
    "SURFACE": "سطح",
    "Surface": "سطح",
    "SHEET METAL": "صفائح معدنية",
    "Sheet Metal": "صفائح معدنية",
    "PLASTIC": "بلاستيك",
    "Plastic": "بلاستيك",
    "MESH": "شبكة مثلثية",
    "Mesh": "شبكة مثلثية",
    "UTILITIES": "الأدوات المساعدة",
    "Utilities": "الأدوات المساعدة",
    "SKETCH": "رسم ثنائي الأبعاد",
    "Sketch": "رسم ثنائي الأبعاد",
    "FORM": "تشكيل حر",
    "Form": "تشكيل حر",
    "MANAGE": "إدارة",
    "Manage": "إدارة",
    "AUTOMATE": "أتمتة",
    "Automate": "أتمتة",
    "AUTOMATION": "الأتمتة",
    "Automation": "الأتمتة",
    "PREPARE": "تجهيز",
    "Prepare": "تجهيز",
    "CONVERT": "تحويل",
    "EXPLORE": "استكشاف",
    "DEFINE": "تعريف",
    "IDEALIZE": "تبسيط مثالي",
    "SHELLS": "القشرات",
    "FABRICATE": "تصنيع",
    "FUNCTION": "الوظيفة",
    "ANIMATE": "تحريك",
    "MACHINE": "تشغيل آلي",
    "COMPARE": "مقارنة",
    "DEFORMATION": "التشوه",
    "RESULTS": "النتائج",
    "TOOLS": "الأدوات",
    "INFO": "معلومات",
    "HUBS": "المراكز",
    "EDIT MODEL SOLID": "تعديل المجسم الصلب",
    "EDIT MODEL SURFACE": "تعديل السطح",
    "SIMPLIFY SOLID": "تبسيط المجسم الصلب",
    "SIMPLIFY SURFACE": "تبسيط السطح",
    "STATIC STRESS": "الإجهاد الساكن",
    "FLAT PATTERN SOLID": "النمط المسطح (صلب)",
    "FLAT PATTERN SURFACE": "النمط المسطح (سطح)",
    "CREATE DRAWING": "إنشاء رسم هندسي",
    "NAVIGATE & VIEW": "التنقل والعرض",
    "BASE FEATURE SURFACE": "ميزة القاعدة السطحية",
    # Drawing & Electronics Toolbar Tabs / Panels
    "DIMENSION": "الأبعاد",
    "HATCH": "التهشير",
    "MOVE": "تحريك",
    "NOTE": "ملاحظة",
    "TABLE": "جدول",
    "HOLE TABLE": "جدول الثقوب",
    "TITLE BLOCK": "جدول العنوان",
    "NEW TITLE BLOCK": "جدول عنوان جديد",
    "SKETCH SYMBOL": "رمز رسم",
    "DRILLS": "الثقوب",
    "BORDER": "الإطار",
    "ATTRIBUTE": "السمة",
    "CONFIGURATION TABLE": "جدول التهيئة",
    "COMMON": "عام",
    "ANNOTATE": "ترقيم وتعليق",
    "SHORTCUTS": "الاختصارات",
    "ATTRIBUTES": "السمات",
    "DOCUMENT": "المستند",
    "DRAW": "رسم",
    "LAYERS": "الطبقات",
    "LIBRARIES": "المكتبات",
    "LIBRARY": "المكتبة",
    "OUTPUTS": "المخرجات",
    "PLACE": "وضع المكونات",
    "RENUMBER": "إعادة الترقيم",
    "REWORK": "إعادة التوجيه",
    "ROUTE": "التوصيل",
    "RULES": "القواعد",
    "UNROUTE": "إلغاء التوصيل",
    "PROBLEMS": "المشكلات",
    "CONNECT": "ربط",
    "SWITCH": "تبديل",
    "VALIDATE": "التحقق",
    "COMPONENT": "مكوّن",
    "FOOTPRINT": "البصمة (Footprint)",
    "PACKAGE": "الحزمة",
    "SYMBOL": "الرمز",
    "FABRICATION": "التصنيع المعدني",
    "Fabrication": "التصنيع المعدني",
    "FABRICATION": "التصنيع المعدني",
    "Actions": "إجراءات",
    "ACTIONS": "إجراءات",
    "Configure": "تكوين",
    "CREATE": "إنشاء",
    "Create": "إنشاء",
    "MODIFY": "تعديل",
    "Modify": "تعديل",
    "ASSEMBLE": "تجميع",
    "Assemble": "تجميع",
    "CONSTRUCT": "إنشاء هندسي",
    "Construct": "إنشاء هندسي",
    "INSPECT": "فحص",
    "Inspect": "فحص",
    "INSERT": "إدراج",
    "Insert": "إدراج",
    "SELECT": "تحديد",
    "Select": "تحديد",
    "CONSTRAINTS": "القيود",
    "Constraints": "القيود",
    "PCB": "لوحة دوائر مطبوعة",
    "3D PCB": "لوحة دوائر ثلاثية الأبعاد",
    "ASSEMBLY": "التجميع",
    "Assembly": "تجميع",
    "POSITION": "الموضع",
    "Position": "الموضع",
    # File / Common UI
    "File": "ملف",
    "New Design": "تصميم جديد",
    "New Electronics Design": "تصميم إلكترونيات جديد",
    "New Drawing": "رسم هندسي جديد",
    "Open": "فتح",
    "Save": "حفظ",
    "Save As": "حفظ باسم",
    "Save as": "حفظ باسم",
    "Export": "تصدير",
    "Export...": "تصدير...",
    "Import": "استيراد",
    "Import...": "استيراد...",
    "Share": "مشاركة",
    "Print": "طباعة",
    "3D Print": "طباعة ثلاثية الأبعاد",
    "Close": "إغلاق",
    "Cancel": "إلغاء",
    "OK": "موافق",
    "Apply": "تطبيق",
    "Reset": "إعادة تعيين",
    "Done": "تم",
    "Next": "التالي",
    "Previous": "السابق",
    "Back": "رجوع",
    "Continue": "متابعة",
    "Finish": "إنهاء",
    "Undo": "تراجع",
    "Redo": "إعادة",
    "Cut": "قص",
    "Copy": "نسخ",
    "Paste": "لصق",
    "Delete": "حذف",
    "Remove": "إزالة",
    "Rename": "إعادة تسمية",
    "Duplicate": "تكرار",
    "Edit": "تحرير",
    "View": "عرض",
    "Help": "مساعدة",
    "Search": "بحث",
    "Filter": "تصفية",
    "Settings": "الإعدادات",
    "Preferences": "التفضيلات",
    "Preferences...": "التفضيلات...",
    "Browser": "المتصفح",
    "Timeline": "الخط الزمني",
    "Comments": "التعليقات",
    "Text Commands": "الأوامر النصية",
    "Data Panel": "لوحة البيانات",
    "Show Data Panel": "إظهار لوحة البيانات",
    "Hide Data Panel": "إخفاء لوحة البيانات",
    "Home": "الرئيسية",
    "History": "السجل",
    "Properties": "الخصائص",
    "Details": "التفاصيل",
    "Options": "خيارات",
    "Advanced": "متقدم",
    "General": "عام",
    "Default": "افتراضي",
    "Defaults": "الافتراضات",
    "None": "لا شيء",
    "Auto": "تلقائي",
    "Automatic": "تلقائي",
    "Custom": "مخصص",
    "All": "الكل",
    "Yes": "نعم",
    "No": "لا",
    "Enabled": "مفعّل",
    "Disabled": "معطّل",
    "Show": "إظهار",
    "Hide": "إخفاء",
    "Add": "إضافة",
    "Clear": "مسح",
    "Update": "تحديث",
    "Refresh": "تحديث",
    "Download": "تنزيل",
    "Upload": "رفع",
    "Preview": "معاينة",
    "Loading...": "جارٍ التحميل...",
    "Sign In": "تسجيل الدخول",
    "Sign Out": "تسجيل الخروج",
    "User language": "لغة الواجهة",
    "The language used to present the UI.": "اللغة المستخدمة لعرض واجهة المستخدم.",
    "Turkish": "العربية (Arabic)",
    "English": "الإنجليزية (English)",
    "Match Device Theme": "مطابقة سمة النظام",
    "Graphics driver": "تعريف الرسومات",
    "Restore Defaults": "استعادة الافتراضيات",
    "Restore defaults": "استعادة الافتراضيات",
    "Y up": "محور Y للأعلى",
    "Z up": "محور Z للأعلى",
    "Mouse setup (pan, zoom, orbit)": "إعداد الماوس (تحريك، تكبير، تدوير)",
    "New document tab (+) creates default design": "علامة تبويب مستند جديد (+) تنشئ التصميم الافتراضي",
    # Solid / Modeling Commands
    "Create Sketch": "إنشاء رسم ثنائي الأبعاد",
    "Finish Sketch": "إنهاء الرسم ثنائي الأبعاد",
    "Edit Sketch": "تحرير الرسم ثنائي الأبعاد",
    "Extrude": "بثق",
    "Revolve": "تدوير مجسم",
    "Sweep": "سحب على مسار",
    "Loft": "توصيل مقطعي",
    "Rib": "عصب تقوية",
    "Web": "شبكة دعامات",
    "Emboss": "نقش بارز",
    "Hole": "ثقب",
    "Thread": "لولب (سن)",
    "Box": "مكعب",
    "Cylinder": "أسطوانة",
    "Sphere": "كرة",
    "Torus": "حلقة دائرية",
    "Coil": "ملف حلزوني",
    "Pipe": "أنبوب",
    "Pattern": "تكرار",
    "Rectangular Pattern": "تكرار مستطيل",
    "Circular Pattern": "تكرار دائري",
    "Pattern on Path": "تكرار على مسار",
    "Mirror": "انعكاس",
    "Thicken": "تسميك",
    "Boundary Fill": "ملء الحدود",
    "Create Form": "إنشاء تشكيل حر",
    "Create Mesh": "إنشاء شبكة مثلثية",
    "Press Pull": "سحب ودفع",
    "Fillet": "تدوير الحواف",
    "Rule Fillet": "تدوير حواف بالقاعدة",
    "Rolling Ball": "كرة متدحرجة",
    "Tangent Chain": "سلسلة مماسية",
    "Chamfer": "شطف",
    "Shell": "تفريغ جداري",
    "Draft": "ميل السحب",
    "Scale": "تحجيم",
    "Combine": "دمج",
    "Offset Face": "إزاحة الوجه",
    "Replace Face": "استبدال الوجه",
    "Split Face": "تقسيم الوجه",
    "Split Body": "تقسيم الجسم",
    "Silhouette Split": "تقسيم بالظل",
    "Move/Copy": "نقل / نسخ",
    "Align": "محاذاة",
    "Delete Face": "حذف الوجه",
    "Change Parameters": "تغيير المعاملات",
    "Parameters": "المعاملات",
    "Appearance": "المظهر",
    "Fusion Appearances": "مظاهر Fusion",
    "My Appearances": "مظاهري",
    "Copy to My Appearances": "نسخ إلى مظاهري",
    "Document Appearances": "مظاهر المستند",
    "Appearance Library": "مكتبة المظاهر",
    "Physical Material": "المادة الفيزيائية",
    "Document Materials": "مواد المستند",
    "Library Materials": "مواد المكتبة",
    "Material Library": "مكتبة المواد",
    "Material Libraries": "مكتبات المواد",
    "Manage Materials": "إدارة المواد",
    "Bodies/Components": "الأجسام / المكوّنات",
    "Faces": "الوجوه",
    "Compute All": "إعادة حساب الكل",
    # Sketch & Constraints
    "Line": "خط",
    "2-Point Rectangle": "مستطيل بنقطتين",
    "3-Point Rectangle": "مستطيل بثلاث نقاط",
    "Center Rectangle": "مستطيل من المركز",
    "Center Diameter Circle": "دائرة بالمركز والقطر",
    "2-Point Circle": "دائرة بنقطتين",
    "3-Point Circle": "دائرة بثلاث نقاط",
    "3-Point Arc": "قوس بثلاث نقاط",
    "Center Point Arc": "قوس بالمركز ونقطتين",
    "Tangent Arc": "قوس مماس",
    "Polygon": "مضلع",
    "Ellipse": "قطع ناقص",
    "Slot": "شق",
    "Spline": "منحنى مرن",
    "Fit Point Spline": "منحنى بنقاط التثبيت",
    "Control Point Spline": "منحنى بنقاط التحكم",
    "Conic Curve": "منحنى مخروطي",
    "Point": "نقطة",
    "Text": "نص",
    "Sketch Dimension": "أبعاد الرسم",
    "Trim": "قص (تشذيب)",
    "Extend": "تمديد",
    "Break": "كسر",
    "Offset": "إزاحة",
    "Project": "إسقاط",
    "Include 3D Geometry": "تضمين هندسة ثلاثية الأبعاد",
    "Intersect": "تقاطع",
    "Horizontal/Vertical": "أفقي / عمودي",
    "Coincident": "تطابق",
    "Tangent": "مماس",
    "Equal": "تساوي",
    "Parallel": "توازي",
    "Perpendicular": "تعامد",
    "Fix/UnFix": "تثبيت / إلغاء التثبيت",
    "Midpoint": "نقطة المنتصف",
    "Concentric": "متحد المركز",
    "Collinear": "على استقامة واحدة",
    "Symmetry": "تناظر",
    "Curvature": "انحناء",
    # Construction & Assembly & Inspect
    "Offset Plane": "مستوى مزاح",
    "Plane at Angle": "مستوى بزاوية",
    "Tangent Plane": "مستوى مماس",
    "Midplane": "مستوى أوسط",
    "Plane Through Two Edges": "مستوى عبر حافتين",
    "Plane Through Three Points": "مستوى عبر ثلاث نقاط",
    "Plane Tangent to Face at Point": "مستوى مماس للوجه عند نقطة",
    "Plane Along Path": "مستوى على طول مسار",
    "Axis Through Cylinder/Cone/Torus": "محور عبر أسطوانة / مخروط / حلقة",
    "Axis Perpendicular at Point": "محور عمودي عند نقطة",
    "Axis Through Two Planes": "محور تقاطع مستويين",
    "Axis Through Two Points": "محور عبر نقطتين",
    "Axis Through Edge": "محور عبر حافة",
    "Axis Perpendicular to Face at Point": "محور عمودي على الوجه عند نقطة",
    "Point at Vertex": "نقطة عند الرأس",
    "Point Through Two Edges": "نقطة تقاطع حافتين",
    "Point Through Three Planes": "نقطة تقاطع ثلاث مستويات",
    "Point at Center of Circle/Sphere/Torus": "نقطة في مركز الدائرة / الكرة / الحلقة",
    "Point at Edge and Plane": "نقطة تقاطع حافة ومستوى",
    "Joint": "مفصل",
    "As-built Joint": "مفصل في الموضع الحالي",
    "Joint Origin": "نقطة أصل المفصل",
    "Rigid Group": "مجموعة صلبة",
    "Drive Joints": "تحريك المفاصل",
    "Motion Link": "ربط الحركة",
    "Enable Contact Sets": "تفعيل مجموعات التلامس",
    "Capture Position": "التقاط الموضع",
    "Revert Position": "إرجاع الموضع",
    "New Component": "مكوّن جديد",
    "Create Component": "إنشاء مكوّن",
    "Measure": "قياس",
    "Interference": "تداخل",
    "Section Analysis": "تحليل مقطعي",
    "Curvature Comb Analysis": "تحليل مشط الانحناء",
    "Zebra Analysis": "تحليل الحمار الوحشي",
    "Draft Analysis": "تحليل ميل السحب",
    "Center of Mass": "مركز الكتلة",
    "Component Color Cycling Toggle": "تبديل تلوين المكونات",
    "Component Color Cycling On": "تفعيل تلوين المكوّنات",
    "Component Color Cycling Off": "إيقاف تلوين المكوّنات",
    "Cycle Component Color": "تبديل ألوان المكوّنات",
    "Display Component Colors": "عرض ألوان المكوّنات",
    "Display Mesh Face Groups": "عرض مجموعات وجوه الشبكة",
    "Plane Cut": "قطع بمستوى",
    "Reverse Normal": "عكس الاتجاه العمودي",
    "Smooth": "تنعيم",
    "Separate": "فصل",
    "Scale Mesh": "تحجيم الشبكة",
    "Convert Mesh": "تحويل الشبكة",
    "Simplify": "تبسيط",
    "Activate Simulation Model": "تفعيل نموذج المحاكاة",
    "Activate Design Model": "تفعيل نموذج التصميم",
    "Activate Model": "تفعيل النموذج",
    "No Active asset session!": "لا توجد جلسة أصل نشطة!",
    "Reset Section": "إعادة تعيين المقطع",
    "Remove Machine": "إزالة الآلة",
    "Remove Button": "إزالة الزر",
    "Toggle Curvature": "تبديل إظهار الانحناء",
    "Open File": "فتح ملف",
    "Open Help": "فتح المساعدة",
    "Open CAM Job": "فتح مهمة CAM",
    "Open Now": "فتح الآن",
    "Open PDF": "فتح PDF",
    "Close All": "إغلاق الكل",
    "Close File": "إغلاق الملف",
    "Close Guide": "إغلاق الدليل",
    "Show Fill": "إظهار التعبئة",
    "Show Chart": "إظهار المخطط",
    "Show Guide": "إظهار الدليل",
    "Show Sheet": "إظهار اللوحة",
    "Show Border": "إظهار الإطار",
    "Show Planes": "إظهار المستويات",
    "Show Points": "إظهار النقاط",
    "Show Sheets": "إظهار اللوحات",
    "Show Holder": "إظهار الحامل",
    "No Fill": "بدون تعبئة",
    "No Tool": "بدون أداة",
    "No Holder": "بدون حامل",
    "No Frame": "بدون إطار",
    "No Proxy": "بدون وكيل",
    "No Edge": "لا توجد حافة",
    "No Limits": "بلا حدود",
    "No Issues": "لا توجد مشكلات",
    "No Dragging": "بدون سحب",
    "No Envelope": "بدون غلاف",
    "No Alignment": "بدون محاذاة",
    "No Thanks": "لا، شكرًا",
    "Decal": "ملصق",
    "Insert Mesh": "إدراج شبكة مثلثية",
    "Insert SVG": "إدراج SVG",
    "Insert DXF": "إدراج DXF",
    "Insert McMaster-Carr Component": "إدراج مكوّن McMaster-Carr",
    "Insert Derive": "إدراج اشتقاق",
    # Browser & Entities
    "Origin": "نقطة الأصل",
    "Bodies": "الأجسام",
    "Body": "جسم",
    "Sketches": "الرسومات",
    "Construction": "الهندسة الإنشائية",
    "Joints": "المفاصل",
    "Document Settings": "إعدادات المستند",
    "Units": "الوحدات",
    "Named Views": "المشاهد المسماة",
    "Analysis": "التحليل",
    "Canvas": "لوحة الرسم",
    "Plane": "مستوى",
    "Face": "وجه",
    "Edge": "حافة",
    "Vertex": "رأس",
    "Profile": "مقطع",
    "Path": "مسار",
    "Distance": "المسافة",
    "Angle": "الزاوية",
    "Radius": "نصف القطر",
    "Diameter": "القطر",
    "Thickness": "السماكة",
    "Length": "الطول",
    "Width": "العرض",
    "Height": "الارتفاع",
    "Depth": "العمق",
    "Direction": "الاتجاه",
    "Symmetric": "متناظر",
    "One Side": "جانب واحد",
    "Two Sides": "جانبان",
    "Operation": "العملية",
    "New Body": "جسم جديد",
    "Join": "دمج (إضافة)",
    "Cut": "قص",
    "Intersect": "تقاطع",
    "Flip": "قلب",
    "Invert": "عكس",
    "Profile Plane": "مستوى المقطع",
    "Start": "البداية",
    "Extent Type": "نوع الامتداد",
    "Taper Angle": "زاوية الاستدقاق",
    # Sheet Metal
    "Flange": "شفة",
    "Bend": "ثني",
    "Unfold": "بسط",
    "Refold": "إعادة طي",
    "Create Flat Pattern": "إنشاء نمط مسطح",
    "Sheet Metal Rules": "قواعد الصفائح المعدنية",
    # CAM / Manufacture
    "Setup": "إعداد التشغيل",
    "SETUP": "إعداد التشغيل",
    "2D": "ثنائي الأبعاد",
    "3D": "ثلاثي الأبعاد",
    "Milling": "تفريز",
    "MILLING": "تفريز",
    "Turning": "خراطة",
    "TURNING": "خراطة",
    "Additive": "تصنيع إضافي",
    "ADDITIVE": "تصنيع إضافي",
    "Inspection": "فحص",
    "INSPECTION": "فحص",
    "Cutting": "قطع",
    "Tool Library": "مكتبة الأدوات",
    "Simulate": "محاكاة التشغيل",
    "Post Process": "معالجة لاحقة (G-Code)",
    "Generate": "توليد",
    "Tool": "الأداة",
    "Geometry": "الهندسة",
    "Heights": "الارتفاعات",
    "Passes": "الممرات",
    "Linking": "الربط والانتقال",
    "Stock": "الخامة",
    "Coolant": "سائل التبريد",
    "Spindle Speed": "سرعة عمود الدوران",
    "Feedrate": "معدل التغذية",
    "Clearance Height": "ارتفاع الخلوص",
    "Retract Height": "ارتفاع السحب",
    "Feed Height": "ارتفاع التغذية",
    "Top Height": "الارتفاع العلوي",
    "Bottom Height": "الارتفاع السفلي",
    "Tolerance": "السماحية",
    "Stepover": "الخطوة الجانبية",
    "Stepdown": "عمق القطع التدريجي",
    "Toolpath": "مسار الأداة",
    "Toolpaths": "مسارات الأدوات",
}

EXACT_GLOSSARY_LOWER: dict[str, str] = {k.lower(): v for k, v in EXACT_GLOSSARY.items()}

# Acronyms / identifiers / units that must remain untranslated
UNTRANSLATABLE_EXACT = {
    "OK", "API", "CAD", "CAM", "CAE", "CNC", "PCB", "BOM", "STEP", "IGES",
    "STL", "OBJ", "3MF", "DXF", "DWG", "SVG", "PDF", "PNG", "JPG", "JPEG",
    "XML", "JSON", "HTML", "CSS", "URL", "URI", "HTTP", "HTTPS", "SSL", "TLS",
    "G-Code", "NC", "XY", "XZ", "YZ", "XYZ", "UVW", "RGB", "RGBA", "HSV",
    "DPI", "FPS", "GPU", "CPU", "RAM", "UI", "UX", "ID", "UUID", "GUID",
    "Fusion", "Fusion 360", "Autodesk", "AutoCAD", "Inventor", "SolidWorks",
    "EAGLE", "McMaster-Carr", "AnyCAD", "DirectX", "OpenGL", "Vulkan", "Metal",
    "mm", "cm", "m", "in", "ft", "deg", "rad", "rpm", "RPM",
}

_HTML_TAG_RE = re.compile(r"(<[^>]+>)")
_PLACEHOLDER_RE = re.compile(
    r"(%\d+%?|%[sdifux]|%%|\{[A-Za-z0-9_]+\}|\(\+\)|\(\-\)"
    r"|\b(?:Ctrl|Alt|Shift|Cmd)\+(?:(?:Ctrl|Alt|Shift|Cmd)\+)*[A-Za-z0-9]+\b"
    r"|\*\.[A-Za-z0-9]{1,6}\b"
    r"|\.(?:f3d|f3z|step|stp|iges|igs|stl|obj|3mf|dxf|dwg|svg|pdf|xml|json|csv|gcode|nc|tap|ipt|iam|sldprt|sldasm|brd|sch)\b"
    r"|\\n|\\t|\\r|\r\n|\n|\t)"
)
_SPECIFIER_NUM_RE = re.compile(r"%(\d+)%?")
_MNEMONIC_RE = re.compile(r"(?<!&)&([A-Za-z0-9])")


def lookup_glossary(text: str) -> str | None:
    stripped = text.strip()
    if stripped in EXACT_GLOSSARY:
        return EXACT_GLOSSARY[stripped]
    low = stripped.lower()
    if low in EXACT_GLOSSARY_LOWER and len(stripped) <= 32:
        return EXACT_GLOSSARY_LOWER[low]
    return None


def should_skip_translation(text: str, tr_hint: str | None = None) -> bool:
    s = text.strip()
    if not s:
        return True
    if s in UNTRANSLATABLE_EXACT:
        return True
    # Must contain at least 2 ASCII letters (or 1 word of letters)
    if not re.search(r"[A-Za-z]{2,}", s):
        return True
    # Pure URL / email / file path / extension
    if re.match(r"^(https?://|mailto:|file://|\*\.[A-Za-z0-9]+$)", s):
        return True
    # Single ALL_CAPS identifier/code without spaces (e.g. DUMPCELLMAP, EXPLODELOOPS, M4x0.7)
    if " " not in s and re.match(r"^[A-Z0-9_.\-:]+$", s) and len(s) <= 24:
        return True
    # Placeholder-only string
    without_ph = _PLACEHOLDER_RE.sub("", s)
    without_ph = _HTML_TAG_RE.sub("", without_ph)
    if not re.search(r"[A-Za-z]{2,}", without_ph):
        return True
    # If Turkish kept the exact short identifier/brand untranslated and it's a single camelCase/PascalCase token
    if tr_hint is not None and tr_hint == text and " " not in s and any(c.isupper() for c in s[1:]):
        return True
    return False


def strip_mnemonics(text: str) -> str:
    """Remove Qt '&File' single-ampersand mnemonics while keeping '&&' and '&amp;'."""
    # Protect XML entities like &amp; &lt; &gt; &quot; &apos; &nbsp; &reg;
    protected = re.sub(r"&(amp|lt|gt|quot|apos|nbsp|reg|copy|trade);", r"__ENT_\1__", text)
    protected = protected.replace("&&", "__AMP2__")
    cleaned = _MNEMONIC_RE.sub(r"\1", protected)
    cleaned = cleaned.replace("__AMP2__", "&&")
    cleaned = re.sub(r"__ENT_([a-z]+)__", r"&\1;", cleaned)
    return cleaned


def pick_safe_token_base(text: str) -> int:
    base = 99100
    while str(base // 100) in text:
        base += 1000
    return base


def mask_placeholders(text: str) -> tuple[str, dict[str, str]]:
    base = pick_safe_token_base(text)
    mapping: dict[str, str] = {}
    counter = 0

    def repl(m: re.Match) -> str:
        nonlocal counter
        tok = str(base + counter)
        counter += 1
        mapping[tok] = m.group(0)
        return f" {tok} "

    masked = _PLACEHOLDER_RE.sub(repl, text)
    masked = re.sub(r"  +", " ", masked).strip()
    return masked, mapping


def unmask_placeholders(translated: str, mapping: dict[str, str]) -> str | None:
    out = translated
    for tok, orig in mapping.items():
        if tok not in out:
            return None
        # Clean extra spaces introduced around newline/tab tokens
        if orig in ("\n", "\r\n", "\t"):
            out = re.sub(rf"\s*{re.escape(tok)}\s*", orig, out, count=1)
        else:
            out = out.replace(tok, orig, 1)
    return out


def validate_specifiers(src: str, dst: str) -> bool:
    """Ensure %N% / %N specifiers match Fusion StringTable expectations."""
    src_nums = [int(x) for x in _SPECIFIER_NUM_RE.findall(src)]
    dst_nums = [int(x) for x in _SPECIFIER_NUM_RE.findall(dst)]
    src_max = max(src_nums) if src_nums else 0
    dst_max = max(dst_nums) if dst_nums else 0
    if src_max != dst_max:
        return False
    if sorted(src_nums) != sorted(dst_nums):
        return False
    return True


_ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF]")
_BIDI_LTR_RE = re.compile(
    r"(?<!\u200E)(?<![A-Za-z0-9_])("
    r"(?:Ctrl|Alt|Shift|Cmd)\+(?:[A-Za-z0-9]+(?:\+[A-Za-z0-9]+)*)"
    r"|\.(?:f3d|f3z|step|stp|iges|igs|stl|obj|3mf|dxf|dwg|svg|csv|json|xml|png|jpg)"
    r")(?![A-Za-z0-9_])(?!\u200E)",
    re.IGNORECASE,
)


def protect_bidi_ltr_tokens(ar_text: str) -> str:
    """Wrap mixed LTR shortcuts and file extensions with LRM inside Arabic strings."""
    if not ar_text or not _ARABIC_CHAR_RE.search(ar_text):
        return ar_text
    # Avoid touching HTML attributes/tags by splitting on <...>
    parts = re.split(r"(<[^>]+>)", ar_text)
    for idx in range(0, len(parts), 2):
        parts[idx] = _BIDI_LTR_RE.sub(lambda m: f"\u200E{m.group(1)}\u200E", parts[idx])
    return "".join(parts)


def postprocess_arabic_cad(ar_text: str, en_text: str = "") -> str:
    """Fix recurring NMT domain mistakes using context-scoped (when_en) rules."""
    en_low = en_text.lower()
    # Context-scoped rules: (when_en_regex or None, ar_pattern, ar_replacement)
    scoped_rules: list[tuple[str | None, str, str]] = [
        (r"\bplanes?\b", r"\bالطائرة\b", "المستوى"),
        (r"\bplanes?\b", r"\bطائرة\b", "مستوى"),
        (r"\bplanes?\b", r"\bالطائرات\b", "المستويات"),
        (r"\bplanes?\b", r"\bطائرات\b", "مستويات"),
        (r"\bfillets?\b", r"\bشريحة فيليه\b", "تدوير الحواف"),
        (r"\bfillets?\b", r"\bفيليه\b", "تدوير الحواف"),
        (r"\btoolpaths?\b", r"\btoolpaths\b", "مسارات الأدوات"),
        (r"\btoolpaths?\b", r"\btoolpath\b", "مسار الأداة"),
        (r"\btoolpaths?\b", r"\bToolpaths\b", "مسارات الأدوات"),
        (r"\btoolpaths?\b", r"\bToolpath\b", "مسار الأداة"),
        (r"\bpan(ning|ned)?\b", r"\bللمقلاة\b", "للتحريك"),
        (r"\bpan(ning|ned)?\b", r"\bبمقلاة\b", "بتحريك"),
        (r"\bpan(ning|ned)?\b", r"\bلمقلاة\b", "لتحريك"),
        (r"\bpan(ning|ned)?\b", r"\bمقلاة\b", "تحريك"),
        (r"\bpan(ning|ned)?\b", r"\bالمقلاة\b", "التحريك"),
        (r"\bdrivers?\b", r"\bسائق الرسومات\b", "تعريف الرسومات"),
        (r"\bdrivers?\b", r"\bسائق\b", "برنامج التشغيل"),
        (r"\bdrivers?\b", r"\bالسائق\b", "برنامج التشغيل"),
        (r"\bbump\b", r"\bتأثير عثرة\b", "تأثير النتوءات (Bump)"),
        (r"\brelief\b", r"\bالإغاثة الزاوية\b", "تخفيف الزاوية"),
        (r"\brelief\b", r"\bالإغاثة بيند\b", "تحرير الانحناء"),
        (r"\brelief\b", r"\bالإغاثة\b", "التحرير"),
        (r"\brelief\b", r"\bإغاثة\b", "تحرير"),
        (r"\bboss(es)?\b", r"\bميزة رئيسه\b", "ميزة النتوء"),
        (r"\bboss(es)?\b", r"\bرئيسه\b", "النتوء"),
        (r"\brestore defaults?\b", r"\bاستعد المبدئيات\b", "استعادة الافتراضيات"),
        (r"\bfusion\b", r"\bالانصهار\b", "Fusion"),
        (r"\bfusion\b", r"\bانصهار\b", "Fusion"),
        (r"\b(?:body|bodies)\b", r"\bالهيئات\b", "الأجسام"),
        (r"\b(?:body|bodies)\b", r"\bهيئات\b", "أجسام"),
        (r"\b(?:body|bodies)\b", r"\bالهيئة\b", "الجسم"),
        (r"\b(?:body|bodies)\b", r"\bهيئة\b", "جسم"),
        (r"\bappearances?\b", r"\bظهوري\b", "مظاهري"),
        (r"\bappearances?\b", r"\bوالظهور\b", "والمظاهر"),
        (r"\bissues?\b", r"\bقضايا\b", "مشكلات"),
        (r"^show\s+", r"^اعرض\s+", "إظهار "),
        (r"^open\s+", r"^افتح\s+", "فتح "),
        (r"^close\s+", r"^أغلق\s+", "إغلاق "),
    ]
    out = ar_text
    for when_en, pat, rep in scoped_rules:
        if when_en is not None and en_low and not re.search(when_en, en_low):
            continue
        out = re.sub(pat, rep, out)

    # Remove accidental NMT doubled-word hallucinations (e.g. "وجوه وجوه" -> "وجوه")
    out = re.sub(r"\b([\u0600-\u06FF]{2,})\s+\1\b", r"\1", out)

    # Thread (screw thread) vs CPU thread: only replace when 'thread' appears without multithread/cpu
    if en_low and re.search(r"\bthreads?\b", en_low) and not re.search(r"multi.?thread|worker|cpu", en_low):
        out = re.sub(r"\bخيط\b", "لولب", out)
        out = re.sub(r"\bخيوط\b", "لولب", out)
    return protect_bidi_ltr_tokens(out)
