# 0.1.5 · 把 i18n 换成真正的 .lang 词条表

## 换了什么

之前：`EN_TEXT` 是写在 JS 里的一个 430 条大对象，`'中文': 'English'`。

现在：**词条搬进独立文件**，格式就是 Minecraft 的 `.lang`：

```
# ---- 文档架 / 文档夹 / 文件夹 ----
ui.shelf=Shelf
ui.folder=Folder
ui.subfolder=Subfolder
ui.create_shelf=Create shelf
```

两份文件：

| 文件 | 作用 |
|---|---|
| `assets/lang/zh_CN.lang` | 源语言（467 行） |
| `assets/lang/en_US.lang` | 英文（467 行，key 完全对应） |

运行时流程：解析 `.lang` → 建立「中文原文 → key」索引（源语言反向索引）→ 按 key 到目标语言取值。

所以：
- 加一门语言 = 复制 `en_US.lang` 改名 `ja_JP.lang`，只动 value，代码零改动；
- 改一句译文 = 改一行，不用碰 560KB 的 JS；
- key 对不上会被工具查出来。

## 为什么不是"每个调用点写 t('key')"

真·key 调用模型（Unity 的 Localization Table、Minecraft 的 `gui.done`）要求每个渲染点写成 `t('gui.done')`。这个应用有 500 多处中文断言散在模板字符串里，逐条替换需要改渲染层；而且断言里有大量是**数据比较**（`type === '图片'`、文件名、扩展名），一旦被自动替换就会变成逻辑 bug。

所以用的是 **Godot 的 gettext 模型**：msgid 就是中文原文，运行时不需改调用点，靠「原文 → key」索引还原成 key 查表。三种方案里，只有这一种能在不动渲染的前提下把词条真正外置。

真正的 key 调用可以作为二期：把渲染层按模块过一遍，每处 `'保存'` 换成 `t('editor.save')`，那时连"名字和界面词同名"的问题都会彻底消失（因为不再按文本匹配）。

## 复数与占位符

Minecraft `.lang` 没有复数；这里借用 Godot 的 `%s`，并用 `|` 分隔单复数：

```
unit.document=%s document|%s documents
unit.unsupported_file=%s unsupported file|%s unsupported files
```

调用 `i18nUnit('unit.document', n)`，按 n==1 取单数。实测 `1 shelf · 1 folder · 38 documents`、`5 documents`、`Edited 5 min ago` 全部正确。

## 打包方式

WebView 里 `file://` 的 fetch/XHR 被 CORS 挡掉，所以：

1. `.lang` 文件**真实存在于 APK**：`assets/lang/zh_CN.lang`、`assets/lang/en_US.lang`（可以直接解包改）；
2. 构建脚本 `tools/i18n_embed.py` 把同一份文件逐字节内联成 `<script type="text/plain" data-i18n-lang="zh_CN">`，运行时解析同一套语法的解析器读它。

单一来源，`--check` 可以校验内联块和文件是否一致：

```
python3 tools/i18n_embed.py --check
```

## 仍然保留的兜底

`i18nNameSet`（state 里的文档/文件夹/文档夹/文档架名字）还在——因为 msgid 模型天然会和"用户起的名字"撞车。这是 gettext 模型的固有代价，不是没修干净：Minecraft 的 key 模型不会有这个问题，但要等二期改成 `t('key')` 调用。

## 包

```
文方档-0.1.0-v34-lang词条表.apk   480,240 B
MD5 3e4c03817207e51ee0b0306a5c4d7184
版本标签 0.1.5 / versionCode 34 / minSdk 23
证书 SHA-256 74a1f142…73d5
```
