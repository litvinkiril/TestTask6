# Домашнее задание 6 · Статический анализ и CI

[Запуски GitHub Actions](https://github.com/litvinkiril/TestTask6/actions) · [Аналитическая часть](ANALYSIS.md)

Локальный запуск из корня проекта требует Python 3.12, JDK 21 и свободный порт 7000.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-ci.txt
python audit/check.py
```

Сценарий записывает вывод в report.md и возвращает ненулевой код при сбое обязательной проверки. Для исправления форматирования вручную запустите `black src` и повторите весь сценарий. Системная фикстура сама запускает Java из server/. Не задавайте SERVER_URL при локальном тестировании.

После push откройте Actions → Static analysis → нужный запуск. В Summary виден вывод, а в Artifacts → static-analysis находятся обе части отчёта. Для сдачи используйте отчёт успешного запуска для той же версии кода.
