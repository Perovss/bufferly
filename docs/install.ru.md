# Установка и бинарники

**Русский** · [English](install.md) · [Назад к README](../README.ru.md)

Здесь описаны запуск из исходников, установка на Linux, macOS и Windows,
готовые бинарники, самостоятельная сборка и зависимости.

- [Требования](#требования)
- [Быстрый запуск](#быстрый-запуск)
- [Установка](#установка)
- [Готовые бинарники](#готовые-бинарники)
- [Собрать самому](#собрать-самому)
- [Подписи и предупреждения](#подписи-и-предупреждения)
- [Зависимости](#зависимости)

## Требования

- Python 3.9 или новее.
- Linux, Windows или macOS.
- На Ubuntu/Debian для Qt могут понадобиться системные пакеты; см.
  [Зависимости](#зависимости).

## Быстрый запуск

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python devops-notepad.py
```

**Windows (PowerShell):**

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python devops-notepad.py
```

## Установка

### Linux / macOS

```bash
chmod +x install.sh
./install.sh             # запускатор + ярлык в меню (Linux) или .app (macOS)
./install.sh --autostart # плюс запуск вместе с сессией
./install.sh --hotkey    # плюс горячая клавиша Ctrl+Alt+N (Linux/GNOME)
```

Ключи можно объединять: `./install.sh --autostart --hotkey`.
Установка идёт в домашний каталог, `sudo` не нужен. Скрипт создаёт отдельное
виртуальное окружение, чтобы не трогать системный Python.

### Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

С ключом автозагрузки:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Autostart
```

Скрипт создаёт виртуальное окружение в `%LOCALAPPDATA%\Bufferly`, ярлык в меню
«Пуск» и, при желании, в автозагрузке.

## Готовые бинарники

Приложение можно собрать в бинарник через PyInstaller — тогда Python на машине
не нужен.

### Скачать

GitHub Actions собирает Linux, Windows и macOS при пуше тега `v*` (например,
`v2.3.0`) или вручную: вкладка **Actions → Build binaries → Run workflow**.
Файлы лежат в артефактах запуска, а для тега — в GitHub Release.

- `...-onedir.tar.gz` / `.zip` — папка с приложением, быстрый старт
  (рекомендуется);
- `...-onefile...` / `.exe` — один файл, при запуске распаковывается во
  временную папку и стартует чуть дольше;
- на macOS в обоих архивах лежит `.app`.

Длинные строки переносятся по ширине окна во всех вкладках; перенос можно
отключить в меню **Настройки → Перенос строк** — настройка сохраняется между
запусками.

Linux-бинарник рассчитан на glibc 2.35+ (Ubuntu 22.04 и новее) — это требование
самого PySide6. macOS-сборка в CI — Apple Silicon (`arm64`); для Intel соберите
на Intel-маке или добавьте `macos-15-intel` в матрицу workflow.

## Собрать самому

Linux/macOS:

```bash
./build.sh
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

Скрипты создают окружение `.build-venv`, ставят PyInstaller и складывают
результат в `dist/`. Windows-бинарник собирается только на Windows, macOS —
только на macOS. Готовый бинарник можно проверить командой
`Bufferly --check` (код возврата `0` — всё на месте).

## Подписи и предупреждения

- Windows SmartScreen может предупредить, если бинарник не подписан.
- macOS Gatekeeper: для неподписанного `.app` — правый клик → «Открыть» либо
  `xattr -dr com.apple.quarantine Bufferly.app`.
- Linux: нужны те же системные библиотеки, что и для pip-версии
  (`libxcb-cursor0` и т.п.).

## Зависимости

```bash
pip install -r requirements.txt
```

- **PySide6** — кроссплатформенный интерфейс (Qt 6);
- **Pygments** — подсветка синтаксиса;
- **markdown** — предпросмотр Markdown;
- **PyYAML** — форматирование и проверка YAML, конвертация YAML ↔ JSON;
- **cryptography** — шифрование вкладок паролем (необязательно во время
  работы: без него остальное приложение работает, а действия шифрования
  отключены).

Для сборки бинарников дополнительно нужен **PyInstaller** — его автоматически
ставят `build.sh` и `build.ps1`.

На Ubuntu/Debian для Qt может понадобиться:

```bash
sudo apt install python3-venv libxcb-cursor0 libxkbcommon-x11-0 libegl1
```

Если при запуске на Linux появляется ошибка `Could not load the Qt platform
plugin "xcb"`, установите пакеты выше. На Wayland при проблемах с окном можно
запустить так:

```bash
QT_QPA_PLATFORM=xcb python devops-notepad.py
```
