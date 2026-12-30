"""Tests for Bufferly's core logic (Qt runs offscreen)."""

import base64
import hashlib
import importlib.util
import json
import sys
import uuid
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
APP_PATH = ROOT / "bufferly.py"


@pytest.fixture(scope="session")
def notepad():
    spec = importlib.util.spec_from_file_location("devops_notepad", APP_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["devops_notepad"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def app(notepad):
    from PySide6.QtWidgets import QApplication

    instance = QApplication.instance() or QApplication([])
    yield instance


@pytest.fixture
def window(app, notepad):
    notepad.DATA_FILE.unlink(missing_ok=True)
    win = notepad.DevopsNotepad()
    win.show()
    app.processEvents()
    yield win
    win.close()
    app.processEvents()


def test_language_for_path(notepad):
    assert notepad.language_for_path("config.yaml") == "yaml"
    assert notepad.language_for_path("Dockerfile") == "docker"
    assert notepad.language_for_path("nginx.conf") == "nginx"
    assert notepad.language_for_path("main.tf") == "terraform"
    assert notepad.language_for_path("script.ps1") == "powershell"
    assert notepad.language_for_path("unknown.zzz") is None


def test_save_extension_and_filters(notepad):
    assert notepad.save_extension_for_language("yaml") == ".yaml"
    assert notepad.save_extension_for_language("python") == ".py"
    assert notepad.save_extension_for_language("") == ".txt"
    assert notepad.save_extension_for_language(None) == ".txt"

    filters, selected = notepad.save_filters(".json")
    assert selected.startswith("JSON (")
    assert notepad.filter_extension(selected, filters) == ".json"
    assert notepad.filter_extension("All files (*)", filters) is None
    assert filters.endswith("(*)")


def test_save_as_uses_detected_extension(window, notepad, tmp_path, monkeypatch):
    note = window.current_note()
    note["editor"].setPlainText("a: 1\nb: 2\n")
    captured = {}

    def fake_dialog(_parent, _title, name, filters, selected):
        captured.update(name=name, filters=filters, selected=selected)
        return str(tmp_path / name), selected

    monkeypatch.setattr(notepad.QFileDialog, "getSaveFileName", fake_dialog)
    window.on_save_as()

    assert captured["name"].endswith(".yaml")
    saved = tmp_path / captured["name"]
    assert saved.read_text(encoding="utf-8") == "a: 1\nb: 2\n"


def test_detect_language(notepad):
    assert notepad.detect_language('{"a": 1}') == "json"
    assert notepad.detect_language("def main():\n    pass\n") == "python"
    assert notepad.detect_language("a: 1\nb: 2\n") == "yaml"
    assert notepad.detect_language("# Heading\n\nText **bold**") == "markdown"
    assert notepad.detect_language("") is None


def test_unique_titles_and_tabs(window):
    window.add_tab(title="Buffer", content="")
    assert window.current_note()["title"] == "Buffer"
    window.add_tab(title="Buffer", content="")
    assert window.current_note()["title"] == "Buffer (2)"
    window.add_tab(title="Buffer (2)", content="")
    assert window.current_note()["title"] == "Buffer (3)"


def test_tab_titles_are_limited_to_20_characters(window, notepad):
    assert notepad.MAX_TAB_TITLE_LENGTH == 20
    assert window.title_entry.maxLength() == 20
    assert notepad.clamp_tab_title("  " + "x" * 30 + "  ") == "x" * 20
    assert window.unique_title("y" * 30) == "y" * 20

    window.add_tab(title="z" * 30, content="")
    first = window.current_note()["title"]
    assert len(first) == 20
    window.add_tab(title="z" * 30, content="")
    second = window.current_note()["title"]
    assert len(second) == 20
    assert second.endswith(" (2)")
    assert second != first

    # Renaming through the title field also respects the limit.
    note = window.current_note()
    window.on_title_edited("w" * 30)
    window.on_title_finished()
    assert len(note["title"]) == 20
    assert note["title"] == "w" * 20
    pane = window.pane_widget(note.get("pane", "left"))
    assert pane.tabText(pane.indexOf(note["splitter"])) == "w" * 20


def test_search_and_replace(window):
    note = window.current_note()
    note["editor"].setPlainText("alpha beta\nalpha gamma\n")
    window.open_search()
    window.search_input.setText("alpha")
    window.run_search()
    assert len(window._search_results) == 2
    assert window.search_count.text() == "Found: 2"

    window.replace_input.setText("omega")
    window.replace_current()
    window.run_search()
    assert len(window._search_results) == 1
    assert "omega" in note["editor"].toPlainText()
    window.close_search()


def test_regex_and_word_search(window):
    note = window.current_note()
    note["editor"].setPlainText("cat catalog cat\n")
    window.open_search()
    window.search_input.setText("cat")
    window.word_check.setChecked(True)
    window.run_search()
    assert len(window._search_results) == 2
    window.word_check.setChecked(False)
    window.regex_check.setChecked(True)
    window.search_input.setText(r"\bcat\b")
    window.run_search()
    assert len(window._search_results) == 2
    window.close_search()


def test_manual_language_sticks(window):
    note = window.current_note()
    note["editor"].setPlainText("def f():\n    return 1\n")
    index = window.lang_combo.findData("yaml")
    window.lang_combo.setCurrentIndex(index)
    window.on_language_changed(index)
    assert note["language"] == "yaml"
    assert note["language_locked"] is True
    # Auto-detection must not override a manual choice.
    window._delayed_lang_detect(note)
    assert note["language"] == "yaml"


def test_screenshot_add_remove(window, notepad):
    from PySide6.QtGui import QColor, QImage

    note = window.current_note()
    image = QImage(20, 10, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    assert window.add_screenshot_image(note, image)
    assert len(note["screenshots"]) == 1
    path = window.resolve_screenshot_path(note["screenshots"][0])
    assert path.exists()

    window.update_image_pane(note)
    assert note["image_cache_pixmap"] is not None

    window.on_remove_screenshot(note)
    assert note["screenshots"] == []
    assert not path.exists()


def test_screenshot_group_clear(window, notepad):
    from PySide6.QtGui import QColor, QImage

    note = window.current_note()
    image = QImage(20, 10, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    assert window.add_screenshot_image(note, image)
    assert window.add_screenshot_image(note, image)
    assert window.add_screenshot_image(note, image)
    assert len(note["screenshots"]) == 3

    paths = [window.resolve_screenshot_path(s) for s in note["screenshots"]]
    assert all(path.exists() for path in paths)

    # Group removal of the selected part: remove the first two screenshots at once.
    group = list(note["screenshots"][:2])
    group_paths = [window.resolve_screenshot_path(s) for s in group]
    assert window.remove_screenshots(note, group) == 2
    assert len(note["screenshots"]) == 1
    assert note["screenshot_index"] == 0
    assert all(not path.exists() for path in group_paths)
    assert paths[2].exists()

    # Group clear of everything: remove the remaining screenshot in one operation.
    assert window.on_clear_screenshots(note, confirm=False) == 1
    assert note["screenshots"] == []
    assert note["screenshot_index"] == 0
    assert not paths[2].exists()


def test_import_file_and_reopen(window, tmp_path):
    source = tmp_path / "sample.yaml"
    source.write_text("a: 1\nb: 2\n", encoding="utf-8")
    note = window.open_path_in_new_tab(source)
    assert note is not None
    assert note["language"] == "yaml"
    assert note["language_locked"] is True
    assert "a: 1" in note["editor"].toPlainText()

    before = len(window.tabs)
    window.close_tab(note)
    assert len(window.tabs) == before - 1
    assert window.reopen_action.isEnabled()
    window.reopen_closed_tab()
    assert len(window.tabs) == before
    assert "a: 1" in window.current_note()["editor"].toPlainText()


def test_save_state_roundtrip(window, notepad, app):
    note = window.current_note()
    note["editor"].setPlainText("value: 42\n")
    note["editor"].textCursor().setPosition(3)
    window.save_state()

    saved = json.loads(notepad.DATA_FILE.read_text(encoding="utf-8"))
    assert saved["version"] == 3
    assert saved["language"] == "en"
    assert saved["tabs"][0]["content"] == "value: 42\n"
    assert "cursor" in saved["tabs"][0]
    assert "splitter_sizes" in saved["tabs"][0]

    window2 = notepad.DevopsNotepad()
    window2.show()
    app.processEvents()
    try:
        assert window2.current_note()["editor"].toPlainText() == "value: 42\n"
    finally:
        window2.close()
        app.processEvents()


def test_close_last_tab_clears_saved_content(window, notepad):
    note = window.current_note()
    note["editor"].setPlainText("secret\n")
    window.save_state()
    window.close_tab(note)
    window.save_state()

    saved = json.loads(notepad.DATA_FILE.read_text(encoding="utf-8"))
    assert saved["tabs"][0]["content"] == ""
    assert saved["tabs"][0]["screenshots"] == []


def test_app_branding(notepad):
    assert notepad.APP_NAME == "Bufferly"
    assert notepad.APP_DIR_NAME == "bufferly"
    assert notepad.TAB_MIME == "application/x-bufferly-tab"


def test_empty_tab_is_transparent_until_filled(window):
    note = window.current_note()
    bar = window.pane_widget("left").tabBar()
    window.refresh_tab_colors()
    assert bar._colors[0] == ""

    note["editor"].setPlainText("hello")
    assert bar._colors[0] == note["color"]

    note["editor"].clear()
    assert bar._colors[0] == ""


def test_custom_color_stays_on_an_empty_tab(window):
    note = window.current_note()
    bar = window.pane_widget("left").tabBar()
    note["custom_color"] = True
    window.refresh_tab_colors()
    assert bar._colors[0] == note["color"]


def test_custom_color_is_saved(window, notepad):
    note = window.current_note()
    note["color"] = "#123456"
    note["custom_color"] = True
    window.save_state()
    data = json.loads(notepad.DATA_FILE.read_text(encoding="utf-8"))
    assert data["tabs"][0]["color"] == "#123456"
    assert data["tabs"][0]["custom_color"] is True


def test_status_bar_shows_cursor_position(window, app):
    note = window.current_note()
    note["editor"].setPlainText("alpha beta\ngamma delta\n")
    cursor = note["editor"].textCursor()
    cursor.setPosition(len("alpha beta\n") + 4)
    note["editor"].setTextCursor(cursor)
    app.processEvents()
    status = window.status_right.text()
    assert "Line 2, column 5" in status
    assert "Words: 4" in status
    assert "Characters: 23" in status





def test_default_tab_title_is_english(window):
    assert window.current_note()["title"] == "Buffer 1"


def test_saved_state_language(window, notepad):
    notepad.DATA_FILE.write_text('{"language": "de"}', encoding="utf-8")
    assert notepad.saved_state_language() == "de"
    notepad.DATA_FILE.write_text('{"language": "xx"}', encoding="utf-8")
    assert notepad.saved_state_language() is None
    notepad.DATA_FILE.write_text("not json", encoding="utf-8")
    assert notepad.saved_state_language() is None


def test_settings_menu_contains_preferences(window):
    menus = {
        action.text(): action.menu()
        for action in window.menuBar().actions()
        if action.menu() is not None
    }
    assert "Settings" in menus
    labels = [action.text() for action in menus["Settings"].actions() if action.text()]
    for label in (
        "Theme",
        "Interface language",
        "Background opacity",
        "Increase font",
        "Decrease font",
        "Reset font size",
        "Word wrap",
        "Always on top",
        "Open config folder",
    ):
        assert label in labels, label
    view_labels = [action.text() for action in menus["View"].actions() if action.text()]
    assert "Theme" not in view_labels
    assert "Interface language" not in view_labels

    window.on_opacity_preset(70)
    assert window.opacity_value == 70
    assert window.opacity_actions[70].isChecked()


def test_i18n_catalogs_complete():
    import i18n

    catalogs = {"ru": i18n.RU, "es": i18n.ES, "de": i18n.DE,
                "fr": i18n.FR, "zh": i18n.ZH}
    keys = set(i18n.RU)
    assert len(keys) >= 205
    # The source strings are English, not Russian.
    assert not any("\u0400" <= char <= "\u04ff" for key in keys for char in key)
    for code, catalog in catalogs.items():
        assert set(catalog) == keys, code
        assert all(isinstance(value, str) and value for value in catalog.values())


def test_i18n_translates_and_formats(monkeypatch):
    import i18n

    monkeypatch.setattr(i18n, "CURRENT_LANGUAGE", "de")
    assert i18n.tr("Save") == "Speichern"
    assert i18n.trf("Found: {count}", count=3) == "Gefunden: 3"

    monkeypatch.setattr(i18n, "CURRENT_LANGUAGE", "en")
    assert i18n.tr("Save") == "Save"
    assert i18n.trf("Found: {count}", count=3) == "Found: 3"

    # Unknown strings stay as the source instead of becoming empty.
    assert i18n.tr("No such string") == "No such string"


def test_system_language_detection(monkeypatch):
    import i18n

    monkeypatch.setattr(i18n, "_locale_candidates", lambda: ["de_DE.UTF-8"])
    assert i18n.detect_system_language() == "de"
    monkeypatch.setattr(i18n, "_locale_candidates", lambda: ["zh_CN.UTF-8"])
    assert i18n.detect_system_language() == "zh"
    monkeypatch.setattr(i18n, "_locale_candidates", lambda: ["C", "POSIX"])
    assert i18n.detect_system_language() == "en"


def test_uuid_tools(window, app):
    note = window.current_note()
    note["editor"].setPlainText("")
    window.on_insert_uuid()
    inserted = note["editor"].toPlainText()
    assert uuid.UUID(inserted).version == 4

    window.on_copy_uuid()
    assert uuid.UUID(app.clipboard().text()).version == 4


def test_base64_encode_and_decode_selection(window, app):
    note = window.current_note()
    note["editor"].setPlainText("hello")
    cursor = note["editor"].textCursor()
    cursor.select(cursor.SelectionType.Document)
    note["editor"].setTextCursor(cursor)
    window.on_base64_encode()
    app.processEvents()
    assert note["editor"].toPlainText() == "aGVsbG8="

    cursor = note["editor"].textCursor()
    cursor.select(cursor.SelectionType.Document)
    note["editor"].setTextCursor(cursor)
    window.on_base64_decode()
    app.processEvents()
    assert note["editor"].toPlainText() == "hello"


def test_format_json(window, app):
    note = window.current_note()
    note["editor"].setPlainText('{"a":1}')
    window.on_format_json()
    app.processEvents()
    assert note["editor"].toPlainText() == '{\n  "a": 1\n}'


def test_toggle_comment(window, app):
    note = window.current_note()
    note["language"] = "python"
    note["editor"].setPlainText("  value = 1\n")
    window.on_toggle_comment()
    app.processEvents()
    assert note["editor"].toPlainText() == "  # value = 1\n"

    window.on_toggle_comment()
    app.processEvents()
    assert note["editor"].toPlainText() == "  value = 1\n"


def test_decode_jwt_opens_a_new_tab(window, app):
    header = base64.urlsafe_b64encode(b'{"alg":"HS256"}').rstrip(b"=").decode()
    payload = base64.urlsafe_b64encode(b'{"sub":"123"}').rstrip(b"=").decode()
    note = window.current_note()
    note["editor"].setPlainText(f"{header}.{payload}.signature")
    window.on_decode_jwt()
    app.processEvents()
    decoded = window.current_note()["editor"].toPlainText()
    assert '"alg": "HS256"' in decoded
    assert '"sub": "123"' in decoded


def test_export_tabs_to_zip(window, notepad, tmp_path, monkeypatch):
    window.add_tab(title="notes", content="hello", language="python")
    target = tmp_path / "tabs.zip"

    def fake_dialog(*_args):
        return str(target), ""

    monkeypatch.setattr(notepad.QFileDialog, "getSaveFileName", fake_dialog)
    window.on_export_tabs()

    with zipfile.ZipFile(target) as archive:
        assert "notes.py" in archive.namelist()
        assert archive.read("notes.py").decode() == "hello"


def test_select_tab_number(window):
    window.add_tab(title="second", content="", select=False)
    window.select_tab_number(1)
    assert window.current_note()["title"] == "Buffer 1"
    window.select_tab_number(2)
    assert window.current_note()["title"] == "second"


def test_format_yaml(window, notepad):
    note = window.current_note()
    note["editor"].setPlainText("b: 2\na:\n  - x\n")
    window.on_format_yaml()
    assert note["editor"].toPlainText() == "b: 2\na:\n- x\n"


def test_validate_yaml(window, notepad, monkeypatch):
    note = window.current_note()
    note["editor"].setPlainText("a: 1\n")
    window.on_validate_yaml()
    assert window.status_left.text() == "YAML is valid"

    warnings = []
    monkeypatch.setattr(
        notepad.QMessageBox,
        "warning",
        lambda *args: warnings.append(args[2]),
    )
    note["editor"].setPlainText("a: [\n")
    window.on_validate_yaml()
    assert warnings and "Invalid YAML" in warnings[0]


def test_convert_timestamp(notepad):
    report = notepad.convert_timestamp("1700000000")
    assert "Unix: 1700000000" in report
    assert "2023-11-14 22:13:20Z" in report
    assert "Unix ms: 1700000000000" in report

    report = notepad.convert_timestamp("2024-01-02T03:04:05Z")
    assert "Unix: 1704164645" in report


def test_build_diff(notepad):
    diff = notepad.build_diff("a\nb\n", "a\nc\n", "old", "new")
    assert "--- old" in diff
    assert "+++ new" in diff
    assert "-b" in diff
    assert "+c" in diff


def test_compare_with_tab_opens_diff(window):
    first = window.current_note()
    first["editor"].setPlainText("one\ntwo\n")
    first["title"] = "first"
    second = window.add_tab(title="second", content="one\nthree\n", language="")
    window.on_compare_with(first)
    assert window.current_note() is not first
    text = window.current_note()["editor"].toPlainText()
    assert "-two" in text and "+three" in text
    assert second in window.tabs


def test_font_accent_and_compact_are_saved(window, notepad):
    window.apply_font_family("DejaVu Sans Mono")
    window.accent_color = "#ff5500"
    window.apply_theme(window.theme, save=False)
    window.apply_compact(True)
    window.save_state()
    data = json.loads(notepad.DATA_FILE.read_text(encoding="utf-8"))
    assert data["font_family"] == "DejaVu Sans Mono"
    assert data["accent_color"] == "#ff5500"
    assert data["compact"] is True
    assert window.editor_font.family() == "DejaVu Sans Mono"
    assert "#ff5500" in window.styleSheet()
    assert "padding: 3px 10px" in window.styleSheet()


def test_recent_files_are_remembered(window, tmp_path):
    path = tmp_path / "recent.yaml"
    path.write_text("a: 1\n", encoding="utf-8")
    window.open_path_in_new_tab(path)
    assert window.recent_files[0] == str(path)
    assert any(
        action.text() == "recent.yaml"
        for action in window.recent_menu.actions()
    )
    window.clear_recent_files()
    assert window.recent_files == []


def test_search_history_is_saved(window, notepad):
    window.remember_search_term("deployment")
    window.remember_search_term("deployment")
    window.remember_search_term("x")
    assert window.search_history == ["deployment"]
    assert any(
        action.text() == "deployment"
        for action in window.search_history_menu.actions()
    )
    window.save_state()
    data = json.loads(notepad.DATA_FILE.read_text(encoding="utf-8"))
    assert data["search_history"] == ["deployment"]


def test_tab_bar_has_new_tab_button(window, notepad):
    button = window.tabs_widget.cornerWidget(notepad.Qt.Corner.TopRightCorner)
    assert button is not None
    assert button.text() == "+"
    before = len(window.tabs)
    button.click()
    assert len(window.tabs) == before + 1


def test_command_palette_collects_and_filters(window, notepad):
    commands = notepad.collect_commands(window)
    texts = [command["text"] for command in commands]
    assert "Save" in texts
    assert "Insert UUID v4" in texts

    matches = notepad.filter_commands(commands, "uuid")
    assert [command["text"] for command in matches] == [
        "Insert UUID v4",
        "Copy UUID v4",
        "Insert UUID v7",
        "Copy UUID v7",
    ]

    dialog = notepad.CommandPaletteDialog(window, commands)
    dialog.input.setText("yaml")
    assert dialog.list.count() >= 2
    dialog.input.setText("zzz-no-command")
    assert dialog.list.count() == 0
    dialog.close()


def test_encryption_round_trip(notepad):
    payload = notepad.encrypt_text("secret: value", "hunter2")
    assert "secret" not in payload["token"]
    assert notepad.decrypt_text(payload, "hunter2") == "secret: value"
    with pytest.raises(Exception):
        notepad.decrypt_text(payload, "wrong")


def test_encrypt_tab_writes_only_ciphertext(window, notepad, monkeypatch):
    note = window.current_note()
    note["editor"].setPlainText("token=super-secret\n")
    monkeypatch.setattr(
        notepad.QInputDialog, "getText", lambda *args, **kwargs: ("hunter2", True)
    )
    window.on_encrypt_tab()
    assert note["encrypted_data"]["token"]
    assert note["locked"] is False

    window.save_state()
    raw = notepad.DATA_FILE.read_text(encoding="utf-8")
    assert "super-secret" not in raw
    data = json.loads(raw)
    saved = data["tabs"][0]
    assert saved["content"] == ""
    assert saved["encrypted"]["token"]

    window.on_lock_tab_now()
    assert note["locked"] is True
    assert note["editor"].toPlainText() == ""
    assert note["editor"].isReadOnly()

    assert window.unlock_note(note, "hunter2") is True
    assert note["editor"].toPlainText() == "token=super-secret\n"
    assert note["locked"] is False


def test_remove_encryption_restores_text(window, notepad, monkeypatch):
    note = window.current_note()
    note["editor"].setPlainText("secret\n")
    monkeypatch.setattr(
        notepad.QInputDialog, "getText", lambda *args, **kwargs: ("pw", True)
    )
    window.on_encrypt_tab()
    window.on_lock_tab_now()
    window.on_remove_encryption()
    assert note["encrypted_data"] is None
    assert note["locked"] is False
    assert note["editor"].toPlainText() == "secret\n"


def test_snapshot_create_and_restore(window, notepad, monkeypatch):
    original = window.current_note()
    original["editor"].setPlainText("original\n")
    original["title"] = "original"
    window.save_state()
    snapshot = window.create_snapshot()
    assert snapshot is not None and snapshot.exists()

    window.add_tab(title="later", content="later\n", language="")
    assert any(note["title"] == "later" for note in window.tabs)

    monkeypatch.setattr(
        notepad.QMessageBox,
        "question",
        lambda *args, **kwargs: notepad.QMessageBox.StandardButton.Yes,
    )
    window.restore_snapshot(snapshot)
    titles = [note["title"] for note in window.tabs]
    assert "original" in titles
    assert "later" not in titles
    assert any(
        "original" in note["editor"].toPlainText()
        for note in window.tabs
    )


def test_regex_template_enables_regex_search(window, notepad):
    window.current_note()["editor"].setPlainText("id 12345\n")
    pattern = notepad.REGEX_TEMPLATES[-1][1]
    window.apply_regex_template(pattern)
    assert window.regex_check.isChecked()
    assert window.search_input.text() == pattern


LONG_RUSSIAN = (
    "Это достаточно длинный текст на русском языке. "
    "Он содержит много слов, чтобы определить кодировку файла. "
    "Проверка определения кодировки: привет, мир!\n"
)


@pytest.mark.parametrize(
    "codec",
    ["utf-8", "cp1251", "koi8-r", "cp866", "iso8859-5"],
)
def test_decode_text_bytes_detects_single_byte_encodings(notepad, codec):
    raw = LONG_RUSSIAN.encode(codec)
    text, detected = notepad.decode_text_bytes(raw)
    assert text == LONG_RUSSIAN
    assert detected == codec


def test_decode_text_bytes_handles_bom_and_utf16(notepad):
    text, detected = notepad.decode_text_bytes(
        LONG_RUSSIAN.encode("utf-8-sig")
    )
    assert text == LONG_RUSSIAN
    assert detected == "utf-8-sig"

    text, detected = notepad.decode_text_bytes("Hello, world!\n".encode("utf-16"))
    assert text == "Hello, world!\n"
    assert detected == "utf-16"

    text, detected = notepad.decode_text_bytes(
        "Hello, world!\n".encode("utf-16-le")
    )
    assert text == "Hello, world!\n"
    assert detected == "utf-16-le"


def test_decode_text_bytes_binary_falls_back_to_utf8(notepad):
    text, detected = notepad.decode_text_bytes(bytes(range(256)))
    assert detected == "utf-8"
    assert "\ufffd" in text


def test_open_file_keeps_encoding_and_path(window, notepad, tmp_path):
    path = tmp_path / "russian.txt"
    path.write_bytes(LONG_RUSSIAN.encode("cp1251"))
    note = window.open_path_in_new_tab(path)
    assert note is not None
    assert note["encoding"] == "cp1251"
    assert note["file_path"] == str(path)
    assert note["editor"].toPlainText() == LONG_RUSSIAN


def test_save_uses_tab_encoding(window, notepad, tmp_path):
    note = window.current_note()
    note["editor"].setPlainText(LONG_RUSSIAN)
    note["encoding"] = "cp1251"
    path = tmp_path / "saved.txt"
    codec = window.write_text_file(note, path, LONG_RUSSIAN)
    assert codec == "cp1251"
    assert path.read_bytes() == LONG_RUSSIAN.encode("cp1251")
    assert note["file_path"] == str(path)


def test_save_as_preserves_encoding(window, notepad, tmp_path, monkeypatch):
    note = window.current_note()
    note["editor"].setPlainText(LONG_RUSSIAN)
    note["encoding"] = "cp1251"
    cells = {}

    def fake_dialog(_parent, _title, name, filters, selected):
        cells.update(name=name, selected=selected)
        return str(tmp_path / "as.txt"), selected

    monkeypatch.setattr(notepad.QFileDialog, "getSaveFileName", fake_dialog)
    window.on_save_as()
    saved = tmp_path / "as.txt"
    assert saved.read_bytes() == LONG_RUSSIAN.encode("cp1251")
    assert note["encoding"] == "cp1251"
    assert note["file_path"] == str(saved)


def test_reopen_file_with_encoding(window, notepad, tmp_path, monkeypatch):
    path = tmp_path / "reopen.txt"
    path.write_bytes(LONG_RUSSIAN.encode("cp1251"))
    note = window.open_path_in_new_tab(path)
    assert note["encoding"] == "cp1251"

    replacement = "Другой текст в кодировке KOI8-R.\n"
    path.write_bytes(replacement.encode("koi8-r"))
    monkeypatch.setattr(
        notepad.QInputDialog,
        "getItem",
        lambda *args, **kwargs: ("KOI8-R", True),
    )
    window.on_reopen_with_encoding()
    assert note["encoding"] == "koi8-r"
    assert note["editor"].toPlainText() == replacement

    window.save_state()
    data = json.loads(notepad.DATA_FILE.read_text(encoding="utf-8"))
    saved = next(tab for tab in data["tabs"] if tab["id"] == note["id"])
    assert saved["content"] == replacement
    assert saved["encoding"] == "koi8-r"


def test_encoding_survives_save_state(window, notepad, tmp_path):
    path = tmp_path / "state.txt"
    path.write_bytes(LONG_RUSSIAN.encode("cp1251"))
    note = window.open_path_in_new_tab(path)
    window.save_state()
    data = json.loads(notepad.DATA_FILE.read_text(encoding="utf-8"))
    saved = next(tab for tab in data["tabs"] if tab["id"] == note["id"])
    assert saved["encoding"] == "cp1251"
    assert saved["file_path"] == str(path)


def _line_marks(editor):
    """{0-based line: background colour} of the marked whole lines."""
    from PySide6.QtGui import QTextFormat

    document = editor.document()
    marks = {}
    for selection in editor._diff_selections:
        if not selection.format.property(QTextFormat.Property.FullWidthSelection):
            continue
        block = document.findBlock(selection.cursor.selectionStart())
        marks[block.blockNumber()] = selection.format.background().color().name()
    return marks


def _word_marks(editor):
    """{0-based line: [(start, end), …]} of the marked word fragments."""
    from PySide6.QtGui import QTextFormat

    document = editor.document()
    marks = {}
    for selection in editor._diff_selections:
        if selection.format.property(QTextFormat.Property.FullWidthSelection):
            continue
        block = document.findBlock(selection.cursor.selectionStart())
        base = block.position()
        marks.setdefault(block.blockNumber(), []).append(
            (
                selection.cursor.selectionStart() - base,
                selection.cursor.selectionEnd() - base,
            )
        )
    return marks


def _open_pair(window, old_text, new_text):
    left = window.current_note()
    left["editor"].setPlainText(old_text)
    window.set_split_view(True)
    right = window.note_for_index(
        window.pane_widget("right").currentIndex(), "right"
    )
    assert right is not None and right is not left
    right["editor"].setPlainText(new_text)
    return left, right


def test_split_diff_marks_changed_lines(window):
    left, right = _open_pair(window, "alpha\nshared\n", "beta\nshared\n")

    window.compare_panes_action.setChecked(True)
    assert window.split_diff is True
    assert window.compare_panes_action.isChecked()

    palette = left["editor"].diff_palette()
    assert _line_marks(left["editor"]) == {0: palette["modified"]}
    assert _line_marks(right["editor"]) == {0: palette["modified"]}

    # Editing either buffer refreshes the highlight.
    right["editor"].setPlainText("beta\nshared\nmore\n")
    window.refresh_split_diff()
    assert _line_marks(left["editor"]) == {0: palette["modified"]}
    assert _line_marks(right["editor"]) == {
        0: palette["modified"],
        2: palette["added"],
    }

    window.compare_panes_action.setChecked(False)
    assert window.split_diff is False
    assert not left["editor"]._diff_selections
    assert not right["editor"]._diff_selections


def test_split_diff_marks_removed_and_added_lines(window):
    left, right = _open_pair(window, "alpha\nshared\n", "shared\nextra\n")

    window.compare_panes_action.setChecked(True)
    palette = left["editor"].diff_palette()
    assert _line_marks(left["editor"]) == {0: palette["removed"]}
    assert _line_marks(right["editor"]) == {1: palette["added"]}


def test_split_diff_highlights_changed_words(window):
    left, right = _open_pair(
        window,
        "timeout = 30 retries = 5\n",
        "timeout = 45 retries = 5\n",
    )

    window.compare_panes_action.setChecked(True)
    word_color = notepad_diff_word_color(window)
    for note in (left, right):
        colors = {
            selection.format.background().color().name()
            for selection in note["editor"]._diff_selections
        }
        # Line rows use the palette colour, fragments use the strong one.
        colors.discard(note["editor"].diff_palette()["modified"])
        assert colors == {word_color}

    # Only "30" and "45" differ; "retries = 5" is left alone.
    left_fragments = _marked_fragments(left["editor"], 0)
    right_fragments = _marked_fragments(right["editor"], 0)
    assert left_fragments == ["30"]
    assert right_fragments == ["45"]


def notepad_diff_word_color(window):
    from devops_notepad import DIFF_WORD_COLOR

    return DIFF_WORD_COLOR


def notepad_diff_view_palette(window):
    from devops_notepad import diff_view_palette

    return diff_view_palette(window.dark)


def _marked_fragments(editor, number):
    """Text of the word fragments marked on the given line."""
    block = editor.document().findBlockByNumber(number)
    return [
        block.text()[start:end] for start, end in _word_marks(editor)[number]
    ]


def test_split_diff_status_summary(window):
    left, right = _open_pair(window, "alpha\nshared\n", "beta\nshared\nmore\n")
    window.compare_panes_action.setChecked(True)
    assert window.status_left.text() == (
        "Comparison: 1 modified, 1 added, 0 removed"
    )


def test_split_diff_syncs_scroll(window):
    left, right = _open_pair(
        window,
        "\n".join(f"old {i}" for i in range(300)),
        "\n".join(f"new {i}" for i in range(300)),
    )
    window.compare_panes_action.setChecked(True)

    left_bar = left["editor"].verticalScrollBar()
    right_bar = right["editor"].verticalScrollBar()
    left_bar.setValue(left_bar.maximum())
    assert right_bar.value() == right_bar.maximum()

    left_bar.setValue(0)
    assert right_bar.value() == 0

    window.compare_panes_action.setChecked(False)
    left_bar.setValue(left_bar.maximum())
    assert right_bar.value() == 0


def test_split_diff_requires_split_view(window):
    window.set_split_view(False)
    window.compare_panes_action.setChecked(True)
    assert window.split_diff is False
    assert not window.compare_panes_action.isChecked()
    assert "split view" in window.status_left.text().lower()


def test_compare_lines(notepad):
    result = notepad.compare_lines(
        ["a", "b", "c"], ["a", "x", "c", "d"]
    )
    assert result["old_marks"] == {1: "modified"}
    assert result["new_marks"] == {1: "modified", 3: "added"}
    assert result["stats"] == {"modified": 1, "added": 1, "removed": 0}
    kinds = [row["kind"] for row in result["rows"]]
    assert kinds == ["same", "modified", "same", "added"]

    removed = notepad.compare_lines(["gone", "keep"], ["keep"])
    assert removed["old_marks"] == {0: "removed"}
    assert removed["new_marks"] == {}
    assert removed["stats"]["removed"] == 1


def test_split_diff_opens_bottom_panel(window):
    left, right = _open_pair(
        window, "alpha\nshared\n", "alpha\nshared 2\nextra\n"
    )
    assert not window.diff_panel.isVisible()

    window.compare_panes_action.setChecked(True)
    assert window.diff_panel.isVisible()
    assert window.side_diff_action.isChecked()
    assert window.diff_panel_title.text() == (
        f"Diff: {left['title']} ↔ {right['title']}"
    )

    colors = notepad_diff_view_palette(window)
    html = window.diff_panel_view.toHtml()
    assert "<table" in html
    # The changed rows keep their colours after Qt parses the document.
    assert colors["added"] in html
    assert colors["modified"] in html
    assert colors["word"] in html  # changed word fragments

    # The panel follows edits in either buffer.
    right["editor"].setPlainText("alpha\nshared 2\nmore\n")
    window.refresh_split_diff()
    assert "more" in window.diff_panel_view.toPlainText()

    # Closing the panel keeps the line highlighting.
    window.on_close_diff_panel()
    assert not window.diff_panel.isVisible()
    assert not window.side_diff_action.isChecked()
    assert window.split_diff is True

    # The menu action brings it back without touching the highlighting.
    window.side_diff_action.setChecked(True)
    assert window.diff_panel.isVisible()
    assert window.split_diff is True

    # Turning the comparison off hides the panel too.
    window.compare_panes_action.setChecked(False)
    assert not window.diff_panel.isVisible()


def test_side_diff_needs_split_view(window):
    window.set_split_view(False)
    window.side_diff_action.setChecked(True)
    assert not window.diff_panel.isVisible()
    assert not window.side_diff_action.isChecked()
    assert "split view" in window.status_left.text().lower()


def test_split_diff_skips_very_large_buffers(window, notepad):
    lines = "\n".join(str(i) for i in range(notepad.DIFF_MAX_LINES + 1))
    left = window.current_note()
    left["editor"].setPlainText(lines)
    window.set_split_view(True)
    right = window.note_for_index(
        window.pane_widget("right").currentIndex(), "right"
    )
    right["editor"].setPlainText("first\n" + lines)

    window.compare_panes_action.setChecked(True)
    assert window.split_diff is True
    assert not left["editor"]._diff_selections
    assert not right["editor"]._diff_selections
    assert "too large" in window.status_left.text().lower()


def test_text_transform_helpers(notepad):
    assert notepad.sort_lines("b\na\n") == "a\nb\n"
    assert notepad.sort_lines("b\na", reverse=True) == "b\na"
    assert notepad.dedupe_lines("a\nb\na\nc") == "a\nb\nc"
    assert notepad.remove_empty_lines("a\n\n b \n\t\nc\n") == "a\n b \nc\n"
    assert notepad.trim_trailing_spaces("a  \nb\t\n") == "a\nb\n"
    assert notepad.tabs_to_spaces("a\tb") == "a    b"
    assert notepad.reverse_lines("a\nb\n") == "b\na\n"

    assert notepad.to_snake_case("XMLParser") == "xml_parser"
    assert notepad.to_kebab_case("snake_case") == "snake-case"
    assert notepad.to_camel_case("http_server-name") == "httpServerName"
    assert notepad.to_title_case("hello world") == "Hello World"
    assert notepad.to_sentence_case("HELLO WORLD") == "Hello world"


def test_encoding_helpers(notepad):
    assert notepad.hex_encode("AB") == "4142"
    assert notepad.hex_decode("41 0x42") == "AB"
    assert notepad.escape_json_string('a"b\n') == 'a\\"b\\n'
    assert notepad.unescape_json_string('a\\"b\\n') == 'a"b\n'
    assert notepad.hash_text("abc", "md5") == (
        "900150983cd24fb0d6963f7d28e17f72"
    )
    assert notepad.hash_text("abc", "sha256") == hashlib.sha256(
        b"abc"
    ).hexdigest()


def test_yaml_json_helpers(notepad):
    if not notepad.HAS_YAML:
        pytest.skip("PyYAML is not installed")
    assert json.loads(notepad.yaml_to_json("a: 1\nb: [2, 3]\n")) == {
        "a": 1,
        "b": [2, 3],
    }
    assert notepad.json_to_yaml('{"a": 1}') == "a: 1\n"
    assert json.loads(notepad.csv_to_json("name,port\napi,8080\n")) == [
        {"name": "api", "port": "8080"}
    ]
    assert "<root>" in notepad.format_xml_text("<root><a>1</a></root>")
    notepad.validate_json_text('{"a": 1}')
    with pytest.raises(Exception):
        notepad.validate_json_text("{")


def test_kubernetes_name_validation(notepad):
    assert notepad.validate_kubernetes_name("api-server") == "api-server"
    assert (
        notepad.validate_kubernetes_name("app.example.com", subdomain=True)
        == "app.example.com"
    )
    with pytest.raises(ValueError):
        notepad.validate_kubernetes_name("Api_Server")
    with pytest.raises(ValueError):
        notepad.validate_kubernetes_name("a" * 64)


def test_ip_network_helpers(notepad):
    report = notepad.ip_network_report("10.0.0.5/24")
    assert "Network: 10.0.0.0" in report
    assert "Host range: 10.0.0.1 – 10.0.0.254" in report
    assert "Usable hosts: 254" in report
    assert "Private: yes" in report

    report = notepad.ip_network_report("192.168.1.10")
    assert "Address: 192.168.1.10" in report
    assert "Prefix length: /32" in report

    # Large networks are computed arithmetically, not by listing every host.
    report = notepad.ip_network_report("10.0.0.0/8")
    assert "Host range: 10.0.0.1 – 10.255.255.254" in report
    assert "Usable hosts: 16777214" in report

    report = notepad.ip_network_report("2001:db8::1/64")
    assert "IPv6" in report
    assert "2001:db8::1" in report

    assert notepad.extract_ips(
        "first 10.0.0.1 then 2001:db8::1 and 10.0.0.1 again"
    ) == ["10.0.0.1", "2001:db8::1"]


def test_url_helpers(notepad):
    text = (
        "See https://example.com/a?b=1, and http://x.test:8080/path."
    )
    assert notepad.extract_urls(text) == [
        "https://example.com/a?b=1",
        "http://x.test:8080/path",
    ]

    report = notepad.parse_url_text(
        "https://user:pass@example.com:8443/a/b?x=1&y=two#frag"
    )
    assert "Scheme: https" in report
    assert "Host: example.com" in report
    assert "Port: 8443" in report
    assert "Path: /a/b" in report
    assert "x = 1" in report
    assert "y = two" in report
    assert "Password: ****" in report
    assert "Fragment: frag" in report

    with pytest.raises(ValueError):
        notepad.parse_url_text("not a url")


def test_port_lookup(notepad):
    assert notepad.port_lookup("443") == "443/tcp: https"
    assert "22/tcp: ssh" in notepad.port_lookup("ssh")
    assert "6443/tcp: kubernetes-api" in notepad.port_lookup(
        "kubernetes-api"
    )
    with pytest.raises(ValueError):
        notepad.port_lookup("no-such-service")


def test_random_password_and_uuid7(notepad):
    password = notepad.random_password(24)
    assert len(password) == 24
    assert any(char.islower() for char in password)
    assert any(char.isupper() for char in password)
    assert any(char.isdigit() for char in password)
    assert any(not char.isalnum() for char in password)

    generated = uuid.UUID(notepad.uuid7())
    assert generated.version == 7
    assert generated.variant == uuid.RFC_4122

    only_digits = notepad.random_password(16, letters=False, digits=True, symbols=False)
    assert len(only_digits) == 16
    assert only_digits.isdigit()

    only_letters = notepad.random_password(12, letters=True, digits=False, symbols=False)
    assert len(only_letters) == 12
    assert only_letters.isalpha() and only_letters.isascii()

    only_symbols = notepad.random_password(10, letters=False, digits=False, symbols=True)
    assert len(only_symbols) == 10
    assert all(char in notepad.PASSWORD_SYMBOLS for char in only_symbols)

    with pytest.raises(ValueError):
        notepad.random_password(10, letters=False, digits=False, symbols=False)


def test_random_password_inserts_into_active_tab(window, notepad, monkeypatch):
    from PySide6.QtWidgets import QDialog, QPlainTextEdit

    note = window.current_note()
    editor = note["editor"]
    editor.setPlainText("ab")
    cursor = editor.textCursor()
    cursor.setPosition(1)
    editor.setTextCursor(cursor)

    def accept_dialog(dialog):
        # Simulate a user choosing digits and symbols only, length 12.
        for widget in dialog.findChildren(QPlainTextEdit):
            if widget.isReadOnly():
                widget.setPlainText("7#9!2$4%6^")
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(notepad.QDialog, "exec", accept_dialog)
    window.on_random_password()
    assert editor.toPlainText() == "a7#9!2$4%6^b"
    assert notepad.QApplication.clipboard().text() == "7#9!2$4%6^"

    monkeypatch.setattr(
        notepad.QDialog, "exec", lambda dialog: QDialog.DialogCode.Rejected
    )
    window.on_random_password()
    assert editor.toPlainText() == "a7#9!2$4%6^b"


def test_password_options_and_passphrase(notepad):
    with pytest.raises(ValueError):
        notepad.random_password(
            10, digits=True, letters=False, symbols=False,
            exclude="0123456789",
        )

    safe = notepad.random_password(40, ambiguous=True, exclude="!@#")
    assert not any(char in "0O1lI|`'\"" for char in safe)
    assert not any(char in "!@#" for char in safe)
    assert any(char.isdigit() for char in safe)

    assert notepad.password_entropy_bits(20, 94) > 0
    assert notepad.password_strength(30) == 'Weak'
    assert notepad.password_strength(120) == 'Very strong'

    words = ("alpha", "bravo", "charlie", "delta")
    phrase = notepad.random_passphrase(
        words=3, separator=":", capitalize=True, digits=True, wordlist=words
    )
    assert len(phrase.split(":")) == 3
    assert all(part[:1].isupper() for part in phrase.split(":"))
    assert sum(part[-1:].isdigit() for part in phrase.split(":")) == 1


def test_random_token_respects_insert_option(window, notepad, monkeypatch):
    editor = window.current_note()["editor"]
    editor.setPlainText("x")
    cursor = editor.textCursor()
    cursor.setPosition(1)
    editor.setTextCursor(cursor)
    monkeypatch.setattr(
        window, "prompt_generated_number", lambda *args, **kwargs: (16, True)
    )
    window.on_random_token("hex")
    token = notepad.QApplication.clipboard().text()
    assert len(token) == 32
    assert editor.toPlainText() == "x" + token


def test_ssh_fingerprints(notepad):
    raw = b"hello"
    blob = base64.b64encode(raw).decode("ascii")
    report = notepad.ssh_fingerprints(
        f"ssh-ed25519 {blob} user@host"
    )
    digest = hashlib.md5(raw).hexdigest()
    expected_md5 = ":".join(
        digest[index:index + 2] for index in range(0, len(digest), 2)
    )
    expected_sha = base64.b64encode(
        hashlib.sha256(raw).digest()
    ).decode("ascii").rstrip("=")
    assert "Type: ssh-ed25519" in report
    assert f"MD5: {expected_md5}" in report
    assert f"SHA256: {expected_sha}" in report
    assert "Comment: user@host" in report

    with pytest.raises(ValueError):
        notepad.ssh_fingerprints("not a key")


def test_certificate_info(notepad):
    if not notepad.HAS_CRYPTOGRAPHY:
        pytest.skip("cryptography is not installed")
    import datetime as dt

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "buf.test")]
    )
    now = dt.datetime.now(dt.timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=1))
        .not_valid_after(now + dt.timedelta(days=30))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("buf.test")]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    pem = certificate.public_bytes(serialization.Encoding.PEM).decode()
    report = notepad.certificate_info(pem)
    assert "Subject: CN=buf.test" in report
    assert "Issuer: CN=buf.test" in report
    assert "SAN DNS: buf.test" in report
    assert "Status: valid" in report


