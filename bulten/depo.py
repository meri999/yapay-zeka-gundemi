"""Depodaki metin kayıtları ile çalışırken kullanılan SQLite dosyaları arasında köprü.

Haberler ay ay JSONL olarak saklanır: her gün 20 MB'lık ikili dosya yerine yalnız o ayın yeni satırları depoya girer."""
import json
import sqlite3
from contextlib import closing

from . import baglanti, dunya
from .config import ONBELLEK, VERI

HABER = ("link", "source", "title", "published", "anahtar", "alindi", "dil")
BAGLANTI = ("link", "baslik", "kaynak", "tarih", "donem", "ekleyen", "eklendi", "bolum")


def ac() -> None:
    """SQLite dosyalarını depodaki kayıtlardan yeniden kurar."""
    ONBELLEK.mkdir(exist_ok=True)
    for db in (dunya.DB, baglanti.DB):
        db.unlink(missing_ok=True)
    with closing(sqlite3.connect(dunya.DB)) as con, con:
        dunya._hazirla(con)
        for yol in sorted((VERI / "haber").glob("*.jsonl")):
            con.executemany("INSERT OR IGNORE INTO haber(link, source, title, published, anahtar, alindi, dil) VALUES(?,?,?,?,?,?,?)",
                            ([s[a] for a in HABER] for s in map(json.loads, yol.read_text(encoding="utf-8").splitlines())))
    with closing(sqlite3.connect(baglanti.DB)) as con, con:
        con.execute(baglanti._SEMA)
        yol = VERI / "baglanti.json"
        if yol.exists():
            con.executemany("INSERT OR IGNORE INTO baglanti VALUES(?,?,?,?,?,?,?,?)",
                            ([s[a] for a in BAGLANTI] for s in json.loads(yol.read_text(encoding="utf-8"))))


def kaydet() -> None:
    """Yeni kayıtları depodaki dosyalara yazar. İlk sayıdan eski haber saklanmaz."""
    aylar = {}
    with closing(sqlite3.connect(dunya.DB)) as con:
        for s in con.execute(f"SELECT {', '.join(HABER)} FROM haber WHERE published >= '2026-10-31' ORDER BY published, link"):
            aylar.setdefault(s[3][:7], []).append(json.dumps(dict(zip(HABER, s)), ensure_ascii=False))
    (VERI / "haber").mkdir(parents=True, exist_ok=True)
    for ay, L in aylar.items():
        (VERI / "haber" / f"{ay}.jsonl").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    with closing(sqlite3.connect(baglanti.DB)) as con:
        L = [dict(zip(BAGLANTI, s)) for s in con.execute(f"SELECT {', '.join(BAGLANTI)} FROM baglanti ORDER BY eklendi, rowid")]
    (VERI / "baglanti.json").write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
