/* Sayfadaki değişiklikleri GitHub kaydına çevirir. GitHub anahtarı (GITHUB_ANAHTARI) ve erişim kodu (ERISIM_KODU) yalnız Cloudflare'de gizli değişken olarak durur. */
const SITE = "https://meri999.github.io", DEPO = "meri999/yapay-zeka-gundemi", EN_COK = 60, BOYUT = 60000;
const ISLEM = new Set(["ekle", "cikar", "tasi", "bolum", "not", "yaz", "baglanti", "baglanti_sil", "tamamla", "haber_sil", "haber_geri"]);
/* Kodu olmayan ziyaretçi yalnız haber bağlantısı ekler ve eklenen bağlantıyı siler (kullanıcının 30 Aralık 2026 kararı); alanlar tek tek denetlenip yeniden yazılır */
const MISAFIR_EN_COK = 20;
function misafirIslemi(i) {
  if (i?.i === "baglanti_sil") return /^\d{4}-\d\d$/.test(i.d) && /^[0-9a-f]{10}$/.test(i.h) ? { i: "baglanti_sil", d: i.d, h: i.h } : null;
  if (i?.i !== "baglanti" || typeof i.u !== "string" || i.u.length > 2000 || !/^https?:\/\/[^\s<>"'`]+$/i.test(i.u) || !/^\d{4}-\d\d$/.test(i.d)) return null;
  return { i: "baglanti", d: i.d, u: i.u, b: /^[a-z_]{0,20}$/.test(i.b) ? i.b : "", e: String(i.e || "").replace(/[`<>\p{C}]/gu, "").slice(0, 60) };
}
const ozet = async s => new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)));
async function ayni(a, b) {
  const [x, y] = await Promise.all([ozet(a), ozet(b)]);
  let fark = 0;
  for (let i = 0; i < x.length; i++) fark |= x[i] ^ y[i];
  return !fark;
}
/* Haber sayfasının başlığı ve tarihi, bağlantı eklenir eklenmez ekranda görünsün diye; kalıcı kaydı GitHub'daki iş yapar */
const VARLIK = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " ", rsquo: "’", lsquo: "‘", rdquo: "”", ldquo: "“", ndash: "–", mdash: "—", hellip: "…",
  uuml: "ü", Uuml: "Ü", ouml: "ö", Ouml: "Ö", ccedil: "ç", Ccedil: "Ç" };
const duz = s => s.replace(/&(?:#x([0-9a-f]{1,6})|#(\d{1,7})|(\w+));/gi, (m, h, o, a) => {
  if (a) return VARLIK[a] ?? m;
  const k = h ? parseInt(h, 16) : +o;
  return k > 0 && k <= 0x10FFFF ? String.fromCodePoint(k) : "";
}).replace(/\s+/g, " ").trim().slice(0, 300);
async function haberiOku(u) {
  const r = await fetch(u, { headers: { "User-Agent": "Mozilla/5.0 (compatible; yapay-zeka-gundemi/0.1)", "Accept-Language": "tr,en;q=0.8" }, signal: AbortSignal.timeout(8000) });
  if (!r.ok || !/html/i.test(r.headers.get("Content-Type") || "html")) { await r.body?.cancel(); return {}; }
  const parcalar = [], okur = r.body.getReader();
  let n = 0;
  while (n < 1500000) { const { done, value } = await okur.read(); if (done) break; parcalar.push(value); n += value.length; }
  okur.cancel().catch(() => {});
  const ham = new Uint8Array(await new Blob(parcalar).arrayBuffer());
  const bas = new TextDecoder("latin1").decode(ham.slice(0, 4096)), kod = /charset=["']?([\w-]+)/i.exec((r.headers.get("Content-Type") || "") + " " + bas)?.[1] || "utf-8";
  let s;
  try { s = new TextDecoder(kod).decode(ham); } catch { s = new TextDecoder().decode(ham); }
  const meta = {};
  for (const [e] of s.matchAll(/<meta\b[^>]{0,2000}>/gi)) {
    const ad = /\b(?:property|name|itemprop)\s*=\s*["']?([\w:.-]+)/i.exec(e)?.[1]?.toLowerCase(), deger = /\bcontent\s*=\s*(?:"([^"]*)"|'([^']*)')/i.exec(e);
    if (ad && deger) meta[ad] ??= deger[1] ?? deger[2];
  }
  const tarih = meta["article:published_time"] || /"datePublished"\s*:\s*"([^"]{10,40})"/.exec(s)?.[1] || meta.datepublished || "";
  const gun = isNaN(Date.parse(tarih)) ? "" : /T/.test(tarih) ? new Date(tarih).toLocaleDateString("sv-SE", { timeZone: "Europe/Istanbul" }) : tarih.slice(0, 10);
  return { baslik: duz(meta["og:title"] || /<title[^>]*>([^<]*)/i.exec(s)?.[1] || ""), tarih: /^\d{4}-\d\d-\d\d$/.test(gun) ? gun : "" };
}
export default {
  async fetch(istek, env) {
    const site = env.SITE || SITE;
    const yanit = (durum, ileti = "", ek = {}) => new Response(JSON.stringify({ ileti, ...ek }), { status: durum, headers: { "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": site, "Access-Control-Allow-Headers": "Content-Type, X-Kod", "Access-Control-Allow-Methods": "POST", "Access-Control-Max-Age": "86400", Vary: "Origin" } });
    if (istek.method === "OPTIONS") return yanit(200);
    if (istek.method !== "POST" || istek.headers.get("Origin") !== site) return yanit(404);
    if (!env.ERISIM_KODU || !env.GITHUB_ANAHTARI) return yanit(503, "Sunucunun kurulumu bitmemiş.");
    const yetkili = await ayni(istek.headers.get("X-Kod") || "", env.ERISIM_KODU);
    if (!yetkili) {
      const ip = istek.headers.get("CF-Connecting-IP") || "yok";
      const [kisi, herkes] = await Promise.all([env.KISI_SINIRI.limit({ key: ip }), env.GENEL_SINIR.limit({ key: "herkes" })]);
      if (!kisi.success || !herkes.success) return yanit(429, "Çok sık eklendi, birazdan yeniden denenecek.");
    }
    const metin = await istek.text();
    let v;
    try { v = JSON.parse(metin); } catch { return yanit(400, "Değişiklik okunamadı."); }
    if (typeof v?.oku === "string") {
      if (v.oku.length > 2000 || !/^https?:\/\/[^\s<>"'`]+$/i.test(v.oku)) return yanit(400, "Bağlantı okunamadı.");
      return yanit(200, "", await haberiOku(v.oku).catch(() => ({})));
    }
    if (metin.length > BOYUT || !/^[a-z0-9]{6,20}$/.test(v?.paket) || !Array.isArray(v.islemler) || !v.islemler.length || v.islemler.length > EN_COK
      || !v.islemler.every(i => i && ISLEM.has(i.i))) return yanit(400, "Değişiklik okunamadı.");
    if (!yetkili) {
      v.islemler = v.islemler.slice(0, MISAFIR_EN_COK + 1).map(misafirIslemi);
      if (v.islemler.includes(null) || v.islemler.length > MISAFIR_EN_COK) return yanit(401, "Bu değişiklik için yetkili link gerekir.");
    }
    const r = await fetch(`${env.GITHUB_API || "https://api.github.com"}/repos/${DEPO}/issues`, { method: "POST",
      headers: { Authorization: `Bearer ${env.GITHUB_ANAHTARI}`, Accept: "application/vnd.github+json", "User-Agent": "yapay-zeka-gundemi" },
      body: JSON.stringify({ title: `Rapor güncellemesi: ${v.islemler.length} değişiklik`,
        body: "Bu kayıt sayfadan üretildi.\n\n```json\n" + JSON.stringify({ paket: v.paket, islemler: v.islemler }) + "\n```" }) });
    if (r.ok) return yanit(201);
    console.error("GitHub", r.status);
    return yanit(502, r.status === 401 ? "Sunucunun GitHub anahtarının süresi dolmuş." : "Kaydedilemedi, yeniden denenecek.");
  },
};
