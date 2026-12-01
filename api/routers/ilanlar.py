"""İlan / marka / seri endpoint'leri — TASLAK.

Şu an hepsi 501 Not Implemented döndürüyor. Sırayla doldurmak senin işin.
Hepsinde aynı kalıp:
    1) parametreye db: Connection = Depends(get_db) ekle,
    2) db.execute(text("SQL ..."), {"parametre": deger}) ile sorgula,
    3) sonucu list/dict olarak döndür (FastAPI JSON'a çevirir).
Kendi yazdığın kodu tests/test_saglik.py'deki 501 testleriyle birlikte güncellemeyi unutma.
"""
from fastapi import APIRouter, Depends, HTTPException  # noqa: F401  (Depends'i sen kullanacaksın)
from sqlalchemy import Connection, text  # noqa: F401

from api.db import get_db  # noqa: F401

router = APIRouter(tags=["ilanlar"])

YAZILMADI = "Henüz yazılmadı — bu endpoint'i sen dolduracaksın."


@router.get("/markalar")
def markalar():
    # TODO (sen yaz): Veritabanındaki tüm markaları alfabetik liste olarak döndür.
    #   Örnek cevap: ["Audi", "BMW", "Fiat", ...]
    #   SQL fikri:  SELECT ad FROM markalar ORDER BY ad;
    #     (ya da ilan sayısıyla:  SELECT marka, COUNT(*) AS ilan_sayisi
    #                             FROM ilan_detay GROUP BY marka ORDER BY marka;)
    #   İpucu: fonksiyon imzasına  db: Connection = Depends(get_db)  ekle;
    #          db.execute(text(...)).scalars().all()  tek sütunu düz listeye çevirir.
    raise HTTPException(status_code=501, detail=YAZILMADI)


@router.get("/markalar/{marka}/seriler")
def seriler(marka: str):
    # TODO (sen yaz): Verilen markanın serilerini döndür. {marka} yol (path) parametresidir:
    #   /markalar/Renault/seriler  →  marka == "Renault"
    #   SQL fikri:  SELECT DISTINCT seri FROM ilan_detay WHERE marka = :marka ORDER BY seri;
    #   ÖNEMLİ: marka'yı SQL metnine f-string ile GÖMME (SQL injection!). :marka yer tutucusu
    #           kullan ve değeri ikinci argümanla ver: db.execute(text(sql), {"marka": marka})
    #   Marka yoksa (boş liste geldiyse) 404 döndürmek güzel olur:
    #           raise HTTPException(status_code=404, detail="Marka bulunamadı")
    raise HTTPException(status_code=501, detail=YAZILMADI)


@router.get("/ilanlar/rastgele")
def rastgele_ilan():
    # TODO (sen yaz): ilan_detay'dan rastgele BİR ilan döndür ("Modele Karşı" oyunu için:
    #   kullanıcı ilanı görüp fiyat tahmin edecek, sonra gerçek fiyatla karşılaştıracak).
    #   SQL fikri:  SELECT * FROM ilan_detay ORDER BY random() LIMIT 1;
    #   İpucu: db.execute(...).mappings().first()  satırı dict gibi verir.
    #   Ekstra: ?marka=BMW gibi isteğe bağlı bir sorgu (query) parametresi ekleyebilirsin:
    #           def rastgele_ilan(marka: str | None = None, db: ... ):
    #   Ekstra 2: oyunda fiyatı gizlemek istersen cevaptan 'fiyat'ı çıkar ya da
    #             api/semalar.py'de bir response_model tanımla.
    raise HTTPException(status_code=501, detail=YAZILMADI)
