"""Nisan 2026 ilanlarını boş araba_fiyat_2026_deneme veritabanına yükler."""
from pathlib import Path

import pandas as pd
import psycopg


KAYNAK = Path(__file__).resolve().parents[1] / "data/raw/kaggle_2026_04/cars1.csv"


def temiz_veri():
    ham = pd.read_csv(KAYNAK)
    df = ham.drop_duplicates().query(
        "kilometre <= 1000000 and fiyat >= 100000 and yil >= 1990"
    ).copy()
    # Kaynakta ilan numarası yok. Ham dosyadaki veri satırı tekrar üretilebilir bir anahtar.
    df["ilan_id"] = df.index + 1
    df["il"] = df.konum.str.strip()
    df[["kasa_tipi", "cekis"]] = df[["kasa_tipi", "cekis"]].replace("-", "bilinmiyor")
    df["tramer_var"] = df.tramer.gt(0)
    df["fiyat"] = df.fiyat.astype(int)
    df["km"] = df.kilometre.astype(int)
    return df


def tablolar():
    df = temiz_veri()
    for tablo, anahtar, ad in [
        ("markalar", ["marka"], "marka_id"),
        ("seriler", ["marka_id", "seri"], "seri_id"),
        ("modeller", ["seri_id", "model"], "model_id"),
        ("iller", ["il"], "il_id"),
    ]:
        sozluk = df[anahtar].drop_duplicates().sort_values(anahtar).reset_index(drop=True)
        sozluk[ad] = sozluk.index + 1
        df = df.merge(sozluk, on=anahtar, validate="many_to_one")
        yield tablo, sozluk.rename(columns={anahtar[-1]: "ad", ad: "id"})
    yield "ilanlar", df[["ilan_id", "model_id", "il_id", "yil", "km", "fiyat",
                         "vites_tipi", "yakit_tipi", "kasa_tipi", "cekis", "motor_hacmi",
                         "motor_gucu", "boyali", "degisen", "tramer_var"]]


SEMA = [
    "CREATE TABLE markalar (id integer PRIMARY KEY, ad text NOT NULL UNIQUE)",
    "CREATE TABLE iller (id integer PRIMARY KEY, ad text NOT NULL UNIQUE)",
    """CREATE TABLE seriler (id integer PRIMARY KEY, marka_id integer NOT NULL REFERENCES markalar,
       ad text NOT NULL, UNIQUE (marka_id, ad))""",
    """CREATE TABLE modeller (id integer PRIMARY KEY, seri_id integer NOT NULL REFERENCES seriler,
       ad text NOT NULL, UNIQUE (seri_id, ad))""",
    """CREATE TABLE ilanlar (ilan_id bigint PRIMARY KEY, model_id integer NOT NULL REFERENCES modeller,
       il_id integer NOT NULL REFERENCES iller, yil integer NOT NULL, km integer NOT NULL,
       fiyat bigint NOT NULL, vites_tipi text, yakit_tipi text, kasa_tipi text, cekis text,
       motor_hacmi real, motor_gucu real, boyali integer, degisen integer, tramer_var boolean NOT NULL)""",
    """CREATE VIEW ilan_detay AS SELECT i.*, ma.ad AS marka, s.ad AS seri, m.ad AS model, il.ad AS il
       FROM ilanlar i JOIN modeller m ON m.id=i.model_id JOIN seriler s ON s.id=m.seri_id
       JOIN markalar ma ON ma.id=s.marka_id JOIN iller il ON il.id=i.il_id""",
]


def yukle():
    with psycopg.connect("dbname=araba_fiyat_2026_deneme") as conn:
        for komut in SEMA:
            conn.execute(komut)
        for tablo, veri in tablolar():
            with conn.cursor() as cur, cur.copy(
                f"COPY {tablo} ({', '.join(veri.columns)}) FROM STDIN"
            ) as aktar:
                for satir in veri.itertuples(index=False, name=None):
                    aktar.write_row(tuple(None if pd.isna(v) else v for v in satir))
        sayi = conn.execute("SELECT COUNT(*) FROM ilan_detay").fetchone()[0]
        if sayi != len(veri):
            raise ValueError("İlan sayısı temiz veriyle uyuşmuyor.")
    print(f"{sayi:,} ilan yüklendi.")


