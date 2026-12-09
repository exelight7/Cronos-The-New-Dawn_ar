# Unreal Engine 3 / 4 / 5 — دليل التعريب الكامل (أسرع طريق بأعلى جودة)

> **l10n-std: 1.0** — المسارات هنا بمعيار تنظيم المشروع (`references/project-layout.md`، skill game-arabization-workspace): المستخرج من الـpak في `02_extracted/<ver>/` بمساراته الداخلية، الجداول `03_translation/tables`، شجرة الـpak `06_build/stage/<pak_stem>/`، الباتش `07_patch`. `l10n_ws.py init --engine unreal` (أو `ue3`) يكتب خط البناء في القسم 10 جاهزاً في `project.json`.

## الفهرس
0. أسرع طريق حسب الحالة (ابدأ هنا)
1. التعرف: النسخة، pak أو IoStore، التشفير، الضغط
2. UE4/5 — الاستخراج (FModel، repak، retoc)
3. UE4/5 — وين النص؟ (locres، StringTables، DataTables، أصول بلا توطين)
4. UE4/5 — locres بالتفصيل (`locres_tool.py`)
5. UE4/5 — العرض: التشكيل، الاتجاه، التبرير، الالتفاف
6. UE4/5 — الخطوط (أهم عقبة) والطريق السريع عبر `.ufont`
7. UE4/5 — التحزيم: `_P.pak`، نقطة التحميل، نسخة الـpak، IoStore
8. UE4/5 — الثقافة واللغة وبيانات ICU
9. Unreal Engine 3 بالكامل
10. خط البناء الكامل
11. جدول المشاكل والحلول
12. أوامر مرجعية

---

## 0) أسرع طريق
| الحالة | الطريق |
|---|---|
| **UE4/5 وفيه `Content/Localization/Game/en/Game.locres`** | استخرج الـlocres ← `locres_tool.py export` ← ترجمة **منطقية** ← `import` ← `_P.pak` بنفس المسار ← T01. غالباً يومين للعبة متوسطة بدل أسابيع |
| UE4/5 والنص صحيح لكن مربعات | الخط: `.ufont` ← `font_merge.py` (لاتيني اللعبة + عربي) ← `ue_font_swap.py` ← نفس الـ`_P.pak` |
| UE4/5 والحروف مقطعة رغم الخط | مكوّن بتشكيل "Kerning Only" أو نظام نصوص خاص ← `ar_shape.py` visual لهذه النصوص فقط |
| UE4/5 بدون locres (لعبة بلغة واحدة) | النص داخل الأصول (FText بمصدر إنجليزي) ← UAssetGUI/FModel؛ أو locres جديد (متقدم، القسم 3) |
| UE5 IoStore | الـlocres والـufont ملفات خام: `_P.pak` عادي يكفي غالباً؛ تعديل `.uasset` يحتاج `retoc` |
| **UE3** | `Localization/INT/*.int` ← `ue3_int_tool.py` ← `ar_shape.py` visual ← الخط (أصعب جزء: القسم 9) |

## 1) التعرف
| العلامة | المعنى |
|---|---|
| `*.upk`/`*.u` + `Localization/INT/*.int` + مجلد `CookedPC`/`CookedPCConsole` | UE3 |
| `<Project>/Content/Paks/*.pak` | UE4 / UE5 قديم |
| `*.pak` + `*.utoc` + `*.ucas` | UE4.26+ / UE5 (IoStore) |
| `<Project>/Binaries/Win64/<Project>-Win64-Shipping.exe` | اسم المشروع (= جذر نقطة التحميل) |
- **النسخة:** FModel يكتشفها، أو `repak info file.pak` (نسخة صيغة الـpak)، أو سلاسل `++UE4+Release-4.27`/`++UE5+Release-5.x` في التنفيذي (`probe_file.py exe --strings 12`).
- **مشفّر؟** FModel يطلب مفتاح AES، أو `repak info` يشتكي. استخدم المفتاح المنشور من مجتمع التعديل للعبة؛ لا تنتزع مفاتيح من تنفيذي محمي.
- **Oodle؟** paks حديثة كثيرة مضغوطة Oodle: FModel يقرأها (يطلب مكتبة oo2core من اللعبة). repak يقرأ Zlib/Gzip/Zstd ولا يكتب ضغطاً (لا يهم للباتش).

