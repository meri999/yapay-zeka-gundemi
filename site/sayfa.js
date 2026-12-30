"use strict";
const $ = s => document.querySelector(s);
const AY = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
const ILK = 10, PARCA = 800;
let A, V, donem, gorunum = "sec", ara = "", adres = 7000;
const kac = {};

/* ---------- yardımcılar: metin her zaman textContent ile yazılır, HTML olarak yorumlanmaz */
function e(etiket, oz, ...ic) {
  const x = document.createElement(etiket);
  for (const [k, v] of Object.entries(oz || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) x.addEventListener(k.slice(2), v);
    else if (k === "sinif") x.className = v;
    else if (k in x && k !== "list") x[k] = v;
    else x.setAttribute(k, v);
  }
  x.append(...ic.flat(9).filter(i => i !== null && i !== undefined && i !== "" && i !== false));
  return x;
}
const d = (sinif, ...ic) => e("div", { sinif }, ...ic);
const tarih = s => { const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(s || ""); return m ? `${+m[3]} ${AY[m[2] - 1]} ${m[1]}` : ""; };
const kucuk = s => s.toLocaleLowerCase("tr").replaceAll("ı", "i").replaceAll("â", "a").replaceAll("î", "i").replaceAll("û", "u");
const bos = s => e("span", { sinif: "bos" }, `[${s}]`);
const bag = (m, ad) => { const u = m.asil_kaynak || m.link; return /^https?:\/\//.test(u) ? e("a", { href: u, target: "_blank", rel: "noopener", title: m.asil_baslik || null }, ad) : ad; };
const bolumAdi = b => { const x = A.bolumler[b]; return x.alt ? `${x.no} Kısa kısa: ${x.alt}` : `${x.no} ${x.ad}`; };
/* Sayfası henüz okunmamış bağlantının başlığı, kaynağı ve tarihi adresinden çıkarılır */
function adresten(u) {
  let p;
  try { p = new URL(/^https?:/i.test(u) ? u : "https://" + u); } catch { return { baslik: "", kaynak: "", tarih: "", link: u }; }
  const alan = p.hostname.replace(/^www\./, ""), ad = Object.keys(A.yayinlar || {}).find(k => alan === k || alan.endsWith("." + k));
  let yol = p.pathname;
  try { yol = decodeURIComponent(yol); } catch { /* bozuk kodlama */ }
  const sozcukler = yol.split("/").map(s => s.replace(/\.\w{2,5}$/, "").replace(/-20\d{2}-\d\d-\d\d$/, "").split(/[-_]+/).filter(x => x && !/^(\d{5,}|(?=.*\d)[0-9a-f]{8,})$/i.test(x)));
  const s = sozcukler.sort((a, b) => b.length - a.length)[0].join(" ");
  const t = /\/(20\d{2})[/-](\d{1,2})[/-](\d{1,2})(?=[/-]|$)/.exec(p.pathname);
  return { baslik: /\p{L}+ .*\p{L}+ .*\p{L}/u.test(s) ? s[0].toLocaleUpperCase("tr") + s.slice(1) : "", kaynak: ad ? A.yayinlar[ad] : alan,
    tarih: t && t[2] >= 1 && t[2] <= 12 ? `${t[1]}-${t[2].padStart(2, "0")}-${t[3].padStart(2, "0")}` : "", link: p.href };
}
/* Yapıştırılan metindeki adresler; tarayıcıdan "bundle.app/tr/…" gibi https:// olmadan kopyalanan da alınır */
const adresler = m => [...new Set(m.split(/[\s<>"']+/).map(x => (/https?:\/\/.+/i.exec(x) || /^(?:www\.|(?:[a-z0-9-]+\.)+[a-z]{2,}\/).+/i.exec(x) || [])[0]).filter(Boolean)
  .map(x => /^https?:/i.test(x) ? x : "https://" + x))];
const baslikYaz = m => m.baslik || adresten(m.link).baslik || bos("Başlık bekleniyor");
const oku = (k, y) => { try { return JSON.parse(localStorage.getItem(k)) ?? y; } catch { return y; } };
const yaz = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* gizli pencere */ } };
const yeniKimlik = () => Array.from(crypto.getRandomValues(new Uint8Array(6)), b => b.toString(16).padStart(2, "0")).join("");

/* ---------- değişiklikler: önce bu tarayıcıda birikir, tek kayıtla GitHub'a gider */
const ayi = i => ({ ...i, d: String(i.d).replace(/^(\d{4}-\d\d)-[12]$/, "$1") });  // 15 günlük dönemden kalan değişiklikler
let bekleyen = oku("yz_bekleyen", []).map(ayi), giden = oku("yz_giden", []).map(p => ({ ...p, islemler: p.islemler.map(ayi) })), ileti = "";
let anahtar = oku("yz_anahtar", "");  // GitHub anahtarı yalnız bu tarayıcıda durur; varsa kayıt sekme açılmadan oluşur
function degis(i) {
  const son = bekleyen.at(-1);
  if (i.i === "not" && son && son.i === "not" && son.h === i.h && son.d === i.d) bekleyen.pop();
  if (i.i === "cikar") {  // henüz gönderilmemiş ekleme, çıkarılınca iz bırakmaz
    const once = bekleyen.length;
    const ekli = bekleyen.some(x => x.i === "ekle" && x.h === i.h && x.d === i.d);
    if (ekli) bekleyen = bekleyen.filter(x => !(x.h === i.h && x.d === i.d));
    if (once === bekleyen.length) bekleyen.push(i);
  } else if (i.i === "haber_geri" && bekleyen.some(x => x.i === "haber_sil" && x.h === i.h && x.d === i.d)) {  // gönderilmemiş silme geri alınınca iz bırakmaz
    bekleyen = bekleyen.filter(x => !(x.i === "haber_sil" && x.h === i.h && x.d === i.d));
  } else bekleyen.push(i);
  yaz("yz_bekleyen", bekleyen);
  ciz();
}
/* Uzun metin tek adrese sığmaz; parçalar sunucuda uç uca eklenir */
function parcala(i) {
  const m = Array.from(i.n || ""), L = [];
  if (i.i !== "yaz" || m.length <= PARCA) return [i];
  for (let s = 0; s < m.length; s += PARCA) L.push({ ...i, n: m.slice(s, s + PARCA).join(""), ...(s || i.ek ? { ek: true } : {}) });
  return L;
}
const kayit = (paket, islemler) => ({ title: `Rapor güncellemesi: ${islemler.length} değişiklik`,
  body: "Bu kayıt sayfadan üretildi; değiştirmeden gönderin.\n\n```json\n" + JSON.stringify({ paket, islemler }) + "\n```" });
function kayitAdresi(paket, islemler) {
  const k = kayit(paket, islemler);
  return `https://github.com/${A.depo}/issues/new?title=${encodeURIComponent(k.title)}&body=${encodeURIComponent(k.body)}`;
}
/* Anahtar varsa kaydı doğrudan oluşturur, yoksa hazır kaydı sekmede açar. Oluşmayan kaydın değişiklikleri bekleyenlere döner */
async function yolla(islemler) {
  const p = { paket: yeniKimlik(), islemler, an: Date.now() };
  giden.push(p);
  yaz("yz_bekleyen", bekleyen); yaz("yz_giden", giden);
  if (!anahtar) { open(kayitAdresi(p.paket, islemler), "_blank", "noopener"); ciz(); return; }
  ciz();
  let hata = "";
  try {
    const r = await fetch(`https://api.github.com/repos/${A.depo}/issues`, { method: "POST", body: JSON.stringify(kayit(p.paket, islemler)),
      headers: { Authorization: `Bearer ${anahtar}`, Accept: "application/vnd.github+json" } });
    if (!r.ok) hata = [401, 403, 404].includes(r.status) ? "GitHub anahtarı geçersiz ya da yetkisi eksik." : `GitHub kaydı oluşmadı (${r.status}).`;
  } catch { hata = "GitHub'a ulaşılamadı."; }
  if (!hata || !giden.includes(p)) return;
  giden = giden.filter(x => x !== p); bekleyen = [...islemler, ...bekleyen]; ileti = hata;
  yaz("yz_bekleyen", bekleyen); yaz("yz_giden", giden); ciz();
}
function gonder() {
  ileti = "";
  bekleyen = bekleyen.flatMap(parcala);
  let n = Math.min(bekleyen.length, 60);  // adres uzunluğu sınırlıdır; sığmayan sonraki kayda kalır
  while (n > 1 && kayitAdresi("0".repeat(12), bekleyen.slice(0, n)).length > (anahtar ? 50000 : adres)) n--;
  const L = bekleyen.slice(0, n);
  bekleyen = bekleyen.slice(n);
  yolla(L);
}
function geriAl() {
  bekleyen = [...giden.flatMap(p => p.islemler), ...bekleyen]; giden = [];
  yaz("yz_bekleyen", bekleyen); yaz("yz_giden", giden); ciz();
}
function cubuk() {
  const c = $("#cubuk"), dugme = (ad, onclick, sinif) => e("button", { onclick, sinif }, ad);
  c.replaceChildren();
  if (ileti) c.append(e("span", {}, ileti), dugme("Kapat", () => { ileti = ""; cubuk(); }, "sade"));
  if (bekleyen.length) c.append(e("span", {}, `${bekleyen.length} değişiklik kaydedilmedi`), dugme("GitHub'a gönder", gonder),
    dugme("Vazgeç", () => { bekleyen = []; yaz("yz_bekleyen", bekleyen); ciz(); }, "sade"));
  else if (giden.length) c.append(e("span", {}, "Gönderilen değişiklikler işleniyor"),
    dugme("Kaydı yeniden aç", () => giden.forEach(p => open(kayitAdresi(p.paket, p.islemler), "_blank", "noopener"))), dugme("Geri al", geriAl, "sade"));
  c.hidden = !c.childNodes.length;
}

/* Bekleyen ve gönderilen değişiklikler, sunucu işleyene kadar ekranda uygulanmış görünür */
function uygulanmis() {
  const maddeler = V.maddeler.map(m => ({ ...m })), baglantilar = V.baglantilar.map(b => ({ ...b })), yeni = [], sil = new Set((V.silinenler || []).map(h => h.id)), gostergeler = V.gostergeler.map(g => ({ ...g }));
  let ozet = V.ozet;
  const haber = new Map([...V.haberler, ...(V.silinenler || []), ...V.baglantilar].map(h => [h.id, h]));
  for (const i of [...giden.flatMap(p => p.islemler), ...bekleyen]) {
    if (i.d !== donem) continue;
    const s = maddeler.findIndex(m => m.id === i.h), m = maddeler[s];
    if (i.i === "ekle" && haber.has(i.h) && !m) maddeler.push({ ...haber.get(i.h), bolum: i.b, not: "", durum: "aday" });
    else if (i.i === "cikar" && m) maddeler.splice(s, 1);
    else if (i.i === "bolum" && m) m.bolum = i.b;
    else if (i.i === "not" && m) m.not = i.n;
    else if (i.i === "yaz" && i.h === "ozet") ozet = (i.ek ? ozet : "") + i.n;
    else if (i.i === "yaz") { const k = m || (/^g[0-4]$/.test(i.h) ? gostergeler[+i.h[1]] : null); if (k) k[i.a] = (i.ek ? k[i.a] || "" : "") + i.n; }
    else if (i.i === "tasi" && m) {
      const ayni = maddeler.map((x, n) => n).filter(n => maddeler[n].bolum === m.bolum), o = ayni[ayni.indexOf(s) + i.y];
      if (o !== undefined) [maddeler[s], maddeler[o]] = [maddeler[o], m];
    } else if (i.i === "baglanti") yeni.push(i);
    else if (i.i === "haber_sil") sil.add(i.h);
    else if (i.i === "haber_geri") sil.delete(i.h);
    else if (i.i === "baglanti_sil") { const n = baglantilar.findIndex(b => b.id === i.h); if (n >= 0) baglantilar.splice(n, 1); }
    else if (i.i === "tamamla") { const b = baglantilar.find(b => b.id === i.h); if (b) Object.assign(b, i.baslik ? { baslik: i.baslik } : {}, i.tarih ? { tarih: i.tarih } : {}); }
  }
  const tumu = [...V.haberler, ...(V.silinenler || [])];
  return { haberler: tumu.filter(h => !sil.has(h.id)), silinenler: tumu.filter(h => sil.has(h.id)), maddeler, baglantilar, yeni, ozet, gostergeler, ids: new Set(maddeler.map(m => m.id)) };
}

/* ---------- haber biçimleri (Word raporunun düzeni) */
const dolu = (deger, yer) => deger ? e("span", {}, deger) : bos(yer);
const chip = m => e("span", { sinif: "chip" }, m.konu + (m.yayin ? " · Yayın" : ""));
const durum = m => m.durum ? e("span", { sinif: "durum" + (m.durum === "doğrulandı" ? " tamam" : "") }, m.durum) : null;
const metin = m => m.metin ? d("metin", m.metin) : null;
const notu = m => m.not ? d("notu", "Not: " + m.not) : null;
const kunye = m => d("kunye", [tarih(m.tarih), m.kaynak].filter(Boolean).flatMap(x => [x, " · "]), bag(m, "Kaynak"));
const kisa = m => d("kisa", durum(m), chip(m), e("span", { sinif: "ad" }, baslikYaz(m)), metin(m), notu(m), kunye(m));
const kare = m => d("kare", d("tur", durum(m), m.konu + (m.yayin ? " · Yayın" : "")),
  d("ad", m.baslik || m.link), metin(m), notu(m), kunye(m));
const haber = m => d("haber", durum(m), d("kunye", chip(m), tarih(m.tarih)), d("ad", m.baslik || m.link), metin(m) || d("metin", bos("Haber metni yazılacak")),
  d("neden", e("b", {}, "Neden önemli?"), dolu(m.neden, "Yazılacak")), notu(m), d("kunye", "Kaynak: ", m.kaynak, `, ${tarih(m.tarih)}. `, bag(m, "Bağlantı")));
const bolum = (no, ad, alt) => [e("h2", {}, e("span", { sinif: "no" }, no), ad), alt ? d("alt", alt) : null];
const BASLIK = { basliklar: () => bolum("02", A.bolumler.basliklar.ad), haberler: () => bolum("04", A.bolumler.haberler.ad, "Dönemin toplum açısından önemli gelişmeleri."),
  kisa: () => bolum("05", A.bolumler.kisa_toplum.ad, "Dönemin öteki gelişmeleri, konulara göre.") };
const kapak = () => d("kapak", d("ust", "ENSTİTÜ SOSYAL · AYLIK BÜLTEN"), e("h1", {}, "Dünyadan: Yapay Zekâ Gündemi"), d("ay", V.ad + " · Önemli başlıklar, göstergeler ve haberler"));

/* ---------- Haber seç */
function ekleDugmesi(h, b, U) {
  const var_ = U.ids.has(h.id) || (h.madde && U.ids.has(h.madde));
  return e("button", { disabled: !!var_ || !h.baslik || !h.tarih, onclick: () => degis({ i: "ekle", d: donem, h: h.id, b }) }, var_ ? "Raporda" : "Rapora ekle");
}
/* Rapordaki haber önce "Rapor"dan çıkarılır */
const silDugmesi = (h, U) => e("button", { disabled: U.ids.has(h.id) || !!(h.madde && U.ids.has(h.madde)), onclick: () => degis({ i: "haber_sil", d: donem, h: h.id }) }, "Sil");
const satir = (h, b, U, ...yan) => d("satir", kisa(h), d("yan", ekleDugmesi(h, b, U), ...yan));

function baglantiAlani(U) {
  const alan = e("textarea", { id: "bag", "aria-label": "Haber bağlantısı", placeholder: "https://… (birden çok bağlantı yapıştırılabilir)" });
  const kat = e("select", {}, e("option", { value: "" }, "Başlığa göre"), Object.keys(A.bolumler).map(b => e("option", { value: b }, bolumAdi(b))));
  const kim = e("input", { value: oku("yz_ekleyen", ""), maxLength: 60 });
  const ekle = () => {
    const u = adresler(alan.value);
    if (!u.length) { ileti = "Geçerli bir bağlantı bulunamadı."; cubuk(); return; }
    yaz("yz_ekleyen", kim.value.trim());
    alan.value = ""; ileti = "";
    yolla(u.slice(0, 20).map(x => ({ i: "baglanti", d: donem, u: x, b: kat.value, e: kim.value.trim() })));  // bağlantı beklemeden gider
  };
  const gruplar = {};
  for (const b of U.baglantilar) (gruplar[b.ekleyen] ??= []).push(b);
  for (const y of U.yeni) (gruplar[y.e] ??= []).push(y);
  const adlar = Object.keys(gruplar).sort((a, b) => !a - !b || a.localeCompare(b, "tr"));
  return [e("h3", {}, "Haber bağlantısı ekle"),
    d("form", alan, e("label", {}, "Kategori", kat), e("label", {}, "Ekleyen", kim), e("button", { sinif: "dolu", onclick: ekle }, "Bağlantıyı ekle")),
    anahtarAlani(),
    adlar.length ? d("serit", `Eklenen bağlantılar (${U.baglantilar.length + U.yeni.length})`) : null,
    adlar.map(ad => [e("h3", {}, `Ekleyen: ${ad || "adı yazılmamış"} (${gruplar[ad].length})`), gruplar[ad].map(b => b.i
      ? okunacak(b)
      : [satir(b, b.bolum, U, e("button", { onclick: () => degis({ i: "baglanti_sil", d: donem, h: b.id }) }, "Sil")), eksik(b)])])];
}
function anahtarAlani() {
  const kaydet = v => { anahtar = v; yaz("yz_anahtar", v); ciz(); };
  if (anahtar) return e("details", {}, e("summary", {}, "GitHub anahtarı kayıtlı"), d("form anahtar", e("button", { onclick: () => kaydet("") }, "Anahtarı sil")));
  const g = e("input", { type: "password", autocomplete: "off", "aria-label": "GitHub anahtarı", placeholder: "github_pat_…" });
  return e("details", {}, e("summary", {}, "GitHub anahtarı ekle"), d("form anahtar", g, e("button", { onclick: () => g.value.trim() && kaydet(g.value.trim()) }, "Kaydet"),
    e("a", { sinif: "dugme", target: "_blank", rel: "noopener", href: "https://github.com/settings/personal-access-tokens/new?name=yapay-zeka-gundemi&issues=write&expires_in=366" }, "Anahtar oluştur")));
}
/* İşlenmeyi bekleyen bağlantı, öteki haberlerin düzeninde görünür; henüz gönderilmemişse silinebilir */
function okunacak(b) {
  return d("satir", kisa({ ...adresten(b.u), konu: "Okunacak" }), d("yan", e("button", { disabled: true }, "Rapora ekle"),
    bekleyen.includes(b) ? e("button", { onclick: () => { bekleyen = bekleyen.filter(x => x !== b); yaz("yz_bekleyen", bekleyen); ciz(); } }, "Sil") : null));
}
function eksik(b) {
  if (b.baslik && b.tarih) return null;
  const f = (alan, tur, ad) => e("label", {}, ad, e("input", { type: tur, onchange: o => o.target.value && degis({ i: "tamamla", d: donem, h: b.id, [alan]: o.target.value }) }));
  return d("form", b.baslik ? null : f("baslik", "text", "Haber başlığı"), b.tarih ? null : f("tarih", "date", "Haber tarihi"));
}
function taranan(U) {
  const s = kucuk(ara).split(/\s+/).filter(Boolean);
  const L = U.haberler.filter(h => { const b = kucuk(h.baslik); return s.every(x => b.includes(x)); });
  const out = [];
  let son = "";
  for (const [b, x] of Object.entries(A.bolumler)) {
    const l = L.filter(h => h.bolum === b);
    if (!l.length) continue;
    if (x.ad !== son) { son = x.ad; out.push(BASLIK[x.alt ? "kisa" : b]()); }
    if (x.alt) out.push(d("serit", x.alt));
    const k = donem + b, n = kac[k] || ILK;
    out.push(l.slice(0, n).map(h => satir(h, b, U, silDugmesi(h, U))));
    if (l.length > n) out.push(e("button", { sinif: "daha", onclick: () => { kac[k] = n + ILK; ciz(); } }, "Daha fazla göster"));
  }
  return out.length ? out : [e("p", { sinif: "soluk" }, "Kayıt yok.")];
}
function secSayfasi(U) {
  const kutu = d("", ...taranan(U));
  return [kapak(), baglantiAlani(U), e("h3", {}, "Taranan haberler"),
    e("input", { type: "search", value: ara, placeholder: "Başlıkta ara", "aria-label": "Başlıkta ara",
      oninput: o => { ara = o.target.value; kutu.replaceChildren(...taranan(uygulanmis()).flat(9).filter(Boolean)); } }),
    V.ceviri_bekleyen ? e("p", { sinif: "soluk" }, `Çeviri bekleyen haber: ${V.ceviri_bekleyen}`) : null, kutu,
    U.silinenler.length ? e("details", { sinif: "silinenler" }, e("summary", {}, `Silinen haberler (${U.silinenler.length})`), U.silinenler.map(h => d("satir", kisa(h),
      d("yan", e("button", { onclick: () => degis({ i: "haber_geri", d: donem, h: h.id }) }, "Geri al"))))) : null];
}

/* ---------- Rapor */
const cikarDugmesi = m => e("button", { onclick: () => degis({ i: "cikar", d: donem, h: m.id }) }, "Çıkar");
const tasiDugmesi = m => e("button", { onclick: () => degis({ i: "bolum", d: donem, h: m.id, b: "basliklar" }) }, "Önemli başlıklara taşı");
function raporSayfasi(U) {
  const yazBolum = (b, f, sar) => {
    const L = U.maddeler.filter(m => m.bolum === b);
    if (!L.length) return d("metin", bos("Haber seçilmedi"));
    if (b !== "basliklar") return L.map(m => d("satir", f(m), d("yan", tasiDugmesi(m), cikarDugmesi(m))));
    return d(sar, L.map(m => { const x = f(m); x.append(cikarDugmesi(m)); return x; }));
  };
  const p = U.ozet.split("\n").filter(x => x.trim());
  const islenmemis = [...giden.flatMap(x => x.islemler), ...bekleyen].filter(i => i.d === donem).length;
  return [d("araclar", e("a", { sinif: "dugme dolu", href: `word/${donem}_yapay-zeka-gundemi_taslak.docx?${encodeURIComponent(A.uretildi)}`, download: `${donem}_yapay-zeka-gundemi_taslak.docx` },
      "Word olarak indir" + (islenmemis ? ` (${islenmemis} değişiklik henüz işlenmedi)` : ""))),
    kapak(), bolum("01", "Bu dönem ne oldu?"), d("ozet", p.length ? p.map(x => e("p", {}, x)) : bos("Dönemin özeti yazılacak")),
    BASLIK.basliklar(), yazBolum("basliklar", kare, "kareler"),
    bolum("03", "Dünyadan göstergeler"), d("gostergeler", U.gostergeler.map(g => d("", d("deger", dolu(g.deger, "Değer")), dolu(g.ad, "Gösterge"),
      d("kunye", dolu(g.donem, "dönem · önceki değer"), e("br"), e("b", {}, dolu(g.kaynak, "kaynak")))))),
    BASLIK.haberler(), yazBolum("haberler", haber), BASLIK.kisa(),
    Object.entries(A.bolumler).filter(([b, x]) => x.alt && U.maddeler.some(m => m.bolum === b)).map(([b, x]) => [d("serit", x.alt), yazBolum(b, kisa)])];
}

/* ---------- akış */
function ciz() {
  const y = scrollY, U = uygulanmis(), taslak = $("#bag") ? $("#bag").value : "";
  document.querySelectorAll("#sekme button").forEach(b => b.setAttribute("aria-selected", String(b.dataset.s === gorunum)));
  $("#sayfa").replaceChildren(...(gorunum === "sec" ? secSayfasi(U) : raporSayfasi(U)).flat(9).filter(Boolean));
  if ($("#bag") && !bekleyen.some(i => i.i === "baglanti" && taslak.includes(i.u))) $("#bag").value = taslak;
  cubuk();
  scrollTo(0, y);
}
const getir = async ad => { const r = await fetch(`veri/${ad}.json?${Date.now()}`, { cache: "no-store" }); if (!r.ok) throw new Error(ad); return r.json(); };
async function ac(d) {
  donem = d;
  history.replaceState(null, "", `#${donem}/${gorunum}`);
  V = await getir(donem);
  ciz();
}
/* Gönderilen paket işlendiyse yerel kopyası bırakılır, sayfa yeni veriyle çizilir */
async function yokla() {
  if (!giden.length) return;
  const yeni = await getir("index");
  const biten = giden.filter(p => p.paket in yeni.islenen);
  if (!biten.length) return;
  A = yeni;
  giden = giden.filter(p => !(p.paket in yeni.islenen));
  yaz("yz_giden", giden);
  ileti = biten.map(p => yeni.islenen[p.paket]).join(" ");
  await ac(donem);
}
/* Saklanan eski sayfa yeni veriyle açılırsa bir kez yenilenir */
const SURUM = document.currentScript.src.split("?")[1] || "";
function eskiyse() {
  if (!SURUM || !A.surum || A.surum === SURUM) return false;
  try { if (sessionStorage.getItem("yz_surum") === A.surum) return false; sessionStorage.setItem("yz_surum", A.surum); } catch { return false; }
  location.reload();
  return true;
}
async function basla() {
  A = await getir("index");
  if (eskiyse()) return;
  const [h0, g0] = location.hash.slice(1).split("/"), d0 = h0.slice(0, 7);
  if (g0 === "rapor") gorunum = "rapor";
  donem = A.donemler.some(x => x.id === d0) ? d0 : A.donemler[0].id;
  const s = $("#donem");
  s.append(...A.donemler.map(x => e("option", { value: x.id, selected: x.id === donem }, x.ad)));
  s.addEventListener("change", () => ac(s.value).catch(hata));
  document.querySelectorAll("#sekme button").forEach(b => b.addEventListener("click", () => {
    gorunum = b.dataset.s; history.replaceState(null, "", `#${donem}/${gorunum}`); ciz(); scrollTo(0, 0); }));
  await ac(donem);
  await yokla();
  setInterval(() => yokla().catch(() => {}), 30000);
}
const hata = () => $("#sayfa").replaceChildren(e("p", { sinif: "soluk" }, "Sayfa verisi açılamadı. Yeniden deneyin."));
basla().catch(hata);
