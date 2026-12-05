#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本機預覽伺服器：模擬 Cloudflare Pages 的行為，讓建好的靜態網站在本機也能用乾淨網址瀏覽。
用法：python3 build-src/serve.py [port]（預設 8766，或環境變數 PORT），然後開 http://localhost:8766/
- /about、/products/calmoon → 對應的 .html；/blog/ → blog/index.html
- /about.html → 308 轉址到 /about（Cloudflare 也是這樣）
- 不存在的網址 → 以 404.html 回應 HTTP 404
追蹤碼只在 us.uhealthfit.com 啟用，本機預覽不會把資料送進 GA4／GTM／Meta。
- /en/ 英文頁：模擬 functions/en/_middleware.js，設定 uh-ip-country cookie（預設 US-NY，可用環境變數 UH_GEO=US-WA 等改變；
  也可在網址加 ?uh-geo=US-WA）。不需要同意的地區不會出現 Cookie 同意列。
- /intl/ 海外頁：同樣模擬 functions/intl/_middleware.js；英國、歐盟、魁北克要先同意（測試用 ?uh-geo=GB、?uh-geo=CA-QC、?uh-geo=AU）。
"""
import os, sys, posixpath
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

DIST = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=DIST, **kw)

    def _exists(self, rel):
        return os.path.isfile(os.path.join(DIST, rel.lstrip('/')))

    def do_GET(self):
        u = urlsplit(self.path); path = posixpath.normpath(u.path) if u.path != '/' else '/'
        query = ('?' + u.query) if u.query else ''
        # .html 網址 → 308 到乾淨網址
        if path.endswith('/index.html') or path == '/index.html':
            return self._redirect(path[:-len('index.html')] + query)
        if path.endswith('.html') and path != '/404.html':
            return self._redirect(path[:-len('.html')] + query)
        if u.path.endswith('/') and path != '/': path += '/'
        if path.endswith('/'):
            if self._exists(path + 'index.html'):
                self.path = path + 'index.html' + query; return super().do_GET()
        elif self._exists(path) and not os.path.isdir(os.path.join(DIST, path.lstrip('/'))):
            self.path = path + query; return super().do_GET()
        elif self._exists(path + '.html'):
            self.path = path + '.html' + query; return super().do_GET()
        elif os.path.isdir(os.path.join(DIST, path.lstrip('/'))):
            return self._redirect(path + '/' + query)
        return self._not_found()

    def end_headers(self):
        # 模擬 Cloudflare Pages Function（functions/en/_middleware.js、functions/intl/_middleware.js）的地區 cookie
        if urlsplit(self.path).path.startswith(('/en', '/intl')) and 'uh-ip-country=' not in (self.headers.get('Cookie') or ''):
            self.send_header('Set-Cookie', f"uh-ip-country={os.environ.get('UH_GEO', 'US-NY')}; Path=/; Max-Age=86400; SameSite=Lax")
        super().end_headers()

    def _redirect(self, to):
        self.send_response(308); self.send_header('Location', to); self.end_headers()

    def _not_found(self):
        # Cloudflare Pages 會用最近的 404.html（/en/... 用 en/404.html，其餘用根目錄的 404.html）
        page = os.path.join(DIST, 'en', '404.html') if urlsplit(self.path).path.startswith('/en/') else os.path.join(DIST, '404.html')
        if not os.path.isfile(page): page = os.path.join(DIST, '404.html')
        if not os.path.isfile(page): return self.send_error(404)
        body = open(page, 'rb').read()
        self.send_response(404); self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get('PORT', 8766))
    print(f'serving {DIST} at http://localhost:{port}/  (clean URLs + 404.html, no tracking)')
    ThreadingHTTPServer(('', port), Handler).serve_forever()
