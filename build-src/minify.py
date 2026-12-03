# -*- coding: utf-8 -*-
"""發佈用的 CSS／JS 壓縮（build.py 寫出 css/style.css、js/main.js 時使用）。只用 Python 標準函式庫。

原則：只拿掉註解與不影響語意的空白，不改名稱、不改寫程式碼。
  min_css：字串與 url() 內容原樣保留；選擇器裡的空白（後代選擇器，例如「.article :is(th,td)」）不動。
  min_js ：先切成 token 再重組；會影響自動補分號的換行一律保留。壓完再切一次 token，
           和原始碼逐一比對，有任何不同就退回「只去整行註解與縮排」的保守版本並印出警告。

單獨執行可檢查兩個原始檔：python3 build-src/minify.py（有 node 時另外做語法檢查）。
"""
import os, re, subprocess, sys

# ───────────────────────── CSS ─────────────────────────
_CSS_KEEP = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|url\(\s*[^"\')][^)]*\)', re.S)

def min_css(css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    kept = []
    def hold(m):
        kept.append(m.group(0)); return '\x00%d\x00' % (len(kept) - 1)
    css = _CSS_KEEP.sub(hold, css)
    css = re.sub(r'\s+', ' ', css)
    out = []; buf = []
    def flush(end):
        s = ''.join(buf).strip(); del buf[:]
        if end == '{':                                   # 選擇器或 @規則的開頭：只收掉逗號旁的空白
            s = re.sub(r'\s*,\s*', ',', s)
            out.append(s + '{')
        else:                                            # 宣告（屬性:值）
            if s:
                s = re.sub(r'^([-\w]+)\s*:\s*', r'\1:', s)
                s = re.sub(r'\s*,\s*', ',', s)
                s = re.sub(r'\s+!important', '!important', s)
                out.append(s + (';' if end == ';' else ''))
            if end == '}':
                if out and out[-1].endswith(';'): out[-1] = out[-1][:-1]   # 區塊最後一個分號可省
                out.append('}')
    for ch in css:
        if ch in '{};': flush(ch)
        else: buf.append(ch)
    tail = ''.join(buf).strip()
    if tail: out.append(tail)
    res = ''.join(out)
    return re.sub(r'\x00(\d+)\x00', lambda m: kept[int(m.group(1))], res) + '\n'

# ───────────────────────── JS ─────────────────────────
_WORD = re.compile(r'[A-Za-z0-9_$\u0080-\uffff]')
# 這些關鍵字後面的「/」是正規表示式的開頭，不是除號
_RE_AFTER = {'return', 'typeof', 'instanceof', 'in', 'of', 'new', 'delete', 'void', 'throw', 'case', 'do', 'else', 'yield', 'await'}
_CONTROL = {'if', 'for', 'while', 'switch', 'catch', 'with'}
_BLOCK_KW = {'else', 'try', 'finally', 'do'}

class Unsupported(Exception): pass

def js_tokens(src):
    """回傳 [(類別, 文字)]；類別：w 識別字或數字、s 字串、r 正規表示式、p 符號、nl 含換行的空白、sp 不含換行的空白。註解算空白。"""
    toks = []; i = 0; n = len(src); last = None            # last：前一個非空白 token
    pstack = []; ctrl_close = False                        # ctrl_close：前一個 token 是 if(...)／while(...) 這類括號的右括號
    def gap(text):
        kind = 'nl' if '\n' in text else 'sp'
        if toks and toks[-1][0] in ('nl', 'sp'):
            if kind == 'nl': toks[-1] = ('nl', '\n')
        else: toks.append((kind, '\n' if kind == 'nl' else ' '))
    while i < n:
        c = src[i]
        if c in ' \t\r\n\f\v\u00a0\ufeff\u2028\u2029':
            j = i
            while j < n and src[j] in ' \t\r\n\f\v\u00a0\ufeff\u2028\u2029': j += 1
            gap(src[i:j]); i = j; continue
        if c == '/' and src[i+1:i+2] == '/':
            j = src.find('\n', i); j = n if j < 0 else j
            gap('\n'); i = j; continue                    # 行尾註解：後面的換行照常處理
        if c == '/' and src[i+1:i+2] == '*':
            j = src.find('*/', i + 2)
            if j < 0: raise Unsupported('註解沒有結尾')
            gap(src[i:j+2]); i = j + 2; continue
        if c == '`': raise Unsupported('樣板字串')
        if c in '"\'':
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == '\\': j += 1
                elif src[j] == '\n': raise Unsupported('字串裡有換行')
                j += 1
            if j >= n: raise Unsupported('字串沒有結尾')
            t = ('s', src[i:j+1]); toks.append(t); last = t; i = j + 1; continue
        if c == '/':
            is_re = (last is None or (last[0] == 'p' and last[1] not in (')', ']', '}')) or (last[0] == 'w' and last[1] in _RE_AFTER)
                     or (last == ('p', ')') and ctrl_close))
            if is_re:
                j = i + 1; in_cls = False
                while j < n:
                    d = src[j]
                    if d == '\n': raise Unsupported('正規表示式裡有換行')
                    if d == '\\': j += 2; continue
                    if d == '[': in_cls = True
                    elif d == ']': in_cls = False
                    elif d == '/' and not in_cls: break
                    j += 1
                if j >= n: raise Unsupported('正規表示式沒有結尾')
                j += 1
                while j < n and _WORD.match(src[j]): j += 1   # 旗標
                t = ('r', src[i:j]); toks.append(t); last = t; i = j; continue
        if _WORD.match(c):
            j = i
            while j < n and _WORD.match(src[j]): j += 1
            t = ('w', src[i:j]); toks.append(t); last = t; i = j; continue
        if c == '(': pstack.append(last is not None and last[0] == 'w' and last[1] in _CONTROL)
        elif c == ')': ctrl_close = pstack.pop() if pstack else False
        t = ('p', c); toks.append(t); last = t; i += 1
    return toks

def _need_space(a, b):
    x = a[1][-1]; y = b[1][0]
    if _WORD.match(x) and _WORD.match(y): return True
    if x == y and x in '+-/': return True                  # 「+ +」「- -」不能黏成 ++／--，「/ /」不能變註解
    if (x, y) in (('<', '!'), ('-', '>'), ('/', '*'), ('*', '/')): return True
    if a[0] == 'w' and y == '.' and a[1][-1].isdigit(): return True   # 「1 .toString()」
    if x == '.' and b[0] == 'w' and b[1][0].isdigit(): return True
    return False

def _min_js(src):
    toks = js_tokens(src)
    out = []; prev = None; pend = None                     # pend：兩個 token 之間的空白（None／'sp'／'nl'）
    parens = []; braces = []; last_paren_control = False; prev_block_close = False
    sig = [t for t in toks if t[0] not in ('sp', 'nl')]
    k = -1
    for t in toks:
        if t[0] in ('sp', 'nl'):
            pend = 'nl' if (t[0] == 'nl' or pend == 'nl') else 'sp'; continue
        k += 1
        if prev is not None:
            sep = ''
            if pend == 'nl':
                x = prev[1][-1] if prev[0] != 's' and prev[0] != 'r' else ''
                y = t[1][0] if t[0] == 'p' else ''
                # 換行可以拿掉的情況：前一個符號後面一定還有東西，或下一個符號本來就接在上一行後面，
                # 或前面是 if／for／else 等區塊的結尾大括號（那種 } 本身就結束一個陳述式）
                drop = (prev[0] == 'p' and x in ';{,([:?=&|') or (y and y in '}),];.:?=&|') or prev_block_close
                if y == '.' and k + 1 < len(sig) and sig[k+1][0] == 'w' and sig[k+1][1][0].isdigit(): drop = False   # 「.5」開頭的數字
                sep = '' if drop else '\n'
                if drop and _need_space(prev, t): sep = ' '
            elif pend == 'sp' and _need_space(prev, t): sep = ' '
            out.append(sep)
        out.append(t[1])
        # 追蹤括號，判斷 } 是不是「控制區塊」的結尾
        prev_block_close = False
        if t == ('p', '('):
            parens.append(prev is not None and prev[0] == 'w' and prev[1] in _CONTROL)
        elif t == ('p', ')'):
            last_paren_control = parens.pop() if parens else False
        elif t == ('p', '{'):
            is_block = (prev == ('p', ')') and last_paren_control) or (prev is not None and prev[0] == 'w' and prev[1] in _BLOCK_KW)
            braces.append(is_block)
        elif t == ('p', '}'):
            prev_block_close = braces.pop() if braces else False
        prev = t; pend = None
    res = ''.join(out).strip() + '\n'
    if [x for x in js_tokens(res) if x[0] not in ('sp', 'nl')] != sig:
        raise Unsupported('壓縮前後的 token 不一致')
    if '<!--' in res or '-->' in res: raise Unsupported('出現 HTML 註解記號')
    return res

def min_js_light(js):
    # 保守版：只拿掉整行註解、空行與行首尾空白
    if '`' in js or re.search(r'\\\n', js): return js
    return '\n'.join(l.strip() for l in js.split('\n') if l.strip() and not l.strip().startswith('//')) + '\n'

def min_js(js, name='main.js'):
    try:
        return _min_js(js)
    except Unsupported as e:
        print(f'注意：{name} 無法完整壓縮（{e}），改用保守版本')
        return min_js_light(js)

if __name__ == '__main__':
    root = os.path.dirname(os.path.abspath(__file__))
    for fn, f in (('style.css', min_css), ('main.js', _min_js)):
        src = open(os.path.join(root, 'src', fn), encoding='utf8').read()
        res = f(src)
        print(f'{fn}: {len(src.encode("utf8"))} → {len(res.encode("utf8"))} bytes，{res.count(chr(10))} 行')
        if fn.endswith('.js'):
            try:
                r = subprocess.run(['node', '--check', '/dev/stdin'], input=res, capture_output=True, text=True)
                print('  node --check：', '通過' if r.returncode == 0 else r.stderr.strip()[:400])
            except FileNotFoundError:
                print('  （沒有 node，略過語法檢查）')
