"""İlan / marka / seri endpoint'leri.

Hepsinde aynı kalıp:
    1) parametreye  db: Connection = Depends(get_db)  ekle → FastAPI bağlantıyı verir,
    2) db.execute(text("SQL ..."), {"parametre": deger}) ile sorgula,
    3) sonucu list/dict olarak döndür → FastAPI JSON'a çevirir.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import Connection, text

from api.db import get_db
from api.semalar import IlanOzeti

router = APIRouter(tags=["ilanlar"])


@router.get("/markalar")
def markalar(db: Connection = Depends(get_db)) -> list[str]:
    """Tüm markalar, alfabetik.  Örnek: ["Alfa Romeo", "Audi", "BMW", ...]"""
    sonuc = db.execute(text("SELECT ad FROM markalar ORDER BY ad"))
    # Sonuç satırlar halinde gelir: [("Audi",), ("BMW",), ...]
    # .scalars() her satırın ilk sütununu alır → "Audi", "BMW"...  .all() listeye çevirir.
    return sonuc.scalars().all()


@router.get("/markalar/{marka}/seriler")
def seriler(marka: str, db: Connection = Depends(get_db)) -> list[str]:
    """Bir markanın serileri.  /markalar/Renault/seriler → ["Clio", "Megane", ...]

    {marka} bir YOL (path) parametresi: adresteki o parça fonksiyonun 'marka' argümanına gelir.
    """
    sonuc = db.execute(
        text("""
            SELECT s.ad
            FROM seriler s
            JOIN markalar m ON m.id = s.marka_id
            WHERE m.ad = :marka
            ORDER BY s.ad
        """),
        # :marka bir yer tutucu; değeri burada ayrıca veriyoruz. Asla f-string ile
        # SQL'e gömme: kullanıcı marka yerine "x'; DROP TABLE ilanlar; --" yazarsa
        # o metin SQL olarak çalışır (SQL injection). Yer tutucu bunu engeller.
        {"marka": marka},
    )
    liste = sonuc.scalars().all()
    if not liste:
        # Boş liste dönmek yerine "böyle bir marka yok" demek daha açıklayıcı.
        raise HTTPException(status_code=404, detail=f"Marka bulunamadı: {marka}")
    return liste


@router.get("/ilanlar/rastgele", response_model=IlanOzeti)
def rastgele_ilan(marka: str | None = None, db: Connection = Depends(get_db)):
    """Rastgele bir ilan (oyunlar için).  İsteğe bağlı filtre: /ilanlar/rastgele?marka=BMW

    'marka' adreste {...} içinde olmadığı için bir SORGU (query) parametresi olur:
    adresin sonuna ?marka=BMW yazılır. '= None' varsayılanı onu isteğe bağlı yapar.
    """
    # WHERE (:marka IS NULL OR marka = :marka):
    #   marka verilmezse ilk koşul doğru → filtre yok; verilirse sadece o marka.
    #   Böylece iki ayrı SQL yazmak zorunda kalmıyoruz.
    satir = db.execute(
        text("""
            SELECT *
            FROM ilan_detay
            WHERE ilan_id >= 0 AND (CAST(:marka AS TEXT) IS NULL OR marka = :marka)
            ORDER BY random()
            LIMIT 1
        """),
        {"marka": marka},
    ).mappings().first()   # .mappings() → satırı {"marka": ..., "km": ...} gibi sözlük yapar
    if satir is None:
        raise HTTPException(status_code=404, detail="Bu filtreyle ilan bulunamadı")
    # Tüm sütunları döndürüyoruz; response_model=IlanOzeti sadece kartta olanları bırakır.
    return satir