def test_tools_menu_has_utility_groups(window):
    menu_bar = window.menuBar()
    tools = next(
        action.menu()
        for action in menu_bar.actions()
        if action.text() == "Tools"
    )
    groups = [
        action.text() for action in tools.actions() if action.menu() is not None
    ]
    for label in (
        "Text",
        "Convert",
        "Data",
        "Network",
        "Generate",
        "Hashes",
        "Linux",
        "Compare with tab",
        "Encryption",
    ):
        assert label in groups

    linux = next(
        action.menu()
        for action in tools.actions()
        if action.text() == "Linux"
    )
    linux_labels = [
        action.text() for action in linux.actions() if action.text()
    ]
    assert "chmod calculator…" in linux_labels
    assert "Cron expression…" in linux_labels


def test_more_text_helpers(notepad):
    assert notepad.sort_unique_lines("b\na\nb\n") == "a\nb\n"
    assert notepad.sort_unique_lines("a\nc\nb", reverse=True) == "c\nb\na"
    assert notepad.number_lines("a\nb") == "1  a\n2  b"
    assert notepad.number_lines("a\nb", start=9) == " 9  a\n10  b"
    assert sorted(notepad.shuffle_lines("a\nb\nc").split()) == ["a", "b", "c"]
    assert notepad.strip_ansi("\x1b[31mred\x1b[0m plain") == "red plain"
    assert notepad.collapse_blank_lines("a\n\n\n\nb\n\n") == "a\n\nb\n"
    assert notepad.join_lines("a\nb\nc") == "a,b,c"
    assert notepad.join_lines("a\nb\nc", ", ") == "a, b, c"
    assert notepad.join_lines("  a  \n\nb\t\n", ";") == "a;b"
    paths = (
        "cart/ms-changeorder/changeorder-api\n"
        "cart/ms-order-client/order-client-api\n"
        "red-team/comm-notification-service\n"
    )
    assert notepad.join_lines(paths) == (
        "cart/ms-changeorder/changeorder-api,"
        "cart/ms-order-client/order-client-api,"
        "red-team/comm-notification-service"
    )
    assert notepad.split_lines("a, b ,,c", ",") == "a\nb\nc"
    assert notepad.quote_lines('a\n"b"') == '"a",\n"\\"b\\""'


