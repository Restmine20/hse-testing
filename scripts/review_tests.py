"""Run an unfiltered Bandit audit and check its narrowly documented test findings."""

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def reason_for(issue, policy):
    path = Path(issue["filename"]).as_posix().removeprefix("./")
    rule = issue["test_id"]
    if not path.startswith("tests/"):
        return None
    if rule == "B101":
        return (
            "pytest assertion; test validation is deliberately implemented with assert"
        )
    if rule == "B105" and path in policy["dummy_password_files"]:
        for value in policy["dummy_password_values"]:
            if issue["issue_text"] == f"Possible hardcoded password: '{value}'":
                return (
                    "public dummy credential for mocks or disposable "
                    "local test accounts"
                )
    reviewed = policy["reviewed_files"].get(path)
    if reviewed and rule in reviewed["rules"]:
        digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if digest == reviewed["sha256"]:
            return reviewed["rules"][rule]
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    raw_path = output / "bandit-tests.json"
    command = [sys.executable, "-m", "bandit", "-r", "tests", "-f", "json"]
    process = subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, timeout=120
    )
    raw_path.write_text(process.stdout)
    (output / "bandit-tests.stderr.log").write_text(process.stderr)
    if process.returncode not in (0, 1):
        print(process.stderr)
        return process.returncode
    data = json.loads(process.stdout)
    if data["errors"]:
        print("Bandit could not analyse files:", data["errors"])
        return 2
    policy = json.loads((ROOT / "bandit-tests-review.json").read_text())
    findings = data["results"]
    unexpected = []
    counts = Counter(issue["test_id"] for issue in findings)
    notes = {
        "B101": "Проверки pytest через assert",
        "B105": "Открытые тестовые пароли из разрешённого списка",
        "B404": "Импорт subprocess для комплектного Java-сервера",
        "B603": "Фиксированная команда Java без shell; SHA-256 фикстуры проверен",
    }
    for issue in findings:
        if reason_for(issue, policy) is None:
            unexpected.append(issue)
    lines = [
        "# Аудит tests/ с Bandit",
        "",
        f"Код сканера: **{process.returncode}**. Замечаний: **{len(findings)}**. "
        f"Без обоснования: **{len(unexpected)}**.",
        "",
        "| Правило | Количество | Обоснование |",
        "| --- | --- | --- |",
    ]
    for rule, count in sorted(counts.items()):
        lines.append(f"| {rule} | {count} | {notes.get(rule, 'Требует разбора')} |")
    lines.extend(
        [
            "",
            "Все места обнаружения: [bandit-tests.json](bandit-tests.json).",
            "Фильтры и подавления правил не применяются. Неизвестные замечания, "
            "значения паролей и изменения проверенной фикстуры блокируют проверку.",
        ]
    )
    if unexpected:
        lines.extend(["", "## Требуют разбора", ""])
        for issue in unexpected:
            lines.append(
                f"- {issue['filename']}:{issue['line_number']}: {issue['test_id']}"
            )
    (output / "tests-audit.md").write_text("\n".join(lines) + "\n")
    print(f"Raw Bandit exit code: {process.returncode}")
    print(
        "Findings by rule:",
        dict(sorted(Counter(i["test_id"] for i in findings).items())),
    )
    print(f"Reviewed: {len(findings) - len(unexpected)}; unexpected: {len(unexpected)}")
    print(f"Full raw output: {raw_path}")
    return 1 if unexpected else 0


if __name__ == "__main__":
    raise SystemExit(main())