## 2) UE4/5 — الاستخراج
- **FModel (الأساس):** حمّل مجلد Paks + المفتاح ← ابحث عن `Localization` و`Font` ← Export Raw Data للملفات (`.locres`، `.ufont`، `.uasset/.uexp`) ← JSON لعرض الأصول (FText بـNamespace/Key/SourceString).
- **وين تحطها:** `02_extracted/<ver>/<Project>/Content/...` بنفس المسار الداخلي (نفس المسار اللي بيرجع داخل `_P.pak`). خذ `snapshot` لملفات الـpak الأصلية نفسها (`<Project>/Content/Paks/*.pak` أو على الأقل `repak info` + sha256 في STATUS.md) عشان تعرف بأي نسخة لعبة بنيت.
- **repak:** `repak info X.pak`، `repak list X.pak`، `repak unpack X.pak` (مع `-a <AES>` إذا مشفّر). يدعم نسخ pak 2–11 (4.26–5.3 مختبرة عند المطور).
- **retoc (UE5 IoStore):** `retoc to-legacy <Paks> legacy_P.pak` لتحويل المحتوى لصيغة قابلة للتعديل، ثم `retoc to-zen legacy_P.pak out.utoc --version UE5_x` للرجوع. قبل 5.3 قد يحتاج overrides — واستخدم نفس الـoverride عند إعادة الحزم.
- **UAssetGUI:** فتح/تعديل `.uasset` (DataTables، StringTables، Widgets، FontFace) بنفس نسخة المحرك.

## 3) UE4/5 — وين النص؟
1. **`Content/Localization/<Target>/<culture>/<Target>.locres`** — الأهم. Target غالباً `Game`؛ أحياناً أهداف إضافية (مثل أسماء الأنظمة أو المحتوى الإضافي) وأحياناً نصوص المحرك في `Engine/Content/Localization/Engine/<culture>/Engine.locres` (رسائل نظام، "Press any key"، أسماء أزرار). ترجم كل الأهداف الموجودة للغة اللي تستبدلها.
2. **StringTables** (`.uasset`، مفاتيح + نصوص) — مترجمة عبر locres إذا اللعبة متعددة اللغات؛ وإلا عدّل الأصل.
3. **DataTables** بأعمدة FText (عناصر، مهارات، حوار).
4. **Widgets (UMG)** — نصوص ثابتة في الواجهات (FText داخل الأصل).
5. **ترجمات الصوت** (Subtitles في SoundWave/DialogueWave) أو جداول ترجمة خاصة.
**كيف يعمل FText:** في الأصل المطبوخ يُخزن Namespace + Key + نص المصدر. وقت التشغيل، locres اللغة الحالية يستبدله إذا المفتاح موجود **ونص المصدر مطابق** (hash المصدر). لذلك:
- لعبة متعددة اللغات = كل شيء تقريباً في locres ← تعديل locres يكفي.
- لعبة بلغة واحدة = قد لا يوجد locres، والنص = المصدر داخل الأصول ← تعديل الأصول (UAssetGUI)، أو (متقدم) إنشاء locres للثقافة الحالية بنفس Namespace/Key وhash المصدر الصحيح — جرّبه على مفتاح واحد قبل الاعتماد عليه.

## 4) locres بالتفصيل
```bash
L=02_extracted/<ver>/<Project>/Content/Localization/Game/en/Game.locres
python locres_tool.py info $L          # النسخة (0..3)، المفاتيح، النصوص الفريدة
python locres_tool.py roundtrip $L     # لازم: byte-identical
python locres_tool.py export $L -o 03_translation/incoming/<ver>/game.csv      # ثم إلى 03_translation/tables/game.csv
# ترجمة عمود target (منطقي، بدون ar_shape) → tm_fill.py / l10n_audit.py
python locres_tool.py import $L 03_translation/tables/game.csv -o 06_build/stage/zz_Arabic_P/<Project>/Content/Localization/Game/en/Game.locres
```
- يدعم النسخ الأربع: Legacy (0)، Compact (1)، Optimized_CRC32 (2)، Optimized_CityHash64_UTF16 (3).
- لا يلمس hashes المفاتيح ولا hash المصدر (الملف المعدل = الأصل في كل شيء عدا النصوص)، ويكتب العربي UTF-16.
- **مفاتيح تتشارك نصاً واحداً:** الـlocres يخزن النص المكرر مرة واحدة. إذا ترجمتين مختلفتين لنفس النص الإنجليزي (سياق مختلف)، الأداة تفصلهما تلقائياً.
- **اختُبر:** النسخ 0–3 (ملفات مبنية من مواصفات الصيغة): roundtrip مطابق، ترجمة 5 مفاتيح، فصل نص مشترك، صفر تغيير في المفاتيح غير المترجمة. أول ملف حقيقي: `roundtrip` لازم يقول byte-identical قبل أي `import`.
- بديل جاهز: UnrealLocres (`export`/`import`/`merge`) — يحتاج الملف الأصلي أيضاً.
- **المتغيرات:** `{0}` `{Name}` و`<RichText>...</>` في UMG RichText — محمية في `l10n_audit.py`؛ لا تترجم ما بين `<` و`>` في وسوم RichText (`<Bold>نص</>`).
- **صيغ الجمع والتصريف:** FText يدعم `{Count}|plural(one=...,other=...)` — ترجم القيم داخل القوسين بعناية، لا تحذف البنية.

