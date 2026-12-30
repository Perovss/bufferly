# Everyday use

**English** · [Русский](usage.ru.md) · [Back to README](../README.md)

This guide covers keyboard shortcuts, search and replace, screenshots and the
split screen, Markdown previews and the interface language. The **Tools** menu
has its own reference: [tools.md](tools.md).

- [Keyboard shortcuts](#keyboard-shortcuts)
- [Search and replace](#search-and-replace)
- [Screenshots and split screen](#screenshots-and-split-screen)
- [Markdown](#markdown)
- [Interface language](#interface-language)

## Keyboard shortcuts

| Keys | Action |
| --- | --- |
| `Ctrl+N` | new tab |
| `Ctrl+O` | open a file in a new tab |
| `Ctrl+Shift+S` | save the current buffer to a file |
| `Ctrl+S` | save now |
| `Ctrl+W` | close the tab (the last tab is cleared instead) |
| `Ctrl+Shift+T` | reopen the last closed tab |
| `Ctrl+Shift+C` | copy the tab text |
| `Ctrl+F` | open the search and replace panel |
| `Ctrl+H` | open the panel focused on the replace field |
| `F3` / `Shift+F3` | find next / previous |
| `F8` / `Shift+F8` | next / previous highlighted issue |
| `Ctrl+Shift+G` | regex assistant |
| `Ctrl+Shift+R` | repeat last tool |
| `Ctrl+Alt+C` | copy the current screenshot to the clipboard |
| `Ctrl+PageUp` / `Ctrl+PageDown` | previous / next tab |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | next / previous tab |
| `Ctrl+1…9` | jump to tab 1–9 |
| `Ctrl+G` | go to line |
| `Ctrl+D` | duplicate the current line or selection |
| `Ctrl+/` | toggle a line comment |
| `Ctrl+Alt+U` | insert a UUID v4 |
| `Ctrl+Shift+P` | command palette |
| `Ctrl+M` | toggle the Markdown preview |
| `Ctrl+Shift+H` | show/hide the second pane with an independent buffer |
| `Ctrl+V` | paste text; an image is added only if there is no text in the clipboard |
| `Ctrl+Shift+V` | paste an image from the clipboard as a screenshot |
| `Ctrl+B` | bold |
| `Ctrl+I` | italic |
| `Ctrl+K` | link |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | increase / decrease / reset the font |
| `Ctrl+wheel` | smoothly change the font size |
| `F1` | keyboard shortcut help |
| `F2` | rename the tab (focus the name field) |
| `Esc` | close the search panel |
| `Ctrl+Q` | quit |

Double-clicking a tab name also focuses the rename field. The middle mouse
button closes a tab. Right-clicking a tab opens a menu: rename, color, move to
the other pane, close.

Theme (system, light, dark), color scheme (**Slate**, **Nord**, **Aurora**,
**Sand**), font family and size, accent color, compact mode and background
opacity are configured in **Settings** and remembered on exit. The accent color
overrides the scheme's accent when set.

## Search and replace

The panel opens with `Ctrl+F` (find field) or `Ctrl+H` (replace field focused),
and from the **Edit** menu. If text was selected in the editor before opening,
it is inserted into the search field. `Enter` and the **Find** button jump to
the next match; double-clicking a row in the list opens the right tab and
selects the match. `Esc` closes the panel.

Flags: **case sensitive**, **whole word**, **Regex** (Python regular
expressions) and **in all tabs** (on by default). When the last flag is off,
only the current buffer is searched. All matches are highlighted in the editor,
the current one more brightly. **Replace** changes the current match and jumps
to the next; **Replace all** changes every match, including in the other pane.
The list and counter update automatically while typing and after edits. The
results pane can be resized with the splitter.

For building and debugging regular expressions, open **Tools → Regex
assistant…** (`Ctrl+Shift+G`). It tests a pattern against the active tab or
pasted text with live match highlighting, group tables, token explanations,
templates and a replacement preview, and can send the pattern to the search
panel (**Use in search**).

## Screenshots and split screen

- **Screenshots** are stored not in `notes.json` but as separate files in the
  `screenshots/` folder next to `notes.json`; the note keeps a relative link.
  Add a screenshot via **File → Screenshots → Add screenshot…** (or drag an
  image into the window), **Paste from clipboard** (`Ctrl+V`; if the clipboard
  contains text, the text is pasted, while `Ctrl+Shift+V` always pastes an
  image), or **Take window screenshot**. **Remove screenshot** deletes the link
  and only deletes the file if no other tab references it.
  **Clear screenshots in bulk…** opens a list of the current tab's screenshots:
  tick the group you want (or **Select all**) and click **Clear**.
  **Clear all screenshots…** removes every screenshot in the tab after a
  confirmation. Screenshot files are deleted only when nothing references them
  any more. The same actions are available in **File → Screenshots** and in the
  image right-click menu.
- **Copying a screenshot to other apps** — `Ctrl+Alt+C`, the **Copy screenshot
  to clipboard** item in **File → Screenshots**, right-click on the image, or
  `Ctrl+C` while the image itself has focus. A real PNG image (plus a file link)
  is placed on the clipboard, so it can be pasted into a messenger, document or
  graphics editor.
- Switching between screenshots of one note — the **◀ / ▶** arrows in the
  screenshot pane, the **Next/Previous screenshot** menu, or right-click on the
  image. Next to the arrows is a `Screenshot 2/5` counter; with a single
  screenshot the arrows are hidden.
- **Split screen** (**View** menu):
  - **editor + Markdown preview** — `Ctrl+M`;
  - **text + screenshot** — **Text + screenshot**, shows the current screenshot
    next to the note;
  - **two different buffers side by side** — **Two buffers side by side**
    (`Ctrl+Shift+H`), two independent tab panes. Drag a tab onto the tab strip or
    the text of the second pane; **Move to other pane** does the same from the
    menu and the tab right-click menu. When the second pane is turned off, its
    tabs move to the left pane automatically and remain editable — buffers never
    disappear. When it is turned back on, they return to their places in the
    right pane; the layout is remembered, including between runs.
    **Highlight differences** (`Ctrl+Alt+D`, Tools menu) colours the lines of
    the active tabs in both panes — red for removed, green for added, yellow
    for modified, with the changed words inside a modified line marked
    separately — and makes the panes scroll together while it is on. The
    status bar reports `Comparison: N modified, N added, N removed`. The
    highlighting updates while you type and turns off together with the
    split view. The comparison panel opens below the buffers at the same
    time; **Side-by-side diff** (`Ctrl+Alt+Shift+D`) shows or hides it
    separately with aligned left/right columns.

Screenshot state, the selected frame, panes, opacity and split mode are saved in
`notes.json`. Files with no remaining references (for example after a tab is
deleted) are removed automatically, but only after 7 days — fresh images are
left alone in case the action is undone.

## Markdown

The preview opens with the **Preview** button in the top bar or `Ctrl+M`. The
editor and preview share the window and the divider can be dragged. The preview
updates 0.3 s after typing and uses the current theme colors. The scroll
position is preserved on refresh.

The menu with the letter **B** inserts markup: bold, italic, strikethrough,
heading, bulleted and numbered lists, quote, link, inline and block code, and a
horizontal rule. If text is selected, the markup wraps the selection; otherwise
markers are inserted with the cursor placed for the text.

External links from the preview open in the system browser. Tables, code
blocks, quotes and `- [ ]` / `- [x]` checklists are supported (shown as ☐ and
☑).

The preview is optional: without the `markdown` library it shows the source
text in a plain block while everything else keeps working. Syntax highlighting
is optional too — without `Pygments` the editor works as a plain text editor.

## Interface language

The interface is translated into English, Russian, Spanish, German, French and
Simplified Chinese. English is the default. On first launch Bufferly detects
the language from the system locale and asks whether to keep it; the answer is
saved in `notes.json` under the `language` key. You can change the language at
any time in **Settings → Interface language**; the app offers to restart so the new
language is applied everywhere.

Translation catalogs live in `i18n.py`. English source strings are the keys, so
a missing translation falls back to the original English string.
