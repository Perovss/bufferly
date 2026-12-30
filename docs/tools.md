# Bufferly tools reference

**English** · [Русский](tools.ru.md)

This is the detailed reference for every command in the **Tools** menu of
Bufferly 2.3. For installation see [install.md](install.md); for shortcuts,
screenshots, Markdown and other everyday use see [usage.md](usage.md); for
where data is stored see [data.md](data.md).

- [How input and output work](#how-input-and-output-work)
- [Inline problem highlighting](#inline-problem-highlighting)
- [Favorites](#favorites)
- [Repeat, reports and macros](#repeat-reports-and-macros)
- [Regex assistant](#regex-assistant)
- [Dependencies](#dependencies)
- [Text](#text)
- [Convert](#convert)
- [Data](#data)
- [CI / CD](#ci--cd)
- [Config & secrets](#config--secrets)
- [Network](#network)
- [iptables rule builder](#iptables-rule-builder)
- [Logs](#logs)
- [Generate](#generate)
- [Hashes](#hashes)
- [Linux](#linux)
- [JWT, timestamps and comparison](#jwt-timestamps-and-comparison)
- [Encryption](#encryption)
- [Export all tabs](#export-all-tabs)
- [Safety and limitations](#safety-and-limitations)

## How input and output work

Most tools work on the **selection** in the active editor. When nothing is
selected, they use the **whole current tab**. The result is then handled in one
of these ways:

| Behaviour | What happens |
| --- | --- |
| **In place** | Text transforms and formatters replace the selection, or the whole tab when there is no selection. `Ctrl+Z` undoes the change. |
| **New tab** | Conversions and reports open a normal Bufferly tab with the result. The tab is autosaved like any other buffer. |
| **Clipboard** | Hash, token, password, UUID and port commands put the value on the system clipboard and report it in the status bar. |
| **Prompt + report** | Commands such as **IP / CIDR calculator…** ask for one value, then open the report in a new tab. A selection pre-fills the prompt. |
| **Status bar / dialog** | Validation commands report success in the status bar and problems in a warning dialog. |
| **Insert** | Commands such as **Insert UUID v4** and **iptables rule… → Insert** write at the cursor in the current tab. |

The current tab means the active buffer in the focused pane. Result tab names
are unique and limited to 20 characters; duplicates get a ` (2)`, ` (3)` suffix.
Long result names may be shortened to fit that limit.

Text tools are **case-sensitive** unless the command says otherwise. Line
commands keep the original trailing newline where it makes sense. Empty input
usually produces an empty result or a warning, depending on the tool.

## Inline problem highlighting

Check-style reports do not only open a result tab — they also mark the
problems directly in the source buffer, without changing its text:

- the whole problem line gets a coloured background and a wavy underline:
  red for errors, amber for warnings and blue for notes;
- hovering the marked line shows a tooltip with the explanation (several
  problems on one line are combined into a single tooltip);
- the full report still opens in a new tab as before, and the status bar
  shows how many issues were highlighted;
- the marks disappear on the next edit, and a clean validation or a new
  check with no findings clears them too.

This applies to **Dockerfile lint**, **.env check**, **Scan for secrets**,
**Kubernetes manifest audit**, **Compose summary** warnings, and to
**Validate JSON** / **Validate YAML** errors — the exact line reported by
the parser is marked. Log summaries mark their first/last error lines, and
parser errors in other text transformations are marked the same way. When a tool runs on a selection, the highlighted
lines are offset to their position in the full buffer. Secret lines are
marked without printing the secret itself; the tooltip only repeats the
masked report entry.

Press **F8** (**Next highlighted issue**) or **Shift+F8** (**Previous highlighted
issue**) to jump between all marked problems in the active tab. The status bar
shows the line number of the current issue, or reports that there are none.

## Favorites

**Tools → Favorites** holds a custom shortlist of tools. Choose **Pin tools…**
to tick the commands you use most often; the selection is saved in the
application state and shown at the top of the Tools menu. All commands are
also searchable from the command palette (**Ctrl+Shift+P**).

Favorites reference tools by stable menu IDs (`tools/<index>`), so a pinned
command keeps pointing to the same action even if the app is restarted. Adding
or rearranging menu items can shift these IDs, in which case it is worth
reviewing the pinned list once.

## Repeat, reports and macros

- **Tools → Repeat last tool** (`Ctrl+Shift+R`) runs the last tool command
  again with the same arguments remembered from its dialog. This is convenient
  after switching tabs or applying a different tool in between. If no tool has
  been run yet, the status bar says so.
- **Tools → Last report** holds **Copy last report** and **Insert last report
  into active tab**, so the text of the most recent tool report can be reused
  without opening an old result tab. Both commands are disabled until a report
  has been produced.
- **Tools → Macros → Record macro…** starts recording tool commands under a
  name (up to 40 characters). Every tool action triggered while recording is
  appended to the macro; **Tools → Macros → Stop recording** saves it (or
  cancels if no tools were run). Choosing a macro from **Tools → Macros**
  replays its steps in order. **Manage macros…** deletes a saved macro.
  Macros and the last tool are stored in `notes.json` alongside your tabs.
- Dialogs with parameters remember the last values you entered, so repeating
  a tool or running a macro keeps the same separator, type name, environment
  variables and similar options.

## Regex assistant

**Tools → Regex assistant…** (`Ctrl+Shift+G`) opens an interactive tester for
Python regular expressions. It is prefilled with the current search pattern
when the **Regex** flag is on in the search panel, and its test text starts
with the active tab's contents (or the last report if there is no editor).

- **Pattern** and flags `i` (ignore case), `m` (multiline), `s` (dot matches
  newline) and `x` (verbose) update the results live; invalid patterns show
  the Python parser error.
- Matches are highlighted directly in the test text, listed with their spans
  (up to 500 matches), and selecting a match shows its numbered and named
  capturing groups in the **Groups** table.
- **Explanation** breaks the pattern into tokens with plain-language meanings
  (escapes, character classes, groups, lookarounds, quantifiers and
  backreferences).
- **Templates** provides ready-made patterns for e-mail, IPv4, URL, UUID,
  ISO date, ISO timestamp, number, Semver, JWT, hex colour, log level, MAC
  address and quoted strings; clicking a template replaces the pattern.
- **Replace with** shows a live replacement preview using Python `re.sub`
  syntax (`\1`, `\g<name>`, …).
- **Load active tab** refreshes the test text from the current editor.
  **Use in search** enables the Regex flag in the search panel, copies the
  pattern there and closes the dialog; **Copy pattern** copies it to the
  clipboard.

## Dependencies

The application runs offline; no tool sends text to a network service.

- **PyYAML** is required by the YAML formatters and converters, **Compose
  summary**, **CI pipeline summary**, **Kubernetes resources**, **Kubernetes
  images** and **Kubernetes manifest audit**. Without it those commands show
  an information dialog.
- **cryptography** is required by **Certificate info** and tab encryption.
- **TOML → JSON** uses the standard-library `tomllib` and therefore needs
  Python 3.11 or newer. On older Python versions the command shows an
  information dialog.
- **Pygments** is optional and only affects syntax highlighting. Every tool
  still works without it.

The dependencies are included by the normal installer and in the prebuilt
binaries.

## Text

All **Text** commands work **in place**. With a selection only the selection is
changed; otherwise the whole tab is replaced. They are ordinary edits, so undo
works.

#### Sort lines A→Z / Sort lines Z→A

Sorts the lines alphabetically. The comparison is case-sensitive and uses the
Unicode order of the characters, so uppercase letters sort before lowercase
ones. Python's stable sort keeps the original order of equal lines.

#### Remove duplicate lines

Removes repeated lines and keeps the **first** occurrence of each line. Lines
must match exactly, including leading and trailing spaces. The original line
order is preserved.

#### Remove empty lines

Removes lines that are empty or contain only spaces and tabs.

#### Trim trailing spaces

Removes spaces and tabs at the end of every line. Leading indentation and a
trailing newline are preserved.

#### Tabs to spaces

Replaces every tab character with four spaces.

#### Reverse lines

Reverses the order of the lines without changing their contents.

#### Sort and dedupe A→Z / Sort and dedupe Z→A

Sorts the lines and removes duplicates in one step. Each distinct line appears
once. The sort is case-sensitive.

#### Number lines

Prefixes every line with a right-aligned number and two spaces, starting at 1.
The width is calculated from the total number of lines, so `9` and `10` line up.

```text
 1  first line
 2  second line
```

#### Shuffle lines

Randomizes the line order with the operating system's secure random source.
Use undo if you do not like the result.

#### Collapse blank lines

Replaces a run of blank or whitespace-only lines with a single empty line and
removes trailing blank lines. Useful for cleaning up logs and pasted output.

#### Strip ANSI colours

Removes ANSI escape sequences (colours, cursor movement and similar terminal
control codes) from logs and command output.

#### Join lines…

Prompts for a separator (default `,`) and joins all non-empty lines into one
line — the selected lines are replaced, or the whole tab when nothing is
selected. Whitespace around each line is trimmed and blank lines are skipped.
Any separator can be typed in the dialog (`;`, `|`, `:`, a space, …); an empty
separator joins the lines without any character between them.

```text
cart/ms-changeorder/changeorder-api
cart/ms-order-client/order-client-api
red-team/comm-notification-service
```

becomes, with the default separator:

```text
cart/ms-changeorder/changeorder-api,cart/ms-order-client/order-client-api,red-team/comm-notification-service
```

#### Split lines…

Prompts for a separator (default `,`) and puts every item on its own line.
Whitespace around each item is trimmed and empty items are dropped.

#### Quote lines

Turns every line into a JSON string and separates the strings with a comma and
a newline. This is convenient for building JSON arrays, SQL `IN` lists or
multi-line string literals.

```text
"first",
"second",
"third"
```

#### Sort lines by field…

Prompts for a single-character delimiter (default `,`), a 0-based field index
(negative indices count from the end) and whether to sort descending. Lines are
sorted by the chosen field, case-insensitively, in place.

#### Wrap lines…

Prompts for a column width (20–500, default 80) and hard-wraps long lines in
the buffer or selection, preserving leading indentation. Existing short lines
and blank lines are left untouched.

#### UPPERCASE / lowercase / Title Case / Sentence case

- **UPPERCASE** converts every character with `str.upper()`.
- **lowercase** converts every character with `str.lower()`.
- **Title Case** capitalizes the first letter of each word.
- **Sentence case** trims the text, capitalizes the first character and
  lowercases the rest.

#### camelCase / snake_case / kebab-case

These commands split identifiers into words and rebuild them in the requested
style. Camel-case boundaries, underscores, hyphens and other punctuation are
recognized, so `XMLParser`, `xml_parser` and `xml-parser` all become
`xmlParser`, `xml_parser` and `xml-parser` respectively.

## Convert

Conversions replace the selection when there is one. With no selection they
open the result in a **new tab**, except **Format XML**, which reformats the
whole tab in place.

#### Base64: encode / Base64: decode

Encodes UTF-8 text as standard Base64, or decodes standard Base64 back to text.
Decoding ignores characters outside the Base64 alphabet but still requires
valid padding; invalid input produces an error. Undecodable bytes are replaced
with the Unicode replacement character.

#### URL: encode / URL: decode

Encodes text for use in a URL query component. Spaces become `%20` (not `+`)
and all reserved characters are escaped. Decoding uses percent-decoding.

#### Hex: encode / Hex: decode

Encodes UTF-8 text as lowercase hexadecimal. Decoding accepts an optional `0x`
prefix and ignores spaces, colons, commas and dashes, so `0xDE:AD:BE:EF` and
`deadbeef` both work. The result is decoded as UTF-8 with replacement for
invalid bytes.

#### YAML → JSON

Parses YAML with PyYAML's safe loader and writes a JSON document with two-space
indentation. Comments and YAML-specific formatting are not preserved.

#### JSON → YAML

Parses JSON and writes a YAML document with two-space indentation, Unicode
characters kept as-is and the original object key order.

#### CSV → JSON

Reads CSV with a header row and writes a JSON array of objects. Column names
come from the first row; missing trailing fields become `null`. The delimiter
is the standard comma.

#### Format XML

Pretty-prints XML with two-space indentation, adds a standard XML declaration,
removes whitespace-only lines and ensures a trailing newline. This command
replaces the whole tab when there is no selection.

#### Escape JSON string / Unescape JSON string

**Escape JSON string** escapes quotes, backslashes, control characters and
similar characters so the text can be pasted **inside** an existing JSON string
(the surrounding quotes are not added). **Unescape JSON string** reverses that;
surrounding quotes are optional, but invalid escape sequences raise an error.

#### Base64 URL: encode / Base64 URL: decode

Uses URL-safe Base64 without `=` padding, which is the usual format for JWT
segments and URL parameters. Decoding restores missing padding automatically.

#### HTML: encode / HTML: decode

**HTML: encode** escapes `&`, `<`, `>`, `"` and `'`. **HTML: decode** converts
named and numeric HTML entities back to characters.

#### CSV → Markdown

Renders CSV as a Markdown table. The first row becomes the header, a separator
row is added, short rows are padded with empty cells and `|` inside cells is
escaped.

#### JSON Lines → JSON / JSON → JSON Lines

- **JSON Lines → JSON** reads one JSON value per line and writes a pretty JSON
  array.
- **JSON → JSON Lines** requires a JSON array and writes one compact JSON value
  per line.

#### TOML → JSON

Parses TOML with `tomllib` and writes JSON with two-space indentation. Requires
Python 3.11 or newer.

#### .env → JSON / JSON → .env

**`.env` → JSON** reads `KEY=VALUE` lines, ignores comments and blank lines,
accepts an optional `export ` prefix and removes matching single or double
quotes around values. All values become strings.

**JSON → .env** requires a JSON object. Nested objects and arrays are written as
compact JSON, `null` becomes an empty value and booleans become `true` /
`false`. Values containing spaces, `#`, quotes or `=` are quoted and escaped.

#### Query string → JSON / JSON → query string

**Query string → JSON** accepts either a query string (`a=1&b=2`) or a full URL.
Repeated keys become arrays, blank values are kept and URL encoding is decoded.

**JSON → query string** requires a JSON object. Array values produce repeated
keys, `null` becomes an empty value, booleans become `true` / `false` and
nested objects or arrays are encoded as compact JSON.

#### JSON → CSV

Prompts for a single-character delimiter (default `,`) and converts a JSON
array of objects (or one object) into CSV with a header row. Nested values are
serialised as compact JSON; `null` becomes an empty cell.

#### CSV → SQL…

Prompts for a table name (default `rows`, must be a valid SQL identifier) and a
delimiter, then emits `INSERT INTO <table> (...) VALUES` statements. Empty
cells become `NULL` and single quotes are escaped by doubling.

#### YAML → .env / .env → YAML

Converts between a flat YAML mapping and `KEY=VALUE` lines. Nested YAML values
are serialised as compact JSON strings.

## Data

#### Format JSON

Reformats the current tab or selection with two-space indentation, preserving
key order and non-ASCII characters. Unlike most conversions, this is an
**in-place** command even when there is no selection.

#### Validate JSON

Parses the selection or whole tab. A valid document shows `JSON is valid` in the
status bar; invalid JSON opens a warning dialog with the parser message. The
text is not changed.

#### Format YAML

Reformats YAML in place with two-space indentation, Unicode preserved and key
order kept. Requires PyYAML. Comments are not preserved.

#### Validate YAML

Parses the selection or whole tab with `yaml.safe_load`. Success is shown in the
status bar; a parser error is shown in a dialog. The text is not changed.
Requires PyYAML.

#### Validate Kubernetes name

Prompts for a name and checks it against the Kubernetes naming rules:

- a normal RFC 1123 label: lowercase letters, digits and `-`, at most 63
  characters, starting and ending with a letter or digit;
- if that fails, the DNS-subdomain form used by many resources: the same rules
  plus dots, at most 253 characters.

The valid name is shown in the status bar. The command does not inspect the
current tab.

#### Minify JSON

Removes insignificant whitespace from JSON in place. Key order and non-ASCII
characters are preserved.

#### Minify XML

Removes whitespace-only text nodes between XML elements in place and writes the
document without the XML declaration.

#### Kubernetes resources

Reads a multi-document YAML file and reports every object that has a `kind` as
`Kind/name`, adding `(namespace: …)` when `metadata.namespace` is present.
Objects without a `kind` are skipped. The report opens in a new tab; if no
resources are found, a warning is shown. Requires PyYAML.

#### Kubernetes images

Walks every YAML document and collects each `image:` value, removing duplicates
while preserving the order of appearance. The report opens in a new tab;
if no images are found, a warning is shown. Requires PyYAML.

#### Extract e-mail addresses

Finds unique e-mail addresses in the selection or whole tab, in order of
appearance, and opens the list in a new tab. If nothing is found, the status bar
reports it and no tab is opened.

#### Extract file paths / Extract container images

**Extract file paths** finds unique POSIX and Windows-style file paths in the
buffer (ignoring URL paths) and opens the list in a new tab.

**Extract container images** finds unique container image references,
including registry host, port, tag and `@sha256:` digest, and opens the list in
a new tab.

#### Validate Kubernetes names

Checks every `name:` and `namespace:` field in the buffer against RFC 1123
(lowercase letters, digits and `-`, at most 63 characters, starting and ending
with a letter or digit). Opens a per-line report and highlights invalid names
in the source buffer.

#### JSON path extract…

Prompts for a JSON path (default `$`) and extracts the matching values as
formatted JSON. The supported syntax is `$.key`, nested keys, array indices
such as `$.items[0]`, and wildcards `*` for all keys or array elements, which
can be combined (for example `$.items[*].name`). Results of a wildcard are
returned as a JSON array. If nothing matches, a warning is shown.

#### JSON flatten… / JSON unflatten…

**JSON flatten…** turns a nested JSON object or array into a single flat object
whose keys are dot-separated paths, such as `{"items.0.name": "a"}`; empty
objects and arrays are kept as values. **JSON unflatten…** rebuilds the nested
structure from such a flat object, creating arrays for numeric path segments
and objects for named ones. Both prompt for the separator (`.` by default) and
work **in place** on the selection or whole tab.

#### JSON → TypeScript…

Prompts for a type name (default `Root`) and generates a TypeScript `export
interface` from a JSON example. Object keys found anywhere in arrays of
objects are merged; keys missing from some objects become optional (`?`),
values seen as `null` add `| null`, and deeply nested objects are rendered
inline up to four levels.

#### JSON → Go struct…

Prompts for a type name (default `Root`) and generates a Go `type ... struct`
with `json:"..."` tags. Whole-number values become `int64` and fractional
values `float64`; optional keys get pointer types and `,omitempty`. Nested
objects become inline `struct { ... }` fields up to four levels.

#### JSON → JSON Schema…

Prompts for an optional schema title and infers a JSON Schema (draft 2020-12)
from a JSON example: `type` (including unions for mixed values), `properties`,
`required` for keys present in every object, and `items` for arrays.

#### JSON diff with clipboard

Compares the selection or whole tab (JSON) with the clipboard (JSON) after
flattening both documents key by key. The report lists added (`+`), removed
(`-`) and changed (`~`) paths with compact values. The clipboard must not be
empty; invalid JSON on either side produces an error.

#### Check /etc/hosts

Checks `/etc/hosts`-style lines and reports invalid IP addresses, lines with
no host names, duplicate names on one line, duplicate entries for the same
name and conflicting mappings where a host points to two different IPs. The
first occurrence of each host is used as the reference. Inline problem
highlighting marks reported lines in the source buffer, and `F8` /
`Shift+F8` jump between them.

## CI / CD

#### Dockerfile lint

Runs static checks on a Dockerfile, joins continuation lines and reports issues
with line numbers and a severity:

- `FROM` without a tag, or with `:latest`;
- `ADD` where `COPY` would be enough;
- `apt-get install` without `--no-install-recommends` or without removing
  `/var/lib/apt/lists` in the same `RUN`;
- `pip install` without `--no-cache-dir`;
- possible secrets in `ENV` or `ARG`;
- missing `FROM`;
- missing `USER`, or a final `USER root` / `USER 0`;
- missing `CMD` or `ENTRYPOINT`.

The report includes the number of errors and warnings and opens in a new tab.

#### Compose summary

Parses a Docker Compose file and lists each service with its image or build
context, published ports, environment variable count, volume count,
`depends_on` targets, healthcheck presence and restart policy. It warns about
unpinned image tags, services without an image or build section, privileged
mode and host networking. Requires PyYAML.

#### CI pipeline summary

Reads a GitHub Actions or GitLab CI YAML file:

- **GitHub Actions** (a `jobs` mapping) — each job's `runs-on`, step count and
  every action referenced with `uses:`;
- **GitLab CI** — stages, every visible job, its stage, image, script command
  count, rule count and `when` value. Reserved top-level keys and hidden jobs
  whose names start with `.` are not listed as jobs.

The report opens in a new tab. Requires PyYAML.

#### CI YAML lint

Checks a GitLab CI / GitHub Actions YAML file for YAML syntax errors, tabs in
indentation, trailing whitespace, mutable `:latest` image tags, hardcoded
secret values and job stages that are not declared in `stages:`. Opens a
line-based report and highlights the findings in the source buffer. Literal
placeholders such as `${VAR}` or `changeme` are not reported as secrets.

#### Generate GitHub Actions… / Generate GitLab CI…

Prompts for a stack (**Python**, **Node.js** or **Docker**) and opens a
ready-to-edit YAML pipeline in a new tab. The generated workflow is a starting
point, not a complete production pipeline; adjust versions, caches, secrets and
deployment steps to your project.

## Config & secrets

#### .env check

Checks a `.env` file line by line and reports errors, warnings and notes:

- unnecessary `export ` prefix;
- missing `=`;
- empty or invalid key names;
- spaces around the key;
- duplicate keys, with the line of the first occurrence;
- empty values;
- unterminated quotes;
- unexpected text after a closing quote;
- unquoted values containing spaces or `#`.

The report includes the line number, severity and a summary. The text is not
changed.

#### Kubernetes manifest audit

Audits multi-document Kubernetes YAML and reports potential production
problems:

- missing `apiVersion`, `metadata` or `metadata.name`;
- `hostNetwork`, `hostPID` or `hostIPC`;
- containers without an image, or with an unpinned image;
- containers without `resources.requests` or `resources.limits`;
- privileged containers or containers running as root (`runAsUser: 0`);
- missing liveness or readiness probes on Deployments, StatefulSets,
  DaemonSets and ReplicaSets;
- `hostPath` volumes.

The report opens in a new tab and starts with the number of resources and
issues. Requires PyYAML.

#### Scan for secrets

Finds common secrets without printing them in full. The report shows the line
number, the kind of secret and a short masked preview. Detection covers:

- AWS access keys (`AKIA…`, `ASIA…`);
- GitHub classic and fine-grained tokens;
- GitLab, Slack, Google API and Stripe live keys;
- JWTs;
- PEM private-key blocks;
- generic `password`, `passwd`, `secret`, `token`, `api_key`, `access_key` and
  `private_key` assignments.

Obvious placeholders such as `changeme`, `your_…`, `${VAR}`, `<…>` and values
shorter than six characters are ignored. The report recommends running
**Mask secrets** before sharing the text. No network request is made.

#### Mask secrets

Replaces detected secrets and complete private-key blocks with `***` in the
selection or whole tab. If nothing is detected, the status bar says so and the
text is unchanged. This is a normal in-place edit and can be undone.

#### .env → Kubernetes Secret… / Kubernetes Secret → .env

**.env → Kubernetes Secret…** prompts for a Secret name (RFC 1123 validated,
default `app-secret`) and builds a `kind: Secret` manifest with base64-encoded
`data` entries. **Kubernetes Secret → .env** decodes the `data` section of a
Secret back into `KEY=VALUE` lines.

#### Config keys: compare with clipboard

Compares the selection or whole tab with the text on the clipboard, key by key.
The current tab is the left side and the clipboard is the right side. The
report lists:

- keys only in the current tab;
- keys only in the clipboard;
- keys present in both with different values.

Up to 50 keys are shown per section. Values of keys that look like secrets
(`secret`, `token`, `password`, `api_key`, `private_key`, …) are masked as
`***`, and long values are shortened. The comparison understands `.env`, JSON,
YAML and INI files. The clipboard must not be empty.

#### SSH authorized_keys audit

Checks `authorized_keys` lines without printing key material. It reports
invalid lines and invalid base64 blobs, the key type and SHA-256 fingerprint
of each valid key (and its comment), duplicate keys, legacy/weak key types
(`ssh-dss`, `ssh-rsa`), and restrictions such as `command=`, `from=` and
`permit-*`. Inline problem highlighting marks reported lines.

#### High-entropy scan

Looks for token-like strings (`[A-Za-z0-9+/=_-]{20,}`) whose Shannon entropy
is at least 4.2 bits/character and that contain at least two character
classes. Known secrets, private-key blocks, placeholder values and strings
inside URLs or file paths are skipped. Only a masked preview of each candidate
is printed, so the token itself is not exposed in the report. Inline problem
highlighting marks reported lines.

## Network

Extraction commands read the selection or whole tab and open a unique,
order-preserving list in a new tab. If nothing is found, the status bar reports
it and no tab is opened.

#### IP / CIDR calculator…

Prompts for an IP address or CIDR network, pre-filled from the selection, and
reports:

- address, IP version, network address and prefix length;
- netmask, broadcast address and host range (IPv4);
- first and last address (IPv6);
- usable host count;
- whether the network is private and globally routable.

A bare IPv4 address is treated as `/32` and a bare IPv6 address as `/128`.
Invalid input opens a warning dialog.

#### Extract IP addresses

Finds unique IPv4 and IPv6 addresses, validates each one and lists them in the
order they appear in the text.

#### Extract URLs

Finds unique `http://` and `https://` URLs and removes trailing punctuation
such as `.`, `,`, `;`, `!`, `?`, `)`, `]`, `}` and quotes.

#### Parse URL…

Prompts for an absolute URL (scheme and host required) and reports the scheme,
host, port, path, query, fragment, user name and a masked password, plus a
decoded list of query parameters. Missing path, query or fragment values are
shown as `–`.

#### Port lookup…

Looks up a TCP port in the built-in common-ports table, or lists the known ports
for a service name. Examples: `443` → `443/tcp: https`, `http` → `80/tcp: http`,
`4318/tcp: otlp-http`, and similar. This is the application's own table, not
the system `/etc/services` file; unknown ports are reported as `unknown` and
unknown service names produce a warning.

#### iptables rule…

Opens the rule builder described in [iptables rule builder](#iptables-rule-builder).

#### Split network…

Prompts for a CIDR network and a new prefix length. The new prefix defaults to
one bit longer and must be between the current prefix and the address-family
maximum. The result is a new tab with one subnet per line. Networks larger than
4096 resulting subnets are rejected with a warning; choose a shorter prefix.

#### Summarize networks

Finds IP addresses and CIDR networks in the selection or whole tab, validates
them and collapses them into the shortest possible CIDR list. IPv4 and IPv6 are
summarized separately. The result opens in a new tab.

#### Extract MAC addresses

Finds MAC addresses written as `aa:bb:cc:dd:ee:ff`, `aa-bb-cc-dd-ee-ff` or
Cisco style `aabb.ccdd.eeff`, normalizes them to lowercase colon form and lists
each unique address once.

#### MAC address formats…

Prompts for a MAC address (12 hexadecimal digits with any separators) and shows
colon, dash, Cisco, plain and uppercase forms, plus whether the address is
multicast and locally administered.

#### Extract host names

Extracts host names from all `http://` and `https://` URLs in the selection or
whole tab, removes duplicates and lists them in order of appearance.

#### HTTP status code…

Prompts for a numeric status code and reports its standard name, category
(Informational, Success, Redirection, Client error, Server error) and
description, for example `404` → `Not Found`, `Client error`.

#### Listening ports summary

Parses output from `ss -tulpn` or `netstat` and groups listening sockets by port
and protocol. Each line shows the local addresses and the process name with its
PID when available. For TCP only sockets in the `LISTEN` state are counted;
UDP sockets are included without that check.

#### DNS answer summary

Parses `dig`, `nslookup` or `host` output and reports A, AAAA, CNAME, MX, TXT,
NS, SOA, SRV, PTR and CAA records. TTL values are shown when the input contains
them. The report starts with the queried name when it can be detected.

## iptables rule builder

**Tools → Network → iptables rule…** opens a dialog that builds a complete
`iptables` or `ip6tables` command. The preview at the bottom updates as you
type. Invalid values are shown in red and **Copy** / **Insert** stay disabled
until the rule is valid. The dialog only builds text: it **never executes or
applies a firewall rule**.

1. Choose **IPv4 (iptables)** or **IPv6 (ip6tables)**.
2. Pick a **table**: `filter` (default), `nat`, `mangle`, `raw` or `security`.
3. Pick a **chain**: `INPUT`, `OUTPUT`, `FORWARD`, `PREROUTING`,
   `POSTROUTING` or type a custom chain name.
4. Choose **Append** to add the rule at the end of the chain, or **Insert** and
   set the position (`1` puts it first).
5. Select or type a **protocol**. Known names include `all`, `tcp`, `udp`,
   `icmp`, `icmpv6`, `sctp`, `udplite`, `esp`, `ah` and `gre`; a numeric
   protocol from 0 to 255 is also accepted. `all` is omitted from the command.
6. Enter a **source** and/or **destination** address or CIDR. The address family
   must match the selected IPv4/IPv6 mode. Tick **Negate** next to a field to
   add `!` before its `-s` or `-d` option.
7. Optionally set **In interface** (`-i`) and **Out interface** (`-o`).
   Interface names may not contain spaces; wildcards such as `eth+` are passed
   through.
8. For TCP, UDP, SCTP or UDPLITE, set **Source port** (`--sport`) and/or
   **Destination port** (`--dport`). Each field accepts a single port, a range
   such as `8000:8100` or `8000-8100`, or a comma-separated list such as
   `22,80,443`. Empty items and reversed ranges are rejected; values are
   normalized to `low:high`.
9. Optionally tick conntrack **States**: `NEW`, `ESTABLISHED`, `RELATED`,
   `INVALID`, `UNTRACKED`. This adds `-m conntrack --ctstate …`.
10. Optionally add a **Comment**. It may be up to 256 characters and must be a
    single line; this adds `-m comment --comment …`.
11. Choose a **Target**: `ACCEPT`, `DROP`, `REJECT`, `LOG`, `RETURN`,
    `MASQUERADE`, `SNAT`, `DNAT`, `QUEUE`, `NFQUEUE`, `NOTRACK` or a custom
    target name. Target-specific fields appear as needed:
    - **REJECT** — `--reject-with` (`icmp-port-unreachable`,
      `icmp-host-prohibited`, `tcp-reset`, and the other standard reasons);
    - **LOG** — `--log-prefix` and `--log-level` (`emerg` … `debug`);
    - **SNAT** — required `--to-source`;
    - **DNAT** — required `--to-destination`;
    - **MASQUERADE** — optional `--to-ports`.
12. Tick **Run with sudo** to prefix the command with `sudo`.
13. Press **Copy** to put the command on the clipboard, or **Insert** to put it
    on a new line at the cursor in the current tab. If there is no editable
    tab, **Insert** falls back to the clipboard.

The command is rendered with shell quoting, so a comment or NAT value containing
spaces is wrapped in single quotes in the preview.

Examples:

```bash
# Allow SSH from a LAN
iptables -t filter -A INPUT -p tcp -s 10.0.0.0/8 --dport 22 \
  -m conntrack --ctstate NEW,ESTABLISHED -j ACCEPT

# Redirect HTTP to an internal host
iptables -t nat -I PREROUTING 1 -p tcp --dport 80 \
  -j DNAT --to-destination 192.168.1.10:8080

# Log invalid packets
iptables -t filter -A INPUT -m conntrack --ctstate INVALID \
  -m comment --comment "invalid" -j LOG --log-prefix "INVALID: "

# Allow established traffic back out, IPv6
sudo ip6tables -t filter -A OUTPUT -p tcp \
  -m conntrack --ctstate ESTABLISHED -j ACCEPT

# Drop a subnet except one host
iptables -t filter -A INPUT -p tcp -s 192.168.0.0/24 ! -s 192.168.0.10 \
  --dport 22 -j DROP
```

> **Port lists:** the preview passes a comma-separated list directly to
> `--sport` / `--dport`. Not every iptables build accepts lists there; if your
> version rejects the rule, use a range or add `-m multiport --dports` manually.
> Ranges written as `8000:8100` are always safe for TCP/UDP.

### Safety

- The builder never runs the command. Review the preview before using it.
- Test new rules in a lab, or schedule a rollback (for example
  `at now + 5 minutes` with `iptables-restore`) before applying them to a
  remote host.
- A wrong `DROP` or `REJECT` rule on `INPUT` can lock you out of SSH. Keep a
  second session open and know how to use the provider console.
- `iptables` rules are not persistent after a reboot unless you save them with
  `iptables-save`, `netfilter-persistent`, firewalld or your distribution's
  mechanism.
- Inspect the result with
  `sudo iptables -L -n -v --line-numbers` (or `ip6tables`).

## Logs

Log tools read the selection or whole tab. Summaries open in a new tab; **Filter
by level…** opens the matching lines in a new tab.

#### Log summary

Counts log levels and reports the total number of lines, counts for `ERROR`,
`WARN`, `INFO`, `DEBUG` and `TRACE`, the first and last line containing an
error, and the five most frequent normalized messages. `WARNING` counts as
`WARN`; `CRITICAL`, `FATAL`, `ALERT` and `EMERG` count as `ERROR`; `NOTICE`
counts as `INFO`. Timestamps, PIDs and numbers are normalized before messages
are grouped, so repeated messages with different IDs are counted together.

#### Filter by level…

Prompts for `ERROR`, `WARN`, `INFO`, `DEBUG` or `TRACE` and keeps only lines
with that level, preserving their order. The same level normalization as in
**Log summary** applies. If no line matches, the status bar says so.

#### Access log summary

Parses nginx/Apache combined access log lines and reports:

- total requests;
- status-code counts and `1xx`…`5xx` classes;
- the top five client IPs;
- the top five request paths;
- the number of 4xx/5xx errors;
- the total transferred bytes in human-readable form.

#### curl → code…

Converts a `curl` command into Python (`requests`), JavaScript (`fetch`) or Go
(`net/http`) code and opens it in a new syntax-highlighted tab. It understands
the common options `-X/--request`, `-H/--header`, `-d/--data*`, `--json`,
`-u/--user`, `-b/--cookie`, `-A/--user-agent`, `-e/--referer`, `--url`,
`-I/--head` and `-k/--insecure`. If no method is given, the method is `POST`
when there is data and `GET` otherwise. Multipart forms (`-F`/`--form`) and
uploads (`-T`/`--upload-file`) are not supported and produce a warning. The
generated Python code uses `verify=False` for `-k` and a 30-second timeout.

#### Mask logs

Masks IPv4 addresses (`<IP>`), e-mail addresses (`<EMAIL>`), bearer tokens
(`<BEARER>`), secrets and private-key blocks (`***`) in place in the selection
or whole tab. Useful before pasting a log into a ticket or chat.

#### Parse HTTP response

Splits a raw HTTP response (captured with `curl -i` or similar) into its
status line, headers and body. The report shows `Status: <code> <reason>
(<version>)`, headers as formatted JSON and the body text. The first line must
look like `HTTP/1.1 200 OK`.

#### Access log → CSV

Converts nginx/Apache Common or Combined access log lines into CSV with the
columns `ip,time,method,path,protocol,status,bytes,referer,user_agent`. Lines
that do not match are skipped; the dash for an unknown byte count becomes an
empty cell.

#### Parse User-Agent

Collects unique User-Agent strings from quoted log fields, `User-Agent:` HTTP
headers, or a single bare string, sorted by frequency. Each entry reports the
count, a best-effort `bot` flag, browser (`Edge`, `Opera`, `Chrome`,
`Firefox`, `Safari`) and OS (`Android`, `iOS`, `Windows`, `macOS`, `Linux`)
classifications, plus the original string as JSON.

## Generate

#### Insert UUID v4 / Copy UUID v4

Generates a random version 4 UUID. **Insert** writes it at the cursor;
**Copy** puts it on the clipboard. `Ctrl+Alt+U` is the shortcut for **Insert
UUID v4**.

#### Insert UUID v7 / Copy UUID v7

Generates a time-ordered version 7 UUID (48-bit Unix milliseconds plus random
bits). **Insert** writes it at the cursor; **Copy** puts it on the clipboard.

#### Random password…

Opens a dialog with two modes: **Characters** and **Passphrase**.

- **Characters**: length (4–256, default 20) and the character classes
  **Letters (a-z, A-Z)**, **Digits (0-9)** and **Special characters**
  (`!@#$%^&*()-_=+[]{}:,.?`). At least one class must remain enabled; every
  enabled class is guaranteed to appear at least once. You can also **avoid
  ambiguous characters** (`0/O`, `1/l/I`, …) and exclude arbitrary characters.
- **Passphrase**: word count (2–16, default 5), word separator (default `-`),
  capitalisation and an optional extra digit. Uses `/usr/share/dict/words`
  when available, otherwise a bundled wordlist.

The dialog shows a live **preview**, an estimated strength in bits
(**Weak / Fair / Strong / Very strong**), a **↻** button to generate another
candidate, a **Count** field (1–20, one value per line) and an **Insert into
active tab** checkbox. Dialog settings are remembered between runs.

On **OK** the value is always copied to the clipboard and, with the checkbox
enabled, inserted at the cursor in the active tab. **Cancel** inserts nothing.

#### Random hex token… / Random Base64 token…

Prompt for a number of bytes from 1 to 1024 (default 32) and choose whether to
insert the token into the active tab; it is always copied to the clipboard as
well. The hex token uses two hexadecimal characters per byte; the Base64 token
is URL-safe and has no `=` padding.

#### Random port

Generates a random port in the range 1024–65535, copies it to the clipboard and
inserts it into the active tab when **Insert into active tab** is enabled.

## Hashes

Hash commands read the selection or whole tab as UTF-8 and copy the result to
the clipboard; they do not change the text.

#### MD5: copy hash / SHA-1: copy hash / SHA-256: copy hash / SHA-512: copy hash

Copies the hexadecimal digest of the selected text or the whole tab. MD5 and
SHA-1 are provided for checksums and legacy comparisons, not for password
storage.

#### SSH key fingerprint

Finds the first line in the selection or whole tab that starts with `ssh-`,
`ecdsa-`, `sk-` or `AAAA`. If none is found, it prompts for an OpenSSH public
key. The report contains the key type, the MD5 fingerprint in colon-separated
form, the SHA-256 fingerprint in unpadded Base64 and the key comment when
present.

#### Certificate info

Requires the `cryptography` package. If the selection or tab contains
`-----BEGIN CERTIFICATE-----`, it parses that PEM certificate. Otherwise it
opens a file dialog for a `.pem`, `.crt` or `.cer` file. The report shows the
subject, issuer, serial number, `not before` / `not after` in UTC, signature
algorithm, SHA-256 fingerprint and the DNS/IP subject alternative names. The
first certificate in a chain is described.

#### Check PEM certificate expiry

Requires the `cryptography` package. Finds every `-----BEGIN CERTIFICATE-----`
block in the selection or whole tab and reports its line number, subject and
`not after` date with a severity: `[error] expired`, `[warning] not valid yet`
or `[warning] expires in N day(s)` when 30 days or fewer remain, and `[info]`
otherwise. Use it to check a certificate chain pasted into a buffer.

#### HMAC-SHA1… / HMAC-SHA256… / HMAC-SHA512…

Prompts for a secret key, computes the hexadecimal HMAC of the selection or
whole tab with that key and copies the result to the clipboard. The key is used
as UTF-8 text and is not stored.

## Linux

#### chmod calculator…

Prompts for an octal mode such as `755`, `0755` or `4755`, or a full
nine-character symbolic mode such as `rwxr-xr-x` (including `s`/`t` for
setuid, setgid and sticky bits). It reports the octal value, symbolic form,
owner/group/other permissions and any special bits. Short symbolic forms such
as `u+x` are not accepted; use the full nine-character form.

#### Cron expression…

Prompts for a standard five-field cron expression (`minute hour day month
weekday`) or a macro (`@yearly`, `@annually`, `@monthly`, `@weekly`, `@daily`,
`@midnight`, `@hourly`). The report lists the normalized expression and the
values matched by each field. Month and weekday names (`JAN`…`DEC`,
`SUN`…`SAT`), lists, ranges and steps are supported. Sunday may be written as
`0` or `7` and is reported as `0`. This tool validates and expands the
expression; it does not calculate the next run time.

#### Shell quote / Shell unquote

**Shell quote** quotes each line as a single shell-safe word using POSIX
quoting (`shlex.quote`); empty lines become `''`. **Shell unquote** splits a
shell command line into one argument per line (`shlex.split`), respecting
quotes and backslash escapes. Both work **in place**.

#### systemd unit lint

Checks a systemd unit file and reports line-based `[error]` / `[warning]` /
`[info]` findings: key/value lines outside a section, malformed lines,
duplicate keys in a section, unusual section names, invalid boolean values
for common hardening keys, invalid `Restart=` values, `User=root`, missing
`ExecStart=` in `[Service]` and trailing whitespace. Reported lines are
highlighted in the source buffer.

#### Substitute ${VAR}…

Prompts for `KEY=VALUE` lines (the values from the previous run are
pre-filled) and replaces `$VAR` and `${VAR}` in the selection or whole tab.
Missing variables are left untouched and listed in the status bar as
`Unresolved variables: …`. The entered values are remembered for the next
run.

#### Explain crontab

Explains every active line of a crontab file. Environment assignments are
reported as such; schedule lines are validated using the same rules as
**Cron expression…** and expanded field by field, followed by the command.
Malformed lines produce `[error]` entries. Reported lines are highlighted in
the source buffer.

## JWT, timestamps and comparison

#### Decode JWT

Decodes a JSON Web Token without verifying its signature. The first two
Base64url segments are shown as formatted JSON under **Header** and **Payload**;
the third segment is shown as **Signature** when present. A token with fewer
than two segments produces an error. Never treat a decoded token as trusted:
the signature is not checked, so anyone can create or modify one.

#### Timestamp converter…

Prompts for a Unix timestamp or a date, pre-filled from the selection. It
accepts seconds, milliseconds (absolute values above 10¹² are treated as
milliseconds), ISO 8601 with `Z` or an offset, and the formats
`YYYY-MM-DD HH:MM:SS`, `YYYY-MM-DD HH:MM`, `YYYY-MM-DD`,
`DD.MM.YYYY HH:MM:SS` and `DD.MM.YYYY`. Dates without a time zone are treated as
local time. The report opens in a new tab and shows UTC, local time, Unix
seconds, Unix milliseconds and ISO 8601.

#### Compare with tab

The submenu lists every other open tab as `title (language)`. Choosing one
compares that tab (old) with the current tab (new) and opens a unified diff in a
new tab, with both tab names in the header. The comparison uses the full tab
contents, not the selection. If the tabs are identical, the status bar says so
and no tab is opened.

#### Highlight differences

`Ctrl+Alt+D`. Requires the **two buffers side by side** split view. It compares
the active tab in the left pane with the active tab in the right pane:

- removed lines are red;
- added lines are green;
- modified lines are yellow;
- the changed words inside a modified line get a stronger orange mark.

The panes scroll together while the comparison is on, and the status bar shows
`Comparison: N modified, N added, N removed`. The comparison refreshes while
you type. Files longer than 20,000 lines are not compared; a message explains
that the file is too large. Turning the command on also opens the
**Side-by-side diff** panel. Turning it off removes all marks and closes the
panel.

#### Side-by-side diff

`Ctrl+Alt+Shift+D`. Requires the same split view. It opens or closes a panel at
the bottom of the window with aligned left and right columns, line numbers and
the same red/green/yellow colouring. The panel refreshes as you type, can be
resized with the divider and closed with ✕. Closing the panel keeps the line
highlighting; turning **Highlight differences** on automatically opens the
panel.

## Encryption

The **Tools → Encryption** submenu protects individual tabs with a password.
The password is never written to disk: `notes.json` stores only a random salt
and the encrypted token. Encryption uses Fernet (AES-CBC with authentication)
and a key derived with PBKDF2-HMAC-SHA256 and 200,000 iterations.

#### Encrypt tab…

Prompts for a password twice and encrypts the current tab. The tab stays
unlocked until you lock it; the data in `notes.json` is encrypted immediately.
The command refuses to encrypt an already encrypted tab or an empty tab. The
`cryptography` package is required.

#### Lock tab now

Saves the tab, clears the editor, makes it read-only and shows
`Encrypted tab — unlock to view`. The plaintext is no longer in the editor.
After restarting Bufferly, an encrypted tab starts locked and asks for the
password when opened.

#### Unlock tab

Prompts for the password and decrypts the tab in memory. A wrong password
leaves the tab locked and shows a warning.

#### Remove encryption…

Prompts for the password and removes encryption from the tab. The password must
be correct. Removing encryption changes the stored data back to plaintext in
`notes.json`.

## Export all tabs

**Tools → Export all tabs…** writes every tab into a ZIP archive. File names are
derived from tab names, unsafe characters are replaced with `_`, and the
extension is chosen from the tab's highlighting language (for example `.yaml`,
`.json`, `.py`, `.md` or `.txt`). Duplicate names get ` (2)`, ` (3)` suffixes.
The archive is deflate-compressed and contains the tab text only, not
screenshots or encryption metadata. Locked encrypted tabs have no text loaded
in the editor and are therefore exported as empty files; unlock them first if
you need their contents.

## Safety and limitations

- All tools are local text processors. They do not contact cloud services or
  run shell commands, with the single exception that the iptables builder
  **generates** a command for you to review and run yourself.
- The iptables builder does not validate whether a rule makes sense for your
  host, only whether its fields are well formed. Test before applying.
- Validation tools parse the text; they do not enforce a schema beyond what
  their parser and the checks described above provide.
- Result tabs and inserted text are ordinary unsaved buffer contents. They are
  autosaved to `notes.json` like any other tab.
- Secret scanning is best-effort. It can miss unusual formats and can flag
  examples; always review the report before sharing text.
