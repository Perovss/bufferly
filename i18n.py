"""Interface translations for Bufferly.

English strings are the source language in the code; catalogs translate them
into other languages. If a translation is missing, the user sees the English
source instead of an empty label.

The default language is English. On first launch the app detects the language
from the system locale and asks the user to confirm it.
"""

import os
import sys

DEFAULT_LANGUAGE = "en"

# (code, native name, English name)
LANGUAGES = [
    ("en", "English", "English"),
    ("ru", "Русский", "Russian"),
    ("es", "Español", "Spanish"),
    ("de", "Deutsch", "German"),
    ("fr", "Français", "French"),
    ("zh", "简体中文", "Simplified Chinese"),
]
LANGUAGE_CODES = [code for code, _, _ in LANGUAGES]

CURRENT_LANGUAGE = DEFAULT_LANGUAGE


def language_name(code):
    """Native name of the language."""
    for lang_code, native, _english in LANGUAGES:
        if lang_code == code:
            return native
    return code


def language_label(code):
    """Menu label: "Русский (Russian)"."""
    for lang_code, native, english in LANGUAGES:
        if lang_code == code:
            return native if native == english else f"{native} ({english})"
    return code


def set_language(code):
    """Switch the interface language (takes effect after restart)."""
    global CURRENT_LANGUAGE
    CURRENT_LANGUAGE = code if code in LANGUAGE_CODES else DEFAULT_LANGUAGE
    return CURRENT_LANGUAGE


def get_language():
    return CURRENT_LANGUAGE


def _locale_candidates():
    """Locale names from the environment and Qt, most reliable first."""
    candidates = []
    try:
        from PySide6.QtCore import QLocale

        candidates.append(QLocale.system().name())
    except Exception:
        pass
    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(variable)
        if value:
            candidates.extend(value.split(":"))
    try:
        import locale

        detected = locale.getlocale()[0]
        if detected:
            candidates.append(detected)
    except Exception:
        pass
    return candidates


def detect_system_language():
    """Language from the user's region/locale; English by default."""
    for raw in _locale_candidates():
        value = str(raw).strip()
        if not value:
            continue
        # ru_RU.UTF-8, ru-RU, Russian_Russia: only the language matters.
        value = value.split(".")[0].split("@")[0].replace("-", "_")
        base = value.split("_")[0].lower()
        if base in LANGUAGE_CODES:
            return base
        if base in ("c", "posix"):
            continue
    return DEFAULT_LANGUAGE


def tr(text):
    """Translate an English source string into the current language."""
    if not text or CURRENT_LANGUAGE == "en":
        return text
    catalog = CATALOGS.get(CURRENT_LANGUAGE)
    if catalog:
        translated = catalog.get(text)
        if translated:
            return translated
    return text


def trf(template, **values):
    """Translate a template with {placeholders} and substitute the values."""
    translated = tr(template)
    try:
        return translated.format(**values)
    except (KeyError, IndexError, ValueError):
        return translated


# ------------------------------------------------------------------ catalogs

# Keys are the English strings used in devops-notepad.py.

