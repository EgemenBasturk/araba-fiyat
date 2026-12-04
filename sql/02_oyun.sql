-- =====================================================================
-- 02_oyun.sql — Oyunlar için tablolar (01_sema.sql'den SONRA çalıştırılır)
-- Çalıştırma: pgAdmin > araba_fiyat > Query Tool > yapıştır > ▶
--         ya da terminalde: psql araba_fiyat -f sql/02_oyun.sql
-- Baştan çalıştırılabilir, AMA oyun verilerini (oyuncular, skorlar) SİLER.
--
-- Yapı:
--   oyuncular 1 ── N oyunlar 1 ── N oyun_turlari N ── 1 ilanlar
--   (bir oyuncu çok oyun oynar, bir oyun çok turdan oluşur, her tur bir ilan sorar)
-- =====================================================================

DROP VIEW     IF EXISTS liderlik;
DROP VIEW     IF EXISTS oyun_skorlari;
DROP TABLE    IF EXISTS oyun_turlari;
DROP TABLE    IF EXISTS oyunlar;
DROP TABLE    IF EXISTS oyuncular;
DROP FUNCTION IF EXISTS tur_kontrol();

-- ---------------------------------------------------------------------
-- Oyuncular: şifre yok, sadece takma ad.
-- ---------------------------------------------------------------------
CREATE TABLE oyuncular (
    id             SERIAL PRIMARY KEY,
    kullanici_adi  TEXT NOT NULL UNIQUE
                   CHECK (char_length(kullanici_adi) BETWEEN 3 AND 20),
    olusturma      TIMESTAMPTZ NOT NULL DEFAULT now()
    -- TIMESTAMPTZ: saat dilimi bilgili zaman (SQL Server'da DATETIMEOFFSET).
    -- DEFAULT now(): INSERT'te verilmezse o anki zaman yazılır.
);

-- ---------------------------------------------------------------------
-- Oyunlar (oturumlar): "10 soruluk bir Fiyatı Tahmin Et oyunu" = 1 satır.
-- oyun_tipi BURADA, turlarda değil: bir oyunun tüm turları aynı tipte,
-- her turda tekrar yazmak gereksiz tekrar olurdu (3. normal form).
-- ---------------------------------------------------------------------
CREATE TABLE oyunlar (
    id         SERIAL PRIMARY KEY,
    oyuncu_id  INT NOT NULL REFERENCES oyuncular(id) ON DELETE CASCADE,
    oyun_tipi  TEXT NOT NULL
               CHECK (oyun_tipi IN ('fiyat_tahmin', 'yuksek_dusuk', 'modele_karsi')),
    baslangic  TIMESTAMPTZ NOT NULL DEFAULT now(),
    bitis      TIMESTAMPTZ,                       -- NULL = oyun hâlâ sürüyor
    CHECK (bitis IS NULL OR bitis >= baslangic)
);
-- ON DELETE CASCADE: oyuncu silinirse oyunları da silinsin (yetim satır kalmasın).
-- ilanlar'a bağlanan FK'larda ise CASCADE YOK: oyun geçmişi olan bir ilan silinemez.

-- PostgreSQL FK sütunlarına kendiliğinden index AÇMAZ (01_sema.sql'deki gibi elle açıyoruz).
CREATE INDEX idx_oyunlar_oyuncu ON oyunlar(oyuncu_id);

-- ---------------------------------------------------------------------
-- Oyun turları: her soru = 1 satır.
-- Hangi sütunun dolu olacağı oyun tipine bağlı:
--                    ilan_id_2   tahmin_fiyat   secilen_ilan_id   model_tahmini
--   fiyat_tahmin        -            ✓                -                 -
--   yuksek_dusuk        ✓            -                ✓                 -
--   modele_karsi        -            ✓                -                 ✓
-- ---------------------------------------------------------------------
CREATE TABLE oyun_turlari (
    id               SERIAL PRIMARY KEY,
    oyun_id          INT NOT NULL REFERENCES oyunlar(id) ON DELETE CASCADE,
    sira             SMALLINT NOT NULL CHECK (sira >= 1),     -- oyunun kaçıncı sorusu
    ilan_id          BIGINT NOT NULL REFERENCES ilanlar(ilan_id),
    ilan_id_2        BIGINT REFERENCES ilanlar(ilan_id),      -- sadece yüksek-düşük
    tahmin_fiyat     BIGINT CHECK (tahmin_fiyat > 0),         -- kullanıcının yazdığı fiyat
    secilen_ilan_id  BIGINT,                                  -- yüksek-düşükte tıklanan ilan
    model_tahmini    BIGINT CHECK (model_tahmini > 0),        -- sadece modele karşı
    puan             INT NOT NULL CHECK (puan >= 0),
    oynanma          TIMESTAMPTZ NOT NULL DEFAULT now(),

    -- Aynı oyunda aynı sıra numarası iki kez olamaz.
    -- Yan etki: bu UNIQUE (oyun_id, sira) üzerinde bir index açar; oyun_id ilk sütun olduğu için
    -- "WHERE oyun_id = 5" sorguları da bu index'i kullanır → oyun_id için ayrı index gereksiz.
    UNIQUE (oyun_id, sira),

    -- Sadece BU satırın sütunlarına bakan kurallar CHECK ile yazılabilir:
    CHECK (ilan_id_2 IS NULL OR ilan_id_2 <> ilan_id),                       -- aynı ilan iki kez yok
    CHECK (secilen_ilan_id IS NULL OR secilen_ilan_id IN (ilan_id, ilan_id_2)) -- seçilen, gösterilenlerden biri
);

-- ---------------------------------------------------------------------
-- TRIGGER: başka tabloya bakan kural
-- "ilan_id_2 sadece yüksek-düşük oyununda dolu olur" kuralı oyun tipine bağlı,
-- oyun tipi ise BAŞKA tabloda (oyunlar). CHECK başka tabloya bakamaz → trigger.
--
-- Trigger = bir tabloya INSERT/UPDATE olduğunda veritabanının KENDİSİNİN çalıştırdığı fonksiyon.
-- API'de kontrol etmekten farkı: pgAdmin'den elle eklenen satır da, başka bir program da
-- bu kuraldan kaçamaz. (SQL Server'da da trigger var; sözdizimi farklı, fikir aynı.)
-- ---------------------------------------------------------------------
CREATE FUNCTION tur_kontrol() RETURNS trigger AS $$
DECLARE
    tip TEXT;
BEGIN
    SELECT oyun_tipi INTO tip FROM oyunlar WHERE id = NEW.oyun_id;
    -- NEW = eklenmek/güncellenmek üzere olan satır

    IF tip = 'yuksek_dusuk' THEN
        IF NEW.ilan_id_2 IS NULL OR NEW.secilen_ilan_id IS NULL THEN
            RAISE EXCEPTION 'yuksek_dusuk turunda ilan_id_2 ve secilen_ilan_id dolu olmalı';
        END IF;
        IF NEW.tahmin_fiyat IS NOT NULL OR NEW.model_tahmini IS NOT NULL THEN
            RAISE EXCEPTION 'yuksek_dusuk turunda fiyat tahmini olmaz';
        END IF;
    ELSE   -- fiyat_tahmin veya modele_karsi
        IF NEW.ilan_id_2 IS NOT NULL OR NEW.secilen_ilan_id IS NOT NULL THEN
            RAISE EXCEPTION '% turunda ikinci ilan olmaz', tip;
        END IF;
        IF NEW.tahmin_fiyat IS NULL THEN
            RAISE EXCEPTION '% turunda tahmin_fiyat dolu olmalı', tip;
        END IF;
        IF (tip = 'modele_karsi') <> (NEW.model_tahmini IS NOT NULL) THEN
            RAISE EXCEPTION 'model_tahmini sadece ve sadece modele_karsi turunda dolu olur';
        END IF;
    END IF;

    RETURN NEW;   -- satırı olduğu gibi kabul et
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_tur_kontrol
    BEFORE INSERT OR UPDATE ON oyun_turlari
    FOR EACH ROW EXECUTE FUNCTION tur_kontrol();

-- ---------------------------------------------------------------------
-- GÖRÜNÜMLER: toplam puanı SAKLAMIYORUZ, her seferinde hesaplıyoruz.
-- Böylece tek doğruluk kaynağı oyun_turlari; bir tur silinse/düzeltilse toplam kendiliğinden doğru olur.
-- ---------------------------------------------------------------------

-- Oyun başına özet
CREATE VIEW oyun_skorlari AS
SELECT o.id                    AS oyun_id,
       oy.kullanici_adi,
       o.oyun_tipi,
       o.baslangic,
       o.bitis,
       COUNT(t.id)             AS tur_sayisi,
       COALESCE(SUM(t.puan), 0) AS toplam_puan     -- hiç turu yoksa SUM NULL döner → 0 yap
FROM oyunlar o
JOIN oyuncular oy      ON oy.id = o.oyuncu_id
LEFT JOIN oyun_turlari t ON t.oyun_id = o.id      -- LEFT: turu olmayan oyunlar da görünsün
GROUP BY o.id, oy.kullanici_adi;
-- GROUP BY'da sadece o.id yazmak yetiyor: o.id birincil anahtar olduğu için PostgreSQL
-- o.oyun_tipi, o.baslangic gibi sütunların zaten tek değerli olduğunu biliyor.

-- Liderlik tablosu: her oyun tipinde, BİTMİŞ oyunların en iyileri.
-- RANK() bir "pencere fonksiyonu": satırları gruplamadan (GROUP BY gibi tek satıra indirmeden)
-- her satıra kendi grubundaki sırasını yazar. PARTITION BY = "her oyun tipi kendi içinde sıralansın".
CREATE VIEW liderlik AS
SELECT RANK() OVER (PARTITION BY oyun_tipi ORDER BY toplam_puan DESC) AS sira,
       oyun_tipi,
       kullanici_adi,
       toplam_puan,
       tur_sayisi,
       bitis
FROM oyun_skorlari
WHERE bitis IS NOT NULL;
