/* 優健堂 UHealthFit × WiseQuest — 全站互動 */
(function(){
  // 活動已結束（head 的 PROMO_GUARD 在 <html> 加上 promo-over）：系列圖換回一般圖片、產品頁拿掉特價圖那一張
  if(document.documentElement.classList.contains('promo-over')){
    [].forEach.call(document.querySelectorAll('img[data-off-src]'),function(img){img.src=img.getAttribute('data-off-src');img.classList.remove('promo','banner');});
    [].forEach.call(document.querySelectorAll('.slides'),function(box){
      var track=box.querySelector('.slides-track'), dots=box.querySelectorAll('.slides-dots button');
      [].slice.call(track.children).forEach(function(sl,i){if(sl.querySelector('img.promo')){sl.remove();if(dots[i])dots[i].remove();}});
      if(track.children.length<2){[].forEach.call(box.querySelectorAll('.slides-prev,.slides-next,.slides-dots'),function(el){el.remove();});}
      var first=track.querySelector('img[loading=lazy]'); if(first){first.loading='eager';}
    });
    // 活動期間才有的規格（例如眼霜「2 瓶 · 第 2 瓶半價」）：拿掉；原本選的是它就改選第一個（下方規格選擇會依選取的規格設定購買按鈕）
    [].forEach.call(document.querySelectorAll('.variants.pick input[data-promo-only]'),function(inp){var l=inp.closest('label');if(l){l.remove();}});
    var vp=document.querySelector('.variants.pick'); if(vp&&!vp.querySelector('input:checked')){var f1=vp.querySelector('input');if(f1){f1.checked=true;}}
    // 活動期間改了預設規格的產品（例如眼貼預設 6 盒）：改選回原本的預設（下方規格選擇會依選取的規格設定購買按鈕與價格）
    var od=document.querySelector('.variants.pick input[data-off-default]'); if(od){od.checked=true;}
  }
  // 手機選單
  var mb=document.querySelector('.menu-btn'), mm=document.querySelector('.mobile-menu');
  // 開啟時 body 加 menu-open（收起底部按鈕列與小視窗）；點選單外、按 Esc、切回桌機寬度都會關閉
  if(mb&&mm){
    var setMenu=function(o){mm.classList.toggle('open',o);document.body.classList.toggle('menu-open',o);mb.setAttribute('aria-expanded',o?'true':'false');};
    mb.addEventListener('click',function(){setMenu(!mm.classList.contains('open'));});
    document.addEventListener('click',function(e){if(mm.classList.contains('open')&&!mm.contains(e.target)&&!mb.contains(e.target)){setMenu(false);}});
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&mm.classList.contains('open')){setMenu(false);mb.focus();}});
    window.addEventListener('resize',function(){if(window.innerWidth>960&&mm.classList.contains('open')){setMenu(false);}});
  }

  // 回到頂端：捲過兩個畫面高度才出現（長頁面在手機上很需要）
  var tt=document.querySelector('.to-top');
  if(tt){
    var chkTop=function(){var on=window.scrollY>window.innerHeight*2;if(on){tt.hidden=false;}tt.classList.toggle('show',on);};
    window.addEventListener('scroll',chkTop,{passive:true}); chkTop();
    tt.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'});});
  }

  // GA4 自訂事件。英文頁的 GA4（G-BM2J1L0NM9）由 uhealthfit.com 的 GTM 容器載入：頁面上的 gtag('event') 必須帶 send_to 才會送到它
  // （2026-11-04 線上實測：不帶 send_to 的事件停在 dataLayer，沒有送出）。中文頁用頁面上的 gtag config，不需要 send_to。
  function track(name,params){if(!window.gtag)return;params=params||{};if(window.__uhGaId){params.send_to=window.__uhGaId;}gtag('event',name,params);}

  // 外站購買連結：沿用廣告來源參數、記錄事件（GA4 / Meta Pixel 若存在）
  // 訪客若從廣告或帶 UTM 的連結進站，把來源參數與點擊編號存在本次瀏覽，
  // 前往商店時原樣帶過去，讓 Shopify、GA4、Meta、Google Ads 能把訂單歸回原本的廣告。
  // 沒有廣告來源時不加任何參數：us. 與 zh. 共用同一個 GA4 資源與 _ga cookie，
  // 自製 utm_source 反而會把 Google 自然搜尋、YouTube 等原始來源蓋掉。
  var page=document.body.getAttribute('data-page')||'site';
  var AD_KEYS=['utm_source','utm_medium','utm_campaign','utm_content','utm_term','utm_id','fbclid','gclid','gbraid','wbraid','msclkid','ttclid'];
  var adParams={}, hasFresh=false;
  try{ // 先採用目前網址上的參數：這一步不靠分頁暫存，暫存不能用時當頁的商店連結仍會帶著
    var q=new URLSearchParams(location.search), fresh={};
    AD_KEYS.forEach(function(k){var v=q.get(k); if(v){fresh[k]=v; hasFresh=true;}});
    if(hasFresh){ adParams=fresh; }
  }catch(e){}
  try{ // 分頁暫存另外處理：有新參數就存起來給後續頁面用，沒有就讀回；寫入或讀取失敗（封鎖網站資料等）都不影響上面已取得的參數
    if(hasFresh){ sessionStorage.setItem('uhf_ad_params',JSON.stringify(adParams)); }
    else { adParams=JSON.parse(sessionStorage.getItem('uhf_ad_params')||'{}')||{}; }
  }catch(e){}
  function shopHref(href){
    var u=new URL(href), keys=Object.keys(adParams);
    if(keys.length){
      AD_KEYS.forEach(function(k){u.searchParams.delete(k);});
      keys.forEach(function(k){u.searchParams.set(k,adParams[k]);});
    }
    return u.toString();
  }
  // 英文頁（/en/）：產品頁購買按鈕直接進 Shopify 結帳（shop.uhealthfit.com/cart/…），其他地方連 uhealthfit.com 英文商品頁；事件經 uhealthfit.com 的 GTM 送到它的 GA4。
  // 英文頁不從頁面直接送 Meta 自訂事件（Pixel 由 uhealthfit.com 的 GTM 容器管理，且需行銷同意）
  var EN=document.documentElement.lang==='en';
  document.querySelectorAll(EN?'a[href^="https://uhealthfit.com/products/"], a[href^="https://shop.uhealthfit.com/cart/"]':'a[href^="https://zh.uhealthfit.com"]').forEach(function(a){
    try{
      a.href=shopHref(a.href);
      a.setAttribute('rel','noopener'); a.setAttribute('target','_blank'); // 另開新分頁，保留本站
      a.addEventListener('click',function(){
        var label=a.getAttribute('data-product')||page, ev={product:label,page:page}, vr=a.getAttribute('data-variant');
        if(vr){ev.variant=vr;}
        track('begin_checkout_redirect',ev);
        // Meta 只收到「前往商店」這個動作，不帶產品或頁面名稱，避免被視為健康相關資料
        if(!EN&&window.fbq){fbq('trackCustom','ShopRedirect');}
      });
    }catch(e){}
  });

  // ───── 購物車（中文頁與英文頁）─────
  // 內容存在訪客瀏覽器的 localStorage（只有 variant id 與數量）；品名、規格、價格、圖片與 GA4 商品資料來自 build 產生的
  // js/cart-data.js（中文，zh.uhealthfit.com）或 js/cart-data-en.js（英文，shop.uhealthfit.com）。兩個商店不同，所以購物車分開存。
  // 按「前往結帳」組成多商品的 cart permalink（/cart/ID:數量,ID:數量）在新分頁開官方商店結帳頁；購物車先清空並備份，沒付款可以放回。
  var CAT=window.UHF_CART;
  if(CAT&&CAT.items){(function(){
    var KEY=EN?'uhf_cart_en_v1':'uhf_cart_v1', LAST=EN?'uhf_cart_en_last':'uhf_cart_last', MAXQ=20, KEEP=3*864e5;
    var T=EN?{cart:'Cart',items:function(n){return 'Cart, '+n+' item'+(n>1?'s':'');},title:'Your cart',count:function(n){return ' ('+n+')';},
        trialFree:'The trial ships free in the US',
        eyeOk:function(f){return 'Eye patches qualify for free US shipping (over $'+f+')';},eyeNeed:function(m,f){return '<b>'+m+'</b> more in eye patches for free US shipping (over $'+f+')';},
        othOk:function(f){return 'Everything else qualifies for free US shipping (over $'+f+')';},othNeed:function(m,f){return '<b>'+m+'</b> more for free US shipping on everything else (over $'+f+')';},
        qty:'Quantity',less:'Decrease quantity',more:'Increase quantity',limit:function(n){return 'Limit '+n+' per household';},rm:'Remove',rmOf:function(s){return 'Remove '+s;},
        empty:'Your cart is empty.',last:'Your last cart went to checkout at the official store. Didn’t finish paying?',restore:'Restore my cart',browse:'Shop by concern',home:'/en/collections/',pdp:'/en/products/',
        close:'Close cart',sub:'Subtotal (USD)',go:'Check out',keep:'Keep shopping',note:'You’ll check out securely at the official UHealthFit store (opens in a new tab). Prices, shipping and any discounts are confirmed at checkout.',
        cant:'Couldn’t add this item. Please try again from its product page.',trialMax:function(n){return 'The trial is limited to '+n+' per household';},max:function(n){return 'You can add up to '+n+' of this item';}}
      :{cart:'購物車',items:function(n){return '購物車，'+n+' 件商品';},title:'購物車',count:function(n){return '（'+n+' 件）';},
        trialFree:'體驗裝單獨訂購美國免運',
        eyeOk:function(f){return '眼貼已達美國免運（滿 $'+f+'）';},eyeNeed:function(m,f){return '眼貼再 <b>'+m+'</b> 享美國免運（滿 $'+f+'）';},
        othOk:function(f){return '其他商品已達美國免運（滿 $'+f+'）';},othNeed:function(m,f){return '其他商品再 <b>'+m+'</b> 享美國免運（滿 $'+f+'）';},
        qty:'數量',less:'減少一件',more:'增加一件',limit:function(n){return '每個家庭限購 '+n+' 份';},rm:'移除',rmOf:function(s){return '移除 '+s;},
        empty:'購物車是空的。',last:'剛才的購物車已送到官方商店結帳頁。還沒完成付款？',restore:'放回購物車',browse:'看六大系列',home:'/series/',pdp:'/products/',
        close:'關閉購物車',sub:'小計（USD）',go:'前往結帳',keep:'繼續選購',note:'結帳在 WiseQuest 官方商店完成（另開新分頁）。價格、運費與優惠以結帳頁顯示為準。',
        cant:'暫時無法加入購物車，請到產品頁選購',trialMax:function(n){return '體驗裝每個家庭限購 '+n+' 份';},max:function(n){return '這個規格最多 '+n+' 件';}};
    // 海外廣告區塊（tw-hk／intl，body 有 data-overseas）：免運只講體驗裝；品項只連到區塊內的產品頁（data-ov-items 以外的不加連結）；空購物車回到區塊總覽
    var OV=(!EN&&document.body.getAttribute('data-overseas'))||'', OVI=OV?(document.body.getAttribute('data-ov-items')||'').split(' '):[];
    if(OV){T.trialFree='體驗裝單獨訂購全球免運';T.browse='看全部產品';T.home='/'+OV+'/#products';T.pdp='/'+OV+'/';}
    var over=document.documentElement.classList.contains('promo-over');
    // 升級提示與加購：只有中文購物車、活動期間（規則與文案在 cart-data.js 的 nudge，由 build.py 的 CART_NUDGES 產生）
    var NG=(!EN&&!over&&CAT.nudge)?CAT.nudge:null, curN=[], shownN={};
    // 送禮備註：只有中文購物車。結帳時用 cart permalink 的 note 參數帶到官方商店，顯示在訂單的備註欄
    var GIFT=!EN, NOTE_KEY='uhf_cart_note', NOTE_MAX=200,
        G={sum:'🎁 送禮備註（選填）',ph:'想讓官方商店知道的事，例如：這是一份禮物',help:'備註會附在訂單上給官方商店參考；收件地址請在結帳頁填寫。'};
    var items=[], dr=null, ov=null, lastFocus=null, isOpen=false; // isOpen 不靠 cart-open class 判斷（那個 class 在 requestAnimationFrame 才加，分頁在背景時不會跑）
    function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
    function money(n){return '$'+n.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});}
    function ok(id){var e=CAT.items[id];return !!e&&!(over&&e.po);} // 活動結束後，活動期間才有的規格不再接受
    function cap(id){var e=CAT.items[id];return e&&e.max?e.max:MAXQ;}
    function clean(a){var seen={},out=[];(Array.isArray(a)?a:[]).forEach(function(x){var id=String(x&&x.id||''),q=parseInt(x&&x.q,10)||0;if(!ok(id)||q<1||seen[id]){return;}seen[id]=1;out.push({id:id,q:Math.min(q,cap(id))});});return out;}
    function load(){var a=[];try{a=JSON.parse(localStorage.getItem(KEY)||'[]');}catch(e){}items=clean(a);}
    function save(){try{if(items.length){localStorage.setItem(KEY,JSON.stringify(items));}else{localStorage.removeItem(KEY);}}catch(e){}}
    function find(id){for(var i=0;i<items.length;i++){if(items[i].id===id){return items[i];}}return null;}
    function count(){return items.reduce(function(s,x){return s+x.q;},0);}
    function sum(list){return (list||items).reduce(function(s,x){return s+CAT.items[x.id].p*x.q;},0);}
    function lastCart(){try{var l=JSON.parse(localStorage.getItem(LAST)||'null');if(l&&Date.now()-l.at<KEEP){var a=clean(l.items);if(a.length){return a;}}}catch(e){}return null;}
    // GA4 電商事件：item_id／item_name 與官方商店送的 add_to_cart 同格式，兩站的報表才合得起來
    // （中文：shopify_ZZ_商品ID_規格ID；英文：同 uhealthfit.com，規格 ID、商店品名、item_category 為系列代稱）
    function gaItem(id,q){var e=CAT.items[id],it={item_id:e.id,item_name:e.gn,item_brand:'WiseQuest',item_category:e.c,price:e.p,quantity:q};if(!e.one){it.item_variant=e.gv||e.v;}return it;}
    function gaData(list){list=list||items;return {currency:'USD',value:Math.round(sum(list)*100)/100,items:list.map(function(x){return gaItem(x.id,x.q);})};}
    // 英文頁的 add_to_cart／remove_from_cart／view_cart 照 uhealthfit.com 的做法推進 dataLayer，由它的 GTM 容器送 GA4（以及 Meta AddToCart，需行銷同意），
    // 和 uhealthfit.com 上加入購物車送出的事件完全一樣；中文頁用頁面上的 gtag。容器裡沒有的事件（cart_restore、begin_checkout_redirect）兩邊都用 track()。
    function ecom(name,d){
      if(EN&&/^(add_to_cart|remove_from_cart|view_cart)$/.test(name)){
        window.dataLayer=window.dataLayer||[]; dataLayer.push({ecommerce:null});
        var ev={event:name,ecommerce:{currency:d.currency,value:d.value,items:d.items}}; if(d.cart_source){ev.cart_source=d.cart_source;}
        dataLayer.push(ev); return;
      }
      track(name,d);
    }
    function gaEvent(name,id,q,src){var d=gaData([{id:id,q:q}]);if(src){d.cart_source=src;}ecom(name,d);}
    function checkoutUrl(){var u=CAT.shop+'/cart/'+items.map(function(x){return x.id+':'+x.q;}).join(',');try{return shopHref(u);}catch(e){return u;}}

    // ── 升級提示與加購 ──
    // 一次最多一個升級提示（把散裝規格換成組合規格：贈品綁在組合規格上，數量相加拿不到）和一個加購，放在品項下方、「前往結帳」上方。
    // GA4：顯示送 cart_nudge_shown（同一頁同一個提示只送一次）、按下送 cart_nudge_accepted，參數 nudge_id／nudge_type（upgrade／addon）。
    function amt(n){n=Math.round(Math.abs(n)*100)/100;return '$'+(n%1?n.toFixed(2):String(n));}
    function fill(s,v){return s.replace(/\{(\w+)\}/g,function(m,k){return v[k]!=null?v[k]:m;});}
    function upNudge(){
      for(var i=0;i<NG.up.length;i++){
        var f=NG.up[i], loose=0, cost=0, drop=[], j;
        items.forEach(function(x){var u=f.loose[x.id];if(u){loose+=u*x.q;cost+=CAT.items[x.id].p*x.q;drop.push(x.id);}});
        if(loose){
          var st=null; for(j=0;j<f.steps.length;j++){if(f.steps[j].n>=loose){st=f.steps[j];break;}}
          if(!st){continue;} // 散裝比最大的組合還多：不提示
          var diff=CAT.items[st.id].p-cost, m=st.msg[String(loose)]||(loose===st.n&&st.msg.same)||(diff<=0&&st.msg.cheaper)||st.msg.less;
          if(m){return {k:f.k+'_'+st.n,type:'upgrade',to:st.id,drop:drop,btn:st.btn,text:fill(m,{more:st.n-loose,diff:amt(diff),save:amt(diff)})};}
          continue;
        }
        for(j=1;j<f.steps.length;j++){ // 沒有散裝、有上一級組合：換掉其中一組（例如 6 盒組 → 9 盒組）
          var a=f.steps[j-1], b=f.steps[j];
          if(b.msg.from&&find(a.id)&&!find(b.id)){return {k:f.k+'_'+a.n+'to'+b.n,type:'upgrade',to:b.id,dec:a.id,drop:[],btn:b.btn,text:fill(b.msg.from,{diff:amt(CAT.items[b.id].p-CAT.items[a.id].p)})};}
        }
      }
      return null;
    }
    function addNudge(){
      for(var i=0;i<NG.add.length;i++){
        var a=NG.add[i], has=function(id){return !!find(id);};
        if(has(a.id)||!ok(a.id)){continue;}
        if(a.any&&!a.any.some(has)){continue;}
        if(a.unless&&a.unless.some(has)){continue;}
        if(a.none&&items.some(function(x){return CAT.items[x.id].g===a.none;})){continue;}
        return {k:a.k,type:'addon',to:a.id,btn:a.btn,text:a.msg};
      }
      return null;
    }
    function nudgeHtml(){
      curN=NG?[upNudge(),addNudge()].filter(Boolean):[];
      if(!curN.length){return '';}
      return '<div class="cart-nudges">'+curN.map(function(n){
        var up=n.type==='upgrade';
        return '<div class="cn'+(up?'':' cn-add')+'"><p><span class="cn-tag">'+esc(up?NG.tag:'加購')+'</span>'+esc(OV?n.text.replace(/，還達到美國 \$\d+ 免運/,''):n.text)+'</p>'
          +'<button type="button" class="btn btn-sm '+(up?'btn-primary':'btn-ghost')+'" data-nudge="'+esc(n.k)+'">'+esc(n.btn)+'</button></div>';
      }).join('')+'</div>';
    }
    function nudgeSeen(){curN.forEach(function(n){if(!shownN[n.k]){shownN[n.k]=1;track('cart_nudge_shown',{nudge_id:n.k,nudge_type:n.type});}});}
    function takeNudge(k){
      var n=null; curN.forEach(function(x){if(x.k===k){n=x;}}); if(!n){return;}
      if(n.type==='addon'){add(n.to,'cart_nudge');}
      else{
        // 散裝規格整個拿掉（或上一級組合減一組），組合規格放在原本的位置
        var out=[], at=-1, gone=[];
        items.forEach(function(x){
          if(n.drop.indexOf(x.id)>=0){if(at<0){at=out.length;}gone.push({id:x.id,q:x.q});return;}
          if(x.id===n.dec){if(at<0){at=out.length;}gone.push({id:x.id,q:1});if(x.q>1){out.push({id:x.id,q:x.q-1});}return;}
          out.push(x);
        });
        var t=null; out.forEach(function(x){if(x.id===n.to){t=x;}});
        if(t){t.q=Math.min(cap(n.to),t.q+1);}else{out.splice(at<0?out.length:at,0,{id:n.to,q:1});}
        items=out; save(); render();
        gone.forEach(function(g){gaEvent('remove_from_cart',g.id,g.q,'cart_nudge');});
        gaEvent('add_to_cart',n.to,1,'cart_nudge');
      }
      track('cart_nudge_accepted',{nudge_id:n.k,nudge_type:n.type});
      var l=dr&&dr.querySelector('.cl[data-id="'+n.to+'"] .cl-name'); if(l){l.focus({preventScroll:false});} // 焦點移到換進來的品項
    }

    // ── 送禮備註 ──
    function noteGet(){try{return localStorage.getItem(NOTE_KEY)||'';}catch(e){return '';}}
    function noteSet(v){try{if(v){localStorage.setItem(NOTE_KEY,v);}else{localStorage.removeItem(NOTE_KEY);}}catch(e){}}
    function noteNow(){var ta=dr&&dr.querySelector('.cart-gift textarea');return ta?ta.value.trim().slice(0,NOTE_MAX):'';}
    function noteFill(v){var ta=dr&&dr.querySelector('.cart-gift textarea');if(ta){ta.value=v||'';ta.closest('details').open=!!v;}}

    function badge(){var n=count();[].forEach.call(document.querySelectorAll('.cart-count'),function(b){b.textContent=n>99?'99+':n;b.hidden=!n;});
      [].forEach.call(document.querySelectorAll('[data-cart-open]'),function(b){b.setAttribute('aria-label',n?T.items(n):T.cart);});}
    function shipRow(r,txt){return '<div class="cs-row'+(r>=1?' ok':'')+'"><span>'+(r>=1?'✓ ':'')+txt+'</span><i><b style="width:'+Math.round(Math.min(1,r)*100)+'%"></b></i></div>';}
    // 免運提示：眼貼（含體驗裝）與其他商品的門檻不同（美國：眼貼 $79、其他 $200）；體驗裝單獨訂購免運
    function shipHtml(){
      var eye=0,oth=0,hasE=false,hasO=false,onlyTrial=true;
      items.forEach(function(x){var e=CAT.items[x.id],v=e.p*x.q;if(e.g==='eye'){eye+=v;hasE=true;}else{oth+=v;hasO=true;}if(e.s!=='eye-patches-trial'){onlyTrial=false;}});
      var rows=[];
      if(OV){return onlyTrial?'<div class="cart-ship">'+shipRow(1,T.trialFree)+'</div>':'';} // 海外：美國免運門檻不適用，正裝運費看結帳頁
      if(onlyTrial){rows.push(shipRow(1,T.trialFree));}
      else{
        if(hasE){rows.push(eye>=CAT.free.eye?shipRow(1,T.eyeOk(CAT.free.eye)):shipRow(eye/CAT.free.eye,T.eyeNeed(money(CAT.free.eye-eye),CAT.free.eye)));}
        if(hasO){rows.push(oth>=CAT.free.other?shipRow(1,T.othOk(CAT.free.other)):shipRow(oth/CAT.free.other,T.othNeed(money(CAT.free.other-oth),CAT.free.other)));}
      }
      return '<div class="cart-ship">'+rows.join('')+'</div>';
    }
    function lineHtml(x){
      var e=CAT.items[x.id], href=T.pdp+e.s, max=cap(x.id), link=!OV||OVI.indexOf(e.s)>=0;
      var pic=link?'<a class="cl-pic" href="'+href+'" tabindex="-1" aria-hidden="true">':'<span class="cl-pic" aria-hidden="true">',
          name=link?'<a class="cl-name" href="'+href+'">'+esc(e.n)+'</a>':'<span class="cl-name" tabindex="-1">'+esc(e.n)+'</span>';
      return '<li class="cl" data-id="'+esc(x.id)+'">'+pic+'<img src="'+esc(OV&&e.s==='eye-patches-trial'?'/img/ov-trial-patches.jpg':e.img)+'" alt="" loading="lazy">'+(link?'</a>':'</span>')
        +'<div class="cl-info">'+name+'<span class="cl-var">'+esc(e.v)+(e.t?' <em class="vt-promo">· '+esc(e.t)+'</em>':'')+'</span>'
        +'<div class="cl-row"><div class="qty" role="group" aria-label="'+T.qty+'"><button type="button" data-q="-1" aria-label="'+T.less+'"'+(x.q<=1?' disabled':'')+'>−</button><span aria-live="polite">'+x.q+'</span><button type="button" data-q="1" aria-label="'+T.more+'"'+(x.q>=max?' disabled':'')+'>+</button></div><b class="cl-price">'+money(e.p*x.q)+'</b></div>'
        +(e.max&&x.q>=e.max?'<small class="cl-note">'+T.limit(e.max)+'</small>':'')+'</div>'
        +'<button type="button" class="cl-rm" data-rm aria-label="'+esc(T.rmOf(e.n))+'">'+T.rm+'</button></li>';
    }
    function render(){
      badge(); if(!dr){return;}
      var body=dr.querySelector('.cart-body'), foot=dr.querySelector('.cart-foot'), n=count();
      dr.querySelector('.cart-n').textContent=n?T.count(n):'';
      if(!items.length){
        var last=lastCart();
        body.innerHTML='<div class="cart-empty"><p>'+T.empty+'</p>'+(last?'<p class="cart-last">'+T.last+'</p><button type="button" class="btn btn-ghost btn-sm" data-restore>'+T.restore+'</button>':'')+'<a class="btn btn-primary" href="'+T.home+'">'+T.browse+'</a>'+'</div>';
        foot.hidden=true; keepFocus(); return;
      }
      body.innerHTML=shipHtml()+'<ul class="cart-lines">'+items.map(lineHtml).join('')+'</ul>'+nudgeHtml();
      foot.hidden=false;
      foot.querySelector('.cart-sub b').textContent=money(sum());
      foot.querySelector('.cart-go').href=checkoutUrl();
      if(isOpen){nudgeSeen();}
      keepFocus();
    }
    // 重畫會換掉或藏起剛按的按鈕（例如結帳後藏起整個結帳區），焦點會掉到頁面上；購物車開著時把焦點移回關閉鈕
    function keepFocus(){
      var a=document.activeElement;
      if(!dr||!isOpen||(dr.contains(a)&&a.offsetParent!==null)){return;}
      var c=dr.querySelector('.cart-x'); if(c){c.focus({preventScroll:true});}
    }
    function build(){
      if(dr){return;}
      ov=document.createElement('div'); ov.className='cart-ov'; ov.hidden=true;
      dr=document.createElement('aside'); dr.className='cart'; dr.hidden=true;
      dr.setAttribute('role','dialog'); dr.setAttribute('aria-modal','true'); dr.setAttribute('aria-labelledby','cart-h');
      dr.innerHTML='<div class="cart-head"><h2 id="cart-h">'+T.title+'<span class="cart-n"></span></h2><button type="button" class="cart-x" aria-label="'+T.close+'">×</button></div>'
        +'<div class="cart-body"></div>'
        +'<div class="cart-foot"><div class="cart-sub"><span>'+T.sub+'</span><b></b></div>'
        +(GIFT?'<details class="cart-gift"><summary>'+G.sum+'</summary><label class="sr-only" for="cart-gift-note">'+G.sum+'</label>'
          +'<textarea id="cart-gift-note" rows="2" maxlength="'+NOTE_MAX+'" placeholder="'+G.ph+'"></textarea><small>'+G.help+'</small></details>':'')
        +'<a class="btn btn-primary btn-block cart-go" href="#" target="_blank" rel="noopener">'+T.go+'</a>'
        +'<button type="button" class="cart-more" data-cart-close>'+T.keep+'</button>'
        +'<p class="cart-note">'+T.note+'</p></div>';
      document.body.appendChild(ov); document.body.appendChild(dr);
      if(GIFT){noteFill(noteGet());dr.querySelector('.cart-gift textarea').addEventListener('input',function(){noteSet(this.value.slice(0,NOTE_MAX));});}
      ov.addEventListener('click',close);
      dr.addEventListener('click',function(ev){
        var t=ev.target;
        if(t.closest('.cart-x,[data-cart-close]')){close();return;}
        if(t.closest('[data-restore]')){var l=lastCart();if(l){items=l;try{var ln=JSON.parse(localStorage.getItem(LAST)||'null');if(GIFT&&ln&&ln.note&&!noteNow()){noteSet(ln.note);noteFill(ln.note);}localStorage.removeItem(LAST);}catch(e){}save();render();track('cart_restore',gaData());var g=dr.querySelector('.cart-go');if(g){g.focus();}}return;}
        var ng=t.closest('[data-nudge]'); if(ng){takeNudge(ng.getAttribute('data-nudge'));return;}
        var li=t.closest('.cl'); if(!li){return;}
        var id=li.getAttribute('data-id'), x=find(id); if(!x){return;}
        var qb=t.closest('[data-q]');
        if(qb){var d=parseInt(qb.getAttribute('data-q'),10), nq=Math.max(1,Math.min(cap(id),x.q+d));
          if(nq!==x.q){x.q=nq;save();render();gaEvent(d>0?'add_to_cart':'remove_from_cart',id,1,'cart');
            var f=dr.querySelector('.cl[data-id="'+id+'"] [data-q="'+d+'"]'); if(!f||f.disabled){f=dr.querySelector('.cl[data-id="'+id+'"] [data-q="'+(-d)+'"]');} if(f&&!f.disabled){f.focus();}}
          return;}
        if(t.closest('[data-rm]')){items=items.filter(function(y){return y.id!==id;});save();render();gaEvent('remove_from_cart',id,x.q,'cart');var c=dr.querySelector('.cart-x');if(c){c.focus();}}
      });
      // 前往結帳：送 GA4 begin_checkout_redirect（不送 begin_checkout，避免和商店結帳頁送的重複）；購物車清空並備份，沒付款可以放回
      // 有送禮備註時：備註不寫進連結的 href（GA4 的外連點擊會記下 href，備註可能含個人資料），按下時才組進網址另開分頁
      dr.querySelector('.cart-go').addEventListener('click',function(ev){
        if(!items.length){return;}
        var nt=GIFT?noteNow():'';
        if(nt){ev.preventDefault();try{var cu=new URL(checkoutUrl());cu.searchParams.set('note',nt);window.open(cu.toString(),'_blank','noopener');}catch(e){window.open(checkoutUrl(),'_blank','noopener');}}
        var d=gaData(); d.product='cart'; d.page=page; d.item_count=count(); if(GIFT){d.gift_note=nt?1:0;}
        track('begin_checkout_redirect',d);
        if(!EN&&window.fbq){fbq('trackCustom','ShopRedirect');}
        try{var bk={items:items,at:Date.now()};if(nt){bk.note=nt;}localStorage.setItem(LAST,JSON.stringify(bk));}catch(e){}
        setTimeout(function(){items=[];save();if(GIFT){noteSet('');noteFill('');}render();},300);
      });
      // Esc 關閉：掛在 document 上，焦點不在購物車裡（例如點了空白處）也能關
      document.addEventListener('keydown',function(ev){if(ev.key==='Escape'&&isOpen){close();}});
      // 焦點留在購物車裡（Tab 循環）
      dr.addEventListener('keydown',function(ev){
        if(ev.key!=='Tab'){return;}
        var f=[].filter.call(dr.querySelectorAll('a[href],button:not([disabled])'),function(el){return el.offsetParent!==null;});
        if(!f.length){return;}
        if(ev.shiftKey&&document.activeElement===f[0]){ev.preventDefault();f[f.length-1].focus();}
        else if(!ev.shiftKey&&document.activeElement===f[f.length-1]){ev.preventDefault();f[0].focus();}
      });
    }
    function open(byAdd){
      build(); render();
      if(isOpen){return;}
      isOpen=true; lastFocus=document.activeElement; ov.hidden=false; dr.hidden=false;
      requestAnimationFrame(function(){if(isOpen){document.body.classList.add('cart-open');}});
      var x=dr.querySelector('.cart-x'); if(x){x.focus({preventScroll:true});}
      nudgeSeen();
      if(items.length&&!byAdd){ecom('view_cart',gaData());} // 只有訪客自己打開購物車才算 view_cart；加入後自動打開的不算
    }
    function close(){
      if(!dr||!isOpen){return;}
      isOpen=false; document.body.classList.remove('cart-open');
      setTimeout(function(){if(!isOpen){ov.hidden=true;dr.hidden=true;}},260);
      if(lastFocus&&lastFocus.focus&&document.contains(lastFocus)){lastFocus.focus({preventScroll:true});}
    }
    function add(id,src,btn){
      if(!ok(id)){toast(T.cant);return;}
      var x=find(id), max=cap(id), e=CAT.items[id];
      if(x&&x.q>=max){open(true);toast(e.max?T.trialMax(e.max):T.max(max));return;}
      if(x){x.q+=1;}else{items.push({id:id,q:1});}
      save(); open(true);
      gaEvent('add_to_cart',id,1,src);
      // 中文頁：Meta 只收金額，不帶產品名稱，避免被視為健康相關資料。英文頁不直接呼叫 fbq：AddToCart 由 uhealthfit.com 的 GTM 依上面的 dataLayer 事件送出
      if(!EN&&window.fbq){fbq('track','AddToCart',{value:e.p,currency:'USD'});}
      if(btn){btn.classList.add('added');setTimeout(function(){btn.classList.remove('added');},1200);}
    }
    load(); badge();
    document.addEventListener('click',function(ev){
      var b=ev.target.closest&&ev.target.closest('[data-add]');
      if(b){ev.preventDefault();add(b.getAttribute('data-add'),b.getAttribute('data-src')||'',b);return;}
      if(ev.target.closest&&ev.target.closest('[data-cart-open]')){ev.preventDefault();open();}
    });
    // 其他分頁改了購物車：同步件數與內容
    window.addEventListener('storage',function(ev){if(ev.key===KEY||ev.key===LAST){load();render();}});
    // 從其他頁面按瀏覽器「上一頁」回來（bfcache）時重新讀取
    window.addEventListener('pageshow',function(ev){if(ev.persisted){load();render();}});
  })();}

  // Cookie／健康資料同意（英文頁與中文頁共用，同 uhealthfit.com：cookie uh-consent=v1:a{0|1}m{0|1}）
  // 需要同意的地區（歐盟、英國、華盛頓州、內華達州、康乃狄克州…）或判斷不出地區時才出現；選完才載入 GTM
  var cc=document.getElementById('uh-consent'), cs=window.__uhConsent;
  if(cc&&cs){
    var ccShow=function(){cc.hidden=false;document.body.classList.add('cc-on');};
    var ccHide=function(){cc.hidden=true;document.body.classList.remove('cc-on');};
    if(cs.status==='required'||cs.status==='unknown'){ccShow();}
    cc.querySelectorAll('[data-cc]').forEach(function(b){b.addEventListener('click',function(){
      var v=b.getAttribute('data-cc'), an=v!=='0', mk=v==='1'&&!cs.gpc; // Global Privacy Control：行銷一律關閉
      try{document.cookie='uh-consent=v1:a'+(an?1:0)+'m'+(mk?1:0)+'; path=/; max-age=31536000; SameSite=Lax'+(location.protocol==='https:'?'; Secure':'');}catch(e){}
      var g=function(on){return on?'granted':'denied';};
      var unblock=mk&&window.fbq&&window.fbq.__uhBlocked;
      if(unblock){try{delete window.fbq;}catch(e){window.fbq=undefined;}} // 先拿掉空的 fbq，GTM 裡的 Meta Pixel 才會真正載入
      if(window.gtag){gtag('set','ads_data_redaction',!mk);gtag('consent','update',{ad_storage:g(mk),ad_user_data:g(mk),ad_personalization:g(mk),analytics_storage:g(an)});}
      cs.status='chosen'; cs.analytics=an; cs.marketing=mk;
      if(unblock&&window.__uhGtmLoaded){ccHide();location.reload();return;} // GTM 已載過（之前選了僅分析），Pixel 基本碼不會再跑：重載頁面讓它載入
      if((an||mk)&&window.__uhLoadGtm){window.__uhLoadGtm();}
      ccHide();
    });});
    document.querySelectorAll('.cc-open').forEach(function(b){b.addEventListener('click',ccShow);});
  }

  // 產品頁規格選擇：選了哪個規格，「加入購物車」（購買框與底部固定列）就加入該規格，「直接結帳」換成該規格的結帳連結（cart permalink）
  var pick=document.querySelector('.variants.pick');
  if(pick){
    // 只換主按鈕與底部固定列；購買框裡的「$6 體驗裝」按鈕（data-src="pdp_trial"）固定加入體驗裝，不跟著規格變
    var addBtns=[].slice.call(document.querySelectorAll('.buybox [data-add][data-src="pdp"], .buybar [data-add]'));
    var linkBtns=[].slice.call(document.querySelectorAll('.buybox a.buy-now, .buybox a.btn-primary, .buybar a.btn-primary')); // 直接結帳；不能加入購物車的商品則是原本的購買連結
    var bigPrice=document.querySelector('.buybox .row .price'), bigOrig=bigPrice?bigPrice.innerHTML:'', bigBase=bigPrice?(bigPrice.firstChild.textContent||'').trim():'';
    var setVar=function(inp){
      var href; try{href=shopHref(inp.getAttribute('data-href'));}catch(e){href=inp.getAttribute('data-href');}
      var pr=inp.getAttribute('data-price'), vid=inp.getAttribute('data-vid');
      linkBtns.forEach(function(b){b.href=href; b.setAttribute('data-variant',inp.value);});
      addBtns.forEach(function(b){if(vid){b.setAttribute('data-add',vid);} b.setAttribute('data-variant',inp.value);});
      [].forEach.call(document.querySelectorAll('.buybox .bb-sel'),function(sel){sel.textContent='· '+pr;});
      var bp=document.querySelector('.buybar .t .price'); if(bp){bp.textContent=pr;}
      // 購買框的大字價格跟著所選規格；回到原價規格時還原（保留原價刪除線）
      if(bigPrice){ if(pr===bigBase){bigPrice.innerHTML=bigOrig;} else {bigPrice.textContent=pr; var sm=document.createElement('small'); sm.textContent=inp.value+' · USD'; bigPrice.appendChild(sm);} }
      var bn=document.querySelector('.buybar .bb-name'); if(bn){bn.textContent=bn.textContent.replace(/ · .*$/,'')+' · '+inp.value;}
    };
    pick.addEventListener('change',function(e){if(e.target&&e.target.name){setVar(e.target);track('select_variant',{product:page.replace(/^(en-)?product-/,''),variant:e.target.value});}});
    var cur=pick.querySelector('input:checked'); if(cur){setVar(cur);}
  }
  // 手機版頁首優惠列：點了捲到購買框，並選好活動規格（例如眼貼 3 盒組）
  var pp=document.querySelector('.pdp-promo');
  if(pp){pp.addEventListener('click',function(e){
    var box=document.getElementById('buy'); if(!box) return;
    e.preventDefault();
    var want=pp.getAttribute('data-pick');
    if(want&&pick){[].forEach.call(pick.querySelectorAll('input'),function(i){if(i.value===want&&!i.checked){i.checked=true;i.dispatchEvent(new Event('change',{bubbles:true}));}});}
    box.scrollIntoView({behavior:'smooth',block:'start'});
    track('promo_strip_click',{product:page.replace(/^product-/,'')});
  });}

  // 產品頁固定購買列：主購買按鈕沒有完整出現在畫面上時顯示（手機首屏只露出一半也算）
  var bar=document.querySelector('.buybar'), mainBtn=document.querySelector('.buybox .btn-primary');
  if(bar&&mainBtn){
    document.body.classList.add('has-buybar');
    var checkBar=function(){
      var r=mainBtn.getBoundingClientRect(), vh=window.innerHeight||document.documentElement.clientHeight;
      var seen=Math.max(0,Math.min(r.bottom,vh)-Math.max(r.top,0))/(r.height||1);
      // 桌機：購買框還在畫面下方時不顯示（固定列會蓋住正在選的規格），捲過主購買按鈕之後才出現；手機維持原本做法
      var wide=window.matchMedia&&window.matchMedia('(min-width:768px)').matches;
      bar.classList.toggle('show',wide?r.bottom<=0:seen<0.9);
    };
    window.addEventListener('scroll',checkBar,{passive:true});
    window.addEventListener('resize',checkBar);
    window.addEventListener('load',checkBar);
    checkBar();
  }

  // 部落格篩選
  var chips=document.querySelectorAll('.chip[data-f]');
  if(chips.length){
    chips.forEach(function(c){c.addEventListener('click',function(){
      chips.forEach(function(x){x.classList.remove('on');});c.classList.add('on');
      var f=c.getAttribute('data-f');
      document.querySelectorAll('.post-card[data-series]').forEach(function(p){p.style.display=(f==='all'||p.getAttribute('data-series')===f)?'':'none';});
    });});
  }

  // 測驗
  var quiz=document.getElementById('quiz');
  if(quiz){
    var steps=[].slice.call(quiz.querySelectorAll('.qstep')), i=0, score={eye:0,dental:0,sleep:0,digestive:0,skin:0,vitality:0}, answers=[];
    var prog=quiz.querySelector('.qprog i'), result=quiz.querySelector('.qresult'), back=quiz.querySelector('.qback');
    function show(n){steps.forEach(function(s,k){s.classList.toggle('on',k===n);});prog.style.width=((n)/steps.length*100)+'%';if(back)back.style.visibility=n>0?'visible':'hidden';}
    quiz.querySelectorAll('.qopts button').forEach(function(b){b.addEventListener('click',function(){
      var w=JSON.parse(b.getAttribute('data-w')||'{}');answers[i]=w;
      i++; if(i<steps.length){show(i);} else {finish();}
    });});
    if(back){back.addEventListener('click',function(){if(i>0){i--;answers.length=i;show(i);}});}
    // 結果頁的「重新測驗」：清掉作答，回到第 1 題
    var again=quiz.querySelector('.qagain');
    if(again){again.addEventListener('click',function(){
      i=0; answers=[]; result.classList.remove('on'); show(0);
      quiz.scrollIntoView({behavior:'smooth',block:'start'});
      var f=quiz.querySelector('.qstep.on .qopts button'); if(f){f.focus({preventScroll:true});}
      track('quiz_restart',{});
    });}
    function finish(){
      Object.keys(score).forEach(function(k){score[k]=0;});
      answers.forEach(function(w){Object.keys(w).forEach(function(k){score[k]+=w[k];});});
      var ranked=Object.keys(score).sort(function(a,b){return score[b]-score[a];});
      var top=ranked[0], second=ranked[1];
      steps.forEach(function(s){s.classList.remove('on');});prog.style.width='100%';
      result.querySelectorAll('[data-r]').forEach(function(el){el.style.display=el.getAttribute('data-r')===top?'':'none';});
      result.querySelectorAll('[data-r2]').forEach(function(el){el.style.display=el.getAttribute('data-r2')===second?'':'none';});
      var hid=result.querySelector('input[name="quiz_result"]'); if(hid){hid.value=top+'|'+second;}
      var eb=(top==='eye')?'eye-care':'body-balance';
      result.querySelectorAll('[data-eb]').forEach(function(el){el.style.display=el.getAttribute('data-eb')===eb?'':'none';});
      var lm=result.querySelector('input[name="lead_magnet"]'); if(lm){lm.value=eb;}
      result.classList.add('on'); if(back)back.style.visibility='hidden';
      result.scrollIntoView({behavior:'smooth',block:'start'});
      track('quiz_complete',{result:top});
    }
    show(0);
  }

  // Klaviyo 名單訂閱（client API，公開金鑰）：測驗電子書、免費下載頁、文章內區塊、小視窗共用
  var LM_KEY='uhf_lm_done';
  function lmDone(){try{return JSON.parse(localStorage.getItem(LM_KEY)||'{}')||{};}catch(e){return {};}}
  function markLm(k){try{var d=lmDone();d[k]=1;localStorage.setItem(LM_KEY,JSON.stringify(d));}catch(e){}}
  var kforms=[].slice.call(document.querySelectorAll('form[data-klaviyo-list]'));
  // 健康資料同意勾選：需要同意的地區（華盛頓州、內華達州、康乃狄克州、歐盟、英國…）或判斷不出地區時才出現，且必須勾選才能送出
  var chdNeed=!(window.__uhConsent&&window.__uhConsent.scope===false);
  if(chdNeed){kforms.forEach(function(f){var l=f.querySelector('.chd-ok');if(l){l.hidden=false;}});}
  kforms.forEach(function(form){
    form.addEventListener('submit',function(ev){
      ev.preventDefault();
      var input=form.querySelector('input[type=email]'), email=input.value.trim();
      if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)){ toast('請輸入正確的 Email'); input.focus(); return; }
      var chd=form.querySelector('.chd-ok'), chdBox=chd&&!chd.hidden?chd.querySelector('input'):null;
      if(chdBox&&!chdBox.checked){ toast('請先勾選同意，我們才能寄送對應的內容'); chdBox.focus(); return; }
      var company=form.getAttribute('data-klaviyo-company'), list=form.getAttribute('data-klaviyo-list');
      var lmPage=form.getAttribute('data-lm'), place=form.getAttribute('data-lm-place')||'';
      var props={source:'uhealthfit-site/'+page}, lmKey='', ebook=null, ebookKey='';
      if(chdBox){props.chd_consent_at=new Date().toISOString();} // 健康資料同意的時間（留作同意紀錄）
      if(lmPage){ // 免費下載品（7 天護眼、節氣月曆）：各自的 List 觸發各自的 Flow
        lmKey=lmPage; props.lead_magnet=lmKey; props.lead_magnet_place=place;
        // 電子書下載頁（護眼自救指南）：另外送「Requested Quiz Ebook」事件，沿用測驗電子書的 Flow 寄 PDF
        ebookKey=form.getAttribute('data-ebook')||'';
        if(ebookKey){ebook={title:form.getAttribute('data-ebook-title')||'',url:form.getAttribute('data-ebook-url')||''};}
      } else { // 測驗電子書
        var r=form.querySelector('input[name="quiz_result"]'); if(r&&r.value){props.quiz_result=r.value;}
        var lmIn=form.querySelector('input[name="lead_magnet"]'), ebooks={}; lmKey=lmIn?lmIn.value:'';
        try{ebooks=JSON.parse(form.getAttribute('data-ebooks')||'{}');}catch(e){}
        ebook=ebooks[lmKey]||null; if(ebook){props.lead_magnet=lmKey;ebookKey=lmKey;}else{lmKey='';}
      }
      var body={data:{type:'subscription',attributes:{custom_source:'uhealthfit-site '+page+(place?' '+place:''),profile:{data:{type:'profile',attributes:{email:email,properties:props}}}},relationships:{list:{data:{type:'list',id:list}}}}};
      var btn=form.querySelector('button'); btn.disabled=true;
      fetch('https://a.klaviyo.com/client/subscriptions/?company_id='+encodeURIComponent(company),{method:'POST',headers:{'Content-Type':'application/json','revision':'2024-10-15'},body:JSON.stringify(body)})
      .then(function(res){ if(res.status===202||res.ok){done();} else {throw new Error('status '+res.status);} })
      .catch(function(){ btn.disabled=false; toast('暫時無法送出，請稍後再試，或來信 service@uhealthfit.com'); });
      function done(){
        // 同一頁上同一個下載品的表單（頁首、頁尾、小視窗）一起換成「已收到」
        var same=lmPage?kforms.filter(function(f){return f.getAttribute('data-lm')===lmPage;}):[form];
        same.forEach(function(f){
          f.style.display='none'; var ok=f.parentNode.querySelector('.email-ok');
          if(ok){ok.style.display='block';var dl=ok.querySelector('.ebook-dl');if(dl){if(ebook){dl.href=ebook.url;}else if(!lmPage){dl.style.display='none';}}}
        });
        if(lmPage){ markLm(lmPage); document.body.classList.add('lm-submitted'); }
        var pp=form.closest&&form.closest('.lm-pop'); if(pp&&pp._close){setTimeout(pp._close,6000);} // 小視窗送出後顯示「已收到」6 秒再收起
        if(ebook){ // 觸發 Klaviyo「Requested Quiz Ebook」事件，由 Flow 寄出對應的電子書
          var ev={data:{type:'event',attributes:{properties:{ebook:ebookKey,ebook_title:ebook.title,ebook_url:ebook.url,quiz_result:props.quiz_result||''},metric:{data:{type:'metric',attributes:{name:'Requested Quiz Ebook'}}},profile:{data:{type:'profile',attributes:{email:email,properties:props}}}}}};
          fetch('https://a.klaviyo.com/client/events/?company_id='+encodeURIComponent(company),{method:'POST',headers:{'Content-Type':'application/json','revision':'2024-10-15'},body:JSON.stringify(ev)}).catch(function(){});
        }
        track('generate_lead',{method:lmPage?('lead_magnet_'+(place||'page')):'quiz_email',lead_magnet:lmKey||'none'});
        if(window.fbq){fbq('track','Lead');} // 不傳下載品類別給 Meta，類別只留在 GA4 與 Klaviyo
      }
    });
  });

  // 免費下載頁：手機上表單不在畫面內時，底部出現「免費下載」按鈕，點了捲回表單
  var lps=document.querySelector('.lp-sticky');
  if(lps){
    var lpForms=[].slice.call(document.querySelectorAll('.lp .lm-form'));
    var chkLp=function(){
      var vh=window.innerHeight||document.documentElement.clientHeight;
      var vis=lpForms.some(function(f){var r=f.getBoundingClientRect();return f.style.display!=='none'&&r.bottom>0&&r.top<vh;});
      lps.classList.toggle('show',!vis&&!document.body.classList.contains('lm-submitted')&&window.scrollY>240);
    };
    window.addEventListener('scroll',chkLp,{passive:true}); window.addEventListener('resize',chkLp); chkLp();
    lps.addEventListener('click',function(e){
      e.preventDefault(); var f=lpForms[0]; if(!f) return;
      f.scrollIntoView({behavior:'smooth',block:'center'});
      setTimeout(function(){var i=f.querySelector('input');if(i){i.focus({preventScroll:true});}},600);
    });
  }

  // 免費下載小視窗：每次瀏覽最多一次；捲到 55% 或停留 30 秒才出現；測驗頁、下載頁、已領過的人不出現。
  // 產品頁（已有購買意圖）與付費廣告進站的訪客（本次瀏覽帶 gclid 等點擊編號或付費 utm_medium）也不出現，避免擋住購買。
  var pops=[].slice.call(document.querySelectorAll('.lm-pop'));
  var paidVisit=!!(adParams.gclid||adParams.gbraid||adParams.wbraid||adParams.msclkid||adParams.fbclid||adParams.ttclid||/^(cpc|ppc|paid|paid_?social|paidsearch|display|cpm|cpv)/i.test(adParams.utm_medium||''));
  if(pops.length&&page!=='quiz'&&!/^product-/.test(page)&&!paidVisit&&!document.querySelector('main.lp')){
    var inl=document.querySelector('.lm-inline[data-lm-key]');
    var popKey=inl?inl.getAttribute('data-lm-key'):'solar-calendar-2027';
    var pop=pops.filter(function(p){return p.getAttribute('data-lm-key')===popKey;})[0];
    var seen=false; try{seen=!!sessionStorage.getItem('uhf_pop_seen');}catch(e){}
    if(pop&&!seen&&!lmDone()[popKey]){
      var opened=false, tm;
      var openPop=function(){
        if(opened||document.body.classList.contains('lm-submitted')) return;
        if(document.body.classList.contains('menu-open')){clearTimeout(tm);tm=setTimeout(openPop,8000);return;} // 選單開著就晚點再試
        opened=true; clearTimeout(tm);
        try{sessionStorage.setItem('uhf_pop_seen','1');}catch(e){}
        pop.hidden=false; document.body.classList.add('pop-open'); requestAnimationFrame(function(){pop.classList.add('show');});
        track('lead_magnet_popup_view',{lead_magnet:popKey});
      };
      var closePop=function(){pop.classList.remove('show');document.body.classList.remove('pop-open');setTimeout(function(){pop.hidden=true;},250);};
      pop._close=closePop;
      pop.querySelector('.lm-pop-x').addEventListener('click',closePop);
      document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!pop.hidden){closePop();}});
      tm=setTimeout(openPop,30000);
      var onPopScroll=function(){var h=document.documentElement;if((window.scrollY+window.innerHeight)/h.scrollHeight>0.55){openPop();window.removeEventListener('scroll',onPopScroll);}};
      window.addEventListener('scroll',onPopScroll,{passive:true});
    }
  }
  // 系列頁頁首輪播：箭頭、圓點、滑動、約 6 秒自動切換（滑鼠移入或觸控時暫停）
  document.querySelectorAll('.slides').forEach(function(box){
    var track=box.querySelector('.slides-track'), dots=[].slice.call(box.querySelectorAll('.slides-dots button')), n=track.children.length;
    if(n<2) return;
    var idx=0, t, timer, paused=false;
    var still=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    function preload(i){[].forEach.call(track.children[i].querySelectorAll('img[loading=lazy]'),function(img){img.loading='eager';});}
    function mark(){dots.forEach(function(d,i){if(i===idx){d.setAttribute('aria-current','true');}else{d.removeAttribute('aria-current');}});}
    function go(i){idx=(i+n)%n; preload(idx); preload((idx+1)%n); mark(); track.scrollTo({left:idx*track.clientWidth});}
    function play(){clearInterval(timer); if(!still){timer=setInterval(function(){if(!paused&&!document.hidden){go(idx+1);}},6000);}}
    box.querySelector('.slides-prev').addEventListener('click',function(){go(idx-1);play();});
    box.querySelector('.slides-next').addEventListener('click',function(){go(idx+1);play();});
    dots.forEach(function(d,i){d.addEventListener('click',function(){go(i);play();});});
    box.addEventListener('mouseenter',function(){paused=true;});
    box.addEventListener('mouseleave',function(){paused=false;});
    box.addEventListener('focusin',function(){paused=true;});
    box.addEventListener('focusout',function(){paused=false;});
    track.addEventListener('touchstart',function(){paused=true;},{passive:true});
    track.addEventListener('touchend',function(){setTimeout(function(){paused=false;},4000);},{passive:true});
    track.addEventListener('scroll',function(){clearTimeout(t);t=setTimeout(function(){idx=Math.round(track.scrollLeft/track.clientWidth);mark();},150);});
    window.addEventListener('resize',function(){track.scrollTo({left:idx*track.clientWidth,behavior:'auto'});});
    window.addEventListener('load',function(){preload(1);});
    play();
  });

  function toast(msg){var t=document.querySelector('.toast');if(!t){t=document.createElement('div');t.className='toast';document.body.appendChild(t);}t.textContent=msg;t.classList.add('show');setTimeout(function(){t.classList.remove('show');},3200);}
})();
