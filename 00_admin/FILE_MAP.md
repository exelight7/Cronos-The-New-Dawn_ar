# خريطة المشروع للـAI Agent

الجذر: `C:/1/metro_ar/Cronos The New Dawn_ar`

## أقصر طريق

- فحص بداية واحد: `python -X utf8 tools/agent_doctor.py`؛ يوضح الأخطاء والحجوزات وآخر تسليم.

- دليل تنفيذ المهام والدفعات والتسليم: [AI_WORKFLOW.md](AI_WORKFLOW.md).
- خريطة حية حسب الفئات: `python -X utf8 tools/agent_map.py overview`.
- قراءة دفعات كاملة بمفاتيحها: `python -X utf8 tools/agent_map.py batch --category main_menu --limit 25`.

- تعليمات الوكيل: [AGENTS.md](../AGENTS.md). يقرأ Claude أيضًا [CLAUDE.md](../CLAUDE.md).
- الحالة الحالية: [STATUS.md](../STATUS.md).
- خريطة آلية: [agent_manifest.json](agent_manifest.json).
- نطاق النصوص ومكان كل سجل: [player_text_scope.csv](player_text_scope.csv). استخدم أداة البحث بدل قراءة 9821 سطرًا يدويًا.
- نص جاهز لبدء أي وكيل: [START_AGENT_AR.md](prompts/START_AGENT_AR.md).

## الخريطة

```mermaid
flowchart TD
    O["01_original: أصل محفوظ"] --> E["02_extracted: أصول مفكوكة"]
    E --> C["player_texts: تجميع إنجليزي للقراءة"]
    C --> M["00_admin: خريطة 9821 سجلًا"]
    M --> D["dialogue.csv: 2626"]
    M --> G["game.csv: 3782 من 3818"]
    M --> A["player_asset_texts.csv: 3412"]
    M --> L["credits_legal.csv: 1"]
    D --> T["target: الترجمة عند طلبها"]
    G --> T
    A --> T
    L --> T
    T --> Q["فحص المصدر والمفاتيح ثم المراجعة"]
    Q -. "مرحلة لاحقة غير مجهزة" .-> P["07_patch: حقن وخطوط واختبار لعبة"]
```

الأسهم من التجميع إلى الجداول تشرح **توجيه السجلات إلى مصادر تحريرها**. التجميع نفسه لا يُعدّل ولا تُنقل ترجمة منه تلقائيًا. خط الاستخراج الحالي ينتج الإنجليزية ولا يقرأ `target` لبناء باتش.

## أين كل شيء؟

```text
Cronos The New Dawn_ar/
├─ AGENTS.md / CLAUDE.md       تعليمات البداية
├─ README.md / STATUS.md       مدخل بشري + حالة موثقة
├─ project.json               المحرك، المسارات، خطوات الاستخراج
├─ 00_admin/                  القرارات والسجل وخريطة الوكيل والنطاق
├─ 01_original/installed_20261107/       الأصل، قراءة فقط
├─ 02_extracted/installed_20261107/
│  ├─ Cronos/Content/Localization/       Dialog وGame الخام
│  ├─ legacy_assets/                    أصول uasset/uexp/umap المفكوكة
│  ├─ player_texts/                     التسليم الحالي للقراءة
│  └─ text_exports/                     فهارس ومخرجات أقدم للرجوع
├─ 03_translation/
│  ├─ tables/                 جداول التحرير الأساسية + مراجع أخرى
│  ├─ incoming/               تصدير خام مولّد، لا يترجم هنا
│  └─ glossary.csv            مسرد موحد عند بدء الترجمة
├─ 04_fonts/                  مصدر الخطوط وبناؤها، لم يُجهز العربي بعد
├─ 05_media/                  وسائط؛ لا OCR أو تفريغ صوت حاليًا
├─ 06_build/                  ملفات مؤقتة وسجلات الأوامر
├─ 07_patch/                  مكان الباتش لاحقًا، لا باتش جاهز
├─ 08_qa/audit/               أدلة الاستخراج والتغطية والتحقق
├─ 09_release/                إصدارات لاحقة
├─ tools/                     أدوات المشروع
└─ backups/                   النسخ الاحتياطية والتسليم بين الجلسات
```

## جدول التحرير الصحيح

| المحتوى | ملف التحرير داخل `03_translation/tables/` | المفتاح | نطاق اللاعب |
|---|---|---|---:|
| الحوار الموطّن | `dialogue.csv` | namespace + key | 2626 |
| القوائم والنصوص الموطّنة | `game.csv` | namespace + key | 3782 |
| النصوص المستخرجة مباشرة والأسماء وبدائل الحوار | `player_asset_texts.csv` | id | 3412 |
| ملف الاعتمادات النصي | `credits_legal.csv` | id | 1 |
| **المجموع** | **أربعة ملفات تحرير** | | **9821** |

`game.csv` يحوي 3818 صفًا، بينها 36 صف محرر خارج نطاق اللاعب؛ لا تترجمها في هذه المهمة. النطاق الدقيق محدد بالمفاتيح في `player_text_scope.csv`.

لا تترجم `dialogue_extra.csv` بشكل مستقل: سجلاته الـ39 موجودة أصلًا في `player_asset_texts.csv`. جداول `engine` و`xess` و`onlinesubsystem*` مراجع خارج التسليم الحالي.

## كيف أجد كلمة أو زرًا؟

```powershell
python -X utf8 tools/agent_map.py find "New Game" --category main_menu --limit 5
python -X utf8 tools/agent_map.py locate "game|Menu_ST|ui.menu.main.newgame"
```