RU = {
    'Text (*.txt);;Markdown (*.md);;YAML (*.yaml);;JSON (*.json);;All files (*)':
        'Текст (*.txt);;Markdown (*.md);;YAML (*.yaml);;JSON (*.json);;Все файлы (*)',
    'Configuration: {path}': 'Конфигурация: {path}',
    'The notes file was corrupted — a backup has been created':
        'Файл заметок был повреждён — создана резервная копия',
    'Corrupted notes file': 'Повреждённый файл заметок',
    'New': 'Новая',
    'New tab (Ctrl+N)': 'Новая вкладка (Ctrl+N)',
    'Save': 'Сохранить',
    'Save now (Ctrl+S)': 'Сохранить сейчас (Ctrl+S)',
    'Copy': 'Копировать',
    'Copy tab text (Ctrl+Shift+C)': 'Скопировать текст вкладки (Ctrl+Shift+C)',
    'Search': 'Поиск',
    'Find and replace text (Ctrl+F)': 'Найти и заменить текст (Ctrl+F)',
    'Detect language': 'Определить язык',
    'Detect language from content': 'Определить язык по содержимому',
    'Markdown formatting': 'Форматирование Markdown',
    'Preview': 'Просмотр',
    'Markdown preview (Ctrl+M)': 'Предпросмотр Markdown (Ctrl+M)',
    'Always on top': 'Поверх окон',
    'Window always on top (sticky)': 'Окно поверх всех (стикер)',
    'Tab name (F2)': 'Название вкладки (F2)',
    'Syntax highlighting': 'Подсветка синтаксиса',
    'App theme': 'Тема приложения',
    'System': 'Системная',
    'Light': 'Светлая',
    'Dark': 'Тёмная',
    'Editor font size (Ctrl+wheel, Ctrl+±)': 'Размер шрифта редактора (Ctrl+колесо, Ctrl+±)',
    'Background opacity: 30–100% (text stays opaque)':
        'Прозрачность фона: 30–100% (текст остаётся непрозрачным)',
    'Done': 'Готово',
    'Text fragment or regex': 'Фрагмент текста или regex',
    'Ctrl+F — open search, Enter — find next': 'Ctrl+F — открыть поиск, Enter — найти дальше',
    'New text': 'Новый текст',
    'Find': 'Найти',
    'Replace': 'Заменить',
    'Replace all': 'Заменить всё',
    'Close': 'Закрыть',
    'Case sensitive': 'С учётом регистра',
    'Whole word': 'Только слово',
    'Regular expression: .*  \\d+  ^start  end$':
        'Регулярное выражение: .*  \\d+  ^начало  конец$',
    'In all tabs': 'Во всех вкладках',
    'Double-click jumps to the match; Esc closes the panel':
        'Двойной клик переходит к совпадению; Esc закрывает панель',
    'Matches replaced: {count}': 'Заменено совпадений: {count}',
    'File': 'Файл',
    'Open file…': 'Открыть файл…',
    'Open a text file or image in a new tab':
        'Открыть текстовый файл или картинку в новой вкладке',
    'Save to file…': 'Сохранить в файл…',
    'Save the current buffer to a regular file': 'Сохранить текущий буфер в обычный файл',
    'Screenshots': 'Скриншоты',
    'Add screenshot…': 'Добавить скриншот…',
    'Paste from clipboard': 'Вставить из буфера',
    'Take window screenshot': 'Сделать скриншот окна',
    'Copy screenshot to clipboard': 'Копировать скриншот в буфер',
    'Next screenshot': 'Следующий скриншот',
    'Previous screenshot': 'Предыдущий скриншот',
    'Remove screenshot': 'Убрать скриншот',
    'Clear screenshots in bulk…': 'Очистить скриншоты группой…',
    'Clear all screenshots…': 'Очистить все скриншоты…',
    'Quit': 'Выход',
    'Edit': 'Правка',
    'Find and replace…': 'Найти и заменить…',
    'Open the find and replace panel': 'Открыть панель поиска и замены',
    'Find next': 'Найти далее',
    'Find previous': 'Найти ранее',
    'Tab': 'Вкладка',
    'Rename': 'Переименовать',
    'Tab color…': 'Цвет вкладки…',
    'Close tab': 'Закрыть вкладку',
    'Reopen closed tab': 'Вернуть закрытую вкладку',
    'Open the last closed tab': 'Открыть последнюю закрытую вкладку',
    'Previous tab': 'Предыдущая вкладка',
    'Next tab': 'Следующая вкладка',
    'View': 'Вид',
    'Word wrap': 'Перенос строк',
    'Wrap long lines to the window width': 'Переносить длинные строки по ширине окна',
    'Text + screenshot': 'Текст + скриншот',
    'Split screen: note and screenshot': 'Разделить экран: заметка и скриншот',
    'Two buffers side by side': 'Два буфера рядом',
    'Split screen: two different buffers side by side': 'Разделить экран: два разных буфера рядом',
    'Move to other pane': 'Переместить в другую панель',
    'Theme': 'Тема',
    'Interface language': 'Язык интерфейса',
    'Increase font': 'Увеличить шрифт',
    'Decrease font': 'Уменьшить шрифт',
    'Reset font size': 'Сбросить размер шрифта',
    'Help': 'Справка',
    'Keyboard shortcuts': 'Горячие клавиши',
    'Open config folder': 'Открыть папку конфигурации',
    'Support the project': 'Поддержать проект',
    'Project website': 'Сайт проекта',
    'About': 'О программе',
    'Background opacity: {value}% (text does not fade)':
        'Прозрачность фона: {value}% (текст не бледнеет)',
    'Buffer': 'Буфер',
    'Right-click — tab color, double-click — rename':
        'Правая кнопка — цвет вкладки, двойной клик — переименовать',
    'Buffer {number}': 'Буфер {number}',
    'Open files': 'Открыть файлы',
    'Save to file': 'Сохранить в файл',
    'Saved to {path}': 'Сохранено в {path}',
    '<b>Files and tabs</b><br>Ctrl+N — new buffer<br>Ctrl+O — open file<br>Ctrl+Shift+S — save to file<br>Ctrl+W — close tab<br>Ctrl+Shift+T — reopen closed tab<br>Ctrl+PgUp / Ctrl+PgDown — previous / next tab<br><br><b>Text</b><br>Ctrl+F — search, Ctrl+H — replace, F3 / Shift+F3 — next / previous<br>Ctrl+Shift+V — paste image from clipboard<br>Ctrl+Alt+C — copy screenshot<br>Ctrl++ / Ctrl+- / Ctrl+0 — font size<br>Ctrl+wheel — change font<br>F1 — this help':
        '<b>Файлы и вкладки</b><br>Ctrl+N — новый буфер<br>Ctrl+O — открыть файл<br>Ctrl+Shift+S — сохранить в файл<br>Ctrl+W — закрыть вкладку<br>Ctrl+Shift+T — вернуть закрытую вкладку<br>Ctrl+PgUp / Ctrl+PgDown — предыдущая / следующая вкладка<br><br><b>Текст</b><br>Ctrl+F — поиск, Ctrl+H — замена, F3 / Shift+F3 — далее / ранее<br>Ctrl+Shift+V — вставить картинку из буфера<br>Ctrl+Alt+C — копировать скриншот<br>Ctrl++ / Ctrl+- / Ctrl+0 — размер шрифта<br>Ctrl+колесо — изменить шрифт<br>F1 — эта справка',
    'Config folder opened: {path}': 'Открыта папка конфигурации: {path}',
    'We detected your language from your region: {language}.\n\nKeep this language?':
        'Мы определили ваш язык по региону: {language}.\n\nОставить этот язык?',
    'Choose language': 'Выбор языка',
    'The interface language will change after a restart.\n\nRestart the app now?':
        'Язык интерфейса изменится после перезапуска.\n\nПерезапустить приложение сейчас?',
    'Buffer 1': 'Буфер 1',
    'Tab color': 'Цвет вкладки',
    'Screenshot added: {count}': 'Скриншот добавлен: {count} шт.',
    'Choose screenshot': 'Выбрать скриншот',
    'Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)':
        'Изображения (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;Все файлы (*)',
    'Screenshot copied to the clipboard — paste it into another app':
        'Скриншот скопирован в буфер обмена — вставьте его в другую программу',
    'Copy screenshot': 'Копировать скриншот',
    'Screenshots removed: {count}': 'Убрано скриншотов: {count} шт.',
    'Clear screenshots in bulk': 'Очистить скриншоты группой',
    'Select the screenshots to remove. Files no longer referenced anywhere will be deleted.':
        'Отметьте скриншоты, которые нужно убрать. Файлы, на которые больше никто не ссылается, будут удалены.',
    'Select all': 'Выбрать все',
    'Deselect all': 'Снять выделение',
    'Clear': 'Очистить',
    'Cancel': 'Отмена',
    'Lines: {lines}    Words: {words}    Characters: {chars}':
        'Строк: {lines}    Слов: {words}    Символов: {chars}',
    'Language selected manually — auto-detection disabled':
        'Язык выбран вручную — автоопределение отключено',
    'Tab text copied to the clipboard': 'Текст вкладки скопирован в буфер обмена',
    '<b>{app}</b> {version}<br><br>Cross-platform tabbed notepad for DevOps.<br>Syntax highlighting, themes, autosave, Markdown preview and formatting.<br><br>Configuration: <code>{config}</code><br><br>Linux · Windows · macOS':
        '<b>{app}</b> {version}<br><br>Кроссплатформенный блокнот с вкладками для DevOps.<br>Подсветка синтаксиса, темы, автосохранение, предпросмотр и форматирование Markdown.<br><br>Конфигурация: <code>{config}</code><br><br>Linux · Windows · macOS',
    'Dependency check: ok': 'Проверка зависимостей: ok',
    'The app is already running.\n\nTwo windows would overwrite the notes file at the same time, so the second instance will not open.':
        'Приложение уже запущено.\n\nДва окна одновременно перезаписывали бы файл заметок, поэтому второй экземпляр не открывается.',
    'Empty document': 'Пустой документ',
    'Name:': 'Название:',
    'Language:': 'Язык:',
    'Theme:': 'Тема:',
    'Font:': 'Шрифт:',
    'Opacity:': 'Прозрачность:',
    'Find:': 'Найти:',
    'Replace:': 'Заменить:',
    'Found: {count}': 'Найдено: {count}',
    'No matches': 'Нет совпадений',
    'No matches to replace': 'Совпадений для замены нет',
    'Replacement done, no more matches': 'Замена выполнена, совпадений больше нет',
    'Bold': 'Полужирный',
    'bold': 'жирный',
    'Italic': 'Курсив',
    'italic': 'курсив',
    'Strikethrough': 'Зачёркнутый',
    'strikethrough': 'зачёркнутый',
    'Heading': 'Заголовок',
    'List': 'Список',
    'Numbered list': 'Нумерованный список',
    'Quote': 'Цитата',
    'Link': 'Ссылка',
    'text': 'текст',
    'Code': 'Код',
    'code': 'код',
    'Code block': 'Блок кода',
    'Horizontal rule': 'Горизонтальная линия',
    'Font size: {size}': 'Размер шрифта: {size}',
    'Unsaved changes…   Line {line}, column {column}':
        'Есть несохранённые изменения…   Строка {line}, столбец {column}',
    'Line {line}, column {column}': 'Строка {line}, столбец {column}',
    'Files opened: {count}': 'Открыто файлов: {count}',
    'Choose the interface language:': 'Выберите язык интерфейса:',
    'No closed tabs to restore': 'Нет закрытых вкладок для восстановления',
    'Restored tab “{title}”': 'Восстановлена вкладка «{title}»',
    'No screenshot': 'Нет скриншота',
    'Screenshot {index}/{total}': 'Скриншот {index}/{total}',
    'File not found: {path}': 'Файл не найден: {path}',
    'Failed to save the screenshot to disk': 'Не удалось сохранить скриншот на диск',
    'Screenshot': 'Скриншот',
    'This tab has no screenshot. Paste or add one first.':
        'У этой вкладки нет скриншота. Сначала вставьте или добавьте его.',
    'Failed to open image:\n{path}': 'Не удалось открыть изображение:\n{path}',
    'The clipboard contains no image.': 'В буфере обмена нет изображения.',
    'Could not detect the screen.': 'Не удалось определить экран.',
    'Failed to take a screenshot.': 'Не удалось сделать скриншот.',
    'Clear all screenshots': 'Очистить все скриншоты',
    'Remove all screenshots ({count}) from this tab? Files no longer referenced anywhere will be deleted.':
        'Убрать все скриншоты ({count} шт.) из этой вкладки? Файлы, на которые больше никто не ссылается, будут удалены.',
    'Markdown preview on': 'Предпросмотр Markdown включён',
    'Markdown preview off': 'Предпросмотр Markdown выключен',
    'Unsaved changes…': 'Есть несохранённые изменения…',
    'Language detected: {language}': 'Язык определён: {language}',
    'Could not detect the language': 'Язык определить не удалось',
    'YAML lexer': 'лексер YAML',
    'Missing: ': 'Не хватает: ',
    'Markdown parse error: {error}': 'Ошибка разбора Markdown: {error}',
    'JSON root is not an object': 'корень JSON не словарь',
    'Failed to read {path}:\n{error}\n\n': 'Не удалось прочитать {path}:\n{error}\n\n',
    'Failed to read {path}: {error}. The old file was saved as {backup}':
        'Не удалось прочитать {path}: {error}. Старый файл сохранён как {backup}',
    'Saved to ': 'Сохранено в ',
    'Save error: {error}': 'Ошибка сохранения: {error}',
    'Invalid regex: {error}': 'Некорректный regex: {error}',
    '{title} — line {line}: {snippet}': '{title} — строка {line}: {snippet}',
    '{title}, line {line}:\n{text}': '{title}, строка {line}:\n{text}',
    'Word wrap on': 'Перенос строк включён',
    'Word wrap off': 'Перенос строк выключен',
    '{title} · {language}\nDouble-click — rename, middle-click — close':
        '{title} · {language}\nДвойной клик — переименовать, средняя кнопка — закрыть',
    'Saved': 'Сохранено',
    'File too large': 'Файл слишком большой',
    '{name}: {size:.1f} MB. Maximum — {limit} MB.':
        '{name}: {size:.1f} МБ. Максимум — {limit} МБ.',
    'Saving': 'Сохранение',
    'Failed to write file:\n{error}': 'Не удалось записать файл:\n{error}',
    'Failed to open:\n{path}': 'Не удалось открыть:\n{path}',
    'Failed to add screenshot: {error}': 'Не удалось добавить скриншот: {error}',
    'Language detected: {language} (choose manually — “Language” list)':
        'Язык определён: {language} (выбрать вручную — список «Язык»)',
    'Corrupted file saved as:\n{path}': 'Повреждённый файл сохранён как:\n{path}',
    'Failed to create a backup.': 'Резервную копию создать не удалось.',
    'Failed to open {name}: {error}': 'Не удалось открыть {name}: {error}',
    'Image': 'Картинка',
    'Failed to read {name}: {error}': 'Не удалось прочитать {name}: {error}',
    'Text and images (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh *.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 *.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log *.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)':
        'Текст и изображения (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh *.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 *.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log *.png *.jpg *.jpeg *.bmp *.gif *.webp);;Все файлы (*)',
    'Text': 'Текст',
    'Settings': 'Настройки',
    'Background opacity': 'Прозрачность фона',
    'All files': 'Все файлы',
}

