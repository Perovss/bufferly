# Bufferly

<p align="center"><img src="assets/icon.png" width="112" alt="Bufferly 图标"></p>

[English](README.md) · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · **简体中文**

一款跨平台的标签式记事本，用于存放 DevOps 临时文本。可运行于
**Linux、Windows 和 macOS**（Python 3 + PySide6/Qt）。文本会自动保存，窗口可以
始终置顶于其他窗口之上。

详细指南（英文和俄文）：[安装](docs/install.md)、[使用](docs/usage.md)、
[工具](docs/tools.md)、[数据](docs/data.md) 和 [开发](docs/development.md)。

## 功能特性

- 多个标签页，每个都有自己的**名称**、**颜色**和高亮语言。
- 每个标签页右边缘都有一个关闭按钮；双击它可重命名。
- 标签页名称唯一：重名会自动编号 —— `Buffer`、
  `Buffer (2)`、`Buffer (3)`。名称最多 20 个字符，包括后缀。
- 用鼠标拖动标签页，屏幕分屏时还可拖到另一个窗格。
- 标签页颜色就是标签页背景色；在名称上右键即可更改。
- **根据内容自动识别语言**（YAML、JSON、Shell、Python、
  XML、SQL、TOML、INI、Markdown）—— 在输入时实时生效，也可通过 **检测语言**
  按钮触发。列表还包括 Dockerfile、Terraform/HCL、
  PowerShell、Nginx、Makefile、JavaScript、TypeScript、Go 和 C#。手动
  选择后会为该标签页禁用自动识别。
- 通过 **Pygments** 实现语法高亮（在每个操作系统上代码完全一致）。
- **缩进检查**：无效缩进以及制表符与空格混用会以红色波浪线和提示显示；
  Python、YAML 和 Makefile 还有各自的检查。可在 **视图 → 高亮缩进错误** 中开关。
- **扩展 DevOps 工具**：Dockerfile 检查、Compose 和 CI 摘要、GitHub Actions
  与 GitLab CI 模板、日志和访问日志分析、curl → 代码、端口与 DNS 摘要、
  `.env` 检查、Kubernetes 清单审计、密钥扫描与隐藏、配置键比较，以及带命令预览的
  iptables 规则生成器。
- 编辑器中显示行号和当前行高亮。
- **Markdown 预览**，位于分屏窗口中：**查看** 按钮或 `Ctrl+M`；
  预览会在输入时更新，并跟随当前主题。
- **快捷 Markdown 格式化**：粗体、斜体、标题、列表、引用、链接、
  代码和水平分隔线。
- 输入后 0.7 秒自动保存，窗口关闭时也会保存。
- **窗口置顶**选项 —— 窗口就像一张便利贴。
- **设置**中的**背景不透明度**预设（30–100%）：背景变为半透明，
  而文字保持不透明、清晰。该设置会被记住。
- 可直接从剪贴板粘贴文本和图片到笔记中（`Ctrl+V`；
  `Ctrl+Shift+V` 强制粘贴图片）。
- 将当前整个标签页复制到剪贴板。
- **在所有缓冲区中搜索和替换**（`Ctrl+F` / `Ctrl+H`）：
  匹配列表支持跳转和高亮、替换单个或全部、正则
  表达式、区分大小写、全词匹配，以及仅搜索当前标签页。
- **打开和保存普通文件**（`Ctrl+O`、`Ctrl+Shift+S`），还可将文件拖入
  窗口：文本会按扩展名带语法高亮在新标签页中打开，
  图片则作为截图添加。
- 保存时，扩展名会根据缓冲区语言自动选择；在对话框中可以改成任意其他扩展名。
- **重新打开已关闭的标签页**（`Ctrl+Shift+T`），并可用鼠标中键关闭标签页。
- 光标位置、滚动位置、选中的截图、窗格大小和
  最大化状态会在各次运行之间恢复。
- 行/词/字符计数器和保存状态。
- 应用主题（跟随系统 / 浅色 / 深色），退出时记住。
- 字体大小（9–32 pt），包括 `Ctrl+wheel` 和 `Ctrl++` / `Ctrl+-`；
  用 `Ctrl+0` 重置。该设置会在退出时记住。