def test_join_lines_tool_replaces_selection_with_custom_separator(
    window, notepad, monkeypatch
):
    from PySide6.QtGui import QTextCursor

    note = window.current_note()
    editor = note["editor"]
    lines = (
        "cart/ms-changeorder/changeorder-api\n"
        "cart/ms-order-client/order-client-api\n"
        "red-team/comm-notification-service"
    )
    editor.setPlainText("before\n" + lines + "\nafter\n")
    document = editor.document()
    start = document.findBlockByNumber(1).position()
    end = document.findBlockByNumber(3).position() + len(
        "red-team/comm-notification-service"
    )
    cursor = editor.textCursor()
    cursor.setPosition(start)
    cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)

    defaults = []

    def fake_get_text(*args, **kwargs):
        defaults.append(kwargs.get("text"))
        return "|", True

    monkeypatch.setattr(notepad.QInputDialog, "getText", fake_get_text)
    window.on_join_lines()

    assert defaults == [","]
    assert editor.toPlainText() == (
        "before\n"
        "cart/ms-changeorder/changeorder-api|"
        "cart/ms-order-client/order-client-api|"
        "red-team/comm-notification-service\n"
        "after\n"
    )



def test_file_explorer_toggle_and_open(window, notepad, tmp_path):
    sample = tmp_path / "note.txt"
    sample.write_text("hello", encoding="utf-8")

    assert window.explorer_visible is True
    assert window.explorer_panel.isVisible()
    assert window.explorer_action.isChecked()

    window.set_explorer_visible(False, save=False)
    assert window.explorer_visible is False
    assert not window.explorer_panel.isVisible()
    assert not window.explorer_action.isChecked()

    window.set_explorer_visible(True, save=False)
    window.set_explorer_root(str(tmp_path), save=False)
    assert window.explorer_path == str(tmp_path)
    assert window.explorer_path_edit.text() == str(tmp_path)

    index = window.explorer_model.index(str(sample))
    window.on_explorer_activated(index)
    opened = window.current_note()
    assert opened is not None
    assert opened.get("file_path") == str(sample)


