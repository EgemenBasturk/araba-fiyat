# Araba Fiyat Tahmini + Oyunlar — Plan

## Amaç
- ML bilgisini pekiştirmek (adım adım, anlatarak), veritabanı pratiği, FastAPI'yi kurcalamak.
- 1) Araç özelliklerinden fiyat tahmini  2) Oyunlar.
- Uygulama adı "sahibinden" olmayacak, kendi adı olacak.

## Kararlar (2026-11-28)
- Veri: sadece Kaggle (sahibinden scraping YOK — kullanım şartları yasaklıyor).
  - Aday 1: Car Prices Turkey (omrfrk125) — 2025, boyalı/değişen parça sayısı, hasar geçmişi
    https://www.kaggle.com/datasets/omrfrk125/car-prices-turkey
  - Aday 2: arabam.com Car Listings (omerdasc) — 2.450 ilan, boya-değişen, ağır hasar
    https://www.kaggle.com/datasets/omerdasc/arabam-com-veri-seti
- Veritabanı: PostgreSQL (derste SQL Server var ama Mac'te zahmetli; SQL farkları küçük).
- Backend: FastAPI (Python) — kullanıcı kendisi kurcalamak istiyor, ona yaptırarak ilerle.
- Arayüz: React + Vite (web, telefonda da açılır).
- ML: kullanıcı konuları biliyor; her adımı anlatarak yap.

## Mimari
CSV → PostgreSQL ⇄ FastAPI ⇄ React
           └→ ML modeli (scikit-learn / LightGBM) → FastAPI

## Veritabanı taslağı
- markalar(id, ad)
- modeller(id, marka_id, ad, kasa_tipi)
- ilanlar(id, model_id, yil, km, yakit, vites, boyali_parca, degisen_parca, hasar, fiyat)
- tahminler(id, girilen_ozellikler, tahmin_fiyat, model_versiyonu, tarih)
- oyuncular(id, kullanici_adi)
- oyun_turlari(id, oyuncu_id, oyun_tipi, ilan_id, cevap, puan, tarih)

## ML yol haritası
1. EDA (dağılım, eksik veri, aykırı ilanlar)
2. Özellik mühendisliği (yaş, boya/değişen, kategorik kodlama)
3. Baseline (model ortalaması)
4. Lineer regresyon  5. Ridge/Lasso  6. Ağaç → Random Forest  7. LightGBM
8. Değerlendirme: MAE, MAPE, çapraz doğrulama, log(fiyat)
→ Sonunda karşılaştırma tablosu.

## Oyunlar
1. Fiyatı Tahmin Et (yakınlığa göre puan)
2. Yüksek mi Düşük mü (seri)
3. Modele Karşı (sen vs ML modeli)

## Aşamalar (Herdr)
| # | İş | Kim |
|---|----|-----|
| 0 | Veri indir, incele, temizle | lider + kullanıcı |
| 1 | DB şeması + yükleme | lider + kullanıcı |
| 2 | ML modelleri | lider + kullanıcı (paralelde agent: API iskeleti) |
| 3 | Tahmin API + sayfa | 2 agent paralel, lider birleştirir; FastAPI'de kullanıcı da kurcalar |
| 4 | Oyunlar | oyun başına 1 agent |
| 5 | Liderlik tablosu, cila | 1-2 agent |

## Durum
- [x] PostgreSQL 18 kuruldu (brew), servis çalışıyor, `araba_fiyat` veritabanı oluşturuldu
- [x] Veri: data/raw/car_prices_tr.csv (6.675 ilan, 28 sütun, Nisan 2025)
- [x] Aşama 0: temizleme (src/temizle.py) → data/clean/arabalar.csv (6.671 satır, 28 sütun)
  - EDA'da bakılacak: tramer_tutari max 23,7M (yazım hatası?), km=0 ilanlar, 38,5M TL lüks araçlar
- [x] Aşama 1: DB şeması (sql/01_sema.sql) + yükleme (src/yukle.py, .venv). 39 marka, 213 seri, 1673 model, 81 il, 6671 ilan. VIEW: ilan_detay
- [x] Aşama 2a: EDA (notebooks/01_eda.ipynb, kernel "Python (araba-fiyat)"). Kararlar:
  hedef=log(fiyat); model adı yerine marka+seri+motor; eksikler "bilinmiyor"+bayrak;
  değişen parça etkisi yaşa bağlı (etkileşim) → ağaç modelleri; tramer>fiyat 2 ilan boşaltıldı
- [ ] Aşama 2b: ML modelleri (baseline → lineer → ridge → RF → LightGBM) + paralelde FastAPI iskelet agent'ı
  Bulunan sorunlar (çözüldü):
  - "kilometre(Km)" ve "yıl" sütunları yer değiştirmiş
  - fiyat/km yazı ("1.169.000 TL") → sayı
  - motor hacmi/gücü bazen tam değer, bazen aralık → orta nokta
  - hasarGecmisi 602 farklı yazım, %54 boş → kategorilere indir
  - renk/vergi/takas çok boş
  - parça sayılarında "belirtilmemiş" ≠ temiz