- 即便窗口未获得焦点，标签页文本和名称也保持明亮。
- 同一时间只能运行一个实例，因此两个窗口绝不会覆盖
  彼此的 `notes.json`。
- 损坏的 `notes.json` 会另存为 `notes.corrupt-YYYYMMDD-HHMMSS.json`
  并给出警告，而不是在下次崩溃时被覆盖。
- **多语言界面**：英语（默认）、俄语、西班牙语、德语、
  法语和简体中文。首次启动时，应用会根据系统区域设置识别语言
  并请求你确认；语言可随时在 **设置 → 界面语言** 中
  更改。

## 快速开始

需要 Python 3.9+。

**Linux / macOS：**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python devops-notepad.py
```

**Windows（PowerShell）：**

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python devops-notepad.py
```

## 安装

### Linux / macOS

```bash
chmod +x install.sh
./install.sh             # 启动器 + 菜单项（Linux）或 .app（macOS）
./install.sh --autostart # 随会话一起启动
./install.sh --hotkey    # 同时绑定 Ctrl+Alt+N（Linux/GNOME）
```

标志可以组合使用：`./install.sh --autostart --hotkey`。
安装会进入你的主目录，无需 `sudo`。脚本
会创建专用的虚拟环境，因此系统 Python 保持原样不受影响。

### Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