## 5) UE4/5 — العرض
- **التشكيل:** Slate (UMG) يشكّل العربي بـHarfBuzz ويطبق bidi بـICU في الإعداد الافتراضي ← **النص يبقى منطقي**. لا تشغّل `ar_shape.py` على locres لعبة UE4/5 قبل أن يثبت T01 أن العرض مقطّع.
- **إذا T01 مقطّع:** TextBlock مضبوط على Text Shaping Method = Kerning Only (أداء)، أو نظام نصوص خاص (Canvas/HUD قديم، إضافة نصوص) ← حدّد المكوّن من الشاشة؛ الحل الأنظف تعديل الإعداد في الـWidget (UAssetGUI)، وإلا تشكيل مسبق لنصوص تلك الشاشة فقط.
- **الاتجاه والتبرير:** Text Flow Direction = Auto يكتشف RTL لكل فقرة. التبرير Left في الـWidget قد يبقي العربي ملتصقاً يساراً؛ حسب النسخة يُفسَّر Left كـ"بداية السطر" للفقرات RTL أو لا — حكم اللقطة. التعديل في الـWidget (`Justification`) إذا لزم.
- **الالتفاف:** Auto Wrap Text في TextBlock يلف العربي صحيحاً (لأن التشكيل والـbidi داخل المحرك). نص أطول من الصندوق بدون Auto Wrap ← يُقص: اختصر (`l10n_audit.py --max-ratio`) أو فعّل الالتفاف في الـWidget.
- **الأرقام:** مع ثقافة `en` الأرقام غربية تلقائياً (FText::AsNumber). لا تكتب أرقاماً هندية في الترجمة مع أرقام مولدة غربية.

## 6) UE4/5 — الخطوط
### كيف يعمل
- **UFont (Composite Font):** "Default Typeface" + عائلات فرعية (Sub-Font Families) بنطاقات يونيكود وثقافات. كل typeface يشير لأصول **UFontFace**.
- **UFontFace:** بيانات الخط (TTF/OTF) بسياسة تحميل: Inline (داخل `.uexp`) أو Lazy/Stream (ملف **`.ufont`** بجانب الأصل). الـ`.ufont` إما ملف خط خام أو FFontFaceData مغلّف حسب النسخة.
- لا يوجد عربي في الخط ← Slate يبحث في الـfallback (خط المحرك الاحتياطي) ← مربعات.
- خطوط Offline Cached (أطلس صور، UE4 قديم) نادرة: تحتاج إعادة توليد الصفحات — مثل UE3.
### الطريق السريع (بدون لمس أي `.uasset`)
1. FModel: ابحث عن الخطوط (`Font`, `FontFace`, مجلدات UI/Fonts) وصدّر ملفات `.ufont` المستخدمة في الواجهة والحوار إلى `02_extracted/<ver>/<Project>/Content/.../X.ufont`.
2. `python ue_font_swap.py info 02_extracted/<ver>/.../Font_Regular.ufont` ← خام أو مغلّف، واسم العائلة.
3. استخرج الخط اللاتيني الأصلي إلى `02_extracted/<ver>/fonts/` (إذا خام: الملف نفسه خط؛ إذا مغلّف: `ue_font_swap.py` يحدد الإزاحة — انسخ البايتات بين بداية الخط ونهايته).
4. `python font_merge.py 02_extracted/<ver>/fonts/Orig.ttf 04_fonts/src/NotoSansArabic-Regular.ttf -o 04_fonts/build/merged.ttf --auto-scale --fit-metrics` (يبقي شكل اللاتيني الأصلي، ويضيف العربي بجداول تشكيله).
5. `python font_check.py 04_fonts/build/merged.ttf --text 03_translation/tables/game.csv --column target` ← صفر ناقص.
6. `python ue_font_swap.py swap 02_extracted/<ver>/.../Font_Regular.ufont 04_fonts/build/merged.ttf -o 06_build/stage/zz_Arabic_P/<نفس المسار>/Font_Regular.ufont` لكل وزن (Regular/Bold/...) مستخدم.
7. الـlocres والـufont الآن في نفس شجرة `06_build/stage/zz_Arabic_P/` بمساراتها الأصلية ← تُحزم كـ`_P.pak` واحد.
- **اختُبر:** على ملف خام وملف مغلّف بحقل طول — الاستبدال وتحديث الطول والتحقق سليمة. نسخ المحرك تختلف في التغليف: الأداة ترفض الحالات غير المعروفة بدل التخمين.
- **خطوط Inline في `.uexp`:** حجم التصدير في `.uasset` يتغير ← UAssetGUI (استبدال بيانات الخط) بدل `ue_font_swap.py`.
- **المقاس:** `--auto-scale` يطابق ارتفاع الألف مع H. إذا العربي صغير/كبير في اللعبة: أعد بـ`--arabic-scale 1.1` (مثلاً).
- **الاسم:** ممكن يبقى اسم العائلة الأصلي (لا يهم للمحرك)، لكن للترخيص: خط OFL مدموج يُوزّع بترخيص OFL مع الباتش.
### البديل
- إضافة Sub-Font عربي في الـComposite Font (نطاق 0600–06FF وFE70–FEFF) عبر UAssetGUI أو بناء أصل خط بمحرر نفس النسخة — أنظف معمارياً، أبطأ بكثير.

