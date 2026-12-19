# WFDoc · 0.1.0-v33-6

## 名字

| 位置 | 显示 |
|---|---|
| 中文系统（默认资源） | 文方档 |
| 英文系统（`en` 配置） | WFDoc |
| 应用内中文界面 | 文方档 |
| 应用内英文界面 | WFDoc |
| 英文窗口标题 | WFDoc · Lavender Night |

安装包里的 `resources.arsc` 现在有两条 `string/app_name`：

```
() "文方档"      ← 默认
(en) "WFDoc"    ← 英文系统自动取这条
```

系统语言是英文的手机，桌面图标下面就是 WFDoc；中文系统仍是 文方档。

## 版本号

`versionName` 从 `0.1.0-v33` 改成 **`0.1.0-v33-6`**（直接改二进制 `AndroidManifest.xml` 的字符串池，没有重编资源）。
应用内右上角版本标签同步显示 `0.1.0-v33-6`。
`versionCode` 仍是 34，签名不变，可覆盖安装。

## 包

```
WFDoc-0.1.0-v33-6.apk   484,336 B
MD5 f0c5e7e2d369230072e8f4931f3e1fec
package com.wenfangdang.app / versionCode 34 / minSdk 23
证书 SHA-256 74a1f142…73d5
```

## 怎么改的（备忘）

- 版本号：解析 AXML 的 UTF-16 字符串池，替换 `0.1.0-v33` → `0.1.0-v33-6`，重算池偏移与块长度，补齐 4 字节对齐。
- 英文名：在 `resources.arsc` 里复制 `string` 类型的默认 config 块，把 config 语言改成 `en`，值指向新增的全局字符串 `WFDoc`，追加到 package 末尾并修正各级 size。
- 应用内品牌：`en_US.lang` 里 4 处 `Wenfangdang` → `WFDoc`，中文词条保持 `文方档`。

想换中文名，只改 `resources.arsc` 里默认那条字符串 + `zh_CN.lang` 的品牌词条即可。
