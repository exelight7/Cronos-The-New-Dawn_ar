# نص جاهز لأي AI Agent / Claude

انسخ النص التالي مع طلبك المحدد:

```text
أنت تعمل على مشروع Cronos: The New Dawn هنا:
C:/1/metro_ar/Cronos The New Dawn_ar

ابدأ بقراءة AGENTS.md ثم STATUS.md و00_admin/FILE_MAP.md وآخر القرارات.
شغّل من جذر المشروع:
python -X utf8 tools/agent_doctor.py --json

الملفات مفكوكة بالفعل. نطاق اللاعب 9821 سجلًا موزعًا على أربعة ملفات:
- 03_translation/tables/dialogue.csv: 2626 سجلًا.
- 03_translation/tables/game.csv: 3782 سجل لاعب من أصل 3818؛ لا تلمس 36 سجل محرر.
- 03_translation/tables/player_asset_texts.csv: 3412 سجلًا.
- 03_translation/tables/credits_legal.csv: سجل واحد.

نفّذ المهمة التي طلبتها منك فقط. إذا طلبت منك الترجمة صراحة، اكتب في target فقط،
واحفظ source والمفاتيح وبقية الأعمدة والأسطر والوسوم والمتغيرات كما هي.
استعمل tools/agent_map.py find وlocate لتحديد ملف أي سجل ومفتاحه؛ لا تعتمد على رقم صف ثابت.
اقرأ 00_admin/agent_manifest.json عند الحاجة إلى مسارات ومعلومات آلية.
اقرأ 00_admin/AI_WORKFLOW.md لتحديد مسار المهمة والتسليم.
شغّل tools/agent_map.py overview لمعرفة الفئات، وbatch لقراءة دفعات كاملة بالمفاتيح.
لا تنشئ نسخ CSV جديدة للترجمة؛ عدّل الجدول المعتمد فقط بعد تفويض الترجمة.

لا تترجم المخرجات داخل 02_extracted أو incoming أو ZIP/TXT.
لا تترجم dialogue_extra.csv مرتين؛ هو مرجع مكرر داخل player_asset_texts.csv.
المحرك وxess وonline خارج نطاق اللاعب الحالي.

احجز ملفاتك باسم جلسة جديد عبر ar_guard.py قبل الكتابة، وتجنب حجز ملف يحرره وكيل آخر.
بعد العمل شغّل agent_map.py check، ثم أغلق جلستك بـar_guard.py end مع خطوة تالية دقيقة.

تنبيه تقني: build الحالي يعيد كتالوج الإنجليزية، ولا يحقن target داخل اللعبة.
إذا طلبت بناء باتش، نفّذ مسار حقن مناسبًا واختبارات الخط والعرض؛ لا تعتبر الباتش جاهزًا.
asset/offset معلومات مصدر، وليسا مواقع كتابة خام آمنة.
```

مثال حجز لوكيل ترجمة بعد طلب الترجمة صراحة:

```powershell
python -X utf8 tools/ar_guard.py start --session S2-claude-translation --claim 03_translation/tables/dialogue.csv 03_translation/tables/game.csv 03_translation/tables/player_asset_texts.csv 03_translation/tables/credits_legal.csv 03_translation/glossary.csv 00_admin/sessions/translation.md --note "Translate player scope per user request"
```

عند تقسيم الترجمة على عدة وكلاء، يحجز كل وكيل ملفاته فقط. ابدأ بنطاق أصغر إذا كانت المهمة لجدول واحد.
