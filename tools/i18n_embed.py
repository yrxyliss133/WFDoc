#!/usr/bin/env python3
"""把 assets/lang/*.lang 内联进 index.html，并生成语言注册表。

语言清单不写死在这里：扫描 assets/lang/*.lang 得到，新增一个 .lang 即生效。
每个 .lang 顶部的 @name / @html 指令决定它在界面上的显示名与 html lang：

    @name=English      # 语言菜单里的显示名
    @html=en           # 写进 html[lang] / html[data-lang]

基准语言（缺词条时的回落目标）默认 zh_CN，可用 --base 覆盖。

用法： python3 tools/i18n_embed.py            # 同步内联块与注册表
       python3 tools/i18n_embed.py --check    # 只校验是否一致（不一致 exit 1）
"""
import json
import re
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / 'assets' / 'index.html'
LANG_DIR = ROOT / 'assets' / 'lang'
DEFAULT_BASE = 'zh_CN'
REGISTRY_ID = 'i18n-registry'


def lang_files():
    """扫描 assets/lang/*.lang，按文件名排序返回语言代码列表。"""
    return sorted(p.stem for p in LANG_DIR.glob('*.lang'))


def read_meta(path):
    """读取 .lang 顶部的 @name / @html 指令。"""
    meta = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        s = line.strip()
        if not s:
            continue
        if not s.startswith('@'):
            break
        if '=' not in s:
            continue
        key, value = s[1:].split('=', 1)
        meta[key.strip()] = value.strip()
    return meta


def registry(base):
    langs = []
    for name in lang_files():
        path = LANG_DIR / (name + '.lang')
        meta = read_meta(path)
        langs.append({
            'code': name,
            'name': meta.get('name') or name,
            'htmlLang': meta.get('html') or name.replace('_', '-'),
            'dir': meta.get('dir') or 'ltr',
        })
    codes = [item['code'] for item in langs]
    if base not in codes:
        sys.exit('基准语言 %s 没有对应的 .lang 文件（现有：%s）' % (base, ', '.join(codes)))
    return {'base': base, 'langs': langs}


def block(name, text):
    return '<script type="text/plain" data-i18n-lang="%s" id="i18n-lang-%s">\n%s</script>\n' % (name, name, text)


def registry_block(data):
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    return '<script type="application/json" id="%s">%s</script>\n' % (REGISTRY_ID, payload)


def replace_block(html, pattern, new):
    """替换一个块；返回 (新 html, 是否变化, 是否找到)。"""
    m = re.search(pattern, html, re.S)
    if not m:
        return html, False, False
    if m.group(0) == new:
        return html, False, True
    return html[:m.start()] + new + html[m.end():], True, True


def main():
    check = '--check' in sys.argv
    base = DEFAULT_BASE
    if '--base' in sys.argv:
        base = sys.argv[sys.argv.index('--base') + 1]

    data = registry(base)
    html = HTML.read_text(encoding='utf-8')
    changed = False

    # 1) 语言注册表放在第一个语言块之前
    reg_pat = r'<script type="application/json" id="%s">.*?</script>\n' % REGISTRY_ID
    reg_new = registry_block(data)
    html, did, found = replace_block(html, reg_pat, reg_new)
    changed = changed or did
    if not found:
        anchor = '<script type="text/plain" data-i18n-lang="'
        idx = html.find(anchor)
        if idx < 0:
            sys.exit('index.html 里找不到任何 data-i18n-lang 块')
        html = html[:idx] + reg_new + html[idx:]
        changed = True

    # 2) 逐种语言内联词条
    for item in data['langs']:
        name = item['code']
        path = LANG_DIR / (name + '.lang')
        text = path.read_text(encoding='utf-8')
        pat = r'<script type="text/plain" data-i18n-lang="%s" id="i18n-lang-%s">\n.*?</script>\n' % (name, name)
        html, did, found = replace_block(html, pat, block(name, text))
        changed = changed or did
        if not found:
            sys.exit('index.html 缺少 %s 的内联块，请先手工补一个占位脚本块' % name)

    # 3) 清理已删除语言留下的孤儿块
    for m in list(re.finditer(r'<script type="text/plain" data-i18n-lang="([^"]+)"[^>]*>.*?</script>\n', html, re.S)):
        if m.group(1) in {item['code'] for item in data['langs']}:
            continue
        html = html[:m.start()] + html[m.end():]
        changed = True

    if check:
        names = ', '.join(item['code'] for item in data['langs'])
        if changed:
            print('OUT OF SYNC — run tools/i18n_embed.py (%s)' % names)
            return 1
        print('embedded catalogs are in sync (%s)' % names)
        return 0

    if changed:
        HTML.write_text(html, encoding='utf-8')
        print('embedded catalogs updated: %s' % ', '.join(item['code'] for item in data['langs']))
    else:
        print('already in sync: %s' % ', '.join(item['code'] for item in data['langs']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
