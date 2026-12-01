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

  // 英文頁的 Cookie／健康資料同意（同 uhealthfit.com：cookie uh-consent=v1:a{0|1}m{0|1}）
  // 需要同意的地區（歐盟、英國、華盛頓州、內華達州、康乃狄克州）或判斷不出地區時才出現；選完才載入 GTM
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

  // 產品頁規格選擇：選了哪個規格，購買按鈕（購買框與底部固定列）就換成該規格的結帳連結（cart permalink）
  var pick=document.querySelector('.variants.pick');
  if(pick){
    var buyBtns=[].slice.call(document.querySelectorAll('.buybox .btn-primary, .buybar .btn-primary'));
    var bigPrice=document.querySelector('.buybox .row .price'), bigOrig=bigPrice?bigPrice.innerHTML:'', bigBase=bigPrice?(bigPrice.firstChild.textContent||'').trim():'';
    var setVar=function(inp){
      var href; try{href=shopHref(inp.getAttribute('data-href'));}catch(e){href=inp.getAttribute('data-href');}
      var pr=inp.getAttribute('data-price');
      buyBtns.forEach(function(b){b.href=href; b.setAttribute('data-variant',inp.value); var sel=b.querySelector('.bb-sel'); if(sel){sel.textContent='· '+pr;}});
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
      bar.classList.toggle('show',seen<0.9);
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
  kforms.forEach(function(form){
    form.addEventListener('submit',function(ev){
      ev.preventDefault();
      var input=form.querySelector('input[type=email]'), email=input.value.trim();
      if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)){ toast('請輸入正確的 Email'); input.focus(); return; }
      var company=form.getAttribute('data-klaviyo-company'), list=form.getAttribute('data-klaviyo-list');
      var lmPage=form.getAttribute('data-lm'), place=form.getAttribute('data-lm-place')||'';
      var props={source:'uhealthfit-site/'+page}, lmKey='', ebook=null, ebookKey='';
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
