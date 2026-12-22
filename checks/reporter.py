OK = "[OK]  "
WARN = "[WARN]"
ERR = "[FAIL]"


class CheckReporter:
    def __init__(self) -> None:
        self.errors = 0
        self.warnings = 0

    def log(self, level: str, title: str, detail: str = "") -> None:
        if level == ERR:
            self.errors += 1
        elif level == WARN:
            self.warnings += 1
        suffix = f" — {detail}" if detail else ""
        print(f"  {level} {title}{suffix}")