def test_backup_creates_and_prunes(window, notepad, tmp_path, monkeypatch):
    import os

    config_dir = tmp_path / "cfg"
    config_dir.mkdir()
    data_file = config_dir / "notes.json"
    backup_dir = config_dir / "backups"
    monkeypatch.setattr(notepad, "CONFIG_DIR", config_dir)
    monkeypatch.setattr(notepad, "DATA_FILE", data_file)

    window.backup_enabled = True
    window.backup_retention_days = 30
    window._last_backup_signature = None
    window.save_state()

    path = window.create_backup(force=True)
    assert path is not None
    assert path.exists()
    assert path.parent == backup_dir
    assert path.read_bytes() == data_file.read_bytes()

    # unchanged content is not duplicated by auto-backup
    assert window.create_backup(force=False) is None

    # old backups are pruned by retention
    old = backup_dir / "notes-20000101-000000.json"
    old.write_text("old", encoding="utf-8")
    os.utime(old, (1, 1))
    window.prune_backups()
    assert not old.exists()
    assert path.exists()


def test_more_convert_helpers(notepad):
    encoded = notepad.base64url_encode("hello?")
    assert encoded == "aGVsbG8_"
    assert notepad.base64url_decode(encoded) == "hello?"
    assert notepad.html_encode('<a href="x">') == (
        "&lt;a href=&quot;x&quot;&gt;"
    )
    assert notepad.html_decode("&lt;a&gt;&amp;") == "<a>&"
    assert notepad.csv_to_markdown("name,port\napi,8080\n") == (
        "| name | port |\n| --- | --- |\n| api | 8080 |"
    )
    lines = '{"a": 1}\n{"b": 2}\n'
    assert json.loads(notepad.jsonl_to_json(lines)) == [
        {"a": 1},
        {"b": 2},
    ]
    assert notepad.json_to_jsonl('[{"a": 1}, {"b": 2}]') == lines
    assert json.loads(
        notepad.dotenv_to_json("A=1\n# c\nexport B='two words'\n")
    ) == {"A": "1", "B": "two words"}
    assert notepad.json_to_dotenv('{"A": "1", "B": "two words"}') == (
        'A=1\nB="two words"\n'
    )
    assert json.loads(
        notepad.query_to_json("https://x.test/?a=1&b=2&b=3")
    ) == {"a": "1", "b": ["2", "3"]}
    assert notepad.json_to_query('{"a": "1", "b": [2, 3]}') == (
        "a=1&b=2&b=3"
    )


