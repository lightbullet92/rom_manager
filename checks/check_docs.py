import json
from backend.core.config import BASE_DIR
from checks.reporter import ERR, OK, WARN, CheckReporter

def check_documentation_and_dicts(rep: CheckReporter) -> None:
    doc_files = (
        "README.md",
        "README.en.md",
        "INSTRUCTIONS.md",
        "INSTRUCTIONS.en.md",
        "ARCHITECTURE.md",
        "ARCHITECTURE.en.md",
        "gen_arch.py",
    )
    for doc_file in doc_files:
        if (BASE_DIR / doc_file).exists():
            rep.log(OK, f"Файл {doc_file}", "на месте")
        else:
            rep.log(WARN, f"Файл {doc_file}", "отсутствует")

    dicts_root = BASE_DIR / "installer" / "arch_dicts"
    for lang in ("ru", "en"):
        lang_dir = dicts_root / lang
        if not lang_dir.exists() or not lang_dir.is_dir():
            rep.log(WARN, f"Словари installer/arch_dicts/{lang}/", "директория отсутствует")
            continue

        json_files = sorted(lang_dir.glob("*.json"))
        if not json_files:
            rep.log(WARN, f"Словари installer/arch_dicts/{lang}/", "JSON-файлы не найдены")
            continue

        total_entries = 0
        has_error = False
        for jf in json_files:
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    total_entries += len(data)
                else:
                    rep.log(ERR, f"Словарь {jf.relative_to(BASE_DIR)}", "ожидался JSON-объект")
                    has_error = True
            except (json.JSONDecodeError, OSError) as e:
                rep.log(ERR, f"Словарь {jf.relative_to(BASE_DIR)}", f"ошибка чтения JSON: {e}")
                has_error = True

        if not has_error:
            rep.log(
                OK,
                f"Словари installer/arch_dicts/{lang}/",
                f"валидный JSON ({len(json_files)} файлов, {total_entries} записей)",
            )
