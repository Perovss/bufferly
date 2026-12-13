# Bufferly

<p align="center"><img src="assets/icon.png" width="112" alt="Icono de Bufferly"></p>

[English](README.md) · [Русский](README.ru.md) · **Español** · [Deutsch](README.de.md) · [Français](README.fr.md) · [简体中文](README.zh.md)

Un bloc de notas con pestañas y multiplataforma para guardar texto de trabajo
DevOps. Funciona en **Linux, Windows y macOS** (Python 3 + PySide6/Qt). El texto
se guarda automáticamente y la ventana puede mantenerse por encima de las demás
ventanas.

Guías detalladas (en inglés y ruso): [instalación](docs/install.md),
[uso](docs/usage.md), [herramientas](docs/tools.md), [datos](docs/data.md) y
[desarrollo](docs/development.md).

## Características

- Varias pestañas, cada una con su propio **nombre**, **color** y lenguaje de
  resaltado.
- Un botón de cierre en el borde derecho de cada pestaña; haz doble clic en él
  para renombrarla.
- Nombres de pestaña únicos: los duplicados se numeran automáticamente —
  `Buffer`, `Buffer (2)`, `Buffer (3)`. El nombre se limita a 20 caracteres,
  sufijo incluido.
- Arrastra las pestañas con el ratón, incluso a la otra zona cuando la pantalla
  está dividida.
- El color de la pestaña es el fondo de la pestaña; cámbialo con clic derecho
  sobre el nombre.
- **Detección automática del lenguaje** según el contenido (YAML, JSON, Shell,
  Python, XML, SQL, TOML, INI, Markdown) — funciona mientras escribes y mediante
  el botón **Detectar lenguaje**. La lista también incluye Dockerfile,
  Terraform/HCL, PowerShell, Nginx, Makefile, JavaScript, TypeScript, Go y C#.
  Una elección manual desactiva la detección automática para esa pestaña.
- Resaltado de sintaxis mediante **Pygments** (el mismo código en cada sistema
  operativo).
- **Lint de indentación**: la indentación no válida y la mezcla de tabulaciones
  y espacios se subrayan con una onda roja y una ayuda emergente. Python, YAML
  y Makefile tienen comprobaciones propias. Se activa en **Ver → Resaltar
  errores de indentación**.
- **Herramientas DevOps ampliadas**: revisión de Dockerfile, resúmenes de
  Compose y CI, plantillas de GitHub Actions y GitLab CI, análisis de logs y
  access logs, curl → código, resúmenes de puertos y DNS, revisión de `.env`,
  auditoría de manifiestos Kubernetes, búsqueda y enmascarado de secretos,
  comparación de claves de configuración y generador de reglas iptables con
  vista previa.
- Números de línea y resaltado de la línea actual en el editor.
- **Vista previa de Markdown** en una ventana dividida: el botón **Vista previa**
  o `Ctrl+M`; la vista previa se actualiza mientras escribes y sigue el tema
  actual.
- **Formato rápido de Markdown**: negrita, cursiva, encabezados, listas, citas,
  enlaces, código y líneas horizontales.
- Guardado automático 0,7 s después de escribir y al cerrar la ventana.
- Opción **Siempre visible** — la ventana se comporta como una nota adhesiva.
- Preajustes de **opacidad del fondo** (30–100 %) en **Ajustes**: el fondo se
  vuelve translúcido mientras el texto permanece opaco y nítido. La configuración
  se recuerda.
- Pega texto e imágenes del portapapeles directamente en una nota (`Ctrl+V`;
  `Ctrl+Shift+V` fuerza una imagen).
- Copia toda la pestaña actual al portapapeles.
- **Buscar y reemplazar** en todos los búferes a la vez (`Ctrl+F` / `Ctrl+H`):
  una lista de coincidencias con salto y resaltado, reemplazar una o todas,
  expresiones regulares, distinción de mayúsculas, palabras completas y búsqueda
  solo en la pestaña actual.