def oyuna_yukle():
    """2026 ilanlarını mevcut oyun veritabanına ekler."""
    df = temiz_veri()
    alanlar = [
        "ilan_id", "marka", "seri", "model", "il", "yil", "km", "fiyat",
        "vites_tipi", "yakit_tipi", "kasa_tipi", "cekis", "motor_hacmi",
        "motor_gucu", "boyali", "degisen", "tramer_var",
    ]
    with psycopg.connect("dbname=araba_fiyat") as conn, conn.cursor() as cur:
        cur.execute("""
            CREATE TEMP TABLE nisan_2026 (
                ilan_id bigint PRIMARY KEY, marka text, seri text, model text, il text,
                yil smallint, km int, fiyat bigint, vites_tipi text, yakit_tipi text,
                kasa_tipi text, cekis text, motor_hacmi numeric(6,1), motor_gucu numeric(5,1),
                boyali smallint, degisen smallint, tramer_var boolean
            ) ON COMMIT DROP
        """)
        with cur.copy(f"COPY nisan_2026 ({', '.join(alanlar)}) FROM STDIN") as aktar:
            for satir in df[alanlar].itertuples(index=False, name=None):
                aktar.write_row(tuple(None if pd.isna(v) else v for v in satir))

        cur.execute("INSERT INTO markalar (ad) SELECT DISTINCT marka FROM nisan_2026 ON CONFLICT DO NOTHING")
        cur.execute("INSERT INTO iller (ad) SELECT DISTINCT il FROM nisan_2026 ON CONFLICT DO NOTHING")
        cur.execute("""
            INSERT INTO seriler (marka_id, ad)
            SELECT DISTINCT ma.id, n.seri FROM nisan_2026 n JOIN markalar ma ON ma.ad = n.marka
            ON CONFLICT DO NOTHING
        """)
        cur.execute("""
            INSERT INTO modeller (seri_id, ad)
            SELECT DISTINCT s.id, n.model FROM nisan_2026 n
            JOIN markalar ma ON ma.ad = n.marka
            JOIN seriler s ON s.marka_id = ma.id AND s.ad = n.seri
            ON CONFLICT DO NOTHING
        """)
        # Negatif anahtarlar 2025 ilan numaralarıyla çakışmaz. Mutlak değer,
        # eğitim paketindeki çapraz doğrulama tahmininin anahtarıdır.
        cur.execute("""
            INSERT INTO ilanlar (
                ilan_id, model_id, il_id, ilan_tarihi, yil, km, fiyat, vites, yakit,
                kasa_tipi, cekis, motor_hacmi, motor_gucu, orijinal_parca, lokal_boyali_parca,
                boyali_parca, degisen_parca, belirtilmemis_parca, hasar_durumu
            )
            SELECT -n.ilan_id, mo.id, il.id, DATE '2026-04-01', n.yil, n.km, n.fiyat,
                   n.vites_tipi, n.yakit_tipi, n.kasa_tipi, n.cekis, n.motor_hacmi, n.motor_gucu,
                   0, 0, n.boyali, n.degisen, 13 - n.boyali - n.degisen,
                   CASE WHEN n.tramer_var THEN 'var' ELSE 'yok' END
            FROM nisan_2026 n
            JOIN markalar ma ON ma.ad = n.marka
            JOIN seriler s ON s.marka_id = ma.id AND s.ad = n.seri
            JOIN modeller mo ON mo.seri_id = s.id AND mo.ad = n.model
            JOIN iller il ON il.ad = n.il
            ON CONFLICT (ilan_id) DO NOTHING
        """)
        eklenen = cur.rowcount
        cur.execute("""
            SELECT count(*) FROM nisan_2026 n
            JOIN ilan_detay i ON i.ilan_id = -n.ilan_id
              AND i.ilan_tarihi = DATE '2026-04-01'
              AND (i.marka, i.seri, i.model, i.il, i.yil, i.km, i.fiyat)
                = (n.marka, n.seri, n.model, n.il, n.yil, n.km, n.fiyat)
        """)
        if cur.fetchone()[0] != len(df):
            raise ValueError("2026 ilanları kaynakla eşleşmiyor. Yükleme geri alındı.")
    print(f"{eklenen:,} yeni ilan eklendi, {len(df):,} ilan doğrulandı.")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--oyuna-ekle", action="store_true", help="Mevcut araba_fiyat veritabanına ekle")
    secenekler = parser.parse_args()
    if secenekler.oyuna_ekle:
        oyuna_yukle()
    else:
        yukle()
