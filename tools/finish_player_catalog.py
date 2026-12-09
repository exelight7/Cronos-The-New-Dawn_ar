"""Add the game's loose credits text and produce player-only reading copies."""
from collections import Counter
import csv
import hashlib
import json
import unicodedata
import zipfile

from extract_all_texts import ROOT, write_csv


def main():
    project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
    version = project["game"]["version"]
    out = ROOT / "02_extracted" / version / "player_texts"
    csv.field_size_limit(64 * 1024 * 1024)
    with (out / "all_player_texts.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        rows = [row for row in reader if not row["id"].startswith("loose_game_text|")]
    relative = "Cronos/Content/Movies/CREDITS CRONOS.txt"
    original = ROOT / "01_original" / version / relative
    content = original.read_bytes()
    source = content.decode("utf-8-sig")
    legal = dict.fromkeys(fields, "")
    legal.update(id="loose_game_text|" + relative, category="credits", source=source,
                 origin="Game credits text file", asset=relative)
    rows.append(legal)
    (out / "credits_art_and_licenses.txt").write_bytes(content)

    def export(name, selection):
        write_csv(out / (name + ".csv"), fields, [tuple(row.get(field, "") for field in fields) for row in selection])
        (out / (name + ".txt")).write_text(
            "\n\n".join(f"[{row['id']}]\n{row['source']}" for row in selection) + "\n", encoding="utf-8-sig", newline="")
        (out / (name + "_only.txt")).write_text(
            "\n\n".join(row["source"] for row in selection) + "\n", encoding="utf-8-sig", newline="")

    export("all_player_texts", rows)
    dialogue = [row for row in rows if row["category"] == "dialogue"]
    menu = [row for row in rows if row["category"] in ("main_menu", "settings_and_controls")]
    credits = [row for row in rows if row["category"] == "credits"]
    short = [row for row in rows if len(row["source"]) <= 4]
    for name, group in [("all_dialogue", dialogue), ("main_menu_and_settings", menu),
                        ("credits", credits), ("single_characters_and_short_labels", short)]:
        export(name, group)
    chars = Counter(char for row in rows for char in row["source"])
    write_csv(out / "character_inventory.csv", ["character", "codepoint", "unicode_name", "occurrences"],
              [(char, f"U+{ord(char):04X}", unicodedata.name(char, "CONTROL"), str(count)) for char, count in sorted(chars.items())])
    with (out / "characters.txt").open("w", encoding="utf-8-sig") as stream:
        for char in sorted(chars):
            stream.write(f"U+{ord(char):04X}\t{repr(char)}\t{unicodedata.name(char, 'CONTROL')}\n")
    incoming = ROOT / "03_translation/incoming" / version / "credits_legal.csv"
    data = write_csv(incoming, fields, [tuple(legal.get(field, "") for field in fields)])
    working = ROOT / "03_translation/tables/credits_legal.csv"
    if not working.exists():
        working.write_bytes(data)
    base_report = json.loads((ROOT / "08_qa/audit/player_text_extraction.json").read_text(encoding="utf-8"))
    report = {"player_text_rows": len(rows), "dialogue_rows": len(dialogue), "main_menu_and_settings_rows": len(menu),
              "credits_rows": len(credits), "short_labels_up_to_four_characters": len(short),
              "single_character_rows": sum(len(row["source"]) == 1 for row in rows),
              "unique_characters": len(chars), "typed_assets_scanned": base_report["assets_scanned_for_typed_text"],
              "additional_asset_rows": base_report["additional_asset_rows"],
              "all_targets_empty": all(row["target"] == "" for row in rows),
              "english_engine_resource_dump_included": False,
              "credits_source_sha256": hashlib.sha256(content).hexdigest(),
              "combined_csv_sha256": hashlib.sha256((out / "all_player_texts.csv").read_bytes()).hexdigest(),
              "categories": dict(Counter(row["category"] for row in rows)),
              "notes": ["No minimum character/word length. Single characters, symbols, markup and whitespace retained.",
                        "Literal stored UI defaults and packaged unused dialogue alternatives are retained; no claim of runtime reachability.",
                        "Images/video text and speech without stored text require OCR/transcription and are outside this text-resource catalog."]}
    if not report["all_targets_empty"]:
        raise ValueError("Unexpected translation content")
    (ROOT / "08_qa/audit/player_text_delivery.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "README.txt").write_text(
        "نصوص اللعبة — بدون ترجمة\n\n"
        "all_player_texts_only.txt: كل النصوص للقراءة، بدون مفاتيح أو أسماء ملفات.\n"
        "all_player_texts.csv: النصوص مع مفاتيحها ومصادرها، وtarget فارغ.\n"
        "all_dialogue_only.txt: الحوارات والخيارات والمقاطع المخزنة.\n"
        "main_menu_and_settings_only.txt: القائمة الرئيسية والإعدادات.\n"
        "credits_only.txt: أسماء فريق العمل والعناوين ونص الاعتمادات.\n"
        "single_characters_and_short_labels_only.txt: الحروف والرموز والكلمات القصيرة.\n"
        "character_inventory.csv: كل محرف موجود بالنصوص وعدد مرات ظهوره.\n\n"
        "تشمل النصوص قيمًا افتراضية ومقاطع بديلة مخزنة قد لا تُستخدم أثناء اللعب.\n",
        encoding="utf-8-sig")
    bundle = out / "Cronos_Game_Texts_Only.zip"
    included = ["README.txt", "all_player_texts.csv", "all_player_texts_only.txt",
                "all_dialogue.csv", "all_dialogue_only.txt", "main_menu_and_settings.csv",
                "main_menu_and_settings_only.txt", "credits.csv", "credits_only.txt",
                "credits_art_and_licenses.txt", "single_characters_and_short_labels.csv",
                "single_characters_and_short_labels_only.txt", "character_inventory.csv", "characters.txt"]
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as archive:
        for filename in included:
            archive.write(out / filename, filename)
    with zipfile.ZipFile(bundle) as archive:
        if archive.testzip() is not None or archive.namelist() != included:
            raise ValueError("Delivery ZIP verification failed")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
