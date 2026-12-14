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
    return pd.read_sql("SELECT * FROM ilan_detay WHERE ilan_id >= 0", create_engine(VERITABANI))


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


# Monoton kısıtlar (03_iyilestirme.ipynb, bölüm 4): bu sütunlar ARTINCA tahmin ASLA artmasın (-1).
# Kısıtsız model ilanların ~%30'unda "boyalı parça / km arttı, fiyat da arttı" diyordu (gürültü).
# YAŞA KISIT YOK: klasik araçlar 30 yaşından sonra değer kazanıyor, bu gerçek bir örüntü.
MONOTON = {"km": -1, "degisen_parca": -1, "boyali_parca": -1, "lokal_boyali_parca": -1}

# Hiperparametreler (03_iyilestirme.ipynb, bölüm 5): RandomizedSearchCV ile 40 ayar arasından,
# okunaklı olsun diye yuvarlanmış hâlleri. CV %7.11, test %7.17 (eski ayarlar: %7.23 / %7.44).
AYARLAR = dict(
    num_leaves=23, learning_rate=0.02, n_estimators=2000, min_child_samples=36,
    subsample=0.76, subsample_freq=1, colsample_bytree=0.76, reg_lambda=5.8,
)


def model_olustur(kategorik=KATEGORIK, sayisal=SAYISAL, monoton=MONOTON):
    """Seçilen model: LightGBM + monoton kısıtlar + aranan ayarlar (bkz. 02 ve 03 notebook'ları).
    egit.py bu tarifi kullanır.

    Kategorikler ColumnTransformer'da BAŞA konuyor → çıktıda indeksleri hep 0..7 olur,
    LightGBM'e 'bunlar kategorik' diyebilmek için bu sabit indekslere ihtiyacımız var.
    Aynı sıra monotone_constraints listesi için de önemli: her sütuna bir sayı, ÇIKTI sırasıyla.
    Sayısallar olduğu gibi geçer: LightGBM boşları (NaN) kendisi işliyor, imputer gerekmez."""
    from lightgbm import LGBMRegressor
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OrdinalEncoder

    hazirlik = ColumnTransformer([
        ("kat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), kategorik),
        ("say", "passthrough", sayisal),
    ])
    model = LGBMRegressor(
        **AYARLAR,
        categorical_feature=list(range(len(kategorik))),
        monotone_constraints=[0] * len(kategorik) + [monoton.get(s, 0) for s in sayisal],
        verbose=-1, random_state=42,
    )
    return Pipeline([("hazirlik", hazirlik), ("model", model)])