- **Abrir y guardar archivos normales** (`Ctrl+O`, `Ctrl+Shift+S`) y arrastrar
  archivos a la ventana: el texto se abre en una nueva pestaña con resaltado de
  sintaxis según la extensión, y una imagen se añade como captura de pantalla.
- Al guardar, la extensión se elige según el idioma del búfer; puedes cambiarla
  por cualquier otra en el diálogo.
- **Reabrir una pestaña cerrada** (`Ctrl+Shift+T`) y cerrar pestañas con el botón
  central del ratón.
- La posición del cursor, la posición de desplazamiento, la captura
  seleccionada, los tamaños de las zonas y el estado maximizado se restauran
  entre ejecuciones.
- Contador de líneas/palabras/caracteres y estado de guardado.
- Tema de la aplicación (sistema / claro / oscuro), recordado al salir.
- Tamaño de fuente (9–32 pt), incluido `Ctrl+rueda` y `Ctrl++` / `Ctrl+-`;
  restablecer con `Ctrl+0`. La configuración se recuerda al salir.
- El texto y los nombres de las pestañas permanecen nítidos incluso cuando la
  ventana no tiene el foco.
- Solo puede ejecutarse una instancia a la vez, de modo que dos ventanas nunca
  sobrescriben el `notes.json` de la otra.
- Un `notes.json` dañado se guarda como `notes.corrupt-YYYYMMDD-HHMMSS.json` con
  una advertencia en lugar de ser sobrescrito en el siguiente fallo.
- **Interfaz multilingüe**: inglés (predeterminado), ruso, español, alemán,
  francés y chino simplificado. En el primer inicio la aplicación detecta el
  idioma a partir de la configuración regional del sistema y te pide confirmarlo;
  el idioma puede cambiarse en cualquier momento en **Ajustes → Idioma de la
  interfaz**.

## Inicio rápido

Se requiere Python 3.9+.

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

## Instalación

### Linux / macOS

```bash
chmod +x install.sh
./install.sh             # lanzador + entrada de menú (Linux) o .app (macOS)
./install.sh --autostart # también iniciar con la sesión
./install.sh --hotkey    # también vincular Ctrl+Alt+N (Linux/GNOME)
```

Las opciones se pueden combinar: `./install.sh --autostart --hotkey`. La
instalación se realiza en tu directorio personal y no necesita `sudo`. El script
crea un entorno virtual dedicado para que el Python del sistema permanezca
intacto.

### Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Con inicio automático:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Autostart
```

El script crea un entorno virtual en `%LOCALAPPDATA%\Bufferly`, un acceso directo
en el menú Inicio y, opcionalmente, una entrada de inicio automático.

## Binarios precompilados

Bufferly puede empaquetarse con PyInstaller, de modo que no se necesita Python en
la máquina de destino.

### Descarga

GitHub Actions compila binarios para Linux, Windows y macOS cuando se sube una
etiqueta `v*` (por ejemplo `v2.3.0`) o manualmente mediante **Actions → Build
binaries → Run workflow**. Los archivos aparecen en los artefactos de la
ejecución y, para las etiquetas, en la versión de GitHub.

- `...-onedir.tar.gz` / `.zip` — una carpeta con la aplicación, inicio más
  rápido (recomendado);
- `...-onefile...` / `.exe` — un único archivo que se descomprime en una carpeta
  temporal al iniciar y tarda un poco más en arrancar;
- en macOS ambos archivos contienen una `.app`.

Las líneas largas se ajustan al ancho de la ventana en todas las pestañas; el
ajuste puede desactivarse en **Ajustes → Ajuste de línea** y la configuración se
recuerda entre ejecuciones.

El binario de Linux está dirigido a glibc 2.35+ (Ubuntu 22.04 o posterior) — un
requisito de PySide6 en sí. La compilación de macOS en CI es Apple Silicon
(`arm64`); para Intel, compila en un Mac Intel o añade `macos-15-intel` a la
matriz del flujo de trabajo.

### Compilarlo tú mismo

Linux/macOS:

```bash
./build.sh
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

