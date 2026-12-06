// Cloudflare Pages Function — the Chinese pages (home, products, series, blog, quiz, free/, /tw-hk/).
// Same job as functions/en/_middleware.js and functions/intl/_middleware.js (those two paths keep their own):
// sets the geo cookie uh-ip-country ("US-WA", "GB", "CA-QC", ...) on HTML responses, so the page can decide
// whether tracking needs consent first. In the EU/EEA, the UK, Switzerland, Quebec and in Washington, Nevada and
// Connecticut (consumer-health-data laws) the page shows a consent banner and loads GA4 / GTM / Meta Pixel only
// after the visitor chooses; elsewhere they load right away (see CONSENT_SCOPE in build-src/build.py).
// If this function doesn't run, the pages fail safe: the banner is shown and nothing loads until the visitor chooses.
// _routes.json keeps static files (css, js, images, PDFs) from invoking this function.
export async function onRequest(context) {
  const path = new URL(context.request.url).pathname;
  if (path.startsWith('/en/') || path === '/en' || path.startsWith('/intl/') || path === '/intl') return context.next();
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