带自启动：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Autostart
```

脚本会在 `%LOCALAPPDATA%\Bufferly` 中创建虚拟环境、一个开始
菜单快捷方式，并可选地创建自启动项。

## 预编译二进制文件

Bufferly 可用 PyInstaller 打包，因此目标机器上无需安装 Python。

### 下载

推送 `v*` 标签（例如 `v2.3.0`）时，GitHub Actions 会构建 Linux、Windows 和 macOS
二进制文件，也可通过 **Actions → Build binaries →
Run workflow** 手动构建。文件会出现在运行产物中，对于标签还会出现在 GitHub
Release 中。

- `...-onedir.tar.gz` / `.zip` —— 包含应用的文件夹，启动最快
  （推荐）；
- `...-onefile...` / `.exe` —— 单个文件，启动时解压到临时文件夹，
  启动稍慢；
- 在 macOS 上，两种归档都包含一个 `.app`。

所有标签页中的长行都会按窗口宽度换行；换行可在
**设置 → 自动换行** 中禁用，该设置在两次运行之间会被记住。

Linux 二进制文件面向 glibc 2.35+（Ubuntu 22.04 或更新版本）—— 这是
PySide6 本身的要求。CI 中的 macOS 构建面向 Apple Silicon（`arm64`）；若要在 Intel 上构建，
可在 Intel Mac 上构建，或将 `macos-15-intel` 加入工作流矩阵。

### 自行构建

Linux/macOS：

```bash
./build.sh
```

Windows（PowerShell）：

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

脚本会创建 `.build-venv` 环境、安装 PyInstaller，并将
结果放入 `dist/`。Windows 二进制文件必须在 Windows 上构建，macOS
二进制文件必须在 macOS 上构建。构建完成的二进制文件可用
`Bufferly --check` 检查（退出码 `0` 表示一切就绪）。

### 签名与警告

- 如果二进制文件未签名，Windows SmartScreen 可能会发出警告。
- macOS Gatekeeper：对于未签名的 `.app`，右键点击 → **打开**，或运行
  `xattr -dr com.apple.quarantine Bufferly.app`。
- Linux：需要与 pip 版本相同的系统库
  （`libxcb-cursor0` 等）。

## 键盘快捷键

| 按键 | 操作 |
| --- | --- |
| `Ctrl+N` | 新建标签页 |
| `Ctrl+O` | 在新标签页中打开文件 |
| `Ctrl+Shift+S` | 将当前缓冲区保存到文件 |
| `Ctrl+S` | 立即保存 |
| `Ctrl+W` | 关闭标签页（若是最后一个标签页则改为清空） |
| `Ctrl+Shift+T` | 重新打开上次关闭的标签页 |
| `Ctrl+Shift+C` | 复制标签页文本 |
| `Ctrl+F` | 打开搜索和替换面板 |
| `Ctrl+H` | 打开面板并聚焦到替换字段 |
| `F3` / `Shift+F3` | 查找下一个 / 上一个 |
| `Ctrl+Alt+C` | 将当前截图复制到剪贴板 |
| `Ctrl+PageUp` / `Ctrl+PageDown` | 上一个 / 下一个标签页 |
| `Ctrl+M` | 切换 Markdown 预览 |
| `Ctrl+Shift+H` | 显示/隐藏带有独立缓冲区的第二个窗格 |
| `Ctrl+V` | 粘贴文本；仅当剪贴板中没有文本时才添加图片 |
| `Ctrl+Shift+V` | 将剪贴板中的图片作为截图粘贴 |
| `Ctrl+B` | 粗体 |
| `Ctrl+I` | 斜体 |
| `Ctrl+K` | 链接 |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | 增大 / 减小 / 重置字体 |
| `Ctrl+wheel` | 平滑调整字体大小 |
| `F1` | 键盘快捷键帮助 |
| `F2` | 重命名标签页（聚焦名称字段） |
| `Esc` | 关闭搜索面板 |
| `Ctrl+Q` | 退出 |

双击标签页名称也会聚焦重命名字段。鼠标
中键可关闭标签页。右键点击标签页会打开菜单：重命名、颜色、移到
另一个窗格、关闭。

主题、字体大小和背景不透明度在**设置**中配置，并在退出时
记住。

## 搜索和替换

面板可通过 `Ctrl+F`（查找字段）或 `Ctrl+H`（聚焦替换字段）打开，
也可从 **编辑** 菜单打开。如果在打开之前编辑器中有选中的文本，
它会被插入到搜索字段中。`Enter` 和 **查找** 按钮会跳到
下一个匹配项；双击列表中的某一行会打开对应的标签页并
选中该匹配项。`Esc` 关闭面板。

标志：**区分大小写**、**全词匹配**、**正则表达式**（Python 正则
表达式）和**在所有标签页中**（默认开启）。当最后一个标志关闭时，
只搜索当前缓冲区。所有匹配项都会在编辑器中高亮，
当前匹配项更亮。**替换** 更改当前匹配项并跳到
下一个；**全部替换** 更改所有匹配项，包括另一个窗格中的。在输入时和编辑后，列表和计数器会自动更新。
结果窗格可通过分隔条调整大小。

## 截图和分屏

- **截图**不存储在 `notes.json` 中，而是作为单独文件存放在
  `notes.json` 旁的 `screenshots/` 文件夹中；笔记中保留一个相对链接。
  可通过 **文件 → 截图 → 添加截图…**（或将
  图片拖入窗口）、**从剪贴板粘贴**（`Ctrl+V`；如果剪贴板
  中包含文本，则粘贴文本，而 `Ctrl+Shift+V` 始终粘贴
  图片）或 **截取窗口截图** 添加截图。**移除截图** 会删除链接，
  并且仅当没有其他标签页引用该文件时才删除文件。
  **批量清除截图…** 会打开当前标签页截图的列表：
  勾选所需的分组（或 **全选**），然后点击 **清除**。
  **清除全部截图…** 会在确认后移除标签页中的所有截图。
  截图文件只有在不再被任何地方引用时才会被删除。
  相同的操作也可在 **文件 → 截图** 中和
  图片右键菜单中使用。
- **将截图复制到其他应用** —— `Ctrl+Alt+C`、**文件 → 截图** 中的
  **复制截图到剪贴板** 项、右键点击图片，或在图片本身获得焦点时
  按 `Ctrl+C`。剪贴板中会放入真正的 PNG 图片（外加一个文件链接），
  因此可以粘贴到即时通讯工具、文档或
  图形编辑器中。
- 在一条笔记的多张截图之间切换 —— 截图窗格中的 **◀ / ▶** 箭头、
  **下一张截图/上一张截图** 菜单，或右键点击
  图片。箭头旁有一个 `截图 2/5` 计数器；只有一张
  截图时，箭头会隐藏。
- **分屏**（**视图** 菜单）：
  - **编辑器 + Markdown 预览** —— `Ctrl+M`；
  - **文本 + 截图** —— **文本 + 截图**，在笔记旁显示当前截图；
  - **并排的两个不同缓冲区** —— **两个缓冲区并排**
    （`Ctrl+Shift+H`），两个独立的标签页面板。将标签页拖到标签栏或
    第二个窗格的文本上；**移到另一面板** 可从
    菜单和标签页右键菜单执行相同操作。当第二个窗格关闭时，它的
    标签页会自动移到左侧窗格并保持可编辑 —— 缓冲区绝不会
    消失。当它重新开启时，它们会回到右侧窗格中的原位置；
    布局会被记住，包括在各次运行之间。

截图状态、选中的帧、窗格、不透明度和分屏模式都会保存在
`notes.json` 中。不再有引用的文件（例如在删除标签页之后）会被自动删除，但仅在 7 天后 —— 新图片
会保留，以防操作被撤销。

## Markdown

预览可通过顶部栏中的 **查看** 按钮或 `Ctrl+M` 打开。编辑器
和预览共享窗口，分隔条可拖动。预览会在输入后 0.3 秒
更新，并使用当前主题颜色。刷新时保持滚动
位置。

带字母 **B** 的菜单用于插入标记：粗体、斜体、删除线、
标题、项目符号和编号列表、引用、链接、行内代码和块代码，以及
水平分隔线。如果选中了文本，标记会包裹选中内容；否则
会插入标记，并将光标放在输入文本的位置。

预览中的外部链接会在系统浏览器中打开。支持表格、代码
块、引用和 `- [ ]` / `- [x]` 清单（显示为 ☐ 和
☑）。

预览是可选的：没有 `markdown` 库时，它会在纯文本块中显示源
文本，其他一切照常工作。语法高亮也是可选的 —— 没有
`Pygments` 时，编辑器会作为纯文本编辑器工作。

## 数据存储位置

所有标签页都存放在一个 JSON 文件 `notes.json` 中：

| 操作系统 | 路径 |
| --- | --- |
| Linux | `~/.config/bufferly/notes.json` |
| macOS | `~/Library/Application Support/bufferly/notes.json` |
| Windows | `%APPDATA%\bufferly\notes.json` |

首次启动时，旧的 `andrometaculasters` 配置文件夹会自动
迁移到 `bufferly`，因此现有笔记和设置会保留。
如果旧实例仍在运行，应用会继续使用旧文件夹，直到
它退出。

在 Linux/macOS 上，文件会以 `600` 权限创建，因为缓冲区可能
包含机密信息。写入是原子的（临时文件 + `os.replace`）；如果 JSON
损坏，它会被重命名为 `notes.corrupt-YYYYMMDD-HHMMSS.json`（保留最近 5 个
副本），应用会显示警告并重新开始。同一时间只能运行一个实例，
这可保护文件不被两个窗口覆盖。
格式与旧的 GTK 版本兼容，因此旧标签页和
设置可正确加载。

## 界面语言

界面已翻译为英语、俄语、西班牙语、德语、法语和
简体中文。英语是默认语言。首次启动时，Bufferly 会根据
系统区域设置识别语言并询问是否保留；答案会
以 `language` 键保存到 `notes.json` 中。你可以随时在
**设置 → 界面语言** 中更改语言；应用会提议重启，以便新
语言在所有位置生效。

翻译目录存放在 `i18n.py` 中。英语源字符串是键，因此
缺失的翻译会回退到英文原文。

## 支持本项目

Bufferly 是免费且开源的。如果它为你节省了时间，你可以支持它的
开发。GitHub Sponsors、Stripe 和 PayPal 对俄罗斯的维护者不可用，
因此可用选项列在 [DONATE.md](DONATE.md) 中 ——
Boosty、DonationAlerts、CloudTips、YooMoney、T-Bank 和加密货币。

**帮助 → 支持项目** 菜单项会打开捐赠页面，
**帮助 → 项目网站** 会打开仓库。

## 测试和 CI

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
```