## 7) UE4/5 — التحزيم
- **الاسم:** `<أي اسم>_P.pak` في `<Project>/Content/Paks/` (أو `~mods` إذا اللعبة تدعمه). اللاحقة `_P` = أولوية أعلى؛ مع أكثر من باتش، الأحرف/الأرقام بعد الاسم تحدد الترتيب (`zz_Arabic_P.pak`).
- **المسارات داخل الـpak:** نفس المسار الأصلي بالضبط (`<Project>/Content/Localization/Game/en/Game.locres`، `<Project>/Content/UI/Fonts/X.ufont`). نقطة التحميل الافتراضية في repak `../../../` — طابق ما يظهر في `repak info` للـpak الأصلي.
- **نسخة الـpak:** نفس نسخة الأصل (`repak info`). repak يكتب بدون ضغط وبدون تشفير — مقبول للباتش في أغلب الألعاب.
- **IoStore (UE5):** الـlocres والـufont ملفات خام وليست packages، فـpak legacy بسيط غالباً يكفي. تعديل `.uasset` (Widget/DataTable/FontFace) يحتاج حاوية IoStore: `retoc to-zen`.
- **توقيع الـpaks:** إذا اللعبة تتحقق من توقيعات (`.sig`) وترفض الباتش ← سقف (لا تعطيل للحماية).
- **اختبار:** ضع الـ`_P.pak`، شغّل، T01 في شاشة فيها نص من locres. لا شيء تغير؟ تحقق: المسار، الثقافة (القسم 8)، الـtarget الصحيح، نسخة الـpak.

## 8) UE4/5 — الثقافة واللغة
- اللعبة المغلّفة تحمل بيانات ICU لمجموعة محدودة (Internationalization Support: English / EFIGS / EFIGSCJK / CJK / All). بدون بيانات الثقافة، التوطين لها لا يعمل.
- **لذلك استبدل لغة موجودة** (عادة `en`) بدل إضافة `ar`. حتى لو اللعبة فيها "All"، قائمة اللغات في الواجهة غالباً ثابتة.
- الثقافة الحالية تأتي من إعدادات اللعبة/المستخدم (`GameUserSettings.ini` قسم `[Internationalization]` في كثير من الألعاب) أو سطر الأوامر `-culture=` — استعملها للاختبار السريع إذا اللعبة تحترمها.
- الثقافة `en` + نص عربي: الأرقام والتواريخ بتنسيق إنجليزي (مقبول).