ES = {
    'Text (*.txt);;Markdown (*.md);;YAML (*.yaml);;JSON (*.json);;All files (*)':
        'Texto (*.txt);;Markdown (*.md);;YAML (*.yaml);;JSON (*.json);;Todos los archivos (*)',
    'Configuration: {path}': 'Configuración: {path}',
    'The notes file was corrupted — a backup has been created':
        'El archivo de notas estaba dañado: se creó una copia de seguridad',
    'Corrupted notes file': 'Archivo de notas dañado',
    'New': 'Nueva',
    'New tab (Ctrl+N)': 'Nueva pestaña (Ctrl+N)',
    'Save': 'Guardar',
    'Save now (Ctrl+S)': 'Guardar ahora (Ctrl+S)',
    'Copy': 'Copiar',
    'Copy tab text (Ctrl+Shift+C)': 'Copiar el texto de la pestaña (Ctrl+Shift+C)',
    'Search': 'Buscar',
    'Find and replace text (Ctrl+F)': 'Buscar y reemplazar texto (Ctrl+F)',
    'Detect language': 'Detectar idioma',
    'Detect language from content': 'Detectar el idioma según el contenido',
    'Markdown formatting': 'Formato Markdown',
    'Preview': 'Ver',
    'Markdown preview (Ctrl+M)': 'Vista previa de Markdown (Ctrl+M)',
    'Always on top': 'Siempre visible',
    'Window always on top (sticky)': 'Ventana siempre encima (sticky)',
    'Tab name (F2)': 'Nombre de la pestaña (F2)',
    'Syntax highlighting': 'Resaltado de sintaxis',
    'App theme': 'Tema de la aplicación',
    'System': 'Sistema',
    'Light': 'Claro',
    'Dark': 'Oscuro',
    'Editor font size (Ctrl+wheel, Ctrl+±)': 'Tamaño de fuente del editor (Ctrl+rueda, Ctrl+±)',
    'Background opacity: 30–100% (text stays opaque)':
        'Transparencia del fondo: 30–100 % (el texto permanece opaco)',
    'Done': 'Listo',
    'Text fragment or regex': 'Fragmento de texto o regex',
    'Ctrl+F — open search, Enter — find next': 'Ctrl+F — abrir búsqueda, Enter — buscar siguiente',
    'New text': 'Texto nuevo',
    'Find': 'Buscar',
    'Replace': 'Reemplazar',
    'Replace all': 'Reemplazar todo',
    'Close': 'Cerrar',
    'Case sensitive': 'Distinguir mayúsculas',
    'Whole word': 'Solo palabra completa',
    'Regular expression: .*  \\d+  ^start  end$': 'Expresión regular: .*  \\d+  ^inicio  fin$',
    'In all tabs': 'En todas las pestañas',
    'Double-click jumps to the match; Esc closes the panel':
        'Doble clic va a la coincidencia; Esc cierra el panel',
    'Matches replaced: {count}': 'Coincidencias reemplazadas: {count}',
    'File': 'Archivo',
    'Open file…': 'Abrir archivo…',
    'Open a text file or image in a new tab':
        'Abrir un archivo de texto o una imagen en una nueva pestaña',
    'Save to file…': 'Guardar en archivo…',
    'Save the current buffer to a regular file': 'Guardar el búfer actual en un archivo normal',
    'Screenshots': 'Capturas',
    'Add screenshot…': 'Añadir captura…',
    'Paste from clipboard': 'Pegar del portapapeles',
    'Take window screenshot': 'Hacer una captura de la ventana',
    'Copy screenshot to clipboard': 'Copiar la captura al portapapeles',
    'Next screenshot': 'Captura siguiente',
    'Previous screenshot': 'Captura anterior',
    'Remove screenshot': 'Quitar captura',
    'Clear screenshots in bulk…': 'Limpiar capturas en grupo…',
    'Clear all screenshots…': 'Limpiar todas las capturas…',
    'Quit': 'Salir',
    'Edit': 'Editar',
    'Find and replace…': 'Buscar y reemplazar…',
    'Open the find and replace panel': 'Abrir el panel de búsqueda y reemplazo',
    'Find next': 'Buscar siguiente',
    'Find previous': 'Buscar anterior',
    'Tab': 'Pestaña',
    'Rename': 'Renombrar',
    'Tab color…': 'Color de la pestaña…',
    'Close tab': 'Cerrar pestaña',
    'Reopen closed tab': 'Restaurar pestaña cerrada',
    'Open the last closed tab': 'Abrir la última pestaña cerrada',
    'Previous tab': 'Pestaña anterior',
    'Next tab': 'Pestaña siguiente',
    'View': 'Ver',
    'Word wrap': 'Ajuste de línea',
    'Wrap long lines to the window width': 'Ajustar las líneas largas al ancho de la ventana',
    'Text + screenshot': 'Texto + captura',
    'Split screen: note and screenshot': 'Dividir pantalla: nota y captura',
    'Two buffers side by side': 'Dos búferes lado a lado',
    'Split screen: two different buffers side by side':
        'Dividir pantalla: dos búferes distintos lado a lado',
    'Move to other pane': 'Mover al otro panel',
    'Theme': 'Tema',
    'Interface language': 'Idioma de la interfaz',
    'Increase font': 'Aumentar fuente',
    'Decrease font': 'Reducir fuente',
    'Reset font size': 'Restablecer tamaño de fuente',
    'Help': 'Ayuda',
    'Keyboard shortcuts': 'Atajos de teclado',
    'Open config folder': 'Abrir la carpeta de configuración',
    'Support the project': 'Apoyar el proyecto',
    'Project website': 'Sitio del proyecto',
    'About': 'Acerca de',
    'Background opacity: {value}% (text does not fade)':
        'Transparencia del fondo: {value} % (el texto no se atenúa)',
    'Buffer': 'Búfer',
    'Right-click — tab color, double-click — rename':
        'Clic derecho — color de la pestaña, doble clic — renombrar',
    'Buffer {number}': 'Búfer {number}',
    'Open files': 'Abrir archivos',
    'Save to file': 'Guardar en archivo',
    'Saved to {path}': 'Guardado en {path}',
    '<b>Files and tabs</b><br>Ctrl+N — new buffer<br>Ctrl+O — open file<br>Ctrl+Shift+S — save to file<br>Ctrl+W — close tab<br>Ctrl+Shift+T — reopen closed tab<br>Ctrl+PgUp / Ctrl+PgDown — previous / next tab<br><br><b>Text</b><br>Ctrl+F — search, Ctrl+H — replace, F3 / Shift+F3 — next / previous<br>Ctrl+Shift+V — paste image from clipboard<br>Ctrl+Alt+C — copy screenshot<br>Ctrl++ / Ctrl+- / Ctrl+0 — font size<br>Ctrl+wheel — change font<br>F1 — this help':
        '<b>Archivos y pestañas</b><br>Ctrl+N — nuevo búfer<br>Ctrl+O — abrir archivo<br>Ctrl+Shift+S — guardar en archivo<br>Ctrl+W — cerrar pestaña<br>Ctrl+Shift+T — restaurar pestaña cerrada<br>Ctrl+PgUp / Ctrl+PgDown — pestaña anterior / siguiente<br><br><b>Texto</b><br>Ctrl+F — buscar, Ctrl+H — reemplazar, F3 / Shift+F3 — siguiente / anterior<br>Ctrl+Shift+V — pegar imagen del portapapeles<br>Ctrl+Alt+C — copiar captura<br>Ctrl++ / Ctrl+- / Ctrl+0 — tamaño de fuente<br>Ctrl+rueda — cambiar fuente<br>F1 — esta ayuda',
    'Config folder opened: {path}': 'Carpeta de configuración abierta: {path}',
    'We detected your language from your region: {language}.\n\nKeep this language?':
        'Hemos detectado tu idioma por la región: {language}.\n\n¿Mantener este idioma?',
    'Choose language': 'Selección de idioma',
    'The interface language will change after a restart.\n\nRestart the app now?':
        'El idioma de la interfaz cambiará tras reiniciar.\n\n¿Reiniciar la aplicación ahora?',
    'Buffer 1': 'Búfer 1',
    'Tab color': 'Color de la pestaña',
    'Screenshot added: {count}': 'Captura añadida: {count}',
    'Choose screenshot': 'Seleccionar captura',
    'Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)':
        'Imágenes (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;Todos los archivos (*)',
    'Screenshot copied to the clipboard — paste it into another app':
        'Captura copiada al portapapeles: pégala en otro programa',
    'Copy screenshot': 'Copiar captura',
    'Screenshots removed: {count}': 'Capturas quitadas: {count}',
    'Clear screenshots in bulk': 'Limpiar capturas en grupo',
    'Select the screenshots to remove. Files no longer referenced anywhere will be deleted.':
        'Marca las capturas que quieras quitar. Los archivos a los que ya nadie hace referencia se eliminarán.',
    'Select all': 'Seleccionar todo',
    'Deselect all': 'Deseleccionar',
    'Clear': 'Limpiar',
    'Cancel': 'Cancelar',
    'Lines: {lines}    Words: {words}    Characters: {chars}':
        'Líneas: {lines}    Palabras: {words}    Caracteres: {chars}',
    'Language selected manually — auto-detection disabled':
        'Idioma elegido manualmente: la detección automática está desactivada',
    'Tab text copied to the clipboard': 'Texto de la pestaña copiado al portapapeles',
    '<b>{app}</b> {version}<br><br>Cross-platform tabbed notepad for DevOps.<br>Syntax highlighting, themes, autosave, Markdown preview and formatting.<br><br>Configuration: <code>{config}</code><br><br>Linux · Windows · macOS':
        '<b>{app}</b> {version}<br><br>Bloc de notas multiplataforma con pestañas para DevOps.<br>Resaltado de sintaxis, temas, guardado automático, vista previa y formato Markdown.<br><br>Configuración: <code>{config}</code><br><br>Linux · Windows · macOS',
    'Dependency check: ok': 'Comprobación de dependencias: ok',
    'The app is already running.\n\nTwo windows would overwrite the notes file at the same time, so the second instance will not open.':
        'La aplicación ya está en ejecución.\n\nDos ventanas sobrescribirían el archivo de notas a la vez, por lo que no se abre una segunda instancia.',
    'Empty document': 'Documento vacío',
    'Name:': 'Nombre:',
    'Language:': 'Idioma:',
    'Theme:': 'Tema:',
    'Font:': 'Fuente:',
    'Opacity:': 'Transparencia:',
    'Find:': 'Buscar:',
    'Replace:': 'Reemplazar:',
    'Found: {count}': 'Encontradas: {count}',
    'No matches': 'Sin coincidencias',
    'No matches to replace': 'No hay coincidencias que reemplazar',
    'Replacement done, no more matches': 'Reemplazo completado, no quedan coincidencias',
    'Bold': 'Seminegrita',
    'bold': 'negrita',
    'Italic': 'Cursiva',
    'italic': 'cursiva',
    'Strikethrough': 'Tachado',
    'strikethrough': 'tachado',
    'Heading': 'Encabezado',
    'List': 'Lista',
    'Numbered list': 'Lista numerada',
    'Quote': 'Cita',
    'Link': 'Enlace',
    'text': 'texto',
    'Code': 'Código',
    'code': 'código',
    'Code block': 'Bloque de código',
    'Horizontal rule': 'Línea horizontal',
    'Font size: {size}': 'Tamaño de fuente: {size}',
    'Unsaved changes…   Line {line}, column {column}':
        'Hay cambios sin guardar…   Línea {line}, columna {column}',
    'Line {line}, column {column}': 'Línea {line}, columna {column}',
    'Files opened: {count}': 'Archivos abiertos: {count}',
    'Choose the interface language:': 'Elige el idioma de la interfaz:',
    'No closed tabs to restore': 'No hay pestañas cerradas para restaurar',
    'Restored tab “{title}”': 'Pestaña «{title}» restaurada',
    'No screenshot': 'Sin captura',
    'Screenshot {index}/{total}': 'Captura {index}/{total}',
    'File not found: {path}': 'Archivo no encontrado: {path}',
    'Failed to save the screenshot to disk': 'No se pudo guardar la captura en el disco',
    'Screenshot': 'Captura',
    'This tab has no screenshot. Paste or add one first.':
        'Esta pestaña no tiene captura. Primero pégala o añádela.',
    'Failed to open image:\n{path}': 'No se pudo abrir la imagen:\n{path}',
    'The clipboard contains no image.': 'No hay ninguna imagen en el portapapeles.',
    'Could not detect the screen.': 'No se pudo detectar la pantalla.',
    'Failed to take a screenshot.': 'No se pudo hacer la captura.',
    'Clear all screenshots': 'Limpiar todas las capturas',
    'Remove all screenshots ({count}) from this tab? Files no longer referenced anywhere will be deleted.':
        '¿Quitar todas las capturas ({count}) de esta pestaña? Los archivos a los que ya nadie hace referencia se eliminarán.',
    'Markdown preview on': 'Vista previa de Markdown activada',
    'Markdown preview off': 'Vista previa de Markdown desactivada',
    'Unsaved changes…': 'Hay cambios sin guardar…',
    'Language detected: {language}': 'Idioma detectado: {language}',
    'Could not detect the language': 'No se pudo detectar el idioma',
    'YAML lexer': 'analizador léxico de YAML',
    'Missing: ': 'Falta: ',
    'Markdown parse error: {error}': 'Error al analizar Markdown: {error}',
    'JSON root is not an object': 'la raíz de JSON no es un objeto',
    'Failed to read {path}:\n{error}\n\n': 'No se pudo leer {path}:\n{error}\n\n',
    'Failed to read {path}: {error}. The old file was saved as {backup}':
        'No se pudo leer {path}: {error}. El archivo antiguo se guardó como {backup}',
    'Saved to ': 'Guardado en ',
    'Save error: {error}': 'Error al guardar: {error}',
    'Invalid regex: {error}': 'Regex no válido: {error}',
    '{title} — line {line}: {snippet}': '{title} — línea {line}: {snippet}',
    '{title}, line {line}:\n{text}': '{title}, línea {line}:\n{text}',
    'Word wrap on': 'Ajuste de línea activado',
    'Word wrap off': 'Ajuste de línea desactivado',
    '{title} · {language}\nDouble-click — rename, middle-click — close':
        '{title} · {language}\nDoble clic — renombrar, botón central — cerrar',
    'Saved': 'Guardado',
    'File too large': 'El archivo es demasiado grande',
    '{name}: {size:.1f} MB. Maximum — {limit} MB.': '{name}: {size:.1f} MB. Máximo: {limit} MB.',
    'Saving': 'Guardando',
    'Failed to write file:\n{error}': 'No se pudo escribir el archivo:\n{error}',
    'Failed to open:\n{path}': 'No se pudo abrir:\n{path}',
    'Failed to add screenshot: {error}': 'No se pudo añadir la captura: {error}',
    'Language detected: {language} (choose manually — “Language” list)':
        'Idioma detectado: {language} (elegir manualmente: lista «Idioma»)',
    'Corrupted file saved as:\n{path}': 'El archivo dañado se guardó como:\n{path}',
    'Failed to create a backup.': 'No se pudo crear la copia de seguridad.',
    'Failed to open {name}: {error}': 'No se pudo abrir {name}: {error}',
    'Image': 'Imagen',
    'Failed to read {name}: {error}': 'No se pudo leer {name}: {error}',
    'Text and images (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh *.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 *.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log *.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)':
        'Texto e imágenes (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh *.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 *.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log *.png *.jpg *.jpeg *.bmp *.gif *.webp);;Todos los archivos (*)',
    'Text': 'Texto',
    'Settings': 'Ajustes',
    'Background opacity': 'Opacidad del fondo',
    'All files': 'Todos los archivos',
}