Los scripts crean un entorno `.build-venv`, instalan PyInstaller y colocan el
resultado en `dist/`. El binario de Windows debe compilarse en Windows y el de
macOS en macOS. Un binario terminado puede comprobarse con `Bufferly --check`
(código de salida `0` significa que todo está en orden).

### Firma y advertencias

- Windows SmartScreen puede advertir si el binario no está firmado.
- macOS Gatekeeper: para una `.app` sin firmar, haz clic derecho → **Abrir**, o
  ejecuta `xattr -dr com.apple.quarantine Bufferly.app`.
- Linux: se requieren las mismas bibliotecas del sistema que para la versión de
  pip (`libxcb-cursor0`, etc.).

## Atajos de teclado

| Teclas | Acción |
| --- | --- |
| `Ctrl+N` | nueva pestaña |
| `Ctrl+O` | abrir un archivo en una nueva pestaña |
| `Ctrl+Shift+S` | guardar el búfer actual en un archivo |
| `Ctrl+S` | guardar ahora |
| `Ctrl+W` | cerrar la pestaña (la última pestaña se limpia en su lugar) |
| `Ctrl+Shift+T` | reabrir la última pestaña cerrada |
| `Ctrl+Shift+C` | copiar el texto de la pestaña |
| `Ctrl+F` | abrir el panel de buscar y reemplazar |
| `Ctrl+H` | abrir el panel con el foco en el campo de reemplazo |
| `F3` / `Shift+F3` | buscar siguiente / anterior |
| `Ctrl+Alt+C` | copiar la captura actual al portapapeles |
| `Ctrl+PageUp` / `Ctrl+PageDown` | pestaña anterior / siguiente |
| `Ctrl+M` | alternar la vista previa de Markdown |
| `Ctrl+Shift+H` | mostrar/ocultar la segunda zona con un búfer independiente |
| `Ctrl+V` | pegar texto; una imagen se añade solo si no hay texto en el portapapeles |
| `Ctrl+Shift+V` | pegar una imagen del portapapeles como captura de pantalla |
| `Ctrl+B` | negrita |
| `Ctrl+I` | cursiva |
| `Ctrl+K` | enlace |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | aumentar / disminuir / restablecer la fuente |
| `Ctrl+rueda` | cambiar suavemente el tamaño de la fuente |
| `F1` | ayuda de atajos de teclado |
| `F2` | renombrar la pestaña (enfocar el campo de nombre) |
| `Esc` | cerrar el panel de búsqueda |
| `Ctrl+Q` | salir |

Hacer doble clic en el nombre de una pestaña también enfoca el campo de renombrar.
El botón central del ratón cierra una pestaña. Hacer clic derecho en una pestaña
abre un menú: renombrar, color, mover a la otra zona, cerrar.

El tema, el tamaño de la fuente y la opacidad del fondo se configuran en
**Ajustes** y se recuerdan al salir.

## Buscar y reemplazar

El panel se abre con `Ctrl+F` (campo de búsqueda) o `Ctrl+H` (campo de reemplazo
enfocado), y desde el menú **Editar**. Si se seleccionó texto en el editor antes
de abrir, se inserta en el campo de búsqueda. `Enter` y el botón **Buscar** saltan
a la siguiente coincidencia; hacer doble clic en una fila de la lista abre la
pestaña correcta y selecciona la coincidencia. `Esc` cierra el panel.

Opciones: **distinguir mayúsculas**, **palabra completa**, **Regex**
(expresiones regulares de Python) y **en todas las pestañas** (activado de forma
predeterminada). Cuando la última opción está desactivada, solo se busca en el
búfer actual. Todas las coincidencias se resaltan en el editor, la actual con más
intensidad. **Reemplazar** cambia la coincidencia actual y salta a la siguiente;
**Reemplazar todo** cambia todas las coincidencias, incluso en la otra zona. La
lista y el contador se actualizan automáticamente mientras escribes y después de
las ediciones. El panel de resultados puede redimensionarse con el separador.

