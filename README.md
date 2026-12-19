# WFDoc（文方档）· 0.1.0-v33-6

安卓端本地写作应用。单文件前端 `assets/index.html` 承载全部界面与逻辑，WebView 套壳，数据全部存在 IndexedDB 里，不联网。

| 项 | 值 |
|---|---|
| 包名 | `com.wenfangdang.app` |
| 版本 | versionName `0.1.0-v33-6` / versionCode 34 |
| 桌面名称 | 中文系统「文方档」 / 英文系统「WFDoc」 |
| 最低系统 | Android 6.0（minSdk 23），targetSdk 34 |
| 权限 | 仅 `INTERNET`（本地 bridge 用，不发起外网请求） |
| 签名 | keystore `keystore/wenfangdang.keystore`，alias `wenfangdang`，密码从环境变量 `WFDOC_KEYSTORE_PASS` 读取（仓库不保存密码） |
| 证书 SHA-256 | `74a1f142d9126c8e0f105b3e7c9dfd763aced3d5849e3d34b9c96540429573d5` |

## 目录

```
WFDoc项目-0.1.0-v33-6/
├── assets/
│   ├── index.html          全部前端（HTML + CSS + JS，约 1.5 MB）
│   └── lang/
│       ├── zh_CN.lang      中文词条
│       └── en_US.lang      英文词条
├── tools/
│   ├── i18n_embed.py       把 .lang 逐字节内联进 index.html
│   └── build_apk.py        一行命令出签名 APK
├── apk/
│   ├── WFDoc-0.1.0-v33-6.apk   当前成品（直接安装）
│   └── template.apk             打包模板（manifest / arsc / res 已含改名与版本号补丁）
├── keystore/wenfangdang.keystore
├── icons/res/               五档 ic_launcher（mdpi → xxxhdpi）
└── docs/                    各版本变更说明
```

## 改代码 → 出包

前提：本机有 `python3`、`node`、Android build-tools（`zipalign`、`apksigner`）。

```bash
# 1. 改完 assets/ 或 .lang 后，同步内联块
python3 tools/i18n_embed.py

# 2. 出包（脚本会自动校验内联同步、JS 语法、签名指纹）
python3 tools/build_apk.py WFDoc-0.1.0-v33-7.apk
```

`build-tools` 不在 PATH 时：

```bash
AAPT_HOME=/path/to/build-tools/34.0.0 python3 tools/build_apk.py
```

输出文件生成在项目目录的上一级，脚本会打印体积和 MD5。

## 词条规则

`.lang` 用 Minecraft 格式，`key=value`，`#` 开头是注释，`\n` 转义换行，`|` 分隔单复数（`unit.document=%s 份文档|%s 份文档` → 英文 `%s document|%s documents`）。

两个文件 key 必须一一对应，加词条时两边一起加。

注意几个翻译时的坑：

- **文件名、文档名、文件夹名、正文内容永远不翻**。判断靠 `i18nRefreshNames()` 收集当前数据里的名字建白名单。
- 界面固定文案（`.fmt-name` 这类）打 `wfd-ui` 标记，强制翻译，优先级高于名字白名单。
- 用户数据区块（`.wfd-data`、`.json-color-view`、`.markdown-preview` 等）整体跳过。
- `placeholder` / `title` / `aria-label` 三类属性会被翻译，其余属性不动——所以新加的占位符文案**必须同时进 `.lang`**，否则英文界面会漏出中文。

## 加图标

改 `icons/res/mipmap-*/ic_launcher.png` 后需要重新组 res 并编译进 APK，不属于 `build_apk.py` 的替换范围（它只替换 `assets/`）。改图标走 Android Studio 或 `aapt2 link` 重编译 `res/`，再把新 `resources.arsc` 与 `res/` 换进模板。

## 数据

IndexedDB 库名 `wenfangdang`（v3），层级：shelves（文档架）→ folders（文档夹）→ directories（文件夹）→ documents（文档）。

导出/导入走 `window.WenfangdangNative` 桥，按 192 KB 分块传输，避免 WebView 单次字符串过大。