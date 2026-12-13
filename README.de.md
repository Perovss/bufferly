# Bufferly

<p align="center"><img src="assets/icon.png" width="112" alt="Bufferly-Symbol"></p>

[English](README.md) · [Русский](README.ru.md) · [Español](README.es.md) · **Deutsch** · [Français](README.fr.md) · [简体中文](README.zh.md)

Ein plattformübergreifender Notizblock mit Registerkarten zum Speichern von
DevOps-Notizen. Läuft unter **Linux, Windows und macOS** (Python 3 +
PySide6/Qt). Texte werden automatisch gespeichert und das Fenster kann über
anderen Fenstern bleiben.

Ausführliche Anleitungen (Englisch und Russisch): [Installation](docs/install.md),
[Nutzung](docs/usage.md), [Werkzeuge](docs/tools.md), [Daten](docs/data.md) und
[Entwicklung](docs/development.md).

## Funktionen

- Mehrere Registerkarten, jede mit eigenem **Namen**, eigener **Farbe** und
  eigener Hervorhebungssprache.
- Eine Schließen-Schaltfläche am rechten Rand jeder Registerkarte; ein
  Doppelklick darauf benennt sie um.
- Eindeutige Registerkartennamen: Duplikate werden automatisch nummeriert —
  `Buffer`, `Buffer (2)`, `Buffer (3)`. Der Name ist auf 20 Zeichen begrenzt,
  einschließlich Suffix.
- Registerkarten mit der Maus ziehen, auch in den anderen Bereich, wenn der
  Bildschirm geteilt ist.
- Die Registerkartenfarbe ist der Hintergrund der Registerkarte; ändern lässt
  sie sich per Rechtsklick auf den Namen.
- **Automatische Spracherkennung** anhand des Inhalts (YAML, JSON, Shell,
  Python, XML, SQL, TOML, INI, Markdown) — funktioniert beim Tippen und über die
  Schaltfläche **Sprache erkennen**. Die Liste umfasst außerdem Dockerfile,
  Terraform/HCL, PowerShell, Nginx, Makefile, JavaScript, TypeScript, Go und C#.
  Eine manuelle Auswahl deaktiviert die automatische Erkennung für diese
  Registerkarte.
- Syntaxhervorhebung über **Pygments** (derselbe Code unter jedem Betriebssystem).
- **Einrückungs-Lint**: ungültige Einrückung und gemischte Tabs/Leerzeichen
  werden mit einer roten Welle und einem Tooltip unterstrichen. Python, YAML
  und Makefile haben eigene Prüfungen. Umschaltbar unter **Ansicht →
  Einrückungsfehler hervorheben**.
- **Erweiterte DevOps-Werkzeuge**: Dockerfile-Prüfung, Compose- und
  CI-Übersichten, Vorlagen für GitHub Actions und GitLab CI, Log- und
  Access-Log-Analyse, curl → Code, Port- und DNS-Übersichten, `.env`-Prüfung,
  Kubernetes-Manifest-Audit, Suche und Maskierung von Geheimnissen,
  Vergleich von Konfigurationsschlüsseln sowie iptables-Regelgenerator mit
  Befehlsvorschau.
- Zeilennummern und Hervorhebung der aktuellen Zeile im Editor.
- **Markdown-Vorschau** in einem geteilten Fenster: die Schaltfläche **Vorschau**
  oder `Ctrl+M`; die Vorschau aktualisiert sich beim Tippen und folgt dem
  aktuellen Theme.
- **Schnelle Markdown-Formatierung**: Fett, Kursiv, Überschriften, Listen,
  Zitate, Links, Code und horizontale Linien.
- Automatisches Speichern 0,7 s nach dem Tippen und beim Schließen des Fensters.
- Option **Immer im Vordergrund** — das Fenster verhält sich wie ein
  Haftnotizzettel.
- Voreinstellungen für die **Hintergrunddeckkraft** (30–100 %) unter
  **Einstellungen**: Der Hintergrund wird durchscheinend, während der Text
  undurchsichtig und scharf bleibt. Die Einstellung wird gespeichert.
