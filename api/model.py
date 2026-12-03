"""Eğitilmiş modeli yükleyen ve API isteğini modelin anlayacağı tabloya çeviren kod.

Model dosyası src/egit.py ile üretilir:  .venv/bin/python src/egit.py
"""
from functools import lru_cache
from pathlib import Path

import pandas as pd

from api.semalar import TahminIstegi

MODEL_DOSYASI = Path(__file__).resolve().parent.parent / "models" / "fiyat_modeli.joblib"


@lru_cache(maxsize=1)
def model_paketi() -> dict:
    """Model paketini diskten BİR KEZ yükler.

    lru_cache: fonksiyon ilk çağrıldığında sonucu hafızada tutar; sonraki her çağrıda
    diski okumadan aynı nesneyi döndürür. Böylece her /tahmin isteğinde 0.8 MB'lık dosyayı
    yeniden açmıyoruz (yükleme ~4 ms, tahmin ~3 ms — her seferinde yüklemek işi ikiye katlardı).
    """
    import joblib  # sadece model gerektiğinde içe aktar

    if not MODEL_DOSYASI.exists():
        raise RuntimeError(f"Model dosyası yok: {MODEL_DOSYASI}. Önce: .venv/bin/python src/egit.py")
    return joblib.load(MODEL_DOSYASI)


def istekten_tablo(istek: TahminIstegi, paket: dict) -> pd.DataFrame:
    """API isteğini, modelin eğitimde gördüğü sütunlarla AYNI biçimde tek satırlık tabloya çevirir.

    En kritik nokta burası: eğitimde 'yas' vardı, istekte 'yil' var → aynı formülle çeviriyoruz.
    Eğitimdeki hazırlık ile buradaki hazırlık farklı olursa model sessizce saçmalar
    (hata vermez, sadece yanlış sayı söyler). Buna 'training-serving skew' denir.
    """
    satir = {
        # Eğitimde yas = ilan yılı (2025) − yil idi. 2026 model araç gelirse -1 yerine 0 diyoruz.
        "yas": max(paket["referans_yil"] - istek.yil, 0),
        "km": istek.km,
        "motor_hacmi": istek.motor_hacmi,          # None → NaN: LightGBM boşları kendisi işliyor
        "motor_gucu": istek.motor_gucu,
        "boyali_parca": istek.boyali_parca,
        "degisen_parca": istek.degisen_parca,
        # İstekte olmayan alanlar: kullanıcı boyalı/değişeni söylediyse gerisi orijinal sayılır.
        "lokal_boyali_parca": 0,
        "belirtilmemis_parca": 0,
        "marka": istek.marka,
        "seri": istek.seri,
        "vites": istek.vites,
        "yakit": istek.yakit,
        "kasa_tipi": istek.kasa_tipi or "bilinmiyor",
        # Eğitimde de boş olanlar "bilinmiyor" yapılmıştı (ozellikler.X_y) → aynı değeri veriyoruz.
        "cekis": "bilinmiyor",
        "satici_turu": "bilinmiyor",
        "hasar_durumu": istek.hasar_durumu,
    }
    tablo = pd.DataFrame([satir])[paket["sayisal"] + paket["kategorik"]]   # sütun sırası eğitimdeki gibi
    tablo[paket["sayisal"]] = tablo[paket["sayisal"]].astype(float)         # None → NaN
    return tablo