def test_toml_helper(notepad):
    if not notepad.HAS_TOML:
        with pytest.raises(RuntimeError):
            notepad.toml_to_json("a = 1\n")
        return
    assert json.loads(notepad.toml_to_json("a = 1\n[b]\nc = true\n")) == {
        "a": 1,
        "b": {"c": True},
    }


def test_more_data_helpers(notepad):
    assert notepad.minify_json_text('{"a": 1, "b": [2, 3]}') == (
        '{"a":1,"b":[2,3]}'
    )
    assert notepad.minify_xml_text(
        "<root>\n  <a>1</a>\n</root>\n"
    ) == "<root><a>1</a></root>"

    if not notepad.HAS_YAML:
        pytest.skip("PyYAML is not installed")
    manifest = (
        "apiVersion: v1\nkind: Service\nmetadata:\n"
        "  name: api\n  namespace: prod\n---\n"
        "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n"
        "  name: web\nspec:\n  template:\n    spec:\n"
        "      containers:\n"
        "        - name: app\n          image: nginx:1.25\n"
        "        - name: side\n          image: busybox\n"
    )
    assert notepad.kubernetes_resources(manifest) == (
        "Service/api (namespace: prod)\nDeployment/web"
    )
    assert notepad.kubernetes_images(manifest) == "nginx:1.25\nbusybox"
    with pytest.raises(ValueError):
        notepad.kubernetes_resources("a: 1\n")

    assert notepad.extract_emails(
        "a@x.test, b@y.test and a@x.test again"
    ) == ["a@x.test", "b@y.test"]