- Text und Bilder direkt aus der Zwischenablage in eine Notiz einfügen (`Ctrl+V`;
  `Ctrl+Shift+V` erzwingt ein Bild).
- Die gesamte aktuelle Registerkarte in die Zwischenablage kopieren.
- **Suchen und Ersetzen** über alle Puffer gleichzeitig (`Ctrl+F` / `Ctrl+H`):
  eine Trefferliste mit Sprungfunktion und Hervorhebung, Ersetzen einzelner oder
  aller Treffer, reguläre Ausdrücke, Groß-/Kleinschreibung, ganze Wörter und
  Suche nur in der aktuellen Registerkarte.
- **Normale Dateien öffnen und speichern** (`Ctrl+O`, `Ctrl+Shift+S`) und Dateien
  ins Fenster ziehen: Text öffnet sich in einer neuen Registerkarte mit
  Syntaxhervorhebung nach Dateiendung, ein Bild wird als Screenshot hinzugefügt.
- Beim Speichern wird die Dateiendung aus der Sprache des Puffers gewählt; im
  Dialog lässt sie sich auf eine beliebige andere ändern.
- **Eine geschlossene Registerkarte erneut öffnen** (`Ctrl+Shift+T`) und
  Registerkarten mit der mittleren Maustaste schließen.
- Cursorposition, Scrollposition, ausgewählter Screenshot, Bereichsgrößen und der
  maximierte Zustand werden zwischen den Sitzungen wiederhergestellt.
- Zeilen-/Wort-/Zeichenzähler und Speicherstatus.
- App-Theme (System / Hell / Dunkel), beim Beenden gespeichert.
- Schriftgröße (9–32 pt), auch mit `Ctrl+Mausrad` und `Ctrl++` / `Ctrl+-`;
  zurücksetzen mit `Ctrl+0`. Die Einstellung wird beim Beenden gespeichert.
- Registerkartentext und -namen bleiben hell, auch wenn das Fenster nicht
  fokussiert ist.
- Es kann immer nur eine Instanz laufen, damit zwei Fenster niemals die jeweils
  andere `notes.json` überschreiben.
- Eine beschädigte `notes.json` wird als `notes.corrupt-YYYYMMDD-HHMMSS.json`
  mit einer Warnung gespeichert, statt beim nächsten Absturz überschrieben zu
  werden.
- **Mehrsprachige Oberfläche**: Englisch (Standard), Russisch, Spanisch, Deutsch,
  Französisch und vereinfachtes Chinesisch. Beim ersten Start erkennt die App
  die Sprache anhand der Systemsprache und bittet um Bestätigung; die Sprache
  lässt sich jederzeit unter **Einstellungen → Oberflächensprache** ändern.

## Schnellstart

Python 3.9+ wird benötigt.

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

## Installation

### Linux / macOS

```bash
chmod +x install.sh
./install.sh             # Launcher + Menüeintrag (Linux) oder .app (macOS)
./install.sh --autostart # zusätzlich mit der Sitzung starten
./install.sh --hotkey    # zusätzlich Ctrl+Alt+N belegen (Linux/GNOME)
```

Flags lassen sich kombinieren: `./install.sh --autostart --hotkey`.
Die Installation erfolgt in Ihr Home-Verzeichnis und benötigt kein `sudo`. Das
Skript erstellt eine eigene virtuelle Umgebung, damit das System-Python
unverändert bleibt.

### Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Mit Autostart:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Autostart
```

Das Skript erstellt eine virtuelle Umgebung in `%LOCALAPPDATA%\Bufferly`, eine
Startmenü-Verknüpfung und optional einen Autostart-Eintrag.

## Fertige Binärdateien

Bufferly kann mit PyInstaller gepackt werden, sodass auf dem Zielrechner kein
Python erforderlich ist.

### Download

GitHub Actions baut Linux-, Windows- und macOS-Binärdateien, wenn ein `v*`-Tag
gepusht wird (zum Beispiel `v2.3.0`), oder manuell über **Actions → Build
binaries → Run workflow**. Die Dateien erscheinen in den Artefakten des Laufs und
bei Tags im GitHub Release.

- `...-onedir.tar.gz` / `.zip` — ein Ordner mit der App, schnellster Start
  (empfohlen);
- `...-onefile...` / `.exe` — eine einzelne Datei, die beim Start in einen
  temporären Ordner entpackt wird und etwas länger zum Starten braucht;
- unter macOS enthalten beide Archive eine `.app`.

Lange Zeilen werden in allen Registerkarten an die Fensterbreite umbrochen; der
Umbruch lässt sich unter **Einstellungen → Zeilenumbruch** deaktivieren, und die
Einstellung wird zwischen den Sitzungen gespeichert.

Die Linux-Binärdatei setzt glibc 2.35+ voraus (Ubuntu 22.04 oder neuer) — eine
Anforderung von PySide6 selbst. Der macOS-Build in CI ist Apple Silicon
(`arm64`); für Intel bauen Sie auf einem Intel-Mac oder fügen Sie
`macos-15-intel` zur Workflow-Matrix hinzu.

### Selbst bauen

Linux/macOS:

```bash
./build.sh
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

Die Skripte erstellen eine `.build-venv`-Umgebung, installieren PyInstaller und
legen das Ergebnis in `dist/` ab. Die Windows-Binärdatei muss unter Windows und
die macOS-Binärdatei unter macOS gebaut werden. Eine fertige Binärdatei lässt
sich mit `Bufferly --check` prüfen (Exit-Code `0` bedeutet, dass alles
vorhanden ist).

### Signierung und Warnungen

- Windows SmartScreen kann warnen, wenn die Binärdatei nicht signiert ist.
- macOS Gatekeeper: Bei einer unsignierten `.app` rechtsklicken → **Öffnen**
  oder `xattr -dr com.apple.quarantine Bufferly.app` ausführen.
- Linux: Es werden dieselben Systembibliotheken wie für die pip-Version benötigt
  (`libxcb-cursor0` usw.).

## Tastenkürzel

| Tasten | Aktion |
| --- | --- |
| `Ctrl+N` | neue Registerkarte |
| `Ctrl+O` | eine Datei in einer neuen Registerkarte öffnen |
| `Ctrl+Shift+S` | den aktuellen Puffer in eine Datei speichern |
| `Ctrl+S` | jetzt speichern |
| `Ctrl+W` | die Registerkarte schließen (die letzte wird stattdessen geleert) |
| `Ctrl+Shift+T` | die zuletzt geschlossene Registerkarte erneut öffnen |
| `Ctrl+Shift+C` | den Registerkartentext kopieren |
| `Ctrl+F` | das Panel für Suchen und Ersetzen öffnen |
| `Ctrl+H` | das Panel mit Fokus auf dem Ersetzen-Feld öffnen |
| `F3` / `Shift+F3` | nächstes / vorheriges finden |
| `Ctrl+Alt+C` | den aktuellen Screenshot in die Zwischenablage kopieren |
| `Ctrl+PageUp` / `Ctrl+PageDown` | vorherige / nächste Registerkarte |
| `Ctrl+M` | die Markdown-Vorschau umschalten |
| `Ctrl+Shift+H` | den zweiten Bereich mit einem unabhängigen Puffer ein-/ausblenden |
| `Ctrl+V` | Text einfügen; ein Bild wird nur hinzugefügt, wenn kein Text in der Zwischenablage ist |
| `Ctrl+Shift+V` | ein Bild aus der Zwischenablage als Screenshot einfügen |
| `Ctrl+B` | fett |
| `Ctrl+I` | kursiv |
| `Ctrl+K` | Link |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | Schrift vergrößern / verkleinern / zurücksetzen |
| `Ctrl+Mausrad` | die Schriftgröße stufenlos ändern |
| `F1` | Hilfe zu den Tastenkürzeln |
| `F2` | die Registerkarte umbenennen (Fokus auf das Namensfeld) |
| `Esc` | das Suchpanel schließen |
| `Ctrl+Q` | beenden |

