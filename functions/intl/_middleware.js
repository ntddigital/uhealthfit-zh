// Cloudflare Pages Function — runs only for /intl/* (the overseas pages for Canada, Australia, New Zealand and the UK).
// Same job as functions/en/_middleware.js: sets the geo cookie uh-ip-country ("GB", "CA-QC", "AU", ...), so the page can
// decide whether tracking needs consent first. In the UK, the EU/EEA, Switzerland and Quebec the page shows a cookie
// banner and loads GA4 / GTM / Meta Pixel only after the visitor chooses; elsewhere they load right away.
// If this function doesn't run, the pages fail safe: the banner is shown and nothing loads until the visitor chooses.
export async function onRequest(context) {
  const res = await context.next();
  try {
    const cf = context.request.cf || {};
    const type = res.headers.get('content-type') || '';
    if (!cf.country || !type.includes('text/html')) return res;
    const value = cf.regionCode ? `${cf.country}-${cf.regionCode}` : cf.country;
    const out = new Response(res.body, res);
    out.headers.append('Set-Cookie', `uh-ip-country=${encodeURIComponent(value)}; Path=/; Max-Age=86400; SameSite=Lax; Secure`);
    return out;
  } catch (e) {
    return res;
  }
}
