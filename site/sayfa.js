"use strict";
const $ = s => document.querySelector(s);
const AY = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
const ILK = 10, PARCA = 800;
let A, V, donem, gorunum = "sec", ara = "", duzenle = false, adres = 7000;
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
const oku = (k, y) => { try { return JSON.parse(localStorage.getItem(k)) ?? y; } catch { return y; } };
const yaz = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* gizli pencere */ } };
const yeniKimlik = () => Array.from(crypto.getRandomValues(new Uint8Array(6)), b => b.toString(16).padStart(2, "0")).join("");

/* ---------- değişiklikler: önce bu tarayıcıda birikir, tek kayıtla GitHub'a gider */
let bekleyen = oku("yz_bekleyen", []), giden = oku("yz_giden", []), ileti = "";
function degis(i) {
  const son = bekleyen.at(-1);
  if (i.i === "not" && son && son.i === "not" && son.h === i.h && son.d === i.d) bekleyen.pop();
  if (i.i === "cikar") {  // henüz gönderilmemiş ekleme, çıkarılınca iz bırakmaz
    const once = bekleyen.length;
    const ekli = bekleyen.some(x => x.i === "ekle" && x.h === i.h && x.d === i.d);
    if (ekli) bekleyen = bekleyen.filter(x => !(x.h === i.h && x.d === i.d));
    if (once === bekleyen.length) bekleyen.push(i);
  } else bekleyen.push(i);
  yaz("yz_bekleyen", bekleyen);
  ciz();
}
/* Sayfada yazılan metin: her tuşta birikir, sayfa yeniden çizilmez (imleç yerinde kalır) */
function yazilan(h, a, n) {
  bekleyen = bekleyen.filter(x => !(x.i === "yaz" && x.d === donem && x.h === h && x.a === a));
  if (n || a !== "baslik") bekleyen.push({ i: "yaz", d: donem, h, a, n });
  yaz("yz_bekleyen", bekleyen);
  cubuk();
}
/* Uzun metin tek adrese sığmaz; parçalar sunucuda uç uca eklenir */
function parcala(i) {
  const m = Array.from(i.n || ""), L = [];
  if (i.i !== "yaz" || m.length <= PARCA) return [i];
  for (let s = 0; s < m.length; s += PARCA) L.push({ ...i, n: m.slice(s, s + PARCA).join(""), ...(s || i.ek ? { ek: true } : {}) });
  return L;
}
function kayitAdresi(paket, islemler) {
  const govde = "Bu kayıt sayfadan üretildi; değiştirmeden gönderin.\n\n```json\n" + JSON.stringify({ paket, islemler }) + "\n```";
  return `https://github.com/${A.depo}/issues/new?title=${encodeURIComponent(`Rapor güncellemesi: ${islemler.length} değişiklik`)}&body=${encodeURIComponent(govde)}`;
}
function gonder() {
  const paket = yeniKimlik();
  bekleyen = bekleyen.flatMap(parcala);
  let n = Math.min(bekleyen.length, 60);  // adres uzunluğu sınırlıdır; sığmayan sonraki kayda kalır
  while (n > 1 && kayitAdresi(paket, bekleyen.slice(0, n)).length > adres) n--;
  const p = { paket, islemler: bekleyen.slice(0, n), an: Date.now() };
  bekleyen = bekleyen.slice(n);
  giden.push(p);
  yaz("yz_bekleyen", bekleyen); yaz("yz_giden", giden);
  open(kayitAdresi(p.paket, p.islemler), "_blank", "noopener");
  ciz();
}
function geriAl() {
  bekleyen = [...giden.flatMap(p => p.islemler), ...bekleyen]; giden = [];
  yaz("yz_bekleyen", bekleyen); yaz("yz_giden", giden); ciz();
}
function cubuk() {
  const c = $("#cubuk"), dugme = (ad, onclick, sinif) => e("button", { onclick, sinif }, ad);
  c.replaceChildren();
  if (bekleyen.length) c.append(e("span", {}, `${bekleyen.length} değişiklik kaydedilmedi`), dugme("GitHub'a gönder", gonder),
    dugme("Vazgeç", () => { bekleyen = []; yaz("yz_bekleyen", bekleyen); ciz(); }, "sade"));
  else if (giden.length) c.append(e("span", {}, "Gönderilen değişiklikler işleniyor"),
    dugme("Kaydı yeniden aç", () => giden.forEach(p => open(kayitAdresi(p.paket, p.islemler), "_blank", "noopener"))), dugme("Geri al", geriAl, "sade"));
  else if (ileti) c.append(e("span", {}, ileti), dugme("Kapat", () => { ileti = ""; cubuk(); }, "sade"));
  c.hidden = !c.childNodes.length;
}