Ein Doppelklick auf einen Registerkartennamen setzt ebenfalls den Fokus auf das
Umbenennungsfeld. Die mittlere Maustaste schließt eine Registerkarte. Ein
Rechtsklick auf eine Registerkarte öffnet ein Menü: umbenennen, Farbe, in den
anderen Bereich verschieben, schließen.

Design, Schriftgröße und Hintergrunddeckkraft werden unter **Einstellungen**
eingestellt und beim Beenden gespeichert.

## Suchen und Ersetzen

Das Panel öffnet sich mit `Ctrl+F` (Suchen-Feld) oder `Ctrl+H` (Fokus auf
Ersetzen-Feld) sowie über das Menü **Bearbeiten**. Wenn vor dem Öffnen Text im
Editor ausgewählt war, wird er in das Suchfeld eingefügt. `Enter` und die
Schaltfläche **Suchen** springen zum nächsten Treffer; ein Doppelklick auf eine
Zeile in der Liste öffnet die richtige Registerkarte und wählt den Treffer aus.
`Esc` schließt das Panel.

Optionen: **Groß-/Kleinschreibung**, **ganzes Wort**, **Regex** (reguläre
Ausdrücke von Python) und **in allen Registerkarten** (standardmäßig an). Ist
die letzte Option aus, wird nur der aktuelle Puffer durchsucht. Alle Treffer
werden im Editor hervorgehoben, der aktuelle heller. **Ersetzen** ändert den
aktuellen Treffer und springt zum nächsten; **Alle ersetzen** ändert jeden
Treffer, auch im anderen Bereich. Liste und Zähler aktualisieren sich beim Tippen
und nach Änderungen automatisch. Der Ergebnisbereich lässt sich mit dem
Splitter in der Größe ändern.

## Screenshots und geteilter Bildschirm

- **Screenshots** werden nicht in `notes.json` gespeichert, sondern als separate
  Dateien im Ordner `screenshots/` neben `notes.json`; die Notiz behält einen
  relativen Link. Fügen Sie einen Screenshot über **Datei → Screenshots →
  Screenshot hinzufügen…** hinzu (oder ziehen Sie ein Bild ins Fenster), über
  **Aus Zwischenablage einfügen** (`Ctrl+V`; wenn die Zwischenablage Text enthält,
  wird der Text eingefügt, während `Ctrl+Shift+V` immer ein Bild einfügt) oder
  über **Fenster-Screenshot aufnehmen**. **Screenshot entfernen** löscht den Link
  und löscht die Datei nur, wenn keine andere Registerkarte darauf verweist.
  **Screenshots gesammelt löschen…** öffnet eine Liste der Screenshots der
  aktuellen Registerkarte: Wählen Sie die gewünschte Gruppe aus (oder **Alle
  auswählen**) und klicken Sie auf **Löschen**. **Alle Screenshots löschen…**
  entfernt nach einer Bestätigung jeden Screenshot in der Registerkarte.
  Screenshot-Dateien werden nur gelöscht, wenn nichts mehr auf sie verweist.
  Dieselben Aktionen sind unter **Datei → Screenshots** und im Rechtsklickmenü
  des Bildes verfügbar.
- **Einen Screenshot in andere Apps kopieren** — `Ctrl+Alt+C`, der Eintrag
  **Screenshot in die Zwischenablage kopieren** unter **Datei → Screenshots**,
  ein Rechtsklick auf das Bild oder `Ctrl+C`, während das Bild selbst den Fokus
  hat. Ein echtes PNG-Bild (samt Dateilink) wird in die Zwischenablage gelegt,
  sodass es in einen Messenger, ein Dokument oder einen Grafikeditor eingefügt
  werden kann.