测试在 `offscreen` 模式下运行 Qt，绝不接触真实的配置文件夹：
状态、搜索、语言、截图、导入和标签页恢复都会在
临时目录中检查。GitHub Actions 会在每次推送和
拉取请求时运行测试和 linter（`.github/workflows/tests.yml`），二进制构建还会额外
验证 `APP_VERSION` 与 `v*` 标签匹配。

## 依赖

```bash
pip install -r requirements.txt
```

- **PySide6** —— 跨平台 UI（Qt 6）；
- **Pygments** —— 语法高亮；
- **markdown** —— Markdown 预览；
- **PyYAML** —— YAML 格式化和校验、YAML ↔ JSON 转换；
- **cryptography** —— 标签页密码加密（运行时可选：没有它应用仍可使用，
  但加密功能会关闭）。

构建二进制文件还需 **PyInstaller**；`build.sh` 和 `build.ps1`
会自动安装它。

在 Ubuntu/Debian 上，Qt 可能需要：

```bash
sudo apt install python3-venv libxcb-cursor0 libxkbcommon-x11-0 libegl1
```

如果 Linux 显示 `Could not load the Qt platform plugin "xcb"`，请安装上述
软件包。在 Wayland 上，如果窗口行为异常，可尝试：

```bash
QT_QPA_PLATFORM=xcb python devops-notepad.py
```

