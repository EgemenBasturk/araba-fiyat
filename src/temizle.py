"""
Ham Kaggle verisini (data/raw/car_prices_tr.csv) temizleyip
data/clean/arabalar.csv dosyasına yazar.

Çalıştırma:  python3 src/temizle.py

Kural: ham dosyaya ASLA dokunmayız. Temizlemede hata yaparsak
bu script'i düzeltip baştan çalıştırırız.
"""

import re
from pathlib import Path

import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parent.parent
HAM = KOK / "data" / "raw" / "car_prices_tr.csv"
TEMIZ = KOK / "data" / "clean" / "arabalar.csv"


def rapor(adim: str, df: pd.DataFrame) -> None:
    """Her adımdan sonra kaç satır kaldığını yazar; neyin ne kadar veri sildiğini görürüz."""
    print(f"  {adim:<55} {len(df):>5} satır")


# ---------------------------------------------------------------------------
# Yardımcı dönüştürücüler
# ---------------------------------------------------------------------------

def tr_sayi(metin) -> float:
    """'1.169.000 TL' veya '120.000 km' -> 1169000.0 / 120000.0
    Türkçede nokta binlik ayırıcıdır, o yüzden önce noktaları siliyoruz."""
    if pd.isna(metin):
        return np.nan
    rakamlar = re.sub(r"[^\d]", "", str(metin))
    return float(rakamlar) if rakamlar else np.nan


def aralik_orta_nokta(metin) -> float:
    """Motor hacmi/gücü üç biçimde gelebiliyor:
        '1598 cc'            -> 1598        (tam değer)
        '1401 - 1600 cm3'    -> 1500.5      (aralık -> orta nokta)
        "1200 cm3' e kadar"  -> 1200 * 0.9  (üst sınır -> biraz altı)
    Orta nokta bir tahmin; gerçek değer aralığın herhangi bir yerinde olabilir.
    Bu bilgi kaybını modele 'aralik_mi' sütunuyla ayrıca söyleyeceğiz."""
    if pd.isna(metin):
        return np.nan
    sayilar = [float(s) for s in re.findall(r"\d+", str(metin))]
    if not sayilar:
        return np.nan
    if "kadar" in str(metin):
        return sayilar[0] * 0.9
    if len(sayilar) >= 2:
        return (sayilar[0] + sayilar[1]) / 2
    return sayilar[0]


def aralik_mi(metin) -> bool:
    return isinstance(metin, str) and ("-" in metin or "kadar" in metin)


def hasar_coz(metin) -> tuple[str, float]:
    """602 farklı yazımı 5 kategoriye indiriyoruz:
        NaN                                  -> 'bilinmiyor'  (satıcı hiç yazmamış)
        'tutarı yok' / 'Tramer tutarı yok'   -> 'yok'
        '...tutarı belirtilmemiş'            -> 'belirtilmemis'
        '75.000' / 'Tramer 75.000 TL'        -> 'var' + tutar
        'Bu araç ağır hasar kay...dır.'      -> 'agir_hasar'
    'bilinmiyor' ile 'yok'u karıştırmamak önemli: boş bırakılmış bir
    alan "hasarsız" demek değildir."""
    if pd.isna(metin):
        return "bilinmiyor", np.nan
    m = str(metin).lower()
    if "ağır hasar" in m:
        return "agir_hasar", np.nan
    if "belirtilmemiş" in m:
        return "belirtilmemis", np.nan
    if "yok" in m:
        return "yok", 0.0
    tutar = tr_sayi(m)
    if not np.isnan(tutar):
        return "var", tutar
    return "bilinmiyor", np.nan