- Zwischen Screenshots einer Notiz wechseln — die Pfeile **◀ / ▶** im
  Screenshot-Bereich, das Menü **Nächster/Vorheriger Screenshot** oder ein
  Rechtsklick auf das Bild. Neben den Pfeilen steht ein Zähler
  `Screenshot 2/5`; bei nur einem Screenshot sind die Pfeile ausgeblendet.
- **Geteilter Bildschirm** (Menü **Anzeigen**):
  - **Editor + Markdown-Vorschau** — `Ctrl+M`;
  - **Text + Screenshot** — **Text + Screenshot**, zeigt den aktuellen Screenshot
    neben der Notiz;
  - **zwei verschiedene Puffer nebeneinander** — **Zwei Puffer nebeneinander**
    (`Ctrl+Shift+H`), zwei unabhängige Registerkartenbereiche. Ziehen Sie eine
    Registerkarte auf die Registerkartenleiste oder den Text des zweiten
    Bereichs; **In anderen Bereich verschieben** leistet dasselbe über das Menü
    und das Rechtsklickmenü der Registerkarte. Wenn der zweite Bereich
    ausgeschaltet wird, wandern seine Registerkarten automatisch in den linken
    Bereich und bleiben bearbeitbar — Puffer verschwinden nie. Wird er wieder
    eingeschaltet, kehren sie an ihre Plätze im rechten Bereich zurück; das
    Layout wird gespeichert, auch zwischen den Sitzungen.

Screenshot-Zustand, das ausgewählte Bild, Bereiche, Deckkraft und Split-Modus
werden in `notes.json` gespeichert. Dateien ohne verbleibende Verweise (zum
Beispiel nach dem Löschen einer Registerkarte) werden automatisch entfernt, aber
erst nach 7 Tagen — frische Bilder bleiben unangetastet, falls die Aktion
rückgängig gemacht wird.

## Markdown

Die Vorschau öffnet sich über die Schaltfläche **Vorschau** in der oberen Leiste
oder mit `Ctrl+M`. Editor und Vorschau teilen sich das Fenster und der Trenner
lässt sich ziehen. Die Vorschau aktualisiert sich 0,3 s nach dem Tippen und
verwendet die Farben des aktuellen Themes. Die Scrollposition bleibt beim
Aktualisieren erhalten.

Das Menü mit dem Buchstaben **B** fügt Auszeichnung ein: Fett, Kursiv,
Durchgestrichen, Überschrift, Aufzählungs- und nummerierte Listen, Zitat, Link,
Inline- und Blockcode sowie eine horizontale Linie. Ist Text ausgewählt, umschließt
die Auszeichnung die Auswahl; andernfalls werden Markierungen eingefügt, wobei der
Cursor für den Text platziert wird.

Externe Links aus der Vorschau öffnen im Systembrowser. Tabellen, Codeblöcke,
Zitate und `- [ ]` / `- [x]`-Checklisten werden unterstützt (dargestellt als ☐
und ☑).

Die Vorschau ist optional: Ohne die `markdown`-Bibliothek wird der Quelltext in
einem einfachen Block angezeigt, während alles andere weiterhin funktioniert.
Auch die Syntaxhervorhebung ist optional — ohne `Pygments` arbeitet der Editor
als reiner Texteditor.

## Wo die Daten gespeichert werden

Alle Registerkarten liegen in einer einzigen JSON-Datei, `notes.json`:

| Betriebssystem | Pfad |
| --- | --- |
| Linux | `~/.config/bufferly/notes.json` |
| macOS | `~/Library/Application Support/bufferly/notes.json` |
| Windows | `%APPDATA%\bufferly\notes.json` |

Beim ersten Start wird der alte Konfigurationsordner `andrometaculasters`
automatisch nach `bufferly` migriert, sodass vorhandene Notizen und Einstellungen
erhalten bleiben. Läuft die alte Instanz noch, verwendet die App weiterhin den
alten Ordner, bis sie beendet wird.