## 项目文件

- `devops-notepad.py` —— 应用程序；
- `i18n.py` —— 界面翻译和区域设置识别；
- [`docs/tools.md`](docs/tools.md) —— **工具**菜单所有命令的详细参考（英文）；
- `requirements.txt` —— Python 依赖；
- `requirements-dev.txt` —— 用于测试的 pytest 和 ruff；
- `tests/` —— 核心逻辑的自动化测试；
- `install.sh` —— 在 Linux/macOS 上安装；
- `install.ps1` —— 在 Windows 上安装；
- `build.sh`、`build.ps1` —— 二进制构建；
- `assets/` —— 图标及其生成器；
- `.github/workflows/build.yml` —— GitHub Actions 中的二进制构建；
- `.github/workflows/tests.yml` —— 测试和 linter；
- `devops-notepad.desktop` —— Linux 桌面入口。

## 2.3 新增功能

- **“工具”菜单**分为**文本**、**转换**、**数据**、**网络**、**生成**、**哈希**和 **Linux** 子菜单：
  行排序、去重、编号、打乱，大小写和命名风格转换；Base64/Base64 URL/URL/hex/HTML、
  YAML ↔ JSON、CSV → JSON/Markdown、JSON Lines ↔ JSON、TOML → JSON、`.env` ↔ JSON、
  查询字符串 ↔ JSON、XML/JSON 格式化与压缩、校验 JSON/YAML 和 Kubernetes 名称、
  列出 Kubernetes 资源和镜像、提取电子邮箱；IP/CIDR 计算器、提取 IP/URL/主机名、
  解析 URL、拆分与汇总网络、MAC 地址格式、HTTP 状态码、端口查询；UUID v4/v7、
  随机密码、hex/Base64 令牌、随机端口、MD5/SHA-1/SHA-256/SHA-512 哈希、HMAC、
  SSH 密钥指纹和证书信息；chmod 计算器和 cron 表达式；解码 JWT、Unix 时间戳与日期互转、
  两个标签页对比（unified diff）、带颜色和变更词高亮的分屏差异对比（`Ctrl+Alt+D`）、
  底部的并排对比面板（`Ctrl+Alt+Shift+D`），以及将所有标签页导出为 ZIP。
- **文本编码检测**（文件 → 编码）：自动识别 UTF-8/UTF-16、Windows-125x、
  KOI8-R、CP866、ISO-8859-5 和常见 CJK 编码；可用其他编码重新打开文件，
  并以所选编码保存。
- **标签页密码加密**（工具 → 加密）：`notes.json` 中只保存密文；重启后标签页
  保持锁定，输入密码后才能查看。使用 AES（`cryptography`）和 PBKDF2。
- **会话快照**（文件 → 会话快照）：保存并恢复整个标签页集合，保留最近 20 份；
  恢复前会自动保存当前会话。
- **最近文件**、**搜索历史**和**正则模板**。
- **命令面板**（`Ctrl+Shift+P`）、编辑器字体、强调色和紧凑模式（在“设置”中）；
  标签栏新增 `+` 按钮。
- 新快捷键：`Ctrl+Tab` / `Ctrl+Shift+Tab`、`Ctrl+1…9`、`Ctrl+G`、
  `Ctrl+D`、`Ctrl+/`。
