"""Seçilen modeli TÜM veriyle eğitip diske kaydeder → models/fiyat_modeli.joblib

Çalıştırma (proje kök klasöründen):
    .venv/bin/python src/egit.py

Neden notebook değil de ayrı bir betik?
  Notebook "araştırma" içindi: onlarca model denedik. Bu betik "üretim": tek bir modeli,
  her seferinde AYNI şekilde eğitir. Veri değişince (ör. arabam.com eklenince) tekrar çalıştırmak yeterli.

Neden test setini de eğitime katıyoruz?
  Test setinin işi bitti: modelin görmediği veride ~%7.4 hata yaptığını öğrendik.
  Artık o 1.335 ilanı dışarıda bırakmanın bir faydası yok; son model mümkün olan
  en çok veriden öğrensin. (Raporladığımız hata oranı CV/test sonucu olarak kalır.)
"""
import sys
import warnings
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
from sklearn.model_selection import KFold, cross_val_predict

sys.path.insert(0, str(Path(__file__).parent))
from ozellikler import KATEGORIK, SAYISAL, X_y, degerlendir, model_olustur, veri_oku  # noqa: E402

warnings.filterwarnings("ignore", category=UserWarning)

KOK = Path(__file__).resolve().parent.parent
MODEL_DOSYASI = KOK / "models" / "fiyat_modeli.joblib"


def main(yeni_veri=False):
    dosya = MODEL_DOSYASI
    if yeni_veri:
        from yukle_2026 import temiz_veri

        df = temiz_veri()
        referans_yil = 2026
        df["yas"] = referans_yil - df["yil"]
        df["tramer_var"] = df["tramer_var"].astype(int)
        kategorik = ["marka", "seri", "vites_tipi", "yakit_tipi", "kasa_tipi", "cekis", "model"]
        sayisal = ["yas", "km", "motor_hacmi", "motor_gucu", "degisen", "boyali", "tramer_var"]
        tarif = model_olustur(kategorik, sayisal, dict.fromkeys(["km", "degisen", "boyali", "tramer_var"], -1))
        X, y = df[kategorik + sayisal], np.log(df["fiyat"])
        dosya = dosya.with_name("fiyat_modeli_2026.joblib")
    else:
        df = veri_oku()
        X, y = X_y(df)
        referans_yil = int(df["ilan_tarihi"].max().year)
        kategorik, sayisal = KATEGORIK, SAYISAL
        tarif = model_olustur()
    print(f"{len(df)} ilan okundu.")

    # 1) Belirsizlik aralığı için: modelin GÖRMEDİĞİ ilanlardaki hatalarına bakıyoruz.
    #    cross_val_predict her ilanı, o ilanı eğitimde görmemiş bir modelle tahmin eder (5 kat).
    #    Hata = log(gerçek) − log(tahmin). Bu hataların %10 ve %90'lık dilimleri bize
    #    "tahminin genelde ne kadar altına/üstüne düşüyoruz"u söyler → %80'lik aralık.
    print("Çapraz doğrulama ile hatalar ölçülüyor (5 kat)...")
    katlar = KFold(n_splits=5, shuffle=True, random_state=42)
    oof_tahmin = cross_val_predict(tarif, X, y, cv=katlar)
    artik = y - oof_tahmin
    alt_carpan, ust_carpan = np.exp(np.quantile(artik, [0.10, 0.90]))
    kapsama = np.mean((y >= oof_tahmin + np.log(alt_carpan)) & (y <= oof_tahmin + np.log(ust_carpan)))
    cv = degerlendir(y, oof_tahmin)
    print(f"  CV medyan hata: %{cv['Medyan hata %']:.2f}, MAPE: %{cv['MAPE %']:.2f}")
    print(f"  %80 aralık: tahmin × {alt_carpan:.3f} … tahmin × {ust_carpan:.3f}  (kapsama: %{kapsama*100:.0f})")

    # 2) Son model: tüm veriyle.
    print("Son model tüm veriyle eğitiliyor...")
    model = tarif.fit(X, y)

    # 3) Modelin yanında API'nin ihtiyaç duyacağı her şeyi tek pakette saklıyoruz.
    #    API bu paketi açınca src/ klasörüne veya veritabanına ihtiyaç duymadan tahmin yapabilir.
    paket = {
        "model": model,
        "sayisal": sayisal,
        "kategorik": kategorik,
        # Yaşı neye göre hesaplayacağız? Verideki ilanlar 2025'ten → yaş = 2025 − yıl.
        "referans_yil": referans_yil,
        # Hangi marka+seri çiftlerini tanıyoruz? Tanımadığımız seri gelirse 404 vereceğiz:
        # model tanımadığı seri için de bir sayı üretir ama o sayı sadece tahmin değil, uydurma olur.
        "bilinen_seriler": sorted(set(zip(df["marka"], df["seri"]))),
        "aralik_carpanlari": (float(alt_carpan), float(ust_carpan)),
        # "Modele Karşı" oyunu için: her ilanın, O İLANI HİÇ GÖRMEMİŞ bir modelle yapılan tahmini.
        # Son model tüm ilanları eğitimde gördü (ezberledi); oyunda onu kullanmak modele
        # kopya vermek olurdu. Çapraz doğrulama tahminleri dürüst: ilan_id → TL.
        "oof_tahminler": {int(i): int(round(float(np.exp(t)), -3))
                          for i, t in zip(df["ilan_id"], oof_tahmin)},
        "bilgi": {
            "model": "LightGBM (23 yaprak, 2000 ağaç, km/parça monoton)",
            "egitim_tarihi": datetime.now().isoformat(timespec="seconds"),
            "ilan_sayisi": len(df),
            "cv_medyan_hata_yuzde": round(float(cv["Medyan hata %"]), 2),
            "cv_mape_yuzde": round(float(cv["MAPE %"]), 2),
        },
    }
    if yeni_veri:
        katalog = {}
        for (marka, seri), grup in df.groupby(["marka", "seri"]):
            katalog.setdefault(marka, {})[seri] = sorted(grup["model"].unique())
        paket["katalog"] = katalog
    dosya.parent.mkdir(exist_ok=True)
    joblib.dump(paket, dosya)
    print(f"Kaydedildi: {dosya.relative_to(KOK)} ({dosya.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--veri-2026", action="store_true", help="Nisan 2026 CSV dosyasıyla eğit")
    main(parser.parse_args().veri_2026)
