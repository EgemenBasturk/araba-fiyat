"""Fiyat tahmini endpoint'i — artık gerçek ML modeli (LightGBM) kullanıyor.

Önceki sürüm SQL ile "benzer ilanların medyanı"na bakıyordu (sadece marka, seri, yıl).
Dışarıdan görünen kısım (adres, istek, cevap) AYNI kaldı → arayüzün değişmesi gerekmiyor.
Değişen tek şey içerisi: artık km, motor gücü, boya/değişen, hasar gibi alanlar da etkili.
"""
import numpy as np
from fastapi import APIRouter, Depends, HTTPException

from api.model import istekten_tablo, model_paketi
from api.semalar import ModelBilgisi, TahminCevabi, TahminIstegi

router = APIRouter(tags=["tahmin"])


@router.post("/tahmin", response_model=TahminCevabi)
def tahmin(istek: TahminIstegi, paket: dict = Depends(model_paketi)):
    # Depends(model_paketi): FastAPI bu fonksiyonu çağırıp sonucu 'paket'e koyar.
    # lru_cache sayesinde bu her istekte diskten okumak değil, hafızadaki nesneyi almak demek.

    # Model tanımadığı bir seri için de bir sayı üretir (kategoriyi "bilinmiyor" sayar),
    # ama o sayı uydurma olur. Dürüst olan: "bu aracı tanımıyorum" demek.
    if (istek.marka, istek.seri) not in paket["bilinen_seriler"]:
        raise HTTPException(
            status_code=404,
            detail=f"{istek.marka} {istek.seri} eğitim verisinde yok, tahmin yapılamıyor",
        )

    tablo = istekten_tablo(istek, paket)
    log_tahmin = paket["model"].predict(tablo)[0]
    fiyat = float(np.exp(log_tahmin))      # model log(fiyat) öğrendi → exp ile TL'ye dönüyoruz

    # Aralık: egit.py'de modelin görmediği ilanlardaki hatalarından ölçüldü (%80 kapsama).
    alt_carpan, ust_carpan = paket["aralik_carpanlari"]
    return TahminCevabi(
        tahmin_fiyat=int(round(fiyat, -3)),    # 734.512 TL gibi sahte bir hassasiyet yerine 735.000
        alt_sinir=int(round(fiyat * alt_carpan, -3)),
        ust_sinir=int(round(fiyat * ust_carpan, -3)),
    )


@router.get("/tahmin/model", response_model=ModelBilgisi)
def model_bilgisi(paket: dict = Depends(model_paketi)):
    """Şu an hangi model çalışıyor, ne zaman eğitildi, ne kadar isabetli?"""
    return paket["bilgi"]
