# 優健堂 UHealthFit × WiseQuest 介紹網站（靜態 HTML）
製作：NTD Digital · 2026-10-19

## 結構
- index.html 首頁 ｜ series/ 六大系列頁 ｜ products/ 11 個單品／組合頁 ｜ blog/ 選購指南首頁＋39 篇
- free/eye-care-7-day.html、free/2027-calendar.html 免費下載頁（廣告落地頁，noindex、不進 sitemap；Email 分別進 Klaviyo List T6wWLP／UfVMEF，觸發 Flow TEef5H（7 天護眼 8 封）／SEFaUZ（月曆寄送 1 封）；build.py 的 LEAD_FLOWS_LIVE 已是 True，Flow 若暫停請改回 False 重建）
- tw-hk/、intl/ 海外廣告區塊（台港澳、加澳紐英；noindex、不進 sitemap 與 llms.txt，只在區塊內互連）：總覽、眼周／肌膚兩個系列頁、四款外用產品頁（眼貼、眼霜、修護霜、精華液）、選購指南（build-src/posts-ov/）。文案依 build-src/BRIEF_OV.md：不寫「明目」與中醫、不放研究與評價；建置時會掃描禁用字詞與區塊外連結。購物車與結帳沿用網站的（/zh-hant-us/）。資料在 build.py 的 OVERSEAS／OV_SERIES／OV_COPY，美國產品資料改了要一併檢查
- quiz.html 30 秒測驗（結果→系列／產品／指南；Email 留資送 Klaviyo Email List）｜ about-us.html 關於我們（優健堂）｜ about.html 研發者黃醫師與品牌理念 ｜ faq.html
- css/style.css、js/main.js 共用（建置時由 build-src/src/ 的原始檔壓縮後輸出：build-src/minify.py 去掉註解與不影響語意的空白，要改請改原始檔；`python3 build-src/minify.py` 可單獨檢查壓縮結果）｜ sitemap.xml、robots.txt、llms.txt（給 AI 搜尋看的網站摘要，由 build.py 的 llms_txt() 產生）
- 圖片尺寸：build-src/imgdims.json 記錄每張圖的寬高，建置時替 <img> 補上 width／height（避免載入時版面跳動）。換圖或新增圖片後執行 `python3 build-src/imgdims.py` 再重建；建置結束若提示有圖片查不到尺寸，也是跑這一支
- **en/ 英文頁**（https://us.uhealthfit.com/en/）：首頁、6 個 collections、10 個產品頁、guides 首頁＋15 篇、quiz、approach（中醫觀念白話說明）、about、faq、en/404.html。不是中文翻譯，而是依美國主流讀者對中醫與草藥的認知角度另外撰寫；撰寫規範見 `build-src/BRIEF_EN.md`。資料與模板在 `build-src/build_en.py`，英文文章在 `build-src/posts-en/`。英文產品頁的「Buy」用 cart permalink 直接進 Shopify 結帳（shop.uhealthfit.com/cart/…，可選規格；variant ID 在 build_en.py 的 VARIANT_IDS），產品卡片等其他地方連 uhealthfit.com 英文商品頁（沒有護眼三寶組合，因為英文商店沒有）；中英對應頁互相輸出 hreflang，導覽列有 EN／中文 切換

## 部署
Cloudflare Pages：連結 GitHub repo 的 main 分支，push 後自動部署。正式網址 https://us.uhealthfit.com/（自訂網域，DNS 在 GoDaddy：CNAME us → uhealthfit-zh.pages.dev）；Cloudflare 預設網址 https://uhealthfit-zh.pages.dev/。更換網域時改 build-src/build.py 的 SITE_URL 重建。Cloudflare 會把 .html 網址 308 轉址成乾淨網址（/about、/products/calmoon、/blog/）；站內連結、標準網址、sitemap 與結構化資料都輸出乾淨網址（build.py 的 clean_links／page_url），不存在的網址由 404.html 回應 404。sitemap 的 lastmod 來自 build-src/lastmod.json（內容雜湊有變才更新日期，請一起 commit）。GitHub Pages 已不再使用（ntddigital.github.io 上的舊副本仍帶著追蹤碼，請下架）。

