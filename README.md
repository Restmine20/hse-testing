# Task 6: статический анализ и CI

Проект: https://github.com/Restmine20/hse-testing

## Проверка

Требуются Python 3.12 и Java 17+.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python scripts/run_checks.py --output reports/local
```

Порядок: black → flake8 → когнитивная сложность → pyrefly → vulture → bandit →
pytest. Затем выполняется дополнительный анализ tests/. Все шесть обязательных
проверок проходят; pytest: **125 passed**.

Системные тесты запускают комплектный Java-сервер на порту 7000 и завершают его
после проверки. База и лог размещаются во временной папке. Java должна быть
доступна в PATH или через JAVA_HOME; на macOS учитывается Homebrew Java 17.

## Отчёты

- [Аналитическая часть](reports/analysis.md): замечания, решения и настройки.
- [Фактическая часть локальной проверки](reports/local/report.md): команды и вывод.
- [Дополнительный аудит tests/](reports/local/tests-audit.md).
- [Исходные данные для сравнения](reports/before/README.md).

GitHub Actions настроен в .github/workflows/static-analysis.yml на push и
pull_request. Отчёт публикуется в Job Summary и artifact static-analysis-report.
Файл report.md из этого artifact является фактической частью для сдачи.
