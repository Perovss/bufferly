# Bufferly

<p align="center"><img src="assets/icon.png" width="112" alt="Icône de Bufferly"></p>

[English](README.md) · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · **Français** · [简体中文](README.zh.md)

Un bloc-notes à onglets multiplateforme pour conserver des textes temporaires
de DevOps. Fonctionne sous **Linux, Windows et macOS** (Python 3 + PySide6/Qt).
Le texte est enregistré automatiquement et la fenêtre peut rester au-dessus des
autres fenêtres.

Guides détaillés (en anglais et en russe) : [installation](docs/install.md),
[utilisation](docs/usage.md), [outils](docs/tools.md), [données](docs/data.md)
et [développement](docs/development.md).

## Fonctionnalités

- Plusieurs onglets, chacun avec son propre **nom**, sa **couleur** et son
  langage de coloration syntaxique.
- Un bouton de fermeture au bord droit de chaque onglet ; double-cliquez dessus
  pour le renommer.
- Noms d'onglets uniques : les doublons sont numérotés automatiquement —
  `Buffer`, `Buffer (2)`, `Buffer (3)`. Le nom est limité à 20 caractères,
  suffixe compris.
- Déplacez les onglets à la souris, y compris vers l'autre volet lorsque l'écran
  est divisé.
- La couleur de l'onglet sert d'arrière-plan ; modifiez-la par un clic droit sur
  le nom.
- **Détection automatique du langage** d'après le contenu (YAML, JSON, Shell,
  Python, XML, SQL, TOML, INI, Markdown) — fonctionne pendant la saisie et via
  le bouton **Détecter le langage**. La liste comprend aussi Dockerfile,
  Terraform/HCL, PowerShell, Nginx, Makefile, JavaScript, TypeScript, Go et C#.
  Un choix manuel désactive la détection automatique pour cet onglet.
- Coloration syntaxique via **Pygments** (le même code sur chaque OS).
- **Lint d'indentation** : une indentation invalide ou un mélange de
  tabulations et d'espaces est souligné d'une vague rouge avec une infobulle.
  Python, YAML et Makefile ont des vérifications dédiées. Activable via
  **Affichage → Surligner les erreurs d'indentation**.
- **Outils DevOps étendus** : analyse de Dockerfile, résumés Compose et CI,
  modèles GitHub Actions et GitLab CI, analyse de journaux et d'access logs,
  curl → code, résumés des ports et du DNS, analyse de `.env`, audit de
  manifestes Kubernetes, recherche et masquage de secrets, comparaison de
  clés de configuration, et générateur de règles iptables avec aperçu.
- Numéros de ligne et mise en évidence de la ligne courante dans l'éditeur.
- **Aperçu Markdown** dans une fenêtre divisée : le bouton **Aperçu** ou
  `Ctrl+M` ; l'aperçu se met à jour pendant la saisie et suit le thème courant.
- **Mise en forme Markdown rapide** : gras, italique, titres, listes,
  citations, liens, code et lignes horizontales.
- Enregistrement automatique 0,7 s après la saisie et à la fermeture de la
  fenêtre.
- Option **Toujours au-dessus** — la fenêtre se comporte comme un pense-bête.
- Préréglages d'**opacité de l'arrière-plan** (30–100 %) dans **Paramètres** :
  l'arrière-plan devient translucide tandis que le texte reste opaque et net. Le
  réglage est mémorisé.
- Collez du texte et des images du presse-papiers directement dans une note
  (`Ctrl+V` ; `Ctrl+Shift+V` force une image).
- Copiez tout l'onglet courant dans le presse-papiers.
- **Rechercher et remplacer** dans tous les tampons à la fois (`Ctrl+F` /
  `Ctrl+H`) : une liste de résultats avec saut vers l'occurrence et mise en
  évidence, remplacement d'une occurrence ou de toutes, expressions régulières,
  respect de la casse, mots entiers et recherche limitée à l'onglet courant.
- **Ouvrez et enregistrez des fichiers ordinaires** (`Ctrl+O`, `Ctrl+Shift+S`)
  et faites glisser des fichiers dans la fenêtre : le texte s'ouvre dans un
  nouvel onglet avec la coloration syntaxique selon l'extension, une image est
  ajoutée comme capture d'écran.
