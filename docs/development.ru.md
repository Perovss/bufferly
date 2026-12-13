# Разработка и тестирование

**Русский** · [English](development.md) · [Назад к README](../README.ru.md)

Здесь описаны тесты, CI и состав проекта. Зависимости и локальная установка —
в [install.ru.md](install.ru.md).

## Тесты и CI

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
```

Тесты запускают Qt в режиме `offscreen` и не трогают настоящую папку
конфигурации: состояние, поиск, языки, скриншоты, импорт и возврат вкладок
проверяются на временном каталоге. GitHub Actions прогоняет тесты и линтер на
каждый пуш и pull request (`.github/workflows/tests.yml`), а сборка бинарников
дополнительно сверяет `APP_VERSION` с тегом `v*`.

## Файлы проекта

- `devops-notepad.py` — приложение;
- `i18n.py` — переводы интерфейса и определение локали;
- `docs/` — подробные руководства: установка, использование, инструменты,
  данные и разработка;
- `requirements.txt` — Python-зависимости;
- `requirements-dev.txt` — pytest и ruff для тестов;
- `tests/` — автотесты основной логики;
- `install.sh` — установка на Linux/macOS;
- `install.ps1` — установка на Windows;
- `build.sh`, `build.ps1` — сборка бинарников;
- `assets/` — иконки и их генератор;
- `.github/workflows/build.yml` — сборка бинарников в GitHub Actions;
- `.github/workflows/tests.yml` — тесты и линтер;
- `devops-notepad.desktop` — ярлык для Linux.

## Документация

- [install.ru.md](install.ru.md) — установка, бинарники, зависимости;
- [usage.ru.md](usage.ru.md) — горячие клавиши, поиск, скриншоты, Markdown,
  язык интерфейса;
- [tools.ru.md](tools.ru.md) — все команды меню «Инструменты» подробно (есть
  [английская версия](tools.md));
- [data.ru.md](data.ru.md) — хранение данных, снимки, шифрование;
- `development.ru.md` — этот файл.