def test_more_network_helpers(notepad):
    assert notepad.split_network("10.0.0.0/24", 26) == [
        "10.0.0.0/26",
        "10.0.0.64/26",
        "10.0.0.128/26",
        "10.0.0.192/26",
    ]
    with pytest.raises(ValueError):
        notepad.split_network("10.0.0.0/24", 8)
    assert notepad.summarize_networks(
        "10.0.0.0/25 and 10.0.0.128/25"
    ) == ["10.0.0.0/24"]

    report = notepad.mac_report("aa-bb-cc-dd-ee-ff")
    assert "Colon: aa:bb:cc:dd:ee:ff" in report
    assert "Cisco: aabb.ccdd.eeff" in report
    assert "Locally administered: yes" in report
    assert notepad.extract_macs(
        "aa:bb:cc:dd:ee:ff then AABB.CCDD.EEFF"
    ) == ["aa:bb:cc:dd:ee:ff"]

    report = notepad.http_status_report("404")
    assert "Name: Not Found" in report
    assert "Category: Client error" in report
    with pytest.raises(ValueError):
        notepad.http_status_report("999")

    assert notepad.extract_hosts(
        "https://a.test/x and http://b.test:8080/y and https://a.test/z"
    ) == ["a.test", "b.test"]


def test_more_generate_and_hash_helpers(notepad):
    hex_token = notepad.random_hex_token(8)
    assert len(hex_token) == 16
    int(hex_token, 16)
    base64_token = notepad.random_base64_token(8)
    assert len(base64.urlsafe_b64decode(base64_token + "==")) == 8
    assert 1024 <= notepad.random_port() <= 65535
    with pytest.raises(ValueError):
        notepad.random_port(100, 10)

    assert notepad.hmac_text("abc", "key", "sha256") == (
        "9c196e32dc0175f86f4b1cb89289d6619de6bee699e4c378e68309ed97a1a6ab"
    )


def test_linux_helpers(notepad):
    report = notepad.chmod_report("755")
    assert "Octal: 755" in report
    assert "Symbolic: rwxr-xr-x" in report
    assert "Owner: read, write, execute" in report
    assert "Special: none" in report

    report = notepad.chmod_report("rwxr-xr-x")
    assert "Octal: 755" in report

    report = notepad.chmod_report("4755")
    assert "Symbolic: rwsr-xr-x" in report
    assert "setuid" in report

    with pytest.raises(ValueError):
        notepad.chmod_report("999")

    report = notepad.cron_report("*/15 9-17 * * MON-FRI")
    assert "Minute: 0, 15, 30, 45" in report
    assert "Hour: 9, 10, 11, 12, 13, 14, 15, 16, 17" in report
    assert "Weekday: 1, 2, 3, 4, 5" in report

    report = notepad.cron_report("@daily")
    assert "Macro: @daily" in report
    assert "Expression: 0 0 * * *" in report

    report = notepad.cron_report("5/10 * * * *")
    assert "Minute: 5, 15, 25, 35, 45, 55" in report

    with pytest.raises(ValueError):
        notepad.cron_report("0 0 * *")


def test_more_text_tool_handlers_edit_in_place(window):
    note = window.current_note()
    note["editor"].setPlainText("b\na\nb\n")
    window.on_sort_unique_lines(False)
    assert note["editor"].toPlainText() == "a\nb\n"

    window.on_number_lines()
    assert note["editor"].toPlainText() == "1  a\n2  b\n"



def test_text_tool_handlers_edit_in_place(window):
    note = window.current_note()
    note["editor"].setPlainText("b\na\nb\n")
    window.on_sort_lines(False)
    assert note["editor"].toPlainText() == "a\nb\nb\n"

    window.on_dedupe_lines()
    assert note["editor"].toPlainText() == "a\nb\n"

    window.on_change_case("snake")
    assert note["editor"].toPlainText() == "a_b"

    window.on_change_case("upper")
    assert note["editor"].toPlainText() == "A_B"


def test_extract_ips_opens_a_tab(window):
    note = window.current_note()
    note["editor"].setPlainText("host1 10.0.0.1\nhost2 192.168.1.5\n")
    before = len(window.tabs)
    window.on_extract_ips()
    assert len(window.tabs) == before + 1
    assert window.current_note()["editor"].toPlainText() == (
        "10.0.0.1\n192.168.1.5"
    )


def test_indentation_issues_for_python(notepad):
    mixed = notepad.indentation_issues("a\n \tb\n", "")
    assert mixed and mixed[0][0] == 2
    assert "tabs" in mixed[0][3].lower()

    broken = notepad.indentation_issues("if True:\n    a = 1\n  b = 2\n", "python")
    assert broken
    assert broken[0][0] == 3
    assert "indentation" in broken[0][3].lower()

    assert notepad.indentation_issues("if True:\n    a = 1\n", "python") == []


def test_indentation_issues_for_yaml_and_makefile(notepad):
    tabs = notepad.indentation_issues("a:\n\tb: 1\n", "yaml")
    assert tabs and tabs[0][0] == 2
    assert "yaml" in tabs[0][3].lower()

    broken = notepad.indentation_issues("a: [1, 2\n", "yaml")
    assert broken
    assert "yaml" in broken[0][3].lower()

    recipe = notepad.indentation_issues("all:\n    echo hi\n", "make")
    assert recipe and recipe[0][0] == 2
    assert notepad.indentation_issues("all:\n\techo hi\n", "make") == []


def test_lint_marks_follow_editor_changes(window, notepad):
    note = window.current_note()
    window.set_language(note, "python")
    note["editor"].setPlainText("if True:\n    a = 1\n  b = 2\n")
    window.refresh_lint(note)
    assert note["editor"]._lint_selections

    window.lint_action.setChecked(False)
    assert not window.lint_highlight
    assert not note["editor"]._lint_selections
    window.save_state()
    assert json.loads(notepad.DATA_FILE.read_text(encoding="utf-8"))[
        "lint_highlight"
    ] is False

    window.lint_action.setChecked(True)
    assert window.lint_highlight
    assert note["editor"]._lint_selections


def test_report_issue_parser(notepad):
    report = (
        "Check: 3 issue(s)\n"
        "Line 2: [error] missing value\n"
        "Line 2: [warning] also suspicious\n"
        "Line 5: secret token\n"
    )
    assert notepad.report_issues(report) == [
        (2, "error", "missing value; also suspicious"),
        (5, "warning", "secret token"),
    ]
    assert notepad.report_issues(
        "First error: line 3\nLast error: line 7\n"
    ) == [(3, "error", "First error"), (7, "error", "Last error")]


def test_report_issues_are_highlighted_in_the_buffer(window, notepad):
    note = window.current_note()
    text = (
        "FROM python:latest\n"
        "ADD . /app\n"
        "RUN apt-get install -y curl\n"
        "ENV DB_PASSWORD=hunter2\n"
        'CMD ["python", "app.py"]\n'
    )
    note["editor"].setPlainText(text)
    window.report_tool("Dockerfile lint", notepad.dockerfile_report, text)
    selections = note["editor"]._issue_selections
    assert selections
    assert all(item.format.toolTip() for item in selections)
    assert "highlighted in the buffer" in window.status_left.text()

    note["editor"].insertPlainText("x")
    assert not note["editor"]._issue_selections


def test_report_issues_offset_for_a_selection(window, notepad):
    from PySide6.QtGui import QTextCursor

    note = window.current_note()
    editor = note["editor"]
    editor.setPlainText(
        "FROM python:3.12\n"
        "FROM python:latest\n"
        "USER app\n"
        'CMD ["python", "app.py"]\n'
    )
    document = editor.document()
    start = document.findBlockByNumber(1).position()
    end = document.findBlockByNumber(3).position() + len('CMD ["python", "app.py"]')
    cursor = editor.textCursor()
    cursor.setPosition(start)
    cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)
    selected = cursor.selectedText().replace("\u2029", "\n")
    window.report_tool("Dockerfile lint", notepad.dockerfile_report, selected)
    blocks = [
        item.cursor.blockNumber() + 1 for item in editor._issue_selections
    ]
    assert blocks == [2]


def test_validate_json_highlights_the_error_line(window, notepad, monkeypatch):
    note = window.current_note()
    note["editor"].setPlainText('{"a": }\n')
    monkeypatch.setattr(
        notepad.QMessageBox, "warning", lambda *args, **kwargs: None
    )
    window.on_validate_json()
    assert note["editor"]._issue_selections
    assert note["editor"]._issue_selections[0].format.toolTip()


def test_dockerfile_report(notepad):
    text = (
        "FROM python:latest\n"
        "ADD . /app\n"
        "RUN apt-get install -y curl\n"
        "ENV DB_PASSWORD=hunter2\n"
        'CMD ["python", "app.py"]\n'
    )
    report = notepad.dockerfile_report(text)
    assert "unpinned image" in report
    assert "ADD is used" in report
    assert "--no-install-recommends" in report
    assert "possible secret" in report
    assert "no USER instruction" in report

    clean = notepad.dockerfile_report(
        "FROM python:3.12-slim\nUSER app\n"
        'CMD ["python", "app.py"]\n'
    )
    assert "no issues found" in clean


def test_compose_report(notepad):
    text = """services:
  web:
    image: nginx:latest
    ports: ["80:80"]
    depends_on: [db]
  db:
    image: postgres:16
    environment:
      POSTGRES_PASSWORD: secret
    privileged: true
"""
    report = notepad.compose_report(text)
    assert "Compose services: 2" in report
    assert "nginx:latest" in report
    assert "depends_on: db" in report
    assert "image tag is not pinned" in report
    assert "privileged mode" in report
    assert "Line 3:" in report
    assert "Line 10:" in report


def test_ci_report_and_templates(notepad):
    github = """name: CI
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pytest
"""
    report = notepad.ci_report(github)
    assert "GitHub Actions" in report
    assert "runs-on: ubuntu-latest" in report
    assert "actions/checkout@v4" in report

    gitlab = """stages: [test]
test:
  stage: test
  image: python:3.12
  script:
    - pytest
"""
    report = notepad.ci_report(gitlab)
    assert "GitLab CI" in report
    assert "stage: test" in report

    assert "jobs:" in notepad.ci_template("github", "python")
    assert "stages:" in notepad.ci_template("gitlab", "node")
    assert "docker build" in notepad.ci_template("gitlab", "docker")


def test_log_report_and_filter(notepad):
    text = (
        "2024-01-01 10:00:00 INFO started\n"
        "2024-01-01 10:00:01 WARNING slow\n"
        "2024-01-01 10:00:02 ERROR db down\n"
        "2024-01-01 10:00:03 ERROR db down\n"
    )
    report = notepad.log_report(text)
    assert "ERROR 2" in report
    assert "WARN 1" in report
    assert "First error: line 3" in report

    filtered = notepad.filter_log_lines(text, "ERROR")
    assert filtered.count("ERROR") == 2
    assert "INFO" not in filtered
    assert notepad.filter_log_lines(text, "TRACE") == ""
    assert "No log levels detected" in notepad.log_report("plain text\n")


def test_access_log_report(notepad):
    text = (
        '10.0.0.1 - - [01/Jan/2024:10:00:00 +0000] '
        '"GET / HTTP/1.1" 200 512 "-" "curl"\n'
        '10.0.0.2 - - [01/Jan/2024:10:00:01 +0000] '
        '"GET /api HTTP/1.1" 500 128 "-" "curl"\n'
    )
    report = notepad.access_log_report(text)
    assert "2 request(s)" in report
    assert "500 1" in report
    assert "Errors (4xx/5xx): 1" in report
    assert "/api 1" in report
    assert "First error: line 2" in report


