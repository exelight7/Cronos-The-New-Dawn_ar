# ابدأ هنا — للمستخدم ولأي AI Agent

**أول أمر للوكيل:** `python -X utf8 tools/agent_doctor.py`

يعرض سلامة الملفات ونطاق اللاعب والحجوزات وآخر خطوة تسليم. [دليل التنفيذ](00_admin/AI_WORKFLOW.md) · [الفئات والأدلة](00_admin/FILE_MAP.md).

- تعليمات الوكيل التلقائية: [AGENTS.md](AGENTS.md)، و[CLAUDE.md](CLAUDE.md) لكلود.
- خريطة المجلدات ومسار كل نص: [00_admin/FILE_MAP.md](00_admin/FILE_MAP.md).
- نص جاهز لإعطائه للوكيل: [START_AGENT_AR.md](00_admin/prompts/START_AGENT_AR.md).
- فحص نطاق اللاعب والبحث: `python -X utf8 tools/agent_map.py check` و`find` و`locate`.

المشروع مفكوك. الترجمة عند طلبها في أربعة جداول تحرير فقط، ضمن 9821 سجلًا. اقرأ الخريطة لتجنب المراجع المكررة ومخرجات الإنجليزية المؤقتة.

# Cronos: The New Dawn — نصوص اللعبة

ملفات التسليم الحالية في:
`02_extracted/installed_20261107/player_texts/`

## افتح هذه الملفات

| الملف | المحتوى |
|---|---|
| `Cronos_Game_Texts_Only.zip` | حزمة التسليم: النصوص والحوارات والقوائم وأسماء فريق العمل والحروف |
| `all_player_texts_only.txt` | 9821 سجلًا نصيًا للقراءة، بدون مفاتيح أو أسماء ملفات بين النصوص |
| `all_player_texts.csv` | نفس النصوص مع المفاتيح والمصادر؛ target فارغ |
| `all_dialogue_only.txt` | 2665 سجل حوار، يشمل 2626 سجل توطين و39 مقطعًا إضافيًا مخزنًا |
| `main_menu_and_settings_only.txt` | 1830 سجلًا للقائمة الرئيسية والإعدادات والتحكم |
| `credits_only.txt` | أسماء فريق العمل والعناوين والاعتمادات؛ 958 سجلًا |
| `single_characters_and_short_labels_only.txt` | 806 سجلات بطول أربعة محارف فأقل، منها 133 سجلًا من محرف واحد |
| `character_inventory.csv` | فهرس 142 محرفًا مختلفًا، مع الرمز وعدد مرات الظهور |

لكل مجموعة ملف CSV أيضًا. احتُفظ بالوسوم والمسافات والأسطر كما وردت، ولا ترجمة.
توجد قيم افتراضية وبدائل مخزنة قد لا تظهر في كل مسار لعب؛ لا تُحذف المفاتيح المكررة لنص واحد.

## ما تم فكه والتحقق منه

- كل مفاتيح Dialog وGame الإنجليزية موجودة: المقارنة مع الثقافات الخمس عشرة لم تجد أي مفتاح إضافي غائب عن الإنجليزية.
- 29949 أصلًا ذا صلة بالنصوص، بقراءة تراكيب FText وجداول StringTable ومراجع أزرار الواجهة إلى نصوصها.
- تسعة أصول StringTable، منها جدول خيارات الإعدادات ذو namespace فارغ؛ لا مراجع جداول نصوص غير محلولة.
- كلمات من حرف واحد وعلامات وأرقام وأزرار، دون شرط حد أدنى لعدد الكلمات.
- نصوص ملف بيانات فريق العمل والنص الأصلي للاعتمادات ضمن ملفات اللعبة.
- فُصلت حقول التطوير والمعرفات والمسارات عن ملف التسليم، ولم يُدرج تفريغ نصوص المحرك العام.
- لم تُعدّل ملفات تثبيت اللعبة ولم يُنشأ باتش.

## التنظيم

- `01_original/installed_20261107/`: الحزم الأصلية وملف الاعتمادات، مع SHA256SUMS، للقراءة فقط.
- `02_extracted/installed_20261107/player_texts/`: التسليم الحالي.
- `03_translation/tables/`: جداول المصادر القابلة للعمل عليها، مع target فارغ.
- `08_qa/audit/player_text_delivery.json`: أعداد التسليم وبصماته.
- `08_qa/audit/player_text_extraction.json`: تفاصيل الفك المباشر للأصول.
- `08_qa/audit/player_localization_key_coverage.json`: تغطية مفاتيح اللغات الخمس عشرة.
- `02_extracted/installed_20261107/text_exports/`: المخرجات والفهارس الخام الأقدم محفوظة للرجوع إليها.
- `tools/vendor/skill_sources/`: الـskills المرفقة؛ التنظيم حسب L10N-STD 1.0.

## إعادة إخراج ملفات التسليم

```powershell
python -X utf8 tools/l10n_ws.py build --only player_texts --only finish_player_catalog
python -X utf8 tools/l10n_ws.py check --strict
```

ذاكرة الفك المؤقتة قابلة لإعادة الإنشاء من الأصول المحفوظة. خطوات البحث العام القديمة معطلة افتراضيًا.
التحليل يقرأ موارد النصوص المخزنة؛ لا ينفذ مسارات Blueprint لإثبات ظهور كل قيمة، ولا يجري OCR للصور والفيديو أو تحويلًا للصوت إلى نص.

مراجع صيغة القراءة: [FText في CUE4Parse](https://github.com/FabianFG/CUE4Parse/blob/master/CUE4Parse/UE4/Objects/Core/i18N/FText.cs)، [FStringTable](https://github.com/FabianFG/CUE4Parse/blob/master/CUE4Parse/UE4/Assets/Exports/Internationalization/FStringTable.cs).

## دليل العمل لوكلاء AI

ابدأ من [AGENTS.md](AGENTS.md)، ثم [دليل المهام والدفعات والتسليم](00_admin/AI_WORKFLOW.md). أمر `python -X utf8 tools/agent_map.py overview` يعرض الفئات والتقدم الحي؛ `batch` يقرأ الصفوف كاملة على دفعات بلا نسخ تحرير إضافية.