## Capturas de pantalla y pantalla dividida

- Las **capturas de pantalla** no se guardan en `notes.json` sino como archivos
  separados en la carpeta `screenshots/` junto a `notes.json`; la nota mantiene
  un enlace relativo. Añade una captura mediante **Archivo → Capturas de pantalla
  → Añadir captura…** (o arrastra una imagen a la ventana), **Pegar del
  portapapeles** (`Ctrl+V`; si el portapapeles contiene texto, se pega el texto,
  mientras que `Ctrl+Shift+V` siempre pega una imagen), o **Tomar captura de la
  ventana**. **Quitar captura** elimina el enlace y solo borra el archivo si
  ninguna otra pestaña lo referencia. **Borrar capturas en bloque…** abre una
  lista de las capturas de la pestaña actual: marca el grupo que quieras (o
  **Seleccionar todo**) y haz clic en **Borrar**. **Borrar todas las capturas…**
  elimina todas las capturas de la pestaña tras una confirmación. Los archivos de
  captura solo se eliminan cuando nada los referencia ya. Las mismas acciones
  están disponibles en **Archivo → Capturas de pantalla** y en el menú de clic
  derecho de la imagen.
- **Copiar una captura a otras aplicaciones** — `Ctrl+Alt+C`, el elemento
  **Copiar captura al portapapeles** en **Archivo → Capturas de pantalla**, clic
  derecho sobre la imagen, o `Ctrl+C` mientras la imagen misma tiene el foco. Se
  coloca una imagen PNG real (más un enlace al archivo) en el portapapeles, por lo
  que puede pegarse en un mensajero, documento o editor gráfico.
- Cambiar entre capturas de una nota — las flechas **◀ / ▶** en el panel de
  capturas, el menú **Captura siguiente/anterior**, o clic derecho sobre la
  imagen. Junto a las flechas hay un contador `Screenshot 2/5`; con una sola
  captura las flechas están ocultas.
- **Pantalla dividida** (menú **Ver**):
  - **editor + vista previa de Markdown** — `Ctrl+M`;
  - **texto + captura** — **Texto + captura**, muestra la captura actual junto a
    la nota;
  - **dos búferes diferentes en paralelo** — **Dos búferes en paralelo**
    (`Ctrl+Shift+H`), dos zonas de pestañas independientes. Arrastra una pestaña
    sobre la tira de pestañas o el texto de la segunda zona; **Mover a la otra
    zona** hace lo mismo desde el menú y el menú de clic derecho de la pestaña.
    Cuando la segunda zona se desactiva, sus pestañas pasan automáticamente a la
    zona izquierda y siguen siendo editables — los búferes nunca desaparecen.
    Cuando se vuelve a activar, regresan a sus lugares en la zona derecha; la
    disposición se recuerda, incluso entre ejecuciones.

El estado de las capturas, el fotograma seleccionado, las zonas, la opacidad y el
modo de división se guardan en `notes.json`. Los archivos sin referencias
restantes (por ejemplo, después de eliminar una pestaña) se eliminan
automáticamente, pero solo tras 7 días — las imágenes recientes se dejan intactas
por si se deshace la acción.

## Markdown

La vista previa se abre con el botón **Vista previa** de la barra superior o
`Ctrl+M`. El editor y la vista previa comparten la ventana y el divisor puede
arrastrarse. La vista previa se actualiza 0,3 s después de escribir y usa los
colores del tema actual. La posición de desplazamiento se conserva al
actualizarse.

El menú con la letra **B** inserta marcado: negrita, cursiva, tachado,
encabezado, listas con viñetas y numeradas, cita, enlace, código en línea y en
bloque, y una línea horizontal. Si hay texto seleccionado, el marcado envuelve la
selección; de lo contrario, se insertan los marcadores con el cursor colocado
para el texto.

Los enlaces externos de la vista previa se abren en el navegador del sistema. Se
admiten tablas, bloques de código, citas y listas de tareas `- [ ]` / `- [x]`
(mostradas como ☐ y ☑).