def test_curl_to_code(notepad):
    curl = (
        "curl -X POST https://api.example.com/v1 "
        "-H 'Content-Type: application/json' "
        "-d '{\"a\": 1}' -u user:pass"
    )
    python = notepad.curl_to_code(curl, "python")
    assert "requests.request" in python
    assert '"POST"' in python
    assert "json=data" in python
    assert 'auth=("user", "pass")' in python

    javascript = notepad.curl_to_code(curl, "javascript")
    assert "fetch(" in javascript
    assert "JSON.stringify" in javascript
    assert "btoa" in javascript

    go = notepad.curl_to_code(curl, "go")
    assert "http.NewRequest" in go
    assert "SetBasicAuth" in go
    assert "Content-Type" in go


def test_listening_ports_and_dns_reports(notepad):
    ss = """Netid State Recv-Q Send-Q Local Address:Port Peer Address:Port Process
tcp LISTEN 0 4096 0.0.0.0:22 0.0.0.0:* users:(("sshd",pid=123,fd=3))
udp UNCONN 0 0 0.0.0.0:68 0.0.0.0:* users:(("dhclient",pid=789,fd=8))
"""
    report = notepad.listening_ports_report(ss)
    assert "22/tcp" in report
    assert "sshd (pid 123)" in report
    assert "68/udp" in report

    netstat = """Proto Recv-Q Send-Q Local Address Foreign Address State PID/Program
tcp 0 0 0.0.0.0:80 0.0.0.0:* LISTEN 100/nginx
"""
    assert "nginx (pid 100)" in notepad.listening_ports_report(netstat)

    dig = """;; ANSWER SECTION:
example.com. 300 IN A 93.184.216.34
example.com. 300 IN MX 10 mail.example.com.
"""
    dns = notepad.dns_report(dig)
    assert "A example.com." in dns
    assert "93.184.216.34" in dns
    assert "MX example.com." in dns

    nslookup = """Name: example.org
Address: 192.0.2.10
"""
    assert "192.0.2.10" in notepad.dns_report(nslookup)


def test_dotenv_report(notepad):
    text = (
        "export FOO=bar\n"
        "DUP=1\n"
        "DUP=2\n"
        "EMPTY=\n"
        "BAD-KEY=x\n"
        'UNTERM="abc\n'
    )
    report = notepad.dotenv_report(text)
    assert "duplicate key: DUP" in report
    assert "empty value: EMPTY" in report
    assert "invalid key name: BAD-KEY" in report
    assert "unterminated quote" in report
    assert "no issues found" in notepad.dotenv_report("A=1\nB=two\n")


def test_kubernetes_audit(notepad):
    text = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  template:
    spec:
      containers:
        - name: web
          image: nginx:latest