/* Bekleyen ve gönderilen değişiklikler, sunucu işleyene kadar ekranda uygulanmış görünür */
function uygulanmis() {
  const maddeler = V.maddeler.map(m => ({ ...m })), baglantilar = V.baglantilar.map(b => ({ ...b })), yeni = [], gostergeler = V.gostergeler.map(g => ({ ...g }));
  let ozet = V.ozet;
  const haber = new Map([...V.haberler, ...V.baglantilar].map(h => [h.id, h]));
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
    else if (i.i === "baglanti_sil") { const n = baglantilar.findIndex(b => b.id === i.h); if (n >= 0) baglantilar.splice(n, 1); }
    else if (i.i === "tamamla") { const b = baglantilar.find(b => b.id === i.h); if (b) Object.assign(b, i.baslik ? { baslik: i.baslik } : {}, i.tarih ? { tarih: i.tarih } : {}); }
  }
  return { maddeler, baglantilar, yeni, ozet, gostergeler, ids: new Set(maddeler.map(m => m.id)) };
}

/* ---------- haber biçimleri (Word raporunun düzeni) */
const yazilir = () => duzenle && gorunum === "rapor";
/* Metin alanı: düzenleme açıkken üstüne tıklanıp yazılır */
function alan(h, a, deger, yer, cok) {
  if (!yazilir()) return deger ? e("span", {}, deger) : bos(yer);
  return e("span", { sinif: "yazilir" + (cok ? " cok" : ""), contentEditable: "plaintext-only", role: "textbox", "aria-label": yer, "data-yer": `[${yer}]`,
    onkeydown: o => { if (o.key === "Enter" && !cok) { o.preventDefault(); o.target.blur(); } },
    oninput: o => yazilan(h, a, cok ? o.target.innerText.trim() : o.target.innerText.replace(/\s+/g, " ").trim()),
    onblur: o => { if (!o.target.innerText.trim()) o.target.replaceChildren(); } }, deger);
}
const baslik = m => alan(m.id, "baslik", m.baslik || m.link, "Başlık");
const kaynakAdi = m => m.kaynak || yazilir() ? alan(m.id, "kaynak", m.kaynak, "Kaynak adı") : null;
const chip = m => e("span", { sinif: "chip" }, m.konu + (m.yayin ? " · Yayın" : ""));
const durum = m => m.durum ? e("span", { sinif: "durum" + (m.durum === "doğrulandı" ? " tamam" : "") }, m.durum) : null;
const metin = m => m.metin || yazilir() ? d("metin", alan(m.id, "metin", m.metin, "Metin yazılacak")) : null;
const notu = m => m.not ? d("notu", "Not: " + m.not) : null;
const kunye = m => d("kunye", [tarih(m.tarih), kaynakAdi(m)].filter(Boolean).flatMap(x => [x, " · "]), bag(m, "Kaynak"));
const kisa = m => d("kisa", durum(m), chip(m), e("span", { sinif: "ad" }, baslik(m)), metin(m), notu(m), kunye(m));
const kare = m => d("kare", d("tur", durum(m), m.konu + (m.yayin ? " · Yayın" : "")),
  d("ad", baslik(m)), metin(m), notu(m), kunye(m));
const haber = m => d("haber", durum(m), d("kunye", chip(m), tarih(m.tarih)), d("ad", baslik(m)), metin(m) || d("metin", bos("Haber metni yazılacak")),
  d("neden", e("b", {}, "Neden önemli?"), alan(m.id, "neden", m.neden, "Yazılacak")), notu(m), d("kunye", "Kaynak: ", kaynakAdi(m), `, ${tarih(m.tarih)}. `, bag(m, "Bağlantı")));
const bolum = (no, ad, alt) => [e("h2", {}, e("span", { sinif: "no" }, no), ad), alt ? d("alt", alt) : null];
const BASLIK = { basliklar: () => bolum("02", A.bolumler.basliklar.ad), haberler: () => bolum("04", A.bolumler.haberler.ad, "Dönemin toplum açısından önemli gelişmeleri."),
  kisa: () => bolum("05", A.bolumler.kisa_toplum.ad, "Dönemin öteki gelişmeleri, konulara göre.") };