DE = {
    'Text (*.txt);;Markdown (*.md);;YAML (*.yaml);;JSON (*.json);;All files (*)':
        'Text (*.txt);;Markdown (*.md);;YAML (*.yaml);;JSON (*.json);;Alle Dateien (*)',
    'Configuration: {path}': 'Konfiguration: {path}',
    'The notes file was corrupted — a backup has been created':
        'Die Notizdatei war beschädigt — Sicherungskopie erstellt',
    'Corrupted notes file': 'Beschädigte Notizdatei',
    'New': 'Neu',
    'New tab (Ctrl+N)': 'Neuer Tab (Ctrl+N)',
    'Save': 'Speichern',
    'Save now (Ctrl+S)': 'Jetzt speichern (Ctrl+S)',
    'Copy': 'Kopieren',
    'Copy tab text (Ctrl+Shift+C)': 'Tab-Text kopieren (Ctrl+Shift+C)',
    'Search': 'Suchen',
    'Find and replace text (Ctrl+F)': 'Text suchen und ersetzen (Ctrl+F)',
    'Detect language': 'Sprache erkennen',
    'Detect language from content': 'Sprache am Inhalt erkennen',
    'Markdown formatting': 'Markdown-Formatierung',
    'Preview': 'Vorschau',
    'Markdown preview (Ctrl+M)': 'Markdown-Vorschau (Ctrl+M)',
    'Always on top': 'Über allen Fenstern',
    'Window always on top (sticky)': 'Fenster immer im Vordergrund (Sticker)',
    'Tab name (F2)': 'Tab-Name (F2)',
    'Syntax highlighting': 'Syntaxhervorhebung',
    'App theme': 'App-Theme',
    'System': 'System',
    'Light': 'Hell',
    'Dark': 'Dunkel',
    'Editor font size (Ctrl+wheel, Ctrl+±)': 'Editor-Schriftgröße (Ctrl+Mausrad, Ctrl+±)',
    'Background opacity: 30–100% (text stays opaque)':
        'Hintergrundtransparenz: 30–100 % (Text bleibt deckend)',
    'Done': 'Fertig',
    'Text fragment or regex': 'Textfragment oder Regex',
    'Ctrl+F — open search, Enter — find next': 'Ctrl+F — Suche öffnen, Enter — weitersuchen',
    'New text': 'Neuer Text',
    'Find': 'Suchen',
    'Replace': 'Ersetzen',
    'Replace all': 'Alle ersetzen',
    'Close': 'Schließen',
    'Case sensitive': 'Groß-/Kleinschreibung beachten',
    'Whole word': 'Nur ganzes Wort',
    'Regular expression: .*  \\d+  ^start  end$': 'Regulärer Ausdruck: .*  \\d+  ^Anfang  Ende$',
    'In all tabs': 'In allen Tabs',
    'Double-click jumps to the match; Esc closes the panel':
        'Doppelklick springt zum Treffer; Esc schließt die Leiste',
    'Matches replaced: {count}': 'Ersetzte Treffer: {count}',
    'File': 'Datei',
    'Open file…': 'Datei öffnen…',
    'Open a text file or image in a new tab': 'Textdatei oder Bild in neuem Tab öffnen',
    'Save to file…': 'In Datei speichern…',
    'Save the current buffer to a regular file': 'Aktuellen Puffer als normale Datei speichern',
    'Screenshots': 'Screenshots',
    'Add screenshot…': 'Screenshot hinzufügen…',
    'Paste from clipboard': 'Aus Zwischenablage einfügen',
    'Take window screenshot': 'Fenster-Screenshot aufnehmen',
    'Copy screenshot to clipboard': 'Screenshot in Zwischenablage kopieren',
    'Next screenshot': 'Nächster Screenshot',
    'Previous screenshot': 'Vorheriger Screenshot',
    'Remove screenshot': 'Screenshot entfernen',
    'Clear screenshots in bulk…': 'Screenshots gesammelt entfernen…',
    'Clear all screenshots…': 'Alle Screenshots löschen…',
    'Quit': 'Beenden',
    'Edit': 'Bearbeiten',
    'Find and replace…': 'Suchen und ersetzen…',
    'Open the find and replace panel': 'Such- und Ersetzungsleiste öffnen',
    'Find next': 'Weitersuchen',
    'Find previous': 'Rückwärts suchen',
    'Tab': 'Tab',
    'Rename': 'Umbenennen',
    'Tab color…': 'Tab-Farbe…',
    'Close tab': 'Tab schließen',
    'Reopen closed tab': 'Geschlossenen Tab wiederherstellen',
    'Open the last closed tab': 'Zuletzt geschlossenen Tab öffnen',
    'Previous tab': 'Vorheriger Tab',
    'Next tab': 'Nächster Tab',
    'View': 'Ansicht',
    'Word wrap': 'Zeilenumbruch',
    'Wrap long lines to the window width': 'Lange Zeilen an Fensterbreite umbrechen',
    'Text + screenshot': 'Text + Screenshot',
    'Split screen: note and screenshot': 'Geteilte Ansicht: Notiz und Screenshot',
    'Two buffers side by side': 'Zwei Puffer nebeneinander',
    'Split screen: two different buffers side by side':
        'Geteilte Ansicht: zwei verschiedene Puffer nebeneinander',
    'Move to other pane': 'In die andere Leiste verschieben',
    'Theme': 'Design',
    'Interface language': 'Oberflächensprache',
    'Increase font': 'Schrift vergrößern',
    'Decrease font': 'Schrift verkleinern',
    'Reset font size': 'Schriftgröße zurücksetzen',
    'Help': 'Hilfe',
    'Keyboard shortcuts': 'Tastenkürzel',
    'Open config folder': 'Konfigurationsordner öffnen',
    'Support the project': 'Projekt unterstützen',
    'Project website': 'Projektwebsite',
    'About': 'Über',
    'Background opacity: {value}% (text does not fade)':
        'Hintergrundtransparenz: {value} % (Text wird nicht blass)',
    'Buffer': 'Puffer',
    'Right-click — tab color, double-click — rename':
        'Rechte Taste — Tab-Farbe, Doppelklick — umbenennen',
    'Buffer {number}': 'Puffer {number}',
    'Open files': 'Dateien öffnen',
    'Save to file': 'In Datei speichern',
    'Saved to {path}': 'Gespeichert in {path}',
    '<b>Files and tabs</b><br>Ctrl+N — new buffer<br>Ctrl+O — open file<br>Ctrl+Shift+S — save to file<br>Ctrl+W — close tab<br>Ctrl+Shift+T — reopen closed tab<br>Ctrl+PgUp / Ctrl+PgDown — previous / next tab<br><br><b>Text</b><br>Ctrl+F — search, Ctrl+H — replace, F3 / Shift+F3 — next / previous<br>Ctrl+Shift+V — paste image from clipboard<br>Ctrl+Alt+C — copy screenshot<br>Ctrl++ / Ctrl+- / Ctrl+0 — font size<br>Ctrl+wheel — change font<br>F1 — this help':
        '<b>Dateien und Tabs</b><br>Ctrl+N — neuer Puffer<br>Ctrl+O — Datei öffnen<br>Ctrl+Shift+S — in Datei speichern<br>Ctrl+W — Tab schließen<br>Ctrl+Shift+T — geschlossenen Tab wiederherstellen<br>Ctrl+PgUp / Ctrl+PgDown — vorheriger / nächster Tab<br><br><b>Text</b><br>Ctrl+F — Suchen, Ctrl+H — Ersetzen, F3 / Shift+F3 — weiter / zurück<br>Ctrl+Shift+V — Bild aus Zwischenablage einfügen<br>Ctrl+Alt+C — Screenshot kopieren<br>Ctrl++ / Ctrl+- / Ctrl+0 — Schriftgröße<br>Ctrl+Mausrad — Schrift ändern<br>F1 — diese Hilfe',
    'Config folder opened: {path}': 'Konfigurationsordner geöffnet: {path}',
    'We detected your language from your region: {language}.\n\nKeep this language?':
        'Wir haben Ihre Sprache anhand der Region erkannt: {language}.\n\nDiese Sprache behalten?',
    'Choose language': 'Sprachauswahl',
    'The interface language will change after a restart.\n\nRestart the app now?':
        'Die Oberflächensprache ändert sich nach einem Neustart.\n\nApp jetzt neu starten?',
    'Buffer 1': 'Puffer 1',
    'Tab color': 'Tab-Farbe',
    'Screenshot added: {count}': 'Screenshots hinzugefügt: {count}',
    'Choose screenshot': 'Screenshot auswählen',
    'Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)':
        'Bilder (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;Alle Dateien (*)',
    'Screenshot copied to the clipboard — paste it into another app':
        'Screenshot in die Zwischenablage kopiert — jetzt in ein anderes Programm einfügen',
    'Copy screenshot': 'Screenshot kopieren',
    'Screenshots removed: {count}': 'Entfernte Screenshots: {count}',
    'Clear screenshots in bulk': 'Screenshots gesammelt entfernen',
    'Select the screenshots to remove. Files no longer referenced anywhere will be deleted.':
        'Markieren Sie die Screenshots, die entfernt werden sollen. Dateien, auf die niemand mehr verweist, werden gelöscht.',
    'Select all': 'Alle auswählen',
    'Deselect all': 'Auswahl aufheben',
    'Clear': 'Entfernen',
    'Cancel': 'Abbrechen',
    'Lines: {lines}    Words: {words}    Characters: {chars}':
        'Zeilen: {lines}    Wörter: {words}    Zeichen: {chars}',
    'Language selected manually — auto-detection disabled':
        'Sprache manuell gewählt — automatische Erkennung deaktiviert',
    'Tab text copied to the clipboard': 'Tab-Text in die Zwischenablage kopiert',
    '<b>{app}</b> {version}<br><br>Cross-platform tabbed notepad for DevOps.<br>Syntax highlighting, themes, autosave, Markdown preview and formatting.<br><br>Configuration: <code>{config}</code><br><br>Linux · Windows · macOS':
        '<b>{app}</b> {version}<br><br>Plattformübergreifender Notizblock mit Tabs für DevOps.<br>Syntaxhervorhebung, Themes, Autospeichern, Markdown-Vorschau und -Formatierung.<br><br>Konfiguration: <code>{config}</code><br><br>Linux · Windows · macOS',
    'Dependency check: ok': 'Abhängigkeitsprüfung: ok',
    'The app is already running.\n\nTwo windows would overwrite the notes file at the same time, so the second instance will not open.':
        'Die App läuft bereits.\n\nZwei Fenster würden gleichzeitig die Notizdatei überschreiben, deshalb wird keine zweite Instanz geöffnet.',
    'Empty document': 'Leeres Dokument',
    'Name:': 'Name:',
    'Language:': 'Sprache:',
    'Theme:': 'Design:',
    'Font:': 'Schrift:',
    'Opacity:': 'Transparenz:',
    'Find:': 'Suchen:',
    'Replace:': 'Ersetzen:',
    'Found: {count}': 'Gefunden: {count}',
    'No matches': 'Keine Treffer',
    'No matches to replace': 'Keine Treffer zum Ersetzen',
    'Replacement done, no more matches': 'Ersetzt, keine Treffer mehr',
    'Bold': 'Fett',
    'bold': 'fett',
    'Italic': 'Kursiv',
    'italic': 'kursiv',
    'Strikethrough': 'Durchgestrichen',
    'strikethrough': 'durchgestrichen',
    'Heading': 'Überschrift',
    'List': 'Liste',
    'Numbered list': 'Nummerierte Liste',
    'Quote': 'Zitat',
    'Link': 'Link',
    'text': 'Text',
    'Code': 'Code',
    'code': 'Code',
    'Code block': 'Codeblock',
    'Horizontal rule': 'Horizontale Linie',
    'Font size: {size}': 'Schriftgröße: {size}',
    'Unsaved changes…   Line {line}, column {column}':
        'Ungespeicherte Änderungen…   Zeile {line}, Spalte {column}',
    'Line {line}, column {column}': 'Zeile {line}, Spalte {column}',
    'Files opened: {count}': 'Geöffnete Dateien: {count}',
    'Choose the interface language:': 'Oberflächensprache wählen:',
    'No closed tabs to restore': 'Keine geschlossenen Tabs zum Wiederherstellen',
    'Restored tab “{title}”': 'Tab „{title}“ wiederhergestellt',
    'No screenshot': 'Kein Screenshot',
    'Screenshot {index}/{total}': 'Screenshot {index}/{total}',
    'File not found: {path}': 'Datei nicht gefunden: {path}',
    'Failed to save the screenshot to disk':
        'Screenshot konnte nicht auf der Festplatte gespeichert werden',
    'Screenshot': 'Screenshot',
    'This tab has no screenshot. Paste or add one first.':
        'Dieser Tab hat keinen Screenshot. Fügen Sie zuerst einen ein oder hinzu.',
    'Failed to open image:\n{path}': 'Bild konnte nicht geöffnet werden:\n{path}',
    'The clipboard contains no image.': 'Die Zwischenablage enthält kein Bild.',
    'Could not detect the screen.': 'Bildschirm konnte nicht ermittelt werden.',
    'Failed to take a screenshot.': 'Screenshot konnte nicht erstellt werden.',
    'Clear all screenshots': 'Alle Screenshots löschen',
    'Remove all screenshots ({count}) from this tab? Files no longer referenced anywhere will be deleted.':
        'Alle Screenshots ({count}) aus diesem Tab entfernen? Dateien, auf die niemand mehr verweist, werden gelöscht.',
    'Markdown preview on': 'Markdown-Vorschau aktiviert',
    'Markdown preview off': 'Markdown-Vorschau deaktiviert',
    'Unsaved changes…': 'Ungespeicherte Änderungen…',
    'Language detected: {language}': 'Sprache erkannt: {language}',
    'Could not detect the language': 'Sprache konnte nicht erkannt werden',
    'YAML lexer': 'YAML-Lexer',
    'Missing: ': 'Fehlt: ',
    'Markdown parse error: {error}': 'Markdown-Parsingfehler: {error}',
    'JSON root is not an object': 'JSON-Wurzel ist kein Objekt',
    'Failed to read {path}:\n{error}\n\n': 'Konnte {path} nicht lesen:\n{error}\n\n',
    'Failed to read {path}: {error}. The old file was saved as {backup}':
        'Konnte {path} nicht lesen: {error}. Alte Datei gespeichert als {backup}',
    'Saved to ': 'Gespeichert in ',
    'Save error: {error}': 'Speicherfehler: {error}',
    'Invalid regex: {error}': 'Ungültiger Regex: {error}',
    '{title} — line {line}: {snippet}': '{title} — Zeile {line}: {snippet}',
    '{title}, line {line}:\n{text}': '{title}, Zeile {line}:\n{text}',
    'Word wrap on': 'Zeilenumbruch aktiviert',
    'Word wrap off': 'Zeilenumbruch deaktiviert',
    '{title} · {language}\nDouble-click — rename, middle-click — close':
        '{title} · {language}\nDoppelklick — umbenennen, mittlere Taste — schließen',
    'Saved': 'Gespeichert',
    'File too large': 'Datei zu groß',
    '{name}: {size:.1f} MB. Maximum — {limit} MB.': '{name}: {size:.1f} MB. Maximal — {limit} MB.',
    'Saving': 'Speichern',
    'Failed to write file:\n{error}': 'Datei konnte nicht geschrieben werden:\n{error}',
    'Failed to open:\n{path}': 'Konnte nicht öffnen:\n{path}',
    'Failed to add screenshot: {error}': 'Screenshot konnte nicht hinzugefügt werden: {error}',
    'Language detected: {language} (choose manually — “Language” list)':
        'Sprache erkannt: {language} (manuell wählen — Liste „Sprache“)',
    'Corrupted file saved as:\n{path}': 'Beschädigte Datei gespeichert als:\n{path}',
    'Failed to create a backup.': 'Sicherungskopie konnte nicht erstellt werden.',
    'Failed to open {name}: {error}': 'Konnte {name} nicht öffnen: {error}',
    'Image': 'Bild',
    'Failed to read {name}: {error}': 'Konnte {name} nicht lesen: {error}',
    'Text and images (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh *.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 *.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log *.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)':
        'Text und Bilder (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh *.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 *.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log *.png *.jpg *.jpeg *.bmp *.gif *.webp);;Alle Dateien (*)',
    'Text': 'Text',
    'Settings': 'Einstellungen',
    'Background opacity': 'Hintergrundtransparenz',
    'All files': 'Alle Dateien',
}

