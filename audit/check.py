"""Run mandatory checks in order. Collect comparison data separately."""
import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report.md"
CHECKS = [
    "black --check --diff src",
    "flake8 src --extend-ignore=CCR001",
    "flake8 src --max-cognitive-complexity=7 --select=CCR001",
    "pyrefly check",
    "vulture src vulture_whitelist.py",
    "bandit -r src",
]


def log(text):
    print(text, flush=True)
    with REPORT.open("a", encoding="utf-8") as file:
        print(text, file=file)


def run(command, cwd=ROOT):
    result = subprocess.run(
        shlex.split(command), cwd=cwd, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
    )
    log(f"### `{command}` · exit {result.returncode}\n\n````text\n{result.stdout}\n````\n")
    return result.returncode


def main():
    REPORT.write_text("# Статический анализ и тесты\n\n", encoding="utf-8")
    log("Коммит " + os.getenv("GITHUB_SHA", "локальный запуск"))
    log("## После исправлений")
    status = 0
    for command in [*CHECKS, "python -m pytest -q"]:
        code = run(command)
        if code:
            status = code
            log("Обязательная цепочка остановлена на ошибке.")
            break
    log("## Отдельная диагностика тестов")
    for command, finding in [("vulture tests", 3), ("bandit -r tests", 1)]:
        code = run(command)
        if code not in (0, finding):
            status = status or code
    log("## До исправлений · исходный src из архива")
    with tempfile.TemporaryDirectory() as tmp:
        with ZipFile(ROOT / "audit/original.zip") as archive:
            archive.extractall(tmp)
        shutil.copy(ROOT / "pyrefly.toml", tmp)
        for command in CHECKS:
            run(command.replace(" vulture_whitelist.py", ""), tmp)
    log("## Версии")
    versions = run("python -m pip freeze")
    log(f"**Итоговый код обязательного запуска и диагностики** {status or versions}")
    return status or versions


if __name__ == "__main__":
    raise SystemExit(main())
