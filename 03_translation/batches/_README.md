# batches — دفعات الترجمة (مؤلَّف، لا تحذفه)

قواميس {source: target} لكل دفعة، تُطبَّق على `tables/*.csv` بسكربت التطبيق. الجدول يبقى المصدر النهائي؛ هذه الدفعات تسمح بإعادة التطبيق والاستئناف.

- `gameplay/`: فئة `gameplay_and_interface` في `game.csv`.
  - `gp_unique.json`: النصوص الفريدة مرتبة حسب الطول (الفهرس للاستئناف).
  - `gp_tr/bNN.json`: الدفعات المترجمة.
  - `python -X utf8 03_translation/batches/gameplay/gp_apply.py` يطبّق كل الدفعات ويطبع أول فهرس غير مترجم.

- `dialogue/`: الحوار في `dialogue.csv` (2626 سطراً، بلا دمج للمكرر).
  - `dlg_rows.json`: الصفوف بترتيب الجدول مع الفهرس والمفتاح والنص.
  - `dlg_tr/dNN.json`: الدفعات بصيغة `{"Text_XXXX": "ترجمة"}` (المفتاح لا النص).
  - `python -X utf8 03_translation/batches/dialogue/dlg_apply.py` يطبّق ويطبع أول فهرس غير مترجم.