- Lors de l'enregistrement, l'extension est choisie selon le langage du tampon ;
  vous pouvez la remplacer par n'importe quelle autre dans la boîte de dialogue.
- **Rouvrez un onglet fermé** (`Ctrl+Shift+T`) et fermez les onglets avec le
  bouton central de la souris.
- La position du curseur, le défilement, la capture d'écran sélectionnée, les
  tailles des volets et l'état maximisé sont restaurés entre les lancements.
- Compteur de lignes/mots/caractères et état d'enregistrement.
- Thème de l'application (système / clair / sombre), mémorisé à la fermeture.
- Taille de police (9–32 pt), y compris `Ctrl+molette` et `Ctrl++` / `Ctrl+-` ;
  réinitialisation avec `Ctrl+0`. Le réglage est mémorisé à la fermeture.
- Le texte et les noms des onglets restent lumineux même lorsque la fenêtre n'a
  pas le focus.
- Une seule instance peut s'exécuter à la fois, ainsi deux fenêtres n'écrasent
  jamais mutuellement leur `notes.json`.
- Un `notes.json` corrompu est enregistré sous
  `notes.corrupt-YYYYMMDD-HHMMSS.json` avec un avertissement au lieu d'être
  écrasé au prochain plantage.
- **Interface multilingue** : anglais (par défaut), russe, espagnol, allemand,
  français et chinois simplifié. Au premier lancement, l'application détecte la
  langue à partir de la locale du système et vous demande de la confirmer ; la
  langue peut être changée à tout moment dans **Paramètres → Langue de
  l'interface**.

## Démarrage rapide

Python 3.9+ est requis.

**Linux / macOS :**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python devops-notepad.py
```

**Windows (PowerShell) :**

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
./install.sh             # lanceur + entrée de menu (Linux) ou .app (macOS)
./install.sh --autostart # démarre aussi avec la session
./install.sh --hotkey    # lie aussi Ctrl+Alt+N (Linux/GNOME)
```

Les options peuvent être combinées : `./install.sh --autostart --hotkey`.
L'installation se fait dans votre répertoire personnel et ne nécessite pas
`sudo`. Le script crée un environnement virtuel dédié afin que le Python du
système reste intact.

### Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Avec démarrage automatique :

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Autostart
```

Le script crée un environnement virtuel dans `%LOCALAPPDATA%\Bufferly`, un
raccourci dans le menu Démarrer et, éventuellement, une entrée de démarrage
automatique.

## Binaires précompilés

Bufferly peut être empaqueté avec PyInstaller, ainsi Python n'est pas nécessaire
sur la machine cible.

### Téléchargement

GitHub Actions construit des binaires Linux, Windows et macOS lorsqu'un tag `v*`
est poussé (par exemple `v2.3.0`) ou manuellement via **Actions → Build
binaries → Run workflow**. Les fichiers apparaissent dans les artefacts du
lancement et, pour les tags, dans la GitHub Release.

- `...-onedir.tar.gz` / `.zip` — un dossier avec l'application, démarrage le
  plus rapide (recommandé) ;
- `...-onefile...` / `.exe` — un fichier unique qui se décompresse dans un
  dossier temporaire au démarrage et met un peu plus longtemps à se lancer ;
- sur macOS, les deux archives contiennent un `.app`.

Les lignes longues passent à la ligne selon la largeur de la fenêtre dans tous
les onglets ; le retour à la ligne peut être désactivé dans **Paramètres → Retour
à la ligne** et le réglage est mémorisé entre les lancements.

Le binaire Linux cible glibc 2.35+ (Ubuntu 22.04 ou plus récent) — une exigence
de PySide6 lui-même. La version macOS construite en CI est pour Apple Silicon
(`arm64`) ; pour Intel, compilez sur un Mac Intel ou ajoutez `macos-15-intel` à
la matrice du workflow.

### Compiler soi-même

Linux/macOS :

```bash
./build.sh
```

Windows (PowerShell) :

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

Les scripts créent un environnement `.build-venv`, installent PyInstaller et
placent le résultat dans `dist/`. Le binaire Windows doit être compilé sous
Windows et le binaire macOS sous macOS. Un binaire fini peut être vérifié avec
`Bufferly --check` (un code de sortie `0` signifie que tout est en ordre).

### Signature et avertissements

- Windows SmartScreen peut avertir si le binaire n'est pas signé.
- macOS Gatekeeper : pour un `.app` non signé, faites un clic droit → **Ouvrir**,
  ou exécutez `xattr -dr com.apple.quarantine Bufferly.app`.
- Linux : les mêmes bibliothèques système que pour la version pip sont requises
  (`libxcb-cursor0` etc.).

## Raccourcis clavier

| Touches | Action |
| --- | --- |
| `Ctrl+N` | nouvel onglet |
| `Ctrl+O` | ouvrir un fichier dans un nouvel onglet |
| `Ctrl+Shift+S` | enregistrer le tampon courant dans un fichier |
| `Ctrl+S` | enregistrer maintenant |
| `Ctrl+W` | fermer l'onglet (le dernier onglet est vidé à la place) |
| `Ctrl+Shift+T` | rouvrir le dernier onglet fermé |
| `Ctrl+Shift+C` | copier le texte de l'onglet |
| `Ctrl+F` | ouvrir le panneau de recherche et remplacement |
| `Ctrl+H` | ouvrir le panneau avec le focus sur le champ de remplacement |
| `F3` / `Shift+F3` | occurrence suivante / précédente |
| `Ctrl+Alt+C` | copier la capture d'écran courante dans le presse-papiers |
| `Ctrl+PageUp` / `Ctrl+PageDown` | onglet précédent / suivant |
| `Ctrl+M` | basculer l'aperçu Markdown |
| `Ctrl+Shift+H` | afficher/masquer le second volet avec un tampon indépendant |
| `Ctrl+V` | coller du texte ; une image est ajoutée seulement s'il n'y a pas de texte dans le presse-papiers |
| `Ctrl+Shift+V` | coller une image du presse-papiers comme capture d'écran |
| `Ctrl+B` | gras |
| `Ctrl+I` | italique |
| `Ctrl+K` | lien |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | augmenter / diminuer / réinitialiser la police |
| `Ctrl+molette` | modifier la taille de police en douceur |
| `F1` | aide sur les raccourcis clavier |
| `F2` | renommer l'onglet (placer le focus sur le champ du nom) |
| `Esc` | fermer le panneau de recherche |
| `Ctrl+Q` | quitter |

Un double-clic sur le nom d'un onglet place aussi le focus sur le champ de
renommage. Le bouton central de la souris ferme un onglet. Un clic droit sur un
onglet ouvre un menu : renommer, couleur, déplacer vers l'autre volet, fermer.

Le thème, la taille de police et l'opacité de l'arrière-plan se configurent
dans **Paramètres** et sont mémorisés à la fermeture.

## Rechercher et remplacer

Le panneau s'ouvre avec `Ctrl+F` (champ de recherche) ou `Ctrl+H` (champ de
remplacement au focus), ainsi que depuis le menu **Édition**. Si du texte était
sélectionné dans l'éditeur avant l'ouverture, il est inséré dans le champ de
recherche. `Entrée` et le bouton **Rechercher** passent à l'occurrence suivante ;
un double-clic sur une ligne de la liste ouvre l'onglet correspondant et
sélectionne l'occurrence. `Esc` ferme le panneau.

Options : **respect de la casse**, **mot entier**, **Regex** (expressions
régulières Python) et **dans tous les onglets** (activé par défaut). Lorsque
cette dernière option est désactivée, seul le tampon courant est recherché.
Toutes les occurrences sont mises en évidence dans l'éditeur, la courante plus
vivement. **Remplacer** modifie l'occurrence courante et passe à la suivante ;
**Remplacer tout** modifie toutes les occurrences, y compris dans l'autre volet.
La liste et le compteur se mettent à jour automatiquement pendant la saisie et
après les modifications. Le panneau de résultats peut être redimensionné avec le
séparateur.

## Captures d'écran et écran divisé

- Les **captures d'écran** ne sont pas stockées dans `notes.json` mais dans des
  fichiers séparés du dossier `screenshots/` à côté de `notes.json` ; la note
  conserve un lien relatif. Ajoutez une capture via **Fichier → Captures d'écran
  → Ajouter une capture…** (ou en faisant glisser une image dans la fenêtre),
  **Coller depuis le presse-papiers** (`Ctrl+V` ; si le presse-papiers contient
  du texte, c'est le texte qui est collé, tandis que `Ctrl+Shift+V` colle
  toujours une image), ou **Prendre une capture de la fenêtre**. **Supprimer la
  capture** supprime le lien et ne supprime le fichier que si aucun autre onglet
  ne le référence. **Supprimer des captures en masse…** ouvre une liste des
  captures de l'onglet courant : cochez le groupe voulu (ou **Tout
  sélectionner**) et cliquez sur **Supprimer**. **Supprimer toutes les
  captures…** supprime toutes les captures de l'onglet après confirmation. Les
  fichiers de capture ne sont supprimés que lorsqu'ils ne sont plus référencés
  nulle part. Les mêmes actions sont disponibles dans **Fichier → Captures
  d'écran** et dans le menu contextuel de l'image.
- **Copier une capture vers d'autres applications** — `Ctrl+Alt+C`, l'élément
  **Copier la capture dans le presse-papiers** dans **Fichier → Captures
  d'écran**, un clic droit sur l'image, ou `Ctrl+C` lorsque l'image elle-même a
  le focus. Une véritable image PNG (plus un lien vers le fichier) est placée
  dans le presse-papiers, elle peut donc être collée dans une messagerie, un
  document ou un éditeur graphique.
- Passer d'une capture à l'autre dans une note — les flèches **◀ / ▶** du
  panneau de capture, le menu **Capture suivante/précédente**, ou un clic droit
  sur l'image. À côté des flèches se trouve un compteur `Capture 2/5` ; avec une
  seule capture, les flèches sont masquées.
- **Écran divisé** (menu **Affichage**) :
  - **éditeur + aperçu Markdown** — `Ctrl+M` ;
  - **texte + capture d'écran** — **Texte + capture**, affiche la capture
    courante à côté de la note ;
  - **deux tampons différents côte à côte** — **Deux tampons côte à côte**
    (`Ctrl+Shift+H`), deux volets d'onglets indépendants. Faites glisser un
    onglet sur la barre d'onglets ou sur le texte du second volet ; **Déplacer
    vers l'autre volet** fait de même depuis le menu et le menu contextuel de
    l'onglet. Lorsque le second volet est désactivé, ses onglets passent
    automatiquement dans le volet gauche et restent modifiables — les tampons ne
    disparaissent jamais. Lorsqu'il est réactivé, ils retrouvent leur place dans
    le volet droit ; la disposition est mémorisée, y compris entre les
    lancements.

L'état des captures, l'image sélectionnée, les volets, l'opacité et le mode de
division sont enregistrés dans `notes.json`. Les fichiers qui ne sont plus
référencés (par exemple après la suppression d'un onglet) sont supprimés
automatiquement, mais seulement après 7 jours — les images récentes sont
laissées intactes au cas où l'action serait annulée.

## Markdown

L'aperçu s'ouvre avec le bouton **Aperçu** de la barre supérieure ou `Ctrl+M`.
L'éditeur et l'aperçu partagent la fenêtre et le séparateur peut être déplacé.
L'aperçu se met à jour 0,3 s après la saisie et utilise les couleurs du thème
courant. La position de défilement est conservée lors du rafraîchissement.

Le menu avec la lettre **B** insère du balisage : gras, italique, barré, titre,
listes à puces et numérotées, citation, lien, code en ligne et en bloc, et une
ligne horizontale. Si du texte est sélectionné, le balisage entoure la
sélection ; sinon, les marqueurs sont insérés avec le curseur placé pour le
texte.

Les liens externes de l'aperçu s'ouvrent dans le navigateur du système. Les
tableaux, blocs de code, citations et listes de cases `- [ ]` / `- [x]` sont
pris en charge (affichés sous forme de ☐ et ☑).

L'aperçu est facultatif : sans la bibliothèque `markdown`, il affiche le texte
source dans un bloc simple tandis que tout le reste continue de fonctionner. La
coloration syntaxique est facultative elle aussi — sans `Pygments`, l'éditeur
fonctionne comme un éditeur de texte simple.

## Où les données sont stockées

Tous les onglets vivent dans un unique fichier JSON, `notes.json` :

| OS | Chemin |
| --- | --- |
| Linux | `~/.config/bufferly/notes.json` |
| macOS | `~/Library/Application Support/bufferly/notes.json` |
| Windows | `%APPDATA%\bufferly\notes.json` |

Au premier lancement, l'ancien dossier de configuration `andrometaculasters` est
migré automatiquement vers `bufferly`, de sorte que les notes et réglages
existants sont conservés. Si l'ancienne instance fonctionne encore,
l'application continue d'utiliser l'ancien dossier jusqu'à ce qu'elle se ferme.

Sous Linux/macOS, le fichier est créé avec les permissions `600`, car le tampon
peut contenir des secrets. Les écritures sont atomiques (fichier temporaire +
`os.replace`) ; si le JSON est corrompu, il est renommé en
`notes.corrupt-YYYYMMDD-HHMMSS.json` (les 5 dernières copies sont conservées),
l'application affiche un avertissement et repart de zéro. Une seule instance
peut s'exécuter à la fois, ce qui protège le fichier contre l'écrasement par
deux fenêtres. Le format est compatible avec l'ancienne version GTK, de sorte
que les anciens onglets et réglages se chargent correctement.

## Langue de l'interface

L'interface est traduite en anglais, russe, espagnol, allemand, français et
chinois simplifié. L'anglais est la langue par défaut. Au premier lancement,
Bufferly détecte la langue à partir de la locale du système et demande s'il faut
la conserver ; la réponse est enregistrée dans `notes.json` sous la clé
`language`. Vous pouvez changer la langue à tout moment dans **Paramètres →
Langue de l'interface** ; l'application propose de redémarrer pour que la
nouvelle langue soit appliquée partout.

Les catalogues de traduction se trouvent dans `i18n.py`. Les chaînes sources
anglaises servent de clés, ainsi une traduction manquante revient au texte
original anglais.

## Soutenir le projet

Bufferly est gratuit et open source. S'il vous fait gagner du temps, vous pouvez
soutenir son développement. GitHub Sponsors, Stripe et PayPal ne fonctionnent
pas pour les mainteneurs en Russie, les options disponibles sont donc listées
dans [DONATE.md](DONATE.md) — Boosty, DonationAlerts, CloudTips, YooMoney,
T-Bank et crypto.

L'élément de menu **Aide → Soutenir le projet** ouvre la page de dons, et
**Aide → Site web du projet** ouvre le dépôt.

## Tests et CI

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
```