Unter Linux/macOS wird die Datei mit `600`-Rechten erstellt, da der Puffer
Geheimnisse enthalten kann. Schreibvorgänge erfolgen atomar (temporäre Datei +
`os.replace`); ist das JSON beschädigt, wird es in
`notes.corrupt-YYYYMMDD-HHMMSS.json` umbenannt (die letzten 5 Kopien werden
behalten), die App zeigt eine Warnung und startet neu. Es kann immer nur eine
Instanz laufen, was die Datei davor schützt, von zwei Fenstern überschrieben zu
werden. Das Format ist mit der alten GTK-Version kompatibel, sodass alte
Registerkarten und Einstellungen korrekt geladen werden.

## Oberflächensprache

Die Oberfläche ist in Englisch, Russisch, Spanisch, Deutsch, Französisch und
vereinfachtes Chinesisch übersetzt. Englisch ist der Standard. Beim ersten Start
erkennt Bufferly die Sprache anhand der Systemsprache und fragt, ob sie beibehalten
werden soll; die Antwort wird in `notes.json` unter dem Schlüssel `language`
gespeichert. Die Sprache lässt sich jederzeit unter **Einstellungen →
Oberflächensprache** ändern; die App bietet einen Neustart an, damit die neue
Sprache überall angewendet wird.

Die Übersetzungskataloge liegen in `i18n.py`. Englische Ausgangszeichenketten
sind die Schlüssel, sodass eine fehlende Übersetzung auf den englischen
Originaltext zurückfällt.

## Das Projekt unterstützen

Bufferly ist kostenlos und Open Source. Wenn es Ihnen Zeit spart, können Sie die
Entwicklung unterstützen. GitHub Sponsors, Stripe und PayPal funktionieren für
Maintainer in Russland nicht, daher sind die verfügbaren Optionen in
[DONATE.md](DONATE.md) aufgeführt — Boosty, DonationAlerts, CloudTips, YooMoney,
T-Bank und Krypto.

Der Menüeintrag **Hilfe → Projekt unterstützen** öffnet die Spenden-Seite und
**Hilfe → Projektwebsite** öffnet das Repository.

