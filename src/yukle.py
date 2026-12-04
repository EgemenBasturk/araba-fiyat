"""
data/clean/arabalar.csv dosyasını PostgreSQL'deki araba_fiyat veritabanına yükler.

Çalıştırma:  .venv/bin/python src/yukle.py
Önce sql/01_sema.sql çalıştırılmış olmalı.
Baştan çalıştırılabilir: önce tabloları boşaltır.

Sıra önemli: her tablo bir öncekinin id'lerine ihtiyaç duyar.
    markalar → seriler → modeller → (iller) → ilanlar
"""

from pathlib import Path

import pandas as pd
import psycopg

KOK = Path(__file__).resolve().parent.parent
TEMIZ = KOK / "data" / "clean" / "arabalar.csv"

# Şifre yok: Homebrew kurulumu Mac kullanıcı adınla bağlanmana izin veriyor.
BAGLANTI = "dbname=araba_fiyat host=localhost"


def none_yap(deger):
    """pandas boş değerleri NaN olarak tutar; PostgreSQL ise NULL bekler.
    psycopg None'ı NULL'a çevirir, o yüzden NaN -> None."""
    return None if pd.isna(deger) else deger


def yukle() -> None:
    df = pd.read_csv(TEMIZ)
    # Temizlemede modeli boş kalan 1 satır vardı; NOT NULL kuralına takılmasın.
    df["model"] = df["model"].fillna("Belirtilmemiş")

    # 'with' bloğu bir TRANSACTION açar: içerideki her şey ya hep birlikte
    # kaydedilir (COMMIT) ya da bir hata çıkarsa hiçbiri kaydedilmez (ROLLBACK).
    # Yarım yüklenmiş bir veritabanıyla kalmayız.
    with psycopg.connect(BAGLANTI) as conn, conn.cursor() as cur:

        # TRUNCATE: tabloları boşaltır. RESTART IDENTITY: SERIAL sayaçlarını 1'e döndürür.
        # NOT: 02_oyun.sql çalıştırıldıysa oyun_turlari ilanlar'a FK ile bağlıdır ve bu satır
        # "cannot truncate a table referenced in a foreign key constraint" hatası verir.
        # Bu bilerek böyle: veriyi yeniden yüklemek oyun geçmişini bozar. Gerçekten istiyorsan
        # önce 01_sema.sql + 02_oyun.sql ile her şeyi sıfırla.
        cur.execute("TRUNCATE ilanlar, modeller, seriler, markalar, iller RESTART IDENTITY")

        # --- 1) markalar ----------------------------------------------------
        markalar = sorted(df["marka"].unique())
        cur.executemany("INSERT INTO markalar (ad) VALUES (%s)", [(m,) for m in markalar])
        # Veritabanının verdiği id'leri geri okuyup sözlüğe koyuyoruz: {'Audi': 1, ...}
        cur.execute("SELECT ad, id FROM markalar")
        marka_id = dict(cur.fetchall())

        # --- 2) seriler -----------------------------------------------------
        seriler = df[["marka", "seri"]].drop_duplicates()
        cur.executemany(
            "INSERT INTO seriler (marka_id, ad) VALUES (%s, %s)",
            [(marka_id[r.marka], r.seri) for r in seriler.itertuples()],
        )
        cur.execute("""SELECT ma.ad, s.ad, s.id
                       FROM seriler s JOIN markalar ma ON ma.id = s.marka_id""")
        seri_id = {(marka, seri): id_ for marka, seri, id_ in cur.fetchall()}

        # --- 3) modeller ----------------------------------------------------
        modeller = df[["marka", "seri", "model"]].drop_duplicates()
        cur.executemany(
            "INSERT INTO modeller (seri_id, ad) VALUES (%s, %s)",
            [(seri_id[(r.marka, r.seri)], r.model) for r in modeller.itertuples()],
        )
        cur.execute("""SELECT ma.ad, s.ad, mo.ad, mo.id
                       FROM modeller mo
                       JOIN seriler  s  ON s.id  = mo.seri_id
                       JOIN markalar ma ON ma.id = s.marka_id""")
        model_id = {(ma, s, mo): id_ for ma, s, mo, id_ in cur.fetchall()}

        # --- 4) iller -------------------------------------------------------
        cur.executemany("INSERT INTO iller (ad) VALUES (%s)", [(i,) for i in sorted(df["il"].unique())])
        cur.execute("SELECT ad, id FROM iller")
        il_id = dict(cur.fetchall())

        # --- 5) ilanlar -----------------------------------------------------
        # Metin sütunları yerine artık id'leri yazıyoruz (normalizasyon burada oluyor).
        sutunlar = [
            "ilan_id", "model_id", "il_id", "ilan_tarihi", "yil", "km", "fiyat",
            "vites", "yakit", "kasa_tipi", "renk", "cekis", "satici_turu", "takas",
            "motor_hacmi", "motor_hacmi_aralik", "motor_gucu", "motor_gucu_aralik",
            "orijinal_parca", "lokal_boyali_parca", "boyali_parca", "degisen_parca",
            "belirtilmemis_parca", "hasar_durumu", "tramer_tutari",
        ]
        satirlar = []
        for r in df.itertuples():
            satirlar.append((
                r.ilan_id, model_id[(r.marka, r.seri, r.model)], il_id[r.il], r.ilan_tarihi,
                r.yil, int(r.km), int(r.fiyat),
                none_yap(r.vites), none_yap(r.yakit), none_yap(r.kasa_tipi), none_yap(r.renk),
                none_yap(r.cekis), none_yap(r.satici_turu), none_yap(r.takas),
                none_yap(r.motor_hacmi), bool(r.motor_hacmi_aralik),
                none_yap(r.motor_gucu), bool(r.motor_gucu_aralik),
                r.orijinal_parca, r.lokal_boyali_parca, r.boyali_parca, r.degisen_parca,
                r.belirtilmemis_parca, r.hasar_durumu,
                None if pd.isna(r.tramer_tutari) else int(r.tramer_tutari),
            ))

        # COPY: PostgreSQL'in toplu yükleme komutu. Binlerce satırda
        # tek tek INSERT'ten çok daha hızlıdır (SQL Server'daki BULK INSERT gibi).
        with cur.copy(f"COPY ilanlar ({', '.join(sutunlar)}) FROM STDIN") as copy:
            for satir in satirlar:
                copy.write_row(satir)

        # Kontrol: her tabloda kaç satır var?
        print("Yüklendi:")
        for tablo in ["markalar", "seriler", "modeller", "iller", "ilanlar"]:
            cur.execute(f"SELECT COUNT(*) FROM {tablo}")
            print(f"  {tablo:<10} {cur.fetchone()[0]:>5}")
    # 'with' bloğundan hatasız çıkınca COMMIT otomatik yapılır.


if __name__ == "__main__":
    yukle()