"""
    report = notepad.k8s_audit_report(text)
    assert "Deployment/web" in report
    assert "unpinned image" in report
    assert "no resources.limits" in report
    assert "no readinessProbe" in report
    assert "no livenessProbe" in report
    assert "Line 10:" in report


def test_secret_scan_and_mask(notepad):
    token = "ghp_" + "a" * 36
    private_key = (
        "-----BEGIN PRIVATE KEY-----\n"
        "c2VjcmV0\n"
        "-----END PRIVATE KEY-----"
    )
    text = (
        f"AWS=AKIAIOSFODNN7EXAMPLE\n"
        f"token = {token}\n"
        f"{private_key}\n"
    )
    report = notepad.secret_scan_report(text)
    assert "potential secret" in report
    assert token not in report
    assert "ghp_…" in report

    masked = notepad.mask_secrets_text(text)
    assert token not in masked
    assert "c2VjcmV0" not in masked
    assert "PRIVATE KEY" not in masked
    assert masked.count("***") >= 3

    assert notepad.mask_secrets_text("hello world") == "hello world"


def test_config_key_diff(notepad):
    left = '{"db": {"host": "localhost", "password": "one"}, "new": 1}'
    right = '{"db": {"host": "db.internal", "password": "two"}, "old": 2}'
    report = notepad.config_key_diff(left, right)
    assert "Only in current" in report
    assert "new" in report
    assert "Only in clipboard" in report
    assert "old" in report
    assert "db.host" in report
    assert "db.password: *** → ***" in report
    assert "one" not in report

    same = notepad.config_key_diff("A=1\nB=2\n", "B=2\nA=1\n")
    assert "no differences" in same


def test_devops_menu_actions_exist(window):
    from PySide6.QtGui import QAction

    texts = {action.text() for action in window.findChildren(QAction)}
    for label in (
        "Dockerfile lint",
        "Compose summary",
        "CI pipeline summary",
        "Generate GitHub Actions…",
        "Log summary",
        "Filter by level…",
        "Listening ports summary",
        "DNS answer summary",
        ".env check",
        "Kubernetes manifest audit",
        "Scan for secrets",
        "Mask secrets",
        "Config keys: compare with clipboard",
    ):
        assert label in texts


def test_mask_secrets_handler(window):
    note = window.current_note()
    note["editor"].setPlainText("password = hunter2\n")
    window.on_mask_secrets()
    assert "hunter2" not in note["editor"].toPlainText()
    assert "***" in note["editor"].toPlainText()


def test_build_iptables_command(notepad):
    basic = notepad.build_iptables_command()
    assert basic == "iptables -t filter -A INPUT -j ACCEPT"

    ssh = notepad.build_iptables_command(
        protocol="tcp",
        source="10.0.0.0/8",
        destination_port="22",
        states=["new", "ESTABLISHED", "NEW"],
        target="accept",
        comment="allow ssh",
    )
    assert ssh == (
        "iptables -t filter -A INPUT -p tcp -s 10.0.0.0/8 --dport 22 "
        "-m conntrack --ctstate NEW,ESTABLISHED "
        "-m comment --comment 'allow ssh' -j ACCEPT"
    )

    negated = notepad.build_iptables_command(
        protocol="tcp",
        source="192.168.0.0/24",
        source_negate=True,
        destination_port="8000:8100",
        target="REJECT",
        reject_with="tcp-reset",
        in_interface="eth0",
    )
    assert "'!' -s 192.168.0.0/24" in negated
    assert "--dport 8000:8100" in negated
    assert "-i eth0" in negated
    assert "--reject-with tcp-reset" in negated

    nat = notepad.build_iptables_command(
        action="insert",
        position=2,
        ipv6=True,
        table="nat",
        chain="PREROUTING",
        protocol="tcp",
        destination_port="80",
        target="DNAT",
        to_destination="[2001:db8::10]:8080",
        sudo=True,
    )
    assert nat == (
        "sudo ip6tables -t nat -I PREROUTING 2 -p tcp --dport 80 "
        "-j DNAT --to-destination '[2001:db8::10]:8080'"
    )

    log = notepad.build_iptables_command(
        target="LOG", log_prefix="DROP: ", log_level="warning"
    )
    assert "--log-prefix 'DROP: '" in log
    assert "--log-level warning" in log

    masquerade = notepad.build_iptables_command(
        table="nat",
        chain="POSTROUTING",
        out_interface="eth0",
        target="MASQUERADE",
        to_ports="1024:65535",
    )
    assert masquerade.endswith("-o eth0 -j MASQUERADE --to-ports 1024:65535")


def test_build_iptables_command_validation(notepad):
    cases = (
        {"protocol": "icmp", "destination_port": "22"},
        {"source": "10.0.0.1", "ipv6": True},
        {"destination": "not-an-ip"},
        {"chain": ""},
        {"table": "unknown"},
        {"target": "SNAT"},
        {"target": "DNAT"},
        {"target": "REJECT", "reject_with": "nope"},
        {"target": "LOG", "log_level": "loud"},
        {"destination_port": "70000", "protocol": "tcp"},
        {"destination_port": "100:200:300", "protocol": "tcp"},
        {"comment": "x" * 257},
    )
    for kwargs in cases:
        with pytest.raises(ValueError):
            notepad.build_iptables_command(**kwargs)

    assert notepad.build_iptables_command(
        protocol="tcp",
        source_port="1024-2048",
        destination_port="22,80",
    ) == (
        "iptables -t filter -A INPUT -p tcp --sport 1024:2048 "
        "--dport 22,80 -j ACCEPT"
    )


def test_iptables_dialog(window, notepad):
    dialog = notepad.IptablesRuleDialog(window)
    assert dialog.command == "iptables -t filter -A INPUT -j ACCEPT"

    dialog.action_combo.setCurrentIndex(1)
    dialog.position_spin.setValue(3)
    dialog.protocol_combo.setCurrentText("tcp")
    dialog.source_edit.setText("10.0.0.0/8")
    dialog.destination_port_edit.setText("22")
    dialog.state_checks["NEW"].setChecked(True)
    dialog.state_checks["ESTABLISHED"].setChecked(True)
    dialog.target_combo.setCurrentText("REJECT")
    dialog.reject_combo.setCurrentIndex(
        dialog.reject_combo.findData("tcp-reset")
    )
    dialog.comment_edit.setText("block ssh")

    assert dialog.command == (
        "iptables -t filter -I INPUT 3 -p tcp -s 10.0.0.0/8 --dport 22 "
        "-m conntrack --ctstate NEW,ESTABLISHED "
        "-m comment --comment 'block ssh' -j REJECT --reject-with tcp-reset"
    )
    assert dialog.copy_button.isEnabled()
    assert dialog.insert_button.isEnabled()

    dialog.protocol_combo.setCurrentText("icmp")
    dialog.destination_port_edit.setText("bad")
    assert dialog.command == ""
    assert dialog.error_label.text()
    assert not dialog.copy_button.isEnabled()
    assert not dialog.insert_button.isEnabled()
    dialog.close()


def test_insert_iptables_command_at_cursor(window, notepad):
    editor = window.current_note()["editor"]
    editor.setPlainText("existing")
    cursor = editor.textCursor()
    cursor.movePosition(cursor.MoveOperation.End)
    editor.setTextCursor(cursor)

    assert window.insert_command_at_cursor("iptables -A INPUT -j ACCEPT")
    assert editor.toPlainText() == (
        "existing\niptables -A INPUT -j ACCEPT\n"
    )


def test_iptables_menu_action_exists(window):
    from PySide6.QtGui import QAction

    texts = {action.text() for action in window.findChildren(QAction)}
    assert "iptables rule…" in texts


def test_navigate_highlighted_issues(window):
    editor = window.current_note()["editor"]
    editor.setPlainText("line 1\nline 2\nline 3")
    editor.set_issue_marks([
        (1, "error", "first problem"),
        (3, "warning", "second problem"),
    ])

    window.on_next_issue(1)
    assert editor.textCursor().blockNumber() == 0
    window.on_next_issue(1)
    assert editor.textCursor().blockNumber() == 2
    window.on_next_issue(1)
    assert editor.textCursor().blockNumber() == 0
    window.on_next_issue(-1)
    assert editor.textCursor().blockNumber() == 2

    editor.clear_issue_marks()
    window.on_next_issue(1)
    assert "No highlighted issues" in window.status_left.text()


def test_favorites_menu_and_persistence(window, notepad):
    assert window._tool_actions
    key = next(iter(window._tool_actions))
    window.favorite_tools = [key]
    window.populate_favorites_menu()
    pinned = [
        action for action in window.favorites_menu.actions()
        if action.objectName() == key
    ]
    assert len(pinned) == 1

    window.save_state()
    import json
    saved = json.loads(notepad.DATA_FILE.read_text(encoding="utf-8"))
    assert saved["favorite_tools"] == [key]

    window.favorite_tools = []
    window.populate_favorites_menu()
    assert any(not action.isEnabled() for action in window.favorites_menu.actions())


def test_new_converters(notepad):
    records = '[{"name": "a,b", "count": 2}, {"name": "c", "count": 3}]'
    assert notepad.json_to_csv(records).splitlines() == [
        'name,count', '"a,b",2', 'c,3',
    ]
    assert notepad.json_to_csv(records, delimiter=";").splitlines()[0] == (
        'name;count'
    )

    assert notepad.csv_to_sql(
        "name,notes\nO'Brien,hello\nAlice,\n", table="users"
    ) == (
        'INSERT INTO users ("name", "notes") VALUES\n'
        "  ('O''Brien', 'hello'),\n"
        "  ('Alice', NULL);\n"
    )
    with pytest.raises(ValueError):
        notepad.csv_to_sql("a,b\n1,2\n", table="bad table")

    assert notepad.yaml_to_dotenv("HOST: db\nPORT: '5432'\n") == (
        "HOST=db\nPORT=5432\n"
    )
    assert notepad.dotenv_to_yaml("HOST=db\nPORT=5432\n") == (
        "HOST: db\nPORT: '5432'\n"
    )

    assert notepad.sort_lines_by_field(
        "b,2\na,1\nc,3\n", field=1, reverse=True
    ) == "c,3\nb,2\na,1\n"
    assert notepad.wrap_lines("abcdefghij", width=24).startswith("abcd")


def test_extract_paths_and_image_refs(notepad):
    text = (
        "opened /var/log/nginx/access.log:1 and ./config/app.yaml "
        "at https://example.com/docs/guide\n"
        "pulled nginx:1.25 and registry.example.com:5000/team/app:v2"
        "@sha256:" + "a" * 64
    )
    paths = notepad.extract_paths(text)
    assert "/var/log/nginx/access.log" in paths
    assert "./config/app.yaml" in paths
    assert not any("example.com/docs" in item for item in paths)

    images = notepad.extract_image_refs(text)
    assert "nginx:1.25" in images
    assert "registry.example.com:5000/team/app:v2@sha256:" + "a" * 64 in images
    assert not any("https" in item for item in images)


def test_ci_lint_and_k8s_secret_helpers(notepad):
    ci = (
        "stages:\n  - build\n"
        "build:\n  image: python:latest\n"
        "  stage: review\n"
        '  variables:\n    API_TOKEN: "supersecretvalue"\n'
        "  script:\n    - echo ok\n"
    )
    report = notepad.lint_ci_yaml(ci)
    assert "Line 4: [warning] image uses the mutable" in report
    assert "Line 5: [warning] stage 'review' is not declared" in report
    assert "Line 7: [error] hardcoded secret value" in report
    assert notepad.report_issues(report)

    env = "USER=alice\nTOKEN=abc123\n"
    manifest = notepad.dotenv_to_k8s_secret(env, name="my-secret")
    assert "kind: Secret" in manifest
    assert "name: my-secret" in manifest
    assert notepad.k8s_secret_to_dotenv(manifest) == env

    names = notepad.validate_k8s_names_report(
        "metadata:\n  name: Bad_Name\n  namespace: prod\n"
    )
    assert "[error] invalid name 'Bad_Name'" in names
    assert "[info] valid name 'prod'" in names


def test_mask_logs(notepad):
    text = (
        "client 192.168.1.10 user@example.com "
        "Authorization: Bearer " + "x" * 32 + " password=hunter2\n"
    )
    masked = notepad.mask_logs(text)
    assert "192.168.1.10" not in masked
    assert "user@example.com" not in masked
    assert "hunter2" not in masked
    assert "<IP>" in masked and "<EMAIL>" in masked and "<BEARER>" in masked


def test_json_structure_helpers(notepad):
    sample = (
        '{"items":[{"id":1,"name":"a","extra":null},'
        '{"id":2,"name":"b"}],"ok":true}'
    )
    assert json.loads(notepad.json_path_extract(sample, "$.items[*].name")) == [
        "a", "b"
    ]
    flat = notepad.flatten_json(sample)
    assert json.loads(flat)["items.0.name"] == "a"
    assert json.loads(notepad.unflatten_json(flat)) == json.loads(sample)

    ts = notepad.json_to_typescript(sample, "Response")
    assert "export interface Response" in ts
    assert "id: number;" in ts
    assert "extra?: null;" in ts
    go = notepad.json_to_go_struct(sample, "Response")
    assert "type Response struct" in go
    assert '`json:"name"`' in go
    schema = json.loads(notepad.json_to_schema(sample, "Response"))
    assert schema["title"] == "Response"
    assert "items" in schema["properties"]

    diff = notepad.json_deep_diff(
        sample, '{"items":[{"id":1,"name":"z"}],"ok":true}'
    )
    assert "- items.1.name" in diff
    assert "~ items.0.name" in diff


def test_http_log_and_linux_helpers(notepad):
    response = (
        "HTTP/1.1 201 Created\r\nContent-Type: application/json\r\n\r\n"
        '{"ok":true}'
    )
    parsed = notepad.parse_http_response(response)
    assert "Status: 201 Created" in parsed
    assert '"Content-Type": "application/json"' in parsed
    assert '{"ok":true}' in parsed

    log = (
        '127.0.0.1 - - [10/Oct/2026:13:55:36 +0000] "GET /api HTTP/1.1" '
        '200 2326 "https://x" "Mozilla/5.0 (X11; Linux x86_64) Chrome/120.0"'
    )
    csv_text = notepad.access_log_to_csv(log)
    assert "ip,time,method,path,protocol,status,bytes,referer,user_agent" in csv_text
    assert "127.0.0.1" in csv_text and "GET,/api,HTTP/1.1,200,2326" in csv_text
    ua = json.loads(notepad.parse_user_agent(log))
    assert ua[0]["browser"] == "Chrome" and ua[0]["os"] == "Linux"
    assert ua[0]["count"] == 1

    hosts = notepad.check_hosts_file(
        "127.0.0.1 localhost\n127.0.0.2 localhost\nnot-an-ip bad\n"
    )
    assert "invalid IP address" in hosts
    assert "already maps to 127.0.0.1" in hosts

    assert notepad.shell_quote("hello world\n") == "'hello world'\n"
    assert notepad.shell_unquote("echo 'hello world'\n") == "echo\nhello world\n"
    unit = notepad.lint_systemd_unit(
        "[Service]\nExecStart=/bin/true\nRestart=bogus\nUser=root\n"
    )
    assert "invalid Restart value" in unit
    assert "runs as root" in unit
    assert notepad.substitute_env("host=${HOST} port=$PORT", "HOST=db") == (
        "host=db port=$PORT", ["PORT"]
    )
    cron = notepad.explain_crontab("*/5 * * * * /bin/true\n")
    assert "Line 1: [info]" in cron


def test_security_helpers(notepad):
    blob = base64.b64encode(b"test-key-bytes").decode("ascii")
    key_line = f'ssh-ed25519 {blob} user@host\n'
    assert "SHA256:" in notepad.audit_authorized_keys(key_line + key_line)
    assert "duplicate key" in notepad.audit_authorized_keys(key_line + key_line)
    assert "[error] invalid base64 key blob" in notepad.audit_authorized_keys(
        'command="/bin/true" ssh-ed25519 !!!\n'
    )
    assert notepad.shannon_entropy("aaaaaaaaaaaaaaaaaaaa") == 0
    report = notepad.high_entropy_scan(
        "token=A75bQ9!zK2#mP4vR8nW6xY3cT7hF1jL9\n"
    )
    assert "high-entropy string" in report
    assert "A75bQ9" not in report


def test_explain_regex_and_matches(notepad):
    tokens = notepad.explain_regex(r"^(?P<level>ERROR|WARN):\s+(\d+)$")
    meanings = [meaning for _token, meaning in tokens]
    assert "start of line" in meanings
    assert "named capturing group" in meanings
    assert "alternation (or)" in meanings
    assert "whitespace" in meanings
    assert "digit (0-9)" in meanings
    assert "end of line" in meanings
    matches, error = notepad.regex_match_report(
        r"(?P<level>ERROR|WARN):\s+(\d+)", 0, "ERROR: 42\nok\nWARN: 7\n"
    )
    assert error is None and len(matches) == 2
    assert matches[0]["named"] == {"level": "ERROR"}
    assert matches[0]["groups"] == ["ERROR", "42"]
    _bad, error = notepad.regex_match_report("[unclosed", 0, "x")
    assert error


def test_repeat_macros_reports_and_schemes(window):
    editor = window.current_note()["editor"]
    editor.setPlainText("b\na\nc\n")
    sort_key = next(
        key for key, action in window._tool_actions.items()
        if action.text() == "Sort lines A→Z"
    )
    window._record_tool_run(sort_key)
    assert window.last_tool == sort_key
    assert sort_key in window.tool_history
    window.on_repeat_last_tool()
    assert editor.toPlainText() == "a\nb\nc\n"

    window.show_report("Result", "line one\nline two\n")
    assert window._last_report_text == "line one\nline two\n"
    window.populate_last_report_menu()
    assert window.last_report_menu.actions()[0].isEnabled()

    window._recording_macro = "demo"
    window._recording_steps = []
    window.on_toggle_macro_recording()  # stop with no steps
    assert "demo" not in window.macros
    window._recording_macro = "demo"
    window._recording_steps = [sort_key]
    window.on_toggle_macro_recording()  # save
    assert window.macros["demo"] == [sort_key]
    window.tabs_widget.setCurrentIndex(0)
    editor.setPlainText("z\ny\n")
    window.on_run_macro("demo")
    assert editor.toPlainText() == "y\nz\n"

    window.apply_theme("light")
    window.apply_color_scheme("aurora")
    assert window.color_scheme == "aurora"
    assert window.scheme_actions["aurora"].isChecked()
    assert window.current_palette()["accent"] == "#7c4de0"
    window.apply_theme("dark")
    assert window.dark is True
    window.save_state()
    assert notepad_modern_saved_scheme() == "aurora"


def notepad_modern_saved_scheme():
    import json
    import sys

    module = sys.modules["devops_notepad"]
    return json.loads((module.CONFIG_DIR / "notes.json").read_text())[
        "color_scheme"
    ]
