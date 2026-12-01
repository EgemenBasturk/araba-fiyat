"""Fiyat tahmini endpoint'i — TASLAK."""
from fastapi import APIRouter, HTTPException

from api.semalar import TahminCevabi, TahminIstegi

router = APIRouter(tags=["tahmin"])


@router.post("/tahmin", response_model=TahminCevabi)
def tahmin(istek: TahminIstegi):
    # TODO (sen yaz): Gelen araba özelliklerinden fiyat tahmini döndür.
    #   'istek' zaten doğrulanmış bir TahminIstegi nesnesi (istek.marka, istek.km, ...).
    #   Yanlış tipte/eksik alan gelirse FastAPI senin kodun çalışmadan 422 döner.
    #
    #   Adım 1 (ML modeli hazır olmadan, baseline): benzer ilanların medyanı.
    #     SQL fikri:
    #       SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY fiyat) AS orta,
    #              percentile_cont(0.1) WITHIN GROUP (ORDER BY fiyat) AS alt,
    #              percentile_cont(0.9) WITHIN GROUP (ORDER BY fiyat) AS ust
    #       FROM ilan_detay
    #       WHERE marka = :marka AND seri = :seri AND yil BETWEEN :yil - 2 AND :yil + 2;
    #     (db bağlantısı için imzaya  db: Connection = Depends(get_db)  ekle.)
    #
    #   Adım 2 (Aşama 2b'deki model hazır olunca): modeli uygulama açılırken BİR KEZ
    #     yükle (örn. joblib.load(...) modül seviyesinde), burada istek.model_dump()'tan
    #     bir pandas DataFrame yap, model.predict ile tahmin et. Hedef log(fiyat) ise
    #     sonucu np.exp ile TL'ye geri çevirmeyi unutma.
    #
    #   Dönüş:  return TahminCevabi(tahmin_fiyat=..., alt_sinir=..., ust_sinir=...)
    raise HTTPException(status_code=501, detail="Henüz yazılmadı — bu endpoint'i sen dolduracaksın.")