Les tests exécutent Qt en mode `offscreen` et ne touchent jamais au vrai dossier
de configuration : l'état, la recherche, les langues, les captures d'écran,
l'import et la restauration des onglets sont vérifiés dans un répertoire
temporaire. GitHub Actions exécute les tests et le linter à chaque push et
pull request (`.github/workflows/tests.yml`), et la compilation du binaire
vérifie en plus que `APP_VERSION` correspond au tag `v*`.

## Dépendances

```bash
pip install -r requirements.txt
```

- **PySide6** — interface multiplateforme (Qt 6) ;
- **Pygments** — coloration syntaxique ;
- **markdown** — aperçu Markdown ;
- **PyYAML** — formatage et validation YAML, conversion YAML ↔ JSON ;
- **cryptography** — chiffrement des onglets par mot de passe (facultatif à
  l’exécution : sans lui l’application fonctionne, mais le chiffrement est
  désactivé).

La compilation des binaires nécessite en plus **PyInstaller** ; `build.sh` et
`build.ps1` l'installent automatiquement.

Sous Ubuntu/Debian, Qt peut avoir besoin de :

```bash
sudo apt install python3-venv libxcb-cursor0 libxkbcommon-x11-0 libegl1
```

Si Linux affiche `Could not load the Qt platform plugin "xcb"`, installez les
paquets ci-dessus. Sous Wayland, si la fenêtre se comporte mal, essayez :

