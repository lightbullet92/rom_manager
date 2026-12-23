from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = BASE_DIR / "frontend" / "scripts"
STYLES_DIR = BASE_DIR / "frontend" / "styles"

# Папки, которые собираются в единые бандлы dist/<name>.js и dist/<name>.css
SCRIPT_BUNDLES = ("drives", "images", "storage", "tasks", "settings", "login", "system")
STYLE_BUNDLES = ("drives", "images", "storage", "tasks", "settings", "login", "system", "modals", "markdown")


def _sort_bundle_files(files: list[Path], bundle_name: str, ext: str) -> list[Path]:
    """
    Сортирует файлы по алфавиту, но базовые модули (*_base.*) ставит в начало,
    а главный файл инициализации (<bundle_name>.js) — в самый конец.
    """
    entry_name = f"{bundle_name}{ext}"

    def sort_key(p: Path) -> tuple[int, str]:
        if p.name == entry_name:
            return (2, p.name.lower())
        if "_base." in p.name:
            return (0, p.name.lower())
        return (1, p.name.lower())

    return sorted(files, key=sort_key)


def build_category(base_dir: Path, bundles: tuple[str, ...], ext: str) -> int:
    dist_dir = base_dir / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    built_count = 0

    for name in bundles:
        src_dir = base_dir / name
        out_file = dist_dir / f"{name}{ext}"
        if not src_dir.exists() or not src_dir.is_dir():
            continue

        raw_files = [f for f in src_dir.glob(f"*{ext}") if f.is_file()]
        ordered_files = _sort_bundle_files(raw_files, name, ext)

        parts: list[str] = [f"/* Auto-generated bundle: {name}{ext} */"]
        for f in ordered_files:
            rel = f.relative_to(BASE_DIR).as_posix()
            content = f.read_text(encoding="utf-8").strip()
            if content:
                parts.append(f"\n/* === {rel} === */\n{content}")

        out_file.write_text("\n".join(parts) + "\n", encoding="utf-8")
        built_count += 1

    return built_count


def main() -> None:
    js_cnt = build_category(SCRIPTS_DIR, SCRIPT_BUNDLES, ".js")
    css_cnt = build_category(STYLES_DIR, STYLE_BUNDLES, ".css")
    print(f"[OK] Сборка фронтенда завершена (JS бандлов: {js_cnt}, CSS бандлов: {css_cnt}).")


if __name__ == "__main__":
    main()