AYLAR = {"Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6,
         "Temmuz": 7, "Ağustos": 8, "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12}


def tr_tarih(metin):
    """'07 Nisan 2025' -> 2025-04-07. pandas Türkçe ay adlarını bilmediği için elle."""
    gun, ay, yil = str(metin).split()
    return pd.Timestamp(int(yil), AYLAR[ay], int(gun))


# ---------------------------------------------------------------------------
# Ana akış
# ---------------------------------------------------------------------------

def temizle() -> pd.DataFrame:
    ham = pd.read_csv(HAM)
    print("Temizleme adımları:")
    rapor("0. Ham veri", ham)

    # 1) Yer değiştirmiş sütunlar: 'kilometre(Km)' içinde yıl, 'yıl' içinde km var.
    #    Bunu value_counts ile fark ettik: 'kilometre' 1976-2025 arası, 'yıl' '120.000 km'.
    df = ham.rename(columns={"kilometre(Km)": "yil_ham", "yıl": "km_ham"})

    # 2) Bir satırda (Renault Zoe) sütunlar bir kez daha kaymış: km yerine 'Otomatik'.
    #    Tek satır için özel kural yazmaya değmez, çıkarıyoruz.
    df = df[df["km_ham"].astype(str).str.endswith(" km")]
    rapor("1-2. Kaymış satır çıkarıldı", df)

    # 3) Kiralık araç ilanı: fiyat kira bedeli, satış fiyatı değil.
    df = df[~df["ilanBasligi"].str.contains("kiralık|kiralik", case=False, na=False)]
    rapor("3. Kiralık ilanlar çıkarıldı", df)

    # 4) Yeni, temiz tabloyu kuruyoruz. Sütun adları SQL'e uygun olsun:
    #    küçük harf, Türkçe karakter ve parantez yok.
    temiz = pd.DataFrame({
        "ilan_id": df["ilanID"],
        "ilan_tarihi": df["ilanTarihi"].map(tr_tarih),
        "il": df["il"],
        "marka": df["marka"].str.strip(),
        "seri": df["seri"].str.strip(),
        "model": df["model"].str.strip(),
        "yil": df["yil_ham"].astype(int),
        "km": df["km_ham"].map(tr_sayi),
        "vites": df["vitesTipi"],
        "yakit": df["yakitTuru"],
        "kasa_tipi": df["kasaTipi"],
        "renk": df["renk"],
        "motor_hacmi": df["motorHacmi(Cc)"].map(aralik_orta_nokta),
        "motor_hacmi_aralik": df["motorHacmi(Cc)"].map(aralik_mi),
        "motor_gucu": df["motorGucu(HP)"].map(aralik_orta_nokta),
        "motor_gucu_aralik": df["motorGucu(HP)"].map(aralik_mi),
        "cekis": df["cekisTipi"],
        "satici_turu": df["saticiTuru"],
        "takas": df["takasUygunluk"].map({"Takasa Uygun": True, "Takasa Uygun Değil": False}),
        "orijinal_parca": df["orjinal_parça_sayısı"],
        "lokal_boyali_parca": df["lokal_boyalı_parça_sayısı"],
        "boyali_parca": df["boyalı_parça_sayısı"],
        "degisen_parca": df["değişen_parça_sayısı"],
        "belirtilmemis_parca": df["durumu_belirtilmemiş_parça_sayısı"],
        "fiyat": df["fiyat(TRY)"].map(tr_sayi),
    })

    # 5) Hasar sütununu iki sütuna ayırıyoruz: kategori + tramer tutarı.
    hasar = df["hasarGecmisi"].map(hasar_coz)
    temiz["hasar_durumu"] = [h[0] for h in hasar]
    temiz["tramer_tutari"] = [h[1] for h in hasar]

    # 6) Bilerek ATTIĞIMIZ sütunlar ve nedenleri:
    #    - ilanBasligi : serbest metin; satıcı reklamı ("BOYASIZ!!!"), bilgisi zaten başka sütunlarda
    #    - adres       : mahalle seviyesinde konum; gereksiz ve kişisel veriye yakın
    #    - aracVergisi : %71 boş
    #    - boyaParcaDurumu : uzun metin; sayıları zaten parça sütunlarında var
    rapor("4-6. Sütunlar dönüştürüldü", temiz)

    # 7) Mantıksız değerler. Silmeden önce sayısını yazdırıyoruz ki
    #    yanlışlıkla çok veri silersek fark edelim.
    yeni_yil = temiz["ilan_tarihi"].dt.year.max()
    temiz["yas"] = yeni_yil - temiz["yil"]          # model için 'yıl'dan daha anlamlı
    temiz = temiz[temiz["fiyat"] > 0]
    temiz = temiz[temiz["km"] < 2_000_000]          # 2 milyon km üstü yazım hatasıdır
    rapor("7. Mantıksız fiyat/km çıkarıldı", temiz)

    # 8) EDA'da bulundu: tramer tutarı aracın fiyatından büyük olamaz
    #    (620 bin TL'lik Ford'da 23,7 milyon tramer). İlan sağlam, sadece
    #    tutar hatalı -> satırı silmek yerine tutarı boş yapıyoruz.
    hatali = temiz["tramer_tutari"] > temiz["fiyat"]
    temiz.loc[hatali, "tramer_tutari"] = np.nan
    print(f"  8. Fiyattan büyük tramer tutarı boşaltıldı: {hatali.sum()} ilan")

    return temiz.reset_index(drop=True)


if __name__ == "__main__":
    temiz = temizle()
    TEMIZ.parent.mkdir(parents=True, exist_ok=True)
    temiz.to_csv(TEMIZ, index=False)
    print(f"\nKaydedildi: {TEMIZ.relative_to(KOK)}  ({temiz.shape[0]} satır, {temiz.shape[1]} sütun)")
    print("\nEksik değer sayıları (0 olmayanlar):")
    eksik = temiz.isna().sum()
    print(eksik[eksik > 0].to_string())
    print("\nHasar durumu dağılımı:")
    print(temiz["hasar_durumu"].value_counts().to_string())