```bash
QT_QPA_PLATFORM=xcb python devops-notepad.py
```

## Fichiers du projet

- `devops-notepad.py` — l'application ;
- `i18n.py` — traductions de l'interface et détection de la locale ;
- [`docs/tools.md`](docs/tools.md) — référence détaillée de toutes les commandes du
  menu **Outils** (en anglais) ;
- `requirements.txt` — dépendances Python ;
- `requirements-dev.txt` — pytest et ruff pour les tests ;
- `tests/` — tests automatisés de la logique principale ;
- `install.sh` — installation sous Linux/macOS ;
- `install.ps1` — installation sous Windows ;
- `build.sh`, `build.ps1` — compilation des binaires ;
- `assets/` — icônes et leur générateur ;
- `.github/workflows/build.yml` — compilation des binaires dans GitHub Actions ;
- `.github/workflows/tests.yml` — tests et linter ;
- `devops-notepad.desktop` — entrée de bureau Linux.

## Nouveautés de la 2.3

- **Menu Outils** avec les sous-menus **Texte**, **Convertir**, **Données**,
  **Réseau**, **Générer**, **Empreintes** et **Linux** : trier, dédupliquer,
  numéroter et mélanger les lignes, changer la casse et le style des noms ;
  Base64/Base64 URL/URL/hex/HTML, YAML ↔ JSON, CSV → JSON et Markdown,
  JSON Lines ↔ JSON, TOML → JSON, `.env` ↔ JSON, chaîne de requête ↔ JSON,
  formatage et minification XML/JSON, validation JSON/YAML et des noms
  Kubernetes, liste des ressources et images Kubernetes, extraction des
  e-mails ; calculateur IP/CIDR, extraction des IP, URL et hôtes, analyse
  d’URL, découpage et résumé de réseaux, formats MAC, codes de statut HTTP,
  recherche de ports ; UUID v4/v7, mots de passe aléatoires, jetons hex et
  Base64, port aléatoire, empreintes MD5/SHA-1/SHA-256/SHA-512, HMAC,
  empreintes de clés SSH et informations de certificats ; calculateur chmod et
  expressions cron ; décodage JWT, convertisseur horodatage Unix ↔ date,
  comparaison de deux onglets (unified diff), surlignage coloré des différences
  entre les volets divisés avec les mots modifiés (`Ctrl+Alt+D`), un panneau de
  comparaison en bas de la fenêtre (`Ctrl+Alt+Shift+D`) et export de tous les
  onglets en ZIP.
