"""Tests for Bufferly's core logic (Qt runs offscreen)."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
APP_PATH = ROOT / "devops-notepad.py"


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
    assert len(keys) == 205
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
