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
| 6 | İkinci veri kaynağı: arabam.com (aşağıya bak) | 1 agent (ayrı worktree) |

## Aşama 6 — İkinci veri kaynağı: arabam.com (PLAN, henüz başlanmadı)
Ön koşul: Adım 4-5, egit.py ve /tahmin'in modelle çalışması bitmiş olsun.
1. **Önce izin kontrolü:** arabam.com/robots.txt + kullanım koşulları (otomatik veri toplama yasak mı?).
   - Açıkça yasak → scraper YOK, B planı: Kaggle'daki hazır arabam veri setleri
     (omerdasc 2.450 ilan, mehmettanriverdi).
   - Belirsiz → çok küçük, nazik, sadece eğitim amaçlı, kişisel veri yok; ya da B planı.
   - İzin var → devam.
2. **Scraper kuralları:** robots.txt'ye uy; istekler arası birkaç sn bekle; CAPTCHA/proxy/engel aşma YOK
   (engellenirsek dur); sadece araç özellikleri + fiyat (satıcı adı/telefon/adres YOK); birkaç bin ilan, tek sefer.
3. **Yapı:** src/scraper/indir.py (ham HTML diske) → ayristir.py (JSON-LD varsa onu kullan) →
   normalize.py (boya-değişen → parça sayıları, seri adı eşleştirme).
4. **DB:** sql/02_kaynak_ekle.sql → ilanlar.kaynak ('kaggle_sahibinden' / 'arabam') — migration pratiği.
5. **ML deneyleri:** sahibinden'de eğit → arabam'da test (genelleme); Nisan 2025 → Aralık 2026 fiyat kayması
   (data drift / enflasyon; ilan tarihi özelliği, enflasyon düzeltmesi, yeni veriyle eğitim karşılaştırması);
   iki kaynağı birleştirmek hatayı düşürüyor mu?; oyunlar için güncel fiyatlar.

## Durum
- [x] PostgreSQL 18 kuruldu (brew), servis çalışıyor, `araba_fiyat` veritabanı oluşturuldu
- [x] Veri: data/raw/car_prices_tr.csv (6.675 ilan, 28 sütun, Nisan 2025)
- [x] Aşama 0: temizleme (src/temizle.py) → data/clean/arabalar.csv (6.671 satır, 28 sütun)
  - EDA'da bakılacak: tramer_tutari max 23,7M (yazım hatası?), km=0 ilanlar, 38,5M TL lüks araçlar
- [x] Aşama 1: DB şeması (sql/01_sema.sql) + yükleme (src/yukle.py, .venv). 39 marka, 213 seri, 1673 model, 81 il, 6671 ilan. VIEW: ilan_detay
- [x] Aşama 2a: EDA (notebooks/01_eda.ipynb, kernel "Python (araba-fiyat)"). Kararlar:
  hedef=log(fiyat); model adı yerine marka+seri+motor; eksikler "bilinmiyor"+bayrak;
  değişen parça etkisi yaşa bağlı (etkileşim) → ağaç modelleri; tramer>fiyat 2 ilan boşaltıldı