FR = {
    'Text (*.txt);;Markdown (*.md);;YAML (*.yaml);;JSON (*.json);;All files (*)':
        'Texte (*.txt);;Markdown (*.md);;YAML (*.yaml);;JSON (*.json);;Tous les fichiers (*)',
    'Configuration: {path}': 'Configuration : {path}',
    'The notes file was corrupted — a backup has been created':
        'Le fichier de notes était corrompu — une sauvegarde a été créée',
    'Corrupted notes file': 'Fichier de notes corrompu',
    'New': 'Nouvelle',
    'New tab (Ctrl+N)': 'Nouvel onglet (Ctrl+N)',
    'Save': 'Enregistrer',
    'Save now (Ctrl+S)': 'Enregistrer maintenant (Ctrl+S)',
    'Copy': 'Copier',
    'Copy tab text (Ctrl+Shift+C)': "Copier le texte de l'onglet (Ctrl+Shift+C)",
    'Search': 'Rechercher',
    'Find and replace text (Ctrl+F)': 'Rechercher et remplacer du texte (Ctrl+F)',
    'Detect language': 'Détecter la langue',
    'Detect language from content': "Détecter la langue d'après le contenu",
    'Markdown formatting': 'Mise en forme Markdown',
    'Preview': 'Aperçu',
    'Markdown preview (Ctrl+M)': 'Aperçu Markdown (Ctrl+M)',
    'Always on top': 'Au-dessus des fenêtres',
    'Window always on top (sticky)': 'Fenêtre toujours au premier plan (sticker)',
    'Tab name (F2)': "Nom de l'onglet (F2)",
    'Syntax highlighting': 'Coloration syntaxique',
    'App theme': "Thème de l'application",
    'System': 'Système',
    'Light': 'Clair',
    'Dark': 'Sombre',
    'Editor font size (Ctrl+wheel, Ctrl+±)':
        "Taille de police de l'éditeur (Ctrl+molette, Ctrl+±)",
    'Background opacity: 30–100% (text stays opaque)':
        'Opacité du fond : 30–100% (le texte reste opaque)',
    'Done': 'Terminé',
    'Text fragment or regex': 'Extrait de texte ou regex',
    'Ctrl+F — open search, Enter — find next':
        'Ctrl+F — ouvrir la recherche, Entrée — chercher suivant',
    'New text': 'Nouveau texte',
    'Find': 'Rechercher',
    'Replace': 'Remplacer',
    'Replace all': 'Tout remplacer',
    'Close': 'Fermer',
    'Case sensitive': 'Respecter la casse',
    'Whole word': 'Mot entier',
    'Regular expression: .*  \\d+  ^start  end$': 'Expression régulière : .*  \\d+  ^début  fin$',
    'In all tabs': 'Dans tous les onglets',
    'Double-click jumps to the match; Esc closes the panel':
        'Double-clic pour accéder à la correspondance ; Esc ferme le panneau',
    'Matches replaced: {count}': 'Correspondances remplacées : {count}',
    'File': 'Fichier',
    'Open file…': 'Ouvrir un fichier…',
    'Open a text file or image in a new tab':
        'Ouvrir un fichier texte ou une image dans un nouvel onglet',
    'Save to file…': 'Enregistrer dans un fichier…',
    'Save the current buffer to a regular file':
        'Enregistrer le tampon actuel dans un fichier ordinaire',
    'Screenshots': "Captures d'écran",
    'Add screenshot…': "Ajouter une capture d'écran…",
    'Paste from clipboard': 'Coller depuis le presse-papiers',
    'Take window screenshot': 'Capturer la fenêtre',
    'Copy screenshot to clipboard': "Copier la capture d'écran dans le presse-papiers",
    'Next screenshot': "Capture d'écran suivante",
    'Previous screenshot': "Capture d'écran précédente",
    'Remove screenshot': "Retirer la capture d'écran",
    'Clear screenshots in bulk…': "Supprimer des captures d'écran par lot…",
    'Clear all screenshots…': "Supprimer toutes les captures d'écran…",
    'Quit': 'Quitter',
    'Edit': 'Édition',
    'Find and replace…': 'Rechercher et remplacer…',
    'Open the find and replace panel': 'Ouvrir le panneau de recherche et remplacement',
    'Find next': 'Chercher suivant',
    'Find previous': 'Chercher précédent',
    'Tab': 'Onglet',
    'Rename': 'Renommer',
    'Tab color…': "Couleur de l'onglet…",
    'Close tab': "Fermer l'onglet",
    'Reopen closed tab': "Rouvrir l'onglet fermé",
    'Open the last closed tab': 'Rouvrir le dernier onglet fermé',
    'Previous tab': 'Onglet précédent',
    'Next tab': 'Onglet suivant',
    'View': 'Affichage',
    'Word wrap': 'Retour à la ligne',
    'Wrap long lines to the window width':
        'Renvoyer à la ligne les lignes longues selon la largeur de la fenêtre',
    'Text + screenshot': "Texte + capture d'écran",
    'Split screen: note and screenshot': "Écran partagé : note et capture d'écran",
    'Two buffers side by side': 'Deux tampons côte à côte',
    'Split screen: two different buffers side by side':
        'Écran partagé : deux tampons différents côte à côte',
    'Move to other pane': "Déplacer vers l'autre panneau",
    'Theme': 'Thème',
    'Interface language': "Langue de l'interface",
    'Increase font': 'Agrandir la police',
    'Decrease font': 'Réduire la police',
    'Reset font size': 'Réinitialiser la taille de police',
    'Help': 'Aide',
    'Keyboard shortcuts': 'Raccourcis clavier',
    'Open config folder': 'Ouvrir le dossier de configuration',
    'Support the project': 'Soutenir le projet',
    'Project website': 'Site du projet',
    'About': 'À propos',
    'Background opacity: {value}% (text does not fade)':
        'Opacité du fond : {value}% (le texte ne pâlit pas)',
    'Buffer': 'Tampon',
    'Right-click — tab color, double-click — rename':
        "Clic droit — couleur de l'onglet, double-clic — renommer",
    'Buffer {number}': 'Tampon {number}',
    'Open files': 'Ouvrir des fichiers',
    'Save to file': 'Enregistrer dans un fichier',
    'Saved to {path}': 'Enregistré dans {path}',
    '<b>Files and tabs</b><br>Ctrl+N — new buffer<br>Ctrl+O — open file<br>Ctrl+Shift+S — save to file<br>Ctrl+W — close tab<br>Ctrl+Shift+T — reopen closed tab<br>Ctrl+PgUp / Ctrl+PgDown — previous / next tab<br><br><b>Text</b><br>Ctrl+F — search, Ctrl+H — replace, F3 / Shift+F3 — next / previous<br>Ctrl+Shift+V — paste image from clipboard<br>Ctrl+Alt+C — copy screenshot<br>Ctrl++ / Ctrl+- / Ctrl+0 — font size<br>Ctrl+wheel — change font<br>F1 — this help':
        "<b>Fichiers et onglets</b><br>Ctrl+N — nouveau tampon<br>Ctrl+O — ouvrir un fichier<br>Ctrl+Shift+S — enregistrer dans un fichier<br>Ctrl+W — fermer l'onglet<br>Ctrl+Shift+T — rouvrir l'onglet fermé<br>Ctrl+PgUp / Ctrl+PgDown — onglet précédent / suivant<br><br><b>Texte</b><br>Ctrl+F — rechercher, Ctrl+H — remplacer, F3 / Shift+F3 — suivant / précédent<br>Ctrl+Shift+V — coller une image depuis le presse-papiers<br>Ctrl+Alt+C — copier la capture d'écran<br>Ctrl++ / Ctrl+- / Ctrl+0 — taille de police<br>Ctrl+molette — modifier la police<br>F1 — cette aide",
    'Config folder opened: {path}': 'Dossier de configuration ouvert : {path}',
    'We detected your language from your region: {language}.\n\nKeep this language?':
        'Nous avons détecté votre langue selon votre région : {language}.\n\nConserver cette langue ?',
    'Choose language': 'Choix de la langue',
    'The interface language will change after a restart.\n\nRestart the app now?':
        "La langue de l'interface changera après le redémarrage.\n\nRedémarrer l'application maintenant ?",
    'Buffer 1': 'Tampon 1',
    'Tab color': "Couleur de l'onglet",
    'Screenshot added: {count}': "Captures d'écran ajoutées : {count}",
    'Choose screenshot': "Choisir une capture d'écran",
    'Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)':
        'Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;Tous les fichiers (*)',
    'Screenshot copied to the clipboard — paste it into another app':
        "Capture d'écran copiée dans le presse-papiers — collez-la dans un autre programme",
    'Copy screenshot': "Copier la capture d'écran",
    'Screenshots removed: {count}': "Captures d'écran retirées : {count}",
    'Clear screenshots in bulk': "Supprimer des captures d'écran par lot",
    'Select the screenshots to remove. Files no longer referenced anywhere will be deleted.':
        "Cochez les captures d'écran à retirer. Les fichiers qui ne sont plus référencés seront supprimés.",
    'Select all': 'Tout sélectionner',
    'Deselect all': 'Tout désélectionner',
    'Clear': 'Supprimer',
    'Cancel': 'Annuler',
    'Lines: {lines}    Words: {words}    Characters: {chars}':
        'Lignes : {lines}    Mots : {words}    Caractères : {chars}',
    'Language selected manually — auto-detection disabled':
        'Langue choisie manuellement — détection automatique désactivée',
    'Tab text copied to the clipboard': "Texte de l'onglet copié dans le presse-papiers",
    '<b>{app}</b> {version}<br><br>Cross-platform tabbed notepad for DevOps.<br>Syntax highlighting, themes, autosave, Markdown preview and formatting.<br><br>Configuration: <code>{config}</code><br><br>Linux · Windows · macOS':
        '<b>{app}</b> {version}<br><br>Bloc-notes multiplateforme à onglets pour DevOps.<br>Coloration syntaxique, thèmes, enregistrement automatique, aperçu et mise en forme Markdown.<br><br>Configuration : <code>{config}</code><br><br>Linux · Windows · macOS',
    'Dependency check: ok': 'Vérification des dépendances : ok',
    'The app is already running.\n\nTwo windows would overwrite the notes file at the same time, so the second instance will not open.':
        "L'application est déjà en cours d'exécution.\n\nDeux fenêtres réécriraient simultanément le fichier de notes, c'est pourquoi la seconde instance ne s'ouvre pas.",
    'Empty document': 'Document vide',
    'Name:': 'Nom :',
    'Language:': 'Langue :',
    'Theme:': 'Thème :',
    'Font:': 'Police :',
    'Opacity:': 'Opacité :',
    'Find:': 'Rechercher :',
    'Replace:': 'Remplacer :',
    'Found: {count}': 'Trouvés : {count}',
    'No matches': 'Aucune correspondance',
    'No matches to replace': 'Aucune correspondance à remplacer',
    'Replacement done, no more matches': 'Remplacement effectué, plus aucune correspondance',
    'Bold': 'Gras',
    'bold': 'gras',
    'Italic': 'Italique',
    'italic': 'italique',
    'Strikethrough': 'Barré',
    'strikethrough': 'barré',
    'Heading': 'Titre',
    'List': 'Liste',
    'Numbered list': 'Liste numérotée',
    'Quote': 'Citation',
    'Link': 'Lien',
    'text': 'texte',
    'Code': 'Code',
    'code': 'code',
    'Code block': 'Bloc de code',
    'Horizontal rule': 'Ligne horizontale',
    'Font size: {size}': 'Taille de police : {size}',
    'Unsaved changes…   Line {line}, column {column}':
        'Modifications non enregistrées…   Ligne {line}, colonne {column}',
    'Line {line}, column {column}': 'Ligne {line}, colonne {column}',
    'Files opened: {count}': 'Fichiers ouverts : {count}',
    'Choose the interface language:': "Choisissez la langue de l'interface :",
    'No closed tabs to restore': 'Aucun onglet fermé à restaurer',
    'Restored tab “{title}”': 'Onglet « {title} » restauré',
    'No screenshot': "Aucune capture d'écran",
    'Screenshot {index}/{total}': "Capture d'écran {index}/{total}",
    'File not found: {path}': 'Fichier introuvable : {path}',
    'Failed to save the screenshot to disk':
        "Impossible d'enregistrer la capture d'écran sur le disque",
    'Screenshot': "Capture d'écran",
    'This tab has no screenshot. Paste or add one first.':
        "Cet onglet n'a pas de capture d'écran. Collez-la ou ajoutez-la d'abord.",
    'Failed to open image:\n{path}': "Impossible d'ouvrir l'image :\n{path}",
    'The clipboard contains no image.': 'Aucune image dans le presse-papiers.',
    'Could not detect the screen.': "Impossible de détecter l'écran.",
    'Failed to take a screenshot.': "Impossible de faire une capture d'écran.",
    'Clear all screenshots': "Supprimer toutes les captures d'écran",
    'Remove all screenshots ({count}) from this tab? Files no longer referenced anywhere will be deleted.':
        "Retirer les {count} captures d'écran de cet onglet ? Les fichiers qui ne sont plus référencés seront supprimés.",
    'Markdown preview on': 'Aperçu Markdown activé',
    'Markdown preview off': 'Aperçu Markdown désactivé',
    'Unsaved changes…': 'Modifications non enregistrées…',
    'Language detected: {language}': 'Langue détectée : {language}',
    'Could not detect the language': 'Impossible de détecter la langue',
    'YAML lexer': 'Analyseur lexical YAML',
    'Missing: ': 'Il manque : ',
    'Markdown parse error: {error}': "Erreur d'analyse Markdown : {error}",
    'JSON root is not an object': "La racine JSON n'est pas un dictionnaire",
    'Failed to read {path}:\n{error}\n\n': 'Impossible de lire {path} :\n{error}\n\n',
    'Failed to read {path}: {error}. The old file was saved as {backup}':
        "Impossible de lire {path} : {error}. L'ancien fichier a été enregistré sous {backup}",
    'Saved to ': 'Enregistré dans ',
    'Save error: {error}': "Erreur d'enregistrement : {error}",
    'Invalid regex: {error}': 'Regex invalide : {error}',
    '{title} — line {line}: {snippet}': '{title} — ligne {line} : {snippet}',
    '{title}, line {line}:\n{text}': '{title}, ligne {line} :\n{text}',
    'Word wrap on': 'Retour à la ligne activé',
    'Word wrap off': 'Retour à la ligne désactivé',
    '{title} · {language}\nDouble-click — rename, middle-click — close':
        '{title} · {language}\nDouble-clic — renommer, clic du milieu — fermer',
    'Saved': 'Enregistré',
    'File too large': 'Fichier trop volumineux',
    '{name}: {size:.1f} MB. Maximum — {limit} MB.':
        '{name} : {size:.1f} Mo. Maximum — {limit} Mo.',
    'Saving': 'Enregistrement',
    'Failed to write file:\n{error}': "Impossible d'écrire le fichier :\n{error}",
    'Failed to open:\n{path}': "Impossible d'ouvrir :\n{path}",
    'Failed to add screenshot: {error}': "Impossible d'ajouter la capture d'écran : {error}",
    'Language detected: {language} (choose manually — “Language” list)':
        'Langue détectée : {language} (choix manuel — liste « Langue »)',
    'Corrupted file saved as:\n{path}': 'Le fichier corrompu a été enregistré sous :\n{path}',
    'Failed to create a backup.': 'Impossible de créer une sauvegarde.',
    'Failed to open {name}: {error}': "Impossible d'ouvrir {name} : {error}",
    'Image': 'Image',
    'Failed to read {name}: {error}': 'Impossible de lire {name} : {error}',
    'Text and images (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh *.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 *.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log *.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)':
        'Texte et images (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh *.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 *.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log *.png *.jpg *.jpeg *.bmp *.gif *.webp);;Tous les fichiers (*)',
    'Text': 'Texte',
    'Settings': 'Paramètres',
    'Background opacity': 'Opacité du fond',
    'All files': 'Tous les fichiers',
}

