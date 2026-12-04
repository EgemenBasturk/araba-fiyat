"""Veritabanı bağlantısı.

- engine: uygulama boyunca TEK tane oluşturulur; bağlantı havuzunu (pool) yönetir.
- get_db: FastAPI "dependency"si. Her istekte havuzdan bir bağlantı verir,
  istek bitince (yield'dan sonra) bağlantıyı geri bırakır.

Endpoint'te kullanımı:

    from fastapi import Depends
    from sqlalchemy import Connection, text
    from api.db import get_db

    @router.get("/ornek")
    def ornek(db: Connection = Depends(get_db)):
        satirlar = db.execute(text("SELECT ... WHERE marka = :marka"), {"marka": "Renault"})
        return [dict(s._mapping) for s in satirlar]
"""
from collections.abc import Iterator

from sqlalchemy import Connection, create_engine

from api.ayarlar import DATABASE_URL

# pool_pre_ping: havuzdaki bağlantı kopmuşsa kullanmadan önce fark eder.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)


def get_db() -> Iterator[Connection]:
    """Her istek için bir bağlantı verir; iş bitince kapatır."""
    with engine.connect() as baglanti:
        yield baglanti


def get_db_yazma() -> Iterator[Connection]:
    """YAZAN endpoint'ler için bağlantı (INSERT/UPDATE).

    get_db'den farkı: engine.connect() iş bitince her şeyi GERİ ALIR (rollback) — okumada sorun
    değil ama yazdıklarımız kaybolurdu. engine.begin() ise bir TRANSACTION açar:
      - endpoint hatasız biterse        → COMMIT  (tüm değişiklikler kalıcı)
      - arada bir hata (exception) olursa → ROLLBACK (hiçbiri kalıcı olmaz)
    Yani "tur kaydet + oyunu bitir" gibi birden çok yazma ya hep birlikte olur ya hiç olmaz.
    pgAdmin'de trigger denemesinde gördüğün atomiklik, burada da aynı.
    """
    with engine.begin() as baglanti:
        yield baglanti