## 怎麼改網站
不要直接改根目錄的 HTML（34 頁會不同步）。改 `build-src/` 裡的資料與模板，然後在 repo 根目錄執行 `python3 build-src/build.py`，再 commit & push：
- 產品、系列、FAQ、測驗題目：`build-src/build.py` 上半部的 SERIES / PRODUCTS / QUIZ / FAQS
- 導購文章：`build-src/posts/<slug>.html`（第一行 JSON meta → `---END-META---` → HTML 片段）；新增文章請加入 build.py 的 POST_ORDER
- 樣式／互動：`build-src/src/style.css`、`build-src/src/main.js`
- 文案合規規範：`build-src/BRIEF.md`
- 選購指南文章封面：`build-src/covers/`（背景圖在 bg/；先 `sh build-src/covers/fetch.sh` 下載官網產品與草本實拍，再 `swift build-src/covers/covers.swift [slug]` 重畫，輸出到 build-src/src/img/post-<slug>.jpg）
- 本機預覽：`python3 build-src/serve.py`（模擬 Cloudflare 的乾淨網址與 404；.claude/launch.json 的 static-site 也是用它）。本機不會載入 GTM／GA4／Meta，追蹤碼只在 us.uhealthfit.com 啟用
- Logo 與圖片：導覽列用 uhealthfit.com 的優健堂 SVG（LOGO）、頁尾用 zh.uhealthfit.com 商店頁首的 UHealthFit 白色字標（`build-src/src/img/`）；六大系列情境照與產品實拍取自 zh.uhealthfit.com（Shopify CDN，見 build.py 的 SHOP_CDN／shop_img，`&width=` 可調尺寸），其餘產品圖取自 uhealthfit.com
上線前：
1. 自訂網域 us.uhealthfit.com 已上線，SITE_URL 已設為正式網域；
2. 追蹤碼已安裝（build.py 的 GTM_ID／GA4_ID／META_PIXEL_ID，與 zh.uhealthfit.com 相同），只在正式網域 us.uhealthfit.com 載入：GTM GTM-W58N8HRV、GA4 G-M63Z9F6FR7（gtag.js）、Meta Pixel 2216128798841618。js/main.js 會在加入購物車時送出 GA4 add_to_cart（items 用商店的 shopify_ZZ_產品ID_規格ID 格式，另帶 cart_source 標示按鈕位置）與 Meta AddToCart（只帶金額）、移除時送 remove_from_cart、打開購物車送 view_cart、按「放回購物車」送 cart_restore，按結帳或「直接結帳」時送出 begin_checkout_redirect（帶金額與件數；GA4 的自訂事件不收 items，所以 begin_checkout_redirect 與 cart_restore 沒有商品明細，結帳的商品明細看商店送的 begin_checkout）與 ShopRedirect（網站不送 begin_checkout，避免和商店重複計算）、測驗完成送 quiz_complete、留資送 generate_lead 與 Lead；
3. 購物車：中文頁的購買按鈕是「加入購物車」，內容存在訪客瀏覽器的 localStorage（uhf_cart_v1），結帳時用 Shopify cart permalink（zh.uhealthfit.com/zh-hant-us/cart/規格ID:數量,…）把多個商品一次帶進官方商店結帳，結帳後清空並保留 3 天的「放回購物車」；產品頁另有「直接結帳」只買單一項。商品資料（名稱、規格、價格、圖片、免運門檻分組）由 build.py 的 cart_catalog() 從 PRODUCTS／PROMO／VARIANT_IDS／SHOPIFY_PRODUCTS 產生到 js/cart-data.js，商店改價或改規格時改 build.py 再重建即可；免運門檻依商店運送政策（眼貼滿 $79、其他滿 $200，見 FREE_SHIP）；試用裝每戶限 1 份。活動限定規格（PROMO_ONLY）在活動結束後會自動從購物車移除。活動期間購物車另有升級提示與加購（build.py 的 CART_NUDGES，依 XN26 節日推廣漏斗藍圖第 3 節）：一次最多一個升級提示（把散裝規格直接換成組合規格，因為贈品綁在組合規格上）和一個加購，GA4 送 cart_nudge_shown／cart_nudge_accepted（參數 nudge_id、nudge_type；要在 GA4 報表看這兩個參數，需先在 GA4 管理 → 自訂定義建立事件範圍的自訂維度），換購時另送 remove_from_cart／add_to_cart（cart_source=cart_nudge），活動結束自動關閉。中文購物車另有「送禮備註（選填）」：結帳時以 cart permalink 的 note 參數帶到官方商店，顯示在訂單的備註欄；備註不寫進連結的 href（GA4 外連點擊會記下 href），按下結帳時才組進網址另開分頁；begin_checkout_redirect 帶 gift_note=1／0，不帶備註內容。購物車結帳、「直接結帳」和其他連到 zh.uhealthfit.com 的連結（例如文章內文的商品頁連結）：訪客若從廣告或帶 UTM 的連結進站，會原樣帶上原本的 UTM 與點擊編號（fbclid、gclid 等）；沒有來源時不加任何參數（兩個子網域共用 GA4 資源與 _ga cookie，自製 UTM 會把自然流量的來源改記成 uhealthfit-site／referral；請在 GA4 管理 → 資料串流 → 列出不想要的參照連結 加入 uhealthfit.com）。Meta 事件不帶產品、頁面或電子書類別；
4. Klaviyo：公開 company_id Xxa5rp、List TKC3Bu（Email List, single opt-in）；留資會帶 quiz_result 屬性，可用來建 Flow。
5. 英文頁追蹤：只裝 uhealthfit.com 的 GTM 容器 GTM-KR36VL29（容器內含 GA4 G-BM2J1L0NM9 與 Meta Pixel 1617768182710522，不另外放 Pixel 基本碼，避免 PageView 重複），只在 us.uhealthfit.com 載入，並沿用 uhealthfit.com 的同意邏輯：`functions/en/_middleware.js`（Cloudflare Pages Function，只跑 /en/*）依訪客 IP 設定 uh-ip-country cookie；歐盟／英國與華盛頓州、內華達州、康乃狄克州（消費者健康資料法）先顯示同意列，選了才載入 GTM，其他地區直接載入；Global Privacy Control 一律關閉行銷。英文頁也有購物車（js/cart-data-en.js 由 build_en.py 的 cart_catalog() 產生，存在 localStorage 的 uhf_cart_en_v1，和中文購物車分開），結帳用 shop.uhealthfit.com 的 cart permalink 一次帶入多項；產品頁另有「Buy now」只買單一項。加入／移除／打開購物車照 uhealthfit.com 的格式推進 dataLayer（add_to_cart／remove_from_cart／view_cart，item_id 為規格 ID、item_name 用 uhealthfit.com 的品名），由 GTM 容器裡原本的 GA4 事件代碼與 Meta AddToCart 代碼送出（Meta 需行銷同意），和在 uhealthfit.com 加入購物車完全一樣。按結帳或 Buy now 送 begin_checkout_redirect、放回購物車送 cart_restore、測驗完成送 quiz_complete（gtag 帶 send_to G-BM2J1L0NM9）；英文頁不直接呼叫 fbq、不收 Email。部署後請到 /en/ 確認瀏覽器有 uh-ip-country cookie（沒有的話代表 Function 沒有部署，頁面會對所有人顯示同意列）。GA4 G-BM2J1L0NM9 的資料串流也請把 us.uhealthfit.com 列入「不想要的參照連結」或跨網域設定，避免結帳 session 記成 us.uhealthfit.com 參照。