## Tests und CI

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
```

Die Tests führen Qt im Modus `offscreen` aus und berühren nie den echten
Konfigurationsordner: Zustand, Suche, Sprachen, Screenshots, Import und
Registerkarten-Wiederherstellung werden in einem temporären Verzeichnis geprüft.
GitHub Actions führt die Tests und den Linter bei jedem Push und Pull Request aus
(`.github/workflows/tests.yml`), und der Binär-Build prüft zusätzlich, ob
`APP_VERSION` zum `v*`-Tag passt.

## Abhängigkeiten

```bash
pip install -r requirements.txt
```

- **PySide6** — plattformübergreifende UI (Qt 6);
- **Pygments** — Syntaxhervorhebung;
- **markdown** — Markdown-Vorschau;
- **PyYAML** — YAML formatieren und prüfen, YAML ↔ JSON konvertieren;
- **cryptography** — Passwortverschlüsselung für Tabs (zur Laufzeit optional:
  ohne das Paket funktioniert die App weiter, die Verschlüsselung ist aber
  deaktiviert).

Zum Bauen von Binärdateien wird zusätzlich **PyInstaller** benötigt; `build.sh`
und `build.ps1` installieren es automatisch.

Unter Ubuntu/Debian benötigt Qt möglicherweise:

```bash
sudo apt install python3-venv libxcb-cursor0 libxkbcommon-x11-0 libegl1
```

Wenn unter Linux `Could not load the Qt platform plugin "xcb"` angezeigt wird,
installieren Sie die oben genannten Pakete. Wenn sich das Fenster unter Wayland
seltsam verhält, versuchen Sie:

```bash
QT_QPA_PLATFORM=xcb python devops-notepad.py
```

## Projektdateien

- `devops-notepad.py` — die Anwendung;
- `i18n.py` — Oberflächenübersetzungen und Spracherkennung;
- [`docs/tools.md`](docs/tools.md) — ausführliche Referenz aller Befehle im
  **Werkzeuge**-Menü (auf Englisch);
- `requirements.txt` — Python-Abhängigkeiten;
- `requirements-dev.txt` — pytest und ruff für Tests;
- `tests/` — automatisierte Tests für die Kernlogik;
- `install.sh` — Installation unter Linux/macOS;
- `install.ps1` — Installation unter Windows;
- `build.sh`, `build.ps1` — Binär-Builds;
- `assets/` — Symbole und deren Generator;
- `.github/workflows/build.yml` — Binär-Build in GitHub Actions;
- `.github/workflows/tests.yml` — Tests und Linter;
- `devops-notepad.desktop` — Linux-Desktop-Eintrag.

## Neu in 2.3

- **Werkzeuge-Menü** mit den Untermenüs **Text**, **Konvertieren**, **Daten**,
  **Netzwerk**, **Erzeugen**, **Hashes** und **Linux**: Zeilen sortieren,
  duplizierte entfernen, nummerieren und mischen, Groß-/Kleinschreibung und
  Namensstil ändern; Base64/Base64 URL/URL/Hex/HTML, YAML ↔ JSON, CSV → JSON
  und Markdown, JSON Lines ↔ JSON, TOML → JSON, `.env` ↔ JSON, Query-String ↔
  JSON, XML/JSON formatieren und minimieren, JSON/YAML und Kubernetes-Namen
  prüfen, Kubernetes-Ressourcen und -Images auflisten, E-Mails extrahieren;
  IP-/CIDR-Rechner, IP-Adressen, URLs und Hosts extrahieren, URL analysieren,
  Netze aufteilen und zusammenfassen, MAC-Formate, HTTP-Statuscodes, Ports
  nachschlagen; UUID v4/v7, zufällige Passwörter, Hex- und Base64-Token,
  zufälliger Port, MD5/SHA-1/SHA-256/SHA-512, HMAC,
  SSH-Schlüsselfingerabdrücke und Zertifikatsinformationen; chmod-Rechner und
  Cron-Ausdrücke; JWT dekodieren, Unix-Zeitstempel ↔ Datum, Vergleich zweier
  Tabs (unified diff), farbige Hervorhebung der Unterschiede zwischen den
  geteilten Ansichten mit markierten Wörtern (`Ctrl+Alt+D`), ein
  Vergleichspanel unten im Fenster (`Ctrl+Alt+Shift+D`) und Export aller Tabs
  als ZIP.
- **Kodierungserkennung** (Datei → Kodierung): erkennt automatisch UTF-8/UTF-16,
  Windows-125x, KOI8-R, CP866, ISO-8859-5 und CJK; die Datei lässt sich mit
  einer anderen Kodierung neu öffnen und in der gewählten speichern.
- **Tab-Verschlüsselung mit Passwort** (Werkzeuge → Verschlüsselung): In
  `notes.json` steht nur der Geheimtext; nach einem Neustart bleibt der Tab bis
  zur Passworteingabe gesperrt. Verwendet AES (`cryptography`) und PBKDF2.
- **Sitzungs-Snapshots** (Datei → Snapshots): Tabsatz speichern und
  wiederherstellen, die letzten 20 bleiben erhalten; vor dem Wiederherstellen
  wird die aktuelle Sitzung automatisch gesichert.
- **Zuletzt verwendete Dateien**, **Suchverlauf** und **Regex-Vorlagen**.
- **Befehlspalette** (`Ctrl+Shift+P`), Editor-Schriftart, Akzentfarbe und
  Kompaktmodus in den **Einstellungen**; `+`-Button in der Tab-Leiste.
- Neue Tastenkürzel: `Ctrl+Tab` / `Ctrl+Shift+Tab`, `Ctrl+1…9`, `Ctrl+G`,
  `Ctrl+D`, `Ctrl+/`.