مثال موثق: **New Game** يقع في `03_translation/tables/game.csv`، بمفتاح `Menu_ST` + `ui.menu.main.newgame`. رقم السجل الحالي 3610 للمساعدة فقط؛ المفتاح هو المرجع الثابت.

نتيجة `find` مختصرة؛ اطلب `locate` للحصول على النص كاملًا. الملفات `*_only.txt` بلا مفاتيح للقراءة؛ CSV المجمّع يحمل المفاتيح والمصادر للتوجيه، ولا يُترجم في مكانه.

## أوامر حسب المهمة

| المهمة | الأمر من جذر المشروع | يغيّر ماذا؟ |
|---|---|---|
| تقدم اللاعب وفحص المصدر | `python -X utf8 tools/agent_map.py check` | قراءة فقط؛ 9821 سجلًا، دون تضخيم عداد المحرك |
| بيانات الفحص الآلية | `python -X utf8 tools/agent_map.py check --json` | قراءة فقط |
| فحص تنظيم المشروع | `python -X utf8 tools/l10n_ws.py check --strict` | قراءة فقط؛ يشمل المراجع أيضًا |
| عرض الحجوزات وآخر تسليم | `python -X utf8 tools/ar_guard.py status` | قراءة فقط |
| معرفة المالك | `python -X utf8 tools/l10n_ws.py owner <path> --role translation` | قراءة فقط |
| إعادة تصدير التجميع الإنجليزي | `python -X utf8 tools/l10n_ws.py build --only player_texts --only finish_player_catalog` | يعيد توليد ملفات `02_extracted` الإنجليزية |

لا حاجة لإعادة فك الحزم أو مسح 61422 أصلًا للعثور على زر موجود. يمكن فحص النطاق والبحث والعمل على الجداول الأربعة حتى دون نقل الأصول الكبيرة إلى جهاز آخر.

## ما الذي يحتاجه الوكيل التقني لاحقًا؟

الترجمة في الجداول لا تعني أن التعريب دخل اللعبة. ما زال مطلوبًا، عند طلب بناء الباتش: دمج `target` في نسخة بناء، حقن locres بالـhashes الصحيحة، كاتب أصول مناسب لـFText/StringTable/credits، تحديد نسخة المحرك، إعداد الخط العربي، ثم اختبار فعلي داخل اللعبة.

قيم `asset` و`offset` دليل مصدر فقط. عندما يكون الأصل `.uasset/.umap`، يشير offset غالبًا إلى ترويسة داخل ملف `.uexp` المجاور. لا تصلح هذه القيم للكتابة الخام أو لاستبدال النص بطول مختلف.

أداة locres المرفقة بها توقيع خاطئ للنسخ الحديثة؛ اقرأ محوّل المشروع قبل محاولة الحقن. لا تعدّل نسخة `tools/vendor` ولا تفترض أن `build` الحالي يكتب العربية.

## الأدوار والتسليم

- `tech`: تعليمات الجذر، الخريطة، أدوات الفك، التقارير، وبناء الباتش لاحقًا.
- `translation`: `target` في الملفات الأربعة، والمسرد عند تفويض الترجمة.
- `review`: مراجعة منفصلة وملاحظات؛ لا كتابة متزامنة على CSV يحرره مترجم.
- `operator`: تشغيل اللعبة ولقطات الاختبار عند وصول مرحلة الاختبار.

احجز ملفاتك بأداة `ar_guard.py`، وسجّل آخر ما أنجزت والخطوة التالية عند النهاية. نسخ التسليم تشمل الآن AGENTS.md وCLAUDE.md وREADME.md. هذا امتداد محلي موثق في D-007؛ أدوات الـskill المثبتة في vendor محفوظة كما وردت.

## فهرس الفئات حسب النطاق المعتمد

هذه فئات الموارد المخزنة؛ التصنيف لا يثبت ظهورها في كل مسار لعب. الأعداد الحية في overview. اختر الفئة وحدها لقراءة جميع جداولها.

| الفئة | اسم المرشح | السجلات | الجداول المالكة |
|---|---|---:|---|
| الحوارات | `dialogue` | 2665 | `dialogue.csv` (2626)، `player_asset_texts.csv` (39) |
| القائمة الرئيسية | `main_menu` | 249 | `game.csv` (201)، `player_asset_texts.csv` (48) |
| الإعدادات والتحكم | `settings_and_controls` | 1581 | `game.csv` (932)، `player_asset_texts.csv` (649) |
| اللعب والواجهة | `gameplay_and_interface` | 4364 | `game.csv` (2645)، `player_asset_texts.csv` (1719) |
| الملاحظات والمستندات | `notes_and_documents` | 4 | `game.csv` (4) |
| الاعتمادات | `credits` | 958 | `player_asset_texts.csv` (957)، `credits_legal.csv` (1) |

مثال: `python -X utf8 tools/agent_map.py batch --category dialogue --limit 25` يشمل الحوارات من جدول الحوار ومن جدول الأصول. إضافة `--table dialogue` تحصر النتائج في جدول الحوار وحده.

## فهرس الأدلة

تقارير الاستخراج تاريخية. لفحص الحالة الحالية استعمل doctor؛ وجود تقرير قديم لا يعني أن الملفات الحالية مطابقة له.

- Player delivery counts and hashes: [player_text_delivery.json](../08_qa/audit/player_text_delivery.json).
- Typed FText and StringTable extraction: [player_text_extraction.json](../08_qa/audit/player_text_extraction.json).
- Dialog/Game keys across 15 cultures: [player_localization_key_coverage.json](../08_qa/audit/player_localization_key_coverage.json).
- Legacy package conversion: [legacy_asset_extraction.json](../08_qa/audit/legacy_asset_extraction.json).
- Navigation pagination checks: [agent_navigation_check.json](../08_qa/audit/agent_navigation_check.json).
