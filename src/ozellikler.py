"""
Veriyi veritabanından okuyup modele hazır hale getiren ortak kodlar.
Hem notebook'lar hem de ileride API aynı fonksiyonları kullansın diye ayrı dosyada:
eğitimde ve tahminde özelliklerin FARKLI hazırlanması en sık yapılan ML hatalarından biridir.
"""

import numpy as np
import pandas as pd
from sqlalchemy import create_engine

VERITABANI = "postgresql+psycopg://localhost/araba_fiyat"

# Modelin göreceği sütunlar (EDA kararlarına göre: 'model' adı YOK, marka+seri var)
SAYISAL = [
    "yas", "km", "motor_hacmi", "motor_gucu",
    "lokal_boyali_parca", "boyali_parca", "degisen_parca", "belirtilmemis_parca",
]
KATEGORIK = [
    "marka", "seri", "vites", "yakit", "kasa_tipi", "cekis", "satici_turu", "hasar_durumu",
]
HEDEF = "fiyat"


def veri_oku() -> pd.DataFrame:
    return pd.read_sql("SELECT * FROM ilan_detay", create_engine(VERITABANI))


def X_y(df: pd.DataFrame):
    """Özellik tablosu (X) ve hedef (y = log fiyat).
    Kategorik boşlar 'bilinmiyor' olur; sayısal boşlar modele göre sonra doldurulur."""
    X = df[SAYISAL + KATEGORIK].copy()
    X[KATEGORIK] = X[KATEGORIK].fillna("bilinmiyor")
    y = np.log(df[HEDEF])
    return X, y


def degerlendir(y_gercek_log, y_tahmin_log) -> dict:
    """Modelleri hep aynı ölçütlerle karşılaştırmak için.
    Model log ölçekte tahmin eder; ölçütleri TL'ye geri çevirip hesaplıyoruz ki anlamlı olsun."""
    gercek = np.exp(y_gercek_log)
    tahmin = np.exp(y_tahmin_log)
    hata = np.abs(gercek - tahmin)
    yuzde = hata / gercek * 100
    ss_res = np.sum((y_gercek_log - y_tahmin_log) ** 2)
    ss_tot = np.sum((y_gercek_log - np.mean(y_gercek_log)) ** 2)
    return {
        "MAE (TL)": hata.mean(),              # ortalama kaç TL yanılıyor
        "Medyan hata %": np.median(yuzde),    # tipik bir ilanda yüzde kaç yanılıyor
        "MAPE %": yuzde.mean(),               # ortalama yüzde hata (aykırılara duyarlı)
        "R² (log)": 1 - ss_res / ss_tot,      # log fiyattaki değişimin ne kadarını açıklıyor
    }


def model_olustur():
    """Seçilen model (02_modeller.ipynb, Adım 5): LightGBM, 7 yaprak, 1000 ağaç, lr 0.05.
    egit.py bu tarifi kullanır; notebook'ta aynı ayarları denemiştik (CV medyan hata ~%7.2).

    Kategorikler ColumnTransformer'da BAŞA konuyor → çıktıda indeksleri hep 0..7 olur,
    LightGBM'e 'bunlar kategorik' diyebilmek için bu sabit indekslere ihtiyacımız var.
    Sayısallar olduğu gibi geçer: LightGBM boşları (NaN) kendisi işliyor, imputer gerekmez."""
    from lightgbm import LGBMRegressor
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OrdinalEncoder

    hazirlik = ColumnTransformer([
        ("kat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), KATEGORIK),
        ("say", "passthrough", SAYISAL),
    ])
    model = LGBMRegressor(
        num_leaves=7, n_estimators=1000, learning_rate=0.05,
        categorical_feature=list(range(len(KATEGORIK))),
        verbose=-1, random_state=42,
    )
    return Pipeline([("hazirlik", hazirlik), ("model", model)])
