"""Run the assignment checks in order and create a factual Markdown report."""

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = [
    (
        "black",
        [
            "-m",
            "black",
            "--check",
            "--diff",
            "src",
            "tests",
            "scripts",
            "vulture_whitelist.py",
        ],
    ),
    ("flake8", ["-m", "flake8", "src", "--extend-ignore=CCR001"]),
    (
        "cognitive",
        ["-m", "flake8", "src", "--select=CCR001", "--max-cognitive-complexity=7"],
    ),
    ("pyrefly", ["-m", "pyrefly", "check"]),
    ("vulture", ["-m", "vulture", "src", "vulture_whitelist.py"]),
    ("bandit", ["-m", "bandit", "-r", "src"]),
    ("pytest", ["-m", "pytest", "-q"]),
    ("vulture-tests", ["-m", "vulture", "src", "tests", "vulture_whitelist.py"]),
]


def execution_environment():
    env = os.environ.copy()
    # Homebrew Java is not necessarily registered with macOS /usr/bin/java.
    candidates = [Path(env.get("JAVA_HOME", "/nonexistent")) / "bin"]
    if sys.platform == "darwin":
        candidates.append(Path("/opt/homebrew/opt/openjdk@17/bin"))
    for candidate in candidates:
        if (candidate / "java").is_file():
            env["PATH"] = str(candidate) + os.pathsep + env.get("PATH", "")
            break
    env["NO_COLOR"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def code_block(value):
    # A longer fence also safely handles backticks present in analyser output.
    fence = "`" * max(
        3, max((len(s) for s in value.split() if set(s) == {"`"}), default=0) + 1
    )
    return f"{fence}text\n{value.rstrip()}\n{fence}"


def write_report(output, results, environment):
    success = len(results) == 9 and all(item["exit_code"] == 0 for item in results)
    status = "PASS" if success else "FAIL / INCOMPLETE"
    lines = [
        "# Фактический отчёт: статический анализ и тесты",
        "",
        f"Итог: **{status}**.",
        f"Запуск: {environment['timestamp_utc']} (UTC).",
        f"Среда: {environment['origin']}; Python {platform.python_version()}; "
        f"{platform.platform()}.",
        "",
        "| № | Проверка | Код возврата |",
        "| --- | --- | --- |",
    ]
    for i, item in enumerate(results, 1):
        lines.append(f"| {i} | {item['name']} | {item['exit_code']} |")
    lines.extend(
        [
            "",
            "## Версии инструментов",
            "",
            code_block(json.dumps(environment["versions"], indent=2)),
        ]
    )
    for item in results:
        lines.extend(
            [
                "",
                f"## {item['name']}",
                "",
                f"Команда: `{item['command']}`",
                "",
                code_block((output / item["log"]).read_text()),
            ]
        )
    audit = output / "tests-audit.md"
    if (
        any(item["name"] == "bandit-tests-review" for item in results)
        and audit.exists()
    ):
        lines.extend(["", audit.read_text().replace("# ", "## ", 1)])
    (output / "report.md").write_text("\n".join(lines) + "\n")
    (output / "results.json").write_text(
        json.dumps(
            {"status": status, "environment": environment, "checks": results},
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("reports/local"))
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    versions = {
        name: importlib.metadata.version(name)
        for name in (
            "black",
            "flake8",
            "flake8-cognitive-complexity",
            "pyrefly",
            "vulture",
            "bandit",
            "pytest",
            "requests",
            "types-requests",
        )
    }
    environment = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "origin": (
            "GitHub Actions" if os.getenv("GITHUB_ACTIONS") == "true" else "local"
        ),
        "python": sys.version,
        "versions": versions,
        "source_sha256": {
            str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for folder in ("src", "tests", "scripts")
            for path in sorted((ROOT / folder).rglob("*.py"))
        },
    }
    env = execution_environment()
    results = []
    checks = CHECKS + [
        ("bandit-tests-review", ["scripts/review_tests.py", "--output", str(output)])
    ]
    for name, arguments in checks:
        print(f"[{len(results) + 1}/{len(checks)}] {name}", flush=True)
        try:
            process = subprocess.run(
                [sys.executable, *arguments],
                cwd=ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=180,
            )
            log, returncode = process.stdout, process.returncode
        except subprocess.TimeoutExpired as error:
            value = error.stdout or b""
            log = value.decode(errors="replace") if isinstance(value, bytes) else value
            log += "\nTIMEOUT: check did not finish in 180 seconds\n"
            returncode = 124
        log_name = name + ".log"
        (output / log_name).write_text(log)
        item = {
            "name": name,
            "command": shlex.join(["python", *arguments]),
            "exit_code": returncode,
            "log": log_name,
        }
        results.append(item)
        print(log, end="" if log.endswith("\n") else "\n", flush=True)
        print(f"Exit code: {returncode}", flush=True)
        write_report(output, results, environment)
        if returncode != 0:
            return returncode
    print(f"Report: {output / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
