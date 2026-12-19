#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WFDoc 打包脚本

用法：
    python3 tools/build_apk.py [输出文件名]

做的事：
  1. 校验 assets/lang/*.lang 与 index.html 内联语言块是否逐字节一致（不一致直接报错）
  2. 抽取 index.html 里最后一块 <script> 做 node --check 语法检查
  3. 以 apk/template.apk 为模板逐条复制 zip 条目（跳过 META-INF/），
     替换 assets/index.html 与 assets/lang/*.lang，保持除 resources.arsc 外的压缩方式
  4. zipalign -p -f 4
  5. apksigner v1+v2 签名（v3 关闭，min-sdk 23）
  6. 校验证书 SHA-256 是否仍为 74a1f142…73d5，否则中止（换签名会覆盖装不上）

环境变量：
    AAPT_HOME             build-tools 目录，默认在 PATH 里找 apksigner/zipalign/aapt2
    WFDOC_KEYSTORE_PASS   keystore 密码（必填，仓库里不保存密码）
    APP_VERSION           覆盖 versionName，默认取 index.html 里的 APP_VERSION
    VERSION_CODE          覆盖 versionCode，默认 38

例：
    export WFDOC_KEYSTORE_PASS='你的密码'
    python3 tools/build_apk.py
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import struct
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECTED_CERT = "74a1f142d9126c8e0f105b3e7c9dfd763aced3d5849e3d34b9c96540429573d5"
ALIAS = "wenfangdang"
KEYSTORE = "keystore/wenfangdang.keystore"
PASS_ENV = "WFDOC_KEYSTORE_PASS"
MIN_SDK = "23"
VERSION_NAME_OLD = "0.1.0-v33-6"      # 模板清单里的旧版名（与其等长才能原地改字节）


def keystore_pass():
    """从环境变量取 keystore 密码；密码不落盘、不进仓库。"""
    value = os.environ.get(PASS_ENV, "")
    if not value:
        sys.exit(
            "缺少环境变量 %s（keystore 密码）。\n"
            "\n"
            "先设置再运行：\n"
            "    macOS / Linux / Git Bash:\n"
            "        export %s='你的密码'\n"
            "    Windows PowerShell:\n"
            "        $env:%s = '你的密码'\n"
            "    Windows CMD:\n"
            "        set %s=你的密码\n"
            "\n"
            "密码只放在环境变量里，仓库不保存。\n"
            "如果密码已遗失：只能重新生成 keystore —— 证书指纹随之改变，\n"
            "新包与旧包签名不一致，无法覆盖安装（须先卸载，本地数据会一起清空，务必先导出）。"
            % (PASS_ENV, PASS_ENV, PASS_ENV, PASS_ENV)
        )
    return value


def tool(name):
    home = os.environ.get("AAPT_HOME")
    if home:
        p = os.path.join(home, name)
        if os.path.exists(p):
            return p
    p = shutil.which(name)
    if not p:
        sys.exit("找不到工具: %s（设置 AAPT_HOME 指向 build-tools 目录）" % name)
    return p


def step(msg):
    print("[*] " + msg)


def run(cmd, secret=None):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        shown = " ".join(cmd)
        if secret:
            shown = shown.replace(secret, "***")
        sys.exit("命令失败: %s\n%s\n%s" % (shown, r.stdout, r.stderr))
    return r.stdout


def lang_codes():
    """语言清单不写死：扫描 assets/lang/*.lang 得到（新增一个 .lang 即生效）。"""
    folder = os.path.join(ROOT, "assets/lang")
    names = sorted(f[:-5] for f in os.listdir(folder) if f.endswith(".lang"))
    if not names:
        sys.exit("assets/lang 下没有任何 .lang 词条文件")
    return names


def check_lang_sync():
    step("校验 .lang 与内联语言块一致")
    body = open(os.path.join(ROOT, "assets/index.html"), encoding="utf-8").read()
    names = lang_codes()
    for lang in names:
        path = os.path.join(ROOT, "assets/lang/%s.lang" % lang)
        text = open(path, encoding="utf-8").read()
        m = re.search(
            r'<script[^>]*data-i18n-lang="%s"[^>]*>(.*?)</script>' % lang, body, re.S
        )
        if not m:
            sys.exit("%s 的内联语言块不存在，先跑 tools/i18n_embed.py" % lang)
        inline = m.group(1)
        if inline.startswith("\n"):
            inline = inline[1:]
        if inline != text:
            sys.exit("%s.lang 与 index.html 内联块不一致，先跑 tools/i18n_embed.py" % lang)
    if '"id":"i18n-registry"' not in body and 'id="i18n-registry"' not in body:
        sys.exit("index.html 缺少语言注册表 #i18n-registry，先跑 tools/i18n_embed.py")
    print("    一致（%s）" % ", ".join(names))


def check_js():
    step("语法检查应用脚本")
    body = open(os.path.join(ROOT, "assets/index.html"), encoding="utf-8").read()
    blocks = re.findall(
        r"<script(?![^>]*\bsrc=)(?![^>]*text/plain)[^>]*>(.*?)</script>", body, re.S
    )
    tmp = os.path.join(ROOT, ".build_app.js")
    open(tmp, "w", encoding="utf-8").write(blocks[-1])
    try:
        run(["node", "--check", tmp])
    finally:
        os.remove(tmp)
    print("    OK")


def inject_build_stamp(data):
    """把 index.html 里的 __BUILD_STAMP__ 换成打包时间。"""
    stamp = time.strftime("%m-%d %H:%M").encode("utf-8")
    return data.replace(b"__BUILD_STAMP__", stamp)


def app_version(data):
    m = re.search(rb"APP_VERSION = '([^']+)'", data)
    if not m:
        sys.exit("index.html 里找不到 APP_VERSION 常量")
    return m.group(1).decode()


def axml_strings(raw):
    """解析二进制 XML 的字符串池，返回字符串列表。"""
    base = 8
    ctype, _, size = struct.unpack_from("<HHI", raw, base)
    if ctype != 0x0001:
        return []
    count, _, flags, strings_start, _ = struct.unpack_from("<IIIII", raw, base + 8)
    utf8 = bool(flags & 0x100)
    out = []
    for i in range(count):
        off = struct.unpack_from("<I", raw, base + 28 + i * 4)[0]
        p = base + strings_start + off
        if utf8:
            n = raw[p]
            p += 2 if n & 0x80 else 1
            out.append(raw[p:p + n].decode("utf-8", "replace"))
        else:
            n = struct.unpack_from("<H", raw, p)[0]
            p += 2
            out.append(raw[p:p + n * 2].decode("utf-16-le", "replace"))
    return out


def axml_manifest_attrs(raw, strings):
    """遍历二进制 XML，返回 <manifest> 元素属性列表。

    每项：(属性名, dataType, 数据偏移, 字符串值或 None)
    """
    pos = 8
    while pos + 8 <= len(raw):
        ctype, header_size, size = struct.unpack_from("<HHI", raw, pos)
        if size <= 0:
            break
        if ctype == 0x0102:  # START_ELEMENT
            name_idx = struct.unpack_from("<I", raw, pos + 20)[0]
            if strings[name_idx] == "manifest":
                attr_start, attr_size, attr_count = struct.unpack_from("<HHH", raw, pos + 24)
                attrs = []
                for i in range(attr_count):
                    a = pos + 16 + attr_start + i * attr_size
                    a_name = struct.unpack_from("<I", raw, a + 4)[0]
                    a_raw = struct.unpack_from("<I", raw, a + 8)[0]
                    a_type = raw[a + 15]
                    a_data = struct.unpack_from("<I", raw, a + 16)[0]
                    value = strings[a_data] if a_type == 0x03 and a_data < len(strings) else None
                    attrs.append((strings[a_name], a_type, a + 16, value, a_raw))
                return attrs
        pos += size
    return []


def patch_manifest(raw, version_name, version_code):
    """原地改二进制 AndroidManifest.xml 的 versionName / versionCode。"""
    strings = axml_strings(raw)
    attrs = axml_manifest_attrs(raw, strings)
    if not attrs:
        sys.exit("AndroidManifest.xml 解析失败，找不到 <manifest> 元素")
    out = bytearray(raw)
    done = {"versionCode": False, "versionName": False}
    for name, dtype, off, value, _raw in attrs:
        if name == "versionCode" and dtype == 0x10:
            old = int.from_bytes(out[off:off + 4], "little")
            out[off:off + 4] = version_code.to_bytes(4, "little")
            print("    versionCode %d -> %d" % (old, version_code))
            done["versionCode"] = True
        elif name == "versionName" and value:
            if len(version_name) != len(value):
                sys.exit("versionName %r 必须与模板里的 %r 等长（%d 字符）" % (version_name, value, len(value)))
            for enc in ("utf-8", "utf-16-le"):
                if value.encode(enc) in out:
                    out = bytearray(bytes(out).replace(value.encode(enc), version_name.encode(enc)))
                    print("    versionName %s -> %s" % (value, version_name))
                    done["versionName"] = True
                    break
    if not done["versionCode"] or not done["versionName"]:
        sys.exit("清单版本号改写不完整：%s" % done)
    return bytes(out)


def check_manifest(out):
    step("校验清单版本号")
    try:
        badging = run([tool("aapt2"), "dump", "badging", out])
    except SystemExit:
        print("    跳过（找不到 aapt2）")
        return
    m = re.search(r"versionCode='(\d+)' versionName='([^']*)'", badging)
    print("    %s" % (m.group(0) if m else "未识别"))


def template_path():
    t = os.path.join(ROOT, "apk/template.apk")
    if os.path.exists(t):
        return t
    apks = [
        os.path.join(ROOT, "apk", f)
        for f in os.listdir(os.path.join(ROOT, "apk"))
        if f.endswith(".apk")
    ]
    if not apks:
        sys.exit("apk/ 下没有任何 APK 可作模板")
    return max(apks, key=os.path.getmtime)


def build(out_name):
    template = template_path()
    unsigned = os.path.join(ROOT, ".build_unsigned.apk")
    aligned = os.path.join(ROOT, ".build_aligned.apk")
    out = os.path.join(os.path.dirname(ROOT), out_name)

    step("重组 zip（模板: %s）" % os.path.basename(template))
    idx = inject_build_stamp(open(os.path.join(ROOT, "assets/index.html"), "rb").read())
    version = os.environ.get("APP_VERSION") or app_version(idx)
    code = int(os.environ.get("VERSION_CODE", "38"))
    langs = {
        n: open(os.path.join(ROOT, "assets/lang/%s.lang" % n), "rb").read()
        for n in lang_codes()
    }
    src = zipfile.ZipFile(template)
    with zipfile.ZipFile(unsigned, "w") as o:
        for info in src.infolist():
            if info.filename.startswith("META-INF/"):
                continue
            if info.filename.startswith("assets/lang/"):
                continue
            if info.filename == "assets/index.html":
                data = idx
            elif info.filename == "AndroidManifest.xml":
                data = patch_manifest(src.read(info.filename), version, code)
            else:
                data = src.read(info.filename)
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            o.writestr(zi, data)
        for n, data in langs.items():
            zi = zipfile.ZipInfo("assets/lang/%s.lang" % n, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            o.writestr(zi, data)

    step("zipalign -p -f 4")
    run([tool("zipalign"), "-p", "-f", "4", unsigned, aligned])

    step("apksigner 签名")
    secret = keystore_pass()
    run([
        tool("apksigner"), "sign",
        "--ks", os.path.join(ROOT, KEYSTORE),
        "--ks-pass", "pass:" + secret,
        "--key-pass", "pass:" + secret,
        "--ks-key-alias", ALIAS,
        "--min-sdk-version", MIN_SDK,
        "--v1-signing-enabled", "true",
        "--v2-signing-enabled", "true",
        "--v3-signing-enabled", "false",
        "--out", out, aligned,
    ], secret=secret)
    for f in (unsigned, aligned):
        if os.path.exists(f):
            os.remove(f)

    step("校验证书指纹")
    cert_out = run([tool("apksigner"), "verify", "--print-certs", out])
    m = re.search(r"SHA-256 digest:\s*([0-9a-f]+)", cert_out)
    got = m.group(1) if m else "?"
    if got != EXPECTED_CERT:
        sys.exit("证书指纹不符: %s（必须 %s，否则无法覆盖安装）" % (got, EXPECTED_CERT))
    print("    " + got)

    size = os.path.getsize(out)
    md5 = hashlib.md5(open(out, "rb").read()).hexdigest()
    check_manifest(out)
    print("\n[OK] %s\n     %d B  MD5 %s" % (out, size, md5))
    return out


def main():
    ks = os.path.join(ROOT, KEYSTORE)
    if not os.path.exists(ks):
        sys.exit(
            "找不到 %s。\n"
            "签名密钥不入库，请自备 keystore 放到该路径（证书指纹须为 %s，\n"
            "否则新包无法覆盖安装旧版）。" % (KEYSTORE, EXPECTED_CERT)
        )
    keystore_pass()  # 先校验环境变量，免得打到一半才发现没密码
    if len(sys.argv) > 1:
        name = sys.argv[1]
    else:
        # 唯一文件名：版本号 + 语言数，避免手机重复复用同名旧文件
        body = open(os.path.join(ROOT, "assets/index.html"), "rb").read()
        name = "WFDoc-%s-%dlang.apk" % (app_version(body), len(lang_codes()))
    check_lang_sync()
    check_js()
    build(name)


if __name__ == "__main__":
    main()