- **Détection de l'encodage** (Fichier → Encodage) : reconnaît automatiquement
  UTF-8/UTF-16, Windows-125x, KOI8-R, CP866, ISO-8859-5 et les encodages CJK ;
  permet de rouvrir le fichier avec un autre encodage et de l'enregistrer avec
  celui choisi.
- **Chiffrement des onglets par mot de passe** (Outils → Chiffrement) : seul le
  texte chiffré est stocké dans `notes.json` ; après un redémarrage, l'onglet
  reste verrouillé jusqu'à la saisie du mot de passe. AES (`cryptography`) et
  PBKDF2.
- **Instantanés de session** (Fichier → Instantanés) : enregistrer et restaurer
  l'ensemble des onglets, les 20 derniers sont conservés ; la session en cours
  est sauvegardée automatiquement avant une restauration.
- **Fichiers récents**, **historique de recherche** et **modèles regex**.
- **Palette de commandes** (`Ctrl+Shift+P`), police de l'éditeur, couleur
  d'accent et mode compact dans les **Paramètres** ; bouton `+` dans la barre
  d'onglets.
- Nouveaux raccourcis : `Ctrl+Tab` / `Ctrl+Shift+Tab`, `Ctrl+1…9`, `Ctrl+G`,
  `Ctrl+D`, `Ctrl+/`.