## 9) Unreal Engine 3
### النص
- `Localization/<LANG>/*.<lang>` (INT للإنجليزية). INI بترميز UTF-16 LE مع BOM، `[Section]` و`Key=Value`، مفاتيح مصفوفات `Key[0]=`. اللغة من `Language=` تحت `[Engine.Engine]` في ملف Engine.ini (نسخة اللعبة و/أو نسخة المستخدم في `Documents/My Games/<Game>/.../Config`). المفتاح الناقص يرجع لـINT.
```bash
I=01_original/<ver>/<Game>/Localization/INT          # snapshot لمجلد INT
python ue3_int_tool.py export $I -o 03_translation/incoming/<ver>/int.csv          # ثم إلى 03_translation/tables/int.csv
python ar_shape.py --mode visual --csv 03_translation/tables/int.csv --column target -o 06_build/text/build.csv     # UE3 لا يشكّل
python ue3_int_tool.py import $I 06_build/text/build.csv -o 07_patch/<Game>/Localization/INT
```
(هذا نفسه قالب `init --engine ue3` — اختُبر داخل مشروع: الـaudit أوقف البناء على `\n` ناقص، وبعد التصحيح طلع `.int` بـBOM وUTF-16 وترتيب الأسطر صحيح.)
- الأداة تحفظ BOM وCRLF والتنصيص والمسافات والتعليقات، وتطابق المفاتيح المكررة بترتيب ظهورها. **اختُبر** على ملف UTF-16 مصطنع بكل هذه الحالات.
- لا تنصيص للقيم اللي فيها `\n` (UE3 يتجاهل التسلسل داخل التنصيص) — الأداة تنبه.
- ألعاب UE3 بصيغ خاصة: Mass Effect (جداول TLK ← Legendary Explorer)، Coalesced.ini/.bin، ترجمات داخل `.upk` (SoundNodeWave subtitles). حدد الصيغة قبل البدء.
### العرض
- لا تشكيل ولا bidi ← `ar_shape.py` visual. الالتفاف في UE3 غالباً بعرض ثابت ← لف بنفسك (`--wrap-px`) إذا السطر الطويل يلتف معكوساً.
### الخط (أصعب جزء)
- كائنات `Font` داخل حزم (`EngineFonts.upk`، حزم الواجهة): صفحات Texture2D + مصفوفة `Characters` (موقع ومقاس كل حرف) + (أحياناً) `CharRemap` إذا `IsRemapped` مفعّل.
- الحزم غالباً مضغوطة: `decompress.exe` (Gildor) قبل أي تعديل. الاستعراض: UE Explorer / UModel (تصدير الصفحات TGA).
- **الطريق العملي (بدون تغيير حجم الكائنات):** اختر خانات حروف لا تظهر في اللعبة (لاتيني ممتد À–ÿ، أو سيريلي إن وُجد) ← `charset_remap.py build --slots 0xC0-0xFF,0x400-0x45F ...` يعطيك أي شكل عربي لأي خانة ← ارسم الأشكال في مستطيلات تلك الخانات على صفحات الخط (بنفس ارتفاع الحروف والـbaseline) ← أعد الصفحات للحزمة (أدوات الحزم/الـTFC حسب اللعبة) ← النص: `ar_shape.py` ثم `charset_remap.py encode`.
- عرض الخانة في UE3 = عرض المستطيل (USize) ← ارسم كل شكل بعرض خانته أو عدّل USize (قيم ثابتة الحجم داخل الكائن).
- Scaleform (GFx/SWF) في ألعاب UE3 كثيرة: الخطوط داخل SWF/GFX ومكتبة خطوط — مسار مختلف (استبدال خط مضمن بخط فيه الأشكال المشكّلة مسبقاً). حدد أولاً هل الشاشة Canvas أم Scaleform.
- بديل: UDK بنفس الجيل لبناء حزمة خط جديدة ثم استبدال الكائن — أنظف لكن يتطلب توافق النسخ.

## 10) خط البناء الكامل (داخل المشروع المنظم)
```bash
python <skill>/scripts/l10n_ws.py init X_AR --game "X" --engine unreal --game-version 2.1 --game-dir "<X>" --vendor --git
cd X_AR
repak info "<X>/<Project>/Content/Paks/<Project>-Windows.pak"       # النسخة ونقطة التحميل ← STATUS.md
# FModel/repak unpack ← 02_extracted/2.1/<Project>/Content/... (Game.locres + .ufont) و02_extracted/2.1/fonts/<Latin>.ttf
# عبّي project.json: vars (project, locres_rel, ufont_rel, latin_font, arabic_font, pak_stem)، tables، render.mode=logical
python tools/l10n_ws.py build --only export          # ← 03_translation/incoming/2.1/game.csv ثم إلى tables/ (tm_fill في التحديثات)
python tools/l10n_ws.py build                        # roundtrip ← audit ← pass_logical ← inject ← font_merge ← pass_font ← font_check ← ufont
repak pack --help                                    # تأكد من خيارات النسخة/نقطة التحميل، فعّل خطوتي pak وpak_place، ثم build --from pak
```
الخطوات اللي يكتبها `init --engine unreal` (كلها اختُبرت داخل مشروع على locres v3 و`.ufont` خام: البناء OK، الـlocres الناتج فيه العربي، والخط فيه 0 ناقص):

