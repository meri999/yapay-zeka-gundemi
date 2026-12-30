/* Sayfadaki değişiklikleri GitHub kaydına çevirir. GitHub anahtarı (GITHUB_ANAHTARI) ve erişim kodu (ERISIM_KODU) yalnız Cloudflare'de gizli değişken olarak durur. */
const SITE = "https://meri999.github.io", DEPO = "meri999/yapay-zeka-gundemi", EN_COK = 60, BOYUT = 60000;
const ISLEM = new Set(["ekle", "cikar", "tasi", "bolum", "not", "yaz", "baglanti", "baglanti_sil", "tamamla", "haber_sil", "haber_geri"]);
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
    if (!await ayni(istek.headers.get("X-Kod") || "", env.ERISIM_KODU)) return yanit(401, "Bu link artık geçerli değil.");
    const metin = await istek.text();
    let v;
    try { v = JSON.parse(metin); } catch { return yanit(400, "Değişiklik okunamadı."); }
    if (metin.length > BOYUT || !/^[a-z0-9]{6,20}$/.test(v?.paket) || !Array.isArray(v.islemler) || !v.islemler.length || v.islemler.length > EN_COK
      || !v.islemler.every(i => i && ISLEM.has(i.i))) return yanit(400, "Değişiklik okunamadı.");
    const r = await fetch(`${env.GITHUB_API || "https://api.github.com"}/repos/${DEPO}/issues`, { method: "POST",
      headers: { Authorization: `Bearer ${env.GITHUB_ANAHTARI}`, Accept: "application/vnd.github+json", "User-Agent": "yapay-zeka-gundemi" },
      body: JSON.stringify({ title: `Rapor güncellemesi: ${v.islemler.length} değişiklik`,
        body: "Bu kayıt sayfadan üretildi.\n\n```json\n" + JSON.stringify({ paket: v.paket, islemler: v.islemler }) + "\n```" }) });
    if (r.ok) return yanit(201);
    console.error("GitHub", r.status);
    return yanit(502, r.status === 401 ? "Sunucunun GitHub anahtarının süresi dolmuş." : "Kaydedilemedi, yeniden denenecek.");
  },
};