const kapak = () => d("kapak", d("ust", "ENSTİTÜ SOSYAL · 15 GÜNLÜK BÜLTEN"), e("h1", {}, "Dünyadan: Yapay Zekâ Gündemi"), d("ay", V.ad + " · Önemli başlıklar, göstergeler ve haberler"));

/* ---------- Haber seç */
function ekleDugmesi(h, b, U) {
  const var_ = U.ids.has(h.id) || (h.madde && U.ids.has(h.madde));
  return e("button", { disabled: !!var_ || !h.baslik || !h.tarih, onclick: () => degis({ i: "ekle", d: donem, h: h.id, b }) }, var_ ? "Raporda" : "Rapora ekle");
}
/* Öteki bölümlerin haberini 02'ye koyar: raporda yoksa ekler, varsa taşır */
function onemliDugmesi(h, b, U) {
  const m = U.maddeler.find(x => x.id === h.id || (h.madde && x.id === h.madde));
  if (m ? m.bolum === "basliklar" : b === "basliklar") return null;
  return e("button", { disabled: !m && (!h.baslik || !h.tarih), onclick: () => degis(m ? { i: "bolum", d: donem, h: m.id, b: "basliklar" } : { i: "ekle", d: donem, h: h.id, b: "basliklar" }) }, "Önemli başlıklara ekle");
}
const satir = (h, b, U, ...yan) => d("satir", kisa(h), d("yan", ekleDugmesi(h, b, U), onemliDugmesi(h, b, U), ...yan));