La vista previa es opcional: sin la biblioteca `markdown` muestra el texto fuente
en un bloque simple mientras todo lo demás sigue funcionando. El resaltado de
sintaxis también es opcional — sin `Pygments` el editor funciona como un editor
de texto simple.

## Dónde se almacenan los datos

Todas las pestañas viven en un único archivo JSON, `notes.json`:

| SO | Ruta |
| --- | --- |
| Linux | `~/.config/bufferly/notes.json` |
| macOS | `~/Library/Application Support/bufferly/notes.json` |
| Windows | `%APPDATA%\bufferly\notes.json` |

En el primer inicio, la antigua carpeta de configuración `andrometaculasters` se
migra a `bufferly` automáticamente, de modo que se conservan las notas y la
configuración existentes. Si la instancia antigua sigue en ejecución, la
aplicación continúa usando la carpeta antigua hasta que se cierre.

En Linux/macOS el archivo se crea con permisos `600`, ya que el búfer puede
contener secretos. Las escrituras son atómicas (archivo temporal + `os.replace`);
si el JSON está dañado, se renombra a `notes.corrupt-YYYYMMDD-HHMMSS.json` (se
conservan las últimas 5 copias), la aplicación muestra una advertencia y empieza
de nuevo. Solo puede ejecutarse una instancia a la vez, lo que protege el archivo
de ser sobrescrito por dos ventanas. El formato es compatible con la antigua
versión GTK, por lo que las pestañas y la configuración antiguas se cargan
correctamente.

## Idioma de la interfaz

La interfaz está traducida al inglés, ruso, español, alemán, francés y chino
simplificado. El inglés es el predeterminado. En el primer inicio Bufferly
detecta el idioma a partir de la configuración regional del sistema y pregunta si
deseas conservarlo; la respuesta se guarda en `notes.json` bajo la clave
`language`. Puedes cambiar el idioma en cualquier momento en **Ajustes → Idioma de la
interfaz**; la aplicación ofrece reiniciar para que el nuevo idioma se aplique en
todas partes.

Los catálogos de traducción están en `i18n.py`. Las cadenas de origen en inglés
son las claves, por lo que una traducción faltante recurre al original en inglés.

## Apoya el proyecto

Bufferly es gratuito y de código abierto. Si te ahorra tiempo, puedes apoyar su
desarrollo. GitHub Sponsors, Stripe y PayPal no funcionan para los mantenedores
en Rusia, por lo que las opciones disponibles se enumeran en [DONATE.md](DONATE.md)
— Boosty, DonationAlerts, CloudTips, YooMoney, T-Bank y criptomonedas.

El elemento de menú **Ayuda → Apoyar el proyecto** abre la página de donaciones, y
**Ayuda → Sitio web del proyecto** abre el repositorio.

