# -*- coding: utf-8 -*-
"""更新 build-src/imgdims.json：網站上每張 <img> 的實際寬高（build.py 用它替 <img> 補 width／height，避免載入時版面跳動）。

用法：先建置一次，再執行本檔，然後重建。
    python3 build-src/build.py && python3 build-src/imgdims.py && python3 build-src/build.py
換了圖片、新增產品或文章封面之後跑一次即可；已經量過的圖不會重抓（加 --all 全部重量）。
外站圖片（uhealthfit.com、Shopify CDN）會下載到暫存資料夾量尺寸，量完即刪。需要 macOS 的 sips（量 AVIF／WebP）。
"""
import json, os, re, struct, subprocess, sys, tempfile, urllib.request, html as H

ROOT = os.path.dirname(os.path.abspath(__file__)); DIST = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, 'imgdims.json')

def key_of(src):
    src = H.unescape(src)
    return src if re.match(r'https?://', src) else re.sub(r'^(?:\.\./)+|^/', '', src)

def svg_size(data):
    head = data[:4000].decode('utf8', 'replace')
    m = re.search(r'<svg\b[^>]*>', head, re.S)
    if not m: return None
    tag = m.group(0)
    w = re.search(r'\swidth="([\d.]+)(?:px)?"', tag); h = re.search(r'\sheight="([\d.]+)(?:px)?"', tag)
    if w and h: return round(float(w.group(1))), round(float(h.group(1)))
    vb = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', tag)
    return (round(float(vb.group(1))), round(float(vb.group(2)))) if vb else None

def size_of(data, tmpdir):
    if data[:8] == b'\x89PNG\r\n\x1a\n': return struct.unpack('>II', data[16:24])
    if data[:6] in (b'GIF87a', b'GIF89a'): return struct.unpack('<HH', data[6:10])
    if b'<svg' in data[:2000]: return svg_size(data)
    f = os.path.join(tmpdir, 'img.bin')          # JPEG／WebP／AVIF：交給 sips（只把檔案路徑當參數）
    open(f, 'wb').write(data)
    r = subprocess.run(['/usr/bin/sips', '-g', 'pixelWidth', '-g', 'pixelHeight', f], capture_output=True, text=True)
    w = re.search(r'pixelWidth: (\d+)', r.stdout); h = re.search(r'pixelHeight: (\d+)', r.stdout)
    return (int(w.group(1)), int(h.group(1))) if w and h else None

def main():
    redo = '--all' in sys.argv
    try: dims = {} if redo else json.load(open(OUT, encoding='utf8'))
    except Exception: dims = {}
    keys = set()
    for base, dirs, files in os.walk(DIST):
        dirs[:] = [d for d in dirs if d not in ('.git', 'build-src', 'node_modules', 'downloads', 'functions')]
        for fn in files:
            if not fn.endswith('.html'): continue
            for tag in re.findall(r'<img\b[^>]*>', open(os.path.join(base, fn), encoding='utf8').read()):
                m = re.search(r'\ssrc="([^"]+)"', tag)
                if not m or m.group(1).startswith('data:') or 'facebook.com/tr' in m.group(1): continue
                keys.add(key_of(m.group(1)))
    todo = sorted(k for k in keys if k not in dims); failed = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, k in enumerate(todo, 1):
            try:
                if k.startswith('http'):
                    req = urllib.request.Request(k, headers={'User-Agent': 'Mozilla/5.0 (image size check)'})
                    data = urllib.request.urlopen(req, timeout=40).read()
                else:
                    data = open(os.path.join(DIST, k), 'rb').read()
                s = size_of(data, tmp)
                if not s or not s[0] or not s[1]: raise ValueError('量不到尺寸')
                dims[k] = [int(s[0]), int(s[1])]
            except Exception as e:
                failed.append((k, str(e)))
            if i % 25 == 0: print(f'  {i}/{len(todo)}')
    dims = {k: dims[k] for k in sorted(dims) if k in keys}      # 不再使用的圖片從記錄移除
    json.dump(dims, open(OUT, 'w', encoding='utf8'), ensure_ascii=False, indent=0, sort_keys=True)
    print(f'圖片 {len(keys)} 張：新量 {len(todo) - len(failed)}，沿用 {len(keys) - len(todo)}，失敗 {len(failed)}')
    for k, e in failed: print('  失敗：', k, e)

if __name__ == '__main__':
    main()
