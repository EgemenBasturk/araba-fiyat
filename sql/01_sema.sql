-- =====================================================================
-- 01_sema.sql — Araba fiyat projesinin temel tabloları
-- Çalıştırma: pgAdmin > araba_fiyat > Query Tool > dosyayı aç > F5
--         ya da terminalde: psql araba_fiyat -f sql/01_sema.sql
-- Dosya baştan çalıştırılabilir: önce eski tabloları siler.
-- =====================================================================

-- Tersten siliyoruz: ilanlar modellere bağlı, modeller serilere...
-- Bağlı olunan tabloyu önce silmeye çalışırsak FK buna izin vermez.
-- Görünüm de ilanlar'a bağlı olduğu için en önce o gider.
-- 02_oyun.sql'deki oyun tabloları ilanlar'a FK ile bağlı → önce onlar gitmeli.
-- DİKKAT: bu dosya oyun verilerini de siler; sonra 02_oyun.sql'i tekrar çalıştır.
DROP VIEW     IF EXISTS liderlik;
DROP VIEW     IF EXISTS oyun_skorlari;
DROP TABLE    IF EXISTS oyun_turlari;
DROP TABLE    IF EXISTS oyunlar;
DROP TABLE    IF EXISTS oyuncular;
DROP FUNCTION IF EXISTS tur_kontrol();

DROP VIEW  IF EXISTS ilan_detay;
DROP TABLE IF EXISTS ilanlar;
DROP TABLE IF EXISTS modeller;
DROP TABLE IF EXISTS seriler;
DROP TABLE IF EXISTS markalar;
DROP TABLE IF EXISTS iller;

-- ---------------------------------------------------------------------
-- Sözlük (lookup) tabloları
-- SERIAL: PostgreSQL otomatik artan sayı üretir (SQL Server'da IDENTITY).
-- ---------------------------------------------------------------------
CREATE TABLE markalar (
    id  SERIAL PRIMARY KEY,
    ad  TEXT NOT NULL UNIQUE          -- aynı marka iki kez girilemez
);

CREATE TABLE seriler (
    id        SERIAL PRIMARY KEY,
    marka_id  INT  NOT NULL REFERENCES markalar(id),
    ad        TEXT NOT NULL,
    UNIQUE (marka_id, ad)             -- "Clio" bir markada bir kez; başka markada aynı ad olabilir
);

CREATE TABLE modeller (
    id       SERIAL PRIMARY KEY,
    seri_id  INT  NOT NULL REFERENCES seriler(id),
    ad       TEXT NOT NULL,
    UNIQUE (seri_id, ad)
);

CREATE TABLE iller (
    id  SERIAL PRIMARY KEY,
    ad  TEXT NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- Ana tablo
-- ---------------------------------------------------------------------
CREATE TABLE ilanlar (
    ilan_id              BIGINT PRIMARY KEY,               -- kaynaktaki ilan numarası (natural key)
    model_id             INT  NOT NULL REFERENCES modeller(id),
    il_id                INT  NOT NULL REFERENCES iller(id),
    ilan_tarihi          DATE NOT NULL,

    yil                  SMALLINT NOT NULL CHECK (yil BETWEEN 1950 AND 2026),
    km                   INT      NOT NULL CHECK (km >= 0),
    fiyat                BIGINT   NOT NULL CHECK (fiyat > 0),   -- TL, kuruşsuz

    -- Az ve sabit değerli sütunlar: ayrı tablo yerine CHECK ile koruma
    vites                TEXT CHECK (vites IN ('Düz', 'Otomatik', 'Yarı Otomatik')),
    yakit                TEXT CHECK (yakit IN ('Benzin', 'Dizel', 'LPG & Benzin', 'Hibrit', 'Elektrik')),
    kasa_tipi            TEXT,
    renk                 TEXT,
    cekis                TEXT,
    satici_turu          TEXT,
    takas                BOOLEAN,                           -- NULL = bilinmiyor

    motor_hacmi          NUMERIC(6,1),                      -- cc
    motor_hacmi_aralik   BOOLEAN NOT NULL DEFAULT FALSE,    -- TRUE: değer bir aralığın orta noktası
    motor_gucu           NUMERIC(5,1),                      -- hp
    motor_gucu_aralik    BOOLEAN NOT NULL DEFAULT FALSE,

    -- Kaporta: 13 parçanın durumu. Toplamları her zaman 13 olmalı.
    orijinal_parca       SMALLINT NOT NULL CHECK (orijinal_parca      BETWEEN 0 AND 13),
    lokal_boyali_parca   SMALLINT NOT NULL CHECK (lokal_boyali_parca  BETWEEN 0 AND 13),
    boyali_parca         SMALLINT NOT NULL CHECK (boyali_parca        BETWEEN 0 AND 13),
    degisen_parca        SMALLINT NOT NULL CHECK (degisen_parca       BETWEEN 0 AND 13),
    belirtilmemis_parca  SMALLINT NOT NULL CHECK (belirtilmemis_parca BETWEEN 0 AND 13),
    CHECK (orijinal_parca + lokal_boyali_parca + boyali_parca
           + degisen_parca + belirtilmemis_parca = 13),

    hasar_durumu         TEXT NOT NULL
                         CHECK (hasar_durumu IN ('bilinmiyor', 'yok', 'belirtilmemis', 'var', 'agir_hasar')),
    tramer_tutari        BIGINT CHECK (tramer_tutari >= 0)  -- sadece hasar_durumu 'var'/'yok' iken dolu
);

-- ---------------------------------------------------------------------
-- İndeksler: PostgreSQL FK sütunlarına kendiliğinden indeks KOYMAZ.
-- JOIN ve WHERE'de sık kullanacağımız sütunlara ekliyoruz.
-- ---------------------------------------------------------------------
CREATE INDEX idx_ilanlar_model ON ilanlar (model_id);
CREATE INDEX idx_ilanlar_il    ON ilanlar (il_id);
CREATE INDEX idx_ilanlar_yil   ON ilanlar (yil);
CREATE INDEX idx_seriler_marka ON seriler (marka_id);
CREATE INDEX idx_modeller_seri ON modeller (seri_id);

-- ---------------------------------------------------------------------
-- Görünüm (VIEW): JOIN'leri her seferinde yazmamak için.
-- Tablo değil, kayıtlı bir sorgudur; veri tutmaz. 'yas' burada hesaplanır.
-- ---------------------------------------------------------------------
CREATE VIEW ilan_detay AS
SELECT
    i.ilan_id,
    ma.ad AS marka,
    s.ad  AS seri,
    mo.ad AS model,
    il.ad AS il,
    i.yil,
    EXTRACT(YEAR FROM i.ilan_tarihi)::INT - i.yil AS yas,
    i.km, i.fiyat, i.vites, i.yakit, i.kasa_tipi, i.renk, i.cekis, i.satici_turu, i.takas,
    i.motor_hacmi, i.motor_hacmi_aralik, i.motor_gucu, i.motor_gucu_aralik,
    i.orijinal_parca, i.lokal_boyali_parca, i.boyali_parca, i.degisen_parca, i.belirtilmemis_parca,
    i.hasar_durumu, i.tramer_tutari, i.ilan_tarihi
FROM ilanlar i
JOIN modeller mo ON mo.id = i.model_id
JOIN seriler  s  ON s.id  = mo.seri_id
JOIN markalar ma ON ma.id = s.marka_id
JOIN iller    il ON il.id = i.il_id;