## Pruebas y CI

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
```

Las pruebas ejecutan Qt en modo `offscreen` y nunca tocan la carpeta de
configuración real: el estado, la búsqueda, los idiomas, las capturas de pantalla,
la importación y la restauración de pestañas se comprueban en un directorio
temporal. GitHub Actions ejecuta las pruebas y el linter en cada push y solicitud
de extracción (`.github/workflows/tests.yml`), y la compilación del binario además
verifica que `APP_VERSION` coincida con la etiqueta `v*`.

## Dependencias

```bash
pip install -r requirements.txt
```

- **PySide6** — interfaz multiplataforma (Qt 6);
- **Pygments** — resaltado de sintaxis;
- **markdown** — vista previa de Markdown;
- **PyYAML** — formateo y validación de YAML, conversión YAML ↔ JSON;
- **cryptography** — cifrado de pestañas con contraseña (opcional en tiempo de
  ejecución: sin él la aplicación sigue funcionando, pero el cifrado se
  desactiva).

Compilar los binarios requiere además **PyInstaller**; `build.sh` y `build.ps1` lo
instalan automáticamente.

En Ubuntu/Debian, Qt puede necesitar:

```bash
sudo apt install python3-venv libxcb-cursor0 libxkbcommon-x11-0 libegl1
```

Si Linux muestra `Could not load the Qt platform plugin "xcb"`, instala los
paquetes anteriores. En Wayland, si la ventana se comporta mal, prueba:

```bash
QT_QPA_PLATFORM=xcb python devops-notepad.py
```

## Archivos del proyecto

- `devops-notepad.py` — la aplicación;
- `i18n.py` — traducciones de la interfaz y detección de idioma;
- [`docs/tools.md`](docs/tools.md) — referencia detallada de todos los comandos del
  menú **Herramientas** (en inglés);
- `requirements.txt` — dependencias de Python;
- `requirements-dev.txt` — pytest y ruff para las pruebas;
- `tests/` — pruebas automatizadas de la lógica principal;
- `install.sh` — instalación en Linux/macOS;
- `install.ps1` — instalación en Windows;
- `build.sh`, `build.ps1` — compilaciones de binarios;
- `assets/` — iconos y su generador;
- `.github/workflows/build.yml` — compilación de binarios en GitHub Actions;
- `.github/workflows/tests.yml` — pruebas y linter;
- `devops-notepad.desktop` — entrada de escritorio de Linux.

## Novedades de la 2.3

- **Menú Herramientas** con submenús **Texto**, **Convertir**, **Datos**,
  **Red**, **Generar**, **Hashes** y **Linux**: ordenar y deduplicar líneas,
  numerar y mezclar, cambiar mayúsculas/minúsculas y estilo de nombres;
  Base64/Base64 URL/URL/hex/HTML, YAML ↔ JSON, CSV → JSON y Markdown,
  JSON Lines ↔ JSON, TOML → JSON, `.env` ↔ JSON, cadena de consulta ↔ JSON,
  formatear y minimizar XML/JSON, validar JSON/YAML y nombres de Kubernetes,
  listar recursos e imágenes de Kubernetes, extraer e-mail; calculadora IP/CIDR,
  extraer IP, URL y hosts, analizar URL, dividir y resumir redes, formatos MAC,
  códigos de estado HTTP, buscar puertos; UUID v4/v7, contraseñas aleatorias,
  tokens hex y Base64, puerto aleatorio, hashes MD5/SHA-1/SHA-256/SHA-512,
  HMAC, huellas de claves SSH e información de certificados; calculadora chmod
  y expresiones cron; decodificar JWT, conversor de marca de tiempo Unix ↔
  fecha, comparación de dos pestañas (unified diff), resaltado de las
  diferencias entre las pantallas divididas con colores y palabras modificadas
  (`Ctrl+Alt+D`), un panel de comparación en la parte inferior
  (`Ctrl+Alt+Shift+D`) y exportación de todas las pestañas a ZIP.
- **Detección de codificación** (Archivo → Codificación): reconoce
  automáticamente UTF-8/UTF-16, Windows-125x, KOI8-R, CP866, ISO-8859-5 y CJK;
  permite reabrir el archivo con otra codificación y guardarlo con la elegida.
- **Cifrado de pestañas con contraseña** (Herramientas → Cifrado): en
  `notes.json` solo se guarda el texto cifrado; tras reiniciar la pestaña sigue
  bloqueada hasta introducir la contraseña. Usa AES (`cryptography`) y PBKDF2.
- **Instantáneas de sesión** (Archivo → Instantáneas): guarda y restaura el
  conjunto de pestañas; se conservan las últimas 20. Antes de restaurar se
  guarda automáticamente la sesión actual.
- **Archivos recientes**, **historial de búsqueda** y **plantillas regex**.
- **Paleta de comandos** (`Ctrl+Shift+P`), fuente del editor, color de acento y
  modo compacto en **Ajustes**; botón `+` en la barra de pestañas.
- Nuevos atajos: `Ctrl+Tab` / `Ctrl+Shift+Tab`, `Ctrl+1…9`, `Ctrl+G`,
  `Ctrl+D`, `Ctrl+/`.