function baglantiAlani(U) {
  const alan = e("textarea", { id: "bag", "aria-label": "Haber bağlantısı", placeholder: "https://… (birden çok bağlantı yapıştırılabilir)" });
  const kat = e("select", {}, e("option", { value: "" }, "Başlığa göre"), Object.keys(A.bolumler).map(b => e("option", { value: b }, bolumAdi(b))));
  const kim = e("input", { value: oku("yz_ekleyen", ""), maxLength: 60 });
  const ekle = () => {
    const u = [...new Set(alan.value.match(/(?:https?:\/\/|www\.)[^\s<>"']+/gi) || [])];
    if (!u.length) { ileti = "Geçerli bir bağlantı bulunamadı."; cubuk(); return; }
    yaz("yz_ekleyen", kim.value.trim());
    u.slice(0, 20).forEach(x => bekleyen.push({ i: "baglanti", d: donem, u: x, b: kat.value, e: kim.value.trim() }));
    yaz("yz_bekleyen", bekleyen); ciz();
  };
  const gruplar = {};
  for (const b of U.baglantilar) (gruplar[b.ekleyen] ??= []).push(b);
  for (const y of U.yeni) (gruplar[y.e] ??= []).push(y);
  const adlar = Object.keys(gruplar).sort((a, b) => !a - !b || a.localeCompare(b, "tr"));
  return [e("h3", {}, "Haber bağlantısı ekle"),
    d("form", alan, e("label", {}, "Kategori", kat), e("label", {}, "Ekleyen", kim), e("button", { sinif: "dolu", onclick: ekle }, "Bağlantıyı ekle")),
    adlar.length ? d("serit", `Eklenen bağlantılar (${U.baglantilar.length + U.yeni.length})`) : null,
    adlar.map(ad => [e("h3", {}, `Ekleyen: ${ad || "adı yazılmamış"} (${gruplar[ad].length})`), gruplar[ad].map(b => b.i
      ? d("kisa", e("span", { sinif: "chip" }, "Okunacak"), b.u)
      : [satir(b, b.bolum, U, e("button", { onclick: () => degis({ i: "baglanti_sil", d: donem, h: b.id }) }, "Sil")), eksik(b)])])];
}
function eksik(b) {
  if (b.baslik && b.tarih) return null;
  const f = (alan, tur, ad) => e("label", {}, ad, e("input", { type: tur, onchange: o => o.target.value && degis({ i: "tamamla", d: donem, h: b.id, [alan]: o.target.value }) }));
  return d("form", b.baslik ? null : f("baslik", "text", "Haber başlığı"), b.tarih ? null : f("tarih", "date", "Haber tarihi"));
}
function taranan(U) {
  const s = kucuk(ara).split(/\s+/).filter(Boolean);
  const L = V.haberler.filter(h => { const b = kucuk(h.baslik); return s.every(x => b.includes(x)); });
  const out = [];
  let son = "";
  for (const [b, x] of Object.entries(A.bolumler)) {
    const l = L.filter(h => h.bolum === b);
    if (!l.length) continue;
    if (x.ad !== son) { son = x.ad; out.push(BASLIK[x.alt ? "kisa" : b]()); }
    if (x.alt) out.push(d("serit", x.alt));
    const k = donem + b, n = kac[k] || ILK;
    out.push(l.slice(0, n).map(h => satir(h, b, U)));
    if (l.length > n) out.push(e("button", { sinif: "daha", onclick: () => { kac[k] = n + ILK; ciz(); } }, "Daha fazla göster"));
  }
  return out.length ? out : [e("p", { sinif: "soluk" }, "Kayıt yok.")];
}
function secSayfasi(U) {
  const kutu = d("", ...taranan(U));
  return [kapak(), baglantiAlani(U), e("h3", {}, "Taranan haberler"),
    e("input", { type: "search", value: ara, placeholder: "Başlıkta ara", "aria-label": "Başlıkta ara",
      oninput: o => { ara = o.target.value; kutu.replaceChildren(...taranan(uygulanmis()).flat(9).filter(Boolean)); } }),
    V.ceviri_bekleyen ? e("p", { sinif: "soluk" }, `Çeviri bekleyen haber: ${V.ceviri_bekleyen}`) : null, kutu];
}

/* ---------- Rapor */
function duzen(m, L, n) {
  const g = (ad, i, kapali, etiket) => e("button", { disabled: kapali, "aria-label": etiket || null, onclick: () => degis({ d: donem, h: m.id, ...i }) }, ad);
  return d("duzen", e("select", { "aria-label": "Bölüm", onchange: o => degis({ i: "bolum", d: donem, h: m.id, b: o.target.value }) },
      Object.keys(A.bolumler).map(b => e("option", { value: b, selected: b === m.bolum }, bolumAdi(b)))),
    g("↑", { i: "tasi", y: -1 }, n === 0, "Yukarı taşı"), g("↓", { i: "tasi", y: 1 }, n === L.length - 1, "Aşağı taşı"), g("Çıkar", { i: "cikar" }),
    e("input", { value: m.not, maxLength: 1000, placeholder: "Not", "aria-label": "Not", onchange: o => degis({ i: "not", d: donem, h: m.id, n: o.target.value }) }));
}
function raporSayfasi(U) {
  const yazBolum = (b, f, sar) => {
    const L = U.maddeler.filter(m => m.bolum === b);
    if (!L.length) return d("metin", bos("Haber seçilmedi"));
    if (duzenle) return L.map((m, n) => [f(m), duzen(m, L, n)]);
    return sar ? d(sar, L.map(m => f(m))) : L.map(m => f(m));
  };
  const p = U.ozet.split("\n").filter(x => x.trim());
  const islenmemis = [...giden.flatMap(x => x.islemler), ...bekleyen].filter(i => i.d === donem).length;
  return [d("araclar", e("a", { sinif: "dugme dolu", href: `word/${donem}_yapay-zeka-gundemi_taslak.docx?${encodeURIComponent(A.uretildi)}`, download: `${donem}_yapay-zeka-gundemi_taslak.docx` },
      "Word olarak indir" + (islenmemis ? ` (${islenmemis} değişiklik henüz işlenmedi)` : "")),
      e("button", { "aria-pressed": String(duzenle), sinif: duzenle ? "dolu" : "", onclick: () => { duzenle = !duzenle; ciz(); } }, duzenle ? "Düzenlemeyi bitir" : "Düzenle")),
    kapak(), bolum("01", "Bu dönem ne oldu?"), d("ozet", yazilir() ? alan("ozet", "ozet", U.ozet, "Dönemin özeti yazılacak", true) : p.length ? p.map(x => e("p", {}, x)) : bos("Dönemin özeti yazılacak")),
    BASLIK.basliklar(), yazBolum("basliklar", kare, "kareler"),
    bolum("03", "Dünyadan göstergeler"), d("gostergeler", U.gostergeler.map((g, n) => d("", d("deger", alan("g" + n, "deger", g.deger, "Değer")), alan("g" + n, "ad", g.ad, "Gösterge"),
      d("kunye", alan("g" + n, "donem", g.donem, "dönem · önceki değer"), e("br"), e("b", {}, alan("g" + n, "kaynak", g.kaynak, "kaynak")))))),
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
  if (!giden.length || document.activeElement?.isContentEditable) return;  // yazarken sayfa yenilenmez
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
  const [d0, g0] = location.hash.slice(1).split("/");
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
