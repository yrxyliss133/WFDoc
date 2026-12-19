# WFDoc（文方档）

本地优先的写作与文档管理 App。全部界面与逻辑放在一个单页前端 `assets/index.html` 里，外面套一层 WebView 壳；数据存在设备本地 IndexedDB，不联网、不登录、无后端。

- 版本：`0.9.0-v41-0`（versionCode 42）
- 包名：`com.wenfangdang.app`
- 平台：Android 6.0+（minSdk 23，targetSdk 34）
- 语言：18 种（含 RTL 阿拉伯语）
- 主题：薰衣草夜色（默认）/ 薰衣草晨光
- 安装包：见 [Releases](https://github.com/yrxyliss133/WFDoc/releases)

---

## 目录

- [这是什么](#这是什么)
- [功能概览](#功能概览)
- [多语言](#多语言)
- [主题](#主题)
- [构建](#构建)
- [目录结构](#目录结构)
- [原生补丁（native/）](#原生补丁native)
- [数据与隐私](#数据与隐私)
- [已知限制](#已知限制)
- [版本与升级](#版本与升级)

---

## 这是什么

文方档是一个「把稿子放在自己设备上」的写作工具：文档架 → 文档夹 → 文件夹 → 文档，四层收纳，正文支持纯文本、Markdown、JSON、大纲、小说正文、SVG、图片与音频。

技术上它是两段：

1. **前端**：`assets/index.html`（约 2.1 MB，HTML + CSS + JS 全在一个文件里）。编辑器内核用 CodeMirror 5 轻量版（约 400 KB，无插件、无语言包），内核加载失败会自动回退到原生 `textarea`，不会出现白屏编辑器。
2. **外壳**：一个 WebView Activity，把 `file:///android_asset/index.html` 载入，只开 `INTERNET` 权限供本地桥接使用，不发起任何外网请求。

仓库不含 APK，也不含签名密钥：`build_apk.py` 以「模板 APK + 你的 keystore」重组出签名包，安装包统一走 Releases 分发。

## 功能概览

**层级收纳**

| 层 | 说明 |
|---|---|
| 文档架 | 最外层，用来分隔不同项目 / 题材，可多个并存、可改名、可删除 |
| 文档夹 | 文档架下的一层，可导入为文档夹 |
| 文件夹 | 文档夹下的子目录，可继续嵌套 |
| 文档 | 叶子节点，承载正文或媒体 |

**文档格式**

| 类型 | 扩展名 | 说明 |
|---|---|---|
| 纯文本 | `.txt` | 无格式正文 |
| Markdown | `.md` | 带 Markdown 预览 |
| JSON | `.json` | 代码视图 + 结构视图（节点树 / 色块高亮） |
| 大纲 | `.outl` | 树状大纲节点，适合列章节结构 |
| 小说 | `.nvl` | 小说正文，与大纲配套：大纲列结构，NVL 写正文 |
| SVG | `.svg` | 可直接编辑源码并存回 |
| 图片 | `.png` `.jpg` `.jpeg` `.webp` `.avif` | 预览、双指缩放、拖动、裁剪另存 |
| 音频 | `.mp3` `.wav` `.ogg` `.flac` `.aac` | 播放、波形缩放、分段裁剪、节拍检测 |

**编辑与查看**

- 编辑器：行号、软换行、行内选区着色，配色跟随主题；自动保存。
- Markdown 预览：独立预览区，按渲染结果展示正文。
- 大纲编辑：节点增删、层级调整，序列化后即为 `.outl` 正文。
- 全文搜索：命中处直接在正文里着色并钉在可视位置，面板显示命中数量。
- 排序：自定义顺序 + 上移 / 下移；移动：跨文件夹搬迁，自带同名冲突与循环嵌套校验。
- 颜色 / 图标：文档架、文档夹、文件夹可挂色块与图标，便于视觉区分。

**导入导出**

- 导入文件：支持 txt / md / json / outl / nvl、mp3 / wav / ogg / flac / aac、png / jpg / jpeg / webp / avif / svg。
- 导入文件夹：保留目录结构，落成一个新的文档夹。
- 导入压缩包：解压 ZIP 后按目录结构导入。
- 导出：文档 / 文档夹可导出为 ZIP，保留目录层级。
- 不支持的格式会被统计出来，可选择跳过或去重后导入。

## 多语言

18 种语言，全部由 `assets/lang/*.lang` 驱动。

| 代码 | 显示名 | `@html` | 方向 |
|---|---|---|---|
| `zh_CN` | 简体中文（基准语言） | `zh-CN` | LTR |
| `zh_TW` | 繁體中文 | `zh-Hant` | LTR |
| `zh_classic` | 古白話 | `zh-Hant` | LTR |
| `lzh` | 文言 | `lzh` | LTR |
| `en_US` | English | `en` | LTR |
| `ja_JP` | 日本語 | `ja` | LTR |
| `ko_KR` | 한국어 | `ko` | LTR |
| `de_DE` | Deutsch | `de` | LTR |
| `fr_FR` | Français | `fr` | LTR |
| `es_ES` | Español | `es` | LTR |
| `it_IT` | Italiano | `it` | LTR |
| `pt_BR` | Português (Brasil) | `pt-BR` | LTR |
| `ru_RU` | Русский | `ru` | LTR |
| `pl_PL` | Polski | `pl` | LTR |
| `sv_SE` | Svenska | `sv` | LTR |
| `ar` | العربية | `ar` | **RTL** |
| `hi_IN` | हिन्दी | `hi` | LTR |
| `el_GR` | Ελληνικά | `el-GR` | LTR |

**语言包机制**

- 每个 `.lang` 顶部是三条指令，其后是 `key=value` 词条：
  - `@name` —— 语言菜单里的显示名
  - `@html` —— 写进 `<html lang>` / `<html data-lang>`
  - `@dir` —— `ltr` / `rtl`，缺省为 `ltr`；阿拉伯语写 `rtl`，整页自动右对齐
- 界面文案一律走 key：`t('key')` 取单条；`tn('unit.shelf', n)` 取带数量的词条，按 `Intl.PluralRules` 选复数类别，词条按 CLDR 分 key —— 英文写 `unit.shelf.one={count} shelf` / `unit.shelf.other={count} shelves`，中文只有一个形式就直接写 `unit.shelf={count} 个文档架`。占位符用 `{count}` / `{n}` / `{name}` / `{items}`。
- 语言清单**不写死**：`i18n_embed.py` 扫描 `assets/lang/*.lang` 生成注册表 `#i18n-registry`，并把每份词条逐字节内联进 `index.html`；`build_apk.py` 打包前会校验内联块与 `.lang` 是否逐字节一致，不一致直接中止。
- 基准语言 `zh_CN`，其它语言缺词条时回落到它（可用 `--base` 改）。

**新增一种语言**

1. 复制 `assets/lang/en_US.lang` 为 `assets/lang/xx_YY.lang`，改顶部 `@name` / `@html` / `@dir`。
2. 保留全部 key，只改 value（key 少一条会被回落，多了不会生效）。
3. 跑 `python3 tools/i18n_embed.py` 同步内联块与注册表。
4. 需要系统级语言入口时，在 `native/res/xml/locales_config.xml` 补一行 `<locale android:name="xx" />`。
5. 跑 `python3 tools/build_apk.py` 出包。

**语言判定**：应用语言（Android 13+ 的 per-app 语言，见 `native/`）优先，其次系统语言列表，前端取「最接近的已支持语言」。

## 主题

| 主题 | 值 | 配色 |
|---|---|---|
| 薰衣草夜色 | `dark`（默认） | 深紫底 `#0e0a19`，薰衣草紫强调 |
| 薰衣草晨光 | `light` | 浅紫底 `#f6f0fd`，深紫强调 |

- 切换入口：首页左上角的品牌图标（`#themeToggleBtn`），点一下换一套，图标与无障碍标签随之变化，并给出「已切换到阳光早晨 / 月光夜晚」提示。
- 实现：`<html data-theme="light">` 上挂一整套 CSS 变量覆盖，页面内不重排结构。
- 持久化：`localStorage['wenfangdang.theme']`，取值 `dark` / `light`；页面 `<head>` 里的内联脚本在首次绘制前就把属性写好，避免闪白。隐私模式下写入失败也不影响当次显示。
- 系统状态栏 / 导航栏跟随主题：需要把 `native/` 里的补丁合进宿主工程并重新编译，WebView 版本身不做这件事（详见下节）。

## 构建

### 环境要求

| 依赖 | 用途 |
|---|---|
| Python 3.8+ | 两个构建脚本 |
| Node.js | `build_apk.py` 用 `node --check` 做应用脚本语法检查 |
| JDK 17 | `apksigner` / `aapt2` 运行环境 |
| Android build-tools（34.x） | `aapt2`、`zipalign`、`apksigner` |

`build-tools` 不在 `PATH` 时用 `AAPT_HOME` 指向目录：

```bash
export AAPT_HOME="$HOME/Library/Android/sdk/build-tools/34.0.0"
# Linux 常见路径：~/Android/Sdk/build-tools/34.0.0
```

### 自备两样东西

仓库**不包含**这两个文件，需自己放好：

| 路径 | 说明 |
|---|---|
| `keystore/wenfangdang.keystore` | 签名密钥，alias `wenfangdang`。证书指纹须为 `74a1f142d9126c8e0f105b3e7c9dfd763aced3d5849e3d34b9c96540429573d5`，否则 `build_apk.py` 会中止（换签名就无法覆盖安装旧版） |
| `apk/template.apk` | 打包模板：脚本以它为底，保留 `resources.arsc`、`res/`、`AndroidManifest.xml`，只替换 `assets/` 并原地改写版本号 |

### 环境变量

| 变量 | 必填 | 说明 |
|---|---|---|
| `WFDOC_KEYSTORE_PASS` | 是 | keystore 密码。**仓库任何文件都不保存密码**，只从环境变量读；未设置时脚本直接报错并给出各平台设置方法 |
| `AAPT_HOME` | 否 | build-tools 目录 |
| `APP_VERSION` | 否 | 覆盖 versionName，默认取 `index.html` 里的 `APP_VERSION` |
| `VERSION_CODE` | 否 | 覆盖 versionCode，默认 `38`；正式发包必须大于上一版（当前正式版为 `42`） |

```bash
# macOS / Linux / Git Bash
export WFDOC_KEYSTORE_PASS='你的keystore密码'

# Windows PowerShell
$env:WFDOC_KEYSTORE_PASS = '你的keystore密码'

# Windows CMD
set WFDOC_KEYSTORE_PASS=你的keystore密码
```

密码只存在于当前 shell 会话；这里没有默认值、没有回退、没有写进任何文件。**密码遗失只能重新生成 keystore**，而换签名意味着证书指纹变化，新包无法覆盖安装旧包（必须先卸载，本地数据会一起清空，请先导出）。

### 出包

```bash
# 1) 改完 assets/lang/*.lang 后，同步内联词条与语言注册表
python3 tools/i18n_embed.py

# 2) 校验 + 打包 + 签名 + 验签
python3 tools/build_apk.py                        # 自动命名 WFDoc-<版本>-<语言数>lang.apk
python3 tools/build_apk.py WFDoc-custom.apk       # 或指定文件名
```

`build_apk.py` 依次做六件事：

1. 校验 `assets/lang/*.lang` 与 `index.html` 内联语言块逐字节一致（不一致中止，提示先跑 `i18n_embed.py`）
2. 抽出 `index.html` 最后一个 `<script>` 交给 `node --check` 做语法检查
3. 以模板 APK 逐条复制 zip 条目（跳过 `META-INF/`），替换 `assets/index.html` 与 `assets/lang/*.lang`，原地改写清单里的 versionName / versionCode（`resources.arsc` 保持 STORED，否则 targetSdk 34 下会装不上）
4. `zipalign -p -f 4`
5. `apksigner` v1 + v2 签名（v3 关闭，min-sdk 23）
6. 校验证书 SHA-256 是否仍为 `74a1f142…73d5`，不符即中止

产物写在**项目目录的上一级**，脚本最后打印体积与 MD5。全程密码只在进程参数里出现，命令失败时的日志也会把密码打码成 `***`。

### 手工验签

```bash
apksigner verify --print-certs WFDoc-0.9.0-v41-0-18lang.apk
aapt2 dump badging WFDoc-0.9.0-v41-0-18lang.apk | head -3
```

应看到 `SHA-256 digest: 74a1f142d9126c8e0f105b3e7c9dfd763aced3d5849e3d34b9c96540429573d5`，以及 `package: name='com.wenfangdang.app' versionCode='42' versionName='0.9.0-v41-0'`。

## 目录结构

```
WFDoc/
├── assets/
│   ├── index.html              单页前端：界面 + 逻辑 + 内联语言块（约 2.1 MB）
│   └── lang/
│       ├── zh_CN.lang          基准语言（18 份词条，key 一一对应）
│       └── *.lang              其余 17 种
├── tools/
│   ├── i18n_embed.py           .lang → 内联块 + 语言注册表；--check 只校验
│   └── build_apk.py            校验 / 重组 / 对齐 / 签名 / 验签
├── native/                     宿主 Android 工程要用的参考实现（不参与本仓库构建）
│   ├── AndroidManifest.patch.xml   清单补丁与说明
│   ├── java/MainActivity.kt        WebView 壳 + per-app 语言 + 主题桥
│   └── res/
│       ├── values*/strings.xml     16 套应用名（按 BCP-47 归并的语言目录）
│       └── xml/locales_config.xml  Android 13+ 语言入口清单
├── icons/res/mipmap-*/         五档 ic_launcher（mdpi → xxxhdpi）
├── docs/                       各版本变更说明
├── keystore/                   签名密钥（被 .gitignore 排除，需自备）
└── apk/                        打包模板与历史包（被 .gitignore 排除，需自备）
```

## 原生补丁（native/）

`native/` 下是**参考实现**，仓库只产出 `assets` 与清单补丁，不编译 Activity。要拿到「设置里能改这个 App 的语言」「阿拉伯语整体 RTL」「状态栏跟随主题」这些系统级行为，需要把补丁合并进你自己的 Android 工程后重新编译。

**1. 清单（`native/AndroidManifest.patch.xml`）**

`<application>` 上补三项：

```xml
android:label="@string/app_name"
android:supportsRtl="true"
android:localeConfig="@xml/locales_config"
```

`<activity>` 上确认 `android:name=".MainActivity"`，并在 `configChanges` 里加上 `locale|layoutDirection`——切语言时就不会重建整个 WebView。

**2. per-app 语言（`native/java/MainActivity.kt`）**

- `AppCompatDelegate.setApplicationLocales(...)` 必须在 `super.onCreate()` **之前**调用；
- `LocaleBridge` 通过 `addJavascriptInterface(..., "WFDNative")` 暴露给前端：`getLanguages()` 读系统语言列表，`setLanguage(tag)` 写应用语言，`getAppLabel()` 读桌面显示名；
- 前端语言码归一成 BCP-47（`ja` → `ja-JP`、`zh_TW` → `zh-Hant` 等）。

**3. RTL**

`supportsRtl="true"` 让系统级控件（对话框、权限弹窗）跟随方向；WebView 内容的方向由前端写的 `<html dir="rtl">` 决定，阿拉伯语自动生效。

**4. 状态栏跟随主题**

WebView 里的 `<meta name="theme-color">` 只对浏览器地址栏有效，原生 Activity 不读它。要跟随主题需在 `MainActivity` 里按主题切 `isAppearanceLightStatusBars` / `statusBarColor`，并由前端在切换时通过 `window.WFDNative?.setTheme?.(theme)` 通知；同时在 `values/` 与 `values-night/` 分别设置闪屏 `windowBackground`，避免冷启动先黑一下再变白。具体代码片段见 `AndroidManifest.patch.xml` 的注释。

> 本项目随包发布的 APK 由 `build_apk.py` 从模板重组而来，**不含**上面第 4 项的原生改动，因此系统状态栏 / 导航栏不会随主题变化；页面内容、弹层、编辑器本身是完整双主题。

## 数据与隐私

- **全部本地**：数据写在设备 WebView 的 IndexedDB 里，库名 `wenfangdang`（v3）。
- **层级**：`shelves`（文档架）→ `folders`（文档夹）→ `directories`（文件夹）→ `documents`（文档）。
- **不联网**：`INTERNET` 权限只为本地 `file://` 桥接保留，App 不发起任何外网请求；没有账号、没有云同步、没有埋点。
- **导出即备份**：文档 / 文档夹可导出 ZIP。卸载 App 会连同 IndexedDB 一起删除，重装不会自动恢复，请自行导出留存。
- **导入导出通道**：走 `window.WenfangdangNative` 桥，按 192 KB 分块传输，避免 WebView 单次字符串过大。

## 已知限制

- **模板与密钥需自备**：`apk/template.apk` 与 `keystore/wenfangdang.keystore` 都不入库（`.gitignore` 排除），克隆下来不能直接出包。
- **versionName 必须与模板等长**：清单里是原地覆写字符串，长度不同会直接报错。当前模板旧版名 `0.1.0-v33-6` 为 11 字符，新版本号也须 11 字符（如 `0.9.0-v41-0`）。
- **换签名不能覆盖安装**：证书指纹一变，系统就当成另一个 App；`build_apk.py` 会主动中止以防发错包。
- **改图标不进本流程**：`build_apk.py` 只替换 `assets/`，`res/` 与 `resources.arsc` 来自模板；换图标要用 `aapt2 link` 重编译 `res/` 后再换进模板。
- **原生补丁未合入时**：系统状态栏 / 导航栏不跟随主题；Android 13+ 的「应用语言」入口也不存在（前端语言菜单仍然可用）。
- **环境能力差异**：选文件夹、解压 ZIP、音频解码等依赖 WebView / 浏览器能力，缺失时界面会提示改用「导入文件」或「导入压缩包」。
- **大型媒体**：音频波形与图片裁剪在低端设备上首次加载较慢，属解码开销。

## 版本与升级

- 版本号规则：`<语义版本>-v<构建序号>-<修订>`，例如 `0.9.0-v41-0`；`APP_VERSION` 常量在 `assets/index.html` 中，同时会显示在界面角标。
- versionCode 单调递增（当前 `42`），用 `VERSION_CODE` 环境变量指定。
- **覆盖安装不丢数据**：同签名 + 更大 versionCode 即可直接覆盖，文档架 / 文档夹 / 文件夹 / 文档全部保留，无需先导出、无需卸载。
- 历史变更见 [`docs/`](docs/)，安装包见 [Releases](https://github.com/yrxyliss133/WFDoc/releases)。