ZH = {
    'Text (*.txt);;Markdown (*.md);;YAML (*.yaml);;JSON (*.json);;All files (*)':
        '文本 (*.txt);;Markdown (*.md);;YAML (*.yaml);;JSON (*.json);;所有文件 (*)',
    'Configuration: {path}': '配置：{path}',
    'The notes file was corrupted — a backup has been created': '笔记文件已损坏 — 已创建备份',
    'Corrupted notes file': '损坏的笔记文件',
    'New': '新建',
    'New tab (Ctrl+N)': '新建标签页 (Ctrl+N)',
    'Save': '保存',
    'Save now (Ctrl+S)': '立即保存 (Ctrl+S)',
    'Copy': '复制',
    'Copy tab text (Ctrl+Shift+C)': '复制标签页文本 (Ctrl+Shift+C)',
    'Search': '搜索',
    'Find and replace text (Ctrl+F)': '查找并替换文本 (Ctrl+F)',
    'Detect language': '检测语言',
    'Detect language from content': '根据内容检测语言',
    'Markdown formatting': 'Markdown 格式化',
    'Preview': '查看',
    'Markdown preview (Ctrl+M)': 'Markdown 预览 (Ctrl+M)',
    'Always on top': '窗口置顶',
    'Window always on top (sticky)': '窗口置顶（便签）',
    'Tab name (F2)': '标签页名称 (F2)',
    'Syntax highlighting': '语法高亮',
    'App theme': '应用主题',
    'System': '跟随系统',
    'Light': '浅色',
    'Dark': '深色',
    'Editor font size (Ctrl+wheel, Ctrl+±)': '编辑器字号 (Ctrl+滚轮, Ctrl+±)',
    'Background opacity: 30–100% (text stays opaque)': '背景不透明度：30–100%（文字保持不透明）',
    'Done': '完成',
    'Text fragment or regex': '文本片段或 regex',
    'Ctrl+F — open search, Enter — find next': 'Ctrl+F — 打开搜索，Enter — 查找下一个',
    'New text': '新文本',
    'Find': '查找',
    'Replace': '替换',
    'Replace all': '全部替换',
    'Close': '关闭',
    'Case sensitive': '区分大小写',
    'Whole word': '全词匹配',
    'Regular expression: .*  \\d+  ^start  end$': '正则表达式：.*  \\d+  ^开头  结尾$',
    'In all tabs': '在所有标签页中',
    'Double-click jumps to the match; Esc closes the panel': '双击跳转到匹配项；Esc 关闭面板',
    'Matches replaced: {count}': '已替换匹配项：{count}',
    'File': '文件',
    'Open file…': '打开文件…',
    'Open a text file or image in a new tab': '在新标签页中打开文本文件或图片',
    'Save to file…': '保存到文件…',
    'Save the current buffer to a regular file': '将当前缓冲区保存为普通文件',
    'Screenshots': '截图',
    'Add screenshot…': '添加截图…',
    'Paste from clipboard': '从剪贴板粘贴',
    'Take window screenshot': '截取窗口截图',
    'Copy screenshot to clipboard': '复制截图到剪贴板',
    'Next screenshot': '下一张截图',
    'Previous screenshot': '上一张截图',
    'Remove screenshot': '移除截图',
    'Clear screenshots in bulk…': '批量清除截图…',
    'Clear all screenshots…': '清除全部截图…',
    'Quit': '退出',
    'Edit': '编辑',
    'Find and replace…': '查找和替换…',
    'Open the find and replace panel': '打开查找替换面板',
    'Find next': '查找下一个',
    'Find previous': '查找上一个',
    'Tab': '标签页',
    'Rename': '重命名',
    'Tab color…': '标签页颜色…',
    'Close tab': '关闭标签页',
    'Reopen closed tab': '恢复已关闭的标签页',
    'Open the last closed tab': '打开最近关闭的标签页',
    'Previous tab': '上一个标签页',
    'Next tab': '下一个标签页',
    'View': '视图',
    'Word wrap': '自动换行',
    'Wrap long lines to the window width': '按窗口宽度自动换行长行',
    'Text + screenshot': '文本 + 截图',
    'Split screen: note and screenshot': '分屏：笔记和截图',
    'Two buffers side by side': '两个缓冲区并排',
    'Split screen: two different buffers side by side': '分屏：两个不同缓冲区并排',
    'Move to other pane': '移到另一面板',
    'Theme': '主题',
    'Interface language': '界面语言',
    'Increase font': '增大字号',
    'Decrease font': '减小字号',
    'Reset font size': '重置字号',
    'Help': '帮助',
    'Keyboard shortcuts': '快捷键',
    'Open config folder': '打开配置文件夹',
    'Support the project': '支持项目',
    'Project website': '项目网站',
    'About': '关于',
    'Background opacity: {value}% (text does not fade)': '背景不透明度：{value}%（文字不会变淡）',
    'Buffer': '缓冲区',
    'Right-click — tab color, double-click — rename': '右键 — 标签页颜色，双击 — 重命名',
    'Buffer {number}': '缓冲区 {number}',
    'Open files': '打开文件',
    'Save to file': '保存到文件',
    'Saved to {path}': '已保存到 {path}',
    '<b>Files and tabs</b><br>Ctrl+N — new buffer<br>Ctrl+O — open file<br>Ctrl+Shift+S — save to file<br>Ctrl+W — close tab<br>Ctrl+Shift+T — reopen closed tab<br>Ctrl+PgUp / Ctrl+PgDown — previous / next tab<br><br><b>Text</b><br>Ctrl+F — search, Ctrl+H — replace, F3 / Shift+F3 — next / previous<br>Ctrl+Shift+V — paste image from clipboard<br>Ctrl+Alt+C — copy screenshot<br>Ctrl++ / Ctrl+- / Ctrl+0 — font size<br>Ctrl+wheel — change font<br>F1 — this help':
        '<b>文件和标签页</b><br>Ctrl+N — 新建缓冲区<br>Ctrl+O — 打开文件<br>Ctrl+Shift+S — 保存到文件<br>Ctrl+W — 关闭标签页<br>Ctrl+Shift+T — 恢复已关闭的标签页<br>Ctrl+PgUp / Ctrl+PgDown — 上一个 / 下一个标签页<br><br><b>文本</b><br>Ctrl+F — 查找，Ctrl+H — 替换，F3 / Shift+F3 — 下一个 / 上一个<br>Ctrl+Shift+V — 从剪贴板粘贴图片<br>Ctrl+Alt+C — 复制截图<br>Ctrl++ / Ctrl+- / Ctrl+0 — 字号<br>Ctrl+滚轮 — 调整字号<br>F1 — 本帮助',
    'Config folder opened: {path}': '已打开配置文件夹：{path}',
    'We detected your language from your region: {language}.\n\nKeep this language?':
        '我们根据地区检测到您的语言：{language}。\n\n保留此语言吗？',
    'Choose language': '选择语言',
    'The interface language will change after a restart.\n\nRestart the app now?':
        '界面语言将在重启后更改。\n\n现在重启应用吗？',
    'Buffer 1': '缓冲区 1',
    'Tab color': '标签页颜色',
    'Screenshot added: {count}': '已添加截图：{count} 张',
    'Choose screenshot': '选择截图',
    'Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)':
        '图片 (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;所有文件 (*)',
    'Screenshot copied to the clipboard — paste it into another app': '截图已复制到剪贴板 — 可粘贴到其他程序',
    'Copy screenshot': '复制截图',
    'Screenshots removed: {count}': '已移除截图：{count} 张',
    'Clear screenshots in bulk': '批量清除截图',
    'Select the screenshots to remove. Files no longer referenced anywhere will be deleted.':
        '勾选要移除的截图。不再被任何位置引用的文件将被删除。',
    'Select all': '全选',
    'Deselect all': '取消全选',
    'Clear': '清除',
    'Cancel': '取消',
    'Lines: {lines}    Words: {words}    Characters: {chars}':
        '行：{lines}    词：{words}    字符：{chars}',
    'Language selected manually — auto-detection disabled': '语言已手动选择 — 自动检测已关闭',
    'Tab text copied to the clipboard': '标签页文本已复制到剪贴板',
    '<b>{app}</b> {version}<br><br>Cross-platform tabbed notepad for DevOps.<br>Syntax highlighting, themes, autosave, Markdown preview and formatting.<br><br>Configuration: <code>{config}</code><br><br>Linux · Windows · macOS':
        '<b>{app}</b> {version}<br><br>面向 DevOps 的跨平台多标签页记事本。<br>语法高亮、主题、自动保存、Markdown 预览与格式化。<br><br>配置：<code>{config}</code><br><br>Linux · Windows · macOS',
    'Dependency check: ok': '依赖检查：ok',
    'The app is already running.\n\nTwo windows would overwrite the notes file at the same time, so the second instance will not open.':
        '应用已在运行。\n\n两个窗口同时写入会覆盖笔记文件，因此不会打开第二个实例。',
    'Empty document': '空文档',
    'Name:': '名称：',
    'Language:': '语言：',
    'Theme:': '主题：',
    'Font:': '字体：',
    'Opacity:': '不透明度：',
    'Find:': '查找：',
    'Replace:': '替换：',
    'Found: {count}': '找到：{count}',
    'No matches': '无匹配项',
    'No matches to replace': '没有可替换的匹配项',
    'Replacement done, no more matches': '替换完成，已无匹配项',
    'Bold': '粗体',
    'bold': '加粗',
    'Italic': '斜体',
    'italic': '斜体',
    'Strikethrough': '删除线',
    'strikethrough': '删除线',
    'Heading': '标题',
    'List': '列表',
    'Numbered list': '有序列表',
    'Quote': '引用',
    'Link': '链接',
    'text': '文本',
    'Code': '代码',
    'code': '代码',
    'Code block': '代码块',
    'Horizontal rule': '分隔线',
    'Font size: {size}': '字号：{size}',
    'Unsaved changes…   Line {line}, column {column}': '有未保存的更改…   第 {line} 行，第 {column} 列',
    'Line {line}, column {column}': '第 {line} 行，第 {column} 列',
    'Files opened: {count}': '已打开文件：{count}',
    'Choose the interface language:': '选择界面语言：',
    'No closed tabs to restore': '没有可恢复的已关闭标签页',
    'Restored tab “{title}”': '已恢复标签页「{title}」',
    'No screenshot': '没有截图',
    'Screenshot {index}/{total}': '截图 {index}/{total}',
    'File not found: {path}': '找不到文件：{path}',
    'Failed to save the screenshot to disk': '无法将截图保存到磁盘',
    'Screenshot': '截图',
    'This tab has no screenshot. Paste or add one first.': '此标签页没有截图。请先粘贴或添加截图。',
    'Failed to open image:\n{path}': '无法打开图片：\n{path}',
    'The clipboard contains no image.': '剪贴板中没有图片。',
    'Could not detect the screen.': '无法检测屏幕。',
    'Failed to take a screenshot.': '无法截取屏幕。',
    'Clear all screenshots': '清除所有截图',
    'Remove all screenshots ({count}) from this tab? Files no longer referenced anywhere will be deleted.':
        '从此标签页移除所有截图（{count} 张）？不再被任何位置引用的文件将被删除。',
    'Markdown preview on': 'Markdown 预览已开启',
    'Markdown preview off': 'Markdown 预览已关闭',
    'Unsaved changes…': '有未保存的更改…',
    'Language detected: {language}': '已检测到语言：{language}',
    'Could not detect the language': '无法检测语言',
    'YAML lexer': 'YAML 词法分析器',
    'Missing: ': '缺少： ',
    'Markdown parse error: {error}': 'Markdown 解析错误：{error}',
    'JSON root is not an object': 'JSON 根节点不是对象',
    'Failed to read {path}:\n{error}\n\n': '无法读取 {path}：\n{error}\n\n',
    'Failed to read {path}: {error}. The old file was saved as {backup}':
        '无法读取 {path}：{error}。旧文件已保存为 {backup}',
    'Saved to ': '已保存到 ',
    'Save error: {error}': '保存错误：{error}',
    'Invalid regex: {error}': '无效的 regex：{error}',
    '{title} — line {line}: {snippet}': '{title} — 第 {line} 行：{snippet}',
    '{title}, line {line}:\n{text}': '{title}，第 {line} 行：\n{text}',
    'Word wrap on': '自动换行已开启',
    'Word wrap off': '自动换行已关闭',
    '{title} · {language}\nDouble-click — rename, middle-click — close':
        '{title} · {language}\n双击 — 重命名，中键 — 关闭',
    'Saved': '已保存',
    'File too large': '文件过大',
    '{name}: {size:.1f} MB. Maximum — {limit} MB.': '{name}: {size:.1f} MB。上限 — {limit} MB。',
    'Saving': '保存',
    'Failed to write file:\n{error}': '无法写入文件：\n{error}',
    'Failed to open:\n{path}': '无法打开：\n{path}',
    'Failed to add screenshot: {error}': '无法添加截图：{error}',
    'Language detected: {language} (choose manually — “Language” list)':
        '已检测到语言：{language}（手动选择 — 列表「语言」）',
    'Corrupted file saved as:\n{path}': '损坏的文件已保存为：\n{path}',
    'Failed to create a backup.': '无法创建备份。',
    'Failed to open {name}: {error}': '无法打开 {name}：{error}',
    'Image': '图片',
    'Failed to read {name}: {error}': '无法读取 {name}：{error}',
    'Text and images (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh *.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 *.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log *.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)':
        '文本和图片 (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh *.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 *.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log *.png *.jpg *.jpeg *.bmp *.gif *.webp);;所有文件 (*)',
    'Text': '文本',
    'Settings': '设置',
    'Background opacity': '背景不透明度',
    'All files': '所有文件',
}

CATALOGS = {
    "ru": RU,
    "es": ES,
    "de": DE,
    "fr": FR,
    "zh": ZH,
}


if __name__ == "__main__":
    # Quick command-line check: python i18n.py ru
    if len(sys.argv) > 1:
        set_language(sys.argv[1])
    print(get_language(), language_name(get_language()))
