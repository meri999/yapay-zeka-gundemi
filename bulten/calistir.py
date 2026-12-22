"""GitHub Actions'ın çalıştırdığı komut: python -m bulten.calistir [--tara] [--kayitlar kayitlar.json] [--cikti _site]

`--tara` yeni haberleri toplar; `--kayitlar` açık GitHub kayıtlarını işler ve sonuçlarını `sonuclar.json` dosyasına yazar."""
import argparse
import functools
import json
from pathlib import Path

from . import adaylar, depo, dunya, islem, sayfa, yayin

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--tara", action="store_true")
    a.add_argument("--kayitlar", type=Path)
    a.add_argument("--cikti", type=Path, default=Path("_site"))
    a = a.parse_args()
    depo.ac()
    if a.tara:
        dunya.topla(2)
        dunya.kurum_topla()
        yayin.topla()
    aday = functools.cache(adaylar.adaylar)
    if a.kayitlar:
        sonuclar = []
        for k in sorted(json.loads(a.kayitlar.read_text(encoding="utf-8")), key=lambda k: k["number"]):
            if "pull_request" in k or k["author_association"] not in islem.YETKILI or not k["title"].startswith(islem.BASLIK):
                continue
            try:
                ileti = islem.isle(k["body"], aday)
            except ValueError as e:
                ileti = str(e)
            sonuclar.append({"no": k["number"], "ileti": ileti})
            print(k["number"], ileti, flush=True)
        Path("sonuclar.json").write_text(json.dumps(sonuclar, ensure_ascii=False), encoding="utf-8")
    depo.kaydet()
    sayfa.uret(a.cikti, aday=aday)
