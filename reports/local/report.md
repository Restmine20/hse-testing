# Фактический отчёт: статический анализ и тесты

Итог: **PASS**.
Запуск: 2026-12-13T13:52:26.707616+00:00 (UTC).
Среда: local; Python 3.12.15; macOS-26.4-arm64-arm-64bit.

| № | Проверка | Код возврата |
| --- | --- | --- |
| 1 | black | 0 |
| 2 | flake8 | 0 |
| 3 | cognitive | 0 |
| 4 | pyrefly | 0 |
| 5 | vulture | 0 |
| 6 | bandit | 0 |
| 7 | pytest | 0 |
| 8 | vulture-tests | 0 |
| 9 | bandit-tests-review | 0 |

## Версии инструментов

```text
{
  "black": "26.12.0",
  "flake8": "7.5.0",
  "flake8-cognitive-complexity": "0.1.0",
  "pyrefly": "1.5.3",
  "vulture": "2.16",
  "bandit": "1.9.4",
  "pytest": "8.1.1",
  "requests": "2.32.5",
  "types-requests": "2.33.0.20261030"
}
```

## black

Команда: `python -m black --check --diff src tests scripts vulture_whitelist.py`

```text
All done! ✨ 🍰 ✨
24 files would be left unchanged.
```

## flake8

Команда: `python -m flake8 src --extend-ignore=CCR001`

```text

```

## cognitive

Команда: `python -m flake8 src --select=CCR001 --max-cognitive-complexity=7`

```text

```

## pyrefly

Команда: `python -m pyrefly check`

```text
 INFO Checking project configured at `/Users/ivankovalev/hse/окит/Task 6/pyrefly.toml`
 INFO 0 errors
```

## vulture

Команда: `python -m vulture src vulture_whitelist.py`

```text

```

## bandit

Команда: `python -m bandit -r src`

```text
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: None
[main]	INFO	running on Python 3.12.15
Run started:2026-12-13 13:52:27.774957+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 536
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
Files skipped (0):
```

## pytest

Команда: `python -m pytest -q`

```text
........................................................................ [ 57%]
.....................................................                    [100%]
125 passed in 1.38s
```

## vulture-tests

Команда: `python -m vulture src tests vulture_whitelist.py`

```text

```

## bandit-tests-review

Команда: `python scripts/review_tests.py --output '/Users/ivankovalev/hse/окит/Task 6/reports/local'`

```text
Raw Bandit exit code: 1
Findings by rule: {'B101': 177, 'B105': 34, 'B404': 1, 'B603': 1}
Reviewed: 213; unexpected: 0
Full raw output: /Users/ivankovalev/hse/окит/Task 6/reports/local/bandit-tests.json
```

## Аудит tests/ с Bandit

Код сканера: **1**. Замечаний: **213**. Без обоснования: **0**.

| Правило | Количество | Обоснование |
| --- | --- | --- |
| B101 | 177 | Проверки pytest через assert |
| B105 | 34 | Открытые тестовые пароли из разрешённого списка |
| B404 | 1 | Импорт subprocess для комплектного Java-сервера |
| B603 | 1 | Фиксированная команда Java без shell; SHA-256 фикстуры проверен |

Все места обнаружения: [bandit-tests.json](bandit-tests.json).
Фильтры и подавления правил не применяются. Неизвестные замечания, значения паролей и изменения проверенной фикстуры блокируют проверку.