| الخطوة | الأمر (مختصر) |
|---|---|
| roundtrip | `locres_tool.py roundtrip 02_extracted/{ver}/{locres_rel}` (لازم byte-identical) |
| export* | `locres_tool.py export ... -o 03_translation/incoming/{ver}/game.csv` |
| audit | `l10n_audit.py {table} --glossary ...` (بوابة) |
| pass_logical / shape | منطقي (Slate يشكّل) / `ar_shape.py` فقط إذا T01 أثبت التقطيع (`render.mode`) |
| inject | `locres_tool.py import 02_extracted/{ver}/{locres_rel} 06_build/text/build.csv -o 06_build/stage/{pak_stem}/{locres_rel}` |
| font_merge → pass_font/presforms → font_check | `{latin_font}` + `04_fonts/src/{arabic_font}` ← `04_fonts/build/merged_pf.ttf` |
| ufont | `ue_font_swap.py swap 02_extracted/{ver}/{ufont_rel} 04_fonts/build/merged_pf.ttf -o 06_build/stage/{pak_stem}/{ufont_rel}` |
| pak* → pak_place* | `repak pack 06_build/stage/{pak_stem}` ← `07_patch/{project}/Content/Paks/{pak_stem}.pak` |
`*` معطلة افتراضياً. أكثر من target (Engine.locres) أو أكثر من خط: كرر inject/ufont بأسماء مختلفة. الإطلاق: `patch_builder.py build --original <لعبة نظيفة> --modified <نسخة فيها الـ_P.pak> --out 09_release/v1.0.0/X_Arabic_v1.0.0`.

## 11) جدول المشاكل
| المشكلة | السبب | الحل |
|---|---|---|
| الـ`_P.pak` لا يتغير شيء | مسار/نقطة تحميل خاطئة، نسخة pak، target آخر، ثقافة مختلفة | قارن `repak list` للأصل والباتش؛ ترجم كل الأهداف؛ القسم 8 |
| بعض النصوص فقط تغيرت | نصوص في Engine.locres أو في أصول بلا توطين | ترجم Engine.locres؛ UAssetGUI للباقي |
| مربعات | الخط بلا عربي | القسم 6 |
| مقلوب ومقطّع بعد ما شكّلته | Unreal يشكّل بنفسه | النص منطقي |
| مقطّع في شاشة واحدة | Kerning Only/نظام نصوص خاص | تعديل الـWidget أو تشكيل مسبق لها فقط |
| العربي صغير/كبير مقارنة باللاتيني | مقاس الدمج | `--arabic-scale` |
| قص أعلى الحروف | مقاييس الخط | `--fit-metrics`، أو صندوق أطول |
| locres المعدل يعطّل اللعبة | نسخة غير مدعومة/ملف تالف | `roundtrip` أولاً؛ قارن الحجم |
| ترجمة لا تظهر لمفتاح معين | hash المصدر لا يطابق (نسخة لعبة مختلفة) | صدّر من locres نفس النسخة |
| UE5: تعديل uasset لا يُحمل | IoStore | `retoc to-zen` |
| UE3: علامات تنصيص ظاهرة أو `\n` حرفي | تنصيص | القيمة بدون تنصيص |
| UE3: `?` أو مربعات | الخط 8-بت/بلا خانات | `charset_remap.py` + صفحات الخط |

## 12) أوامر مرجعية
```bash
locres_tool.py info|roundtrip|export|import ...
ue3_int_tool.py export PATH -o out.csv | import PATH tr.csv -o OUT [--target-col target]
ue_font_swap.py info FILE.ufont | swap FILE.ufont NEW.ttf -o OUT
font_merge.py BASE.ttf ARABIC.ttf -o merged.ttf [--auto-scale] [--arabic-scale X] [--fit-metrics] [--rename N]
repak info|list|unpack|pack ... [-a AES]          retoc to-legacy|to-zen ...          UnrealLocres export|import|merge
l10n_ws.py init DIR --engine unreal|ue3 ... | snapshot | build [--list|--dry-run|--only S|--from S] | check | status --write | sync
```
