# -*- coding: utf-8 -*-
"""優健堂 UHealthFit × WiseQuest 靜態網站產生器 · NTD Digital 2026-10-19
位置：repo/build-src/build.py　執行：python3 build-src/build.py　→ 直接輸出到 repo 根目錄（GitHub Pages 的發布根）
改文案的地方：本檔的 SERIES / PRODUCTS / QUIZ / FAQS 資料區、posts/ 內的選購指南文章、src/style.css、src/main.js
"""
import json, os, re, sys, shutil, hashlib, datetime, posixpath, html as H
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
# CSS／JS 壓縮在 build-src/minify.py：去註解與不影響語意的空白（原始檔在 build-src/src/ 保持可讀）；
# JS 壓完會和原始碼逐一比對 token，不一致就退回只去註解與縮排的保守版本
if ROOT not in sys.path: sys.path.insert(0, ROOT)
from minify import min_css, min_js
def _src(path): return open(os.path.join(ROOT,'src',path),encoding='utf8').read()
CSS_OUT = min_css(_src('style.css')); JS_OUT = min_js(_src('main.js'))
# 依發佈內容產生版本號，加在 CSS／JS 網址後面：內容一改，瀏覽器就會重新下載，不會拿到舊快取
def _ver(text): return hashlib.md5(text.encode('utf8')).hexdigest()[:8]
CSS_VER = _ver(CSS_OUT); JS_VER = _ver(JS_OUT)
DIST = os.path.dirname(ROOT)  # repo 根目錄
SHOP = 'https://zh.uhealthfit.com/zh-hant-us'  # 強制美國市場（USD）；根路徑預設為 EUR 市場
SITE_URL = 'https://us.uhealthfit.com'  # 正式網域（Cloudflare Pages 自訂網域；uhealthfit-zh.pages.dev 為 Cloudflare 預設網址）
def page_url(path):
    # Cloudflare Pages 的乾淨網址：index.html → 資料夾網址（/、/blog/），其他 .html 去掉副檔名（會 308 轉址到這裡）
    if path.endswith('index.html'): path=path[:-len('index.html')]
    elif path.endswith('.html'): path=path[:-len('.html')]
    return f'{SITE_URL}/{path}'
PROD_HOST = SITE_URL.split('//',1)[1]  # 追蹤碼只在這個網域載入（localhost、pages.dev、github.io 不送資料）
BUILD_DATE = datetime.date.today().isoformat()
# sitemap 的 lastmod：記住每一頁上次內容變動的日期（build-src/lastmod.json，隨 repo 一起 commit）。
# 內容雜湊有變才更新日期；CSS／JS 的版本號、活動結束自動隱藏用的標記（PROMO_GUARD、data-off-src、vt-promo、data-promo-only）不算內容變動。
LASTMOD_FILE = os.path.join(ROOT,'lastmod.json')
try: LASTMOD = json.load(open(LASTMOD_FILE,encoding='utf8'))
except Exception: LASTMOD = {}
def _content_hash(content):
    content=re.sub(r'<script>if\(Date\.now\(\)>=\d+\)document\.documentElement\.classList\.add\("promo-over"\)</script>\n?','',content)
    content=re.sub(r' data-off-src="[^"]*"','',content).replace('class="tag vt-promo"','class=tag').replace(' data-promo-only','')
    return hashlib.md5(re.sub(r'\?v=[0-9a-f]{8}','',content).encode('utf8')).hexdigest()
def clean_links(content, path):
    # 站內連結一律輸出 Cloudflare 的乾淨網址（根路徑）：index.html → /dir/，其他 .html 去副檔名。
    # 模板與文章裡仍可寫 {rel}products/x.html、../quiz.html，輸出時統一改寫，避免每次點擊都先 308 轉址。
    base = posixpath.dirname(path)
    def fix(m):
        href = m.group(1)
        if re.match(r'^(https?:|mailto:|tel:|data:|//)', href): return m.group(0)
        mm = re.match(r'^([^#?]*)(.*)$', href); target, tail = mm.group(1), mm.group(2)
        full = target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join(base, target))
        if full.startswith('..'): return m.group(0)
        if full.endswith('index.html'): full = full[:-len('index.html')]
        elif full.endswith('.html'): full = full[:-len('.html')]
        return f'href="/{full}{tail}"'
    return re.sub(r'href="([^"]*?\.html(?:[#?][^"]*)?)"', fix, content)
IMG = 'https://uhealthfit.com'
LOGO = f'{IMG}/uhealthfit/uhealthfit_zh_logo.svg'  # 導覽列：優健堂（同 uhealthfit.com/zh-TW）
LOGO_WHITE = 'img/uhealthfit-logo-white.svg'  # 頁尾：UHealthFit 白色字標（同 zh.uhealthfit.com 商店頁首）
SHOP_CDN = 'https://zh.uhealthfit.com/cdn/shop'  # 官方商店（Shopify）素材：六大系列情境照、產品實拍
def shop_img(path, width=800):
    return f'{SHOP_CDN}/{path}&width={width}'
KLAVIYO_COMPANY = 'Xxa5rp'
KLAVIYO_LIST = 'TKC3Bu'
# 測驗結果頁的免費電子書（PDF 放在 repo 根目錄 downloads/；護眼結果送護眼指南，其餘送身體調養指南）
EBOOKS = {
  'eye-care': {'title':'螢幕族護眼自救指南','file':'downloads/wisequest-eye-care-guide.pdf'},
  'body-balance': {'title':'現代人身體調養指南','file':'downloads/wisequest-body-balance-guide.pdf'},
}
# Klaviyo 寄電子書的 Flow（觸發事件：Requested Quiz Ebook）上線前保持 False：測驗頁不承諾寄信，只提供下載連結。
# Flow 上線後改成 True 並重建，就會換回「寄到信箱」的說法。
EBOOK_EMAIL_FLOW_LIVE = True
TODAY = '2026-10-19'

def shop_url(handle):
    return f'{SHOP}/products/{quote(handle, safe="-")}'

# 官方商店各規格的 variant ID（取自 {商品頁網址}.js）。購買按鈕用 cart permalink（/cart/ID:1）直接進結帳，
# 不再先停在商店商品頁。鍵為商店 handle → 本站規格名稱（PRODUCTS 的 variants）；只有一個規格的商品用 'default'。
# 商店改規格或改 handle 時要同步更新，build 時會檢查每個規格都有對應的 ID。
VARIANT_IDS = {
 '草本冷敷眼貼-十天包裝-贈試用裝一袋-價值-5': {'兩晚體驗裝（12 片）':46750933549211,'1 盒 · 60 片':49743208087707,
     '3 盒 · 一個月組':49743208120475,'6 盒 · 兩個月組':49743208153243,'9 盒 · 三個月組':49743208186011,'default':49743208087707},
 '試用裝-2日份-wise-quest-草本冷敷眼貼': {'default':46750933549211},
 'wisquest-草本明目膠囊': {'1 瓶':48229412962459,'2 瓶':48229412995227,'3 瓶':48229413027995},
 'wisequest-草本舒緩修護眼霜': {'1 瓶':49970490343579,'2 瓶':49970490376347,'default':49970490343579},
 'wisequest-dentaforte': {'1 瓶':50061209796763,'2 瓶':50061209829531,'3 瓶':50061209862299,'3 瓶 + 送 1 瓶':50061209862299},
 'wisequest-calmoon': {'default':50061217661083},
 'wisequest-herbalflow': {'1 瓶':50062101872795,'2 瓶':50062101905563,'3 瓶':50062101938331},
 'wisequest-草本舒緩修護霜': {'default':48330158768283},
 'wisequest-草本淨顏霜': {'default':48331048747163},
 'wisequest-herbal-lifting-revitalizing-serum': {'1 瓶':50603288756379,'2 瓶 · 第 2 瓶半價':50603288789147,'default':50603288756379},  # 2026-12 商店換了新的 variant
 'wisequest-enerbalance': {'1 瓶':50006583705755,'2 瓶 · 第 2 瓶半價':50006583738523,'default':50006583705755},
}
def cart_url(handle, label='default'):
    vid=VARIANT_IDS.get(handle,{}).get(label)
    return f'{SHOP}/cart/{vid}:1' if vid else shop_url(handle)

# 官方商店的 Shopify 商品 ID 與商店上的基本品名（不含【活動字樣】），2026-12-02 取自 {商品頁網址}.js。
# 購物車送 GA4 電商事件時，item_id 用 shopify_ZZ_{商品ID}_{規格ID}、item_name 用商店品名，和商店自己送的 add_to_cart 一致，報表才合得起來。
# 商店重建商品（商品 ID 會變）時要同步更新；build 時會檢查每個可加入購物車的商品都有。
SHOPIFY_PRODUCTS = {
 '草本冷敷眼貼-十天包裝-贈試用裝一袋-價值-5': (8530311086235,'草本冷敷眼貼'),
 '試用裝-2日份-wise-quest-草本冷敷眼貼': (8546454667419,'試用裝（2日份）- Wise Quest 草本冷敷眼貼'),
 'wisquest-草本明目膠囊': (8959998754971,'Wisequest 草本明目膠囊'),
 'wisequest-草本舒緩修護眼霜': (8991044862107,'Wisequest 草本舒緩修護眼霜'),
 'wisequest-dentaforte': (9494072066203,'Wisequest 草本護齒膠囊'),
 'wisequest-calmoon': (9494074917019,'Wisequest 草本助眠膠囊'),
 'wisequest-herbalflow': (9494075310235,'Wisequest 草本通腹膠囊'),
 'wisequest-草本舒緩修護霜': (8991449514139,'Wisequest 草本舒緩修護霜'),
 'wisequest-草本淨顏霜': (8991600181403,'Wisequest 草本淨顏霜'),
 'wisequest-herbal-lifting-revitalizing-serum': (9485039075483,'Wisequest 草本煥顏提升精華液'),
 'wisequest-enerbalance': (9480387920027,'Wisequest 黑膏滋膠囊'),
}
# 免運門檻（美國，官方商店運送說明）：草本冷敷眼貼（含體驗裝）滿 $79、其他商品滿 $200；購物車依此顯示「還差多少免運」
FREE_SHIP = {'eye':79, 'other':200}
EYE_PATCH_SLUGS = ('eye-patches','eye-patches-trial')
# 產品頁規格下方的每晚成本（一般版；活動期間另見 PROMO['per_night']）。眼貼每晚 6 片、1 盒 60 片 = 10 晚
PER_NIGHT = {'eye-patches':'以每晚 6 片計算：1 盒約 $2.99／晚、3 盒約 $2.80、6 盒約 $2.70、9 盒約 $2.60。'}

# ───────────────────────────── 資料 ─────────────────────────────
SERIES = {
 'eye': dict(name='護眼保健', short='護眼', en='Eye Health', color='var(--c-eye)', organ='肝開竅於目',
   tag='外、內、日夜一次到位', h1='睡覺時，讓眼睛好好休息',
   lead='長時間盯螢幕的一天結束後，眼睛也需要自己的「下班時間」。眼貼負責睡前的外部舒緩、膠囊從內支持、眼霜負責白天——三件合稱「護眼三寶」。',
   situations=['每天盯螢幕超過 8 小時，到了下午眼睛就覺得乾澀、沒電','睡前還在滑手機，早上起來眼睛沒有休息到的感覺','葉黃素吃了一陣子，但長時間用眼後的疲勞感還在'],
   reframe=[('即時舒緩','眼藥水、熱敷眼罩負責「這一刻舒服一點」，它們很重要，但用完就結束。'),('夜間休息','睡著的六到八個小時，是眼睛最長的一段休息時間——冷敷眼貼在這段時間陪著它。'),('內在支持','中醫傳統認為「肝開竅於目」，七味東方養目草本從內支持眼睛的長期健康。')],
   products=['eye-patches','lumiview','eye-cream'], bundle='eye-care-trio', trial='eye-patches-trial',
   combo=('護眼三寶怎麼搭','睡前貼眼貼（外），每天兩次 LumiView（內），白天不方便貼眼貼時擦眼霜（日）。三個產品不是三個選擇，而是一天二十四小時的三個時段。'),
   faq=[('眼貼和蒸氣眼罩有什麼不同？','蒸氣眼罩是熱敷放鬆，十五分鐘結束；冷敷眼貼貼在眼周肌膚上，草本透過肌膚緩緩釋放，陪你度過整晚。兩者用途不同，可以依習慣選擇。'),('我已經在吃葉黃素，還需要嗎？','葉黃素補充的是視網膜相關的營養；長時間用眼後的乾澀疲勞感是另一個面向。兩者不衝突，是否同時使用建議先與醫師或藥師討論。'),('眼貼會進到眼睛裡嗎？','不會。眼貼貼在內眼角、外眼角與下眼瞼下方的肌膚上，不入眼；日本製造、不含防腐劑，過敏回報極少（依品牌內部客服紀錄）。首次使用前先做局部皮膚測試，孕婦請勿使用。')],
   photo=shop_img('collections/1_46cb0e74-a579-49cb-92db-27a44cc036be.jpg?v=1776886629',900), image=f'{IMG}/_optimized/concerns/eye-care-1200.avif', image_fallback=f'{IMG}/products/eye-patches/eye-patches-box-front.png'),
 'dental': dict(name='固齒健齦', short='固齒', en='Dental Health', color='var(--c-dental)', organ='腎主骨，齒為骨之餘',
   tag='刷牙之外的日常', h1='健康牙齦，穩固牙齒',
   lead='刷牙與牙線照顧的是看得見的表面。每天一次草本膠囊，從內在為牙齦與牙齒的日常健康多加一層支持——也是很多子女替爸媽準備的一份心意。',
   situations=['刷牙很認真，但還是想為牙齦的長期健康多做一點','爸媽年紀漸長，想替他們準備一份每天做得到的口腔保養','在「只有刷牙」與「大工程」之間，想找一個日常的中間選項'],
   reframe=[('表面清潔','牙膏、牙線、漱口水與洗牙負責看得見的表面，是每天不能少的基本功。'),('內在支持','中醫傳統認為「腎主骨，齒為骨之餘」——牙齒的穩固與整體的滋養有關，十味草本從這個角度出發。'),('長期管理','口腔健康是一輩子的事。每天隨餐一次、搭配定期牙科檢查，把保養變成習慣。')],
   products=['dentaforte'], bundle=None,
   combo=('怎麼開始','DentaForte 每天隨餐服用，不需要改變原有刷牙習慣；請持續定期牙科檢查，有任何口腔不適請先就醫。'),
   faq=[('這能取代看牙醫嗎？','不能。DentaForte 是膳食補充劑，不是藥品，也不能取代牙醫的檢查與處置。它的位置是「刷牙之外、看牙之間」的日常保養。'),('要吃多久？','草本日常養護是累積型的，建議規律使用，作為長期口腔保養的一部分；效果因人而異。'),('替長輩購買要注意什麼？','長輩若正在服藥或有慢性健康狀況，請先與醫師或藥師確認。全植物膠囊、隨餐服用，放在早餐旁最容易記得。')],
   photo=shop_img('collections/2_d6d295f9-6329-4973-aad6-05f2a9b122ca.jpg?v=1776886620',900), image=f'{IMG}/products/dentaforte/dentaforte-product-shot-wide.png', image_fallback=f'{IMG}/products/dentaforte/dentaforte-bottle-front.png'),
 'sleep': dict(name='睡眠健康', short='睡眠', en='Sleep Health', color='var(--c-sleep)', organ='心主神明',
   tag='不含褪黑素・配方溫和', h1='白天放鬆，夜裡好眠',
   lead='壓力大的日子，腦子到了晚上還停不下來。這個系列的原則很簡單：先安撫白天的壓力，支持身體原本的睡眠節律，不含褪黑素。',
   situations=['躺下了，腦子還在跑今天的待辦事項','想找不含褪黑素的選項，怕隔天昏沉','工作壓力大，希望夜晚能真正放鬆下來'],
   reframe=[('白天的壓力','中醫傳統認為「心主神明」——夜裡難以放鬆，常常是因為白天沒有「下線」。'),('草本安神','炒酸棗仁、合歡皮、茯神等七味草本，傳統上用於幫助安神放鬆，不含褪黑素。'),('日夜搭配','中午飯後與睡前各一次，先幫忙放下白天的緊繃，再支持夜裡的放鬆。')],
   products=['calmoon'], bundle=None,
   combo=('怎麼開始','Calmoon 建議中午飯後與晚飯後／睡前一小時各 3 粒。搭配睡前一小時放下手機、固定起床時間，效果更容易累積。'),
   faq=[('為什麼中午也要吃？','因為這個配方照顧的是「白天的壓力」。中午那一次幫忙放下上午的緊繃，晚上那一次支持自然入睡。'),('會不會隔天昏沉？','Calmoon 不含褪黑素，配方溫和。每個人的感受不同，建議先從建議用量開始觀察。'),('可以和其他助眠產品一起用嗎？','若正在使用任何助眠產品或藥物，請先與醫師或藥師討論，不要自行疊加。')],
   photo=shop_img('collections/Bedtime-Habits-scaled.jpg?v=1785620068',900), image=f'{IMG}/products/calmoon/calmoon-product-shot-wide.png', image_fallback=f'{IMG}/products/calmoon/calmoon-bottle-front.png'),
 'digestive': dict(name='腸胃舒暢', short='腸胃', en='Digestive Health', color='var(--c-digestive)', organ='脾主運化',
   tag='不含番瀉葉', h1='餐後輕盈，日常順暢',
   lead='外食、久坐之後，餐後常常覺得脹？以火麻仁為核心的六味草本，兼顧「潤」與「行氣」，溫和支持腸道的日常節律與餐後的輕盈感，不含番瀉葉。',
   situations=['久坐一整天、外食應酬後，肚子常常頂著一股氣','想找一個溫和、可以每天用的選項','希望餐後輕盈一點，日常更順暢'],
   reframe=[('潤','火麻仁、生地黃、當歸——傳統上用於潤養，讓腸道不乾澀。'),('行氣','萊菔子、厚朴——傳統上用於行氣消脹，中醫說「脾主運化」，通也要不脹。'),('養節律','每天兩次隨餐，不含番瀉葉；建議規律使用，效果因人而異。')],
   products=['herbalflow'], bundle=None,
   combo=('怎麼開始','HerbalFlow 每天 2 次、每次 3 粒隨餐。搭配每天固定時間如廁、多喝溫水、飯後散步十分鐘，更容易養成節律。'),
   faq=[('和益生菌衝突嗎？','益生菌照顧的是菌相，HerbalFlow 的思路是潤腸與行氣，兩者角度不同。是否同時使用請先與醫師或藥師討論。'),('可以每天吃嗎？','可以。HerbalFlow 是每天兩次隨餐的日常草本養護，不含番瀉葉；請依建議用量使用，效果因人而異。'),('什麼情況該去看醫師？','若有持續性的腹痛、體重明顯變化、排便型態突然改變或出血，請直接就醫，不要只依賴保健品。')],
   photo=shop_img('collections/Inside-1bloating.jpg?v=1785620047',900), image=f'{IMG}/products/herbalflow/herbalflow-product-shot-wide.png', image_fallback=f'{IMG}/products/herbalflow/herbalflow-bottle-front.png'),
 'skin': dict(name='肌膚健康', short='肌膚', en='Skin Health', color='var(--c-skin)', organ='肺主皮毛',
   tag='草本為核心・溫和到可以天天用', h1='舒緩、淨化、煥顏，一步一步來',
   lead='以東方草本為核心的肌膚保養，照顧三種常見膚況：乾燥敏感、容易出油長痘，以及看起來暗沉、疲倦。舒緩修護霜負責保濕與屏障、淨顏霜負責油脂平衡、煥顏提升精華液負責緊緻與光澤——溫和到可以天天用，美國製造。',
   situations=['換季時肌膚容易敏感、乾燥脫皮','油脂與屏障想一起照顧，不只是壓油','熬夜、壓力大，鏡子裡的自己看起來很累、暗沉'],
   reframe=[('屏障','肌膚反覆不穩定，往往是屏障沒有照顧好。保濕與屏障保養要一起做。'),('草本舒緩','蒲公英、紫草、積雪草等草本，傳統上用於舒緩；舒緩修護霜與淨顏霜成分全部公開，溫和到可以天天用。'),('支撐與光澤','人參、當歸、白芍、茯苓、積雪草 × 胜肽、神經醯胺 NP、透明質酸——幫助肌膚看起來更緊緻、更明亮。')],
   products=['soothing-cream','clarifying-cream','lifting-serum'], bundle=None,
   combo=('怎麼選','乾燥、換季敏感、曬後、蚊蟲叮咬後 → 草本舒緩修護霜；易出油、容易長痘的膚況 → 草本淨顏霜；看起來疲倦、想要緊緻與光澤 → 草本煥顏提升精華液（潔面後先擦精華，再接霜）。'),
   faq=[('這是藥品嗎？','不是。這是日常保養品，不是藥品；若醫師已為你開立外用藥，請依醫囑使用，不要自行替換。'),('小孩可以用嗎？','草本舒緩修護霜設計為全家可用。嬰幼兒或有特殊膚況者，使用前請先諮詢醫師，並先在小範圍測試。'),('淨顏霜會不會太乾？','淨顏霜的思路是「調理油脂＋支持屏障」，含維生素 C 衍生物；若覺得乾，可以只用於易出油部位，其他部位搭配舒緩修護霜。'),('精華液男生可以用嗎？','可以。男女適用，35 歲以上尤其合適；質地清爽，早晚潔面後使用。')],
   photo=shop_img('collections/3_e69c85a3-7756-4f7b-8d78-f189c2138e6d.jpg?v=1776886599',900), image=f'{IMG}/products/herbal-soothing-repair-cream/soothing-repair-cream-product-shot-wide.png', image_fallback=f'{IMG}/products/herbal-soothing-repair-cream/herbal-soothing-repair-cream-jar-front.png'),
 'vitality': dict(name='元氣活力', short='元氣', en='Energy & Vitality', color='var(--c-vitality)', organ='腎主藏精',
   tag='不含咖啡因與刺激物', h1='不含咖啡因的日常調養',
   lead='早上一杯，午餐後一杯，下午三點還想再來一杯？這個系列是想少喝一杯咖啡時的一個選擇：把傳統黑膏滋濃縮成膠囊，西洋參、黃芪、山藥等七味草本協同，支持日常的活力，不含咖啡因與刺激物。',
   situations=['每天靠咖啡撐著，想換一種更穩定的方式','熬夜、壓力大，總覺得元氣不足、容易累','想延續傳統膏方的滋養，又嫌膏狀不方便'],
   reframe=[('咖啡與滋養','咖啡與能量飲負責「這一刻撐住」；草本滋養的思路是支持身體日常的穩定狀態，兩者角度不同。'),('穩定活力','西洋參、黃芪、山藥等七味草本協同，不含咖啡因，支持日常的活力。'),('能持續的才算數','每天隨餐兩次，膠囊方便攜帶——溫和到可以一直吃，才是真正會留下來的保養。')],
   products=['enerbalance'], bundle=None,
   combo=('怎麼開始','EnerBalance 每天 2 次、每次 3 粒隨餐。孕婦、哺乳期、服藥中請先諮詢醫師。'),
   faq=[('EnerBalance 會像咖啡一樣讓人睡不著嗎？','EnerBalance 不含咖啡因與強刺激性成分，思路是日常滋養。每個人體質不同，建議隨餐服用並觀察。'),('黑膏滋是什麼？','黑膏滋是傳統的草本膏方；EnerBalance 把它濃縮成膠囊，更方便、更衛生、也更容易每天持續。'),('要吃多久？','草本日常養護是累積型的，建議規律使用；效果因人而異。')],
   photo='https://cdn.shopify.com/s/files/1/0676/4675/0818/files/c4001f0d-6d94-4413-9958-8a31fc2e4367.jpg?v=1786711467&width=900', image=f'{IMG}/products/enerbalance/enerbalance-product-shot-wide.png', image_fallback=f'{IMG}/products/enerbalance/enerbalance-bottle-front.png'),
}
SERIES_ORDER = ['eye','skin','dental','vitality','sleep','digestive']  # 與 uhealthfit.com 導覽列順序相同

PRODUCTS = {
 'eye-patches': dict(series='eye', name='WiseQuest 草本冷敷眼貼', en='Herbal Cooling Eye Patches', badge=('badge-star','明星產品'),
   hook='清涼、放鬆，睡飽的雙眼', desc='睡前貼在眼周，草本透過肌膚緩緩釋放，讓長時間用眼後的雙眼在夜裡好好休息。不入眼、不含防腐劑，日本製造。',
   long='一天盯著螢幕十個小時之後，眼睛需要的不只是「這一刻舒服一點」，而是一段真正的休息。草本冷敷眼貼貼在內眼角、外眼角與下眼瞼下方的肌膚上，菊花、決明子、石斛、當歸等九味草本，加上帶來清涼感的冰片與薄荷，透過肌膚緩緩釋放，在你睡著的時候陪著眼睛。',
   herbs='菊花、決明子、石斛、木賊草、葛根、黃耆、川芎、當歸、五味子（九味草本）＋冰片、薄荷（清涼成分）', actives='—（純草本配方）', made='日本製造', form='外用透皮冷敷眼貼', spec='1 盒 60 片（每晚 6 片，約 10 晚）；體驗裝 12 片（約兩晚）',
   usage='清潔眼周後，睡前貼於內眼角、外眼角與下眼瞼下方，建議每晚 6 片，約 30 分鐘或整晚；早上撕下。第一次使用可先從 2 片開始；白天可用 2–4 片做短暫放鬆。', caution='僅供外用；首次使用前先做局部皮膚測試；孕婦請勿使用；如有不適請停止使用。',
   price=29.90, price_note='1 盒 60 片 · 約 10 晚', handle='草本冷敷眼貼-十天包裝-贈試用裝一袋-價值-5',
   variants=[('兩晚體驗裝（12 片）','$6.00','先試再決定',False),('1 盒 · 60 片','$29.90','約 10 晚',False),('3 盒 · 一個月組','$84.00','推薦入門',True),('6 盒 · 兩個月組','$162.00','',False),('9 盒 · 三個月組','$234.00','單片成本最低',False)],
   trial_handle='試用裝-2日份-wise-quest-草本冷敷眼貼',
   yes=['每天盯螢幕超過 8 小時的上班族與學生','睡前習慣滑手機、想讓眼睛好好休息的人','想先用 $6 試兩晚再決定的人'], no=['孕婦','眼周肌膚有傷口或正在發炎者','對配方任一成分過敏者'],
   faq=[('會進到眼睛裡嗎？','不會。眼貼貼在眼周肌膚上，不入眼。日本製造、不含防腐劑，過敏回報極少（依品牌內部客服紀錄）。'),('白天可以用嗎？','可以。白天用 2–4 片做一次螢幕空檔的輕量護理；睡前再貼滿。白天不方便貼時，可以改用草本舒緩修護眼霜。'),('為什麼建議睡前使用？','因為這是最容易用滿完整配戴時間的時段：眼貼成為睡前放鬆的一部分，隔天早上再取下即可。白天也可以用，當作一段較短的清涼小歇。'),('剛貼上會泛淚嗎？','部分人剛貼上會泛淚，通常很快緩解，若持續不適請停用。'),('戴隱形眼鏡的人可以用嗎？','可以，請先取下隱形眼鏡再貼。通勤族、學生、長輩、整天看螢幕的人都適合，任何想為眼周留一段清涼、放鬆時光的人都可以使用。'),('可以和眼藥水一起用嗎？','可以，只要稍微錯開時間：建議點完眼藥水約 30 分鐘後再貼，讓眼藥水先吸收。正在使用醫師開立的眼藥，請先諮詢醫師。'),('會過敏嗎？','配方不含防腐劑、力求溫和，但任何草本成分都可能讓部分人的肌膚起反應。首次使用前，請先在前臂內側做 24 小時貼膚測試；肌膚容易敏感的人更應如此。'),('多久會有感覺？','多數人在使用時就能感受到清涼放鬆；整體的舒適感會隨著持續使用慢慢累積，效果因人而異。'),('體驗裝多少錢？','兩晚體驗裝 12 片 $6，是最低門檻的開始；實際金額與運費以官方商店結帳頁為準。')],
   image=shop_img('files/XXT36515.jpg?v=1781960251'), cross=['lumiview','eye-cream','eye-care-trio']),
 'eye-patches-trial': dict(series='eye', name='WiseQuest 草本冷敷眼貼・兩晚體驗裝', en='Herbal Cooling Eye Patches · 2-Night Trial', badge=('badge-star','$6 體驗'),
   hook='先用兩晚，再決定', desc='和正裝同一款日本製冷敷眼貼，一袋 12 片、約兩晚的用量。單獨訂購 $6 免運，每個家庭限購一份。',
   long='還沒用過草本眼貼，不確定自己喜不喜歡那種清涼感？體驗裝就是為這個準備的：和正裝同一款日本製冷敷眼貼，菊花、決明子、石斛、當歸等九味草本，加上帶來清涼感的冰片與薄荷，一袋 12 片，夠你在睡前用兩晚。先感受看看，再決定要不要入手正裝。',
   herbs='菊花、決明子、石斛、木賊草、葛根、黃耆、川芎、當歸、五味子（九味草本）＋冰片、薄荷（清涼成分）', actives='—（純草本配方）', made='日本製造', form='外用透皮冷敷眼貼', spec='每袋 12 片（每晚建議 6 片，約 2 晚）',
   usage='清潔眼周後，睡前貼於內眼角、外眼角與下眼瞼下方，建議每晚 6 片，約 30 分鐘或整晚；早上撕下。第一次使用可先從 2 片開始。', caution='僅供外用；首次使用前先在手臂內側做皮膚測試；孕婦請勿使用；如有不適請停止使用；開封後請放回袋內保存。',
   price=6, price_note='12 片 · 約 2 晚', handle='試用裝-2日份-wise-quest-草本冷敷眼貼', variants=None, trial_handle=None,
   buy_label='以 $6 體驗兩晚', ship_note='單獨訂購免運',
   yes=['第一次接觸草本眼貼、想先試試看的人','每天盯螢幕、想找一個睡前放鬆方式的人','想先確認自己喜不喜歡清涼感，再決定買正裝的人'], no=['孕婦','眼周肌膚有傷口或正在發炎者','對配方任一成分過敏者'],
   faq=[('體驗裝和正裝有什麼不同？','是同一款眼貼、同樣的配方，日本製造。體驗裝一袋 12 片，約兩晚的用量；正裝 1 盒 60 片，約 10 晚。'),
        ('有購買限制嗎？','每個家庭限購一份，且不與其他優惠券或促銷活動疊加。'),
        ('運費怎麼算？','單獨訂購體驗裝免運。和其他產品一起購買時，依標準運費計算（眼貼美國滿 $79 免運）。完成付款後在訂單確認頁加購的商品，會和體驗裝合併出貨。'),
        ('一晚要用幾片？','建議每晚 6 片，貼在內眼角、外眼角與下眼瞼下方。第一次使用可先從 2 片開始，並先在手臂內側做皮膚測試。'),
        ('用完之後呢？','喜歡的話，可以接著選 1 盒（60 片，約 10 晚）或 3 盒一個月組；不適合也沒關係，體驗裝是單次購買，沒有訂閱，也不用辦取消。')],
   image=shop_img('files/free-trial-package.jpg?v=1758563648'), cross=['eye-patches','eye-cream','lumiview']),
 'lumiview': dict(series='eye', name='LumiView 草本明目膠囊', en='Herbal Eye Support Capsules', badge=None,
   hook='由內支持眼睛的長期健康', desc='七種東方養目草本濃縮成膠囊，從營養與整體狀態支持眼睛；搭配眼貼，外內更完整。180 粒／約 1 個月。',
   long='中醫傳統認為「肝開竅於目、肝腎同源」——眼睛的狀態，與身體整體的滋養有關。LumiView 以枸杞、菊花、決明子、山藥、茯苓、當歸、黃芪七味傳統草本，從內在支持眼睛的長期健康，是護眼三寶裡負責「內」的那一件。',
   herbs='枸杞、菊花、決明子、山藥、茯苓、當歸、黃芪（七味）', actives='—（純草本複方）', made='美國製造', form='全植物膠囊（全素）', spec='180 粒／瓶 ≈ 1 個月',
   usage='每天 2 次、每次 3 粒，隨餐服用，作為長期眼部健康管理的一部分。', caution='孕婦、哺乳期、服藥中或有健康疑慮者，使用前請諮詢醫師。',
   price=119, price_note='180 粒 · 約 1 個月', handle='wisquest-草本明目膠囊',
   variants=[('1 瓶','$119','',True),('2 瓶','$226','',False),('3 瓶','$303','單瓶成本最低',False)], trial_handle=None,
   yes=['已經在用眼貼、想「內外一起」的人','長時間用眼、想從內在支持眼睛長期健康的人','偏好全素、成分公開的草本配方'], no=['孕婦與哺乳期（請先諮詢醫師）','正在服用處方藥者（請先諮詢醫師）','對配方任一成分過敏者'],
   faq=[('膠囊和眼貼可以一起用嗎？','可以，這也是最完整的搭配。膠囊每天從內在支持，眼貼在睡前提供外部的清涼舒緩；兩者路徑不同，並不衝突。'),('一天要吃多少？','早餐後 3 粒、晚餐後 3 粒，每天共 6 粒（約 3,000 mg），一瓶 180 粒約 30 天。請隨餐服用，不要空腹。進入長期維持階段後，有些人會改為每天一次、每次 3 粒。'),('可以和眼藥水一起用嗎？','可以。膠囊隨餐服用即可，和眼藥水沒有時間上的衝突；若同時貼眼貼，建議點完眼藥水約 30 分鐘後再貼。正在使用醫師開立的眼藥，請先諮詢醫師。'),('和葉黃素可以一起吃嗎？','兩者角度不同。是否同時使用請先與醫師或藥師討論。'),('服用前需要知道什麼？','膠囊採用食品級草本成分，於美國 GMP 工廠生產，並經第三方檢測。正在服用抗凝血藥物（如華法林）、孕期或哺乳期、已知對植物過敏者，請先諮詢醫師並核對成分表；未滿 18 歲、兩週內計畫進行眼部手術者不建議使用。'),('可以取代眼鏡或隱形眼鏡嗎？','不能。LumiView 不是視力矯正工具，而是日常的護眼補充品；需要配戴眼鏡的人仍然需要配戴，也請定期做眼科檢查。'),('需要一直吃嗎？','LumiView 是日常養護，建議規律使用；用量與使用時間可以依自己的狀況，和醫師或藥師討論調整。'),('素食者可以吃嗎？','可以。全植物膠囊，全素。')],
   image=shop_img('files/ChatGPT_Image_2026_3_29_12_19_42.png?v=1776262574'), cross=['eye-patches','eye-cream','eye-care-trio']),
 'eye-cream': dict(series='eye', name='草本舒緩修護眼霜', en='Herbal Soothing & Repair Eye Cream', badge=('badge-new','新品'),
   hook='看不見的眼貼，白天的眼周呵護', desc='3C 與花粉季節、不方便貼眼貼的時候，隨身為脆弱的眼周肌膚保濕與舒緩。無酒精、無人工香精、無合成色素。',
   long='白天在辦公室不方便貼眼貼，但眼周肌膚一樣需要照顧。這款眼霜以石斛、菊花、決明子、茯苓、當歸根與尤加利葉精油，為脆弱的眼周肌膚做日間的保濕與舒緩，是護眼三寶裡負責「日」的那一件。我們把它定位為護眼，而不是抗老。',
   herbs='石斛、菊花、決明子、茯苓、當歸根、尤加利葉精油', actives='無苯氧乙醇、無化學防腐劑、無人工香精、無合成色素、無酒精', made='原料研發日本・生產灌裝美國', form='外用眼霜', spec='20g / 0.7 oz',
   usage='早晚或白天用眼空檔，取米粒大小輕點眼周，由內向外輕輕按壓至吸收。', caution='僅供外用；避免直接接觸眼睛；開封後建議 6 個月內用完。',
   price=59, price_note='20g / 0.7 oz', handle='wisequest-草本舒緩修護眼霜',
   variants=[('1 瓶','$59','',True),('2 瓶','$112','',False)], trial_handle=None,  # 2026-12-02 商店把「2 瓶 · 第 2 瓶半價 $88.50」改為一般規格「2瓶」$112
   yes=['白天長時間用眼、想隨身照顧眼周的人','花粉季節眼周容易乾燥不適的人','搭配眼貼，想把日夜都顧到的人'], no=['眼周肌膚有傷口者','對精油類成分敏感者（先局部測試）'],
   faq=[('什麼時候擦？擦多少？','每晚入睡前擦在潔淨的肌膚上，白天用眼空檔也可以補擦。每隻眼取米粒大小，沿眼眶骨輕柔點拍，避開眼瞼與睫毛根部。'),('可以取代眼貼嗎？','它是白天的接力，不是取代。晚上有時間時仍建議使用眼貼。'),('會不會長脂肪粒？','質地設計為清爽型，每次用量米粒大小即可。若有疑慮請先小範圍測試。'),('男生可以用嗎？','可以，男女適用。'),('敏感肌可以用嗎？','可以，適合所有膚質，包括敏感肌；配方不含苯氧乙醇、化學防腐劑、人工香精、合成色素與酒精。首次使用仍建議先做局部測試。'),('擦了會刺眼嗎？','配方中的桉葉帶來清涼觸感。請只擦在眼周肌膚、避免直接接觸眼睛；若不慎入眼，請以清水沖洗。'),('一罐可以用多久？','20g，每次只需米粒大小；開封後建議 6 個月內用完。'),('在哪裡製造？','原料研發來自日本，在美國灌裝生產。')],
   image=shop_img('files/Untitled_design_3924dd0b-b2a7-4689-9fe5-931caa8ffc9a.jpg?v=1781959479'), cross=['eye-patches','lumiview','eye-care-trio']),
 'eye-care-trio': dict(series='eye', name='護眼三寶（眼貼＋LumiView＋眼霜）', en='Eye Care Trio', badge=('badge-star','招牌組合'), is_bundle=True,
   hook='外、內、日夜，一次到位', desc='睡前眼貼從外舒緩、白天眼霜接力、LumiView 從內支持——三個產品不是三個選擇，而是一天二十四小時的三個時段。',
   long='很多顧客從 $6 的眼貼體驗裝開始，用了一陣子之後問我們：「還能多做什麼？」護眼三寶就是答案——不是「買三樣更划算」的折扣語言，而是一套方案的三個部分：夜裡（眼貼）、白天（眼霜）、內在（膠囊）。',
   herbs='眼貼：菊花、決明子、石斛、木賊草、葛根、黃耆、川芎、當歸、五味子＋冰片、薄荷｜LumiView：枸杞、菊花、決明子、山藥、茯苓、當歸、黃芪｜眼霜：石斛、菊花、決明子、茯苓、當歸根', actives='詳見各單品頁', made='眼貼日本製造；膠囊與眼霜美國製造', form='外用眼貼＋全植物膠囊＋外用眼霜', spec='依組合頁選擇 1／2／3 個月方案',
   usage='睡前貼眼貼；每天 2 次各 3 粒 LumiView 隨餐；白天用眼空檔擦眼霜。', caution='孕婦請勿使用眼貼；服藥中請先諮詢醫師再使用膠囊。',
   price=None, price_note='組合價以官方商店護眼三寶頁為準', handle=None, page_url=f'{SHOP}/pages/%E8%AD%B7%E7%9C%BC%E4%B8%89%E5%AF%B6', variants=None, trial_handle='試用裝-2日份-wise-quest-草本冷敷眼貼',
   yes=['已經用過眼貼、想把護眼做完整的人','每天螢幕 10 小時以上、想一次把日夜都顧到的人','重視成分公開與長期習慣的人'], no=['還沒試過眼貼的人——建議先從 $6 體驗裝開始','孕婦與哺乳期（請先諮詢醫師）'],
   faq=[('一定要三樣一起用嗎？','不一定。可以從眼貼開始，再依需要加入膠囊或眼霜；三寶是為了想一次到位的人準備的。'),('膠囊和眼貼會衝突嗎？','不會。膠囊每天從內在支持，眼貼在睡前提供外部的清涼舒緩，眼霜則照顧白天；三者路徑不同，可以一起使用。'),('可以和眼藥水一起用嗎？','可以，只要稍微錯開時間：膠囊隨餐服用即可；眼貼建議在點完眼藥水約 30 分鐘後再貼。正在使用醫師開立的眼藥，請先諮詢醫師。'),('三個月方案適合誰？','已經用過一個月、確定適合自己習慣的人。單次購買，沒有訂閱。'),('有免運嗎？','美國地區眼貼訂單滿 $79、其他商品滿 $200 免運；組合訂單依結帳頁顯示為準。')],
   image=f'{IMG}/_optimized/concerns/eye-care-1200.avif', cross=['eye-patches','lumiview','eye-cream']),
 'dentaforte': dict(series='dental', name='DentaForte 草本護齒膠囊', en='Herbal Formula for Teeth & Gum Health', badge=None,
   hook='照顧牙刷到不了的地方', desc='十味傳統草本複方，搭配認真刷牙與定期牙科檢查，作為長期口腔健康管理的一部分。隨餐服用，不必改變原有習慣。',
   long='刷牙、牙線、洗牙負責看得見的表面——這些是每天不能少的基本功。DentaForte 從另一個角度出發：中醫傳統認為「腎主骨，齒為骨之餘」，十味草本從內在支持牙齦與牙齒的日常健康。它不是取代牙醫的東西，而是「刷牙之外、看牙之間」每天做得到的保養。',
   herbs='熟地黃、生地黃、山藥、丹參、五味子、野菊花、黃芪、茯苓、枸杞、菟絲子（十味）', actives='—（純草本複方）', made='美國 cGMP 製造', form='全植物膠囊（全素）', spec='180 粒／瓶 ≈ 1 個月',
   usage='每天 2 次、每次 3 粒，隨餐服用；搭配認真刷牙、牙線與定期牙科檢查。', caution='孕婦、哺乳期、服藥中或有慢性健康狀況者，使用前請諮詢醫師。有口腔不適請先就醫。',
   price=269, price_note='180 粒 · 約 1 個月', handle='wisequest-dentaforte',
   variants=[('1 瓶','$269','',True),('2 瓶','$511','',False),('3 瓶','$686','單瓶成本最低',False)], trial_handle=None,
   yes=['35–55 歲、想為牙齦長期健康多做一點的人','替父母準備日常口腔保養的子女','重視成分公開、美國製造的人'], no=['正在接受牙科治療者（請先詢問牙醫）','孕婦、哺乳期（請先諮詢醫師）','對配方任一成分過敏者'],
   faq=[('可以取代看牙醫嗎？','不能。這是膳食補充劑，不是藥品；請持續定期牙科檢查。'),('要吃多久？','草本日常養護是累積型的，建議規律使用，作為長期口腔保養的一部分；效果因人而異。'),('長輩吃方便嗎？','全植物膠囊、隨餐服用，放在早餐旁邊最容易記得，不需要家人在旁盯著。')],
   image=f'{IMG}/_optimized/products/dentaforte/dentaforte-product-shot-wide-1200.avif', cross=['herbalflow','calmoon','lumiview']),
 'calmoon': dict(series='sleep', name='Calmoon 草本助眠膠囊', en='Herbal Sleep Support Capsules', badge=None,
   hook='白天放鬆，夜裡好眠', desc='不含褪黑素的草本安神配方。午後與睡前各一次，先幫忙放下白天的緊繃，支持自然的睡眠節律。',
   long='夜裡難以放鬆，常常不是夜晚的問題，而是白天沒有「下線」。中醫傳統認為「心主神明」——Calmoon 以炒酸棗仁、合歡皮、茯神、百合、刺五加、丹參、夏枯草七味草本，先安撫白天的壓力，支持身體進入夜間的恢復狀態。不含褪黑素。',
   herbs='炒酸棗仁、合歡皮、茯神、百合、刺五加、丹參、夏枯草（七味）', actives='不含褪黑素；配方溫和', made='美國製造', form='全植物膠囊（全素）', spec='180 粒／瓶 ≈ 1 個月',
   usage='每天 2 次、每次 3 粒：中午飯後一次、晚飯後或睡前一小時一次。', caution='孕婦、哺乳期、服藥中（尤其是鎮靜或助眠類藥物）者，使用前請諮詢醫師。',
   price=139, price_note='180 粒 · 約 1 個月', handle='wisequest-calmoon', variants=None, trial_handle=None,
   yes=['壓力大、晚上腦子停不下來的上班族','想避開褪黑素、怕隔天昏沉的人','想從白天就開始放鬆、照顧夜裡睡眠的人'], no=['正在服用鎮靜或助眠類藥物者（請先諮詢醫師）','孕婦、哺乳期','對配方任一成分過敏者'],
   faq=[('一天要吃多少？','每天 2 次、每次 3 粒，每日共 6 粒（約 3,000 mg）：午餐隨餐一次、晚餐或睡前約一小時一次。建議規律使用；效果因人而異。'),('為什麼中午也要吃？','這個配方照顧的是白天的壓力。中午那一次幫忙放下上午的緊繃，晚上那一次支持自然入睡。'),('不含褪黑素，那它靠什麼？','靠傳統上用於安神放鬆的草本複方，思路是支持身體原本的節律，而不是外力「關機」。'),('多久會有感覺？','草本日常養護是累積型的，建議規律使用；效果因人而異。'),('早上醒來會昏沉嗎？','配方的目標是醒來清爽，而不是昏昏沉沉；不含褪黑素等激素。每個人體質不同，剛開始請先觀察自己的感受；服用後請勿駕駛或操作機械。'),('為什麼是七味複方？','中醫傳統講「君臣佐使」：炒酸棗仁、茯神、百合傳統上用於安神；合歡皮、夏枯草用於舒緩情緒；刺五加用於幫助身體因應日常壓力；丹參與刺五加則照顧白天的精神與專注。從睡眠、情緒、壓力幾個層次一起照顧。'),('正在服用其他藥物可以吃嗎？','正在服用抗凝血藥物（如華法林）、鎮靜或助眠類藥物、其他藥物，或有健康狀況者，使用前請先諮詢醫師。孕婦及哺乳期女性請勿使用。')],
   image=shop_img('files/ChatGPTImage2026_6_17_05_36_03.jpg?v=1782815977'), cross=['herbalflow','enerbalance','eye-patches']),
 'herbalflow': dict(series='digestive', name='HerbalFlow 草本通腹膠囊', en='Herbal Digestive Flow Capsules', badge=None,
   hook='餐後輕盈，日常順暢', desc='不含番瀉葉。以火麻仁為核心的六味草本複方，兼顧「潤」與「行氣」，溫和支持腸道的自然節律與餐後的輕盈感。',
   long='外食、久坐之後，餐後常常覺得脹？HerbalFlow 以火麻仁、萊菔子、厚朴、生地黃、當歸、馬齒莧六味草本，一邊潤養、一邊行氣，中醫傳統說「脾主運化」。不含番瀉葉，是溫和的日常養護，建議規律使用；效果因人而異。',
   herbs='火麻仁、萊菔子、厚朴、生地黃、當歸、馬齒莧（六味）', actives='不含番瀉葉', made='美國製造', form='全植物膠囊（全素）', spec='180 粒／瓶 ≈ 1 個月',
   usage='每天 2 次、每次 3 粒，隨餐或飯後服用；建議規律使用。', caution='孕婦、哺乳期、服藥中或有腸胃相關健康狀況者，使用前請諮詢醫師；有持續腹痛或出血請直接就醫。',
   price=139, price_note='180 粒 · 約 1 個月', handle='wisequest-herbalflow',
   variants=[('1 瓶','$139','',True),('2 瓶','$264','',False),('3 瓶','$354','單瓶成本最低',False)], trial_handle=None,
   yes=['久坐、外食應酬多的上班族','想找不含番瀉葉、溫和選項的人','想每天溫和照顧餐後感受的人'], no=['孕婦、哺乳期','有持續腹痛、出血等情況者（請先就醫）','對配方任一成分過敏者'],
   faq=[('可以每天吃嗎？','可以。HerbalFlow 是每天兩次隨餐的日常草本養護，不含番瀉葉；請依建議用量使用，效果因人而異。'),('和益生菌衝突嗎？','角度不同。是否同時使用請先與醫師或藥師討論。'),('多久會有感覺？','草本日常養護是累積型的，建議規律使用；效果因人而異。')],
   image=shop_img('files/26ffef70cacb47ecb0b0b1e2fc667031_3eb53544-8644-47c2-85e1-519efa90b88c.jpg?v=1782815981'), cross=['calmoon','dentaforte','enerbalance']),
 'soothing-cream': dict(series='skin', name='草本舒緩修護霜', en='Herbal Soothing & Repair Cream', badge=('badge-star','家庭必備'),
   hook='全家都能用的草本舒緩保濕霜', desc='七種草本＋透明質酸、維生素 E，為乾燥脫皮、換季敏感、曬後與蚊蟲叮咬後的肌膚舒緩保濕、強韌屏障。全身可用，早晚各一次。',
   long='一罐放在家裡、全家都用得到的霜：乾燥脫皮時、換季肌膚敏感時、曬後、蚊蟲叮咬後。蒲公英、紫草、白芷、積雪草、苦參、尤加利、薄荷七種草本，加上透明質酸、維生素 E 與維生素 C 衍生物，做的是舒緩、保濕與屏障保養——成分全部公開，溫和到可以天天用。',
   herbs='蒲公英、紫草、白芷、積雪草、苦參、尤加利、薄荷（七種）', actives='透明質酸、維生素 E、維生素 C 衍生物', made='美國製造', form='外用霜', spec='全身可用',
   usage='每天 2 次，取適量塗抹於需要保養的部位；首次使用先在小範圍局部測試。', caution='僅供外用；避開眼睛與傷口；若醫師已開立外用藥，請依醫囑使用，不要自行替換。',
   price=69, price_note='外用霜 · 全家可用', handle='wisequest-草本舒緩修護霜', variants=None, trial_handle=None,
   yes=['換季時肌膚容易敏感、乾燥脫皮的人','想找一罐全家可用的草本舒緩保濕霜','曬後、蚊蟲叮咬後需要舒緩保濕的人'], no=['對配方任一成分（含精油類）過敏者','有開放性傷口的部位'],
   faq=[('什麼時候用？用多少？','早晚各一次，在潔面、化妝水或精華液之後使用；取約豌豆大小，輕柔按壓於需要的部位。夜晚可以塗稍厚一層，早上醒來肌膚感覺更平靜、舒適。'),('小孩可以用嗎？','設計為全家可用；嬰幼兒或特殊膚況者請先諮詢醫師並先小範圍測試。'),('可以擦臉嗎？','可以，全身可用；臉部建議先局部測試。'),('和淨顏霜怎麼分？','乾燥、敏感、曬後 → 舒緩修護霜；易出油、容易長痘 → 淨顏霜。可依部位分開使用。'),('可以當妝前保養嗎？','可以。早晨潔面後使用，尤加利與薄荷帶來清涼觸感，吸收後可以接著上底妝。'),('除了臉，身體哪裡可以用？','手肘、膝蓋、乾燥的雙手，任何覺得乾燥、緊繃的部位都可以；換季、曬後或戶外活動後，也可以用來帶來清涼與舒適。'),('一罐可以用多久？','30g 一罐，早晚使用約 60 天。'),('第一次使用要注意什麼？','先在前臂內側做 24 小時皮膚測試；僅供外用，避開眼睛與傷口。這是日常保養品，不是藥品；若醫師已開立外用藥，請依醫囑使用。')],
   image=shop_img('files/PicCopilot_image2.jpg?v=1776249690'), cross=['clarifying-cream','eye-cream','lifting-serum']),
 'clarifying-cream': dict(series='skin', name='草本淨顏霜', en='Herbal Clarifying Cream', badge=None,
   hook='為易長痘肌膚精選的草本', desc='溫和調理油脂、支持肌膚屏障，讓膚況看起來更勻淨、更安定。搭配清淡飲食與規律作息，一起把肌膚帶回平衡。',
   long='容易出油、容易長痘的膚況，往往一邊壓油、一邊屏障又變得脆弱。草本淨顏霜以蒲公英、金銀花、丹參、黨參、紫草根油，搭配維生素 C 衍生物與視黃醇棕櫚酸酯，一邊調理油脂、一邊支持屏障，讓膚況看起來更勻淨、更安定。',
   herbs='蒲公英、金銀花、丹參、黨參、紫草根油', actives='維生素 C 衍生物、視黃醇棕櫚酸酯', made='美國製造', form='外用霜', spec='臉部日常保養',
   usage='潔面後取適量塗抹於易出油部位，早晚各一次；搭配清淡飲食、忌辛辣油膩。', caution='僅供外用；首次使用先局部測試；若同時使用高濃度 A 醇類產品請留意耐受；大面積或疼痛硬塊請就醫。',
   price=69, price_note='外用霜', handle='wisequest-草本淨顏霜', variants=None, trial_handle=None,
   yes=['容易出油、容易長痘的膚況','想一起照顧油脂與屏障的人','偏好草本、溫和日常保養的人'], no=['對配方任一成分過敏者','大面積或反覆疼痛硬塊者（請先看皮膚科醫師）'],
   faq=[('適合什麼樣的肌膚？','油性、容易泛油光：幫助平衡表面油脂的外觀，同時照顧肌膚屏障。混合性：T 字部位油亮、兩頰卻緊繃的人，可以只擦在易出油的部位。容易泛紅、敏感：以草本為主、質地溫和，首次使用請先做局部測試。'),('什麼時候用？用多少？','早晚各一次，在潔面、化妝水或精華液之後使用；取約豌豆大小，均勻塗抹全臉（避開眼周），或只擦在易出油的部位。'),('擦了會不會覺得乾、緊繃？','草本淨顏複方的思路是平衡表面油脂的外觀，同時以植物來源的保濕成分支持屏障，不追求強力潔淨的緊繃感。若覺得乾，可以只擦在易出油部位，其他部位搭配舒緩修護霜。'),('多久能看到變化？','日常保養是累積型的，建議早晚規律使用，並搭配作息與飲食；效果因人而異。'),('可以全臉用嗎？','可以，也可以只用於易出油部位，其他部位搭配舒緩修護霜。'),('白天用需要防曬嗎？','建議白天搭配防曬，這是所有臉部保養的基本。'),('一罐可以用多久？','30g 一罐，早晚使用約 60 天。'),('第一次使用要注意什麼？','先在前臂內側做 24 小時皮膚測試；僅供外用。若同時使用高濃度 A 醇或酸類產品，建議錯開使用，並留意肌膚的耐受。')],
   image=shop_img('files/Untitled_design_c0b7bac5-b45b-48f9-bb62-96d6d17052a5.jpg?v=1781960121'), cross=['soothing-cream','lifting-serum','eye-cream']),
 'lifting-serum': dict(series='skin', name='草本煥顏提升精華液', en='Herbal Lifting & Revitalizing Serum', badge=('badge-star','精選'),
   hook='更緊緻、更有光澤的肌膚', desc='五種東方草本 × 胜肽、神經醯胺 NP、透明質酸，日復一日幫助肌膚看起來更緊緻、更明亮。男女適用，35 歲以上尤其合適。',
   long='你要的不是變年輕，是不要看起來很累。人參、當歸、白芍、茯苓、積雪草五種東方草本，加上胜肽、神經醯胺 NP 與透明質酸，從支撐、屏障、保濕多個面向，幫助肌膚看起來更緊緻、更有光澤——溫和到可以一直用，能持續的才是會留下來的保養。',
   herbs='人參、當歸、白芍、茯苓、積雪草（五種）', actives='胜肽、神經醯胺 NP、透明質酸', made='美國製造', form='外用精華液', spec='早晚使用',
   usage='潔面後、面霜之前取 2–3 滴，輕柔按壓於臉部與頸部至吸收，早晚各一次。', caution='僅供外用；首次使用先局部測試；白天建議搭配防曬。',
   price=189, price_note='精華液', handle='wisequest-herbal-lifting-revitalizing-serum', variants=None, trial_handle=None,
   yes=['35 歲以上、熬夜壓力大、不想看起來很累的人','想找溫和、能長期持續的初老保養','男女皆適用'], no=['對配方任一成分過敏者','肌膚有傷口或正在發炎的部位'],
   faq=[('怎麼用？用量多少？','早晚潔面後、面霜之前使用；取 2–3 滴，輕柔按壓於臉部與頸部至吸收。首次使用請先在前臂內側做 24 小時皮膚測試。'),('適合什麼樣的肌膚狀態？','開始注意到眼周、嘴角或額頭的細紋，熬夜、忙碌後膚色看起來暗沉疲憊，或覺得肌膚不如以前緊緻、上妝不太服貼的人。敏感肌也可以使用，首次請先做局部測試。'),('和 A 醇類精華比呢？','各有定位。這款走東方草本 × 胜肽的溫和路線，適合想長期持續使用的人。'),('多久有感？','光澤感通常先出現，緊緻感需要更長時間累積；效果因人而異。'),('可以和眼霜一起用嗎？','可以。眼周建議用草本舒緩修護眼霜，全臉用精華液。'),('配方的重點成分是什麼？','我們不追求二十種成分的微量堆砌，重點放在四組主要成分：人參讓膚色看起來更有活力、積雪草舒緩、胜肽複合物幫助肌膚看起來更緊緻、神經醯胺 NP ＋透明質酸鎖住水分；再搭配當歸、白芍、茯苓等東方草本。'),('一瓶可以用多久？','30ml 一瓶，早晚使用約 60 天。'),('懷孕或哺乳期可以用嗎？','懷孕或哺乳期間，使用前請先諮詢醫師。')],
   image=shop_img('files/1_9cefe0d6-9848-412c-98c1-462e0c23660b.png?v=1782816030'), cross=['eye-cream','soothing-cream','enerbalance']),
 'enerbalance': dict(series='vitality', name='EnerBalance 黑膏滋膠囊', en='Herbal Vitality Capsules', badge=('badge-new','現貨'),
   hook='不含咖啡因，日日滋養', desc='傳統黑膏滋濃縮成膠囊。七味草本協同配方，支持穩定、持續的日常活力；不含咖啡因與強刺激性成分，無麩質、無添加糖。',
   long='早上一杯，午餐後一杯，下午三點還想再來一杯？EnerBalance 把傳統黑膏滋濃縮成膠囊：西洋參、黃芪、山藥、當歸、陳皮、菊花、玉米鬚七味草本協同，中醫傳統認為可用於日常調養，支持穩定、持續的活力。不含咖啡因，無麩質、無添加糖。',
   herbs='西洋參、黃芪、山藥、當歸、陳皮、菊花、玉米鬚（七味）', actives='不含咖啡因與強刺激性成分；無麩質、無添加糖', made='美國製造', form='全植物膠囊', spec='180 粒／瓶 ≈ 1 個月',
   usage='成人每天 2 次、每次 3 粒，建議隨餐服用。', caution='孕婦、哺乳期、服藥中或有慢性健康狀況者，使用前請諮詢醫師。',
   price=159, price_note='180 粒 · 約 1 個月', handle='wisequest-enerbalance',
   variants=None, trial_handle=None,  # 2026-12 商店只剩 1 瓶與 2 瓶（第 2 瓶半價，活動品），3 瓶已下架
   yes=['工作壓力大、常覺得精力不足的成年人','想少喝一杯咖啡的人','重視天然草本日常調養的人'], no=['孕婦、哺乳期','正在服用處方藥者（請先諮詢醫師）','18 歲以下'],
   faq=[('會像咖啡一樣讓人睡不著嗎？','不含咖啡因與強刺激性成分，思路是日常滋養；建議隨餐服用並觀察。'),('黑膏滋是什麼？','傳統的草本膏方，EnerBalance 把它濃縮成膠囊，更方便、更衛生。'),('和傳統黑膏滋有什麼不同？','膏滋是把草本反覆煎煮、去渣濃縮成膏的傳統工藝，開罐後要長期存放、反覆挖取。EnerBalance 保留同樣的七味配方，濃縮進獨立膠囊：每份劑量標準化、常溫保存、方便攜帶，也不用冰糖或蜂蜜收膏。'),('一天要吃多少？','成人每天 2 次、每次 3 粒，每日共 6 粒（約 3,000 mg），建議隨餐服用；一瓶 180 粒共 60 份，約 30 天。'),('現在的價格是多少？','商店目前 1 瓶 $159；限時活動請見頁面上方的優惠說明。實際金額以官方商店結帳頁顯示為準。'),('適合哪些人？','經常熬夜、工作節奏緊湊的上班族，運動後想多一份日常滋養的人，希望日常溫補的中老年人，以及想減少咖啡因、改用草本支持活力的人。'),('體質偏寒或腸胃比較弱，適合嗎？','中醫傳統認為西洋參性偏涼，單用不一定適合每種體質；EnerBalance 以西洋參搭配性溫的黃芪，再加入山藥、陳皮等健脾草本平衡，設計為較多人都能日常食用的複方。仍不確定時，請先諮詢醫師或中醫師。'),('哪些人不適合？','孕婦及哺乳期女性請勿使用；18 歲以下、正在服用抗凝血藥物（如華法林）或其他藥物、有健康狀況或正在接受醫療照護者，使用前請先諮詢醫師。瓶口封膜破損請勿使用。')],
   image=f'{IMG}/_optimized/products/enerbalance/enerbalance-product-shot-wide-1200.avif', cross=['calmoon','herbalflow','lifting-serum']),
}
PRODUCT_ORDER = ['eye-patches','lumiview','eye-cream','eye-care-trio','dentaforte','calmoon','herbalflow','soothing-cream','clarifying-cream','lifting-serum','enerbalance']
PRODUCT_PAGES = PRODUCT_ORDER + ['eye-patches-trial']  # 體驗裝有自己的產品頁，但不算進「N 款產品」

# 部落格
POSTS = []
for fn in sorted(os.listdir(os.path.join(ROOT,'posts'))):
    s = open(os.path.join(ROOT,'posts',fn),encoding='utf8').read()
    meta, body = s.split('---END-META---',1)
    m = json.loads(meta.strip()); m['body'] = body.strip(); POSTS.append(m)
POST_BY_SLUG = {p['slug']:p for p in POSTS}
# 改過網址的文章（舊 slug → 新 slug），build 時寫進 _redirects 做 301 轉址。2026-11-27 感恩節三篇改為聖誕新年版
POST_REDIRECTS = [('thanksgiving-gift-for-parents-herbal','holiday-gift-for-parents-herbal'),
                  ('thanksgiving-parents-supplement-schedule','holiday-parents-supplement-schedule'),
                  ('thanksgiving-feast-bloating-care','holiday-feast-bloating-care')]
POST_ORDER = ['holiday-gift-parents-gum-care', 'serum-second-half-price-gift-guide', 'dentaforte-which-pack-holiday-offer', 'holiday-gift-for-parents-herbal', 'holiday-parents-supplement-schedule', 'holiday-feast-bloating-care', 'eye-patch-vs-steam-mask-vs-eye-drops', 'beyond-lutein-eye-care', 'eye-patch-how-to-use-guide', 'eye-care-gift-for-parents', 'eye-patch-ingredients-explained', 'eye-patch-herb-research-how-to-read', 'eye-cream-buying-guide', 'eye-patch-which-pack-to-buy', 'contact-lens-eye-drops-eye-patch-guide', 'cassia-chrysanthemum-goji-tea-or-capsule', 'dendrobium-shihu-eye-cream-herb', 'melatonin-free-sleep-aid-guide', 'stress-daytime-relax-night-sleep', 'suanzaoren-calming-herbs-explained', 'gentle-digestive-support-no-senna', 'bloating-after-sitting-herbal-flow', 'gum-care-supplement-for-parents', 'brushing-plus-herbal-support', 'dentaforte-ten-herbs-explained', 'steroid-free-soothing-cream-guide', 'acne-prone-skin-herbal-cream-guide', 'herbal-skincare-which-cream-and-order', 'anti-fatigue-look-serum-guide', 'nasolabial-lines-serum-guide', 'peptide-ceramide-hyaluronic-serum-guide', 'caffeine-free-energy-herbal-guide', 'winter-tonic-herbal-guide', 'gaozi-paste-vs-capsule', 'american-ginseng-vs-ginseng', 'astragalus-huangqi-guide', 'american-ginseng-cold-constitution', 'poria-chinese-yam-everyday-herbs', 'herbal-supplement-safety-checklist']
POSTS = [POST_BY_SLUG[s] for s in POST_ORDER]
def series_guide(k):
    """系列的代表指南：該系列第一篇非季節性文章（meta 有 seasonal 的送禮／優惠文不當入口）。"""
    ps=[p for p in POSTS if p['series']==k]
    return next((p for p in ps if not p.get('seasonal')), ps[0])
POST_GENERAL = dict(name='日常保健', short='日常保健', photo=None)  # 文章 series='general'：適用全系列

def pseries(p):
    return POST_GENERAL if p['series']=='general' else SERIES[p['series']]

# ───────────────────────────── 共用片段 ─────────────────────────────
def esc(s): return H.escape(s, quote=True)

def buy_url(p, slug):
    # 不能加入購物車的商品（組合、補貨中）在卡片等處的連結：組合頁或官方商店商品頁；能加入的商品改用 add_btn()
    if p.get('page_url'): return p['page_url']
    return shop_url(p['handle'])

def pdp_buy_url(p, slug):
    # 本站產品頁的購買按鈕：直接進結帳（cart permalink），預設帶入推薦規格；訪客在頁面上換規格時由 main.js 換連結
    if p.get('page_url'): return p['page_url']
    if p.get('oos'): return shop_url(p['handle'])  # 補貨中：留在商品頁看庫存
    if p.get('variants'):
        best=[n for n,pr,t,b in p['variants'] if b] or [p['variants'][0][0]]
        return cart_url(p['handle'], best[0])
    return cart_url(p['handle'])

def price_str(p, with_compare=False):
    if p['price'] is None: return '組合價'
    v = p['price']; base = f'${v:,.2f}' if v != int(v) else f'${int(v)}'
    if with_compare and p.get('compare'):
        c = p['compare']; cs = f'${c:,.2f}' if c != int(c) else f'${int(c)}'
        return f'{base} <s style="color:var(--ink-3);font-weight:600;font-size:.7em;margin-left:6px">{cs}</s>'
    return base


# ───── 產品頁「主題花體字」橫幅：取自 uhealthfit.com/zh-TW 首頁輪播（花體字 SVG、簡介、底色）─────
SLIDES = {
 'eye-patches':      dict(svg='eye-patches',         bg='#D9E2EE', headline='清涼 放鬆／睡飽的雙眼',        intro='日本製冷敷眼貼——休息時貼上，給盯了一整天螢幕的雙眼一份草本呵護。', shot='eye-patches/eye-patches-box-front', avif=False),  # 此圖的 avif 版本沒有透明背景，只用 PNG
 'lumiview':         dict(svg='herbalflow-capsules', bg='#D6DEC7', headline='草本濃縮進膠囊／搭配眼貼更完整', intro='七味東方養目草本濃縮成膠囊，從內在支持眼睛的長期健康；搭配眼貼，外內更完整。', shot='lumiview/lumiview-product-shot-wide'),
 'eye-cream':        dict(svg='eye-patches-3c',      bg='#F8F2E8', headline='看不見的眼貼／3C 花粉 全呵護',   intro='為脆弱眼周設計的植萃眼霜——不便使用眼貼時的隨身養護。', shot='herbal-soothing-repair-eye-cream/eye-cream-product-shot-wide'),
 'dentaforte':       dict(svg='dentaforte',          bg='#F2DCB4', headline='健康牙齦／穩固牙齒',            intro='每日草本膠囊，由內支持牙齦與牙齒——照顧牙刷到不了的深處。', shot='dentaforte/dentaforte-product-shot-wide'),
 'calmoon':          dict(svg='calmoon',             bg='#C8D9F3', headline='白天放鬆／夜裡好眠',            intro='草本安神配方——睡前慢慢放鬆，自然入睡。', shot='calmoon/calmoon-product-shot-wide'),
 'herbalflow':       dict(svg='herbalflow',          bg='#E4EBDD', headline='餐後輕盈／日常順暢', title_text=True, intro='以火麻仁為核心的草本複方，溫和支持腸道的日常節律。', shot='herbalflow/herbalflow-product-shot-wide'),
 'soothing-cream':   dict(svg='calming',             bg='#F2DDC6', headline='鎮靜 舒適／更柔軟的肌膚',        intro='不含刺激性活性成分的植萃修護，為乾燥與壓力肌帶來每日的溫和呵護。', shot='herbal-soothing-repair-cream/soothing-repair-cream-product-shot-wide'),
 'clarifying-cream': dict(svg='clarifying-cream',    bg='#F6E9D9', headline='為易長痘肌膚／精選的草本',      intro='溫和淨顏的植萃面霜，讓膚色看起來更勻淨、更安定。', shot='herbal-clarifying-cream/clarifying-cream-product-shot-wide'),
 'lifting-serum':    dict(svg='lifting-serum',       bg='#D3CFAD', headline='更緊緻 更亮澤／更年輕的肌膚',    intro='高濃度植萃精華，日復一日，見證肌膚的提升與煥亮。', shot='herbal-lifting-revitalizing-serum/lifting-serum-product-shot-wide'),
 'enerbalance':      dict(svg='enerbalance',         bg='#ECE4D4', headline='不含咖啡因／日日滋養', title_text=True, intro='想少喝一杯咖啡時，一個不含咖啡因的日常選擇。', shot='enerbalance/enerbalance-bottle-open-capsules', avif=False, local='enerbalance-banner-1600.jpg'),
}
def series_hero(k, rel):
    """系列頁頁首輪播：同 uhealthfit.com/zh-TW 首頁 slides——滿版、左文右圖、自動切換。
    第一張是系列介紹（含 h1），後面每個產品一張（花體字標題）。"""
    s=SERIES[k]; guide=series_guide(k)['slug']
    slides=[f'''<article class="slide slide-intro" aria-label="{esc(s['name'])}">
    <div class="wrap slide-inner">
      <div class="slide-text"><div class="crumbs"><a href="{rel}index.html">首頁</a><span>›</span><a href="{rel}series/index.html">六大系列</a><span>›</span><span>{s['name']}</span></div>
        <span class="series-tag s-{k}"><span class="dot"></span>{s['name']} · {esc(s['tag'])}</span>
        <h1>{esc(s['h1'])}</h1><p class="lead">{esc(s['lead'])}</p>
        <div class="hero-cta"><a class="btn btn-primary" href="#products">看這個系列的產品</a><a class="btn btn-ghost" href="{rel}blog/{guide}.html">先讀選購指南</a></div>
        <ul class="hero-trust"><li>{esc(s['organ'])}（中醫傳統觀點）</li><li>成分全部公開</li><li>效果因人而異，誠實交代時間</li></ul></div>
      <div class="slide-photo">{series_img(k, s['name'])} width="900" height="900" fetchpriority="high"></div>
    </div>
  </article>''']
    for slug in s['products']:
        sl=SLIDES.get(slug); p=PRODUCTS[slug]
        if not sl: continue
        avif='' if sl.get('avif') is False else f'<source srcset="{IMG}/_optimized/products/{sl["shot"]}-1200.avif" type="image/avif">'
        slides.append(f'''<article class="slide" style="--slide-bg:{sl['bg']}" aria-label="{esc(p['name'])}">
    <div class="wrap slide-inner">
      <div class="slide-text">
        <div class="slide-name">WISEQUEST {esc(p['name'].replace('WiseQuest ',''))}</div>
        {f'<p class="slide-title slide-title-text">{"<br>".join(esc(x) for x in sl["headline"].split("／"))}</p>' if sl.get('title_text') else f'<img class="slide-title" src="{IMG}/home/hero-title-{sl["svg"]}-zh-hant.svg" alt="{esc(sl["headline"])}" loading="lazy">'}
        <p class="slide-intro-text">{esc(sl['intro'])}</p>
        <p class="slide-herbs">主要成分：{esc(p['herbs'])}</p>
        <div class="hero-cta">{add_btn(slug,'加入購物車','btn btn-primary',src='hero',alt_label='立即選購')}<a class="btn btn-ghost" href="{rel}products/{slug}.html">了解產品</a></div>
      </div>
      <div class="slide-pic">{f'<img class="slide-banner" src="{rel}img/{sl["local"]}" alt="{esc(p["name"])}" loading="lazy">' if sl.get('local') else f'<picture>{avif}<img src="{IMG}/products/{sl["shot"]}.png" alt="{esc(p["name"])}" loading="lazy"></picture>'}</div>
    </div>
  </article>''')
    cur_attr=' aria-current="true"'
    dots=''.join(f'<button type="button" aria-label="前往第 {i+1} 張"{cur_attr if i==0 else ""}></button>' for i in range(len(slides)))
    return f'''<section class="slides" aria-roledescription="carousel" aria-label="{esc(s['name'])}">
  <div class="slides-track">{''.join(slides)}</div>
  <button type="button" class="slides-prev" aria-label="上一張">‹</button><button type="button" class="slides-next" aria-label="下一張">›</button>
  <div class="slides-dots">{dots}</div>
</section>
'''


# ───── 買家評價與示範影片：依《見證與 KOL 影片合規盤點》（2026-10-21）只收 A 類「可用、原文照登」 ─────
# 規則：原文照登（簡體字不改繁體）；負評必須一併公開（FTC 16 CFR 465）；不收 B 類（待補真人證明／本人同意）與 C 類（下架）；
#       不收品牌或代理商人員撰寫的評價（B9 待確認，暫不收）。資料擷取自兩個官方商店的 Judge.me 評價，2026-10-22。
UH_EYE_PATCHES = 'https://uhealthfit.com/zh-TW/products/wisequest-eye-patches'
UH_EYE_CREAM = 'https://uhealthfit.com/zh-TW/products/wisequest-herbal-soothing-repair-eye-cream'
REVIEWS = {
 'eye-patches': [
  dict(author='nancy', verified=True, date='2026-10-09', rating=4, text='眼貼感覺很好，只是運輸時間太長了', item='草本冷敷眼貼', src='官方網站', url=UH_EYE_PATCHES),
  dict(author='Yin Z.', verified=True, date='2026-10-05', rating=5, text='很好的產品，用在穴位上即可', item='草本冷敷眼貼', src='官方網站', url=UH_EYE_PATCHES),
  dict(author='Ming Yao', verified=True, date='2026-02-17', rating=5, text='体验很好，清凉润眼，有rosemary的感觉。', item='草本冷敷眼貼', src='官方商店', url='SHOP:eye-patches'),
  dict(author='QING Liang', verified=True, date='2026-02-16', rating=5, text='感覺很好', item='兩晚體驗裝', src='官方商店', url='SHOP_TRIAL:eye-patches'),
  dict(author='刘宏庆 刘', verified=True, date='2026-02-05', rating=1, text='还好效不明显', item='草本冷敷眼貼', src='官方商店', url='SHOP:eye-patches'),
  dict(author='心敏 羅', verified=True, date='2026-02-01', rating=1, text='不知是否有任何問題，拆開信封袋內空無一物，並沒有任何東西可以試用的。', item='兩晚體驗裝', src='官方商店', url='SHOP_TRIAL:eye-patches'),
  dict(author='力工 谭', verified=True, date='2025-12-31', rating=5, text='很好', item='草本冷敷眼貼', src='官方商店', url='SHOP:eye-patches'),
  dict(author='A.W.', verified=True, date='2025-11-18', rating=5, text='good', item='兩晚體驗裝', src='官方商店', url='SHOP_TRIAL:eye-patches'),
 ],
 'eye-cream': [
  dict(author='nancy', verified=True, date='2026-10-02', rating=5, text='很好用，清清涼涼的', item='草本舒緩修護眼霜', src='官方網站', url=UH_EYE_CREAM),
  dict(author='Tay Chea kiang', verified=False, date='2026-07-29', rating=5, text='很好', item='草本舒緩修護眼霜', src='官方商店', url='SHOP:eye-cream'),
 ],
}
# 合規盤點 A6：眼貼使用示範影片可用；原頁文字「瞬間帶走酸澀」「重拾明亮眼神」已改為中性描述
DEMOS = {
 'eye-patches': dict(src='https://cdn.shopify.com/videos/c/o/v/dc358b61932e4aee89b25db5585fa201.mp4', title='簡單 3 步，給雙眼一段草本放鬆時間',
   steps=[('即開即用','撕開包裝，取出草本眼貼，隨時隨地開始放鬆。'),('輕輕一貼','順著眼周曲線，貼在內眼角、外眼角與下眼瞼下方的肌膚上，不入眼，帶來清涼感。'),('靜靜休息','閉上雙眼，讓雙眼放鬆。白天可短暫使用，睡前可貼整晚。')]),
}
REVIEWS['eye-patches-trial']=REVIEWS['eye-patches']; DEMOS['eye-patches-trial']=DEMOS['eye-patches']
def _rev_url(r):
    u=r['url']
    if u.startswith('SHOP_TRIAL:'): return shop_url(PRODUCTS[u.split(':',1)[1]]['trial_handle'])
    if u.startswith('SHOP:'): return shop_url(PRODUCTS[u.split(':',1)[1]]['handle'])
    return u
def _zh_date(d):
    y,m,dd=d.split('-'); return f'{y} 年 {int(m)} 月 {int(dd)} 日'
def reviews_section(slug):
    rs=sorted(REVIEWS.get(slug,[]), key=lambda r:r['date'], reverse=True)
    if not rs: return ''
    avg=sum(r['rating'] for r in rs)/len(rs)
    def stars(n): return f'<span class="stars" role="img" aria-label="5 分中的 {n} 分">'+'★'*n+'<i>'+'★'*(5-n)+'</i></span>'
    cards=''.join(f'''<article class="rev"><div class="rev-top">{stars(r['rating'])}<span class="rev-item">購買品項：{esc(r['item'])}</span></div>
      <p class="rev-body">{esc(r['text'])}</p>
      <div class="rev-meta"><b>{esc(r['author'])}</b><span class="{'rev-ok' if r['verified'] else 'rev-na'}">{'已驗證買家' if r['verified'] else '未標示為已驗證買家'}</span><span>{_zh_date(r['date'])}</span><a class="ext" href="{_rev_url(r)}" target="_blank" rel="noopener">{r['src']}</a></div></article>''' for r in rs)
    return f'''<section class="sec" id="reviews"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">買家評價</span><h2>買家怎麼說</h2>
    <p class="rev-sum">{stars(round(avg))}<b>{avg:.1f}</b> / 5 · {len(rs)} 則評價</p>
    <p class="note">評價取自官方網站與官方商店的 Judge.me 評價，原文照登（簡體字保留原文），正面與負面評價一併呈現，不含品牌或代理商人員撰寫的評價。每則為個人使用感受，效果因人而異。</p></div>
  <div class="rev-grid">{cards}</div>
</div></section>
'''
def demo_section(slug, d=None):
    d=d or DEMOS.get(slug)
    if not d: return ''
    steps=''.join(f'<li><b>Step {i+1}　{esc(t)}</b><span>{esc(x)}</span></li>' for i,(t,x) in enumerate(d['steps']))
    return f'''<section class="sec"><div class="wrap demo">
  <div class="demo-video"><video src="{d['src']}#t=0.5" controls muted playsinline preload="metadata" aria-label="{esc(d['title'])}（使用示範影片）"></video></div>
  <div><span class="eyebrow">使用示範</span><h2>{esc(d['title'])}</h2><ol class="demo-steps">{steps}</ol>
    <p class="note">影片為使用方式示範；建議用量與注意事項，請以上方「用法與注意」為準。</p></div>
</div></section>
'''


# ───── 成分解析：改寫自 zh.uhealthfit.com 各產品頁的成分說明（2026-10-22 擷取），依 BRIEF.md 合規紅線改寫 ─────
# 原則：中醫概念以「中醫傳統認為／傳統上用於」表述；不寫疾病名稱、不用療效動詞；外用品只描述使用感受與外觀。
# 眼貼成分：依客戶指定，採用 zh.uhealthfit.com 試用裝落地頁「9 種草本 全方位護眼」的九味＋客戶確認含冰片、薄荷（清涼感來源）（2026-10-30）；原頁各草本的視網膜、視神經等描述不採用，改為傳統觀點說明。
INGREDIENTS = {
 'eye-patches': dict(
   title='9 種草本，全方位護眼',
   intro='眼貼的九味草本，是中醫護眼古方裡常見的組合，三味一組：菊花、決明子、木賊草偏重「明目」，石斛、五味子、葛根偏重「滋潤」，川芎、當歸、黃耆偏重「調養」。貼在眼周肌膚上，在你休息的時候陪著疲勞的雙眼。貼上時的清涼感，則來自冰片與薄荷。',
   items=[('明目','菊花','中醫傳統上用於清肝明目，是護眼配方中最常見的草本之一。'),
          ('明目','決明子','傳統上用於清肝明目，常與菊花搭配使用。'),
          ('明目','木賊草','中醫傳統上用於明目，常見於護眼古方。'),
          ('滋潤','石斛','中醫傳統上用於養陰、滋潤。'),
          ('滋潤','五味子','經典的「五味」草本，傳統上用於生津。'),
          ('滋潤','葛根','傳統上用於生津，舒緩緊繃的感覺。'),
          ('調養','川芎','中醫傳統認為川芎能「上行頭目」，常見於頭面部的調養配方。'),
          ('調養','當歸','傳統上用於養血，是中醫最常用的調養草本之一。'),
          ('調養','黃耆','傳統上用於日常調養，常與當歸搭配。')],
   note='以上為中醫傳統觀點的說明，用於理解配方設計，不是醫療效果的宣稱。本品為外用保養品，不是藥品；首次使用請先做局部測試，孕婦請勿使用。',
   research=dict(text='草本冷敷眼貼配方選用的植物成分，已有日本京都大學、美國康乃爾大學、香港中文大學、台北醫學大學等多國大學及醫院發表眼部相關研究（多為動物或細胞實驗），其中部分成分並有初步人體研究。',
     link=('../blog/eye-patch-herb-research-how-to-read.html','看我們怎麼整理這些研究 →'),
     fine='以上為個別成分之研究，非針對本產品，不代表本產品具同等效果。本產品非藥品，不用於診斷、治療或預防任何疾病。'),
   facts=[('清涼成分','冰片、薄荷，帶來貼上時的清涼感'),('劑型','外用透皮冷敷眼貼，貼在眼周肌膚、不入眼'),('製造','日本製造'),('不含','防腐劑'),('規格','每盒 60 片；每晚建議 6 片，約 10 晚')]),
 'calmoon': dict(
   title='七味草本，依「君臣佐使」分工',
   intro='中醫方劑講究「君臣佐使」：君藥定方向，臣藥輔助君藥，佐藥從旁協調，使藥調和諸藥。Calmoon 的七味草本依這套傳統結構配伍，不靠單一成分，而是讓每一味各司其職。',
   items=[('君','炒酸棗仁','中醫傳統上用於養心安神，是整個配方的核心，決定「幫助身心放鬆、支持自然睡眠節律」的方向。'),
          ('臣','合歡皮','傳統上用於舒緩情緒，幫助身心放鬆下來。'),
          ('臣','刺五加','傳統上用於幫助身體因應日常壓力，支持白天的精神狀態。'),
          ('佐','茯神','傳統上用於寧心安神，溫和支持夜晚的放鬆。'),
          ('佐','百合','中醫常見的清補草本，傳統上用於滋養身心。'),
          ('佐','丹參','傳統上用於養血安神，在配方中與其他草本協同。'),
          ('使','夏枯草','中醫傳統認為可清肝火；在配方中負責調和寒熱，讓整體更平和、適合日常持續使用。')],
   facts=[('建議用法','午餐後與晚餐後各 3 粒'),('規格','180 粒／瓶'),('不含','褪黑素'),('劑型','全植物膠囊（全素）、無麩質')]),
 'enerbalance': dict(
   title='七味草本，依「君臣佐使」分工',
   intro='傳統膏方常見的七味草本配伍，依「君臣佐使」設計：一溫一涼的補氣組合打底，再以健脾、養血、調和的草本平衡，讓配方更平和、更適合日常持續。',
   items=[('君','西洋參','中醫傳統認為可益氣養陰，性偏涼，支持日常的活力狀態。'),
          ('君','黃芪','傳統上用於補氣，性偏溫；與西洋參一溫一涼，讓整體藥性平和。'),
          ('臣','山藥','傳統上用於健脾補氣，補而不膩，讓配方更容易長期使用。'),
          ('臣','陳皮','傳統上用於理氣健脾，平衡西洋參偏滋潤的特性。'),
          ('佐','當歸','傳統上用於養血。中醫講「氣血同補」，在補氣配方中負責養血。'),
          ('使','菊花','性偏涼，傳統上作為清補配方中的調和草本。'),
          ('使','玉米鬚','傳統上用於支持正常的水液代謝，讓配方補中有泄、更適合日常調養。')],
   facts=[('每份','3 粒，約 1,500 毫克草本精粹'),('建議用法','每天 2 次，每次 3 粒，隨餐'),('規格','180 粒／瓶（60 份）'),('濃縮比例','5:1'),('不含','咖啡因、麩質、添加糖'),('製造','美國 cGMP 規範生產；生產設施具 FDA 登記（登記不等於 FDA 核准）')]),
 'herbalflow': dict(
   title='六味草本，依「君臣佐使」分工',
   intro='HerbalFlow 不含番瀉葉，依中醫「君臣佐使」的配伍思路，讓六味草本各司其職：潤、行、通、養、清。草本採購自東亞合法種植者，於美國 cGMP 註冊廠房封裝。',
   items=[('潤・核心','火麻仁（THC-Free）','富含 Omega 脂肪酸，傳統上用於潤腸，幫助保持柔軟、支持腸道潤滑；久坐族群與長輩都適合日常調理。'),
          ('行','萊菔子','傳統上用於消食下氣，支持胃腸的日常動力，舒緩飯後「頂著一股氣」的飽脹感。'),
          ('通・核心','厚朴','傳統上用於行氣、燥濕除滿，幫助舒緩腹部的飽脹感，支持胃腸舒適。'),
          ('養','生地黃','傳統上用於清熱、養陰生津，幫助維持腸道的濕潤環境。'),
          ('養','當歸','傳統上用於養血潤燥，是中醫常見、適合長期溫和調理的草本。'),
          ('清・調','馬齒莧','傳統上用於清熱、利水，幫助維持舒適、平衡的腸道環境。')],
   facts=[('建議用法','每天 2 次，每次 3 粒，隨餐'),('規格','180 粒／瓶'),('不含','番瀉葉'),('劑型','全植物膠囊')]),
 'lumiview': dict(
   title='七味藥食同源草本，從整體支持',
   intro='中醫傳統認為「肝開竅於目」「五臟六腑之精氣，皆上注於目」。LumiView 的七味草本從這個整體觀出發：枸杞、當歸、菊花偏重滋養肝腎；決明子、菊花偏重清肝；黃芪、當歸、茯苓、山藥則補益氣血。',
   items=[('滋養','枸杞','中醫傳統認為可滋補肝腎、益精明目。'),
          ('清肝','菊花','傳統上用於清肝明目，是常見的藥食同源草本。'),
          ('清肝','決明子','傳統上用於清肝明目。'),
          ('氣血','黃芪','傳統上用於補氣，支持整體的元氣。'),
          ('氣血','當歸','傳統上用於養血活血。'),
          ('氣血','山藥','傳統上用於益氣養陰，脾腎同養。'),
          ('氣血','茯苓','傳統上用於健脾利濕。')],
   facts=[('每份','3 粒，草本複合配方 1,500 毫克'),('建議用法','每天 2 次，每次 3 粒，隨餐'),('規格','180 粒／瓶'),
          ('草本複合配方','決明子萃取物（Cassia obtusifolia）、枸杞子萃取物（Lycium barbarum）、菊花萃取物（Chrysanthemum indicum）、黃耆萃取物（Astragalus membranaceus）、山藥萃取物（Dioscorea opposita）、當歸萃取物（Angelica sinensis）、茯苓萃取物（Poria cocos）'),
          ('其他成分','羥丙基甲基纖維素（植物膠囊）、硬脂酸鎂')]),
 'soothing-cream': dict(
   title='七種東方植萃，加上三種保濕成分',
   intro='東方草本搭配現代保濕成分，目的不是暫時蓋過不適，而是每天把肌膚的保濕與屏障照顧好。',
   items=[('植萃','積雪草','現代護膚常見的舒緩植萃，幫助維持肌膚屏障，讓膚觸柔潤穩定。'),
          ('植萃','紫草','傳統東方護膚成分，滋潤乾燥、脆弱的肌膚，保持柔潤。'),
          ('植萃','苦參','東方傳統草本護理成分，提供清爽的日常護理。'),
          ('植萃','尤加利 × 薄荷','天然的清涼觸感，塗抹時帶來清新、舒適的感受。'),
          ('植萃','蒲公英','幫助舒緩因環境變化而感覺不適的肌膚，維持舒適膚感。'),
          ('植萃','白芷','東方美容傳統植萃，幫助肌膚看起來更細緻。')],
   facts=[('保濕成分','透明質酸（補水保濕，減少乾燥緊繃感）、維生素 E（抗氧化護理，維持柔潤）、維生素 C 衍生物（讓膚色看起來更明亮）'),('容量','30g'),('製造','美國製造'),('使用','臉部與身體皆可；首次使用請先在小範圍測試')]),
 'dentaforte': dict(
   title='十味草本，一份每日配方',
   intro='中醫傳統認為「腎主骨，齒為骨之餘」——牙齒的穩固，與整體的滋養有關。DentaForte 的十味草本依「滋養、健脾、循環、清熱」四個方向配伍；每份 3 粒含 1,500 毫克草本配方。',
   items=[('滋養','熟地黃','Rehmannia glutinosa，蒸製根。中醫傳統上用於滋養肝腎，是配方「滋養」這一組的核心。'),
          ('滋養','生地黃','Rehmannia glutinosa，生根。與熟地黃搭配，傳統上用於清熱，讓配方不過於溫熱。'),
          ('滋養','枸杞','Lycium barbarum。中醫傳統上用於滋養肝腎，也是常見的藥食同源草本。'),
          ('滋養','五味子','Schisandra chinensis。經典的「五味」草本，傳統上用於收斂、滋養。'),
          ('滋養','菟絲子','Cuscuta chinensis。傳統上與上述草本搭配，用於日常調養，支持身體對營養的利用。'),
          ('健脾','黃芪','Astragalus membranaceus。傳統上用於補氣，是中醫最常使用的補益草本之一。'),
          ('健脾','山藥','Dioscorea opposita。傳統上用於健脾補氣，支持日常的營養吸收與平衡。'),
          ('健脾','茯苓','Poria cocos。傳統上用於健脾，平衡配方中的其他補益草本。'),
          ('循環','丹參','Salvia miltiorrhiza。中醫傳統認為丹參與血脈循環有關，在配方中支持牙齦組織的日常循環。'),
          ('清熱','野菊花','Chrysanthemum indicum。傳統上用於清熱，幫助維持口腔的清新與舒適。')],
   facts=[('每份','3 粒，草本配方 1,500 毫克'),('建議用法','每天 2 次，每次 3 粒，隨餐'),('規格','180 粒／瓶（60 份，約 30 天）'),
          ('草本複方','熟地黃（蒸製根）、生地黃（生根）、山藥、丹參、五味子、野菊花、黃芪、茯苓、枸杞、菟絲子'),
          ('其他成分','羥丙甲纖維素（植物膠囊）、硬脂酸鎂'),('不含','基因改造成分、麩質、人工色素、香料、防腐劑')]),
 'clarifying-cream': dict(
   title='東方植萃 × 現代保養成分',
   intro='為易出油、易長痘的肌膚設計的輕盈面霜：天然礦物泥負責清爽，東方植萃負責舒緩與滋養，再加上三種現代保養成分。',
   items=[('清爽','皂土','天然礦物泥，幫助吸附多餘油脂，讓肌膚感覺清爽。'),
          ('植萃','蒲公英油','舒緩外在環境對肌膚帶來的不適感。'),
          ('植萃','金銀花油','傳統上用於清熱，幫助肌膚感覺舒緩、穩定。'),
          ('植萃','丹參根油','幫助肌膚看起來氣色紅潤。'),
          ('植萃','黨參根油','滋養肌膚。'),
          ('植萃','紫草根油','東方傳統護膚成分，幫助維持肌膚屏障。'),
          ('保養','維生素 C（SAP）','幫助肌膚看起來更明亮。'),
          ('保養','維生素 A 酯（Retinyl Palmitate）','讓膚觸與毛孔看起來更平滑細緻。'),
          ('保養','精氨酸（Arginine）','幫助肌膚保濕。')],
   facts=[('容量','30g'),('製造','美國製造'),('不含','人工香料、刺激性酸類'),('使用','早晚於精華液後，取適量塗抹於臉部與頸部')]),
 'eye-cream': dict(
   title='六種草本，與眼貼、膠囊同源',
   intro='眼霜沿用護眼系列同源的草本體系，做成輕透乳霜，讓不方便貼眼貼的白天，也能用指尖完成一次眼周保養。',
   items=[('滋潤','石斛','中醫傳統上用於養陰，在配方中負責滋潤乾燥的眼周肌膚。'),
          ('舒緩','菊花','傳統上用於清熱，帶來舒緩的使用感受。'),
          ('舒緩','決明子','護眼系列同源的東方草本，與菊花搭配使用。'),
          ('保濕','茯苓','傳統上用於健脾利濕；在眼霜中幫助眼周肌膚保持水潤。'),
          ('光采','當歸根','東方傳統養顏草本，幫助眼周看起來更有光采。'),
          ('清涼','尤加利葉精油','帶來清涼的使用感受。')],
   facts=[('容量','20g'),('製造','原料研發：日本；生產灌裝：美國'),('不含','苯氧乙醇、化學防腐劑、人工香精、合成色素、酒精'),('防護','採用氧化銀與植酸')]),
 'lifting-serum': dict(
   title='五種東方草本 × 現代保養成分',
   intro='東方草本負責滋養，現代保養成分負責保濕與彈性，做成清爽、好吸收的精華。',
   items=[('草本','人參','東方傳統養顏草本，幫助肌膚看起來更有彈性。'),
          ('草本','當歸','幫助肌膚看起來潤澤、有光采。'),
          ('草本','白芍','幫助膚色看起來更均勻。'),
          ('草本','茯苓','幫助肌膚保濕、維持清爽。'),
          ('草本','積雪草','舒緩植萃，幫助肌膚維持穩定。'),
          ('保養','胜肽','棕櫚醯三胜肽-1、棕櫚醯三胜肽-7，幫助肌膚看起來更緊緻。'),
          ('保養','神經醯胺 NP','幫助維持肌膚屏障。'),
          ('保養','透明質酸鈉','補水保濕。')],
   facts=[('容量','30ml'),('使用','潔面後、面霜之前取 2–3 滴，輕柔按壓於臉部與頸部；早晚皆可')],
   full='Water (Aqua), Glycerin, Caprylic/Capric Triglyceride, Limnanthes alba (Meadowfoam) Seed Oil, Squalane, Camellia sinensis Leaf Extract, Panax Ginseng Root Oil, Paeonia lactiflora Root Oil, Angelica sinensis Root Oil, Poria cocos Oil, Centella asiatica Oil, Glyceryl Stearate, Polysorbate 60, Polyglyceryl-10 Stearate, Bifida Ferment Lysate, Sodium Hyaluronate, Xanthan Gum, Palmitoyl Tripeptide-1, Palmitoyl Tripeptide-7, Ceramide NP, Bisabolol, Panthenol, Tetrahexyldecyl Ascorbate, Tocopherol, Dipotassium Glycyrrhizate, Parfum, Propanediol, Caprylhydroxamic Acid.'),
}
INGREDIENTS['eye-patches-trial']=INGREDIENTS['eye-patches']

def ingredients_section(slug, g=None):
    g=g or INGREDIENTS.get(slug)
    if not g: return ''
    p=PRODUCTS[slug]; capsule='膠囊' in p['name']
    imgs=[ing_img(n) for _,n,_ in g['items']]; show_pics=sum(1 for x in imgs if x)*2>=len(imgs)
    def role(r): return f'<span class="ing-role">{esc(r)}</span>' if r else ''
    def pic(n,u):
        if not show_pics: return ''
        return f'<div class="ing-pic"><img src="{u}" alt="{esc(n)}" loading="lazy"></div>' if u else f'<div class="ing-pic ing-pic-blank"><span>{esc(n[0])}</span></div>'
    cards=''.join(f'<div class="ing{" has-pic" if show_pics else ""}">{pic(n,u)}{role(r)}<h3>{esc(n)}</h3><p>{esc(t)}</p></div>' for (r,n,t),u in zip(g['items'],imgs))
    facts=''.join(f'<li><b>{esc(k)}</b><span>{esc(v)}</span></li>' for k,v in g.get('facts',[]))
    full=f'<details class="ing-full"><summary>完整成分表（INCI）</summary><p>{esc(g["full"])}</p></details>' if g.get('full') else ''
    note=g.get('note') or ('以上為中醫傳統觀點的說明，用於理解配方設計，不是醫療效果的宣稱。本品為膳食補充劑，不是藥品。' if capsule
          else '以上為成分在配方中的角色說明，描述的是使用感受與肌膚外觀。本品為日常保養品，不是藥品；首次使用請先做局部測試。')
    rs=g.get('research')
    research=(f'<div class="ing-research"><p>{esc(rs["text"])} <a href="{rs["link"][0]}">{esc(rs["link"][1])}</a></p><p class="ing-research-fine">{esc(rs["fine"])}</p></div>' if rs else '')
    return f'''<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">成分解析</span><h2>{esc(g['title'])}</h2><p class="lead" style="font-size:16px">{esc(g['intro'])}</p></div>
  <div class="ing-grid{' ing-grid-3' if len(g['items'])==9 else ''}">{cards}</div>
  {f'<ul class="ing-facts">{facts}</ul>' if facts else ''}
  {full}
  {research}
  <p class="note" style="margin-top:14px">{note}</p>
</div></section>
'''


# ───── 追蹤碼：與 zh.uhealthfit.com 相同（2026-10-23 自商店頁面讀取）─────
# GTM 容器 GTM-W58N8HRV：商店佈景主題裡的同一個容器（內含 GA4 Google 代碼但 send_page_view=false、點擊／表單事件、Ads 轉換連結器）
# GA4 G-M63Z9F6FR7：商店經 Shopify Google 應用程式送網頁瀏覽；本站以 gtag.js 載入，負責網頁瀏覽與 main.js 的自訂事件
# Meta Pixel 2216128798841618：商店經 Shopify Facebook 應用程式載入；本站以官方基本碼載入（GTM 容器內沒有 Pixel）
GTM_ID = 'GTM-W58N8HRV'
GA4_ID = 'G-M63Z9F6FR7'
META_PIXEL_ID = '2216128798841618'
# 載入順序很重要：gtag.js 必須在 GTM 之前。若 GTM 先載入，同一個 GA4 ID 只會保留 GTM 那份（send_page_view=false），
# 本站的網頁瀏覽與自訂事件都不會送出（2026-10-23 實測）。gtag 先載入時，page_view 與各事件都只送一次，不重複。
# 只在正式網域載入：localhost、uhealthfit-zh.pages.dev、ntddigital.github.io 等測試環境不會把資料送進正式 GA4／Meta。
# gtag.js 載入完成（或失敗）後才載入 GTM，確保 gtag 的 GA4 設定永遠先註冊，不再靠兩個 async 腳本的先後運氣。
TRACKING_HEAD_TOP = ("<!-- Google tag (gtag.js) + Google Tag Manager：只在 __HOST__ 載入；gtag 先、GTM 後 -->\n"
  "<script>(function(){if(location.hostname!=='__HOST__')return;"
  "window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}window.gtag=gtag;gtag('js',new Date());gtag('config','__GA4__');"
  "var g=document.createElement('script');g.async=true;g.src='https://www.googletagmanager.com/gtag/js?id=__GA4__';"
  "g.onload=g.onerror=function(){(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);})(window,document,'script','dataLayer','__GTM__');};"
  "document.head.appendChild(g);})();</script>\n"
  "<!-- End Google Tag Manager -->").replace('__GA4__', GA4_ID).replace('__GTM__', GTM_ID).replace('__HOST__', PROD_HOST)
TRACKING_HEAD_END = ("<!-- Meta Pixel：只在 __HOST__ 載入 -->\n"
  "<script>(function(){if(location.hostname!=='__HOST__')return;!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');fbq('init','__PIXEL__');fbq('track','PageView');})();</script>\n"
  "<!-- End Meta Pixel -->").replace('__PIXEL__', META_PIXEL_ID).replace('__HOST__', PROD_HOST)
TRACKING_BODY_TOP = ("<!-- Google Tag Manager (noscript) --><noscript><iframe src=\"https://www.googletagmanager.com/ns.html?id=__GTM__\" height=\"0\" width=\"0\" style=\"display:none;visibility:hidden\"></iframe></noscript>\n"
  "<noscript><img height=\"1\" width=\"1\" style=\"display:none\" alt=\"\" src=\"https://www.facebook.com/tr?id=__PIXEL__&amp;ev=PageView&amp;noscript=1\"></noscript>").replace('__GTM__', GTM_ID).replace('__PIXEL__', META_PIXEL_ID)


# ───── 產品頁充實內容：改寫自 uhealthfit.com/zh-TW 各產品頁（2026-10-25 擷取），依 BRIEF.md 合規紅線改寫 ─────
# 售價一律以 zh.uhealthfit.com 為準（PRODUCTS 裡的 price），這裡只放介紹、用法、配圖。
# 不採用：疾病名稱、療效宣稱、前後對比照、未核實數據（如回購率）、貶抑其他品類的比較。
# 眼貼、護齒膠囊的成分清單待客戶確認，這裡不改動它們的成分，只補用法與配圖。
U_IMG = 'https://uhealthfit.com'
def u_opt(path, w=1200):   # uhealthfit.com 的最佳化圖
    return f'{U_IMG}/_optimized/{path}-{w}.avif'
def u_png(path):
    return f'{U_IMG}/{path}.png'
# 成分實物照（uhealthfit.com/ingredients/）
ING_IMG = {
 '西洋參':'panax-ginseng','人參':'panax-ginseng','黃芪':'astragalus','山藥':'chinese-yam','當歸':'angelica','當歸根':'angelica',
 '陳皮':'citrus-peel','菊花':'chrysanthemum','玉米鬚':'corn-silk','丹參':'salvia','丹參根油':'salvia','枸杞':'goji','茯苓':'poria',
 '火麻仁（THC-Free）':'hemp-seed','生地黃':'raw-rehmannia','厚朴':'magnolia-bark','萊菔子':'radish-seed','馬齒莧':'purslane',
 '積雪草':'centella-cica','紫草':'comfrey','紫草根油':'comfrey','苦參':'sophora','尤加利 × 薄荷':'eucalyptus-menthol','尤加利葉精油':'eucalyptus-menthol',
 '石斛':'dendrobium','黃耆':'astragalus','葛根':'pueraria','白芍':'white-peony','尤加利 × 薄荷':'eucalyptus-menthol','熟地黃':'prepared-rehmannia','五味子':'schisandra','野菊花':'chrysanthemum','菟絲子':'dodder-seed','胜肽':'peptide-complex','神經醯胺 NP':'ceramides-ha',
}
def ing_img(name):
    k=ING_IMG.get(name); return u_opt(f'ingredients/{k}',800) if k else None

DETAILS = {
 'enerbalance': dict(
   image='https://cdn.shopify.com/s/files/1/0676/4675/0818/files/c4001f0d-6d94-4413-9958-8a31fc2e4367.jpg?v=1786711467&width=1000',  # zh 黑膏滋介紹頁主圖：瓶身與草本切片
   stats=[('0%','咖啡因'),('1 瓶 = 3 瓶','膏滋精華'),('7 味','傳統草本')],
   showcase=dict(img='img:enerbalance-intro-1200.jpg', ratio='2000/1659', eyebrow='產品介紹', title='1 瓶膠囊 = 3 瓶膏滋精華',
     text='膏滋，是中醫把草本反覆煎煮、去渣後濃縮成膏的傳統工藝。EnerBalance 保留同樣的合煎精華，草本精粉直接封裝、不經糖水稀釋——1 瓶膠囊，就是 3 瓶膏滋的草本精華。每份劑量固定、獨立取用、常溫保存，出門也方便帶。',
     bullets=['植物性膠囊殼（羥丙甲纖維素），適合素食者','明確標示 5:1 濃縮比例，無添加糖','每份 3 粒，每瓶 60 份','不含咖啡因與強刺激性成分']),
   compare=dict(title='傳統膏滋與膠囊，差在哪裡', cols=['傳統膏滋','EnerBalance 膠囊'], rows=[
     ('衛生與取用','開罐後反覆用勺挖取，長期接觸空氣','獨立密封膠囊，取用不接觸空氣與器具'),
     ('劑量','自行舀取，用量因人而異','每份劑量標準化，每日兩次、每次 3 粒'),
     ('保存','質地黏稠，多需冷藏，保存期較短','常溫陰涼乾燥處保存'),
     ('攜帶','不易分裝，外出不方便','膠囊輕巧，隨身攜帶、隨餐服用'),
     ('添加','常以冰糖、蜂蜜收膏','草本精粉直接封裝，無添加糖'),
     ('濃縮比例','依製作經驗而異，多不對外揭露','標示 5:1，批次標準化、可追溯')]),
   how=[('每日兩次','每次 3 粒，每日共 6 粒（約 3,000 mg）。'),('隨餐服用','放在早餐、午餐或晚餐旁，最容易記得。'),('以月為單位','一瓶 180 粒約一個月；持續使用，效果因人而異。')],
   yes=['經常熬夜、工作節奏緊湊的上班族','運動後想多一份日常滋養的人','希望日常溫和進補的中老年人','想減少咖啡因、改用草本支持活力的人','注重天然植物營養的養生族群'],
   caution='請勿超過建議用量。孕婦及哺乳期女性請勿使用。18 歲以下、正在服用抗凝血藥物（如華法林）或其他藥物，或有健康狀況、正在接受醫療照護者，使用前請先諮詢醫師。使用中如有不適，請停止使用並諮詢專業醫療人員。瓶口封膜破損請勿使用；請置於兒童無法取得處，陰涼乾燥保存。'),
 'calmoon': dict(
   stats=[('7 味','君臣佐使草本'),('0','褪黑素'),('2 次','每日：午後、睡前')],
   showcase=dict(img=u_opt('products/calmoon/calmoon-ingredients-collage'), eyebrow='產品介紹', title='四個方向，一起照顧夜晚',
     text='Calmoon 不靠單一成分讓人「關機」。七味草本依中醫「君臣佐使」的傳統結構，分成四個方向，同時照顧夜晚的放鬆、白天累積的情緒與壓力，以及隔天的精神。',
     bullets=['安神：炒酸棗仁、茯神、百合，傳統上用於養心安神','舒緩情緒：合歡皮、夏枯草，幫助睡前放鬆','因應壓力：刺五加，傳統上用於幫助身體因應日常壓力','白天精神：刺五加、丹參，支持隔天的專注與精神']),
   compare=dict(title='和市面上其他助眠選擇，差別在哪？', hl=0,
     intro='每一種選擇都有它的位置。這張表不是比較誰比較好，而是說明它們各自負責什麼，方便你判斷哪一種比較貼近自己的需求。',
     cols=['Calmoon 草本助眠','褪黑素','單方草本'], rows=[
     ('思路','七味草本複方，同時照顧安神、情緒、壓力與白天精神','補充身體本來就會分泌的睡眠相關激素','以單一草本為主，作用方向較單純'),
     ('照顧情緒','合歡皮、夏枯草，傳統上用於舒緩情緒、幫助睡前放鬆','不是主要用途','視所選的草本而定'),
     ('壓力調適','刺五加，傳統上用於幫助身體因應日常壓力','不是主要用途','視所選的草本而定'),
     ('使用時段','午後與睡前各一次，從白天開始放鬆','多在睡前使用','依產品建議'),
     ('是否含激素','不含褪黑素等激素','屬於激素類補充','多數不含激素')],
     note='若正在使用任何助眠產品或藥物，請先諮詢醫師或藥師，不要自行疊加。效果因人而異。'),
   how=[('午後一次','午餐後隨餐 3 粒，先幫白天的緊繃鬆一步。'),('睡前一次','晚餐後或睡前約一小時 3 粒，讓夜晚自然放鬆。'),('規律使用，貴在持續','每日共 6 粒（約 3,000 mg）；建議規律使用；效果因人而異。')],
   caution='請勿超過建議用量。孕婦及哺乳期女性請勿使用。18 歲以下、正在服用抗凝血藥物（如華法林）、鎮靜類藥物或其他藥物，或有健康狀況者，使用前請先諮詢醫師。服用後請勿駕駛或操作機械。如有不適，請停止使用。請置於兒童無法取得處，陰涼乾燥保存。'),
 'dentaforte': dict(
   stats=[('10 味','傳統草本'),('1,500 mg','每份草本配方'),('隨餐','每日兩次')],
   showcase=dict(img=u_png('editorial/capsule-open'), eyebrow='產品介紹', title='刷牙之外，每天從內在多做一點',
     text='DentaForte 不是牙膏、漱口水這類清潔產品，而是放在餐桌旁的日常草本補充。它設計為和刷牙、牙線、定期洗牙並行，不取代任何一項。',
     bullets=['與牙醫照護並行，不取代專業檢查','以月為單位、每日規律食用而設計，不是短期療程','植物膠囊；非基因改造、不含麩質，不含人工色素、香料與防腐劑','草本採購自東亞，於美國 cGMP 登記廠房封裝']),
   pillars=dict(img=u_opt('products/dentaforte/dentaforte-hero'), eyebrow='養護什麼', title='草本護齒膠囊養護什麼',
     intro='同一套配方，從五個方向支持牙齒與牙齦的日常狀態。每一個方向，都是長期口腔保養的一項每日投入。',
     items=[('根本：從整體滋養出發','中醫傳統認為「腎主骨，齒為骨之餘」，牙齒的穩固與整體的滋養有關。熟地黃、枸杞、菟絲子等，傳統上用於日常調養。'),
            ('牙齦舒適','野菊花、五味子，傳統上用於支持平靜、舒適的牙齦。'),
            ('日常循環','中醫傳統認為丹參與血脈循環有關，在配方中支持牙齦組織的日常循環。'),
            ('營養利用','山藥與菟絲子傳統上常搭配使用，支持身體對營養的利用。'),
            ('整體元氣','黃芪與茯苓是傳統上最常用的補益草本，支持整體的日常狀態。')]),
   faq=[('吃了一定會有感覺嗎？','我們無法保證，也無法預測每個人的反應。我們能說明的是配方的設計方向：以月為單位、每日規律食用的草本營養支持。效果因人而異，與其過度承諾，我們寧願坦誠。'),
        ('多久才會有感覺？','我們不承諾時間表。這套配方是為每日規律食用而設計，是長期口腔保養的一部分；草本日常養護是累積型的，建議規律使用。'),
        ('可以取代看牙醫嗎？','不能。DentaForte 是膳食補充劑，不是藥品，也不能取代牙醫的檢查與處置。請持續定期洗牙、檢查，以及牙醫建議的照護。'),
        ('正在服用抗凝血藥物，可以吃嗎？','配方中的丹參、五味子已知可能與抗凝血藥物產生交互作用。開始服用前，請先諮詢醫師。'),
        ('為什麼一天要吃 6 粒，而不是一顆？','每日約 3,000 毫克的配方，無法裝進一顆好吞嚥的膠囊；分成早晚兩次，也能讓一天的攝取更平均。'),
        ('漏吃一天或一週怎麼辦？','不要加倍補回，直接恢復正常用量即可。長期規律，比任何單獨的一天更重要。'),
        ('草本來自哪裡？','草本採購自東亞（這些植物的原生地）的合法種植者，最後在美國通過 cGMP 登記的廠房封裝。'),
        ('有沒有需要注意的反應？','最常見的是第一週輕微的消化適應，隨餐服用可以減輕；部分人的糞便顏色會因草本色素略有變化，屬於正常現象。若有任何異常，請停止服用並與我們聯繫。'),
        ('替長輩購買要注意什麼？','長輩若正在服藥或有慢性健康狀況，請先與醫師或藥師確認。全植物膠囊、隨餐服用，放在早餐旁邊最容易記得。')],
   how=[('每日兩次','早晚隨餐各 3 粒，每日共 6 粒（約 3,000 mg）。'),('一定隨餐','隨餐服用吸收更好，也能減少首週的消化適應。'),('以月為單位','一瓶 180 粒約 30 天；部分人在諮詢牙醫後改為每日一次維持。漏服時直接恢復，不要加倍補回。')],
   caution='孕婦及哺乳期女性、未滿 18 歲、正在服用抗凝血藥物（配方中的丹參、五味子可能與其交互作用）、兩週內預定進行牙科手術，或已知對植物過敏者，使用前請先諮詢醫師。請持續定期洗牙與牙科檢查。'),
 'herbalflow': dict(
   image=None,
   stats=[('6 味','傳統草本'),('0','番瀉葉'),('THC-Free','火麻仁')],
   showcase=dict(img=u_png('products/herbalflow/herbalflow-bottle-open-capsules'), eyebrow='產品介紹', title='餐後輕盈，日常順暢',
     text='很多人只在意「今天有沒有順」，卻忽略了飯後頂著的那股「氣」。HerbalFlow 一邊潤養、一邊行氣，同時照顧腸道環境，支持日常的節律。',
     bullets=['不含番瀉葉，以日常調理為定位','兼顧規律順暢與飯後腹部舒適','全植物膠囊，無麩質、無添加糖','美國製造（使用進口原料）']),
   pillars=dict(img=f'{IMG}/_optimized/products/herbalflow/herbalflow-in-hand-1145.avif', eyebrow='三步協同', title='潤．行．調，更完整的日常支持',
     intro='六味草本各有分工，從「乾」、「脹」到腸道環境，建立更完整的日常調理思路。',
     items=[('第一步｜潤：照顧「乾」','火麻仁富含 Omega-3／6 脂肪酸，搭配當歸、生地黃溫和滋養，傳統上用於久坐族群的日常順暢支持。'),
            ('第二步｜行：照顧「脹」','HerbalFlow 最大的不同。厚朴傳統上用於行氣、舒緩腹部飽脹，搭配萊菔子消食下氣，照顧「老覺得有一股氣」的不適感。'),
            ('第三步｜調：照顧腸道環境','馬齒莧傳統上用於清熱、利水，幫助維持舒適、平衡的腸道環境，為規律的節奏打好基礎。')]),
   faq=[('可以每天吃嗎？','可以。HerbalFlow 是每天兩次隨餐的日常草本養護，不含番瀉葉；請依建議用量使用，效果因人而異。'),
        ('為什麼是六味複方，而不是單一草本？','中醫經典方講究「君、臣、佐、使」——不同草本各有分工，一起完成同一個目標。HerbalFlow 也是如此：火麻仁負責潤、萊菔子負責行、厚朴負責通、當歸與生地黃負責養、馬齒莧負責清與調。'),
        ('和益生菌衝突嗎？','角度不同。是否同時使用請先與醫師或藥師討論。'),
        ('多久會有感覺？','草本日常養護是累積型的，建議規律使用；效果因人而異。')],
   how=[('每次 3 粒','建議隨餐服用，讓草本溫和配合消化過程。'),('每日 2 次','分配在兩餐，維持全天的節律。'),('溫和路線，貴在持續','建議規律使用，當作每天的日常養護；效果因人而異。')],
   yes=['久坐少動、希望兼顧節律與飯後舒適的上班族','偏好溫和、循序漸進路線的中老年人','應酬外食頻繁，希望兼顧消化與順暢的人'],
   caution='請勿超過建議用量。孕婦、哺乳期女性及未滿 18 歲者請勿使用。正在服用抗凝血藥物（如華法林）或其他藥物，或有腸胃道健康狀況者，使用前請先諮詢醫師。如出現持續的腸胃不適，請停止使用並就醫。請置於兒童無法取得處，陰涼乾燥保存。'),
 'lumiview': dict(
   stats=[('7 種','植物精華'),('1,500 mg','每份草本配方'),('隨餐','每日兩次')],
   showcase=dict(img=u_opt('products/lumiview/lumiview-ingredients'), eyebrow='產品介紹', title='七味藥食同源草本，從整體出發',
     text='中醫傳統把眼睛看成一條長鏈的末端，這條鏈始於肝與腎，所以 LumiView 是複方，而不是單一萃取物。七味草本都是古典方劑裡長久搭配使用的組合。',
     bullets=['枸杞、山藥：配方的滋補基底，也是玉米黃素的膳食來源','菊花、決明子：古典方劑裡常見的搭配，富含植物類黃酮','黃芪、當歸：傳統的氣血配對','茯苓：平衡配方中的其他補益草本']),
   how=[('每日兩次','早餐後、晚餐後各 3 粒，每日共 6 粒（約 3,000 mg）。'),('務必隨餐','不要空腹服用。'),('以月為單位','一瓶 180 粒約 30 天；長期維持時，許多人改為每日一次、每次 3 粒。這是服用時程，不是效果預測。')],
   yes=['每天面對螢幕 6 小時以上的上班族','想建立日常保養習慣、並定期做眼科檢查的 40–60 歲族群','從求學時期就與螢幕為伴的數位世代','白天在戶外、晚上還要看螢幕的人','喜歡完整日常流程、能持之以恆的人'],
   caution='未滿 18 歲、孕期或哺乳期、正在服用抗凝血藥物，或兩週內計畫進行眼部手術者，請先諮詢醫師。請隨餐服用，勿空腹。'),
 'eye-patches': dict(
   stats=[('6 片','每晚建議用量'),('約 10 晚','每盒 60 片'),('0','防腐劑')],
   how_title=('使用時的感受','貼上之後，清涼感會這樣慢慢展開'),
   how=[('約 30 秒','眼周開始出現清涼感。'),('約 1 分鐘','清涼感擴散到整個眼周。'),('3–5 分鐘','眼睛周圍一片清爽。'),('整晚','柔軟的水凝膠保持濕潤，配戴數小時依然舒適；隔天早上取下。')]),
 'eye-patches-trial': dict(
   stats=[('12 片','每袋'),('約 2 晚','每晚建議 6 片'),('$6','單獨訂購免運')]),
 'eye-cream': dict(
   stats=[('6 種','草本精萃'),('20g','隨身裝'),('0','苯氧乙醇、人工香精')],
   showcase=dict(img=u_png('products/herbal-soothing-repair-eye-cream/herbal-soothing-repair-eye-cream-ingredients'), eyebrow='產品介紹', title='不方便貼眼貼的時候，點一點就好',
     text='長時間用眼、熬夜、旅途，最先顯現在嬌嫩的眼周。辦公室、通勤或出差時不方便貼眼貼，指尖取米粒大小，沿眼眶骨輕輕點拍，30 秒完成一次眼周保養。',
     bullets=['伏案工作的午後：眼周看起來比較疲憊的時候','飛行、出差的旅途中','晚上出門前，讓眼周看起來更有神采']),
   how=[('時間','早晚或睡前，於潔淨肌膚上使用。'),('用量','每隻眼取米粒大小，沿眼眶骨輕柔點拍至吸收。'),('避開','眼瞼與睫毛根部，只用於眼周肌膚。')],
   caution='僅供外用，避免直接接觸眼睛；請勿用於破損肌膚。如懷孕或哺乳，使用前請諮詢醫師。如有不適，請停止使用。'),
 'soothing-cream': dict(
   stats=[('7 種','東方植萃'),('全身','臉部與身體皆可'),('30g','早晚使用約 60 天')],
   showcase=dict(img=u_opt('products/herbal-soothing-repair-cream/herbal-soothing-repair-cream-package'), eyebrow='產品介紹', title='一罐面霜，陪你一天的每個時刻',
     text='東方植萃加上透明質酸與維生素 E、C 衍生物，溫和到可以天天用，臉部和身體都適用。',
     bullets=['早晨：潔面後的第一步，尤加利與薄荷帶來清涼感，可疊在底妝之下','夜晚：睡前塗稍厚一層，醒來時肌膚感覺更平靜、更舒適','換季、曬後：天候轉變或戶外活動後，為泛紅、發熱的外觀帶來清涼與舒適','從頭到腳：手肘、膝蓋、乾燥的雙手，任何感到緊繃的部位']),
   how=[('時機','早晚，於潔淨肌膚使用化妝水或精華液之後。'),('用量','取約豌豆大小，輕柔按壓於需要的部位。'),('第一次使用','先在前臂內側做 24 小時皮膚測試。')]),
 'clarifying-cream': dict(
   stats=[('9 種','植萃與保養成分'),('0','刺激性酸類'),('30g','早晚使用約 60 天')],
   showcase=dict(img=u_opt('products/herbal-clarifying-cream/herbal-clarifying-cream-texture'), eyebrow='產品介紹', title='適合什麼樣的肌膚？',
     text='輕盈的乳霜質地，觸膚即融，不黏膩。不含強效刺激成分，以草本與溫和的保養成分為主。',
     bullets=['油性、易泛油光：洗臉後不久就泛油的肌膚，幫助吸附多餘表面油脂，同時不破壞屏障','混合性：T 字部位油亮、兩頰卻緊繃，平衡油光，讓屏障保持舒適','泛紅、敏感：不含酸類與刺激性活性成分，溫和到適合容易受刺激的肌膚']),
   how=[('時機','早晚，於潔淨肌膚使用化妝水或精華液之後。'),('用量','取約豌豆大小，均勻塗抹全臉，避開眼周。'),('第一次使用','先在前臂內側做 24 小時皮膚測試。')]),
 'lifting-serum': dict(
   stats=[('5 種','東方草本'),('2 種','胜肽'),('30ml','早晚使用約 60 天')],
   showcase=dict(img=u_opt('products/herbal-lifting-revitalizing-serum/herbal-lifting-revitalizing-serum-package'), eyebrow='產品介紹', title='細紋、光澤、彈潤，每個人在意的不一樣',
     text='不追求堆砌二十種成分，而是讓每一種成分各司其職：東方草本負責滋養，胜肽、神經醯胺與透明質酸負責彈潤與保濕。',
     bullets=['初現細紋：眼周、嘴角與額頭的細紋，在拍照與明亮光線下更明顯','暗沉、疲憊：熬夜與忙碌讓膚色看起來平淡、沒有光澤','彈潤感不如從前：妝容的服貼度也和幾年前不同']),
   how=[('時間','早晚，於潔淨肌膚上、面霜之前。'),('用量','2–3 滴，輕柔按壓於臉部與頸部。'),('第一次使用','先在前臂內側做 24 小時皮膚測試。')],
   caution='僅供外用，避免直接接觸眼睛。如有不適，請停止使用。敏感肌首次使用前請先做皮膚測試。如懷孕或哺乳，使用前請諮詢醫師。'),
}
# 套用到產品資料：主圖、適合誰、注意事項
# ───── 促銷活動 ─────
# 首頁大橫幅。活動結束：把 PROMO 設成 None，並刪除各產品 DETAILS 裡的 promo_image。
# 其他產品特價：在該產品 DETAILS 加 promo_image（商店特價圖），再把 slug 加進 items。
PROMO = dict(eyebrow='WiseQuest 年末限時活動', title='聖誕・元旦限時優惠',
             icon='🎄', label='聖誕元旦優惠', short='聖誕元旦限時',  # 圖示與活動名稱：用在產品頁優惠列、文章優惠框、底部購買列
             theme='xmas',  # 首頁橫幅配色（style.css 的 .promo-banner.xmas）
             ends='1/5',  # 活動截止日（顯示在橫幅、產品頁優惠說明、文章提示）
             # 活動結束的時間點：過了這個時間，訪客瀏覽器會自動隱藏活動區塊與標籤（見 PROMO_GUARD）。取美東 1/6 0:00
             end_at='2027-01-06T00:00:00-05:00',
             text='四款草本保健限時優惠，活動至 1/5 止；實際價格以官方商店結帳頁為準。',
             # 首頁頂部的活動主視覺（放在優惠產品上方，點了捲到優惠產品）：桌機 3:1、手機 4:5；圖檔在 build-src/src/img/<base>-<寬>.jpg／.avif
             art=dict(alt='WiseQuest 年末限時活動：聖誕・元旦限時優惠，人氣草本好物，暖心陪你迎新年，活動至 1/5 止',
                      desktop=dict(base='holiday-sale-wide', sm=1200, w=2400, h=800),
                      mobile=dict(base='holiday-sale-mobile', sm=750, w=1080, h=1350)),
             items=['eye-patches','dentaforte','lifting-serum','enerbalance'],  # 卡片順序：眼貼是這一檔的主打，排第一張
             # 各產品的優惠：(卡片標籤, 一句話說明)。標籤會成為產品卡片與產品頁的紅色標籤
             offers={'dentaforte':('買 3 送 1','DentaForte 草本護齒膠囊買 3 送 1：4 瓶 $645，平均每瓶 $161.25'),
                     'lifting-serum':('第 2 瓶半價','草本煥顏提升精華液第 2 瓶半價：2 瓶 $283'),
                     'enerbalance':('第 2 瓶半價','EnerBalance 黑膏滋膠囊第 2 瓶半價：首瓶 $159、次瓶 $79'),
                     'eye-patches':('買 6 盒送眼霜','草本冷敷眼貼買 6 盒送草本舒緩修護眼霜 1 瓶；買 9 盒送眼霜 1 瓶＋眼貼 1 盒')},
             # 首頁橫幅每項優惠下方的說明
             detail={'dentaforte':'3 瓶 + 送 1 瓶，共 $645（平均每瓶 $161.25）',
                     'lifting-serum':'2 瓶 $283（平均每瓶 $141.50）',
                     'enerbalance':'首瓶 $159、次瓶 $79，2 瓶共 $238',
                     'eye-patches':'6 盒 $162 送眼霜 1 瓶；9 盒 $234 送眼霜＋眼貼 1 盒'},
             # 手機版產品頁頁首的優惠列：(一句短文案, 點了要選取的規格)；首頁橫幅的「立即搶購」也直接結帳這個規格
             strip={'dentaforte':('草本護齒膠囊買 3 送 1','3 瓶 + 送 1 瓶'),
                    'lifting-serum':('煥顏精華第 2 瓶半價','2 瓶 · 第 2 瓶半價'),
                    'enerbalance':('黑膏滋膠囊第 2 瓶半價','2 瓶 · 第 2 瓶半價'),
                    'eye-patches':('眼貼買 6 盒送眼霜','6 盒 · 兩個月組')},
             # 產品頁規格：活動期間改用這組規格（與 zh.uhealthfit.com 商品頁一致）
             variants={'dentaforte':[('1 瓶','$269','',False),('2 瓶','$511','',False),('3 瓶 + 送 1 瓶','$645','買 3 送 1',True)],
                       'lifting-serum':[('1 瓶','$189','',False),('2 瓶 · 第 2 瓶半價','$283','聖誕元旦優惠',True)],
                       'enerbalance':[('1 瓶','$159','',False),('2 瓶 · 第 2 瓶半價','$238','聖誕元旦優惠',True)]},
             # 規格不變、只在規格旁加活動標籤（活動結束後隱藏）：眼貼贈品沿用商店原本的 6 盒／9 盒規格結帳
             variant_tags={'eye-patches':{'6 盒 · 兩個月組':'送眼霜 1 瓶','9 盒 · 三個月組':'送眼霜＋眼貼 1 盒'}},
             # 產品頁規格旁的小標（XN26 漏斗藍圖：6 盒標「送禮推薦」），活動結束後隱藏
             variant_badges={'eye-patches':{'6 盒 · 兩個月組':'送禮推薦'}},
             # 產品頁預設選取的規格（使用者 2026-12-03 決定：眼貼活動期間預設 6 盒）。活動結束後 main.js 改選回原本的預設（data-off-default）
             default_variant={'eye-patches':'6 盒 · 兩個月組'},
             # 產品頁規格下方的每晚成本（活動版；一般版見 PER_NIGHT）。以每晚 6 片、1 盒 10 晚計算，9 盒組加贈 1 盒共 100 晚
             per_night={'eye-patches':'以每晚 6 片計算：3 盒約 $2.80／晚；6 盒約 $2.70／晚，再送眼霜；9 盒加贈 1 盒共 10 盒，約 $2.34／晚，再送眼霜。'},
             # 文章頂部的優惠提示：文章提到這些產品（名稱或連到產品頁）就顯示該產品的優惠，提到最多次的排前面
             match={'dentaforte':r'DentaForte|護齒膠囊|products/dentaforte','lifting-serum':r'煥顏|提升精華|products/lifting-serum',
                    'enerbalance':r'EnerBalance|黑膏滋|products/enerbalance','eye-patches':r'冷敷眼貼|products/eye-patches'})

# 活動結束後由瀏覽器自動隱藏活動內容：<html> 加上 promo-over，CSS 隱藏活動區塊，main.js 換回一般圖片
PROMO_GUARD=''
if PROMO and PROMO.get('end_at'):
    from datetime import datetime as _dt
    _end_ms=int(_dt.fromisoformat(PROMO['end_at']).timestamp()*1000)
    PROMO_GUARD=f'<script>if(Date.now()>={_end_ms})document.documentElement.classList.add("promo-over")</script>'
# 活動期間加註或替換的規格標籤，活動結束後隱藏
PROMO_TAGS=set()
if PROMO:
    for _m in PROMO.get('variant_tags',{}).values(): PROMO_TAGS|=set(_m.values())
    for _v in PROMO.get('variants',{}).values(): PROMO_TAGS|={t for n,pr,t,b in _v if t}
def vtag(t):
    return (' <span class='+('"tag vt-promo"' if t in PROMO_TAGS else 'tag')+'>· '+esc(t)+'</span>') if t else ''
def vbadge(slug, n):
    # 產品頁規格旁的活動小標（例如眼貼 6 盒「送禮推薦」），活動結束後由 CSS 隱藏
    b=(PROMO or {}).get('variant_badges',{}).get(slug,{}).get(n)
    return f' <span class="vb-badge promo-only">{esc(b)}</span>' if b else ''
def per_night(slug):
    # 產品頁規格下方的每晚成本：活動期間顯示活動版，活動結束後改顯示一般版
    normal=PER_NIGHT.get(slug); promo=(PROMO or {}).get('per_night',{}).get(slug)
    if promo: return f'<p class="per-night promo-only">{esc(promo)}</p>'+(f'<p class="per-night promo-fallback">{esc(normal)}</p>' if normal else '')
    return f'<p class="per-night">{esc(normal)}</p>' if normal else ''

DETAILS['eye-patches-trial'].update(how_title=DETAILS['eye-patches']['how_title'], how=DETAILS['eye-patches']['how'])

def promo_img(slug):
    return DETAILS.get(slug,{}).get('promo_image')

def series_photo(k):
    # 系列內有產品在特價時，系列圖改用該產品的特價圖
    for p in SERIES[k]['products']:
        if promo_img(p): return promo_img(p), True
    return SERIES[k]['photo'], False

def series_card_img(k, rel):
    # 系列卡片：系列內有產品放了活動橫幅（PROMO['wide']）時，卡片改用該橫幅，否則同 series_img
    for p in SERIES[k]['products']:
        b=(PROMO or {}).get('wide',{}).get(p)
        if b:
            u,promo=series_photo(k)
            off=SERIES[k]['photo'] if promo else u
            return f'<img src="{rel}img/{b["sm"]}" alt="{esc(SERIES[k]["name"])}系列" class="banner" data-off-src="{off}"'
    return series_img(k, SERIES[k]['name']+'系列')

def series_img(k, alt=''):
    u,promo=series_photo(k)
    return f'<img src="{u}" alt="{esc(alt)}"'+(f' class="promo" data-off-src="{SERIES[k]["photo"]}"' if promo else '')

for _k,_d in DETAILS.items():
    if _d.get('image'): PRODUCTS[_k]['image']=_d['image']
    if _d.get('yes'): PRODUCTS[_k]['yes']=_d['yes']
    if _d.get('caution'): PRODUCTS[_k]['caution']=_d['caution']
    if _d.get('faq'): PRODUCTS[_k]['faq']=_d['faq']
    if _d.get('promo_image'): PRODUCTS[_k]['badge']=('badge-sale','特價')
PROMO_ONLY={}  # 活動期間才有的規格（PROMO['variants'] 新增的），活動結束後由 main.js 移除
OFF_DEFAULT={}  # 活動期間改了預設規格的產品：原本的預設規格名稱（產品頁加 data-off-default，活動結束後 main.js 改選它）
if PROMO:
    for _k,(_tag,_t) in PROMO.get('offers',{}).items(): PRODUCTS[_k]['badge']=('badge-sale',_tag)
    for _k,_v in PROMO.get('variants',{}).items():
        # 原本沒有規格選擇的產品（例如眼霜），第一個規格視為原本的單品
        PROMO_ONLY[_k]={n for n,pr,t,b in _v}-({n for n,pr,t,b in PRODUCTS[_k]['variants']} if PRODUCTS[_k].get('variants') else {_v[0][0]})
        PRODUCTS[_k]['variants']=_v
    for _k,_m in PROMO.get('variant_tags',{}).items():
        PRODUCTS[_k]['variants']=[(n,pr,_m.get(n,t),best) for n,pr,t,best in PRODUCTS[_k]['variants']]
    for _k,_d in PROMO.get('default_variant',{}).items():
        _vs=PRODUCTS[_k]['variants']
        if _d not in [n for n,*_ in _vs]: raise SystemExit(f'PROMO default_variant：{_k} 沒有規格「{_d}」')
        OFF_DEFAULT[_k]=next((n for n,pr,t,b in _vs if b), _vs[0][0])  # 原本的預設，活動結束後改選回它
        PRODUCTS[_k]['variants']=[(n,pr,t,n==_d) for n,pr,t,b in _vs]

def promo_offer(slug):
    return (PROMO or {}).get('offers',{}).get(slug)

# ───── 購物車：本站自己的購物車（存在訪客瀏覽器），結帳時組成多商品的 cart permalink（/cart/ID:數量,ID:數量）送到官方商店 ─────
# 規格、價格、圖片、GA4 商品資料都從 PRODUCTS／PROMO 產生成 js/cart-data.js，main.js 讀它；價格或活動一改，重新 build 就同步。
def _money(s): return float(str(s).replace('$','').replace(',',''))

def cart_addable(slug):
    # 組合（連到商店組合頁）與補貨中的商品不能加入購物車，沿用原本的連結
    p=PRODUCTS[slug]
    return bool(p.get('handle')) and not p.get('page_url') and not p.get('oos') and not p.get('is_bundle')

def cart_variants(slug):
    """可加入購物車的規格：[(規格名稱, 價格, variant id, 標籤, 是否推薦)]。沒有規格選擇的商品回傳一項，名稱用 price_note。"""
    p=PRODUCTS[slug]; ids=VARIANT_IDS.get(p['handle'],{})
    if p.get('variants'):
        for n,*_ in p['variants']:
            if n not in ids: raise SystemExit(f'VARIANT_IDS 缺少 {p["handle"]} 的規格「{n}」')
        return [(n,_money(pr),ids[n],t,best) for n,pr,t,best in p['variants']]
    if 'default' not in ids: raise SystemExit(f'VARIANT_IDS 缺少 {p["handle"]} 的 default')
    return [(p['price_note'],float(p['price']),ids['default'],'',True)]

def cart_vid(slug, label=None):
    # 指定規格名稱就用它；沒指定時用和卡片顯示價格相同的規格（例如眼貼 1 盒 $29.90），看不到規格的地方才不會加入意料外的組合
    vs=cart_variants(slug); p=PRODUCTS[slug]
    if label: return next(v[2] for v in vs if v[0]==label)
    return next((v[2] for v in vs if p.get('price') is not None and abs(v[1]-float(p['price']))<0.005), vs[0][2])

def trial_slug(p):
    return next((k for k,q in PRODUCTS.items() if q.get('handle') and q['handle']==p.get('trial_handle')), None)

def add_btn(slug, label, cls='btn btn-primary', vid=None, src='', alt_label=None, style=''):
    """加入購物車按鈕（main.js 依 data-add 的 variant id 加入）；不能加入購物車的商品沿用原本的連結與文字"""
    p=PRODUCTS[slug]; st=f' style="{style}"' if style else ''; ds=f' data-src="{src}"' if src else ''
    if not cart_addable(slug):
        return f'<a class="{cls} ext" data-product="{slug}"{st} href="{buy_url(p,slug)}">{alt_label or label}</a>'
    return f'<button type="button" class="{cls} add-cart" data-add="{vid or cart_vid(slug)}" data-product="{slug}"{ds}{st}>{label}</button>'

# ───── 購物車升級提示與加購（XN26 節日推廣漏斗藍圖第 3 節，2026-12-03）─────
# 一次最多顯示一個升級提示（換成組合規格）和一個加購，放在購物車品項下方、「前往結帳」上方。
# 贈品綁在組合規格上，數量相加拿不到贈品，所以「換成…」是把散裝規格直接換成組合規格，不是加數量。
# up：每一組依序檢查。loose 是散裝規格與它等於幾件；steps 是組合規格與它等於幾件，取第一個「件數 ≥ 散裝件數」的組合。
#     msg 依情況取用：'1'／'3' 等＝散裝剛好這麼多件；same＝散裝件數等於組合件數；cheaper＝換了反而便宜；less＝其他；
#     from＝沒有散裝、但有上一級組合時（例如 6 盒組 → 9 盒組，換掉其中一組）。
#     {more}＝還差幾件、{diff}＝要再加多少錢、{save}＝換了少付多少，由 main.js 依購物車內容帶入。
# add：加購。any＝購物車有其中任一項才顯示；unless＝已有其中任一項就不顯示；none＝購物車沒有這個分組（g）的商品才顯示。
# 活動結束（PROMO=None，或過了 end_at 的 promo-over）整組關閉；只放進中文購物車（英文頁是另一個商店）。
# 金額依商店 2026-12-03 價格；商店改價時要一起改這裡的文案。
def _nv(slug, label=None): return str(cart_vid(slug, label))
CART_NUDGES = None
if PROMO:
    CART_NUDGES = dict(
      tag=f'{PROMO.get("icon","")} {PROMO["label"]}（至 {PROMO["ends"]}）',
      up=[dict(k='eye', loose={_nv('eye-patches','1 盒 · 60 片'):1, _nv('eye-patches','3 盒 · 一個月組'):3}, steps=[
            dict(id=_nv('eye-patches','6 盒 · 兩個月組'), n=6, btn='換成 6 盒組', msg={
                 'less':'再加 {more} 盒就送草本眼霜 1 瓶（價值 $59）。換成 6 盒組 $162，比兩個 3 盒（$168）還少 $6。',
                 'same':'同樣 6 盒，換成 6 盒組少付 {save}，還送眼霜。'}),
            dict(id=_nv('eye-patches','9 盒 · 三個月組'), n=9, btn='換成 9 盒組', msg={
                 'from':'再加 {diff} 換 9 盒組：多送眼貼 1 盒，共 10 盒，每晚約 $2.34。',
                 'less':'換成 9 盒組 $234（再加 {diff}）：送草本眼霜 1 瓶，再多送眼貼 1 盒，共 10 盒，每晚約 $2.34。',
                 'cheaper':'換成 9 盒組 $234 反而少付 {save}：送草本眼霜 1 瓶，再多送眼貼 1 盒，共 10 盒。',
                 'same':'同樣 9 盒，換成 9 盒組少付 {save}，還送眼霜＋眼貼 1 盒。'})]),
          dict(k='dentaforte', loose={_nv('dentaforte','1 瓶'):1, _nv('dentaforte','2 瓶'):2}, steps=[
            dict(id=_nv('dentaforte','3 瓶 + 送 1 瓶'), n=4, btn='換成 4 瓶組', msg={
                 '1':'4 瓶 $645，平均每瓶 $161.25；買 3 送 1，約一人 4 個月份量。',
                 'less':'再加 {diff}，多 {more} 瓶（買 3 送 1）。',
                 'cheaper':'換成 4 瓶組反而少付 {save}，還多 {more} 瓶（買 3 送 1）。',
                 'same':'同樣 4 瓶，換成 4 瓶組少付 {save}（買 3 送 1）。'})]),
          dict(k='enerbalance', loose={_nv('enerbalance','1 瓶'):1}, steps=[
            dict(id=_nv('enerbalance','2 瓶 · 第 2 瓶半價'), n=2, btn='換成 2 瓶組', msg={
                 '1':'第 2 瓶 $79：2 瓶 $238，還達到美國 $200 免運。',
                 'same':'同樣 2 瓶，換成 2 瓶組少付 {save}（第 2 瓶半價）。'})]),
          dict(k='serum', loose={_nv('lifting-serum','1 瓶'):1}, steps=[
            dict(id=_nv('lifting-serum','2 瓶 · 第 2 瓶半價'), n=2, btn='換成 2 瓶組', msg={
                 '1':'第 2 瓶 $94：2 瓶 $283，還達到美國 $200 免運。',
                 'same':'同樣 2 瓶，換成 2 瓶組少付 {save}（第 2 瓶半價）。'})])],
      add=[dict(k='eye_cream', id=_nv('eye-cream','1 瓶'), any=[_nv('eye-patches','6 盒 · 兩個月組'), _nv('eye-patches','9 盒 · 三個月組')],
                unless=[_nv('eye-cream','1 瓶'), _nv('eye-cream','2 瓶')], btn='加 1 瓶眼霜',
                msg='一瓶自己用，一瓶給爸媽：再加 1 瓶草本眼霜 $59。'),
           dict(k='trial', id=_nv('eye-patches-trial'), none='eye', btn='加入體驗裝',
                msg='順便放一份 $6 兩晚體驗裝，先試試涼感。')])

def cart_catalog():
    items={}
    for slug in PRODUCT_PAGES:
        if not cart_addable(slug): continue
        p=PRODUCTS[slug]
        if p['handle'] not in SHOPIFY_PRODUCTS: raise SystemExit(f'SHOPIFY_PRODUCTS 缺少 {p["handle"]}')
        pid,title=SHOPIFY_PRODUCTS[p['handle']]
        trial_vid=VARIANT_IDS.get(p.get('trial_handle') or '',{}).get('default')
        one=not p.get('variants')
        for n,price,vid,t,best in cart_variants(slug):
            if vid==trial_vid: continue  # 眼貼頁的「兩晚體驗裝」就是體驗裝商品，用體驗裝那一筆（商品 ID 不同）
            k=str(vid)
            if k in items: continue  # 同一個 variant 有兩個名稱時（例如活動規格），用先出現的
            e=dict(s=slug, n=p['name'], v=n, p=price, img=p['image'], g='eye' if slug in EYE_PATCH_SLUGS else 'other',
                   id=f'shopify_ZZ_{pid}_{vid}', gn=title, c=SERIES[p['series']]['name'])
            if one: e['one']=1
            if slug=='eye-patches-trial': e['max']=1  # 體驗裝每個家庭限購一份（商店規定）
            if t and t in PROMO_TAGS: e['t']=t  # 活動標籤（例如「送眼霜 1 瓶」）：活動結束後由 CSS 隱藏
            if n in PROMO_ONLY.get(slug,()): e['po']=1  # 活動期間才有的規格：活動結束後 main.js 從購物車拿掉
            items[k]=e
    cat={'shop':SHOP, 'free':FREE_SHIP, 'items':items}
    if CART_NUDGES:
        ids=[s['id'] for u in CART_NUDGES['up'] for s in u['steps']]+[i for u in CART_NUDGES['up'] for i in u['loose']]+[a['id'] for a in CART_NUDGES['add']]
        for i in ids:
            if i not in items: raise SystemExit(f'CART_NUDGES 的規格 {i} 不在購物車資料裡')
        cat['nudge']=CART_NUDGES
    return cat

_CART_JS=[]
def cart_js():
    if not _CART_JS:
        _CART_JS.append('/* 由 build-src/build.py 產生，不要手改：購物車用的規格、價格與 GA4 商品資料 */\nwindow.UHF_CART='+json.dumps(cart_catalog(),ensure_ascii=False,separators=(',',':'))+';\n')
    return _CART_JS[0]
def cart_ver(): return hashlib.md5(cart_js().encode('utf8')).hexdigest()[:8]

def product_offers_ld(slug, url):
    # 結構化資料的 offers：有規格選擇的產品用 AggregateOffer（最低～最高價＋各規格），單一規格用 Offer。價格同頁面上的規格選擇
    p=PRODUCTS[slug]; avail="https://schema.org/OutOfStock" if p.get('oos') else "https://schema.org/InStock"
    buy=shop_url(p['handle']) if p.get('handle') else url
    if p.get('variants') and cart_addable(slug):
        vs=cart_variants(slug); prices=[v[1] for v in vs]
        return {"@type":"AggregateOffer","priceCurrency":"USD","lowPrice":f"{min(prices):.2f}","highPrice":f"{max(prices):.2f}","offerCount":len(vs),"availability":avail,"url":buy,
                "offers":[{"@type":"Offer","name":f"{p['name']} {n}","priceCurrency":"USD","price":f"{pr:.2f}","availability":avail,"url":buy} for n,pr,*_ in vs]}
    return {"@type":"Offer","priceCurrency":"USD","price":str(p['price']) if p['price'] else "0","availability":avail,"url":buy}

def site_ld():
    # 首頁結構化資料：品牌（Organization）與網站（WebSite）。地址、信箱與頁尾顯示的一致
    org={"@type":"Organization","@id":SITE_URL+"/#organization","name":"優健堂 UHealthFit","alternateName":["UHealthFit","優健堂"],"legalName":"Uhealth Trading Inc.","url":SITE_URL+"/","logo":LOGO,
         "email":"service@uhealthfit.com","address":{"@type":"PostalAddress","streetAddress":"90 North St, Suite D","addressLocality":"Middletown","addressRegion":"NY","postalCode":"10940","addressCountry":"US"},
         "brand":{"@type":"Brand","name":"WiseQuest"},"sameAs":["https://uhealthfit.com/","https://zh.uhealthfit.com/"]}
    web={"@type":"WebSite","@id":SITE_URL+"/#website","name":"優健堂 UHealthFit × WiseQuest","url":SITE_URL+"/","inLanguage":"zh-Hant","publisher":{"@id":SITE_URL+"/#organization"}}
    return json.dumps({"@context":"https://schema.org","@graph":[org,web]},ensure_ascii=False)

def stats_row(slug):
    st=DETAILS.get(slug,{}).get('stats')
    if not st: return ''
    return '<ul class="pstats">'+''.join(f'<li><b>{esc(a)}</b><span>{esc(b)}</span></li>' for a,b in st)+'</ul>'
def zebra(html):
    # 產品頁中段區塊依出現順序白／米色交替，不受個別區塊有無影響
    n=[0]
    def f(m):
        n[0]+=1; return '<section class="sec'+('' if n[0]%2 else ' bg-cream')+'"'
    return re.sub(r'<section class="sec(?: bg-cream| bg-green-light)?"',f,html)
def showcase_section(slug, rel='../', sc=None):
    sc=sc or DETAILS.get(slug,{}).get('showcase')
    if not sc: return ''
    img=f"{rel}img/{sc['img'][4:]}" if sc['img'].startswith('img:') else sc['img']  # img:檔名 = 本站 build-src/src/img/
    ratio=f' style="aspect-ratio:{sc["ratio"]}"' if sc.get('ratio') else ''
    bl=''.join(f'<li>{esc(x)}</li>' for x in sc.get('bullets',[]))
    return f'''<section class="sec"><div class="wrap showcase">
  <div class="showcase-pic{' fit' if sc.get('ratio') else ''}"{ratio}><img src="{img}" alt="{esc(PRODUCTS[slug]['name'])}" loading="lazy"></div>
  <div><span class="eyebrow">{esc(sc.get('eyebrow','產品介紹'))}</span><h2>{esc(sc['title'])}</h2><p class="lead" style="font-size:16px">{esc(sc.get('text',''))}</p>{f'<ul class="showcase-list">{bl}</ul>' if bl else ''}</div>
</div></section>
'''
def pillars_section(slug):
    pl=DETAILS.get(slug,{}).get('pillars')
    if not pl: return ''
    items=''.join(f'<li><b>{esc(t)}</b><span>{esc(x)}</span></li>' for t,x in pl['items'])
    return f'''<section class="sec bg-cream"><div class="wrap pillars">
  <div class="pillars-pic"><img src="{pl['img']}" alt="{esc(PRODUCTS[slug]['name'])}" loading="lazy"></div>
  <div><span class="eyebrow">{esc(pl.get('eyebrow','養護什麼'))}</span><h2>{esc(pl['title'])}</h2><p class="lead" style="font-size:16px">{esc(pl.get('intro',''))}</p><ol class="pillars-list">{items}</ol></div>
</div></section>
'''
def how_section(slug):
    d=DETAILS.get(slug,{}); hw=d.get('how')
    if not hw: return ''
    eb,h2=d.get('how_title',('使用方式','每天這樣用'))
    steps=''.join(f'<li><span class="how-k">{i+1}</span><b>{esc(t)}</b><span>{esc(x)}</span></li>' for i,(t,x) in enumerate(hw))
    return f'''<section class="sec bg-green-light"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">{esc(eb)}</span><h2>{esc(h2)}</h2></div>
  <ol class="how">{steps}</ol>
</div></section>
'''
def compare_section(slug):
    c=DETAILS.get(slug,{}).get('compare')
    if not c: return ''
    hl=c.get('hl', len(c['cols'])-1)  # 要標示（綠底）的欄位，預設最後一欄
    cls=lambda i: ' class="hl"' if i==hl else ''
    head='<tr><th></th>'+''.join(f'<th{cls(i)}>{esc(x)}</th>' for i,x in enumerate(c['cols']))+'</tr>'
    rows=''.join('<tr><th>'+esc(r[0])+'</th>'+''.join(f'<td{cls(i)}>{esc(v)}</td>' for i,v in enumerate(r[1:]))+'</tr>' for r in c['rows'])
    intro=f'<p class="lead" style="font-size:16px">{esc(c["intro"])}</p>' if c.get('intro') else ''
    note=f'<p class="note" style="margin-top:12px">{esc(c["note"])}</p>' if c.get('note') else ''
    return f'''<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">比較</span><h2>{esc(c['title'])}</h2>{intro}</div>
  <p class="cmp-hint">表格可左右滑動查看 →</p>
  <div class="cmp-wrap"><table class="cmp"><thead>{head}</thead><tbody>{rows}</tbody></table></div>
  {note}
</div></section>
'''

def og_png(url):
    # 社群分享預覽不支援 AVIF：把 uhealthfit.com 的 _optimized/...-1200.avif 換回原始 PNG
    m=re.match(r'(https://uhealthfit\.com)/_optimized/(.+)-\d+\.avif$', url)
    return f'{m.group(1)}/{m.group(2)}.png' if m else url

def head(title, desc, rel, canonical_path, page_id, og_image=None, extra=''):
    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{PROMO_GUARD}
{TRACKING_HEAD_TOP}
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{'<link rel="canonical" href="'+page_url(canonical_path)+'">' if canonical_path else '<meta name="robots" content="noindex">'}
<!--HREFLANG-->
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{og_png(og_image) if og_image else IMG + '/home/all-products-lineup.png'}">
<meta property="og:locale" content="zh_TW">
<link rel="icon" href="{LOGO}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&family=Noto+Sans+TC:wght@400;500;700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{rel}css/style.css?v={CSS_VER}">
{extra}
{TRACKING_HEAD_END}
</head>
<body data-page="{page_id}">
<a class="skip-link" href="#main">跳至主要內容</a>
{TRACKING_BODY_TOP}
'''

def series_products(k):
    # 系列內的產品（含組合），供導覽列與全部產品頁使用
    s=SERIES[k]; return s['products']+([s['trial']] if s.get('trial') else [])+([s['bundle']] if s.get('bundle') else [])

def nav(rel, active=''):
    dd = ''.join(f'<a class="s-{k}" href="{rel}series/{k}.html"><span class="dot"></span><span>{SERIES[k]["name"]}<small>{SERIES[k]["h1"]}</small></span></a>' for k in SERIES_ORDER)
    dd += f'<a class="dd-all" href="{rel}series/index.html">看六大系列匯總 →</a>'
    mob_sub = ''.join(f'<a href="{rel}series/{k}.html">{SERIES[k]["name"]}</a>' for k in SERIES_ORDER)
    pname = lambda p: PRODUCTS[p]['name'].split('（')[0].replace('WiseQuest ','')  # 組合名去掉括號內的品項，選單才不換行
    dd_prod = ''.join(f'<div class="dd-col s-{k}"><a class="dd-h" href="{rel}series/{k}.html"><span class="dot"></span>{SERIES[k]["name"]}</a>'
                      +''.join(f'<a href="{rel}products/{p}.html">{esc(pname(p))}</a>' for p in series_products(k))+'</div>' for k in SERIES_ORDER)
    dd_prod += f'<a class="dd-all" href="{rel}products/index.html">瀏覽全部 {len(PRODUCT_ORDER)} 款產品 →</a>'
    mob_prod = ''.join(f'<span class="sub-h">{SERIES[k]["name"]}</span>'+''.join(f'<a href="{rel}products/{p}.html">{esc(pname(p))}</a>' for p in series_products(k)) for k in SERIES_ORDER)
    def a(href,label,key):
        cls = ' class="active"' if active==key else ''
        return f'<a href="{href}"{cls}>{label}</a>'
    return f'''<div class="topbar"><span class="tb-l">美國地區：眼貼滿 <b>USD $79</b>、其他商品滿 <b>USD $200</b> 免運 · 30 天內未拆封可退 · 官方商店安全結帳</span><span class="tb-s">眼貼滿 <b>$79</b>、其他滿 <b>$200</b> 美國免運 · 30 天可退</span></div>
<header class="nav">
  <div class="wrap">
    <a class="brand" href="{rel}index.html" aria-label="優健堂 UHealthFit 首頁"><img src="{LOGO}" alt="優健堂 UHealthFit" width="101" height="34"></a>
    <nav aria-label="主選單"><ul class="nav-links">
      <li>{a(rel+'index.html','主頁','home')}</li>
      <li>{a(rel+'series/index.html','六大系列','series')}<div class="dd">{dd}</div></li>
      <li>{a(rel+'products/index.html','全部產品','products')}<div class="dd dd-prod">{dd_prod}</div></li>
      <li>{a(rel+'blog/index.html','選購指南','blog')}</li>
      <li>{a(rel+'quiz.html','30 秒測驗','quiz')}</li>
      <li>{a(rel+'about-us.html','關於我們','aboutus')}</li>
      <li>{a(rel+'about.html','黃醫師','about')}</li>
      <li>{a(rel+'faq.html','常見問題','faq')}</li>
    </ul></nav>
    <div class="nav-cta"><a class="lang-switch" href="__ALT__" hreflang="en" lang="en" aria-label="English site">EN</a><a class="btn btn-primary btn-sm" href="{rel}series/index.html">選購系列</a><button class="cart-btn" type="button" data-cart-open aria-label="購物車" aria-haspopup="dialog"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M3 4h2.2l2.1 10.2a1.6 1.6 0 0 0 1.6 1.3h8.4a1.6 1.6 0 0 0 1.6-1.2L20.6 8H6.2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><circle cx="9.5" cy="19.5" r="1.4" fill="currentColor"/><circle cx="17" cy="19.5" r="1.4" fill="currentColor"/></svg><span class="cart-count" hidden>0</span></button><button class="menu-btn" aria-label="開啟選單" aria-expanded="false"><span></span></button></div>
  </div>
  <div class="mobile-menu"><div class="wrap">
    <a href="{rel}index.html">主頁</a>
    <a href="{rel}series/index.html">六大系列</a><div class="sub">{mob_sub}</div>
    <details class="mm-dd"><summary>全部產品</summary><div class="sub">{mob_prod}<a class="sub-all" href="{rel}products/index.html">瀏覽全部產品 →</a></div></details>
    <a href="{rel}blog/index.html">選購指南</a><a href="{rel}quiz.html">30 秒測驗</a><a href="{rel}about-us.html">關於我們</a><a href="{rel}about.html">黃醫師</a><a href="{rel}faq.html">常見問題</a>
    <a href="__ALT__" hreflang="en" lang="en">English</a>
  </div></div>
</header>
<main id="main" tabindex="-1">
'''

def journey(rel, stage, series_key=None, post=None, product=None):
    """客戶旅程「下一步」模組。stage: home / series / product / blog / quiz / about"""
    cards = []
    if stage in ('home','about','faq'):
        cards.append(('STEP 1','還不確定從哪裡開始？','6 題、30 秒，找到最值得先照顧的那一件事，並對應到系列與選購指南。',f'{rel}quiz.html','開始 30 秒測驗'))
        cards.append(('STEP 2','先讀一篇選購指南','我們把每個系列「怎麼選」寫成指南——就算不買，也能更懂自己的身體。',f'{rel}blog/index.html','看選購指南'))
    elif stage=='series' and series_key:
        g=series_guide(series_key)
        cards.append(('讀一讀','這個系列怎麼選',g['excerpt'],f'{rel}blog/{g["slug"]}.html','閱讀指南'))
        cards.append(('不確定？','30 秒找到起點','如果你同時在意好幾件事，先做測驗，我們幫你排序。',f'{rel}quiz.html','開始測驗'))
    elif stage=='blog' and post:
        p=PRODUCTS[post['primary_product']]
        cards.append(('下一步','看對應產品',p['hook']+'——'+p['desc'][:40]+'…',f'{rel}products/{post["primary_product"]}.html','查看產品'))
        cards.append(('或是','30 秒測驗','不只在意這一件事？先做測驗，找到最值得先開始的系列。',f'{rel}quiz.html','開始測驗'))
    elif stage=='product' and product:
        sk=PRODUCTS[product]['series']; g=series_guide(sk)
        cards.append(('延伸閱讀',g['title'][:22]+('…' if len(g['title'])>22 else ''),g['excerpt'],f'{rel}blog/{g["slug"]}.html','閱讀指南'))
        cards.append(('看整個系列',SERIES[sk]['name'],SERIES[sk]['lead'][:48]+'…',f'{rel}series/{sk}.html','前往系列頁'))
    elif stage=='quiz':
        cards.append(('不想測？','直接看六大系列','從最在意的那一件事開始，每個系列都可以單獨開始。',f'{rel}series/index.html','看六大系列'))
        cards.append(('先讀一篇','選購指南','每個系列的「怎麼選」都寫成了指南。',f'{rel}blog/index.html','看選購指南'))
    lm_key=None
    if LEAD_FLOWS_LIVE:
        if stage=='series' and series_key: lm_key=lm_series_key(series_key)
        elif stage=='blog' and post: lm_key=lm_series_key(post['series'])
        elif stage=='product' and product: lm_key=lm_series_key(PRODUCTS[product]['series'])
    pre=lm_inline(lm_key, rel) if lm_key else ''
    # Flow 上線前：下一步區塊放一條連到免費下載頁的小連結
    free=''
    if not LEAD_FLOWS_LIVE:
        fk=None
        if stage=='series' and series_key: fk=lm_series_key(series_key)
        elif stage=='blog' and post: fk=lm_series_key(post['series'])
        elif stage=='product' and product: fk=lm_series_key(PRODUCTS[product]['series'])
        if fk: free=f'<a class="lm-site-link" href="{rel}{LEAD_MAGNETS[fk]["path"]}">{esc(LEAD_MAGNETS[fk]["site_link"])}</a>'
        elif stage in ('home','about','faq'): free='<span class="lm-site-link">免費下載：'+'・'.join(f'<a href="{rel}{x["path"]}">{esc(x["name"])}</a>' for x in LEAD_MAGNETS.values())+'</span>'
    html_cards=''.join(f'<div class="jcard"><div class="k">{k}</div><h3>{esc(t)}</h3><p>{esc(d)}</p><a class="btn btn-ghost btn-sm" href="{h}">{b}</a></div>' for k,t,d,h,b in cards)
    return pre+f'''<section class="sec-tight journey"><div class="wrap">
  <div class="lead-box"><span class="eyebrow">你的下一步</span><h2>開始，比完美更重要</h2><p class="lead" style="font-size:16px">養護是累積出來的。從一件小事開始，剩下的我們陪你慢慢來。</p>{free}</div>
  {html_cards}
</div></section>
'''

def disclaimer():
    return '''<section class="disclaimer" aria-label="免責聲明"><div class="wrap">
<p><b>免責聲明：</b>本站所述膠囊類產品為膳食補充劑，乳霜、精華液與眼貼為日常保養用品，皆非藥品。相關敘述未經美國食品藥物管理局（FDA）評估；本產品不用於診斷、治療、治癒或預防任何疾病。「生產設施具 FDA 登記」指設施登記資訊，不代表 FDA 核准或背書任何產品。</p>
<p>These statements have not been evaluated by the Food and Drug Administration. These products are not intended to diagnose, treat, cure, or prevent any disease.</p>
<p>本站資訊僅供參考，不可取代醫師或其他專業醫療人員的建議；請勿依據本站內容自行診斷或處理任何健康問題。若有或疑似有任何健康問題，請諮詢你的醫療照護人員。使用者分享與買家評價皆為個人經驗，效果因人而異。孕婦、哺乳期、18 歲以下、服藥中或有慢性健康狀況者，使用前請先諮詢醫師。中醫相關敘述為傳統觀點的說明，非醫療診斷。部分情境圖片可能為示意圖；實際包裝可能與圖片略有差異。所有購買於官方商店完成，價格以結帳頁顯示為準。</p>
</div></section>
'''

def footer(rel):
    series_links=''.join(f'<li><a href="{rel}series/{k}.html">{SERIES[k]["name"]}</a></li>' for k in SERIES_ORDER)
    pays=''.join(f'<img src="{IMG}/payment/{p}.svg" alt="{p}">' for p in ['visa','mastercard','american-express','discover','apple-pay','google-pay','shop-pay'])
    return f'''</main>
{disclaimer()}
<footer class="site"><div class="wrap">
  <div><img class="logo" src="{rel}{LOGO_WHITE}" alt="UHealthFit" width="146" height="26"><p>融合傳統智慧與現代科學的健康養護平台。</p><p style="margin-top:10px">Uhealth Trading Inc.<br>90 North St, Suite D, Middletown, NY 10940, USA<br><a href="mailto:service@uhealthfit.com">service@uhealthfit.com</a></p><div class="pay">{pays}</div></div>
  <div><h4>六大系列</h4><ul>{series_links}</ul></div>
  <div><h4>探索</h4><ul><li><a href="{rel}blog/index.html">選購指南</a></li><li><a href="{rel}free/eye-care-7-day.html">免費下載：7 天護眼小計畫</a></li><li><a href="{rel}free/eye-care-guide.html">免費下載：螢幕族護眼自救指南</a></li><li><a href="{rel}free/2027-calendar.html">免費下載：2027 節氣養生月曆</a></li><li><a href="{rel}about.html">研發者・黃醫師</a></li><li><a href="{rel}products/eye-care-trio.html">護眼三寶</a></li></ul></div>
  <div><h4>購買與客服</h4><ul><li><a class="ext" href="{SHOP}">前往官方商店</a></li><li><a class="ext" href="{SHOP}/policies/shipping-policy">運送說明</a></li><li><a class="ext" href="{SHOP}/policies/refund-policy">退貨政策</a></li><li><a class="ext" href="{SHOP}/policies/privacy-policy">隱私權政策</a></li><li><a class="ext" href="{SHOP}/policies/terms-of-service">服務條款</a></li></ul></div>
  <div class="copy">© 2026 Uhealth Trading Inc. 版權所有。本站為 WiseQuest 系列的介紹網站，購買於官方商店完成。</div>
</div></footer>
<button class="to-top" type="button" aria-label="回到頂端" hidden>↑</button>
{lm_popups(rel) if LEAD_FLOWS_LIVE else ''}
<script src="{rel}js/cart-data.js?v={cart_ver()}" defer></script>
<script src="{rel}js/main.js?v={JS_VER}" defer></script>
</body></html>
'''

def sticky(rel):
    return f'<div class="sticky-cta" aria-label="快速行動"><a class="btn btn-ghost" href="{rel}quiz.html">30 秒測驗</a><a class="btn btn-primary" href="{rel}series/index.html">選購系列</a></div>'

def product_card(slug, rel, wide=False, promo=False):
    p=PRODUCTS[slug]
    o=promo_offer(slug) if promo else None
    det=(PROMO.get('detail',{}).get(slug) or o[1]) if o else ''
    promo_line=f'<p class="promo-line card-promo">{PROMO.get("icon","")} {esc(PROMO.get("label","限時優惠"))}｜{esc(o[0])}<small>{esc(det)}；活動至 {PROMO["ends"]} 止</small></p>' if o else ''
    img=promo_img(slug) or p['image']
    badge=f'<span class="badge {p["badge"][0]}">{p["badge"][1]}</span>' if p.get('badge') else ''
    pr = price_str(p); note=p['price_note']
    return f'''<article class="prod{' wide' if wide else ''}">
  <a class="pic" href="{rel}products/{slug}.html">{badge}<img src="{img}" alt="{esc(p['name'])}" loading="lazy"{f' class="promo" data-off-src="{p["image"]}"' if promo_img(slug) else ''}></a>
  <div class="body">
    <div class="name"><a href="{rel}products/{slug}.html">{esc(p['name'])}</a><small>{esc(p['en'])} · {esc(p['made'])}</small></div>
    <div class="hook">{esc(p['hook'])}</div>
    <p class="desc">{esc(p['desc'])}</p>
    <p class="herbs"><b>主要成分：</b>{esc(p['herbs'])}</p>
    {promo_line}<div class="foot"><div class="price">{pr}<small>{esc(note)}</small></div><div style="display:flex;gap:8px"><a class="btn btn-ghost btn-sm" href="{rel}products/{slug}.html">了解</a>{add_btn(slug,'加入購物車','btn btn-primary btn-sm',src='card',alt_label='購買')}</div></div>
  </div>
</article>'''


# ───── 選購指南縮圖：參考 zh.uhealthfit.com 博客文章配圖（2026-10-22 挑選），每篇一張、不重複 ─────
# 未採用疾病聯想太強的畫面（看診、抓癢、馬桶等）；找不到合適的才用商品或品牌情境圖。
def _blog_img(path, width=900): return f'{SHOP_CDN}/articles/{path}&width={width}'
POST_IMAGES = {
 'eye-patch-vs-steam-mask-vs-eye-drops': _blog_img('6e79cd1e0b94426229c58cc80bb26721_b8d47d89-ece5-4fcb-93c1-02afc98f393b.jpg?v=1784110970'),
 'beyond-lutein-eye-care':               _blog_img('c9dac13fffc18fd3e639d59e46699f14_17d6bb59-7edc-4ac0-b61e-988c0d3affaf.jpg?v=1784729594'),
 'eye-patch-how-to-use-guide':           _blog_img('3C.webp?v=1784445802'),
 'eye-care-gift-for-parents':            f'{IMG}/_optimized/concerns/eye-care-1200.avif',
 'eye-patch-ingredients-explained':      shop_img('files/XXT36536.jpg?v=1781960015', 900),
 'melatonin-free-sleep-aid-guide':       _blog_img('0061e896aaa054d2a26531e15f4665f1_26556a12-6c00-445d-9748-6e292f9c592b.jpg?v=1784729443'),
 'stress-daytime-relax-night-sleep':     _blog_img('Uhealth_3_04ff309d-c7e1-4ba4-a9c8-c2569c80fabd.jpg?v=1788305863'),
 'gentle-digestive-support-no-senna':    shop_img('files/26ffef70cacb47ecb0b0b1e2fc667031_3eb53544-8644-47c2-85e1-519efa90b88c.jpg?v=1782815981', 900),
 'bloating-after-sitting-herbal-flow':   _blog_img('4b833d8ed2df5069e87f5e67ab4884f8_aefba7d6-6c86-43f1-bd05-37e3c8d97b95.jpg?v=1784730659'),
 'gum-care-supplement-for-parents':      _blog_img('Uhealth_1_4a866430-080b-436c-9675-5b00208bb3f5.jpg?v=1787836791'),
 'brushing-plus-herbal-support':         _blog_img('Uhealth_3_7a272e3f-62f2-47fc-bb99-68481a91a46a.jpg?v=1790149469'),
 'steroid-free-soothing-cream-guide':    _blog_img('75d0c6b723e108b98dba5d9e3a358a41.webp?v=1784443184'),
 'acne-prone-skin-herbal-cream-guide':   _blog_img('6b8903ce6bbb733467feb660618b47d6.jpg?v=1784124384'),
 'anti-fatigue-look-serum-guide':        shop_img('collections/4_0cd12e86-74cf-4588-b39b-7b5c570db219.jpg?v=1776886625', 900),
 'caffeine-free-energy-herbal-guide':    'https://cdn.shopify.com/s/files/1/0676/4675/0818/files/db7afe76-0eda-4a8e-b8ae-e7633ec3ae0e.jpg?v=1786712333&width=900',  # zh 黑膏滋介紹頁：日常隨餐的情境照
 'winter-tonic-herbal-guide':            _blog_img('1fe980194242617ee83bf7d924b9915f_31870d96-4aef-4f95-905c-ab096322e3d2.png?v=1790143942'),
 'gaozi-paste-vs-capsule':               'https://cdn.shopify.com/s/files/1/0676/4675/0818/files/c4001f0d-6d94-4413-9958-8a31fc2e4367.jpg?v=1786711467&width=900',  # zh 黑膏滋介紹頁主圖：膠囊瓶與草本切片
 'american-ginseng-vs-ginseng':          f'{IMG}/blog/botanical-wellness-hero.png',
}
def post_image(p, rel=None):
    # rel=None：給社群分享與結構化資料用的完整網址；有 rel：頁面內的相對路徑
    if os.path.exists(os.path.join(ROOT,'src','img',f'post-{p["slug"]}.jpg')):
        return (SITE_URL+'/' if rel is None else rel)+f'img/post-{p["slug"]}.jpg'
    if p['slug'] in POST_IMAGES: return POST_IMAGES[p['slug']]
    return pseries(p)['photo'] or SERIES['eye']['photo']

def post_card(p, rel):
    prod=PRODUCTS[p['primary_product']]; s=pseries(p)
    thumb = post_image(p, rel)
    return f'''<article class="post-card s-{p['series']}" data-series="{p['series']}">
  <a class="thumb" href="{rel}blog/{p['slug']}.html" tabindex="-1" aria-hidden="true"><img src="{thumb}" alt="{esc(p['title'])}" loading="lazy"></a>
  <div class="body"><div class="meta"><span class="series-tag s-{p['series']}"><span class="dot"></span>{s['name']}</span><span>· 約 {p['reading_min']} 分鐘</span></div>
  <h3><a href="{rel}blog/{p['slug']}.html">{esc(p['title'])}</a></h3><p>{esc(p['excerpt'])}</p>
  <a class="go" style="color:var(--green);font-weight:700;font-size:14px" href="{rel}blog/{p['slug']}.html">閱讀指南 →</a></div>
</article>'''

def faq_block(items):
    return ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q,a in items)

def faq_ld(items):
    return json.dumps({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in items]},ensure_ascii=False)

def externalize(content):
    # 所有連到 zh.uhealthfit.com 的連結另開新分頁，讓使用者能回到本站
    def fix(m):
        tag=m.group(0)
        if 'target=' in tag: return tag
        return tag[:-1]+' target="_blank" rel="noopener">'
    return re.sub(r'<a\s[^>]*href="https://zh\.uhealthfit\.com[^"]*"[^>]*>', fix, content)

# ───── 中英文對應頁（英文頁在 /en/，由 build_en.py 產生）─────
# ALT：中文頁 ↔ 英文頁的嚴格對應（輸出 hreflang）；ALT_SWITCH：沒有對應頁時，語言切換連結要去哪裡。build_en.register() 會填好兩者。
ALT = {}
ALT_SWITCH = {}
def alt_links(content, path):
    if '__ALT__' not in content and '<!--HREFLANG-->' not in content: return content
    en_page = path.startswith('en/')
    alt = ALT.get(path)
    target = alt or ALT_SWITCH.get(path) or ('index.html' if en_page else 'en/index.html')
    content = content.replace('__ALT__', '/'+target)  # clean_links 會再轉成乾淨網址
    tags = ''
    if alt:
        zh, en = (alt, path) if en_page else (path, alt)
        tags = (f'<link rel="alternate" hreflang="zh-Hant" href="{page_url(zh)}">\n<link rel="alternate" hreflang="en" href="{page_url(en)}">\n'
                f'<link rel="alternate" hreflang="x-default" href="{page_url(en)}">')
    return content.replace('<!--HREFLANG-->', tags)

# ───── 圖片尺寸（避免載入時版面跳動，CLS）─────
# build-src/imgdims.json 記錄每張圖的實際寬高（鍵：外站圖用完整網址，本站圖用 img/檔名）；輸出 HTML 時替沒有寫 width／height 的 <img> 補上。
# 換了圖片或新增圖片後執行 python3 build-src/imgdims.py 更新，再重建。查不到尺寸的圖不補屬性（建置結束時會列出數量）。
IMGDIMS_FILE = os.path.join(ROOT,'imgdims.json')
try: IMG_DIMS = json.load(open(IMGDIMS_FILE,encoding='utf8'))
except Exception: IMG_DIMS = {}
IMG_NODIMS = set()
def img_key(src):
    src=H.unescape(src)
    return src if re.match(r'https?://',src) else re.sub(r'^(?:\.\./)+|^/','',src)
def img_dims(content):
    def fix(m):
        tag=m.group(0)
        if re.search(r'\s(?:width|height)=',tag) or 'data-off-src' in tag: return tag
        src=re.search(r'\ssrc="([^"]+)"',tag)
        if not src or src.group(1).startswith('data:'): return tag
        d=IMG_DIMS.get(img_key(src.group(1)))
        if not d: IMG_NODIMS.add(img_key(src.group(1))); return tag
        end='/>' if tag.endswith('/>') else '>'
        return tag[:-len(end)].rstrip()+f' width="{d[0]}" height="{d[1]}"'+end
    return re.sub(r'<img\b[^>]*>',fix,content)

def write(path, content):
    full=os.path.join(DIST,path); os.makedirs(os.path.dirname(full),exist_ok=True)
    if path.endswith('.html'):
        content=img_dims(clean_links(externalize(alt_links(content, path)), path))
        if not path.endswith('404.html'):
            h=_content_hash(content); e=LASTMOD.get(path)
            if not e or e.get('hash')!=h: LASTMOD[path]={'hash':h,'date':BUILD_DATE}
    open(full,'w',encoding='utf8').write(content)

# ───────────────────────────── 首頁 ─────────────────────────────
def pdp_promo_strip(slug):
    # 手機版產品頁第一屏的活動優惠列（桌機隱藏，桌機的購買框已在首屏）
    o=promo_offer(slug)
    if not o: return ''
    text,pick=(PROMO.get('strip',{}).get(slug) or (o[1],None))
    dp=f' data-pick="{esc(pick)}"' if pick else ''
    return (f'<a class="pdp-promo" href="#buy"{dp}>'
            f'<span class="pp-t">{PROMO.get("icon","")} {esc(PROMO.get("short","限時優惠"))}｜{esc(text)}</span><span class="pp-s">至 {PROMO["ends"]} 止 · 立即選購 ›</span></a>')

def gallery(slug, image=None):
    # 產品頁主圖；有特價圖時特價圖為第一張、原主圖為第二張，以輪播呈現。image：換掉主圖（海外頁的體驗裝）
    p=PRODUCTS[slug]; d=DETAILS.get(slug,{})
    imgs=[x for x in [d.get('promo_image'), image or p['image']] if x]
    cls='gallery'+(' contain' if d.get('gallery_contain') else '')
    if len(imgs)==1:
        return f'<div class="{cls}"><img src="{imgs[0]}" alt="{esc(p["name"])}" width="800" height="800" fetchpriority="high"></div>'
    slides=''.join(f'<div class="gslide"><img src="{u}" alt="{esc(p["name"])}" width="800" height="800"'+(' class="promo"' if u==d.get('promo_image') else '')+(' fetchpriority="high"' if i==0 else ' loading="lazy"')+'></div>' for i,u in enumerate(imgs))
    dots=''.join(f'<button type="button" aria-label="第 {i+1} 張"'+(' aria-current="true"' if i==0 else '')+'></button>' for i in range(len(imgs)))
    return f'<div class="{cls} slides"><div class="slides-track">{slides}</div><button class="slides-prev" type="button" aria-label="上一張">‹</button><button class="slides-next" type="button" aria-label="下一張">›</button><div class="slides-dots">{dots}</div></div>'

def post_promo(p, rel):
    counts={k:len(re.findall(r,p['body'])) for k,r in (PROMO or {}).get('match',{}).items() if promo_offer(k)}
    ks=sorted([k for k,n in counts.items() if n], key=lambda k:-counts[k])
    # 文章所屬系列的活動產品一律列出（例如護眼系列文章：眼貼與眼霜的優惠都顯示），即使內文沒提到
    ks+=[k for k in (PROMO or {}).get('items',[]) if k not in ks and promo_offer(k) and PRODUCTS[k]['series']==p.get('series')]
    if not ks: return ''
    # 主打（PROMO['items'] 第一項，這一檔是眼貼）有列出時一律排第一
    lead=PROMO['items'][0] if PROMO.get('items') else None
    if lead in ks: ks=[lead]+[k for k in ks if k!=lead]
    lis=''.join(f'<li><a href="{rel}products/{k}.html">{esc(promo_offer(k)[1])}</a></li>' for k in ks)
    return f'<div class="post-promo"><b>{PROMO.get("icon","")} {esc(PROMO["title"])}（至 {PROMO["ends"]} 止）</b><ul>{lis}</ul><small>活動至 {PROMO["ends"]} 止；實際優惠以官方商店結帳頁為準。</small></div>'

def post_pbox(p, rel):
    """文章側欄的產品卡（手機版排在文章下方）。
    meta 有 "promo_card": true、主推產品又在活動中時：卡片改推活動規格（PROMO['strip'] 指定的規格，例如眼貼 6 盒送眼霜），
    「加入購物車」直接加入那個規格，和首頁優惠卡一樣；另放一張一般版的卡片，活動結束（promo-over）後才顯示。"""
    slug=p['primary_product']; prod=PRODUCTS[slug]; url=f'{rel}products/{slug}.html'
    def card(cls, price, mid, vid):
        return (f'<div class="pbox{cls}"><img src="{prod["image"]}" alt="{esc(prod["name"])}"><b>{esc(prod["name"])}</b>'
                f'<div class="price">{price}</div>{mid}<a class="btn btn-primary btn-sm btn-block" href="{url}">看產品與成分</a>'
                f'{add_btn(slug,"加入購物車","btn btn-ghost btn-sm btn-block",vid=vid,src="post",alt_label="前往購買",style="margin-top:8px")}</div>')
    normal=lambda cls='': card(cls, price_str(prod), f'<p>{esc(prod["hook"])}</p>', None)
    pick=(PROMO.get('strip',{}).get(slug) or ('',None))[1] if PROMO and p.get('promo_card') and promo_offer(slug) else None
    if not pick or not cart_addable(slug): return normal()
    n,pr,t,_=next(v for v in prod['variants'] if v[0]==pick)
    ship='，已達美國免運門檻' if _money(pr)>=FREE_SHIP['eye' if slug in EYE_PATCH_SLUGS else 'other'] else ''
    mid=(f'<p><span class="promo-deal">{PROMO.get("icon","")} {esc(promo_offer(slug)[0])}</span></p>'
         f'<p>{esc(n)}{"，"+esc(t) if t else ""}{ship}。活動至 {PROMO["ends"]} 止，實際以結帳頁為準。</p>')
    return card(' promo-only', esc(pr), mid, cart_vid(slug,pick))+normal(' promo-fallback')

def promo_series_banner(k, rel):
    b=(PROMO or {}).get('series_banners',{}).get(k)
    if not b: return ''
    d=b['desktop']; m=b['mobile']
    def hots(v, cls):
        pos=lambda r: 'left:{:.2f}%;top:{:.2f}%;width:{:.2f}%;height:{:.2f}%'.format(r[0]/v['w']*100, r[1]/v['h']*100, (r[2]-r[0])/v['w']*100, (r[3]-r[1])/v['h']*100)
        return ''.join(f'<a class="promo-hot {cls}" href="{rel}products/{p}.html" style="{pos(r)}" aria-label="{esc(PRODUCTS[p]["name"])}：{esc(promo_offer(p)[1] if promo_offer(p) else "")}"></a>' for p,r in v['hot'])
    return f'''<section class="promo-wide"><div class="wrap">
  <div class="promo-art">
    <a href="{rel}products/{b['link']}.html" aria-label="{esc(b['alt'])}"><picture>
      <source media="(max-width:700px)" srcset="{rel}img/{m['sm']} 750w, {rel}img/{m['lg']} {m['w']}w" sizes="100vw" width="{m['w']}" height="{m['h']}">
      <img src="{rel}img/{d['lg']}" srcset="{rel}img/{d['sm']} 1200w, {rel}img/{d['lg']} {d['w']}w" sizes="(max-width:1240px) 100vw, 1200px" alt="{esc(b['alt'])}" width="{d['w']}" height="{d['h']}" loading="lazy">
    </picture></a>
    {hots(d,'d')}{hots(m,'m')}
  </div>
  <p class="note promo-note">活動至 {PROMO['ends']} 止；實際價格以官方商店結帳頁為準。</p>
</div></section>
'''

def promo_wide(slug, rel):
    b=(PROMO or {}).get('wide',{}).get(slug)
    if not b: return ''
    return f'''<section class="promo-wide"><div class="wrap">
  <a href="{rel}products/{slug}.html" aria-label="{esc(b['alt'])}"><img src="{rel}img/{b['lg']}" srcset="{rel}img/{b['sm']} 900w, {rel}img/{b['lg']} {b['w']}w" sizes="(max-width:1240px) 100vw, 1200px" alt="{esc(b['alt'])}" width="{b['w']}" height="{b['h']}" loading="lazy"></a>
  <p class="note promo-note">活動至 {PROMO['ends']} 止；實際價格以官方商店結帳頁為準。</p>
</div></section>
'''

def promo_more(rel, skip):
    # 設計橫幅只放一項產品；其餘優惠列在橫幅下方
    others=[k for k in PROMO['items'] if k!=skip and promo_offer(k)]
    if not others: return ''
    chips=''.join(f'<a class="promo-chip" href="{rel}products/{k}.html"><img src="{PRODUCTS[k]["image"]}" alt="{esc(PRODUCTS[k]["name"])}" loading="lazy"><span><b>{esc(re.sub(r"^[A-Za-z]+ ","",PRODUCTS[k]["name"]))}</b><em>{esc(PROMO.get("chips",{}).get(k) or promo_offer(k)[0])}</em></span><span class="go">看優惠 →</span></a>' for k in others)
    head=f'更多{PROMO.get("label","優惠")}' if skip else f'{len(others)} 項{PROMO.get("label","優惠")}'
    return f'<div class="promo-more"><span class="promo-more-h">{head}<small>至 {PROMO["ends"]} 止</small></span><div class="promo-chips">{chips}</div></div>'

def promo_tile(slug, rel, src='promo', eager=False, href=None):
    # 一項優惠的卡片（首頁優惠區、系列頁優惠區、海外頁共用）；href：產品頁網址（預設主站產品頁）
    p=PRODUCTS[slug]; o=promo_offer(slug); det=PROMO.get('detail',{}).get(slug); u=href or f'{rel}products/{slug}.html'
    pick=(PROMO.get('strip',{}).get(slug) or ('',None))[1]  # 活動規格（例如眼貼 6 盒）：按鈕直接把它加入購物車
    if det:
        lazy='' if eager else ' loading="lazy"'  # 首頁／全部產品頁的優惠區在首屏：不延遲載入
        img=f'<img src="{p["image"]}" alt="{esc(p["name"])}"{lazy}>'
        det_html=re.sub(r'（[^（）]*）', lambda m: f'<span class="nw">{m.group(0)}</span>', esc(det))  # 括號裡的單價說明不拆行
        mid=f'<span class="promo-deal">{esc(o[0])}</span><div class="promo-detail">{det_html}</div>'
    else:
        off=round((1-p['price']/p['compare'])*100) if p.get('compare') else None
        img=f'<img src="{promo_img(slug) or p["image"]}" alt="{esc(p["name"])} 特價" class="promo">'
        mid=f'<div class="promo-price">{price_str(p,with_compare=True)}{f"<span class=promo-off>{off}% OFF</span>" if off else ""}</div>'
    return f'''<div class="promo-tile">
      <a class="promo-pic" href="{u}">{img}</a>
      <div class="promo-info"><b><a href="{u}">{esc(p['name'])}</a></b>{mid}
      <div class="promo-cta"><a class="btn btn-ghost btn-sm" href="{u}">了解產品</a>{add_btn(slug,'加入購物車','btn btn-primary btn-sm',vid=cart_vid(slug,pick) if pick and cart_addable(slug) else None,src=src,alt_label='立即搶購')}</div></div>
    </div>'''

def promo_series_offers(k, rel):
    # 系列頁頁首下方：只列這個系列裡正在特價的產品（已有設計橫幅的系列不重複放）
    if not PROMO or PROMO.get('series_banners',{}).get(k): return ''
    prods=SERIES[k]['products']
    if any((PROMO.get('wide') or {}).get(x) for x in prods): return ''
    items=[x for x in PROMO.get('items',[]) if x in prods and promo_offer(x)]
    if not items: return ''
    short=lambda x: (PROMO.get('strip',{}).get(x) or (re.sub(r'^[A-Za-z]+ ','',PRODUCTS[x]['name'])+promo_offer(x)[0],))[0]
    text=f'{"、".join(short(x) for x in items)}，活動至 {PROMO["ends"]} 止；實際價格以官方商店結帳頁為準。'
    cls=' '+PROMO['theme'] if PROMO.get('theme') else ''
    return f'''<section class="promo-banner series{cls}"><div class="wrap">
  <div class="promo-text"><span class="promo-eyebrow">{esc(PROMO['eyebrow'])}</span><h2 class="promo-title">{esc(PROMO['title'])}</h2><p>{esc(text)}</p></div>
  <div class="promo-tiles">{''.join(promo_tile(x, rel, src='series_promo') for x in items)}</div>
</div></section>
'''

def promo_art(rel, a=None):
    # 活動主視覺（PROMO['art']；a＝另一張，例如海外版）：手機用直式圖，其餘用寬版圖；點了捲到下方的優惠產品
    a=a or (PROMO or {}).get('art')
    if not a: return ''
    d=a['desktop']; m=a['mobile']
    ss=lambda v, ext: f'{rel}img/{v["base"]}-{v["sm"]}.{ext} {v["sm"]}w, {rel}img/{v["base"]}-{v["w"]}.{ext} {v["w"]}w'
    sm='calc(100vw - 40px)'; sd='(max-width:1160px) calc(100vw - 40px), 1120px'
    return f'''<a class="promo-art" href="#promo-offers"><picture>
    <source media="(max-width:700px)" type="image/avif" srcset="{ss(m,'avif')}" sizes="{sm}" width="{m['w']}" height="{m['h']}">
    <source media="(max-width:700px)" srcset="{ss(m,'jpg')}" sizes="{sm}" width="{m['w']}" height="{m['h']}">
    <source type="image/avif" srcset="{ss(d,'avif')}" sizes="{sd}">
    <img src="{rel}img/{d['base']}-{d['sm']}.jpg" srcset="{ss(d,'jpg')}" sizes="{sd}" alt="{esc(a['alt'])}" width="{d['w']}" height="{d['h']}" fetchpriority="high">
  </picture></a>
  '''

def promo_banner(rel, art=False):
    # art=True：優惠產品上方加上活動主視覺（首頁、六大系列、全部產品）
    if not PROMO: return ''
    if PROMO.get('banner'):
        b=PROMO['banner']; slug=b['product']; p=PRODUCTS[slug]; d=b['desktop']; m=b['mobile']
        def hots(v, cls):
            pos=lambda r: 'left:{:.2f}%;top:{:.2f}%;width:{:.2f}%;height:{:.2f}%'.format(r[0]/v['w']*100, r[1]/v['h']*100, (r[2]-r[0])/v['w']*100, (r[3]-r[1])/v['h']*100)
            return ''.join(f'<a class="promo-hot {cls}" href="{rel}products/{k}.html" style="{pos(r)}" aria-label="{esc(PRODUCTS[k]["name"])}：{esc(promo_offer(k)[1] if promo_offer(k) else "")}"></a>' for k,r in v['hot'])
        return f'''<section class="promo-hero"><div class="wrap">
  <div class="promo-art">
    <a href="{rel}products/{slug}.html" aria-label="{esc(p['name'])} 限時特價"><picture>
      <source media="(max-width:700px)" srcset="{rel}img/{m['sm']} 750w, {rel}img/{m['lg']} {m['w']}w" sizes="100vw" width="{m['w']}" height="{m['h']}">
      <img src="{rel}img/{d['lg']}" srcset="{rel}img/{d['sm']} 1200w, {rel}img/{d['lg']} {d['w']}w" sizes="(max-width:1240px) 100vw, 1200px" alt="{esc(b['alt'])}" width="{d['w']}" height="{d['h']}" fetchpriority="high">
    </picture></a>
    {hots(d,'d')}{hots(m,'m')}
  </div>
  {promo_more(rel, None)}
  <p class="note promo-note">活動至 {PROMO['ends']} 止；實際價格以官方商店結帳頁為準。</p>
</div></section>
'''
    tiles=''.join(promo_tile(slug, rel, eager=True) for slug in PROMO['items'])
    cls=' one' if len(PROMO['items'])==1 else (' stack' if len(PROMO['items'])>=3 else '')
    if len(PROMO['items'])==4: cls+=' four'  # 四項排成 2×2
    if PROMO.get('theme'): cls+=' '+PROMO['theme']
    art_html=promo_art(rel) if art else ''
    if art_html: cls+=' has-art'
    # 主視覺上已有活動名稱與標題，下方只留一句說明
    head='' if art_html else f'<span class="promo-eyebrow">{esc(PROMO["eyebrow"])}</span><p class="promo-title">{esc(PROMO["title"])}</p>'
    # 主視覺放在淺金色的帶狀區塊（深綠圖配綠底會靠色），下方說明與優惠產品維持綠底
    band=f'<div class="promo-art-band"><div class="wrap">\n  {art_html}</div></div>' if art_html else ''
    return f'''<section class="promo-banner{cls}">{band}<div class="wrap">
  <div class="promo-text"{' id="promo-offers"' if art_html else ''}>{head}<p>{esc(PROMO['text'])}</p></div>
  <div class="promo-tiles">{tiles}</div>
</div></section>
'''

def series_card(k, rel):
    # 系列卡片（首頁與六大系列匯總頁共用）
    return f'''<a class="scard s-{k}" href="{rel}series/{k}.html"><div class="scard-pic">{series_card_img(k, rel)} loading="lazy"></div><span class="series-tag"><span class="dot"></span>{SERIES[k]['en']}</span><h3>{SERIES[k]['name']}</h3><div class="hook">{SERIES[k]['h1']}</div><p>{esc(SERIES[k]['lead'][:60])}…</p><div class="items">{'・'.join(PRODUCTS[s]['name'].replace('WiseQuest ','') for s in SERIES[k]['products'])}</div><span class="go">看系列 →</span></a>'''

def build_home():
    rel=''
    series_cards=''.join(series_card(k,rel) for k in SERIES_ORDER)
    posts=''.join(post_card(p,rel) for p in [POST_BY_SLUG[s] for s in ['eye-patch-vs-steam-mask-vs-eye-drops','melatonin-free-sleep-aid-guide','gum-care-supplement-for-parents']])
    featured=''.join(product_card(s,rel) for s in ['eye-patches','calmoon','dentaforte'])
    art=bool((PROMO or {}).get('art'))
    # 節日區塊的位置在活動結束後改放月曆名單入口（XN26 漏斗藍圖：1/6 起首頁改放月曆）；活動期間先藏起來，過了 end_at 由 CSS 顯示
    cal=lm_inline('solar-calendar-2027', rel, cls='promo-fallback' if PROMO else '')
    body=f'''
{promo_banner(rel, art=True)}{cal}<section class="hero"><div class="wrap">
  <div><span class="eyebrow">優健堂 UHealthFit × WiseQuest · 醫師研發草本保健</span>
    <h1>不壓制、不依賴，<br><em>從根源支持身體</em></h1>
    <p class="lead">護眼、固齒、舒眠、順暢、肌膚、活力——六大日常養護系列，由中國中西醫結合執業醫師黃醫師研發。傳統草本配方、現代萃取工藝，美國・日本製造，成分全部公開。</p>
    <div class="hero-cta"><a class="btn btn-primary" href="quiz.html">30 秒找到我的起點</a><a class="btn btn-ghost" href="series/index.html">直接看六大系列</a></div>
    <ul class="hero-trust"><li>無添加 · 非轉基因</li><li>第三方純度檢測</li><li>全植物膠囊 · 全素</li></ul>
  </div>
  <div class="hero-visual cutout"><picture><source type="image/avif" srcset="{IMG}/_optimized/all-products-product-shot-wide-800.avif 800w, {IMG}/_optimized/all-products-product-shot-wide-1200.avif 1200w, {IMG}/_optimized/all-products-product-shot-wide-1448.avif 1448w" sizes="(max-width:900px) 100vw, 600px"><source type="image/webp" srcset="{IMG}/_optimized/all-products-product-shot-wide-800.webp 800w, {IMG}/_optimized/all-products-product-shot-wide-1200.webp 1200w, {IMG}/_optimized/all-products-product-shot-wide-1448.webp 1448w" sizes="(max-width:900px) 100vw, 600px"><img src="{IMG}/all-products-product-shot-wide.png" alt="WiseQuest 全系列產品，膠囊瓶、乳霜罐、精華液與眼貼盒" width="1448" height="1086"{'' if art else ' fetchpriority="high"'}></picture></div>
</div></section>
<section class="trustbar" aria-label="品質保證"><div class="wrap"><ul>
  <li>美國・日本製造<small>cGMP 規範生產</small></li><li>第三方純度檢測<small>成品送驗</small></li><li>成分全部公開<small>每一味都查得到</small></li><li>無添加 · 非轉基因<small>無人工色素、防腐劑</small></li><li>執業醫師研發<small>二十年臨床經驗</small></li><li>30 天未拆封可退<small>service@uhealthfit.com</small></li>
</ul></div></section>

<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">六大系列 · 11 款產品</span><h2>從最在意的那一件事開始</h2><p class="lead">每個系列都可以單獨開始，也可以彼此搭配。點進系列頁，看怎麼選、怎麼用、怎麼開始。</p></div>
  <div class="grid-3">{series_cards}</div>
</div></section>

<section class="sec bg-cream"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">為什麼是草本日常養護</span><h2>現代生活，常常把身體排在最後</h2><p class="lead">一天盯螢幕十個小時、晚睡、外食、壓力停不下來——身體會用各種小訊號提醒我們。即時舒緩很重要；但長期的日常養護，是另一件值得開始的事。</p></div>
  <div class="grid-3">
    <div class="card white"><div class="num">01</div><h3>訊號，不只是訊號</h3><p>長時間用眼後的乾澀疲勞感、換季時容易敏感的肌膚、難以放鬆的夜晚、久坐後的腹脹——它們往往是生活型態累積出來的結果。</p></div>
    <div class="card white"><div class="num">02</div><h3>舒緩當下，也要照顧長期</h3><p>市面上多數方案專注於「這一刻舒服一點」。我們尊重這些選擇，也認為日常養護值得有自己的位置。</p></div>
    <div class="card white"><div class="num">03</div><h3>一套邏輯，六個系列</h3><p>以中醫的整體觀看待身體，用傳統使用數百年的草本、搭配現代萃取與品質檢測，把「日常養護」做成每天做得到的小習慣。</p></div>
  </div>
  <div class="pull">「身體一直在努力照顧你。現在，換我們照顧它。」<small>WiseQuest 品牌理念 · 草本是支持，不是取代身體；我們尊重現代醫學，也珍惜傳統草本智慧。</small></div>
</div></section>

<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">常見的起點</span><h2>三個常見的起點</h2></div>
  <div class="pgrid">{featured}</div>
</div></section>

<section class="sec bg-green-light"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">選購指南</span><h2>先懂怎麼選，再決定要不要買</h2><p class="lead">我們把每個系列「市面上有哪些選項、各自負責什麼、選購時該看什麼」寫成指南。就算最後沒有購買，也希望你更懂自己的身體。</p></div>
  <div class="bgrid">{posts}</div>
  <p style="margin-top:22px"><a class="btn btn-ghost" href="blog/index.html">看全部 {len(POSTS)} 篇選購指南</a></p>
</div></section>

<section class="sec doctor bg-dark"><div class="wrap">
  <div><img src="{IMG}/home/dr-h.png" alt="黃醫師 Dr. Huang，中國中西醫結合執業醫師" loading="lazy"></div>
  <div><span class="eyebrow">研發者 · 黃醫師 Dr. Huang</span><h2>由一位看了二十年「整個人」的醫師研發</h2>
  <p>黃醫師是中國中西醫結合執業醫師、中醫全科醫師，擁有二十年臨床經驗與草本配方研發專長。她師從多位國家級名老中醫、各科教授與清末御醫傳人；臨床涉及內科、皮膚科、婦科、兒科，並專研中醫美容二十年，自主研發的中藥化妝品曾獲國家發明專利。</p>
  <blockquote>「很多時候讓症狀暫時消失，不等於身體真的恢復。我想做的，是幫身體重新找回自己健康的狀態——用承傳千年的草本經驗，幫助身體恢復平衡。」<footer>— 黃醫師 · WiseQuest 配方研發者</footer></blockquote>
  <a class="btn btn-light" href="about.html">認識黃醫師與品牌理念</a></div>
</div></section>

<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">購買流程</span><h2>在這裡了解，到官方商店安全結帳</h2><p class="lead">本站專注於幫你「選對」；選好的產品先加入購物車，再一次到我們的官方商店完成結帳。整個流程三步：</p></div>
  <div class="steps">
    <div class="step"><div class="k">1</div><h3>在本站選好產品與規格</h3><p>看系列頁、單品頁與選購指南，確定適合自己的起點與用量。</p><div class="why">不確定？做 30 秒測驗。</div></div>
    <div class="step"><div class="k">2</div><h3>加入購物車，一次結帳</h3><p>不同產品可以放進同一個購物車，按「前往結帳」到官方商店付款；支援 Visa、Mastercard、Apple Pay、Google Pay、PayPal、Shop Pay 等。</p><div class="why">美國眼貼滿 $79、其他商品滿 $200 免運。</div></div>
    <div class="step"><div class="k">3</div><h3>48 小時內出貨</h3><p>工作日 48 小時內處理並寄出出貨通知；30 天內未拆封可退。</p><div class="why">有問題隨時來信 service@uhealthfit.com。</div></div>
  </div>
</div></section>

<section class="sec"><div class="wrap"><div class="offer-box">
  <div class="l"><span class="eyebrow">最低門檻的開始</span><h2>先試兩個晚上，再決定要不要走下去</h2><p>護眼系列的入口，是一包兩晚份的草本冷敷眼貼體驗裝——日本製造、不含防腐劑，剛好夠你感受它適不適合自己的睡前習慣。</p>
    <div class="big">$6<small> / 兩晚體驗裝</small></div>
    <ul><li>日本製造 · 不入眼 · 不含防腐劑 · 過敏回報極少（依品牌內部客服紀錄）</li><li>喜歡再升級：1 盒 $29.90 · 3 盒一個月組 $84（推薦入門）</li><li>所有商品 30 天內未拆封可退</li></ul>
    {add_btn('eye-patches-trial','$6 體驗裝加入購物車','btn btn-accent',src='home_trial',alt_label='以 $6 體驗兩晚')}</div>
  <div class="r"><img src="{shop_img('files/free-trial-package.jpg?v=1758563648',700)}" alt="WiseQuest 草本冷敷眼貼兩晚體驗裝" loading="lazy"></div>
</div></div></section>
{journey(rel,'home')}
{sticky(rel)}
<script type="application/ld+json">{site_ld()}</script>
'''
    write('index.html', head('優健堂 UHealthFit × WiseQuest｜醫師研發草本保健 · 護眼・肌膚・固齒・元氣・睡眠・腸胃','由中國中西醫結合執業醫師黃醫師研發的 WiseQuest 草本保健系列：草本冷敷眼貼、草本明目膠囊、護齒膠囊、助眠膠囊、通腹膠囊、舒緩修護霜等。美國・日本製造，成分全部公開，$6 試用裝起。',rel,'index.html','home')+nav(rel,'home')+body+footer(rel))

# ───────────────────────────── 系列頁 ─────────────────────────────
def build_series():
    for k in SERIES_ORDER:
        s=SERIES[k]; rel='../'
        cards=''.join(product_card(p,rel,wide=(len(s['products'])==1),promo=True) for p in s['products'])
        bundle=''
        if s.get('bundle'):
            b=PRODUCTS[s['bundle']]
            bundle=f'''<div class="pull" style="margin-top:24px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:14px;align-items:center"><div>{esc(s['combo'][0])}：{esc(s['combo'][1])}</div><a class="btn btn-primary btn-sm" href="{rel}products/{s['bundle']}.html">看護眼三寶組合</a></div>'''
        else:
            bundle=f'''<div class="pull" style="margin-top:24px">{esc(s['combo'][0])}<small style="font-size:15px;color:var(--ink)">{esc(s['combo'][1])}</small></div>'''
        posts=''.join(post_card(p,rel) for p in POSTS if p['series']==k)
        reframe=''.join(f'<div class="card white"><div class="num">0{i+1}</div><h3>{esc(t)}</h3><p>{esc(d)}</p></div>' for i,(t,d) in enumerate(s['reframe']))
        sits=''.join(f'<li>{esc(x)}</li>' for x in s['situations'])
        others=''.join(f'<a class="scard s-{o}" href="{rel}series/{o}.html"><div class="scard-pic">{series_card_img(o, rel)} loading="lazy"></div><span class="series-tag"><span class="dot"></span>{SERIES[o]["en"]}</span><h3>{SERIES[o]["name"]}</h3><div class="hook">{SERIES[o]["h1"]}</div><span class="go">看系列 →</span></a>' for o in SERIES_ORDER if o!=k)
        body=f'''
{series_hero(k,rel)}
{promo_series_banner(k, rel)}{''.join(promo_wide(x, rel) for x in s['products'])}{promo_series_offers(k, rel)}<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">如果你也是這樣</span><h2>這個系列為誰而做</h2></div>
  <div class="grid-2" style="align-items:start">
    <ul class="hero-trust" style="display:grid;gap:12px;margin:0;font-size:16px">{sits}</ul>
    <div class="timeline" style="margin:0"><div class="ic">⏱</div><div><b>關於時間，我們寧願第一天就說清楚：</b>草本日常養護是累積型的，建議規律使用。效果因人而異；把它當作一個生活習慣來持續。</div></div>
  </div>
</div></section>

<section class="sec bg-cream"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">我們的思路</span><h2>先理解，再選擇</h2></div>
  <div class="grid-3">{reframe}</div>
</div></section>

<section class="sec" id="products"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">{s['name']} · 產品</span><h2>怎麼選、怎麼用</h2><p class="lead">價格為美金（USD），點「加入購物車」可以和其他產品一起到官方商店結帳；點「了解」看完整成分、用法與常見問題。</p></div>
  <div class="pgrid{' pgrid-1' if len(s['products'])==1 else ''}">{cards}</div>
  {bundle}
  <p class="note" style="margin-top:18px;text-align:center">膠囊類為膳食補充劑、外用品為日常保養品，皆非藥品，不用於診斷、治療、治癒或預防任何疾病。效果因人而異。</p>
</div></section>

<section class="sec bg-green-light"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">選購指南</span><h2>關於{s['short']}，先讀這幾篇</h2></div>
  <div class="bgrid">{posts}</div>
</div></section>

<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">常見問題</span><h2>關於{s['name']}</h2></div>
  <div class="faq-list">{faq_block(s['faq'])}</div>
</div></section>
{journey(rel,'series',series_key=k)}
<section class="sec"><div class="wrap"><div class="sec-head"><span class="eyebrow">其他系列</span><h2>同一套邏輯，六個系列</h2></div><div class="grid-3">{others}</div></div></section>
{sticky(rel)}
<script type="application/ld+json">{faq_ld(s['faq'])}</script>
'''
        write(f'series/{k}.html', head(f'{s["name"]}｜{s["h1"]} · 優健堂 UHealthFit × WiseQuest', s['lead'][:150], rel, f'series/{k}.html', f'series-{k}', og_image=s['photo'])+nav(rel,'series')+body+footer(rel))

# ───────────────────────────── 單品頁 ─────────────────────────────
def pdp_buy(p, slug):
    # 產品頁購買區：規格選擇、主按鈕、體驗裝按鈕、底部浮動列按鈕。美國產品頁與海外落地頁共用
    url=pdp_buy_url(p,slug)
    variants=''
    if p.get('variants'):
        if p.get('oos') or p.get('page_url'):
            variants='<ul class="variants">'+''.join(f'<li class="{"best" if best else ""}"><span>{esc(n)}{vtag(t)}</span><b>{pr}</b></li>' for n,pr,t,best in p['variants'])+'</ul><p class="note">規格於官方商店商品頁選擇；價格以結帳頁顯示為準。</p>'
        else:
            for n,*_ in p['variants']:
                if n not in VARIANT_IDS.get(p['handle'],{}): raise SystemExit(f'VARIANT_IDS 缺少 {p["handle"]} 的規格「{n}」')
            variants=(f'<fieldset class="variants pick"><legend>選擇規格</legend>'+''.join(f'<label class="{"best" if best else ""}"><input type="radio" name="v-{slug}" value="{esc(n)}" data-href="{cart_url(p["handle"],n)}" data-vid="{VARIANT_IDS[p["handle"]][n]}" data-price="{pr}"{" checked" if best else ""}{" data-promo-only" if n in PROMO_ONLY.get(slug,()) else ""}{" data-off-default" if OFF_DEFAULT.get(slug)==n else ""}><span>{esc(n)}{vtag(t)}{vbadge(slug,n)}</span><b>{pr}</b></label>' for n,pr,t,best in p['variants'])+'</fieldset>'+per_night(slug))
    trial=''
    if p.get('trial_handle'):
        ts=trial_slug(p)
        trial=add_btn(ts,'先從 $6 兩晚體驗裝開始','btn btn-ghost btn-block',src='pdp_trial',style='margin-top:8px') if ts else f'<a class="btn btn-ghost btn-block ext" style="margin-top:8px" data-product="{slug}-trial" href="{cart_url(p["trial_handle"])}">先從 $6 兩晚體驗裝開始</a>'
    oos='<p class="note" style="margin-top:10px;color:#B84F08"><b>目前補貨中。</b>商品頁會顯示最新庫存狀態；也可以先讀選購指南，或看同系列的其他產品。</p>' if p.get('oos') else ''
    buy_label='前往護眼三寶組合頁' if p.get('is_bundle') else ('查看補貨狀態' if p.get('oos') else p.get('buy_label','立即購買'))
    direct='/cart/' in url  # 購買按鈕直接進結帳（cart permalink）
    picker=variants.startswith('<fieldset')
    best_label,best_price=next(((n,pr) for n,pr,t,b in p['variants'] if b),(p['variants'][0][0],p['variants'][0][1])) if picker else ('','')
    addable=cart_addable(slug)
    dv=f' data-variant="{esc(best_label)}"' if picker else ''
    sel=f' <span class="bb-sel">· {best_price}</span>' if picker else ''
    if addable:
        # 主按鈕：加入購物車（可和其他產品一起結帳）；旁邊保留「直接結帳」只買這一項（cart permalink）。換規格時 main.js 同步兩個按鈕
        best_vid=cart_vid(slug, best_label if picker else None)
        main_btn=(f'<div class="buy-row"><button type="button" class="btn btn-primary add-cart" data-add="{best_vid}" data-product="{slug}" data-src="pdp">加入購物車{sel}</button>'
                  f'<a class="btn btn-ghost buy-now ext" data-product="{slug}"{dv} href="{url}">直接結帳</a></div>')
        bar_btn=f'<button type="button" class="btn btn-primary add-cart" data-add="{best_vid}" data-product="{slug}" data-src="buybar">加入購物車</button>'
    else:
        main_btn=f'<a class="btn btn-primary btn-block ext" data-product="{slug}"{dv} href="{url}">{buy_label}{sel}</a>'
        bar_btn=f'<a class="btn btn-primary ext" data-product="{slug}"{dv} href="{url}">{"查看組合" if p.get("is_bundle") else buy_label}</a>'
    return dict(url=url, variants=variants, picker=picker, trial=trial, oos=oos, addable=addable, main_btn=main_btn, bar_btn=bar_btn, best_label=best_label, best_price=best_price)

def build_products():
    for slug in PRODUCT_PAGES:
        p=PRODUCTS[slug]; s=SERIES[p['series']]; rel='../'
        b=pdp_buy(p,slug)
        url,variants,picker,trial,oos,addable,main_btn,bar_btn,best_label,best_price=(b[k] for k in ('url','variants','picker','trial','oos','addable','main_btn','bar_btn','best_label','best_price'))
        cross=''.join(product_card(c,rel) for c in p['cross'])
        yes=''.join(f'<li>{esc(x)}</li>' for x in p['yes']); no=''.join(f'<li>{esc(x)}</li>' for x in p['no'])
        posts=[q for q in POSTS if q['series']==p['series']]
        pr=price_str(p, with_compare=True)
        ld=json.dumps({"@context":"https://schema.org","@type":"Product","name":p['name'],"image":p['image'],"description":p['desc'],"brand":{"@type":"Brand","name":"WiseQuest"},"url":page_url(f"products/{slug}.html"),"offers":product_offers_ld(slug, url)},ensure_ascii=False) if not p.get('is_bundle') else ''
        body=f'''
{pdp_promo_strip(slug)}<section class="pdp"><div class="wrap">
  {gallery(slug)}
  <div>
    <div class="crumbs"><a href="{rel}index.html">首頁</a><span>›</span><a href="{rel}series/{p['series']}.html">{s['name']}</a><span>›</span><span>{esc(p['name'])}</span></div>
    <span class="series-tag s-{p['series']}"><span class="dot"></span>{s['name']}</span>
    <h1>{esc(p['name'])}</h1><div class="en">{esc(p['en'])} · {esc(p['made'])}</div>
    <div class="hook">{esc(p['hook'])}</div>
    <div class="buybox" id="buy">
      {f'<div class="promo-line">{PROMO.get("icon","")} {esc(PROMO.get("label","限時優惠"))}｜{esc(promo_offer(slug)[1])}<small>活動至 {PROMO["ends"]} 止；實際優惠以官方商店結帳頁為準</small></div>' if promo_offer(slug) else ''}
      <div class="row"><div class="price">{pr}<small>{esc(p['price_note'])} · USD</small></div>{'<span class="badge badge-oos">補貨中</span>' if p.get('oos') else ('<span class="badge badge-star">單次購買 · 無訂閱</span>' if not p.get('is_bundle') else '<span class="badge badge-star">招牌組合</span>')}</div>
      {variants if picker else ''}
      {main_btn}
      {trial}{oos}
      <ul class="micro"><li>安全結帳</li><li>{p['ship_note'] if p.get('ship_note') else ('美國 '+('眼貼滿 $79' if slug in EYE_PATCH_SLUGS else '滿 $200')+' 免運')}</li><li>48 小時內出貨</li><li>30 天未拆封可退</li></ul>
      {'' if picker else variants}
      {f'<p class="note">加入購物車可以和其他產品一起結帳；「直接結帳」只買這一項。結帳在官方商店完成，價格以結帳頁顯示為準。也可以先看<a class="ext" href="{shop_url(p["handle"])}" style="text-decoration:underline">官方商店商品頁</a>。</p>' if addable else ''}
      <ol class="flow"><li><b>選規格</b>{'在上方選擇數量／組合' if picker else ('加入購物車或直接結帳' if addable else '在商品頁選擇數量／組合')}</li><li><b>安全結帳</b>Visa・Apple Pay・PayPal・Shop Pay</li><li><b>收到貨</b>工作日 48 小時內出貨</li></ol>
    </div>
    {stats_row(slug)}
    <p class="desc">{esc(p['long'])}</p>
    <ul class="facts"><li>{esc(p['form'])}</li><li>{esc(p['spec'])}</li><li>成分全部公開 · 第三方純度檢測</li><li>30 天內未拆封可退</li></ul>
  </div>
</div></section>
<!--zebra-->{showcase_section(slug)}
{compare_section(slug)}
{pillars_section(slug)}
<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">適合誰</span><h2>這款適合你嗎？</h2></div>
  <div class="who"><div class="box yes"><h3>適合</h3><ul>{yes}</ul></div><div class="box no"><h3>不適合或請先諮詢醫師</h3><ul>{no}</ul></div></div>
</div></section>
{ingredients_section(slug)}
<section class="sec bg-cream"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">成分與用法</span><h2>你知道自己每天用的是什麼</h2></div>
  <div class="spec">
    <div class="box"><h3>成分</h3><ul><li><b>草本成分</b><span>{esc(p['herbs'])}</span></li><li><b>其他成分</b><span>{esc(p['actives'])}</span></li><li><b>製造</b><span>{esc(p['made'])}</span></li><li><b>劑型</b><span>{esc(p['form'])}</span></li></ul></div>
    <div class="box"><h3>用法與注意</h3><ul><li><b>建議用法</b><span>{esc(p['usage'])}</span></li><li><b>規格</b><span>{esc(p['spec'])}</span></li><li><b>注意事項</b><span>{esc(p['caution'])}</span></li></ul></div>
  </div>
  <div class="timeline"><div class="ic">⏱</div><div><b>誠實的期待：</b>草本日常養護是累積型的，建議規律使用。效果因人而異；若一開始沒有太多感覺，這是正常的。</div></div>
</div></section>
{how_section(slug)}{demo_section(slug)}
{reviews_section(slug)}<!--/zebra-->
<section class="sec bg-green-light"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">常見問題</span><h2>購買前，你可能想知道</h2></div>
  <div class="faq-list">{faq_block(p['faq'])}</div>
</div></section>

<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">搭配推薦</span><h2>常一起選的產品</h2></div>
  <div class="pgrid">{cross}</div>
</div></section>
{journey(rel,'product',product=slug)}
<div class="buybar"><div class="wrap"><div class="t"><span class="price">{best_price if picker else pr}</span>{f'<span class="bb-promo">{PROMO.get("icon","")} {esc(promo_offer(slug)[0])}</span>' if promo_offer(slug) else ''}<span class="bb-name">{esc(p['name'])} · {esc(best_label if picker else p['price_note'])}</span></div>{bar_btn}</div></div>
<script type="application/ld+json">{faq_ld(p['faq'])}</script>
{('<script type="application/ld+json">'+ld+'</script>') if ld else ''}
'''
        body=re.sub(r'<!--zebra-->(.*?)<!--/zebra-->',lambda m:zebra(m.group(1)),body,flags=re.S)
        write(f'products/{slug}.html', head(f'{p["name"]}｜{p["hook"]} · 優健堂 × WiseQuest', p['desc'], rel, f'products/{slug}.html', f'product-{slug}', og_image=p['image'])+nav(rel,'products')+body+footer(rel))

# ───────────────────────────── 部落格 ─────────────────────────────
def build_blog():
    rel='../'
    chips='<div class="chips"><button class="chip on" data-f="all">全部</button>'+''.join(f'<button class="chip" data-f="{k}">{SERIES[k]["short"]}</button>' for k in SERIES_ORDER)+('<button class="chip" data-f="general">日常保健</button>' if any(p['series']=='general' for p in POSTS) else '')+'</div>'
    cards=''.join(post_card(p,rel) for p in POSTS)
    body=f'''
<section class="hero"><div class="wrap" style="grid-template-columns:1fr"><div>
  <div class="crumbs"><a href="{rel}index.html">首頁</a><span>›</span><span>選購指南</span></div>
  <span class="eyebrow">選購指南 · {len(POSTS)} 篇</span><h1>先懂怎麼選，再決定要不要買</h1>
  <p class="lead" style="max-width:760px">我們把每個系列「市面上有哪些選項、各自負責什麼、選購時該看什麼、怎麼開始」寫成指南。每篇都誠實交代時間與不適合的人。就算最後沒有購買，也希望你更懂自己的身體、少一點焦慮。</p>
</div></div></section>
<section class="sec"><div class="wrap">{chips}<div class="bgrid">{cards}</div></div></section>
{journey(rel,'quiz')}
{sticky(rel)}
'''
    write('blog/index.html', head('選購指南｜護眼、固齒、睡眠、消化、肌膚、活力怎麼選 · 優健堂 × WiseQuest',f'{len(POSTS)} 篇草本保健選購指南：眼貼 vs 蒸氣眼罩、無褪黑素助眠、不含番瀉葉腸道保健、全家常備舒緩霜、幫爸媽選口腔保健品……先懂怎麼選，再決定要不要買。',rel,'blog/index.html','blog')+nav(rel,'blog')+body+footer(rel))
    for p in POSTS:
        prod=PRODUCTS[p['primary_product']]; s=pseries(p)
        related=''.join(post_card(q,rel) for q in POSTS if q['slug']!=p['slug'] and q['series']==p['series'])
        more=''.join(post_card(q,rel) for q in POSTS if q['series']!=p['series'])[:0]
        ld=json.dumps({"@context":"https://schema.org","@type":"Article","headline":p['title'],"description":p['description'],"image":post_image(p),"datePublished":p.get('date',TODAY),**({"dateModified":p['updated']} if p.get('updated') else {}),"author":{"@type":"Organization","name":"優健堂 UHealthFit"},"publisher":{"@type":"Organization","name":"優健堂 UHealthFit","logo":{"@type":"ImageObject","url":LOGO}}},ensure_ascii=False)
        body=f'''
<section class="sec" style="padding-top:clamp(28px,4vw,52px)"><div class="wrap">
  <div class="article-head">
    <div class="crumbs"><a href="{rel}index.html">首頁</a><span>›</span><a href="{rel}blog/index.html">選購指南</a><span>›</span><a href="{rel}series/{p['series'] if p['series']!='general' else 'index'}.html">{s['name']}</a></div>
    <span class="series-tag s-{p['series']}"><span class="dot"></span>{s['name']} · 選購指南</span>
    <h1>{esc(p['title'])}</h1>
    <div class="meta"><span>優健堂編輯部 · 內容依黃醫師臨床觀點與品牌產品資料整理</span><span>約 {p['reading_min']} 分鐘</span><span>更新 {p.get('updated') or p.get('date',TODAY)}</span></div>
  </div>
  {f'<div class="article-cover"><img src="{post_image(p, rel)}" alt="{esc(p["title"])}" width="1200" height="675" fetchpriority="high"></div>' if 'img/post-' in post_image(p, rel) else ''}
  <div class="article-layout">
    <article class="article">
      {post_promo(p, rel)}
      {p['body']}
      <div class="disc-inline"><b>免責聲明：</b>本文為一般性資訊與選購觀點，不構成醫療建議；文中產品為膳食補充劑或日常保養品，非藥品，不用於診斷、治療、治癒或預防任何疾病。中醫相關敘述為傳統觀點的說明。效果因人而異；孕婦、哺乳期、服藥中或有健康疑慮者請先諮詢醫師。</div>
    </article>
    <aside class="aside">
      {post_pbox(p, rel)}
      {lm_side(lm_series_key(p['series']), rel)}
      <div class="tbox"><h3>這篇在講什麼</h3><ul><li>市面選項各自負責什麼</li><li>選購時看的 4 件事</li><li>WiseQuest 的對應做法</li><li>誠實的期待與何時該就醫</li></ul></div>
      <div class="tbox" style="background:var(--green-light)"><h3>不只在意這一件事？</h3><p style="font-size:14px;color:var(--ink-2);margin-bottom:10px">30 秒測驗幫你排序最值得先開始的系列。</p><a class="btn btn-ghost btn-sm btn-block" href="{rel}quiz.html">開始測驗</a></div>
    </aside>
  </div>
  <div class="related"><div class="sec-head"><span class="eyebrow">延伸閱讀</span><h2>同系列的另一篇</h2></div><div class="bgrid">{related}</div></div>
</div></section>
{journey(rel,'blog',post=p)}
{sticky(rel)}
<script type="application/ld+json">{ld}</script>
'''
        write(f'blog/{p["slug"]}.html', head(f'{p["title"]} · 優健堂 × WiseQuest', p['description'], rel, f'blog/{p["slug"]}.html', f'blog-{p["slug"]}', og_image=post_image(p))+nav(rel,'blog')+body+footer(rel))

# ───────────────────────────── 測驗 ─────────────────────────────
QUIZ = [
 ('先問一個最實際的：一天裡，你有多少時間盯著螢幕？',[('8 小時以上，眼睛到下午就很乾、很累',{'eye':3}),('4–8 小時，偶爾會覺得疲勞',{'eye':2,'vitality':1}),('不多，螢幕不是我的主要困擾',{})]),
 ('晚上躺下之後，通常是什麼狀態？',[('腦子還在跑，很難放鬆',{'sleep':3}),('睡得著，但早上醒來不覺得有休息到',{'sleep':2,'vitality':1}),('大致安穩',{})]),
 ('久坐一整天、或外食應酬之後，肚子的感覺是？',[('常常頂著一股氣、不太順',{'digestive':3}),('偶爾會脹，吃清淡一點就好',{'digestive':1}),('很少有感覺',{})]),
 ('最近照鏡子，最在意的是？',[('看起來很累、暗沉、沒精神',{'skin':2,'vitality':2}),('換季時容易敏感、乾燥脫皮，或容易長痘',{'skin':3}),('還好，沒有特別在意',{})]),
 ('關於牙齒與牙齦——',[('我或家中長輩想為牙齦長期健康多做一點',{'dental':3}),('有在認真刷牙，暫時沒想太多',{'dental':1}),('不是我現在的重點',{})]),
 ('如果只能先開始一件事，你希望它是？',[('不用改變生活、睡前就能做的',{'eye':2,'sleep':1}),('每天隨餐一次、養成習慣就好',{'dental':1,'digestive':1,'vitality':1}),('一罐放在家裡、全家都用得到的',{'skin':2}),('先讓自己白天有精神、晚上能放鬆',{'sleep':2,'vitality':2})]),
]
def build_quiz():
    rel=''
    EBOOKS_JSON=esc(json.dumps({k:{'title':v['title'],'url':f"{SITE_URL}/{v['file']}"} for k,v in EBOOKS.items()},ensure_ascii=False))
    steps=''
    for i,(q,opts) in enumerate(QUIZ):
        btns=''.join(f'<button type="button" data-w=\'{json.dumps(w,ensure_ascii=False)}\'><span class="l">{"ABCD"[j]}</span><span>{esc(t)}</span></button>' for j,(t,w) in enumerate(opts))
        steps+=f'<div class="qstep{" on" if i==0 else ""}"><span class="eyebrow">第 {i+1} 題 / {len(QUIZ)}</span><h2>{esc(q)}</h2><div class="qopts">{btns}</div></div>'
    results=''
    for k in SERIES_ORDER:
        s=SERIES[k]; posts=[p for p in POSTS if p['series']==k]; main=PRODUCTS[s['products'][0]]
        results+=f'''<div data-r="{k}" style="display:none">
  <div class="rhead"><span class="dot" style="background:{s['color']}"></span><span class="eyebrow">你的起點</span></div>
  <h2 style="font-size:clamp(22px,3vw,30px);margin-bottom:8px">{s['name']}：{esc(s['h1'])}</h2>
  <p class="lead" style="font-size:16px">{esc(s['lead'])}</p>
  <div class="rgrid">
    <div class="rbox"><img src="{main['image']}" alt="{esc(main['name'])}"><h3>從這一款開始</h3><p><b>{esc(main['name'])}</b> — {esc(main['hook'])}</p><a class="btn btn-primary btn-sm" href="{rel}products/{s['products'][0]}.html">看產品</a></div>
    <div class="rbox"><h3>先讀這篇選購指南</h3><p>{esc(posts[0]['title'])}</p><p style="font-size:13px">{esc(posts[0]['excerpt'])}</p><a class="btn btn-ghost btn-sm" href="{rel}blog/{posts[0]['slug']}.html">閱讀指南</a></div>
  </div>
  <p><a href="{rel}series/{k}.html" style="color:var(--green);font-weight:700">看整個{s['name']} →</a></p>
</div>'''
    second=''.join(f'<span data-r2="{k}" style="display:none">其次是 <a href="{rel}series/{k}.html" style="color:var(--green);font-weight:700">{SERIES[k]["name"]}</a>。</span>' for k in SERIES_ORDER)
    body=f'''
<section class="hero"><div class="wrap" style="grid-template-columns:1fr"><div style="text-align:center;max-width:760px;margin:0 auto">
  <span class="eyebrow">30 秒測驗 · 6 題</span><h1>找到最值得先開始的那一件事</h1>
  <p class="lead">同時在意好幾件事很正常。這 6 題幫你排序，結果會直接對應到系列、產品與選購指南。不需註冊、結果立即顯示；完成後還可以免費領取黃醫師的電子書指南。僅供參考，不作為醫療診斷。</p>
</div></div></section>
<section class="sec" style="padding-top:0;margin-top:-20px"><div class="wrap"><div class="quiz-wrap"><div class="qcard" id="quiz">
  <div class="qprog"><i></i></div>
  {steps}
  <div class="qresult">
    {results}
    <p class="note" style="margin-top:6px">{second} 結果依你的回答排序，僅供參考。 <button type="button" class="qagain">重新測驗</button></p>
    <div class="email-box ebook-box">
      <div class="ebook-row">
        <div class="ebook-pic"><img data-eb="eye-care" src="{rel}img/ebook-eye-care-cover.jpg" alt="《螢幕族護眼自救指南》封面" width="240" height="311" loading="lazy"><img data-eb="body-balance" src="{rel}img/ebook-body-balance-cover.jpg" alt="《現代人身體調養指南》封面" width="240" height="320" loading="lazy" style="display:none"></div>
        <div class="ebook-copy"><span class="eyebrow">免費電子書 · 黃醫師</span>
          <div data-eb="eye-care"><h3>《螢幕族護眼自救指南》</h3><ul><li>眼睛為什麼越來越累：眨眼、過熱、眼藥水三個關鍵</li><li>門診最常見的 5 個護眼誤區</li><li>每天能做的 7 件小事、4 種用眼類型對照，加上居家養護小貼士</li></ul></div>
          <div data-eb="body-balance" style="display:none"><h3>《現代人身體調養指南》</h3><ul><li>眼睛、睡眠、腸胃、生活：四大面向 16 項身體訊號清單</li><li>對照你的狀態，知道這個月該先照顧哪裡</li><li>七天微調養計畫，小到一定做得到</li></ul></div>
          <p class="ebook-note">{'留下 Email，指南 PDF 會連同你的測驗結果寄到信箱。' if EBOOK_EMAIL_FLOW_LIVE else '留下 Email，立即取得指南 PDF 下載連結。'}</p>
        </div>
      </div>
      <form data-klaviyo-company="{KLAVIYO_COMPANY}" data-klaviyo-list="{KLAVIYO_LIST}" data-ebooks='{EBOOKS_JSON}' novalidate><input type="hidden" name="quiz_result" value=""><input type="hidden" name="lead_magnet" value="body-balance"><label class="sr-only" for="quiz-email">Email</label><input type="email" id="quiz-email" name="email" placeholder="你的 Email" required autocomplete="email" inputmode="email"><button class="btn btn-primary btn-sm" type="submit">免費領取</button></form>
      <p class="consent">送出即表示你同意收到優健堂的健康養護內容與會員消息 Email，可隨時取消訂閱。詳見 <a class="ext" href="https://zh.uhealthfit.com/zh-hant-us/policies/privacy-policy" style="text-decoration:underline">隱私權政策</a>。</p>
      <div class="email-ok">{'✓ 已寄出！請留意信箱（沒看到的話，查看一下垃圾郵件匣）。也可以' if EBOOK_EMAIL_FLOW_LIVE else '✓ 已收到你的 Email！指南已經準備好，'}<a class="ebook-dl" href="#" target="_blank" rel="noopener">{'現在直接下載 PDF →' if EBOOK_EMAIL_FLOW_LIVE else '點這裡下載 PDF →'}</a></div>
    </div>
  </div>
  <div class="qnav"><button type="button" class="qback" style="visibility:hidden">← 上一題</button><span class="note">僅供參考 · 非醫療診斷</span></div>
</div></div></div></section>
{journey(rel,'quiz')}
'''
    write('quiz.html', head('30 秒測驗｜找到最值得先開始的養護系列 · 優健堂 × WiseQuest','6 題、30 秒，從護眼、固齒、睡眠、消化、肌膚、活力中找到最值得先開始的那一件事，並對應到產品與選購指南。',rel,'quiz.html','quiz')+nav(rel,'quiz')+body+footer(rel))

# ───────────────────────────── 關於 / FAQ ─────────────────────────────
def build_about():
    rel=''
    body=f'''
<section class="sec doctor bg-dark doctor-top"><div class="wrap">
  <div><img src="{IMG}/home/dr-h.png" alt="黃醫師 Dr. Huang，中國中西醫結合執業醫師"></div>
  <div><div class="crumbs"><a href="index.html">首頁</a><span>›</span><span>黃醫師</span></div><span class="eyebrow">研發者 · 黃醫師 Dr. Huang</span><h1>由一位看了二十年「整個人」的醫師研發</h1>
  <p>黃醫師是中國中西醫結合執業醫師，中醫全科醫師，擁有二十年臨床經驗與草本配方研發專長。她師從多位國家級名老中醫、各科教授與清末御醫傳人，學習中醫針藥特色療法；作為全科中醫師，臨床涉及內科、皮膚科、婦科、兒科，對消化系統疾病、心理睡眠疾病、神經系統疾病、呼吸系統疾病、循環系統疾病、泌尿生殖系統疾病、皮膚科常見病與痛症等均有豐富的臨床經驗，並專研中醫醫美二十年，自主研發的中藥化妝品曾獲國家發明專利。</p>
  <blockquote>「中醫講治未病，在身體逐漸衰老的過程中會發生很多衰老相關的疾病，中醫抗衰就顯得尤為重要。很多時候讓症狀暫時消失，不等於身體真的恢復。我想做的，是幫身體重新找回自己健康的狀態——用承傳千年的草本經驗，幫助身體恢復平衡。」<footer>— 黃醫師</footer></blockquote>
  <ul class="checks"><li><div>生產設施具 FDA 登記<small>核查企業與生產設施的 FDA 登記資訊（登記不等於 FDA 核准）</small></div></li><li><div>天然／有機來源成分<small>優先選擇來源清楚的草本與植物成分</small></div></li><li><div>專業經驗配方<small>以臨床觀點對應現代人的常見日常需求</small></div></li><li><div>品質安全把關<small>原料、生產、第三方純度檢測三道關卡</small></div></li><li><div>價格合理親民<small>讓長期保健更容易持續</small></div></li><li><div>只說有依據的事<small>不誇大、不神化草本、不製造焦慮</small></div></li></ul></div>
</div></section>
<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">品牌理念</span><h2>不壓制、不依賴，從根源支持身體</h2><p class="lead">我們相信，真正的健康，不只是沒有疾病，而是擁有一個平衡的身體、一顆安定的心，以及面對生活的力量。我們尊重現代醫學，也珍惜傳統草本智慧。</p></div>
  <div class="grid-4">
    <div class="card"><div class="num">尊重自然</div><h3>Respect Nature</h3><p>相信身體本有自我調節力；草本是支持，幫助身體恢復平衡。</p></div>
    <div class="card"><div class="num">尊重專業</div><h3>Respect Science</h3><p>尊重現代醫學證據，也珍惜傳統草本臨床經驗，開放而嚴謹。</p></div>
    <div class="card"><div class="num">關懷每一個人</div><h3>Care for People</h3><p>我們希望通過養護好物的分享，真正的幫到每個人、少一點焦慮。</p></div>
    <div class="card"><div class="num">分享知識</div><h3>Share Knowledge</h3><p>養護知識的分享，讓人理解自己的身體，如何保持平衡健康的狀態，而不是害怕或者繼續放任不管。</p></div>
  </div>
  <div class="pull">「身體一直在努力照顧你。現在，換我們照顧它。」<small>每一篇內容動筆前後，我們都問自己三個問題：它真實嗎？它對讀者真的有幫助嗎？它對得起初心嗎？</small></div>
</div></section>
{journey(rel,'about')}
{sticky(rel)}
'''
    write('about.html', head('研發者黃醫師 Dr. Huang｜WiseQuest 草本保健研發者 · 優健堂 UHealthFit','WiseQuest 草本保健全系列由中國中西醫結合執業醫師、中醫全科醫師黃醫師研發，二十年臨床經驗與草本配方研發專長。不壓制、不依賴，從根源支持身體。',rel,'about.html','about')+nav(rel,'about')+body+footer(rel))

ABOUT_US_PICKS = [
 ('生產廠商核查','核查企業與生產設施的登記與品質資訊，例如 FDA 設施登記（登記不等於 FDA 核准）。'),
 ('天然來源成分','優先選擇來源清楚的天然植物與草本成分，成分全部公開。'),
 ('專業經驗配方','由黃醫師以二十年臨床經驗設計，針對現代人日常的健康需求。'),
 ('品質安全把關','重視生產流程與品質標準：依 cGMP 規範生產，並經第三方純度檢測。'),
 ('價格合理親民','兼顧品質與價格，讓好的保健更容易長期持續。'),
]
def build_about_us():
    rel=''
    picks=''.join(f'<div class="card white"><div class="num">0{i+1}</div><h3>{esc(t)}</h3><p>{esc(d)}</p></div>' for i,(t,d) in enumerate(ABOUT_US_PICKS))
    series=''.join(f'<a class="scard s-{k}" href="series/{k}.html"><div class="scard-pic">{series_card_img(k, rel)} loading="lazy"></div><span class="series-tag"><span class="dot"></span>{SERIES[k]["en"]}</span><h3>{SERIES[k]["name"]}</h3><div class="hook">{SERIES[k]["h1"]}</div><span class="go">看系列 →</span></a>' for k in SERIES_ORDER)
    body=f'''
<section class="hero"><div class="wrap">
  <div><div class="crumbs"><a href="index.html">首頁</a><span>›</span><span>關於我們</span></div><span class="eyebrow">關於優健堂 UHealthFit</span>
  <h1>優質健康，選擇更安心</h1><p class="lead">優健堂 UHealthFit 由具有中醫與健康專業背景的人士，結合健康產品開發與製造領域的經驗共同發起。我們是 WiseQuest 品牌的官方網路商店，由美國紐約的 Uhealth Trading Inc. 經營。</p>
  <div class="hero-cta"><a class="btn btn-primary" href="products/index.html">瀏覽全部產品</a><a class="btn btn-ghost" href="about.html">認識研發者黃醫師</a></div></div>
  <div class="hero-visual"><img src="{IMG}/home/all-products-lineup.png" alt="WiseQuest 全系列產品陳列"></div>
</div></section>
<section class="sec"><div class="wrap" style="max-width:860px">
  <div class="sec-head"><span class="eyebrow">我們的起點</span><h2>為現代生活，找到更好的健康選擇</h2></div>
  <p class="lead" style="font-size:17px">現代生活帶來越來越多常見的健康需求：長時間盯螢幕的雙眼、越來越難放鬆的夜晚、久坐外食後不太順的腸胃、總覺得不夠用的精神，還有換季時反覆的肌膚狀態。</p>
  <p class="lead" style="font-size:17px">所以我們想做一件簡單但重要的事：從現代人真實的日常需求出發，找到更值得長期選擇的保健產品——並把成分、用法與時間，誠實地說清楚。</p>
</div></section>
<section class="sec doctor bg-dark"><div class="wrap">
  <div><img src="{IMG}/home/dr-h.png" alt="黃醫師 Dr. Huang，中國中西醫結合執業醫師" loading="lazy"></div>
  <div><span class="eyebrow">研發者 · 黃醫師 Dr. Huang</span><h2>WiseQuest 全系列，由黃醫師研發</h2>
  <p>黃醫師是中國中西醫結合執業醫師、中醫全科醫師，擁有二十年臨床經驗與草本配方研發專長。WiseQuest 的每一款產品——護眼、肌膚、固齒、元氣、睡眠到腸胃——都由她以中醫整體觀設計配方，再交由現代工藝製造。</p>
  <p>她看了二十年「整個人」，而不只是單一的症狀；這也是 WiseQuest 配方的共同起點：不壓制、不依賴，從根源支持身體。</p>
  <div class="hero-cta" style="margin-top:22px"><a class="btn btn-light" href="about.html">認識黃醫師與品牌理念</a></div></div>
</div></section>
<section class="sec bg-cream"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">天然來源 × 專業配方</span><h2>我們怎麼選產品</h2><p class="lead">我們相信，傳統草本智慧與現代健康理念可以彼此結合。我們在意的不只是「天然」兩個字，還有成分從哪裡來、如何搭配、產品如何製造，以及能不能為日常健康帶來實際的價值。</p></div>
  <div class="grid-5">{picks}</div>
</div></section>
<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">專注現代人的日常健康</span><h2>六大系列，從最在意的那一件事開始</h2><p class="lead">我們目前關注六個常見的日常健康需求，也會持續尋找更適合現代生活、能融入日常保健習慣的產品。</p></div>
  <div class="grid-3">{series}</div>
</div></section>
<section class="sec bg-green-light"><div class="wrap" style="max-width:860px">
  <div class="sec-head"><span class="eyebrow">我們相信</span><h2>好的健康產品，不應該複雜</h2></div>
  <div class="pull" style="margin-top:0">「好的健康產品，不應該複雜，也不應該高不可攀。」<small>優健堂希望透過更好的甄選、更透明的資訊與更合理的價格，讓高品質的保健成為更多人的日常選擇。</small></div>
  <p class="lead" style="margin-top:22px">客服信箱 <a href="mailto:service@uhealthfit.com" style="color:var(--green);font-weight:700">service@uhealthfit.com</a>；訂單、運送與退貨，請見 <a href="faq.html" style="color:var(--green);font-weight:700">常見問題</a>。</p>
</div></section>
{journey(rel,'about')}
{sticky(rel)}
'''
    write('about-us.html', head('關於我們｜優健堂 UHealthFit，WiseQuest 品牌官方網路商店','優健堂 UHealthFit 由具中醫與健康專業背景的人士發起，是 WiseQuest 品牌的官方網路商店，由美國紐約 Uhealth Trading Inc. 經營；WiseQuest 全系列由黃醫師研發。',rel,'about-us.html','about-us')+nav(rel,'aboutus')+body+footer(rel))

FAQS = {
 '產品與使用':[('這些產品是藥嗎？可以取代我現在的治療或藥物嗎？','不是。膠囊類為膳食補充劑，乳霜、精華液與眼貼為日常保養品，都不是藥品，也不能取代醫師的診斷、治療或處方。若你正在服藥、懷孕或哺乳、或有任何健康疑慮，請在使用前先諮詢醫師或藥師。'),('多久會有感覺？','草本日常養護是累積型的，建議規律使用。效果因人而異，我們不做任何時效或結果的保證。'),('膠囊怎麼吃？需要一直吃下去嗎？','每瓶 180 粒約一個月份，建議每天兩次、每次三粒，隨餐服用（Calmoon 建議午餐後與睡前一小時）。全植物膠囊、全素。建議規律使用，當作每天的日常養護。'),('可以同時用好幾個系列嗎？','可以依需要搭配（例如護眼三寶）。若同時使用多種補充劑或正在服藥，請先與醫師或藥師討論。'),('眼貼會進到眼睛裡嗎？會過敏嗎？','眼貼貼在眼周肌膚上，不入眼。日本製造、不含防腐劑，過敏回報極少（依品牌內部客服紀錄）。第一次使用前建議先做局部皮膚測試；孕婦請勿使用。')],
 '品質與製造':[('產品在哪裡製造？成分安全嗎？','草本冷敷眼貼於日本製造；膠囊、乳霜與精華液於美國依 cGMP 規範生產，生產設施具 FDA 登記（登記不等於 FDA 核准）。產品經第三方純度檢測，成分全部公開，無人工色素與防腐劑、非轉基因。'),('「FDA 登記」是什麼意思？','指我們核查相關企業與生產設施在 FDA 的登記資訊。這與「FDA 核准」不同——膳食補充劑與化妝品不經 FDA 上市前核准。'),('素食者可以吃嗎？','膠囊類皆為全植物膠囊，全素。')],
 '購買、運送與退貨':[('在這個網站可以直接結帳嗎？','本站專注於幫你「選對」，付款在我們的官方商店完成：把產品加入本站的購物車，按「前往結帳」就會帶著購物車裡的所有產品到官方商店安全結帳（支援 Visa、Mastercard、Apple Pay、Google Pay、PayPal、Shop Pay 等）。只買一項時，也可以在產品頁按「直接結帳」。'),('運費與到貨時間？','訂單於 48 小時內（工作日）處理。美國地區：眼貼滿 USD $79 免運、其他商品滿 USD $200 免運；未達門檻時運費於結帳頁顯示。眼貼與其他商品由不同倉庫出貨，可能分開送達。'),('可以退貨嗎？','收到商品後 30 天內，未拆封、封條完整並附原始包裝的商品可申請退貨；基於衛生考量，已拆封的個人護理商品無法退貨。請先來信 service@uhealthfit.com 取得退貨指引。'),('商店顯示的幣別是美金嗎？','本站所有購買連結都會帶你到官方商店的美國市場（USD）頁面，價格與本站標示一致；若你在美國以外結帳，系統可能依配送地切換幣別，實際金額以結帳頁顯示為準。')],
 '關於平台':[('優健堂 UHealthFit 和 WiseQuest 是什麼關係？','優健堂 UHealthFit 是專注於健康與保健產品的平台，由美國紐約的 Uhealth Trading Inc. 經營；WiseQuest 是平台上由黃醫師研發的草本保健系列。'),('30 秒測驗的結果準嗎？','測驗依你的回答為六個系列排序，目的是幫你找到「先從哪裡開始」，僅供參考，不是醫療診斷。')],
}
def build_series_index():
    rel='../'
    cards=''.join(series_card(k,rel) for k in SERIES_ORDER)
    organs=''.join(f'<a class="scard s-{k}" href="{rel}series/{k}.html"><span class="series-tag"><span class="dot"></span>{SERIES[k]["organ"]}</span><h3>{SERIES[k]["name"]}</h3><div class="hook">{SERIES[k]["h1"]}</div><span class="go">看系列 →</span></a>' for k in SERIES_ORDER)
    body=f'''
{promo_banner(rel, art=True)}<section class="hero"><div class="wrap" style="grid-template-columns:1fr"><div>
  <div class="crumbs"><a href="{rel}index.html">首頁</a><span>›</span><span>六大系列</span></div>
  <span class="eyebrow">六大系列 · {len(PRODUCT_ORDER)} 款產品</span><h1>從最在意的那一件事開始</h1>
  <p class="lead" style="max-width:760px">護眼保健、肌膚健康、固齒健齦、元氣活力、睡眠健康、腸胃舒暢——每個系列都可以單獨開始，也可以彼此搭配。不確定從哪裡開始？先做 30 秒測驗。</p>
  <div class="hero-cta"><a class="btn btn-primary" href="{rel}quiz.html">30 秒找到我的起點</a><a class="btn btn-ghost" href="{rel}products/index.html">直接看全部產品</a></div>
</div></div></section>
<section class="sec" style="padding-top:0"><div class="wrap"><div class="grid-3">{cards}</div></div></section>
<section class="sec bg-cream"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">中醫整體觀 × 現代工藝</span><h2>一套邏輯，六個系列</h2><p class="lead">中醫傳統認為身體各部位彼此牽連。每個系列的配方邏輯，都從這張「整體地圖」出發；再以現代萃取濃縮、第三方純度檢測、成分全部公開。</p></div>
  <div class="grid-3">{organs}</div>
</div></section>
{journey(rel,'home')}
{sticky(rel)}
'''
    write('series/index.html', head('六大系列｜護眼・肌膚・固齒・元氣・睡眠・腸胃 · 優健堂 UHealthFit × WiseQuest','優健堂 WiseQuest 六大日常養護系列：護眼保健、肌膚健康、固齒健齦、元氣活力、睡眠健康、腸胃舒暢。每個系列都可以單獨開始，也可以彼此搭配。',rel,'series/index.html','series-index')+nav(rel,'series')+body+footer(rel))

def build_products_index():
    rel='../'
    chips='<div class="chips">'+''.join(f'<a class="chip" href="#{k}">{SERIES[k]["name"]}</a>' for k in SERIES_ORDER)+'</div>'
    secs=''
    for i,k in enumerate(SERIES_ORDER):
        sv=SERIES[k]; ps=series_products(k)
        cards=''.join(product_card(p,rel,wide=(len(ps)==1)) for p in ps)
        secs+=f'''<section class="sec{' bg-cream' if i%2 else ''}" id="{k}"><div class="wrap">
  <div class="sec-head"><span class="series-tag s-{k}"><span class="dot"></span>{sv['name']} · {esc(sv['tag'])}</span><h2>{esc(sv['h1'])}</h2><p class="lead">{esc(sv['lead'])} <a href="{rel}series/{k}.html" style="color:var(--green);font-weight:700;white-space:nowrap">看{sv['name']}系列介紹 →</a></p></div>
  <div class="pgrid{' pgrid-1' if len(ps)==1 else ''}">{cards}</div>
</div></section>
'''
    body=f'''
{promo_banner(rel, art=True)}<section class="hero"><div class="wrap" style="grid-template-columns:1fr"><div>
  <div class="crumbs"><a href="{rel}index.html">首頁</a><span>›</span><span>全部產品</span></div>
  <span class="eyebrow">全部產品 · {len(PRODUCT_ORDER)} 款</span><h1>全部產品，一頁看完</h1>
  <p class="lead" style="max-width:760px">依六大系列整理。點「了解」看完整成分、用法與常見問題；點「加入購物車」可以和其他產品一起到官方商店結帳。價格為美金（USD），以結帳頁為準。</p>
  {chips}
</div></div></section>
{secs}
<section class="sec"><div class="wrap"><p class="note" style="text-align:center">膠囊類為膳食補充劑、外用品為日常保養品，皆非藥品，不用於診斷、治療、治癒或預防任何疾病。效果因人而異。</p></div></section>
{journey(rel,'home')}
{sticky(rel)}
'''
    write('products/index.html', head('全部產品｜護眼・肌膚・固齒・元氣・睡眠・腸胃 · 優健堂 × WiseQuest','WiseQuest 草本保健全部產品：依六大系列整理，成分、用法與價格一頁看完，到官方商店安全結帳。',rel,'products/index.html','products')+nav(rel,'products')+body+footer(rel))

def build_faq():
    rel=''
    groups=''.join(f'<div class="faq-group"><h3>{g}</h3>{faq_block(items)}</div>' for g,items in FAQS.items())
    allq=[q for items in FAQS.values() for q in items]
    body=f'''
<section class="hero"><div class="wrap" style="grid-template-columns:1fr"><div><div class="crumbs"><a href="index.html">首頁</a><span>›</span><span>常見問題</span></div><span class="eyebrow">常見問題</span><h1>購買前，你可能想知道</h1><p class="lead" style="max-width:720px">關於產品、品質、購買流程與平台的常見問題。找不到答案？來信 service@uhealthfit.com。</p></div></div></section>
<section class="sec"><div class="wrap"><div class="faq-list">{groups}</div></div></section>
{journey(rel,'faq')}
{sticky(rel)}
<script type="application/ld+json">{faq_ld(allq)}</script>
'''
    write('faq.html', head('常見問題｜產品、品質、購買與退貨 · 優健堂 × WiseQuest','WiseQuest 草本保健常見問題：是不是藥、多久有感、怎麼吃、在哪裡製造、如何購買與退貨。',rel,'faq.html','faq')+nav(rel,'faq')+body+footer(rel))

def build_404():
    # Cloudflare Pages 會用根目錄的 404.html 回應不存在的網址（HTTP 404）。資產與連結用根路徑，任何深度的網址都能正確載入。
    rel='/'
    body=f'''
<section class="hero"><div class="wrap">
  <div><span class="eyebrow">404 · 找不到這一頁</span>
    <h1>這個網址不存在，<br><em>但你要找的東西可能還在</em></h1>
    <p class="lead">網址可能已經更動，或輸入時有誤。你可以回首頁，或從下面的入口重新開始。</p>
    <div class="hero-cta"><a class="btn btn-primary" href="/">回首頁</a><a class="btn btn-ghost" href="/series/">看六大系列</a><a class="btn btn-ghost" href="/blog/">選購指南</a></div>
  </div>
</div></section>
'''
    write('404.html', head('找不到這一頁 · 優健堂 UHealthFit × WiseQuest','這個網址不存在。回到優健堂 UHealthFit × WiseQuest 首頁，或瀏覽六大系列與選購指南。',rel,None,'404')+nav(rel,'')+body+footer(rel))

# ───────────────────────────── 免費下載（Lead magnet）─────────────────────────────
# 兩個免費下載頁給廣告打：free/eye-care-7-day、free/2027-calendar。頁面只做一件事：收 Email。
# 每個下載品有自己的 Klaviyo List，Flow 以「加入該 List」觸發（7 天護眼：8 封；月曆：1 封寄送信）。
# 廣告落地頁不進 sitemap、加 noindex（避免和選購指南搶搜尋）。
LM_EYE_HABITS = [
 (1,'20-20-20','每看螢幕 20 分鐘，望向約 6 公尺外 20 秒。'),
 (2,'完整眨眼＋螢幕擺好','每小時完整眨眼 10 次；螢幕略低於視線、約一臂遠。'),
 (3,'環境不乾','冷氣出風口不直吹臉，桌上放一杯水。'),
 (4,'眼睛下班時間','睡前 30 分鐘放下手機，閉眼或貼眼貼休息。'),
 (5,'一杯溫熱茶飲','喝一杯溫熱的茶飲，給自己一段休息。'),
 (6,'眼周保濕','洗臉後輕拍保濕，白天用眼空檔補一次。'),
 (7,'到戶外看遠','走到戶外 15 分鐘，看看遠方的綠色。'),
]
LM_EYE_ICONS = ['👀','😌','💧','🌙','🍵','🧴','🌳']  # 7 天護眼每天的小圖示
LM_SEASONS = [('春','spring',[2,3,4]),('夏','summer',[5,6,7]),('秋','autumn',[8,9,10]),('冬','winter',[11,12,1])]
LM_TERMS = [  # (月, 節氣, 節氣, 這個月的一句話)
 (1,'小寒','大寒','最冷的月份，保暖與休息最重要'),(2,'立春','雨水','春天來了，從作息開始舒展'),
 (3,'驚蟄','春分','溫差大，穿衣與睡眠都要穩'),(4,'清明','穀雨','踏青與花粉季，眼睛也要照顧'),
 (5,'立夏','小滿','入夏，午後小憩讓下午更有精神'),(6,'芒種','夏至','白天最長，防曬與保濕並重'),
 (7,'小暑','大暑','最熱的月份，冷飲與冷氣都要適量'),(8,'立秋','處暑','入秋，肌膚與作息一起調整'),
 (9,'白露','秋分','中秋時節，飯後散步十分鐘'),(10,'寒露','霜降','空氣變乾，眼睛與肌膚多一點保濕'),
 (11,'立冬','小雪','入冬與感恩節，好好吃飯、好好休息'),(12,'大雪','冬至','歲末與冬至，早點休息'),
]
LEAD_MAGNETS = {
 'eye-7day': dict(
   list='T6wWLP', path='free/eye-care-7-day.html', pdf='downloads/eye-care-7-day-checklist.pdf',
   cover='img/lm-eye-cover.jpg', cover_w=696, cover_h=900, name='7 天護眼小計畫',  # 網頁用縮圖；原圖在 downloads/eye-care-7-day-checklist-cover.jpg
   title='免費領取｜7 天護眼小計畫：螢幕族的 7 個小習慣 · 優健堂 UHealthFit',
   desc='每天一個簡單的護眼小習慣，不花錢。螢幕族的 7 天護眼習慣檢查表，免費下載，可列印打勾。',
   eyebrow='免費下載 · 7 天護眼小計畫', h1='盯了一整天螢幕？<em>給眼睛 7 個小習慣</em>',
   lead='每天一個簡單的護眼小習慣，不花錢。留下 Email，馬上下載可列印的 7 天檢查表，貼在螢幕旁邊，做到就打個勾。',
   lead_live='每天一個簡單的護眼小習慣，不花錢。留下 Email，馬上下載可列印的 7 天檢查表；接下來 7 天，每天一封短信帶你多做一件。',
   btn='免費下載檢查表', btn_live='免費領取 7 天計畫',
   gets=[('7 天打勾表','第 1 頁：每天加入一個新習慣，做到就打個勾。印出來貼在螢幕旁。'),('每個習慣怎麼做','第 2 頁逐條說明做法和小訣竅，也整理了什麼時候該看眼科。'),('留下一個習慣','表格下方寫下最想留下的習慣和這週的發現；下週可以再印一張重來。')],
   gets_live=[('7 天打勾表（PDF）','兩頁：一張打勾表、一頁做法說明，印出來貼在螢幕旁。'),('7 封每日短信','每天一封，每封只講一個習慣，3 分鐘讀完。'),('什麼時候該找眼科','最後一封整理給你：哪些情況別自己撐，直接找眼科醫師。')],
   who=['每天看螢幕超過 6 小時','長時間待在冷氣房','戴隱形眼鏡','下班後還在滑手機'],
   faq=[('真的免費嗎？需要買東西嗎？','完全免費，不需要購買任何產品。7 個習慣都是日常就能做到的小事，不花錢。'),
        ('之後會收到 Email 嗎？','偶爾會收到優健堂的健康養護內容與會員消息。每封信底部都可以一鍵取消訂閱。'),
        ('這能取代看眼科嗎？','不能。這份計畫整理的是日常作息的小習慣，不是醫療建議。如果眼睛的不適持續或加重，請直接找眼科醫師。'),
        ('戴隱形眼鏡也適用嗎？','適用。第 3 天的「環境不乾」和第 4 天的「眼睛下班時間」對長時間配戴的人特別實用；配戴與清潔方式請依你的眼科醫師或驗光師指示。'),
        ('PDF 怎麼下載？','送出 Email 後，頁面會立即出現下載連結，手機或電腦都能開啟；用 Letter 或 A4 紙列印都可以。')],
   faq_live={1:('會收到很多信嗎？','計畫期間每天一封，共 8 封（含第一封歡迎信）。之後偶爾會收到優健堂的養護內容與會員消息，每封信底部都可以一鍵取消訂閱。')},
   inline_h='免費領取：7 天護眼小計畫', inline_p='每天一個簡單的護眼小習慣。可列印的檢查表，加上 7 封每日短信。',
   # 頁面設計：頁首背景、「你會收到」小圖示、延伸閱讀、送出後的下一步
   bg='lp-bg-eye.jpg', get_icons=['📄','✏️','🌱'], get_icons_live=['📄','✉️','🩺'],
   related=['eye-patch-vs-steam-mask-vs-eye-drops','beyond-lutein-eye-care','contact-lens-eye-drops-eye-patch-guide'],
   next=[('看看護眼保健系列','series/eye.html'),('眼貼、蒸氣眼罩、眼藥水怎麼選','blog/eye-patch-vs-steam-mask-vs-eye-drops.html')],
   site_link='也可以先免費領取《7 天護眼小計畫》→',
 ),
 'solar-calendar-2027': dict(
   list='UfVMEF', path='free/2027-calendar.html', pdf='downloads/2027-solar-terms-calendar.pdf',
   cover='img/lm-calendar-cover.jpg', cover_w=696, cover_h=900, name='2027 節氣養生月曆',  # 網頁用縮圖；原圖在 downloads/2027-calendar-cover.jpg（build-src/covers/calendar-cover.swift 畫的）
   title='免費領取｜2027 節氣養生月曆：24 節氣作息與家常食材 · 優健堂 UHealthFit',
   desc='12 個月、24 個節氣，每個節氣一句作息提醒、一道家常食材。中醫傳統的順時養生，整理成可列印的月曆，免費下載。',
   eyebrow='免費下載 · 2027 年版', h1='跟著 24 節氣，<em>把 2027 過得剛剛好</em>',
   lead='中醫傳統講「順時養生」：天氣變了，作息和飲食跟著調一點。我們把 2027 年的 24 個節氣整理成 12 頁月曆，每個節氣一句作息提醒、一道家常食材，印出來貼在冰箱上就好。',
   lead_live='中醫傳統講「順時養生」：天氣變了，作息和飲食跟著調一點。我們把 2027 年的 24 個節氣整理成 12 頁月曆，每個節氣一句作息提醒、一道家常食材。留下 Email 立即下載，月曆也會同時寄到你的信箱。',
   btn='免費下載月曆', btn_live='免費下載月曆',
   gets=[('12 頁月曆','每月一頁，節氣直接標在日期格上，印出來貼冰箱。'),('24 張節氣小卡','這時候的天氣、作息提醒、家常食材或茶飲，一眼看完。'),('四季總覽','最後一頁把一整年的節奏放在一起看。')],
   gets_live=None,
   who=['想跟著季節調整作息的人','家裡負責張羅三餐的人','想幫爸媽留意換季的人','喜歡把月曆貼在冰箱上的人'],
   faq=[('真的免費嗎？需要買東西嗎？','完全免費，不需要購買任何產品。'),
        ('節氣日期用哪個時區？','月曆依北京／香港時間（UTC+8）標示，這是節氣最常見的標法。在美國時區，立春、春分、冬至等 11 個節氣會早一天，月曆裡也附了對照說明。'),
        ('食材建議適合每個人嗎？','都是一般家常飲食，請適量並依自己的狀況調整；有特殊飲食需求、懷孕或正在服藥，請先問醫師。'),
        ('之後會收到 Email 嗎？','偶爾會收到優健堂的健康養護內容與會員消息。每封信底部都可以一鍵取消訂閱。'),
        ('PDF 怎麼下載？','送出 Email 後，頁面會立即出現下載連結，手機或電腦都能開啟；用 Letter 或 A4 紙列印都可以。')],
   faq_live={},
   inline_h='免費領取：2027 節氣養生月曆', inline_p='12 個月、24 個節氣，每個節氣一句作息提醒、一道家常食材。可列印，貼在冰箱上。',
   bg='lp-bg-calendar.jpg', get_icons=['🗓️','🌿','🍂'], get_icons_live=['🗓️','🌿','🍂'],
   related=['winter-tonic-herbal-guide','holiday-parents-supplement-schedule','caffeine-free-energy-herbal-guide'],
   next=[('逛逛六大系列','series/index.html'),('立冬進補怎麼選','blog/winter-tonic-herbal-guide.html')],
   site_link='也可以先免費領取《2027 節氣養生月曆》→',
 ),
 # 電子書《螢幕族護眼自救指南》的獨立下載頁（測驗頁也送同一本）。寄送沿用測驗電子書的 Klaviyo Flow：
 # 加入 Email List TKC3Bu，並送出「Requested Quiz Ebook」事件（ebook=eye-care），由 Flow 寄出 PDF。
 'eye-guide': dict(
   list=KLAVIYO_LIST, ebook='eye-care', popup=False,
   path='free/eye-care-guide.html', pdf='downloads/wisequest-eye-care-guide.pdf',
   cover='img/lm-eye-guide-cover.jpg', cover_w=696, cover_h=900, name='螢幕族護眼自救指南',  # 網頁用縮圖；原圖在 downloads/eye-care-guide-cover.jpg
   title='免費領取｜螢幕族護眼自救指南：黃醫師整理的 7 頁護眼電子書 · 優健堂 UHealthFit',
   desc='眼睛乾、澀、容易累？黃醫師把門診最常被問的護眼問題整理成 7 頁電子書：眼睛為什麼越來越累、5 個常見護眼誤區、每天能做的 7 件小事，以及 4 種用眼類型各自的方向。免費下載。',
   eyebrow='免費電子書 · 黃醫師整理', h1='眼睛又乾又累？<em>多半不是壞了，是太累了</em>',
   lead='黃醫師把門診裡最常被問的護眼問題，整理成一本 7 頁的電子書：眼睛為什麼越來越累、5 個常見誤區、每天做得到的 7 件小事，還有對照你的用眼類型，該從哪裡開始照顧。留下 Email，馬上下載。',
   lead_live='黃醫師把門診裡最常被問的護眼問題，整理成一本 7 頁的電子書：眼睛為什麼越來越累、5 個常見誤區、每天做得到的 7 件小事，還有對照你的用眼類型，該從哪裡開始照顧。留下 Email 馬上下載，PDF 也會寄到你的信箱。',
   btn='免費下載電子書', btn_live='免費下載電子書',
   gets=[('7 頁電子書（PDF）','手機、電腦都能讀，也能印出來慢慢看。'),('對照你的用眼類型','4 種常見類型，各自先從哪裡開始照顧。'),('哪些情況先找眼科','書裡標出了哪些狀況別自己撐，先做一次眼科檢查。')],
   gets_live=None,
   who=['每天看螢幕超過 6 小時','眼睛一乾就想點眼藥水','長時間待在冷氣房或戴隱形眼鏡','想從日常開始照顧眼睛，不想等到不舒服才處理'],
   faq=[('真的免費嗎？需要買東西嗎？','完全免費，不需要購買任何產品。書裡的方法大多是日常就能做到的小事。'),
        ('書裡會推銷產品嗎？','整本以護眼觀念和日常方法為主。最後一頁簡短介紹了 WiseQuest 的眼貼與明目膠囊，給想讓護眼更省事的人參考；不買也完全不影響使用。'),
        ('這能取代看眼科嗎？','不能。這份指南是一般護眼知識與生活方式分享，不是醫療診斷或治療建議。如果眼睛的不適持續、加重，或已經離不開眼藥水，請先找眼科醫師檢查。'),
        ('和《7 天護眼小計畫》有什麼不同？','電子書講「為什麼會累」和「該往哪個方向照顧」；7 天護眼小計畫是一張打勾表，帶你一天養成一個小習慣。兩份可以一起用。'),
        ('PDF 怎麼下載？之後會收到 Email 嗎？','送出 Email 後，頁面會立即出現下載連結，PDF 也會寄到你的信箱。之後偶爾會收到優健堂的健康養護內容與會員消息，每封信底部都可以一鍵取消訂閱。')],
   faq_live={},
   inline_h='免費領取：螢幕族護眼自救指南', inline_p='黃醫師整理的 7 頁護眼電子書：為什麼眼睛越來越累、5 個常見誤區、每天能做的 7 件小事。',
   bg='lp-bg-eye.jpg', get_icons=['📖','🧭','🩺'], get_icons_live=['📖','🧭','🩺'],
   related=['beyond-lutein-eye-care','eye-patch-vs-steam-mask-vs-eye-drops','contact-lens-eye-drops-eye-patch-guide'],
   next=[('看看護眼保健系列','series/eye.html'),('也領取 7 天護眼小計畫','free/eye-care-7-day.html')],
   site_link='也可以先免費領取《螢幕族護眼自救指南》→',
   final_h='今天就多懂自己的眼睛一點', final_lead='留下 Email，馬上下載 7 頁電子書，PDF 也會寄到你的信箱。',
 ),
}
# 電子書下載頁的目錄（寫在前面＋五章＋居家養護）與用眼類型預覽，內容取自 downloads/wisequest-eye-care-guide.pdf
LM_GUIDE_TOC = [
 ('寫在前面','給每天用眼超過 6 小時的你','多數時候，眼睛沒有壞，只是太累了。'),
 ('第一章','為什麼你的眼睛越來越累','眨眼次數少了一半、眼睛正在「過熱」、一直滴眼藥水卻沒有真正休息。'),
 ('第二章','門診最常見的 5 個護眼誤區','「眼睛乾，多滴眼藥水就好」「熱敷一定對眼睛好」……哪裡不對？'),
 ('第三章','螢幕族每天能做的 7 件小事','不用改變生活方式，任選幾項融入日常。'),
 ('第四章','中醫怎麼看眼睛','「肝開竅於目」：為什麼護眼不只是眼睛局部的事。'),
 ('第五章','對應你的用眼類型，找對方向','4 種常見類型，各自先從哪裡開始。'),
 ('居家養護','黃醫師的居家養護小貼士','一杯草本明目茶飲的煮法，和眼周穴位按揉。'),
]
LM_GUIDE_TYPES = [('A','螢幕疲勞型','以痠、脹、容易累為主。'),('B','乾燥過載型','乾澀刺痛，加上長時間冷氣、隱形眼鏡或重度用眼。'),
                  ('C','眼藥水常備型','已經習慣隨身帶著眼藥水，一乾就想點。'),('D','眼周初老型','除了疲勞，也在意眼周細紋、暗沉。')]
# Klaviyo 的兩個 Flow 上線前保持 False：頁面只承諾「立即下載」，不承諾寄信；站內文章區塊與彈出視窗也先不出現。
# Flow 上線後改成 True 並重建：下載頁換成寄信的說法，系列頁／產品頁／選購指南會出現免費下載區塊與一次性的小視窗。
LEAD_FLOWS_LIVE = True   # 2026-11-02 兩個 Flow 已上線（7 天護眼 TEef5H：8 封；節氣月曆 SEFaUZ：1 封）

def lm_series_key(series_key):
    return 'eye-7day' if series_key=='eye' else 'solar-calendar-2027'

def lm_consent():
    return ('<p class="consent">送出即表示你同意收到優健堂的健康養護內容與會員消息 Email，可隨時取消訂閱。詳見 '
            '<a class="ext" href="https://zh.uhealthfit.com/zh-hant-us/policies/privacy-policy" style="text-decoration:underline">隱私權政策</a>。</p>')

def ebook_attrs(m):
    # 電子書下載品：送出後另外觸發「Requested Quiz Ebook」事件，由測驗電子書的 Flow 寄出 PDF
    if not m.get('ebook'): return ''
    e=EBOOKS[m['ebook']]
    return f' data-ebook="{m["ebook"]}" data-ebook-title="{esc(e["title"])}" data-ebook-url="{SITE_URL}/{e["file"]}"'

def lm_form(key, place, rel, fid='', after=''):
    m=LEAD_MAGNETS[key]
    btn=m['btn_live'] if LEAD_FLOWS_LIVE else m['btn']
    ok=('✓ 已收到！第一封信幾分鐘內寄到（沒看到的話，查看一下垃圾郵件匣）。也可以' if LEAD_FLOWS_LIVE else '✓ 已收到你的 Email！')
    idattr=f' id="{fid}"' if fid else ''
    return (f'<div class="lm-box"{idattr}>'
            f'<form class="lm-form" data-klaviyo-company="{KLAVIYO_COMPANY}" data-klaviyo-list="{m["list"]}" data-lm="{key}" data-lm-place="{place}"{ebook_attrs(m)} novalidate>'
            f'<label class="sr-only" for="lm-{key}-{place}">Email</label><input type="email" id="lm-{key}-{place}" name="email" placeholder="輸入你的 Email" required autocomplete="email" inputmode="email">'
            f'<button class="btn btn-primary" type="submit">{btn}</button></form>'
            f'{lm_consent()}'
            f'<div class="email-ok">{ok}<a class="ebook-dl" href="{rel}{m["pdf"]}" target="_blank" rel="noopener">{"現在直接下載 PDF →" if LEAD_FLOWS_LIVE else "點這裡下載 PDF →"}</a>{after}</div></div>')

def lm_inline(key, rel, cls=''):
    m=LEAD_MAGNETS[key]
    return f'''<section class="sec-tight{' '+cls if cls else ''}"><div class="wrap"><div class="lm-inline" data-lm-key="{key}">
  <a href="{rel}{m['path']}" class="lm-inline-pic"><img src="{rel}{m['cover']}" alt="《{m['name']}》封面" width="{m['cover_w']}" height="{m['cover_h']}" loading="lazy"></a>
  <div><span class="eyebrow">免費下載</span><h2>{esc(m['inline_h'])}</h2><p>{esc(m['inline_p'])}</p>{lm_form(key,'inline',rel)}</div>
</div></div></section>
'''

def lm_popups(rel):
    out=''
    for key,m in LEAD_MAGNETS.items():
        if m.get('popup') is False: continue
        out+=f'''<div class="lm-pop" data-lm-key="{key}" role="dialog" aria-modal="false" aria-labelledby="lmpop-{key}" hidden>
  <button class="lm-pop-x" type="button" aria-label="關閉">×</button>
  <div class="lm-pop-row"><img src="{rel}{m['cover']}" alt="《{esc(m['name'])}》封面" width="{m['cover_w']}" height="{m['cover_h']}" loading="lazy"><div><span class="eyebrow">免費下載</span><h3 id="lmpop-{key}">{esc(m['inline_h'])}</h3><p>{esc(m['inline_p'])}</p></div></div>
  {lm_form(key,'popup',rel)}
</div>'''
    return out

def lm_side(key, rel):
    # 選購指南側欄：連到對應的免費下載頁
    m=LEAD_MAGNETS[key]
    return f'<a class="lm-side" href="{rel}{m["path"]}"><img src="{rel}{m["cover"]}" alt="《{esc(m["name"])}》封面" width="{m["cover_w"]}" height="{m["cover_h"]}" loading="lazy"><span><em>免費下載</em><b>{esc(m["name"])}</b><small>{esc(m["inline_p"])}</small><i>免費領取 →</i></span></a>'

def lp_nav(rel):
    return f'''<header class="nav lp-nav"><div class="wrap">
  <a class="brand" href="{rel}index.html" aria-label="優健堂 UHealthFit 首頁"><img src="{LOGO}" alt="優健堂 UHealthFit" width="101" height="34"></a>
  <div class="lp-nav-r"><span class="lp-nav-tag">WiseQuest × 優健堂 · 免費下載</span><a class="lp-nav-home" href="{rel}index.html">回到優健堂 →</a></div>
</div></header>
<main class="lp" id="main" tabindex="-1">
'''

def lp_footer(rel):
    return f'''</main>
{disclaimer()}
<footer class="site lp-foot"><div class="wrap">
  <div><img class="logo" src="{rel}{LOGO_WHITE}" alt="UHealthFit" width="146" height="26"><p style="margin-top:10px">Uhealth Trading Inc. · 90 North St, Suite D, Middletown, NY 10940, USA · <a href="mailto:service@uhealthfit.com">service@uhealthfit.com</a></p></div>
  <div class="lp-foot-links"><a href="{rel}index.html">優健堂介紹網站</a><a class="ext" href="{SHOP}/policies/privacy-policy">隱私權政策</a><a class="ext" href="{SHOP}/policies/terms-of-service">服務條款</a></div>
  <div class="copy">© 2026 Uhealth Trading Inc. 版權所有。</div>
</div></footer>
<script src="{rel}js/main.js?v={JS_VER}" defer></script>
</body></html>
'''

def build_lead_pages():
    rel='../'
    for key,m in LEAD_MAGNETS.items():
        live=LEAD_FLOWS_LIVE
        gets=(m['gets_live'] if live and m.get('gets_live') else m['gets'])
        icons=(m['get_icons_live'] if live and m.get('gets_live') else m['get_icons'])
        faq=list(m['faq'])
        if live:
            for i,qa in m.get('faq_live',{}).items(): faq[i]=qa
        nxt='<span class="lm-next">接下來可以看看：'+'・'.join(f'<a href="{rel}{h}">{esc(t)}</a>' for t,h in m['next'])+'</span>'
        if key=='eye-7day':
            days=''.join(f'<li><span class="lm-tl-ic" aria-hidden="true">{ic}</span><span class="d">DAY {d}</span><b>{esc(t)}</b><span>{esc(x)}</span></li>' for (d,t,x),ic in zip(LM_EYE_HABITS,LM_EYE_ICONS))
            preview=f'''<section class="sec lp-sec"><div class="wrap">
  <div class="sec-head lp-center"><span class="eyebrow">先看看內容</span><h2>7 天，每天加入一個新習慣</h2><p class="lead">第 1 天只做一件，之後每天多加一件。每個習慣都小到今天就能開始。</p></div>
  <div class="lm-pages">
    <figure><img src="{rel}img/lm-eye-checklist.jpg" alt="檢查表第 1 頁：7 個習慣 × 7 天的打勾表，每天多加入一個習慣" width="696" height="900" loading="lazy"><figcaption>第 1 頁・7 天打勾表</figcaption></figure>
    <figure><img src="{rel}img/lm-eye-howto.jpg" alt="檢查表第 2 頁：7 個小習慣怎麼做比較容易" width="696" height="900" loading="lazy"><figcaption>第 2 頁・每個習慣怎麼做</figcaption></figure>
  </div>
  <ol class="lm-tl">{days}</ol>
  <div class="lm-tl-after"><div><b>做完 7 天</b><span>不用每格都打滿。寫下最想留下的一個習慣，讓它變成日常。</span></div><a class="btn btn-primary btn-sm" href="#lp-top">免費領取 →</a></div>
</div></section>'''
        elif key=='eye-guide':
            toc=''.join(f'<li><span class="lm-toc-k">{esc(k_)}</span><b>{esc(t)}</b><span>{esc(x)}</span></li>' for k_,t,x in LM_GUIDE_TOC)
            types=''.join(f'<li><span class="lm-type-k">{k_}</span><b>{esc(t)}</b><span>{esc(x)}</span></li>' for k_,t,x in LM_GUIDE_TYPES)
            preview=f'''<section class="sec lp-sec"><div class="wrap">
  <div class="sec-head lp-center"><span class="eyebrow">先看看內容</span><h2>7 頁，從「為什麼累」到「怎麼開始」</h2><p class="lead">黃醫師用門診裡最常解釋的方式寫成：不賣焦慮，也不推銷速成方案，只整理你今天就能開始做的事。</p></div>
  <div class="lm-pages lm-pages3">
    <figure><img src="{rel}img/lm-eye-guide-p2.jpg" alt="電子書內頁：寫在前面與第一章「為什麼你的眼睛越來越累」" width="696" height="900" loading="lazy"><figcaption>寫在前面・第一章</figcaption></figure>
    <figure><img src="{rel}img/lm-eye-guide-p3.jpg" alt="電子書內頁：第二章「門診最常見的 5 個護眼誤區」" width="696" height="900" loading="lazy"><figcaption>第二章・5 個護眼誤區</figcaption></figure>
    <figure><img src="{rel}img/lm-eye-guide-p5.jpg" alt="電子書內頁：第五章「對應你的用眼類型，找對方向」" width="696" height="900" loading="lazy"><figcaption>第五章・4 種用眼類型</figcaption></figure>
  </div>
  <ol class="lm-toc">{toc}</ol>
</div></section>
<section class="sec lp-sec bg-green-light"><div class="wrap">
  <div class="sec-head lp-center"><span class="eyebrow">你比較像哪一型？</span><h2>同樣是乾澀疲勞，方向不一樣</h2><p class="lead">先對照看看。每一型該從哪裡開始照顧，寫在指南第五章。</p></div>
  <ul class="lm-types">{types}</ul>
  <div class="lm-tl-after"><div><b>找到自己的類型了嗎？</b><span>下載電子書，看看你這一型的照顧方向。</span></div><a class="btn btn-primary btn-sm" href="#lp-top">免費下載 →</a></div>
</div></section>'''
        else:
            byno={mo:(a_,b_,t) for mo,a_,b_,t in LM_TERMS}
            seasons=''.join(f'<div class="lm-season s-{cls}"><h3><span>{nm}</span></h3><ol>'+''.join(f'<li><span class="mo">{mo} 月</span><b>{byno[mo][0]}・{byno[mo][1]}</b><span>{esc(byno[mo][2])}</span></li>' for mo in mos)+'</ol></div>' for nm,cls,mos in LM_SEASONS)
            preview=f'''<section class="sec lp-sec"><div class="wrap">
  <div class="sec-head lp-center"><span class="eyebrow">先看看內容</span><h2>12 個月、24 個節氣</h2><p class="lead">每個月兩個節氣，各配一句作息提醒、一道家常食材或茶飲。下面是每個月的重點。</p></div>
  <div class="lm-cal-wrap"><img class="lm-cal-sample" src="{rel}downloads/2027-calendar-june.jpg" alt="月曆內頁示意：2027 年 6 月，芒種與夏至" width="696" height="900" loading="lazy">
  <div class="lm-seasons">{seasons}</div></div>
</div></section>'''
        bottom_lead=m.get('final_lead') or ('留下 Email，馬上下載 12 頁月曆。' if key!='eye-7day' else ('留下 Email，馬上下載檢查表，明天收到第 1 天的短信。' if live else '留下 Email，馬上下載 7 天檢查表。'))
        related=''.join(post_card(POST_BY_SLUG[sl], rel) for sl in m['related'] if sl in POST_BY_SLUG)
        body=f'''
<section class="lp-hero2" id="lp-top" style="--lp-bg:url('{rel}img/{m['bg']}')"><div class="wrap">
  <div class="lp-copy">
    <span class="lp-pill">{m['eyebrow']}</span>
    <h1>{m['h1']}</h1>
    <p class="lead">{esc(m['lead_live'] if live else m['lead'])}</p>
    <div class="lp-card">
      {lm_form(key,'page',rel,'lp-form',after=nxt)}
      <ul class="lp-trust"><li>完全免費</li><li>不用買任何東西</li><li>隨時可取消訂閱</li></ul>
    </div>
  </div>
  <div class="lp-cover2"><div class="lp-cover-frame"><img src="{rel}{m['cover']}" alt="《{m['name']}》封面" width="{m['cover_w']}" height="{m['cover_h']}" fetchpriority="high"><span class="lp-sticker">免費<br>PDF</span></div></div>
</div></section>
{preview}
<section class="sec lp-sec bg-cream"><div class="wrap lm-two">
  <div><span class="eyebrow">你會收到</span><h2>下載就能用</h2>
    <ul class="lm-gets2">{''.join(f'<li><span class="ic" aria-hidden="true">{ic}</span><div><b>{esc(t)}</b><span>{esc(d)}</span></div></li>' for (t,d),ic in zip(gets,icons))}</ul></div>
  <div><span class="eyebrow">適合誰</span><h2>如果你是……</h2>
    <ul class="lm-who2">{''.join(f'<li>{esc(w)}</li>' for w in m['who'])}</ul></div>
</div></section>
<section class="sec lp-sec"><div class="wrap lm-about lm-about2">
  <img src="{IMG}/home/dr-h.png" alt="黃醫師 Dr. Huang" width="160" height="200" loading="lazy">
  <div><span class="eyebrow">關於優健堂</span><h2>只講日常做得到的事</h2>
  <p>優健堂 UHealthFit 是 WiseQuest 草本養護系列的美國中文站。WiseQuest 的配方由黃醫師研發：中國中西醫結合執業醫師、中醫全科醫師，有二十年臨床經驗。</p>
  <p>這份《{esc(m['name'])}》依照我們的內容原則整理：只講日常做得到的小事，不誇大、不製造焦慮，也不取代醫療。</p>
  <a class="lm-more" href="{rel}about.html">認識黃醫師 →</a></div>
</div></section>
<section class="sec lp-sec bg-cream"><div class="wrap"><div class="faq-list">
  <span class="eyebrow">常見問題</span><h2 style="margin:10px 0 18px">領取前想先知道的事</h2>
  {faq_block(faq)}
</div></div></section>
<section class="sec lp-final2" style="--lp-bg:url('{rel}img/{m['bg']}')"><div class="wrap">
  <div class="lp-final-card">
    <h2>{esc(m.get('final_h') or ('今天就從第一個習慣開始' if key=='eye-7day' else '把 2027 的節奏貼在冰箱上'))}</h2>
    <p class="lead">{esc(bottom_lead)}</p>
    {lm_form(key,'page-bottom',rel,after=nxt)}
  </div>
</div></section>
<section class="sec lp-sec lp-related"><div class="wrap">
  <div class="sec-head lp-center"><span class="eyebrow">延伸閱讀</span><h2>想多了解一點</h2><p class="lead">優健堂的選購指南：市面上有哪些選項、各自負責什麼、怎麼開始。</p></div>
  <div class="bgrid">{related}</div>
  <p class="lp-center" style="margin-top:22px"><a class="lm-more" href="{rel}blog/index.html">看全部選購指南 →</a></p>
</div></section>
<a class="lp-sticky btn btn-primary" href="#lp-form">{m['btn_live'] if live else m['btn']}</a>
'''
        write(m['path'], head(m['title'], m['desc'], rel, None, 'lm-'+key, f"{SITE_URL}/{m['cover']}")+lp_nav(rel)+body+lp_footer(rel))


# ───────────────────────────── 海外廣告區塊（tw-hk／intl）─────────────────────────────
# 台港澳（/tw-hk/）與加澳紐英（/intl/）的廣告專用區塊：總覽頁、兩個系列頁、四款外用產品頁、選購指南。兩區塊內容相同，只差寄送地區。
# 文案依《WiseQuest 眼貼商品頁修改清單（台港上線前，2026-12-03）》與 build-src/BRIEF_OV.md：
# 不寫「明目」、不談中醫、不放研究段落與買家評價，草本只寫一般描述。美國頁面維持原文。
# 封閉區塊：只在區塊內互相連結，不連回網站其他頁、不跳免費下載視窗；noindex，不進 sitemap 與 llms.txt。
# 購物車與結帳沿用網站的（/zh-hant-us/ 結帳可以填海外地址，使用者 2026-12-03 確認）；價格標 USD，實際金額、幣別與運費以結帳頁為準。
# 膠囊（LumiView 品名有「明目」，加進購物車也會顯示）、護眼三寶與淨顏霜（易長痘肌膚定位）不放，客戶決定前不加。
# 指南文章在 build-src/posts-ov/（格式同 posts/，meta 多 src＝原文 slug，沿用封面圖）；文中連結寫佔位符 [[p:產品]]、[[s:系列]]、[[g:指南]]、[[hub]]。
OVERSEAS = {
 'tw-hk': dict(sid='twhk', area='台灣・香港・澳門', area_s='台港澳', ship_to='台灣、香港、澳門'),
 'intl':  dict(sid='intl', area='加拿大・澳洲・紐西蘭・英國', area_s='加澳紐英', ship_to='加拿大、澳洲、紐西蘭、英國', consent=True),
}
# 海外頁的 Cookie 同意（consent=True 的區塊，目前只有 intl）：這些地區的訪客要先選擇，才載入 GA4／GTM／Meta Pixel。
# 英國（PECR）、歐盟／歐洲經濟區、瑞士、加拿大魁北克（Law 25）採「先同意」；加拿大其他省、澳洲、紐西蘭不在清單內，照常直接載入。
# 地區由 functions/intl/_middleware.js 設定的 cookie uh-ip-country 判斷（"GB"、"CA-QC"…）；cookie 不存在時視為需要同意。
# 選擇存在 cookie uh-consent（和英文頁同一個格式：v1:a{0|1}m{0|1}），橫幅的按鈕由 main.js 處理。
OV_CONSENT_SCOPE = ["AT","BE","BG","HR","CY","CZ","DK","EE","FI","FR","DE","GR","HU","IE","IT","LV","LT","LU","MT","NL","PL","PT","RO","SK","SI","ES","SE",
                    "AX","GF","GP","MQ","RE","YT","MF","IS","LI","NO","GB","GG","JE","IM","GI","CH","CA-QC"]
OV_CONSENT_HEAD = ("<!-- Cookie 同意 + Google tag + GTM + Meta Pixel：只在 __HOST__ 載入；需要同意的地區等訪客選擇後才載入（見 OV_CONSENT_SCOPE） -->\n"
  "<script>(function(){try{var isProd=location.hostname==='__HOST__';"
  "window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}window.gtag=gtag;"
  "function ck(n){var m=document.cookie.match('(?:^|; )'+n+'=([^;]*)');return m?decodeURIComponent(m[1]):null;}"
  "var q=/[?&]uh-geo=([A-Za-z]{2}(?:-[A-Za-z0-9]{1,3})?)/.exec(location.search);if(q&&!isProd){document.cookie='uh-ip-country='+q[1].toUpperCase()+'; path=/';}"
  "var choice=/^v1:a([01])m([01])$/.exec(ck('uh-consent')||''),country=ck('uh-ip-country'),list=__SCOPE__,cc=country?country.toUpperCase():'';"
  "var inScope=country?(list.indexOf(cc)>=0||list.indexOf(cc.split('-')[0])>=0):null,a,m,status;"
  "if(choice){a=choice[1]==='1';m=choice[2]==='1';status='chosen';}else if(inScope===false){a=m=true;status='not-required';}else{a=m=false;status=inScope?'required':'unknown';}"
  "var gpc=navigator.globalPrivacyControl===true;if(gpc)m=false;"
  "function g(on){return on?'granted':'denied';}"
  "gtag('consent','default',{ad_storage:g(m),ad_user_data:g(m),ad_personalization:g(m),analytics_storage:g(a)});if(!m){gtag('set','ads_data_redaction',true);}"
  "window.__uhConsent={status:status,analytics:a,marketing:m,gpc:gpc};"
  # 載入順序同主站：gtag.js 先、GTM 後；Meta Pixel 只在同意行銷時載入。可重複呼叫（先選「僅分析」、之後改「全部接受」時補載 Pixel）
  "var gOn=false,pOn=false;window.__uhLoadGtm=function(){var c=window.__uhConsent;if(!isProd)return;"
  "if(!gOn&&(c.analytics||c.marketing)){gOn=true;window.__uhGtmLoaded=true;gtag('js',new Date());gtag('config','__GA4__');"
  "var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id=__GA4__';"
  "s.onload=s.onerror=function(){(function(w,d,t,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(t)[0],j=d.createElement(t),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);})(window,document,'script','dataLayer','__GTM__');};"
  "document.head.appendChild(s);}"
  "if(!pOn&&c.marketing){pOn=true;!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');fbq('init','__PIXEL__');fbq('track','PageView');}};"
  "if(status==='not-required'||status==='chosen')window.__uhLoadGtm();"
  "}catch(e){}})();</script>\n<!-- End Cookie 同意 + 追蹤碼 -->").replace('__GA4__', GA4_ID).replace('__GTM__', GTM_ID).replace('__PIXEL__', META_PIXEL_ID).replace('__HOST__', PROD_HOST).replace('__SCOPE__', json.dumps(OV_CONSENT_SCOPE))
def ov_consent_banner():
    # 「僅必要」和「全部接受」同樣醒目（英國 ICO 要求拒絕和接受一樣容易）
    return f'''<div class="cc" id="uh-consent" role="dialog" aria-live="polite" aria-label="Cookie 設定" hidden><div class="cc-in">
  <p><b>Cookie 設定。</b>我們想使用 Cookie 與類似技術，了解網站流量並衡量廣告成效（Google Analytics、Google Ads、Meta）。只選「僅必要」也能正常瀏覽與購買，之後可以在頁尾的「Cookie 設定」更改。<a class="ext" href="{SHOP}/policies/privacy-policy" target="_blank" rel="noopener">隱私權政策</a></p>
  <div class="cc-btns"><button type="button" class="btn btn-primary btn-sm" data-cc="0">僅必要</button><button type="button" class="btn btn-ghost btn-sm" data-cc="a">僅分析</button><button type="button" class="btn btn-primary btn-sm" data-cc="1">全部接受</button></div>
</div></div>
'''
OV_ORDER = ['eye-patches','eye-cream','soothing-cream','lifting-serum']
OV_TRIAL = 'eye-patches-trial'  # 兩晚眼貼體驗裝：有自己的產品頁，但不算進「N 款產品」（同美國頁）
OV_PAGES = OV_ORDER+[OV_TRIAL]  # 海外區塊的產品頁
OV_CART_SLUGS = OV_PAGES  # 購物車品項可以連到海外產品頁的商品
OV_TRIAL_IMG = 'img/ov-trial-patches.jpg'  # 體驗裝海外版主圖（商店的體驗裝主圖是包裝背面，日文寫漢方、穴位、近視，海外頁不用）
OV_SERIES = {
 'eye': dict(name='眼周保養', en='Eye Area Care', products=['eye-patches','eye-cream'], img=PRODUCTS['eye-patches']['image'],
   h1='睡前一段清涼，白天一點滋潤', hook='眼貼＋眼霜，眼周的日夜保養',
   lead='晚上貼上草本冷敷眼貼，冰片與薄荷帶來清涼感，陪你度過睡前的放鬆時光；白天不方便貼的時候，用草本眼霜為眼周肌膚保濕。兩款都是外用保養品。',
   steps_title=('怎麼搭配','晚上貼、白天擦'),
   steps=[('睡前','草本冷敷眼貼：清潔眼周後，貼在內眼角、外眼角與下眼瞼下方的肌膚，約 30 分鐘或整晚。'),
          ('白天','草本舒緩修護眼霜：取米粒大小，沿眼眶骨輕輕點拍至吸收。'),
          ('第一次','先從 $6 兩晚眼貼體驗裝開始，單獨訂購全球免運。')],
   faq=[('眼貼和眼霜要一起用嗎？','可以分開用，也可以一起用：晚上有時間就貼眼貼，白天不方便貼的時候擦眼霜。兩款都是外用保養品，不是藥品。'),
        ('第一次買，從哪裡開始？','先從 $6 兩晚眼貼體驗裝開始，單獨訂購全球免運；用了喜歡，再選 3 盒或 6 盒。'),
        ('孕婦可以用嗎？','眼貼孕婦請勿使用；眼霜在懷孕或哺乳期間，使用前請先諮詢醫師。')]),
 'skin': dict(name='肌膚保養', en='Skin Care', products=['soothing-cream','lifting-serum'], img=PRODUCTS['lifting-serum']['image'],
   h1='保濕、舒緩，再加一點光澤', hook='修護霜＋精華液，每天的基礎保養',
   lead='草本舒緩修護霜負責每天的保濕與舒緩，臉部和身體都能用；草本煥顏提升精華液幫助肌膚看起來更緊緻、更有光澤。兩款都是外用保養品，成分完整列出。',
   steps_title=('擦的順序','精華液 → 眼霜 → 修護霜'),
   steps=[('精華液','潔面、化妝水之後，取 2–3 滴煥顏提升精華液，輕柔按壓於臉部與頸部。'),
          ('眼霜','眼周肌膚比較薄，取米粒大小的眼霜，沿眼眶骨輕輕點拍。'),
          ('修護霜','最後取約豌豆大小的舒緩修護霜，塗抹於臉部或身體需要保濕的部位。'),
          ('白天','保養之後記得防曬。')],
   faq=[('修護霜和精華液怎麼選？','想先把保濕顧好、或想找一罐全家都能用的霜，從舒緩修護霜開始；在意肌膚看起來是否有光澤、緊緻，再加上煥顏提升精華液。兩款可以一起用：先精華液，再修護霜。'),
        ('敏感肌可以用嗎？','兩款都可以，首次使用請先在前臂內側做 24 小時皮膚測試。'),
        ('男生可以用嗎？','可以，男女適用。')]),
}
OV_SERIES_OF = {s:k for k,v in OV_SERIES.items() for s in v['products']}
OV_SERIES_OF[OV_TRIAL] = 'eye'

# 各產品的海外文案：有寫的欄位蓋過 PRODUCTS／DETAILS（美國頁），沒寫的沿用
OV_COPY = {
 'eye-patches': dict(
  hook='清涼、放鬆的睡前時光',
  desc='睡前貼在眼周，冰片與薄荷帶來清涼感，讓看了一整天螢幕的眼周放鬆一下。不入眼、不含防腐劑，日本製造。',
  long='一天盯著螢幕十個小時之後，晚上值得一段好好放鬆的時間。草本冷敷眼貼貼在內眼角、外眼角與下眼瞼下方的肌膚上，九味草本加上冰片與薄荷，貼上就有清涼感，陪你度過睡前的放鬆時光。',
  form='外用冷敷眼貼',
  yes=['每天盯螢幕超過 8 小時的上班族與學生','睡前習慣滑手機、想在睡前好好放鬆的人','想先用 $6 試兩晚再決定的人'],
  no=['孕婦','眼周肌膚有傷口者','對配方任一成分過敏者'],
  # 使用示範：美國頁第 3 步「靜靜休息」改成只寫放鬆與清涼感
  demo=dict(DEMOS['eye-patches'], title='簡單 3 步，睡前的草本放鬆時光',
    steps=[('即開即用','撕開包裝，取出草本眼貼。'),('輕輕一貼','順著眼周曲線，貼在內眼角、外眼角與下眼瞼下方的肌膚上，不入眼，帶來清涼感。'),('靜靜放鬆','閉上眼睛，享受貼上時的清涼感。白天可短暫使用，睡前可貼整晚。')]),
  expect='眼貼帶來的是貼上時的清涼感，和一段睡前的放鬆時光。多數人貼上就能感受到清涼；每個人的感受不同。',
  ingredients=dict(
    title='九味草本，加上冰片與薄荷',
    intro='九味草本是常見的傳統草本組合：菊花、決明子、石斛、木賊草、葛根、黃耆、川芎、當歸、五味子。貼上時的清涼感，來自冰片與薄荷。',
    items=[('','菊花','常見於花草茶與傳統草本配方。'),
           ('','決明子','常見於花草茶，常與菊花一起出現。'),
           ('','木賊草','傳統草本，常見於多種草本配方。'),
           ('','石斛','傳統草本，常見於滋潤保養配方。'),
           ('','五味子','名稱來自它酸、甜、苦、辛、鹹五種味道。'),
           ('','葛根','常見的傳統草本，也是常見的食材。'),
           ('','川芎','傳統草本，香氣明顯。'),
           ('','當歸','常見的傳統草本，也常用於燉湯。'),
           ('','黃耆','常見的傳統草本，常與當歸一起出現。')],
    note='本品為外用保養品，不是藥品；首次使用請先做局部測試，孕婦請勿使用。',
    facts=[('清涼成分','冰片、薄荷，帶來貼上時的清涼感'),('劑型','外用冷敷眼貼，貼在眼周肌膚、不入眼'),('製造','日本製造'),('不含','防腐劑'),('規格','每盒 60 片；每晚建議 6 片，約 10 晚')]),
  # 美國頁常見問題的海外版：拿掉眼藥水那題，泛淚、多久有感覺、體驗裝改寫
  faq=[(q,{'剛貼上會泛淚嗎？':'部分人剛貼上會泛淚，通常很快就停；若持續不適請停用。',
           '多久會有感覺？':'多數人在使用時就能感受到清涼；每個人的感受不同。',
           '體驗裝多少錢？':'兩晚體驗裝 12 片 $6（美元），單獨訂購全球免運；實際金額以官方商店結帳頁為準。'}.get(q,a))
       for q,a in PRODUCTS['eye-patches']['faq'] if q!='可以和眼藥水一起用嗎？'],
  cross=['eye-cream'], cross_title='白天不方便貼的時候'),
 'eye-cream': dict(
  hook='白天的眼周保濕與舒緩',
  usage='早晚或白天看螢幕的空檔，取米粒大小輕點眼周，由內向外輕輕按壓至吸收。',
  desc='長時間看螢幕或天氣乾燥、不方便貼眼貼的時候，隨身為脆弱的眼周肌膚保濕與舒緩。無酒精、無人工香精、無合成色素。',
  long='白天在辦公室不方便貼眼貼，但眼周肌膚一樣需要照顧。這款眼霜以石斛、菊花、決明子、茯苓、當歸根與尤加利葉精油，為眼周肌膚做日間的保濕與舒緩，擦上帶一點清涼感。晚上貼眼貼、白天擦眼霜，眼周的日夜保養就都顧到了。',
  yes=['白天長時間看螢幕、想隨身照顧眼周肌膚的人','天氣乾燥時，眼周肌膚容易覺得乾的人','搭配眼貼，想把日夜都顧到的人'],
  showcase=dict(img=DETAILS['eye-cream']['showcase']['img'], eyebrow='產品介紹', title='不方便貼眼貼的時候，點一點就好',
    text='辦公室、通勤或出差時不方便貼眼貼，指尖取米粒大小，沿眼眶骨輕輕點拍，30 秒完成一次眼周保養。',
    bullets=['看了一下午螢幕的空檔','飛行、出差的旅途中','晚上出門前的眼周保養']),
  expect='眼霜帶來的是擦上時的滋潤與清涼感，適合當作每天的眼周保濕步驟。每個人的膚質與感受不同。',
  ingredients=dict(
    title='五種草本，加上尤加利葉精油',
    intro='眼霜選用和眼貼同一系列的草本，做成輕透的乳霜，讓不方便貼眼貼的白天，也能用指尖完成一次眼周保養。',
    items=[('','石斛','傳統草本，常見於滋潤保養配方。'),
           ('','菊花','常見於花草茶與傳統草本配方。'),
           ('','決明子','常見於花草茶，常與菊花一起出現。'),
           ('','茯苓','常見的傳統草本，也常用於燉湯與點心。'),
           ('','當歸根','常見的傳統草本，也常用於燉湯。'),
           ('','尤加利葉精油','帶來清涼的使用感受。')],
    note='本品為外用保養品，不是藥品；首次使用請先做局部測試。',
    facts=INGREDIENTS['eye-cream']['facts']),
  faq=[('什麼時候擦？擦多少？','每晚入睡前擦在潔淨的肌膚上，白天看螢幕的空檔也可以補擦。每隻眼取米粒大小，沿眼眶骨輕柔點拍，避開眼瞼與睫毛根部。'),
       ('可以取代眼貼嗎？','它是白天的接力，不是取代。晚上有時間時，可以貼草本冷敷眼貼。'),
       ('男生可以用嗎？','可以，男女適用。'),
       ('敏感肌可以用嗎？','可以，適合所有膚質，包括敏感肌；配方不含苯氧乙醇、化學防腐劑、人工香精、合成色素與酒精。首次使用仍建議先做局部測試。'),
       ('擦了會刺眼嗎？','配方中的尤加利葉精油帶來清涼觸感。請只擦在眼周肌膚、避免直接接觸眼睛；若不慎入眼，請以清水沖洗。'),
       ('一罐可以用多久？','20g，每次只需米粒大小；開封後建議 6 個月內用完。'),
       ('在哪裡製造？','原料研發來自日本，在美國灌裝生產。')],
  cross=['eye-patches'], cross_title='睡前，換成眼貼'),
 'soothing-cream': dict(
  spec='30g · 早晚使用約 60 天',
  desc='七種草本＋透明質酸、維生素 E，為乾燥、換季時的肌膚保濕與舒緩，幫助維持肌膚屏障。臉部與身體都能用，早晚各一次。',
  long='一罐放在家裡、全家都用得到的霜：肌膚乾燥緊繃時、換季時、曬後或戶外活動後。蒲公英、紫草、白芷、積雪草、苦參、尤加利、薄荷七種草本，加上透明質酸、維生素 E 與維生素 C 衍生物，做的是保濕、舒緩與屏障保養，擦上有清涼感。成分完整列出，溫和到可以天天用。',
  yes=['換季時肌膚容易乾燥、緊繃的人','想找一罐全家可用的草本保濕霜','曬後、戶外活動後想讓肌膚清涼保濕的人'],
  no=['對配方任一成分（含精油類）過敏者','有傷口的部位'],
  caution='僅供外用；避開眼睛與傷口；首次使用先做局部測試；如有不適請停止使用。',
  showcase=dict(img=DETAILS['soothing-cream']['showcase']['img'], eyebrow='產品介紹', title='一罐面霜，陪你一天的每個時刻',
    text='東方植萃加上透明質酸與維生素 E、C 衍生物，溫和到可以天天用，臉部和身體都適用。',
    bullets=['早晨：潔面後使用，尤加利與薄荷帶來清涼感，吸收後可以接著上底妝','夜晚：睡前塗稍厚一層，醒來時肌膚感覺柔軟、舒適','換季、曬後：天氣轉變或戶外活動後，帶來清涼、保濕的膚感','從頭到腳：手肘、膝蓋、乾燥的雙手，任何感到緊繃的部位']),
  expect='修護霜帶來的是擦上時的滋潤與清涼膚感，適合當作每天的保濕步驟。每個人的膚質與感受不同。',
  faq=[('什麼時候用？用多少？','早晚各一次，在潔面、化妝水或精華液之後使用；取約豌豆大小，輕柔按壓於需要的部位。夜晚可以塗稍厚一層。'),
       ('小孩可以用嗎？','設計為全家可用；嬰幼兒或膚況特殊者，使用前請先諮詢醫師，並先小範圍測試。'),
       ('可以擦臉嗎？','可以，全身可用；臉部建議先局部測試。'),
       ('可以當妝前保養嗎？','可以。早晨潔面後使用，尤加利與薄荷帶來清涼觸感，吸收後可以接著上底妝。'),
       ('除了臉，身體哪裡可以用？','手肘、膝蓋、乾燥的雙手，任何覺得乾燥、緊繃的部位都可以；換季、曬後或戶外活動後，也可以用來帶來清涼與舒適。'),
       ('一罐可以用多久？','30g 一罐，早晚使用約 60 天。'),
       ('第一次使用要注意什麼？','先在前臂內側做 24 小時皮膚測試；僅供外用，避開眼睛與傷口。這是日常保養品，不是藥品。')],
  cross=['lifting-serum','eye-cream'], cross_title='常一起選的產品'),
 'lifting-serum': dict(
  hook='讓肌膚看起來更緊緻、更有光澤',
  spec='30ml · 早晚使用約 60 天',
  desc='五種東方草本 × 胜肽、神經醯胺 NP、透明質酸，幫助肌膚看起來更緊緻、更有光澤，保持水潤。男女適用，35 歲以上尤其合適。',
  long='你要的不是變年輕，是不要看起來很累。人參、當歸、白芍、茯苓、積雪草五種東方草本，加上胜肽、神經醯胺 NP 與透明質酸，幫助肌膚保持水潤、看起來更緊緻、更有光澤。溫和到可以每天用，能持續的才是會留下來的保養。',
  yes=['35 歲以上、熬夜忙碌、不想看起來很累的人','想找溫和、可以每天用的精華液','男女皆適用'],
  no=['對配方任一成分過敏者','肌膚有傷口的部位'],
  showcase=dict(img=DETAILS['lifting-serum']['showcase']['img'], eyebrow='產品介紹', title='光澤、彈潤、緊緻感，每個人在意的不一樣',
    text='不追求堆砌二十種成分，而是讓每一種成分各司其職：東方草本負責滋養，胜肽、神經醯胺與透明質酸負責彈潤與保濕。',
    bullets=['膚色看起來暗沉：熬夜與忙碌讓臉看起來沒有光澤','彈潤感不如從前：妝容的服貼度也和幾年前不同','肌膚容易乾：在冷氣房待一整天，臉摸起來緊繃']),
  expect='光澤感與水潤感通常是最先注意到的；每個人的膚質與感受不同。白天使用後建議搭配防曬。',
  faq=[('怎麼用？用量多少？','早晚潔面後、面霜之前使用；取 2–3 滴，輕柔按壓於臉部與頸部至吸收。首次使用請先在前臂內側做 24 小時皮膚測試。'),
       ('適合什麼樣的肌膚？','覺得膚色看起來暗沉、沒精神，或肌膚不如以前彈潤、上妝不太服貼的人都適合。敏感肌也可以使用，首次請先做局部測試。'),
       ('和 A 醇類精華比呢？','各有定位。這款走東方草本 × 胜肽的溫和路線，適合想每天使用的人。'),
       ('多久有感？','光澤感通常是最先注意到的；每個人的膚質與感受不同。'),
       ('可以和眼霜一起用嗎？','可以。眼周用草本舒緩修護眼霜，全臉用精華液。'),
       ('配方的重點成分是什麼？','我們不追求二十種成分的微量堆砌，重點放在四組主要成分：人參讓膚色看起來更有活力、積雪草舒緩、胜肽複合物幫助肌膚看起來更緊緻、神經醯胺 NP ＋透明質酸鎖住水分；再搭配當歸、白芍、茯苓等東方草本。'),
       ('一瓶可以用多久？','30ml 一瓶，早晚使用約 60 天。'),
       ('懷孕或哺乳期可以用嗎？','懷孕或哺乳期間，使用前請先諮詢醫師。')],
  cross=['soothing-cream','eye-cream'], cross_title='常一起選的產品'),
}
_ovv = {n:pr.replace('.00','') for n,pr,*_ in PRODUCTS['eye-patches']['variants']}  # 正裝價格（跟著商店規格）
OV_UPGRADE = f'1 盒 60 片 {_ovv["1 盒 · 60 片"]}（約 10 晚）· 3 盒一個月組 {_ovv["3 盒 · 一個月組"]}'
_ovi = OV_COPY['eye-patches']['ingredients']
OV_COPY[OV_TRIAL] = dict(
  image='/'+OV_TRIAL_IMG,
  form='外用冷敷眼貼',
  desc='和正裝同一款日本製草本冷敷眼貼，一袋 12 片、約兩晚的用量。單獨訂購 $6、全球免運，每個家庭限購一份。',
  long='還沒用過草本冷敷眼貼，不確定自己喜不喜歡那份清涼感？體驗裝就是為這個準備的：和正裝同一款日本製眼貼，九味草本加上冰片與薄荷，一袋 12 片，夠你在睡前用兩晚。先感受看看，再決定要不要入手正裝。',
  yes=['第一次接觸草本冷敷眼貼、想先試試看的人','每天盯螢幕、想找一段睡前放鬆時光的人','想先確認自己喜不喜歡清涼感，再決定買正裝的人'],
  no=['孕婦','眼周肌膚有傷口者','對配方任一成分過敏者'],
  demo=OV_COPY['eye-patches']['demo'],
  expect=OV_COPY['eye-patches']['expect'],
  ingredients=dict(_ovi, facts=[f for f in _ovi['facts'] if f[0]!='規格']+[('規格','每袋 12 片；每晚建議 6 片，約 2 晚')]),
  faq=[('體驗裝和正裝有什麼不同？','是同一款眼貼、同樣的配方，日本製造。體驗裝一袋 12 片，約兩晚的用量；正裝 1 盒 60 片，約 10 晚。'),
       ('有購買限制嗎？','每個家庭限購一份，且不與其他優惠券或促銷活動疊加。'),
       ('運費怎麼算？','單獨訂購體驗裝全球免運。和其他產品一起購買時，運費依寄送地區計算，以結帳頁顯示為準。'),
       ('一晚要用幾片？','建議每晚 6 片，貼在內眼角、外眼角與下眼瞼下方的肌膚。第一次使用可先從 2 片開始，並先在手臂內側做皮膚測試。'),
       ('會進到眼睛裡嗎？','不會。眼貼貼在眼周肌膚上，不入眼。日本製造、不含防腐劑。'),
       ('剛貼上會泛淚嗎？','部分人剛貼上會泛淚，通常很快就停；若持續不適請停用。'),
       ('用完之後呢？',f'喜歡的話，可以接著選正裝：{OV_UPGRADE}。不適合也沒關係，體驗裝是單次購買，沒有訂閱，也不用辦取消。')],
  cross=['eye-patches','eye-cream'], cross_title='喜歡的話，接著選這兩款')
def ov_p(slug):
    c=OV_COPY[slug]
    return dict(PRODUCTS[slug], **{x:c[x] for x in ('hook','desc','long','form','spec','yes','no','caution','usage','image') if x in c})
def ov_trial_box(k, rel, src):
    # 體驗裝區塊：總覽頁與眼周保養系列頁
    href=ov_href(k,rel,f'{OV_TRIAL}.html')
    return f'''<div class="offer-box ov-trial">
  <div class="l"><span class="eyebrow">第一次用，從這裡開始</span><h2>先試兩個晚上，再決定</h2><p>和正裝同一款日本製草本冷敷眼貼，一袋 12 片、約兩晚的用量，剛好夠你感受那份清涼感適不適合自己的睡前習慣。</p>
    <div class="big">$6<small> / 兩晚體驗裝 · USD</small></div>
    <ul><li>單獨訂購全球免運 · 每個家庭限購一份</li><li>日本製造 · 不入眼 · 不含防腐劑</li><li>喜歡再選正裝：{OV_UPGRADE}</li></ul>
    <div class="ob-cta">{add_btn(OV_TRIAL,'$6 體驗裝加入購物車','btn btn-accent',src=src)}<a class="ob-link" href="{href}">看體驗裝介紹 →</a></div></div>
  <a class="r photo" href="{href}" tabindex="-1" aria-hidden="true"><img src="{rel}{OV_TRIAL_IMG}" alt="草本冷敷眼貼兩晚體驗裝" loading="lazy"></a>
</div>'''
def ov_faq(o, slug):
    ship=(f'可以。WiseQuest 官方商店寄送{o["ship_to"]}，結帳時填寫收件地址即可；體驗裝單獨訂購全球免運。' if slug==OV_TRIAL
          else f'可以。WiseQuest 官方商店寄送{o["ship_to"]}，結帳時填寫收件地址即可。兩晚體驗裝單獨訂購全球免運；正裝的運費依寄送地區計算，以結帳頁顯示為準。' if slug=='eye-patches'
          else f'可以。WiseQuest 官方商店寄送{o["ship_to"]}，結帳時填寫收件地址即可；運費依寄送地區計算，以結帳頁顯示為準。')
    return OV_COPY[slug]['faq']+[(f'寄得到{o["ship_to"]}嗎？',ship),
        ('頁面上的價格是什麼幣別？','頁面上的價格是美元（USD）。結帳在官方商店完成，系統可能依寄送地區顯示當地幣別；實際金額、幣別與運費以結帳頁顯示為準。')]

# 海外指南：build-src/posts-ov/
OV_POST_ORDER = ['eye-patch-how-to-use-guide','eye-patch-which-pack-to-buy','eye-cream-buying-guide','eye-care-gift-for-parents',
                 'serum-second-half-price-gift-guide','soothing-cream-buying-guide','skincare-order-guide','anti-fatigue-look-serum-guide','peptide-ceramide-hyaluronic-serum-guide']
OV_POSTS = []
_ovd = os.path.join(ROOT,'posts-ov')
if os.path.isdir(_ovd):
    _ovp = {}
    for fn in sorted(os.listdir(_ovd)):
        if not fn.endswith('.html'): continue
        _meta,_body = open(os.path.join(_ovd,fn),encoding='utf8').read().split('---END-META---',1)
        _m = json.loads(_meta.strip()); _m['body'] = _body.strip(); _ovp[_m['slug']] = _m
    for _s in _ovp:
        if _s not in OV_POST_ORDER: raise SystemExit(f'posts-ov/{_s}：不在 OV_POST_ORDER')
        if _ovp[_s].get('src') not in POST_BY_SLUG: raise SystemExit(f'posts-ov/{_s}：src 找不到原文')
        if _ovp[_s].get('primary_product') not in OV_PAGES: raise SystemExit(f'posts-ov/{_s}：primary_product 不是海外產品')
    OV_POSTS = [_ovp[s] for s in OV_POST_ORDER if s in _ovp]
OV_POST_BY_SLUG = {q['slug']:q for q in OV_POSTS}

def ov_href(k, rel, what=''):
    # 區塊內的網址（寫成 .html，clean_links 會轉成乾淨網址）
    return f'{rel}{k}/{what or "index.html"}'
def ov_links(html, k, rel):
    # 文章裡的佔位符換成這個區塊的網址；寫錯或連到不存在的頁就停止建置
    def fix(m):
        t,v=m.group(1),m.group(2)
        if t=='hub' and not v: return ov_href(k,rel)
        if t=='p' and v in OV_PAGES: return ov_href(k,rel,f'{v}.html')
        if t=='s' and v in OV_SERIES: return ov_href(k,rel,f'series/{v}.html')
        if t=='g' and v in OV_POST_BY_SLUG: return ov_href(k,rel,f'guides/{v}.html')
        raise SystemExit(f'海外文章的連結佔位符無效：{m.group(0)}')
    out=re.sub(r'\[\[(hub|p|s|g)(?::([\w-]+))?\]\]',fix,html)
    bad=[h for h in re.findall(r'href="([^"]*)"',out) if not h.startswith(rel+k+'/') and not h.startswith('#')]
    if bad: raise SystemExit(f'海外文章有連到區塊外的連結：{bad[:3]}')
    return out

CART_BTN='<button class="cart-btn" type="button" data-cart-open aria-label="購物車" aria-haspopup="dialog"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M3 4h2.2l2.1 10.2a1.6 1.6 0 0 0 1.6 1.3h8.4a1.6 1.6 0 0 0 1.6-1.2L20.6 8H6.2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><circle cx="9.5" cy="19.5" r="1.4" fill="currentColor"/><circle cx="17" cy="19.5" r="1.4" fill="currentColor"/></svg><span class="cart-count" hidden>0</span></button>'

def ov_head(k, o, rel, title, desc, page, og_image=None):
    h=head(f'{title} · 寄送{o["area"]}', desc, rel, None, f'{page}-{o["sid"]}', og_image=og_image)
    if o.get('consent'):
        for a,b in ((TRACKING_HEAD_TOP,OV_CONSENT_HEAD),(TRACKING_HEAD_END+'\n',''),(TRACKING_BODY_TOP+'\n','')):
            if h.count(a)!=1: raise SystemExit(f'ov_head：{k} 的追蹤碼區塊對不上，Cookie 同意沒有套用')
            h=h.replace(a,b)
    return h.replace(f'<body data-page="{page}-{o["sid"]}">', f'<body data-page="{page}-{o["sid"]}" data-overseas="{k}" data-ov-items="{" ".join(OV_CART_SLUGS)}">')

def ov_nav(k, o, rel, active=''):
    links=[('hub','index.html','總覽'),('eye','series/eye.html','眼周保養'),('skin','series/skin.html','肌膚保養'),('guides','guides/index.html','選購指南'),('faq','faq.html','常見問題')]
    cur=' class="active" aria-current="page"'
    nav=''.join(f'<a href="{ov_href(k,rel,h)}"{cur if key==active else ""}>{t}</a>' for key,h,t in links)
    return f'''<div class="topbar"><span class="tb-l">兩晚眼貼體驗裝單獨訂購全球免運 · 正裝運費以結帳頁為準 · 官方商店安全結帳</span><span class="tb-s">體驗裝全球免運 · 官方商店安全結帳</span></div>
<header class="nav ov-nav"><div class="wrap">
  <a class="brand" href="{ov_href(k,rel)}" aria-label="優健堂 UHealthFit × WiseQuest 總覽"><img src="{LOGO}" alt="優健堂 UHealthFit" width="101" height="34"></a>
  <nav class="ov-links" aria-label="選單">{nav}</nav>
  <div class="nav-cta"><span class="ov-tag"><span class="ov-tag-l">寄送{o['area']}</span><span class="ov-tag-s">寄送{o['area_s']}</span></span>{CART_BTN}</div>
</div></header>
<main class="lp ov" id="main" tabindex="-1">
'''

def ov_footer(k, rel):
    return f'''</main>
<section class="disclaimer" aria-label="聲明"><div class="wrap">
<p><b>聲明：</b>本區介紹的 WiseQuest 草本冷敷眼貼、草本舒緩修護眼霜、草本舒緩修護霜與草本煥顏提升精華液，皆為外用保養品，不是藥品。首次使用請先做局部測試；眼貼孕婦請勿使用，其他產品在懷孕或哺乳期間使用前請諮詢醫師；如有不適請停止使用。</p>
<p>本頁資訊僅供參考，不能取代醫師或其他專業醫療人員的建議。每個人的膚質與感受不同。部分情境圖片可能為示意圖，實際包裝可能與圖片略有差異。所有購買於官方商店完成，價格、運費與幣別以結帳頁顯示為準。</p>
</div></section>
<footer class="site lp-foot"><div class="wrap">
  <div><img class="logo" src="{rel}{LOGO_WHITE}" alt="UHealthFit" width="146" height="26"><p style="margin-top:10px">Uhealth Trading Inc. · 90 North St, Suite D, Middletown, NY 10940, USA · <a href="mailto:service@uhealthfit.com">service@uhealthfit.com</a></p></div>
  <div class="lp-foot-links"><a href="{ov_href(k,rel,'series/eye.html')}">眼周保養</a><a href="{ov_href(k,rel,'series/skin.html')}">肌膚保養</a><a href="{ov_href(k,rel,f'{OV_TRIAL}.html')}">兩晚體驗裝</a><a href="{ov_href(k,rel,'guides/index.html')}">選購指南</a><a href="{ov_href(k,rel,'faq.html')}">常見問題</a><a href="{ov_href(k,rel,'about.html')}">關於我們</a><a class="ext" href="{SHOP}/policies/refund-policy">退貨政策</a><a class="ext" href="{SHOP}/policies/privacy-policy">隱私權政策</a><a class="ext" href="{SHOP}/policies/terms-of-service">服務條款</a>{'<button type="button" class="cc-open">Cookie 設定</button>' if OVERSEAS[k].get('consent') else ''}</div>
  <div class="copy">© 2026 Uhealth Trading Inc. 版權所有。購買於 WiseQuest 官方商店完成。</div>
</div></footer>
{ov_consent_banner() if OVERSEAS[k].get('consent') else ''}<button class="to-top" type="button" aria-label="回到頂端" hidden>↑</button>
<script src="{rel}js/cart-data.js?v={cart_ver()}" defer></script>
<script src="{rel}js/main.js?v={JS_VER}" defer></script>
</body></html>
'''

def ov_card(k, slug, rel, wide=False, desc=None):
    # 產品卡：連到區塊內的產品頁；活動期間加優惠說明
    p=ov_p(slug); href=ov_href(k,rel,f'{slug}.html'); o=promo_offer(slug)
    badge=f'<span class="badge {p["badge"][0]}">{p["badge"][1]}</span>' if p.get('badge') else ''
    det=(PROMO.get('detail',{}).get(slug) or o[1]) if o else ''
    promo_line=f'<p class="promo-line card-promo">{PROMO.get("icon","")} {esc(PROMO.get("label","限時優惠"))}｜{esc(o[0])}<small>{esc(det)}；活動至 {PROMO["ends"]} 止</small></p>' if o else ''
    return f'''<article class="prod{' wide' if wide else ''}">
  <a class="pic" href="{href}">{badge}<img src="{p['image']}" alt="{esc(p['name'])}" loading="lazy"></a>
  <div class="body">
    <div class="name"><a href="{href}">{esc(p['name'])}</a><small>{esc(p['en'])} · {esc(p['made'])}</small></div>
    <div class="hook">{esc(p['hook'])}</div>
    <p class="desc">{esc(desc or p['desc'])}</p>
    <p class="herbs"><b>主要成分：</b>{esc(p['herbs'])}</p>
    {promo_line}<div class="foot"><div class="price">{price_str(p)}<small>{esc(p['price_note'])} · USD</small></div><div style="display:flex;gap:8px"><a class="btn btn-ghost btn-sm" href="{href}">了解</a>{add_btn(slug,'加入購物車','btn btn-primary btn-sm',src='ov_card')}</div></div>
  </div>
</article>'''

def ov_post_image(q, rel=None):
    # 海外版封面（build-src/covers/covers.swift 的 ov- 封面：標籤改「眼周保養／肌膚保養」、不放膠囊與淨顏霜）；沒有就沿用原文封面
    if os.path.exists(os.path.join(ROOT,'src','img',f'post-ov-{q["slug"]}.jpg')):
        return (SITE_URL+'/' if rel is None else rel)+f'img/post-ov-{q["slug"]}.jpg'
    return post_image(POST_BY_SLUG[q['src']], rel)
def ov_post_card(k, q, rel):
    href=ov_href(k,rel,f'guides/{q["slug"]}.html'); s=OV_SERIES[q['series']]
    return f'''<article class="post-card s-{q['series']}">
  <a class="thumb" href="{href}" tabindex="-1" aria-hidden="true"><img src="{ov_post_image(q,rel)}" alt="{esc(q['title'])}" loading="lazy"></a>
  <div class="body"><div class="meta"><span class="series-tag s-{q['series']}"><span class="dot"></span>{s['name']}</span><span>· 約 {q['reading_min']} 分鐘</span></div>
  <h3><a href="{href}">{esc(q['title'])}</a></h3><p>{esc(q['excerpt'])}</p>
  <a class="go" style="color:var(--green);font-weight:700;font-size:14px" href="{href}">閱讀指南 →</a></div>
</article>'''

def ov_series_card(k, sk, rel):
    s=OV_SERIES[sk]
    return f'''<a class="scard s-{sk}" href="{ov_href(k,rel,f'series/{sk}.html')}"><div class="scard-pic"><img src="{s['img']}" alt="{esc(s['name'])}" loading="lazy"></div><span class="series-tag"><span class="dot"></span>{s['en']}</span><h3>{s['name']}</h3><div class="hook">{esc(s['hook'])}</div><p>{esc(s['lead'][:58])}…</p><div class="items">{'・'.join(PRODUCTS[x]['name'].replace('WiseQuest ','') for x in s['products'])}</div><span class="go">看系列 →</span></a>'''

def ov_promo_box(k, rel, slugs):
    # 年末活動提示（活動結束後由 CSS 隱藏）：只列海外區塊有的活動產品
    ks=[s for s in slugs if promo_offer(s)]
    if not ks: return ''
    lis=''.join(f'<li><a href="{ov_href(k,rel,f"{s}.html")}">{esc(promo_offer(s)[1])}</a></li>' for s in ks)
    return f'<div class="post-promo"><b>{PROMO.get("icon","")} {esc(PROMO["title"])}（至 {PROMO["ends"]} 止）</b><ul>{lis}</ul><small>活動至 {PROMO["ends"]} 止；實際優惠以官方商店結帳頁為準。</small></div>'

# 海外版活動主視覺（build-src/covers/ov-holiday-banner.swift 產生；圖上寫了這一檔的優惠，PROMO 換檔時要重畫或改成 None）
# 主站那張有膠囊，海外頁不能用
OV_PROMO_ART = dict(alt='WiseQuest 年末限時活動：聖誕・元旦限時優惠，眼貼買 6 盒送眼霜、精華液第 2 瓶半價，活動至 1/5 止',
                    desktop=dict(base='holiday-sale-ov-wide', sm=1200, w=2400, h=800),
                    mobile=dict(base='holiday-sale-ov-mobile', sm=750, w=1080, h=1350))
def ov_promo_items(slugs):
    return [x for x in (PROMO or {}).get('items',[]) if x in slugs and promo_offer(x)]
def ov_promo_text(items):
    short=lambda x: (PROMO.get('strip',{}).get(x) or (re.sub(r'^[A-Za-z]+ ','',PRODUCTS[x]['name'])+promo_offer(x)[0],))[0]
    return f'{"、".join(short(x) for x in items)}，活動至 {PROMO["ends"]} 止；實際價格以官方商店結帳頁為準。'
def ov_promo_banner(k, rel):
    # 總覽頁頂部：活動主視覺（淺金色帶）＋活動產品卡（綠底），同主站首頁；活動結束後由 CSS 隱藏
    items=ov_promo_items(OV_ORDER)
    if not items: return ''
    art=promo_art(rel, OV_PROMO_ART) if OV_PROMO_ART else ''
    tiles=''.join(promo_tile(x, rel, src='ov_promo', eager=True, href=ov_href(k,rel,f'{x}.html')) for x in items)
    cls=' stack'+(' '+PROMO['theme'] if PROMO.get('theme') else '')+(' has-art' if art else '')
    head='' if art else f'<span class="promo-eyebrow">{esc(PROMO["eyebrow"])}</span><p class="promo-title">{esc(PROMO["title"])}</p>'
    band=f'<div class="promo-art-band"><div class="wrap">\n  {art}</div></div>' if art else ''
    return f'''<section class="promo-banner{cls}">{band}<div class="wrap">
  <div class="promo-text" id="promo-offers">{head}<p>{esc(ov_promo_text(items))}</p></div>
  <div class="promo-tiles">{tiles}</div>
</div></section>
'''
def ov_series_promo(k, rel, sk):
    # 系列頁頁首下方：這個系列正在特價的產品（同主站系列頁）
    items=ov_promo_items(OV_SERIES[sk]['products'])
    if not items: return ''
    cls=' '+PROMO['theme'] if PROMO.get('theme') else ''
    return f'''<section class="promo-banner series{cls}"><div class="wrap">
  <div class="promo-text"><span class="promo-eyebrow">{esc(PROMO['eyebrow'])}</span><h2 class="promo-title">{esc(PROMO['title'])}</h2><p>{esc(ov_promo_text(items))}</p></div>
  <div class="promo-tiles">{''.join(promo_tile(x, rel, src='ov_series_promo', href=ov_href(k,rel,f'{x}.html')) for x in items)}</div>
</div></section>
'''

def ov_product_page(k, o, slug):
    rel='../'; c=OV_COPY[slug]; p=ov_p(slug); sk=OV_SERIES_OF[slug]; s=OV_SERIES[sk]
    b=pdp_buy(p,slug); picker=b['picker']; pr=price_str(p, with_compare=True)
    yes=''.join(f'<li>{esc(x)}</li>' for x in p['yes']); no=''.join(f'<li>{esc(x)}</li>' for x in p['no'])
    eye=slug=='eye-patches'; trial=slug==OV_TRIAL
    micro=(['安全結帳','單獨訂購全球免運','48 小時內出貨','每個家庭限購一份'] if trial else
           ['安全結帳','體驗裝單獨訂購全球免運' if eye else '運費以結帳頁為準','48 小時內出貨','30 天未拆封可退'])
    cross=c['cross']; cards=''.join(ov_card(k,x,rel,wide=len(cross)==1) for x in cross)
    gp='eye-patches' if trial else slug
    guides=[q for q in OV_POSTS if q['primary_product']==gp] or [q for q in OV_POSTS if q['series']==sk]
    guides=''.join(ov_post_card(k,q,rel) for q in guides[:3])
    body=f'''
{pdp_promo_strip(slug)}<section class="pdp"><div class="wrap">
  {gallery(slug, p['image'])}
  <div>
    <div class="crumbs"><a href="{ov_href(k,rel)}">總覽</a><span>›</span><a href="{ov_href(k,rel,f'series/{sk}.html')}">{s['name']}</a><span>›</span><span>{esc(p['name'])}</span></div>
    <h1>{esc(p['name'])}</h1><div class="en">{esc(p['en'])} · {esc(p['made'])}</div>
    <div class="hook">{esc(p['hook'])}</div>
    <div class="buybox" id="buy">
      {f'<div class="promo-line">{PROMO.get("icon","")} {esc(PROMO.get("label","限時優惠"))}｜{esc(promo_offer(slug)[1])}<small>活動至 {PROMO["ends"]} 止；實際優惠以官方商店結帳頁為準</small></div>' if promo_offer(slug) else ''}
      <div class="row"><div class="price">{pr}<small>{esc(p['price_note'])} · USD</small></div><span class="badge badge-star">單次購買 · 無訂閱</span></div>
      {b['variants'] if picker else ''}
      {b['main_btn']}
      {b['trial']}{f'<p class="ov-trial-link"><a href="{ov_href(k,rel,f"{OV_TRIAL}.html")}">體驗裝是什麼？看兩晚體驗裝介紹 →</a></p>' if b['trial'] else ''}
      <ul class="micro">{''.join(f'<li>{x}</li>' for x in micro)}</ul>
      <p class="note">「直接結帳」只買這一項；加入購物車可以和其他產品一起結帳。結帳在 WiseQuest 官方商店完成，頁面價格為美元（USD），實際金額、幣別與運費以結帳頁顯示為準。</p>
      <ol class="flow"><li><b>選規格</b>{'在上方選擇數量／組合' if picker else '加入購物車或直接結帳'}</li><li><b>安全結帳</b>Visa・Apple Pay・PayPal・Shop Pay</li><li><b>收到貨</b>寄送{o['ship_to']}</li></ol>
    </div>
    {stats_row(slug)}
    <p class="desc">{esc(p['long'])}</p>
    <ul class="facts"><li>{esc(p['form'])}</li><li>{esc(p['spec'])}</li><li>成分完整列出 · 第三方純度檢測</li><li>30 天內未拆封可退</li></ul>
  </div>
</div></section>
<!--zebra-->{showcase_section(slug, rel, sc=c.get('showcase')) if c.get('showcase') else ''}
<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">適合誰</span><h2>這款適合你嗎？</h2></div>
  <div class="who"><div class="box yes"><h3>適合</h3><ul>{yes}</ul></div><div class="box no"><h3>不適合或請先諮詢醫師</h3><ul>{no}</ul></div></div>
</div></section>
{ingredients_section(slug, c.get('ingredients'))}
<section class="sec bg-cream"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">成分與用法</span><h2>你知道自己每天用的是什麼</h2></div>
  <div class="spec">
    <div class="box"><h3>成分</h3><ul><li><b>草本成分</b><span>{esc(p['herbs'])}</span></li><li><b>其他成分</b><span>{esc(p['actives'])}</span></li><li><b>製造</b><span>{esc(p['made'])}</span></li><li><b>劑型</b><span>{esc(p['form'])}</span></li></ul></div>
    <div class="box"><h3>用法與注意</h3><ul><li><b>建議用法</b><span>{esc(p['usage'])}</span></li><li><b>規格</b><span>{esc(p['spec'])}</span></li><li><b>注意事項</b><span>{esc(p['caution'])}</span></li></ul></div>
  </div>
  <div class="timeline"><div class="ic">⏱</div><div><b>關於感受：</b>{esc(c['expect'])}</div></div>
</div></section>
{how_section(slug)}{demo_section(slug, c['demo']) if c.get('demo') else ''}<!--/zebra-->
<section class="sec bg-green-light"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">常見問題</span><h2>購買前，你可能想知道</h2></div>
  <div class="faq-list">{faq_block(ov_faq(o,slug))}</div>
</div></section>
<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">搭配推薦</span><h2>{esc(c['cross_title'])}</h2></div>
  <div class="pgrid{' pgrid-1' if len(cross)==1 else ''}">{cards}</div>
</div></section>
{f'<section class="sec bg-cream"><div class="wrap"><div class="sec-head"><span class="eyebrow">選購指南</span><h2>買之前，可以先讀這幾篇</h2></div><div class="bgrid">{guides}</div></div></section>' if guides else ''}
<div class="buybar"><div class="wrap"><div class="t"><span class="price">{b['best_price'] if picker else pr}</span>{f'<span class="bb-promo">{PROMO.get("icon","")} {esc(promo_offer(slug)[0])}</span>' if promo_offer(slug) else ''}<span class="bb-name">{esc(p['name'])} · {esc(b['best_label'] if picker else p['price_note'])}</span></div>{b['bar_btn']}</div></div>
'''
    body=re.sub(r'<!--zebra-->(.*?)<!--/zebra-->',lambda m:zebra(m.group(1)),body,flags=re.S)
    og=SITE_URL+p['image'] if p['image'].startswith('/') else p['image']
    write(f'{k}/{slug}.html', ov_head(k,o,rel,f'{p["name"]}｜{p["hook"]}',p['desc'],f'product-{slug}',og_image=og)+ov_nav(k,o,rel,sk)+body+ov_footer(k,rel))

def ov_series_page(k, o, sk):
    rel='../../'; s=OV_SERIES[sk]
    cards=''.join(ov_card(k,x,rel) for x in s['products'])
    steps=''.join(f'<li><span class="how-k">{i+1}</span><b>{esc(t)}</b><span>{esc(x)}</span></li>' for i,(t,x) in enumerate(s['steps']))
    guides=''.join(ov_post_card(k,q,rel) for q in OV_POSTS if q['series']==sk)
    other=[x for x in OV_SERIES if x!=sk][0]
    body=f'''
<section class="hero"><div class="wrap">
  <div><div class="crumbs"><a href="{ov_href(k,rel)}">總覽</a><span>›</span><span>{s['name']}</span></div>
    <span class="eyebrow">{s['name']} · {s['en']}</span><h1>{esc(s['h1'])}</h1><p class="lead">{esc(s['lead'])}</p>
    <div class="hero-cta"><a class="btn btn-primary" href="#products">看這個系列的產品</a>{f'<a class="btn btn-ghost" href="{ov_href(k,rel,"guides/index.html")}">先讀選購指南</a>' if guides else ''}</div>
    <ul class="hero-trust"><li>外用保養品</li><li>成分完整列出</li><li>寄送{o['area_s']}</li></ul></div>
  <div class="hero-visual"><img src="{s['img']}" alt="{esc(s['name'])}" width="800" height="800" fetchpriority="high"></div>
</div></section>
{ov_series_promo(k, rel, sk)}<section class="sec" id="products"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">{s['name']} · 產品</span><h2>怎麼選、怎麼用</h2><p class="lead">價格為美元（USD），點「加入購物車」可以和其他產品一起到官方商店結帳；點「了解」看完整成分、用法與常見問題。</p></div>
  <div class="pgrid">{cards}</div>
  {f'<div style="margin-top:clamp(28px,4vw,44px)">{ov_trial_box(k, rel, "ov_series_trial")}</div>' if 'eye-patches' in s['products'] else ''}
</div></section>
<section class="sec bg-green-light"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">{esc(s['steps_title'][0])}</span><h2>{esc(s['steps_title'][1])}</h2></div>
  <ol class="how">{steps}</ol>
</div></section>
{f'<section class="sec"><div class="wrap"><div class="sec-head"><span class="eyebrow">選購指南</span><h2>關於{s["name"]}，先讀這幾篇</h2></div><div class="bgrid">{guides}</div></div></section>' if guides else ''}
<section class="sec bg-cream"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">常見問題</span><h2>關於{s['name']}</h2></div>
  <div class="faq-list">{faq_block(s['faq'])}</div>
</div></section>
<section class="sec"><div class="wrap"><div class="sec-head"><span class="eyebrow">另一個系列</span><h2>{OV_SERIES[other]['name']}</h2></div><div class="grid-2">{ov_series_card(k, other, rel)}</div></div></section>
'''
    write(f'{k}/series/{sk}.html', ov_head(k,o,rel,f'{s["name"]}｜{s["h1"]}',s['lead'],f'ov-series-{sk}',og_image=s['img'])+ov_nav(k,o,rel,sk)+body+ov_footer(k,rel))

def ov_guides_index(k, o):
    rel='../../'
    groups=''.join(f'<h2 class="ov-gh">{OV_SERIES[sk]["name"]}</h2><div class="bgrid">{"".join(ov_post_card(k,q,rel) for q in OV_POSTS if q["series"]==sk)}</div>' for sk in OV_SERIES if any(q['series']==sk for q in OV_POSTS))
    body=f'''
<section class="hero"><div class="wrap" style="grid-template-columns:1fr"><div>
  <div class="crumbs"><a href="{ov_href(k,rel)}">總覽</a><span>›</span><span>選購指南</span></div>
  <span class="eyebrow">選購指南 · {len(OV_POSTS)} 篇</span><h1>先懂怎麼選，再決定要不要買</h1>
  <p class="lead" style="max-width:760px">眼貼怎麼貼、買哪一盒、眼霜和修護霜怎麼選、精華液裡的成分各管什麼，我們整理成幾篇短短的指南。</p>
</div></div></section>
<section class="sec"><div class="wrap">{groups}</div></section>
'''
    write(f'{k}/guides/index.html', ov_head(k,o,rel,'選購指南｜眼貼、眼霜、修護霜、精華液怎麼選','眼貼怎麼貼、買哪一盒，眼霜、修護霜與精華液怎麼選、怎麼擦：WiseQuest 外用草本保養的選購指南。','ov-guides')+ov_nav(k,o,rel,'guides')+body+ov_footer(k,rel))

def ov_guide_page(k, o, q):
    rel='../../'; slug=q['primary_product']; p=ov_p(slug); s=OV_SERIES[q['series']]
    body_html=ov_links(q['body'], k, rel)
    related=''.join(ov_post_card(k,x,rel) for x in OV_POSTS if x['slug']!=q['slug'] and x['series']==q['series'])
    mentioned=[x for x in OV_ORDER if f'[[p:{x}]]' in q['body'] or x==slug]
    href=ov_href(k,rel,f'{slug}.html')
    pbox=(f'<div class="pbox"><img src="{p["image"]}" alt="{esc(p["name"])}"><b>{esc(p["name"])}</b><div class="price">{price_str(p)}</div><p>{esc(p["hook"])}</p>'
          f'<a class="btn btn-primary btn-sm btn-block" href="{href}">看產品與成分</a>{add_btn(slug,"加入購物車","btn btn-ghost btn-sm btn-block",src="post",style="margin-top:8px")}</div>')
    body=f'''
<section class="sec" style="padding-top:clamp(28px,4vw,52px)"><div class="wrap">
  <div class="article-head">
    <div class="crumbs"><a href="{ov_href(k,rel)}">總覽</a><span>›</span><a href="{ov_href(k,rel,'guides/index.html')}">選購指南</a><span>›</span><a href="{ov_href(k,rel,f"series/{q['series']}.html")}">{s['name']}</a></div>
    <span class="series-tag s-{q['series']}"><span class="dot"></span>{s['name']} · 選購指南</span>
    <h1>{esc(q['title'])}</h1>
    <div class="meta"><span>優健堂編輯部</span><span>約 {q['reading_min']} 分鐘</span></div>
  </div>
  {f'<div class="article-cover"><img src="{ov_post_image(q,rel)}" alt="{esc(q["title"])}" width="1200" height="675" fetchpriority="high"></div>' if 'img/post-' in ov_post_image(q,rel) else ''}
  <div class="article-layout">
    <article class="article">
      {ov_promo_box(k, rel, mentioned)}
      {body_html}
      <div class="disc-inline"><b>聲明：</b>本文為一般保養資訊與選購觀點，不構成醫療建議；文中產品為外用保養品，不是藥品。每個人的膚質與感受不同；首次使用請先做局部測試，眼貼孕婦請勿使用，其他產品在懷孕或哺乳期間使用前請諮詢醫師。</div>
    </article>
    <aside class="aside">
      {pbox}
      <div class="tbox"><h3>{s['name']}</h3><p style="font-size:14px;color:var(--ink-2);margin-bottom:10px">{esc(s['hook'])}</p><a class="btn btn-ghost btn-sm btn-block" href="{ov_href(k,rel,f"series/{q['series']}.html")}">看{s['name']}系列</a></div>
    </aside>
  </div>
  {f'<div class="related"><div class="sec-head"><span class="eyebrow">延伸閱讀</span><h2>同系列的其他指南</h2></div><div class="bgrid">{related}</div></div>' if related else ''}
</div></section>
'''
    write(f'{k}/guides/{q["slug"]}.html', ov_head(k,o,rel,q['title'],q['description'],f'ov-guide-{q["slug"]}',og_image=ov_post_image(q))+ov_nav(k,o,rel,'guides')+body+ov_footer(k,rel))

# 海外版常見問題（主站 FAQS 有膠囊、累積型、FDA、黃醫師與美國運費門檻，海外頁另寫；依 BRIEF_OV.md，不提醫師背書與中醫）
def ov_faqs(o):
    return {
 '產品與使用':[
  ('這些產品是藥品嗎？','不是。草本冷敷眼貼、草本舒緩修護眼霜、草本舒緩修護霜與草本煥顏提升精華液都是外用保養品，不是藥品，不能取代醫師的診斷或治療。如有持續不適，請諮詢醫師。'),
  ('第一次買，從哪一款開始？','想要一段睡前的清涼放鬆，先從 $6 兩晚眼貼體驗裝開始，單獨訂購全球免運；想把每天的保濕顧好，從舒緩修護霜開始；在意肌膚看起來的光澤與緊緻感，再加上煥顏提升精華液。'),
  ('多久會有感覺？','眼貼多數人貼上就能感受到清涼；眼霜與修護霜擦上時有滋潤、清涼的膚感；精華液的光澤感通常是最先注意到的。每個人的膚質與感受不同。'),
  ('眼貼會進到眼睛裡嗎？','不會。眼貼貼在內眼角、外眼角與下眼瞼下方的肌膚上，不入眼。日本製造、不含防腐劑。'),
  ('可以幾款一起用嗎？','可以。擦的順序是精華液 → 眼霜 → 修護霜；晚上有時間時，再貼草本冷敷眼貼。白天保養之後記得防曬。'),
  ('敏感肌、男生可以用嗎？','四款都男女適用。敏感肌也可以使用，首次使用前請先在前臂內側做 24 小時皮膚測試。'),
  ('懷孕或哺乳期間可以用嗎？','眼貼孕婦請勿使用；眼霜、修護霜與精華液在懷孕或哺乳期間，使用前請先諮詢醫師。')],
 '成分與製造':[
  ('在哪裡製造？','草本冷敷眼貼在日本製造；草本舒緩修護眼霜的原料研發來自日本，在美國灌裝生產；舒緩修護霜與煥顏提升精華液在美國製造。'),
  ('成分有完整列出嗎？','有。每款產品頁都列出草本與其他成分、用法與注意事項。眼貼不含防腐劑；眼霜不含苯氧乙醇、化學防腐劑、人工香精、合成色素與酒精。'),
  ('一瓶（一盒）可以用多久？','眼貼 1 盒 60 片，每晚 6 片約 10 晚；兩晚體驗裝 12 片約 2 晚。眼霜 20g，每次米粒大小，開封後建議 6 個月內用完。修護霜 30g、精華液 30ml，早晚使用各約 60 天。')],
 '購買、運送與退貨':[
  (f'寄得到{o["ship_to"]}嗎？',f'可以。WiseQuest 官方商店寄送{o["ship_to"]}，結帳時填寫收件地址即可。'),
  ('運費怎麼算？','兩晚眼貼體驗裝單獨訂購全球免運；正裝的運費依寄送地區計算，結帳頁會顯示。'),
  ('頁面上的價格是什麼幣別？','頁面上的價格是美元（USD）。結帳在官方商店完成，系統可能依寄送地區顯示當地幣別；實際金額、幣別與運費以結帳頁顯示為準。'),
  ('怎麼結帳？','把產品加入購物車，按「前往結帳」，就會帶著購物車裡的所有產品到 WiseQuest 官方商店安全結帳，支援 Visa、Mastercard、Apple Pay、Google Pay、PayPal、Shop Pay 等。只買一項時，也可以在產品頁按「直接結帳」。'),
  ('多久出貨？','工作日 48 小時內出貨。眼貼與其他商品可能由不同倉庫出貨、分開送達；到貨時間依寄送地區而定。'),
  ('可以退貨嗎？','收到商品後 30 天內，未拆封、封條完整並附原始包裝的商品可申請退貨；基於衛生考量，已拆封的個人護理商品無法退貨。請先來信 service@uhealthfit.com 取得退貨指引。'),
  ('體驗裝有購買限制嗎？','每個家庭限購一份，且不與其他優惠券或促銷活動疊加。'),
  ('有訂閱或自動續訂嗎？','沒有。所有產品都是單次購買，不會自動續訂，也不用辦取消。')],
 '關於我們':[
  ('優健堂 UHealthFit 和 WiseQuest 是什麼關係？','優健堂 UHealthFit 是由美國紐約 Uhealth Trading Inc. 經營的健康與保養產品平台；WiseQuest 是平台上的草本保養品牌。本區介紹 WiseQuest 的四款外用保養品；品牌與公司資訊請見「關於我們」頁。'),
  ('有問題怎麼聯絡？','來信 service@uhealthfit.com，我們會盡快回覆。')],
    }
def ov_faq_page(k, o):
    rel='../'
    groups=''.join(f'<div class="faq-group"><h3>{g}</h3>{faq_block(items)}</div>' for g,items in ov_faqs(o).items())
    body=f'''
<section class="hero"><div class="wrap" style="grid-template-columns:1fr"><div>
  <div class="crumbs"><a href="{ov_href(k,rel)}">總覽</a><span>›</span><span>常見問題</span></div>
  <span class="eyebrow">常見問題 · 寄送{o['area_s']}</span><h1>購買前，你可能想知道</h1>
  <p class="lead" style="max-width:760px">產品怎麼用、在哪裡製造、運費與幣別、怎麼結帳與退貨。找不到答案的話，來信 service@uhealthfit.com。</p>
</div></div></section>
<section class="sec" style="padding-top:0"><div class="wrap"><div class="faq-list">{groups}</div><p class="ov-faq-more">想多認識我們？<a href="{ov_href(k,rel,'about.html')}">看品牌介紹：產地、成分與公司資訊 →</a></p></div></section>
<section class="sec bg-green-light"><div class="wrap" style="text-align:center">
  <div class="sec-head" style="margin-left:auto;margin-right:auto"><span class="eyebrow">下一步</span><h2>先試兩晚，或直接看四款產品</h2></div>
  <div class="hero-cta" style="justify-content:center">{add_btn(OV_TRIAL,'$6 兩晚眼貼體驗裝加入購物車','btn btn-primary',src='ov_faq')}<a class="btn btn-ghost" href="{ov_href(k,rel)}#products">看全部產品</a></div>
</div></section>
'''
    write(f'{k}/faq.html', ov_head(k,o,rel,'常見問題｜產品、運費、幣別與退貨','WiseQuest 外用草本保養常見問題：怎麼用、在哪裡製造、運費與幣別、怎麼結帳與退貨。','ov-faq')+ov_nav(k,o,rel,'faq')+body+ov_footer(k,rel))

# 海外版品牌介紹（主站 about-us 以中醫與黃醫師為主軸；海外頁依 BRIEF_OV.md 另寫：不提醫師背書、不談中醫與研究、不放引言）
OV_ABOUT_CARES=[
 ('產地說清楚','草本冷敷眼貼在日本製造；草本舒緩修護眼霜的原料研發來自日本，在美國灌裝生產；舒緩修護霜與煥顏提升精華液在美國製造。'),
 ('成分完整列出','每款產品頁都列出草本與其他成分、用法與注意事項。眼貼不含防腐劑；眼霜不含苯氧乙醇、化學防腐劑、人工香精、合成色素與酒精。'),
 ('只寫感受得到的事','我們只寫貼上、擦上時感受得到的：清涼感、滋潤感，以及肌膚看起來的光澤。保養品就說保養品做得到的事；每個人的感受也不同。'),
 ('從小份量開始','每款產品頁都寫清楚用量、順序與一瓶能用多久。眼貼可以先從 $6 兩晚體驗裝試起，單獨訂購全球免運，不必一次買大盒。'),
]
OV_ABOUT_HERBS=[
 ('花草茶裡的熟面孔','菊花、決明子常見於花草茶，也常一起出現；五味子的名稱，來自它酸、甜、苦、辛、鹹五種味道。這幾味都在草本冷敷眼貼裡。'),
 ('餐桌上常見的草本','當歸、人參、茯苓都是常見的傳統草本，也常用於燉湯。眼霜與煥顏提升精華液裡都有它們。'),
 ('保養品裡的好搭檔','草本之外，再搭配透明質酸、胜肽、神經醯胺、維生素 E 等常見的保養成分，讓膚感更滋潤、好吸收。'),
]
def ov_about_page(k, o):
    rel='../'
    cares=''.join(f'<div class="card white"><div class="num">0{i+1}</div><h3>{esc(t)}</h3><p>{esc(d)}</p></div>' for i,(t,d) in enumerate(OV_ABOUT_CARES))
    herbs=''.join(f'<div class="card"><h3>{esc(t)}</h3><p>{esc(d)}</p></div>' for t,d in OV_ABOUT_HERBS)
    series=''.join(ov_series_card(k,sk,rel) for sk in OV_SERIES)
    fp=' fetchpriority="high"'
    pics=''.join(f'<a href="{ov_href(k,rel,f"{x}.html")}"><img src="{ov_p(x)["image"]}" alt="{esc(PRODUCTS[x]["name"])}" width="600" height="600"{"" if i else fp}></a>' for i,x in enumerate(OV_ORDER))
    info=[('經營公司','Uhealth Trading Inc.（美國紐約）'),
          ('公司地址','90 North St, Suite D, Middletown, NY 10940, USA'),
          ('客服信箱','<a href="mailto:service@uhealthfit.com">service@uhealthfit.com</a>'),
          ('購買方式','WiseQuest 官方商店安全結帳，支援 Visa、Mastercard、Apple Pay、Google Pay、PayPal、Shop Pay 等'),
          ('寄送地區',f'{esc(o["ship_to"])}；兩晚眼貼體驗裝單獨訂購全球免運，正裝運費依寄送地區計算'),
          ('價格與幣別','頁面價格為美元（USD）；實際金額、幣別與運費以結帳頁為準'),
          ('出貨','工作日 48 小時內出貨'),
          ('退貨','收到商品後 30 天內，未拆封、封條完整的商品可申請退貨')]
    dl=''.join(f'<dt>{t}</dt><dd>{d}</dd>' for t,d in info)
    body=f"""
<section class="hero"><div class="wrap">
  <div><div class="crumbs"><a href="{ov_href(k,rel)}">總覽</a><span>›</span><span>關於我們</span></div>
    <span class="eyebrow">關於 WiseQuest · 寄送{o['area_s']}</span>
    <h1>簡單、好上手的草本外用保養</h1>
    <p class="lead">WiseQuest 是優健堂 UHealthFit 平台上的草本保養品牌；優健堂由美國紐約的 Uhealth Trading Inc. 經營。本區介紹 WiseQuest 的四款外用保養品：日本製草本冷敷眼貼，以及眼霜、舒緩修護霜與煥顏提升精華液，在官方商店安全結帳，寄送{o['ship_to']}。</p>
    <div class="hero-cta"><a class="btn btn-primary" href="{ov_href(k,rel)}#products">看四款產品</a><a class="btn btn-ghost" href="{ov_href(k,rel,'faq.html')}">常見問題</a></div>
    <ul class="hero-trust"><li>日本・美國製造</li><li>成分完整列出</li><li>30 天內未拆封可退</li></ul></div>
  <div class="ov-about-pics">{pics}</div>
</div></section>
<section class="sec"><div class="wrap" style="max-width:860px">
  <div class="sec-head"><span class="eyebrow">我們的想法</span><h2>好的保養，不必複雜</h2></div>
  <p class="lead" style="font-size:17px">生活已經夠忙了：白天在螢幕前，晚上還在滑手機，換季時肌膚也跟著變得乾燥。保養不該再多一件麻煩事。</p>
  <p class="lead" style="font-size:17px;margin-top:14px">所以我們只做幾款好上手的外用保養，把成分、用法、份量與價格寫清楚，讓它變成每天一段舒服的小習慣：睡前貼上眼貼、感受一陣清涼的半小時，或是早晚擦上修護霜的那一分鐘。</p>
</div></section>
<section class="sec bg-cream"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">我們在意的事</span><h2>四件事，每款產品都一樣</h2></div>
  <div class="grid-4">{cares}</div>
</div></section>
<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">配方裡的草本</span><h2>很多是你早就認識的植物</h2><p class="lead">每款產品的完整成分，都列在各自的產品頁。</p></div>
  <div class="grid-3">{herbs}</div>
</div></section>
<section class="sec bg-cream"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">兩個系列</span><h2>從眼周，或從肌膚開始</h2></div>
  <div class="grid-2">{series}</div>
</div></section>
<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">公司與購買資訊</span><h2>誰在經營、怎麼買、怎麼退</h2></div>
  <dl class="ov-info">{dl}</dl>
</div></section>
<section class="sec bg-green-light"><div class="wrap" style="text-align:center">
  <div class="sec-head" style="margin-left:auto;margin-right:auto"><span class="eyebrow">下一步</span><h2>先試兩晚，再決定要不要買大盒</h2></div>
  <div class="hero-cta" style="justify-content:center">{add_btn(OV_TRIAL,'$6 兩晚眼貼體驗裝加入購物車','btn btn-primary',src='ov_about')}<a class="btn btn-ghost" href="{ov_href(k,rel,f'{OV_TRIAL}.html')}">看體驗裝介紹</a></div>
</div></section>
"""
    write(f'{k}/about.html', ov_head(k,o,rel,'關於我們｜WiseQuest 草本外用保養','WiseQuest 是優健堂 UHealthFit 平台上的草本保養品牌，由美國紐約 Uhealth Trading Inc. 經營。眼貼日本製造，眼霜、修護霜與精華液美國製造，成分完整列出，官方商店安全結帳。','ov-about',og_image=PRODUCTS['eye-patches']['image'])+ov_nav(k,o,rel,'about')+body+ov_footer(k,rel))

def ov_hub(k, o):
    rel='../'
    prods=''.join(ov_card(k,x,rel) for x in OV_ORDER)
    series=''.join(ov_series_card(k,sk,rel) for sk in OV_SERIES)
    guides=''.join(ov_post_card(k,q,rel) for q in OV_POSTS[:6])
    trial=add_btn('eye-patches-trial','先試 $6 兩晚眼貼體驗裝','btn btn-primary',src='ov_hub')
    promo=ov_promo_banner(k, rel)
    body=f'''
{promo}<section class="hero"><div class="wrap">
  <div><span class="eyebrow">WiseQuest 草本外用保養 · 寄送{o['area']}</span>
    <h1>睡前一段清涼，每天一點滋潤</h1>
    <p class="lead">日本製草本冷敷眼貼，加上眼霜、舒緩修護霜與煥顏精華液。全部在 WiseQuest 官方商店安全結帳，寄送{o['ship_to']}；兩晚眼貼體驗裝單獨訂購全球免運。</p>
    <div class="hero-cta">{trial}<a class="btn btn-ghost" href="{ov_href(k,rel,'eye-patches.html')}">看草本冷敷眼貼</a></div>
    <ul class="hero-trust"><li>日本・美國製造</li><li>成分完整列出</li><li>30 天內未拆封可退</li></ul></div>
  <div class="hero-visual"><img src="{PRODUCTS['eye-patches']['image']}" alt="WiseQuest 草本冷敷眼貼" width="800" height="800"{'' if promo else ' fetchpriority="high"'}></div>
</div></section>
<section class="sec"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">兩個系列</span><h2>從眼周，或從肌膚開始</h2></div>
  <div class="grid-2">{series}</div>
</div></section>
<section class="sec bg-cream" id="products"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">全部產品 · {len(OV_ORDER)} 款</span><h2>四款外用草本保養</h2><p class="lead">價格為美元（USD），實際金額、幣別與運費以結帳頁為準。加入購物車可以一起結帳。</p></div>
  <div class="pgrid">{prods}</div>
</div></section>
<section class="sec" id="trial"><div class="wrap">{ov_trial_box(k, rel, 'ov_hub_trial')}</div></section>
{f'<section class="sec"><div class="wrap"><div class="sec-head"><span class="eyebrow">選購指南</span><h2>先懂怎麼選，再決定要不要買</h2></div><div class="bgrid">{guides}</div><p style="text-align:center;margin-top:22px"><a class="btn btn-ghost" href="{ov_href(k,rel,"guides/index.html")}">看全部 {len(OV_POSTS)} 篇指南</a></p></div></section>' if guides else ''}
<section class="sec bg-green-light"><div class="wrap">
  <div class="sec-head"><span class="eyebrow">購買須知</span><h2>在官方商店安全結帳</h2></div>
  <div class="grid-4">
    <div class="card white"><h3>寄送{o['area_s']}</h3><p>結帳時填寫收件地址即可。兩晚眼貼體驗裝單獨訂購全球免運；正裝運費依寄送地區計算，以結帳頁為準。</p></div>
    <div class="card white"><h3>價格與幣別</h3><p>頁面價格為美元（USD）；結帳頁可能依寄送地區顯示當地幣別，實際金額以結帳頁為準。</p></div>
    <div class="card white"><h3>出貨</h3><p>工作日 48 小時內出貨；眼貼與其他商品可能由不同倉庫出貨、分開送達。</p></div>
    <div class="card white"><h3>退貨</h3><p>收到商品後 30 天內，未拆封、封條完整的商品可申請退貨；請先來信 service@uhealthfit.com。</p></div>
  </div>
  <p style="text-align:center;margin-top:22px"><a class="btn btn-ghost" href="{ov_href(k,rel,'about.html')}">認識 WiseQuest 與公司資訊</a></p>
</div></section>
'''
    write(f'{k}/index.html', ov_head(k,o,rel,'WiseQuest 草本外用保養｜眼貼、眼霜、修護霜、精華液','日本製草本冷敷眼貼，加上眼霜、舒緩修護霜與煥顏精華液。在 WiseQuest 官方商店安全結帳；兩晚眼貼體驗裝單獨訂購全球免運。','ov-home',og_image=PRODUCTS['eye-patches']['image'])+ov_nav(k,o,rel,'hub')+body+ov_footer(k,rel))

# 海外頁不能出現的字詞（建置後掃描可見文字；出現就停止建置）
OV_FORBIDDEN = ['明目','護眼','中醫','透皮','眼藥水','人工淚液','研究','大學','穴位','古方','經絡','肝開竅','氣血','LumiView','膠囊','三寶','淨顏霜','FDA','黃醫師','類固醇','濕疹','蚊蟲','痘','美國免運','美國地區','累積型','除皺','逆齡','抗老','評價','緩解','疲勞','乾澀','酸澀','視力','眼科','乾眼','近視','發炎','角膜']
def ov_check(path):
    s=open(os.path.join(DIST,path),encoding='utf8').read()
    vis=H.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'<(script|style)\b.*?</\1>','',s[s.index('<body'):],flags=re.S)))
    vis=vis.replace('修護眼','')  # 「草本舒緩修護眼霜」裡的「護眼」不算
    hit=[w for w in OV_FORBIDDEN if w in vis]
    if hit: raise SystemExit(f'{path}：海外頁出現不能用的字詞 {hit}')
    out=[h for h in re.findall(r'href="(/[^"]*)"',s) if not h.split('?')[0].startswith(('/'+path.split('/')[0]+'/','/css/','/js/','/img/'))]
    if out: raise SystemExit(f'{path}：連到區塊外 {out[:3]}')

def build_overseas():
    for k,o in OVERSEAS.items():
        ov_hub(k,o)
        for sk in OV_SERIES: ov_series_page(k,o,sk)
        for slug in OV_PAGES: ov_product_page(k,o,slug)
        ov_faq_page(k,o)
        ov_about_page(k,o)
        if OV_POSTS:
            ov_guides_index(k,o)
            for q in OV_POSTS: ov_guide_page(k,o,q)
        for root,_,files in os.walk(os.path.join(DIST,k)):
            for fn in files:
                if fn.endswith('.html'): ov_check(os.path.relpath(os.path.join(root,fn),DIST))

def llms_txt():
    # /llms.txt：給 AI 搜尋與助理看的網站摘要（llmstxt.org 格式）。內容全部取自本檔與 build_en.py 的資料，價格、品名改了會跟著更新
    def price(p): return price_str(p) + ('起' if p.get('variants') else '') if p.get('price') else '組合價見官方商店'  # price_str：$29.90、$119（:g 會寫成 $29.9）
    out=['# 優健堂 UHealthFit × WiseQuest','',
         '> us.uhealthfit.com 是 WiseQuest 草本保健系列的介紹網站，由優健堂 UHealthFit（Uhealth Trading Inc.，美國紐約州）經營：六大日常養護系列、產品說明與選購指南，繁體中文為主，另有英文頁（/en/）。配方由中國中西醫結合執業醫師黃醫師研發。',
         '','本站負責介紹與選購說明；購買在官方商店完成（中文頁到 zh.uhealthfit.com，英文頁到 uhealthfit.com）。膠囊類為膳食補充劑，乳霜、精華液與眼貼為日常保養品，都不是藥品，不能診斷、治療或預防任何疾病；價格以官方商店結帳頁為準。客服信箱：service@uhealthfit.com。','',
         '## 六大系列']
    out+=[f"- [{SERIES[k]['name']}]({page_url(f'series/{k}.html')}): {SERIES[k]['h1']}" for k in SERIES_ORDER]
    out+=['','## 產品']
    out+=[f"- [{PRODUCTS[s]['name']}]({page_url(f'products/{s}.html')}): {PRODUCTS[s]['hook']}（{price(PRODUCTS[s])}）" for s in PRODUCT_PAGES]
    out+=['','## 選購指南']
    out+=[f"- [{p['title']}]({page_url('blog/'+p['slug']+'.html')}): {p['description']}" for p in POSTS]
    out+=['','## 關於與常見問題',
          f"- [關於我們]({page_url('about-us.html')}): 優健堂 UHealthFit 與 WiseQuest 的關係、品質與製造說明",
          f"- [研發者黃醫師]({page_url('about.html')}): 黃醫師的背景與品牌理念",
          f"- [常見問題]({page_url('faq.html')}): 產品性質、使用方式、購買、運送與退貨",
          f"- [30 秒測驗]({page_url('quiz.html')}): 6 題找出最適合先開始的系列"]
    en=sys.modules.get('build_en')
    if en:
        out+=['','## English pages',f"- [Home]({page_url('en/index.html')}): WiseQuest herbal formulas explained for US readers; checkout at uhealthfit.com"]
        out+=[f"- [{en.COLL[k]['name']}]({page_url(en.cpath(k))}): {en.COLL[k]['h1']}" for k in en.COLL_ORDER]
        out+=[f"- [{en.P[s]['name']}]({page_url(en.ppath(s))}): {en.P[s]['hook'].replace('†','')} ({price_str(en.P[s])})" for s in en.PRODUCT_ORDER]
        out+=[f"- [{p['title']}]({page_url(en.gpath(p['slug']))}): {p['description']}" for p in en.POSTS]
        out+=[f"- [Our approach to herbs]({page_url('en/approach.html')}): how the Chinese herbal tradition is used here, in plain terms",
              f"- [FAQ]({page_url('en/faq.html')}): product types, ordering, shipping and returns"]
    out+=['','## Optional',f"- [sitemap.xml]({SITE_URL}/sitemap.xml)",f"- [官方商店（中文）]({SHOP})",'- [Official store (English)](https://uhealthfit.com)']
    return '\n'.join(out)+'\n'

def build_misc(en_pages=()):
    pages=['index.html','about-us.html','about.html','faq.html','quiz.html','blog/index.html','series/index.html','products/index.html']+[f'series/{k}.html' for k in SERIES_ORDER]+[f'products/{s}.html' for s in PRODUCT_PAGES]+[f'blog/{p["slug"]}.html' for p in POSTS]+list(en_pages)
    sm='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{page_url(p)}</loc><lastmod>{LASTMOD.get(p,{}).get("date",BUILD_DATE)}</lastmod></url>\n' for p in pages)+'</urlset>\n'
    write('sitemap.xml', sm)
    json.dump({k:LASTMOD[k] for k in sorted(LASTMOD) if k in pages}, open(LASTMOD_FILE,'w',encoding='utf8'), ensure_ascii=False, indent=1)
    write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n')
    # Cloudflare Pages 轉址：改過網址的文章，舊網址 301 到新網址（含 .html 版本）
    write('_redirects', ''.join(f'/blog/{old} /blog/{new} 301\n/blog/{old}.html /blog/{new} 301\n' for old,new in POST_REDIRECTS))
    os.makedirs(os.path.join(DIST,'css'),exist_ok=True); os.makedirs(os.path.join(DIST,'js'),exist_ok=True)
    open(os.path.join(DIST,'css','style.css'),'w',encoding='utf8').write(CSS_OUT)
    open(os.path.join(DIST,'js','main.js'),'w',encoding='utf8').write(JS_OUT)
    write('llms.txt', llms_txt())
    open(os.path.join(DIST,'js','cart-data.js'),'w',encoding='utf8').write(cart_js())  # 購物車資料（中文頁 footer 載入）
    os.makedirs(os.path.join(DIST,'img'),exist_ok=True)
    for f in os.listdir(os.path.join(ROOT,'src','img')): shutil.copy(os.path.join(ROOT,'src','img',f), os.path.join(DIST,'img',f))
    readme=f'''# 優健堂 UHealthFit × WiseQuest 介紹網站（靜態 HTML）
製作：NTD Digital · {TODAY}

## 結構
- index.html 首頁 ｜ series/ 六大系列頁 ｜ products/ 11 個單品／組合頁 ｜ blog/ 選購指南首頁＋{len(POSTS)} 篇
- free/eye-care-7-day.html、free/2027-calendar.html 免費下載頁（廣告落地頁，noindex、不進 sitemap；Email 分別進 Klaviyo List T6wWLP／UfVMEF，觸發 Flow TEef5H（7 天護眼 8 封）／SEFaUZ（月曆寄送 1 封）；build.py 的 LEAD_FLOWS_LIVE 已是 True，Flow 若暫停請改回 False 重建）
- tw-hk/、intl/ 海外廣告區塊（台港澳、加澳紐英；noindex、不進 sitemap 與 llms.txt，只在區塊內互連）：總覽、眼周／肌膚兩個系列頁、四款外用產品頁（眼貼、眼霜、修護霜、精華液）、選購指南（build-src/posts-ov/）。文案依 build-src/BRIEF_OV.md：不寫「明目」與中醫、不放研究與評價；建置時會掃描禁用字詞與區塊外連結。購物車與結帳沿用網站的（/zh-hant-us/）。資料在 build.py 的 OVERSEAS／OV_SERIES／OV_COPY，美國產品資料改了要一併檢查
- quiz.html 30 秒測驗（結果→系列／產品／指南；Email 留資送 Klaviyo Email List）｜ about-us.html 關於我們（優健堂）｜ about.html 研發者黃醫師與品牌理念 ｜ faq.html
- css/style.css、js/main.js 共用（建置時由 build-src/src/ 的原始檔壓縮後輸出：build-src/minify.py 去掉註解與不影響語意的空白，要改請改原始檔；`python3 build-src/minify.py` 可單獨檢查壓縮結果）｜ sitemap.xml、robots.txt、llms.txt（給 AI 搜尋看的網站摘要，由 build.py 的 llms_txt() 產生）
- 圖片尺寸：build-src/imgdims.json 記錄每張圖的寬高，建置時替 <img> 補上 width／height（避免載入時版面跳動）。換圖或新增圖片後執行 `python3 build-src/imgdims.py` 再重建；建置結束若提示有圖片查不到尺寸，也是跑這一支
- **en/ 英文頁**（https://us.uhealthfit.com/en/）：首頁、6 個 collections、10 個產品頁、guides 首頁＋{len(build_en.POSTS) if 'build_en' in sys.modules else 8} 篇、quiz、approach（中醫觀念白話說明）、about、faq、en/404.html。不是中文翻譯，而是依美國主流讀者對中醫與草藥的認知角度另外撰寫；撰寫規範見 `build-src/BRIEF_EN.md`。資料與模板在 `build-src/build_en.py`，英文文章在 `build-src/posts-en/`。英文產品頁的「Buy」用 cart permalink 直接進 Shopify 結帳（shop.uhealthfit.com/cart/…，可選規格；variant ID 在 build_en.py 的 VARIANT_IDS），產品卡片等其他地方連 uhealthfit.com 英文商品頁（沒有護眼三寶組合，因為英文商店沒有）；中英對應頁互相輸出 hreflang，導覽列有 EN／中文 切換

## 部署
Cloudflare Pages：連結 GitHub repo 的 main 分支，push 後自動部署。正式網址 https://us.uhealthfit.com/（自訂網域，DNS 在 GoDaddy：CNAME us → uhealthfit-zh.pages.dev）；Cloudflare 預設網址 https://uhealthfit-zh.pages.dev/。更換網域時改 build-src/build.py 的 SITE_URL 重建。Cloudflare 會把 .html 網址 308 轉址成乾淨網址（/about、/products/calmoon、/blog/）；站內連結、標準網址、sitemap 與結構化資料都輸出乾淨網址（build.py 的 clean_links／page_url），不存在的網址由 404.html 回應 404。sitemap 的 lastmod 來自 build-src/lastmod.json（內容雜湊有變才更新日期，請一起 commit）。GitHub Pages 已不再使用（ntddigital.github.io 上的舊副本仍帶著追蹤碼，請下架）。\n\n## 怎麼改網站\n不要直接改根目錄的 HTML（34 頁會不同步）。改 `build-src/` 裡的資料與模板，然後在 repo 根目錄執行 `python3 build-src/build.py`，再 commit & push：\n- 產品、系列、FAQ、測驗題目：`build-src/build.py` 上半部的 SERIES / PRODUCTS / QUIZ / FAQS\n- 導購文章：`build-src/posts/<slug>.html`（第一行 JSON meta → `---END-META---` → HTML 片段）；新增文章請加入 build.py 的 POST_ORDER\n- 樣式／互動：`build-src/src/style.css`、`build-src/src/main.js`\n- 文案合規規範：`build-src/BRIEF.md`\n- 選購指南文章封面：`build-src/covers/`（背景圖在 bg/；先 `sh build-src/covers/fetch.sh` 下載官網產品與草本實拍，再 `swift build-src/covers/covers.swift [slug]` 重畫，輸出到 build-src/src/img/post-<slug>.jpg）
- 本機預覽：`python3 build-src/serve.py`（模擬 Cloudflare 的乾淨網址與 404；.claude/launch.json 的 static-site 也是用它）。本機不會載入 GTM／GA4／Meta，追蹤碼只在 us.uhealthfit.com 啟用
- Logo 與圖片：導覽列用 uhealthfit.com 的優健堂 SVG（LOGO）、頁尾用 zh.uhealthfit.com 商店頁首的 UHealthFit 白色字標（`build-src/src/img/`）；六大系列情境照與產品實拍取自 zh.uhealthfit.com（Shopify CDN，見 build.py 的 SHOP_CDN／shop_img，`&width=` 可調尺寸），其餘產品圖取自 uhealthfit.com
上線前：
1. 自訂網域 us.uhealthfit.com 已上線，SITE_URL 已設為正式網域；
2. 追蹤碼已安裝（build.py 的 GTM_ID／GA4_ID／META_PIXEL_ID，與 zh.uhealthfit.com 相同），只在正式網域 us.uhealthfit.com 載入：GTM GTM-W58N8HRV、GA4 G-M63Z9F6FR7（gtag.js）、Meta Pixel 2216128798841618。js/main.js 會在加入購物車時送出 GA4 add_to_cart（items 用商店的 shopify_ZZ_產品ID_規格ID 格式，另帶 cart_source 標示按鈕位置）與 Meta AddToCart（只帶金額）、移除時送 remove_from_cart、打開購物車送 view_cart、按「放回購物車」送 cart_restore，按結帳或「直接結帳」時送出 begin_checkout_redirect（帶金額與件數；GA4 的自訂事件不收 items，所以 begin_checkout_redirect 與 cart_restore 沒有商品明細，結帳的商品明細看商店送的 begin_checkout）與 ShopRedirect（網站不送 begin_checkout，避免和商店重複計算）、測驗完成送 quiz_complete、留資送 generate_lead 與 Lead；
3. 購物車：中文頁的購買按鈕是「加入購物車」，內容存在訪客瀏覽器的 localStorage（uhf_cart_v1），結帳時用 Shopify cart permalink（zh.uhealthfit.com/zh-hant-us/cart/規格ID:數量,…）把多個商品一次帶進官方商店結帳，結帳後清空並保留 3 天的「放回購物車」；產品頁另有「直接結帳」只買單一項。商品資料（名稱、規格、價格、圖片、免運門檻分組）由 build.py 的 cart_catalog() 從 PRODUCTS／PROMO／VARIANT_IDS／SHOPIFY_PRODUCTS 產生到 js/cart-data.js，商店改價或改規格時改 build.py 再重建即可；免運門檻依商店運送政策（眼貼滿 $79、其他滿 $200，見 FREE_SHIP）；試用裝每戶限 1 份。活動限定規格（PROMO_ONLY）在活動結束後會自動從購物車移除。活動期間購物車另有升級提示與加購（build.py 的 CART_NUDGES，依 XN26 節日推廣漏斗藍圖第 3 節）：一次最多一個升級提示（把散裝規格直接換成組合規格，因為贈品綁在組合規格上）和一個加購，GA4 送 cart_nudge_shown／cart_nudge_accepted（參數 nudge_id、nudge_type；要在 GA4 報表看這兩個參數，需先在 GA4 管理 → 自訂定義建立事件範圍的自訂維度），換購時另送 remove_from_cart／add_to_cart（cart_source=cart_nudge），活動結束自動關閉。中文購物車另有「送禮備註（選填）」：結帳時以 cart permalink 的 note 參數帶到官方商店，顯示在訂單的備註欄；備註不寫進連結的 href（GA4 外連點擊會記下 href），按下結帳時才組進網址另開分頁；begin_checkout_redirect 帶 gift_note=1／0，不帶備註內容。購物車結帳、「直接結帳」和其他連到 zh.uhealthfit.com 的連結（例如文章內文的商品頁連結）：訪客若從廣告或帶 UTM 的連結進站，會原樣帶上原本的 UTM 與點擊編號（fbclid、gclid 等）；沒有來源時不加任何參數（兩個子網域共用 GA4 資源與 _ga cookie，自製 UTM 會把自然流量的來源改記成 uhealthfit-site／referral；請在 GA4 管理 → 資料串流 → 列出不想要的參照連結 加入 uhealthfit.com）。Meta 事件不帶產品、頁面或電子書類別；
4. Klaviyo：公開 company_id Xxa5rp、List TKC3Bu（Email List, single opt-in）；留資會帶 quiz_result 屬性，可用來建 Flow。
4b. 海外頁 /intl/（加澳紐英）的 Cookie 同意：英國、歐盟／歐洲經濟區、瑞士、魁北克的訪客先看到同意橫幅，選了才載入 GA4／GTM／Meta Pixel；其他地區照常直接載入。地區由 `functions/intl/_middleware.js` 設的 cookie `uh-ip-country` 判斷（沒有 cookie 時視為需要同意），清單在 build.py 的 `OV_CONSENT_SCOPE`，選擇存在 cookie `uh-consent`（和英文頁同格式）。/tw-hk/ 沒有套用。本機測試：`/intl/?uh-geo=GB`。
5. 英文頁追蹤：只裝 uhealthfit.com 的 GTM 容器 GTM-KR36VL29（容器內含 GA4 G-BM2J1L0NM9 與 Meta Pixel 1617768182710522，不另外放 Pixel 基本碼，避免 PageView 重複），只在 us.uhealthfit.com 載入，並沿用 uhealthfit.com 的同意邏輯：`functions/en/_middleware.js`（Cloudflare Pages Function，只跑 /en/*）依訪客 IP 設定 uh-ip-country cookie；歐盟／英國與華盛頓州、內華達州、康乃狄克州（消費者健康資料法）先顯示同意列，選了才載入 GTM，其他地區直接載入；Global Privacy Control 一律關閉行銷。英文頁也有購物車（js/cart-data-en.js 由 build_en.py 的 cart_catalog() 產生，存在 localStorage 的 uhf_cart_en_v1，和中文購物車分開），結帳用 shop.uhealthfit.com 的 cart permalink 一次帶入多項；產品頁另有「Buy now」只買單一項。加入／移除／打開購物車照 uhealthfit.com 的格式推進 dataLayer（add_to_cart／remove_from_cart／view_cart，item_id 為規格 ID、item_name 用 uhealthfit.com 的品名），由 GTM 容器裡原本的 GA4 事件代碼與 Meta AddToCart 代碼送出（Meta 需行銷同意），和在 uhealthfit.com 加入購物車完全一樣。按結帳或 Buy now 送 begin_checkout_redirect、放回購物車送 cart_restore、測驗完成送 quiz_complete（gtag 帶 send_to G-BM2J1L0NM9）；英文頁不直接呼叫 fbq、不收 Email。部署後請到 /en/ 確認瀏覽器有 uh-ip-country cookie（沒有的話代表 Function 沒有部署，頁面會對所有人顯示同意列）。GA4 G-BM2J1L0NM9 的資料串流也請把 us.uhealthfit.com 列入「不想要的參照連結」或跨網域設定，避免結帳 session 記成 us.uhealthfit.com 參照。
'''
    write('README.md', readme)

if __name__=='__main__':
    import build_en  # 英文頁（/en/）；先登記中英對應，中文頁的語言切換與 hreflang 才找得到英文頁
    _B=sys.modules[__name__]; build_en.register(_B)
    build_home(); build_series(); build_series_index(); build_products(); build_products_index(); build_blog(); build_quiz(); build_about_us(); build_about(); build_faq(); build_404(); build_lead_pages(); build_overseas()
    build_misc(build_en.build(_B))
    open(os.path.join(DIST,'.nojekyll'),'w').close()  # 停用 GitHub Pages 的 Jekyll 處理
    if IMG_NODIMS: print(f'注意：{len(IMG_NODIMS)} 張圖片查不到尺寸，沒有補 width／height。執行 python3 build-src/imgdims.py 後重建。')
    print('built →',DIST)
