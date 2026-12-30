/* Sayfadaki değişiklikleri GitHub kaydına çevirir. GitHub anahtarı (GITHUB_ANAHTARI) ve erişim kodu (ERISIM_KODU) yalnız Cloudflare'de gizli değişken olarak durur. */
const SITE = "https://meri999.github.io", DEPO = "meri999/yapay-zeka-gundemi", EN_COK = 60, BOYUT = 60000;
const ISLEM = new Set(["ekle", "cikar", "tasi", "bolum", "not", "yaz", "baglanti", "baglanti_sil", "tamamla", "haber_sil", "haber_geri"]);
/* Kodu olmayan ziyaretçi yalnız haber bağlantısı ekler (kullanıcının 30 Aralık 2026 kararı); alanlar tek tek denetlenip yeniden yazılır */
const MISAFIR_EN_COK = 20;
function misafirIslemi(i) {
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
export default {
  async fetch(istek, env) {
    const site = env.SITE || SITE;
    const yanit = (durum, ileti = "") => new Response(JSON.stringify({ ileti }), { status: durum, headers: { "Content-Type": "application/json; charset=utf-8",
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