- [x] FastAPI iskeleti (agent, main'e merge edildi): api/, tests/ (7 test). /saglik çalışıyor;
  /markalar, /markalar/{marka}/seriler, /ilanlar/rastgele(?marka=), POST /tahmin YAZILDI (kullanıcı
  istedi, Claude yazdı + anlattı). /tahmin şimdilik SQL baseline (seri ±yıl medyanı, p10–p90) →
  ML modeli hazır olunca içi model.predict olacak. 11 test geçiyor.
  Çalıştırma: .venv/bin/uvicorn api.main:app --reload → http://127.0.0.1:8000/docs
- [ ] Aşama 2b: ML (notebooks/02_modeller.ipynb, src/ozellikler.py)
  - [x] Adım 1 baseline: seri+yaş grubu medyanı → medyan hata %12, R²(log) 0.835 (çıta)
  - [x] Adım 2 lineer (Pipeline+OneHot+Imputer): medyan %11.9, MAPE 16.0, R² 0.893; ek özellikler
        (yas², yas×değişen, log km) işe yaramadı. Şüpheli: yeni yıl + çok km ilanlar (yıl hatası?)
  - [x] Adım 3 (hücreler eklendi, KULLANICI çalıştıracak): 5-kat CV; ölçeksiz lineer sayısal
        kararsızlık (rank 241/284, cond 7e24) → ölçekleme ile %12 → %8.7; Ridge α=1 seçildi
        → test medyan %8.8, MAPE 12.6, R² 0.923; Lasso α=0.001 → 45/284 özellik, %10.2
  - [x] Adım 4 (hücreler eklendi, KULLANICI çalıştıracak): tek ağaç aşırı öğreniyor (sınırsız: eğitim %0,
        CV %12.2; en iyi yaprak≥10 → %11.5). Random Forest (300 ağaç, max_features=0.5, OrdinalEncoder)
        → CV %8.07, test medyan %7.7, MAPE 11.6, R² 0.930 → şimdiki en iyi. Taycan düzeldi, Tesla kötüleşti.
  - [x] Adım 5 (hücreler eklendi, KULLANICI çalıştıracak): LightGBM (num_leaves=7, 1000 ağaç, lr 0.05,
        native kategorik, imputer yok) → CV %7.23, test medyan %7.4, MAPE 11.0, R² 0.936, MAE 104 bin.
        SEÇİLEN MODEL. Erken durdurma 789. ağaçta. Kategori=sayı yapınca %7.66.
        Not: lightgbm 4.7'de eval_set deprecated ama eval_X/eval_y liste ile hata veriyor → eval_set + uyarı filtresi.
        Tüm modellerin en kötüleri aynı ilanlar (klasik, Tesla, şüpheli yıl) → oyunlarda şüpheli ilanları ele.
  - [x] src/egit.py: tüm veriyle eğitir → models/fiyat_modeli.joblib (gitignore'da, yeniden üretilir).
        Paket: model + sütunlar + referans_yil (2025) + bilinen (marka, seri) çiftleri + %80 aralık
        çarpanları (OOF artıkların p10/p90: ×0.856…×1.167, kapsama %80) + bilgi (CV medyan %7.42).
        Ortak tarif: ozellikler.model_olustur().
  - [x] API: /tahmin artık LightGBM (api/model.py: lru_cache ile tek yükleme, lifespan'da ısıtma,
        istekten_tablo = eğitimle aynı hazırlık). Tanınmayan marka+seri → 404. GET /tahmin/model.
        İstekte olmayan alanlar: cekis/satici_turu="bilinmiyor", lokal/belirtilmemiş parça=0. 17 test geçiyor.
        Not: ağır hasar etkisi zayıf (~-%4, sadece 48 örnek); motor bilgisi boşken tahmin yükseliyor.
- [x] Aşama 3a arayüz iskeleti (agent t2k, dal arayuz-iskelet → main'e ff merge): frontend/ Vite + React 19
      (düz JS) + react-router-dom. src/api.js (tüm çağrılar, ApiHatasi.durum), bicim.js, bilesenler/,
      sayfalar/AnaSayfa.jsx (KARTLAR dizisi: oyun eklenince yol ver, "yakında"yı kaldır), sayfalar/Tahmin.jsx.
      Çalıştırma: cd frontend && npm run dev → http://localhost:5173. CORS'a 127.0.0.1:5173 eklendi.
- [x] Oyun DB: sql/02_oyun.sql — oyuncular 1-N oyunlar(oyun_tipi burada, 3NF) 1-N oyun_turlari.
      Yüksek-düşük için ilan_id_2 + secilen_ilan_id; tahmin_fiyat, model_tahmini. Satır içi kurallar CHECK,
      oyun tipine bağlı kurallar TRIGGER (tur_kontrol). Toplam puan saklanmıyor: VIEW oyun_skorlari +
      liderlik (RANK() OVER PARTITION BY oyun_tipi, sadece bitmiş oyunlar). ilanlar FK'ları CASCADE'siz →
      yukle.py TRUNCATE artık hata verir (bilerek); 01_sema.sql oyun tablolarını da siler.
- [x] Oyun API'leri (api/routers/oyunlar.py, api/puanlama.py): POST /oyuncular (UPSERT, şifresiz),
      POST /oyunlar (201), GET /oyunlar/{id}/soru (kartlar FİYATSIZ: IlanKarti; sorulmuş ilan tekrar gelmez;
      OYUNA_UYGUN filtre: yil>=1995, km<=60k*yaş, 100k–20M TL), POST /oyunlar/{id}/turlar (tek transaction:
      FOR UPDATE kilit → gerçek fiyat DB'den → puan sunucuda → INSERT (trigger denetler) → bitiş → toplam VIEW'dan),
      POST /oyunlar/{id}/bitir, GET /oyunlar/{id}, GET /liderlik?oyun_tipi&limit. get_db_yazma = engine.begin().
      Kurallar: fiyat puanı 100·(1−hata/0.5) taban 0; 10 soru; yüksek-düşük doğru=10 puan, ilk yanlışta biter,
      fiyatlar ≥%15 farklı. Modele Karşı: model tahmini = OOF (egit.py paketinde oof_tahminler; son model
      ilanları ezberlediği için). 26 test (tests/test_oyunlar.py geçici oyuncu oluşturup siler).
- [x] Oyun sayfaları: önce lider ortak temeli main'e koydu (12f4d38: api.js oyun çağrıları, oyuncu.js +
      OyuncuGerekli (localStorage, şifresiz), IlanKarti, LiderlikTablosu, /liderlik, yer tutucular, yönlendirme);
      sonra 3 agent paralel, her biri SADECE kendi sayfa dosyası + .css (ft-/yd-/mk- önek) → çakışmasız merge.
      FiyatTahminOyunu (t2p), YuksekDusukOyunu (t2q, rekor localStorage), ModeleKarsiOyunu (t2r, 3'lü eksen,
      modele-karsi/ alt bileşenler). Agent'lar backend kapalı olduğu için tarayıcı/curl testi YAPAMADI.
- [x] Kullanıcı 3 oyunu tarayıcıda denedi: çalışıyor. Agent'lar kapatıldı, worktree/dallar silindi.
- [x] Yarım oyun temizliği: sql/03_temizlik.sql → FUNCTION yarim_oyunlari_kapat(esik='1 hour'):
      turu olmayan eski oyunları SİLER, turu olanları son tur zamanıyla BİTİRİR; (bitirilen, silinen) döner.
      scripts/temizlik.sh (tam yollarla, logs/temizlik.log'a yazar) + macOS cron her 15 dk (pg_cron kurulu değil).
      4 senaryo transaction içinde test edildi.
  Bulunan sorunlar (çözüldü):
  - "kilometre(Km)" ve "yıl" sütunları yer değiştirmiş
  - fiyat/km yazı ("1.169.000 TL") → sayı
  - motor hacmi/gücü bazen tam değer, bazen aralık → orta nokta
  - hasarGecmisi 602 farklı yazım, %54 boş → kategorilere indir
  - renk/vergi/takas çok boş
  - parça sayılarında "belirtilmemiş" ≠ temiz

## Model iyileştirme (notebooks/03_iyilestirme.ipynb — KULLANICI çalıştıracak)
- Km/yıl>60k temizliği UYGULANMADI: 9 ilandan 7'si gerçek taksi (Albea, Symbol, Elantra...), sadece 2025 Fiesta / 2024 Megane şüpheli.
- Yeni sütunlar (tramer, km/yıl, il, renk, takas, model adı, aralık bayrakları): hepsi std içinde → model verinin sınırında.
- Monoton kısıt: yaş dahil → %7.71 (klasikler!). km + parçalar → %7.32, ihlal %30/%31 → %0.
- RandomizedSearchCV (40 ayar, n_jobs=-1 ~25 sn) → kısıtlı + {num_leaves 23, lr 0.02, n_estimators 2034,
  min_child_samples 36, subsample 0.76 (freq 1), colsample_bytree 0.76, reg_lambda 5.78}: CV 7.11±0.17, TEST 7.17 (eski 7.44).
- [x] Yeni model devrede: ozellikler.MONOTON + AYARLAR → model_olustur(); egit.py → tüm veri CV %7.15 (eski %7.42),
      %80 aralık ×0.859…×1.166, dosya 4.7 MB. test_model_monoton_parca_ve_km eklendi (27 test). API yeniden yüklendi.
      Not: uvicorn --reload sadece .py değişince yeniden başlar; model yenilenince `touch api/model.py` ya da API'yi yeniden başlat.
