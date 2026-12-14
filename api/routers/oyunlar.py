"""Oyun endpoint'leri.

Bir oyunun akışı (arayüz bu sırayla çağırır):

    POST /oyuncular                 {"kullanici_adi": "egemen"}          → oyuncu (yoksa oluşturur)
    POST /oyunlar                   {"oyuncu_id": 1, "oyun_tipi": ...}   → yeni oyun
    ┌─ GET  /oyunlar/{id}/soru                                          → kart(lar), FİYATSIZ
    └─ POST /oyunlar/{id}/turlar    {"ilan_id": ..., "tahmin_fiyat": ...} → puan + gerçek fiyat
       (oyun bitene kadar tekrar)
    GET  /oyunlar/{id}                                                  → özet
    GET  /liderlik?oyun_tipi=...                                        → en iyi oyunlar

Fiyat istemciye ancak cevap GELDİKTEN SONRA gider; puanı da sunucu hesaplar.
(Puanı tarayıcı hesaplasaydı, biri isteği elle göndererek 100 puan yazabilirdi.)
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Connection, text
from sqlalchemy.exc import DBAPIError

from api.db import get_db, get_db_yazma
from api.model import model_paketi, tahmin_paketi
from api.puanlama import (
    OYUNA_UYGUN, TUR_SAYISI, YUKSEK_DUSUK_MIN_ORAN, YUKSEK_DUSUK_PUANI, fiyat_puani,
)
from api.semalar import (
    LiderlikSatiri, Oyun, OyunBaslatIstegi, Oyuncu, OyuncuIstegi, OyunOzeti, OyunTipi, Soru,
    TurIstegi, TurSonucu,
)

router = APIRouter(tags=["oyunlar"])


# --- Oyuncu ------------------------------------------------------------------

@router.post("/oyuncular", response_model=Oyuncu)
def oyuncu_olustur(istek: OyuncuIstegi, db: Connection = Depends(get_db_yazma)):
    """Kullanıcı adı yoksa oluşturur, varsa mevcut oyuncuyu döndürür (şifre yok: basit 'giriş').

    ON CONFLICT ... DO UPDATE: "bu kullanıcı adı zaten varsa hata verme, şunu yap" (UPSERT).
    Neden DO NOTHING değil? DO NOTHING çakışmada RETURNING'e satır VERMEZ; adı kendisiyle
    'güncelleyerek' (aslında hiçbir şey değişmiyor) mevcut satırın id'sini geri alıyoruz.
    SQL Server'daki karşılığı MERGE komutu.
    """
    satir = db.execute(
        text("""
            INSERT INTO oyuncular (kullanici_adi) VALUES (:ad)
            ON CONFLICT (kullanici_adi) DO UPDATE SET kullanici_adi = EXCLUDED.kullanici_adi
            RETURNING id, kullanici_adi
        """),
        {"ad": istek.kullanici_adi},
    ).mappings().one()
    return satir


# --- Oyun başlat / özet ---------------------------------------------------------

def _tur_sayisi(oyun_tipi: str) -> int | None:
    return None if oyun_tipi == "yuksek_dusuk" else TUR_SAYISI


@router.post("/oyunlar", response_model=Oyun, status_code=201)
def oyun_baslat(istek: OyunBaslatIstegi, db: Connection = Depends(get_db_yazma)):
    # 201 Created: "yeni bir kaynak oluşturuldu" demenin HTTP'deki standart kodu.
    try:
        oyun_id = db.execute(
            text("INSERT INTO oyunlar (oyuncu_id, oyun_tipi) VALUES (:o, :t) RETURNING id"),
            {"o": istek.oyuncu_id, "t": istek.oyun_tipi},
        ).scalar_one()
    except DBAPIError:
        # Olmayan oyuncu_id → FK hatası. Önce SELECT ile kontrol etmek yerine veritabanının
        # kuralına güveniyoruz: kontrol ile INSERT arasında oyuncu silinse bile FK yakalar.
        raise HTTPException(status_code=404, detail=f"Oyuncu bulunamadı: {istek.oyuncu_id}")
    return Oyun(oyun_id=oyun_id, oyun_tipi=istek.oyun_tipi, tur_sayisi=_tur_sayisi(istek.oyun_tipi))


@router.get("/oyunlar/{oyun_id}", response_model=OyunOzeti)
def oyun_ozeti(oyun_id: int, db: Connection = Depends(get_db)):
    satir = db.execute(
        text("""
            SELECT oyun_id, kullanici_adi, oyun_tipi, tur_sayisi, toplam_puan,
                   bitis IS NOT NULL AS bitti_mi
            FROM oyun_skorlari WHERE oyun_id = :id
        """),
        {"id": oyun_id},
    ).mappings().first()
    if satir is None:
        raise HTTPException(status_code=404, detail="Oyun bulunamadı")
    return satir


def _oyunu_getir(db: Connection, oyun_id: int, kilitle: bool = False) -> dict:
    """Oyunu getirir; yoksa 404, bitmişse 409.

    kilitle=True → SELECT ... FOR UPDATE: bu oyunun satırını transaction bitene kadar kilitler.
    Neden? Kullanıcı 'Gönder'e çift tıklarsa iki istek AYNI ANDA gelir; ikisi de "son sıra 3"
    okuyup ikisi de 4. turu yazmaya çalışırdı. Kilitle, ikinci istek birincinin bitmesini bekler,
    sonra güncel durumu (artık 4 tur var) görür. Buna 'yarış durumu' (race condition) denir.
    """
    sql = "SELECT id, oyun_tipi, bitis FROM oyunlar WHERE id = :id"
    if kilitle:
        sql += " FOR UPDATE"
    oyun = db.execute(text(sql), {"id": oyun_id}).mappings().first()
    if oyun is None:
        raise HTTPException(status_code=404, detail="Oyun bulunamadı")
    if oyun["bitis"] is not None:
        # 409 Conflict: istek geçerli ama kaynağın şu anki durumuyla çelişiyor (oyun bitmiş).
        raise HTTPException(status_code=409, detail="Bu oyun bitti")
    return dict(oyun)


# --- Soru ---------------------------------------------------------------------

# Bu oyunda daha önce sorulmuş ilanları tekrar sorma.
_SORULMAMIS = """
    ilan_id NOT IN (
        SELECT ilan_id   FROM oyun_turlari WHERE oyun_id = :oyun_id
        UNION ALL
        SELECT ilan_id_2 FROM oyun_turlari WHERE oyun_id = :oyun_id AND ilan_id_2 IS NOT NULL
    )
"""
# NOT: NOT IN içindeki listede tek bir NULL olsaydı koşul HİÇBİR satır için doğru olmazdı
# (SQL'in üç değerli mantığı: x NOT IN (1, NULL) → bilinmiyor). O yüzden ilan_id_2'nin NULL'larını eledik.


def _veri_2026(db: Connection, oyun: dict) -> bool:
    if oyun["oyun_tipi"] != "modele_karsi":
        return False
    # İlk tur hangi veriyle oynandıysa sonraki turlar da aynı dönemde kalır.
    return db.execute(text("""
        SELECT COALESCE(
            (SELECT ilan_id < 0 FROM oyun_turlari WHERE oyun_id = :id ORDER BY sira LIMIT 1),
            EXISTS (SELECT 1 FROM ilanlar WHERE ilan_id < 0)
        )
    """), {"id": oyun["id"]}).scalar_one()


@router.get("/oyunlar/{oyun_id}/soru", response_model=Soru)
def soru(oyun_id: int, db: Connection = Depends(get_db)):
    oyun = _oyunu_getir(db, oyun_id)
    veri_2026 = _veri_2026(db, oyun)
    sira = db.execute(
        text("SELECT COUNT(*) + 1 FROM oyun_turlari WHERE oyun_id = :id"), {"id": oyun_id}
    ).scalar_one()

    # OYUNA_UYGUN ve _SORULMAMIS kodun içinde SABİT metinler (kullanıcıdan gelmiyor),
    # o yüzden f-string ile birleştirmek burada güvenli. Kullanıcıdan gelen her değer :param ile gidiyor.
    kart1 = db.execute(
        text(f"""
            SELECT * FROM ilan_detay
            WHERE (ilan_id < 0) = :veri_2026 AND {OYUNA_UYGUN} AND {_SORULMAMIS}
            ORDER BY random() LIMIT 1
        """),
        {"oyun_id": oyun_id, "veri_2026": veri_2026},
    ).mappings().first()
    if kart1 is None:
        raise HTTPException(status_code=404, detail="Sorulacak ilan kalmadı")
    kartlar = [kart1]

    if oyun["oyun_tipi"] == "yuksek_dusuk":
        # İkinci araç: fiyatı birincinden en az %15 farklı olsun (ya çok daha ucuz ya çok daha pahalı).
        kart2 = db.execute(
            text(f"""
                SELECT * FROM ilan_detay
                WHERE {OYUNA_UYGUN} AND {_SORULMAMIS}
                  AND ilan_id >= 0
                  AND ilan_id <> :ilk
                  AND (fiyat >= :f * :oran OR fiyat <= :f / :oran)
                ORDER BY random() LIMIT 1
            """),
            {"oyun_id": oyun_id, "ilk": kart1["ilan_id"], "f": kart1["fiyat"], "oran": YUKSEK_DUSUK_MIN_ORAN},
        ).mappings().first()
        if kart2 is None:
            raise HTTPException(status_code=404, detail="Sorulacak ilan kalmadı")
        kartlar.append(kart2)

    # kartlar 'fiyat' sütununu da içeriyor, ama Soru.kartlar: list[IlanKarti] olduğu için
    # FastAPI cevaptan fiyatı ATAR. Bunu testte de kontrol ediyoruz.
    return {"sira": sira, "kartlar": kartlar}


# --- Tur (cevap) ------------------------------------------------------------------

@router.post("/oyunlar/{oyun_id}/turlar", response_model=TurSonucu)
def tur_gonder(oyun_id: int, istek: TurIstegi, db: Connection = Depends(get_db_yazma)):
    """Cevabı puanlar, kaydeder, gerekiyorsa oyunu bitirir — hepsi TEK transaction'da."""
    # 1) Oyunu kilitle (çift tıklama koruması, bkz. _oyunu_getir)
    oyun = _oyunu_getir(db, oyun_id, kilitle=True)
    tip: OyunTipi = oyun["oyun_tipi"]

    # 2) Gerçek fiyatları veritabanından al (istemcinin söylediğine güvenmiyoruz)
    idler = [i for i in (istek.ilan_id, istek.ilan_id_2) if i is not None]
    veri_2026 = _veri_2026(db, oyun)
    fiyatlar = dict(db.execute(
        text("SELECT ilan_id, fiyat FROM ilanlar WHERE ilan_id = ANY(:idler) AND (ilan_id < 0) = :veri_2026"),
        {"idler": idler, "veri_2026": veri_2026},
    ).all())
    if len(fiyatlar) != len(set(idler)):
        raise HTTPException(status_code=404, detail="İlan bulunamadı")
    gercek = fiyatlar[istek.ilan_id]

    # 3) Puanla
    sonuc = {"gercek_fiyat": gercek}
    model_tahmini = None
    if tip == "yuksek_dusuk":
        if istek.ilan_id_2 is None or istek.secilen_ilan_id not in (istek.ilan_id, istek.ilan_id_2):
            raise HTTPException(status_code=422, detail="yuksek_dusuk: ilan_id_2 ve secilen_ilan_id gerekli")
        pahali = max(idler, key=lambda i: fiyatlar[i])
        dogru = istek.secilen_ilan_id == pahali
        puan = YUKSEK_DUSUK_PUANI if dogru else 0
        sonuc |= {"gercek_fiyat_2": fiyatlar[istek.ilan_id_2], "dogru_mu": dogru}
    else:
        if istek.tahmin_fiyat is None:
            raise HTTPException(status_code=422, detail=f"{tip}: tahmin_fiyat gerekli")
        puan = fiyat_puani(istek.tahmin_fiyat, gercek)
        if tip == "modele_karsi":
            # Modelin bu ilanı HİÇ GÖRMEDEN yaptığı tahmin (egit.py'deki çapraz doğrulama).
            paket = tahmin_paketi() if veri_2026 else model_paketi()
            model_tahmini = paket["oof_tahminler"].get(abs(istek.ilan_id))
            if model_tahmini is None:
                raise HTTPException(status_code=409, detail="Bu ilanın model tahmini bulunamadı")
            sonuc |= {"model_tahmini": model_tahmini, "model_puani": fiyat_puani(model_tahmini, gercek)}

    # 4) Kaydet. Sıra numarası = bu oyundaki tur sayısı + 1 (kilit sayesinde güvenli).
    #    Alanların oyun tipine uygunluğunu bir kez daha veritabanındaki TRIGGER denetler.
    try:
        sira = db.execute(
            text("""
                INSERT INTO oyun_turlari
                    (oyun_id, sira, ilan_id, ilan_id_2, tahmin_fiyat, secilen_ilan_id, model_tahmini, puan)
                VALUES (:oyun_id,
                        (SELECT COALESCE(MAX(sira), 0) + 1 FROM oyun_turlari WHERE oyun_id = :oyun_id),
                        :ilan_id, :ilan_id_2, :tahmin_fiyat, :secilen, :model_tahmini, :puan)
                RETURNING sira
            """),
            {"oyun_id": oyun_id, "ilan_id": istek.ilan_id, "ilan_id_2": istek.ilan_id_2,
             "tahmin_fiyat": istek.tahmin_fiyat if tip != "yuksek_dusuk" else None,
             "secilen": istek.secilen_ilan_id if tip == "yuksek_dusuk" else None,
             "model_tahmini": model_tahmini, "puan": puan},
        ).scalar_one()
    except DBAPIError as hata:
        # Trigger'ın RAISE EXCEPTION mesajı ya da bir CHECK ihlali → kullanıcıya 422 olarak ilet.
        raise HTTPException(status_code=422, detail=str(hata.orig).split("\n")[0])

    # 5) Oyun bitti mi? yuksek_dusuk: ilk yanlışta. Diğerleri: TUR_SAYISI'na ulaşınca.
    bitti = (tip == "yuksek_dusuk" and not sonuc["dogru_mu"]) or (tip != "yuksek_dusuk" and sira >= TUR_SAYISI)
    if bitti:
        db.execute(text("UPDATE oyunlar SET bitis = now() WHERE id = :id"), {"id": oyun_id})

    # 6) Toplam puan: saklamıyoruz, VIEW'dan okuyoruz (tek doğruluk kaynağı).
    #    Aynı transaction içinde olduğumuz için az önce eklediğimiz tur da sayılır.
    toplam = db.execute(
        text("SELECT toplam_puan FROM oyun_skorlari WHERE oyun_id = :id"), {"id": oyun_id}
    ).scalar_one()

    # Fonksiyon hatasız biterse get_db_yazma COMMIT eder; yukarıda bir HTTPException olsaydı ROLLBACK.
    return TurSonucu(sira=sira, puan=puan, toplam_puan=toplam, oyun_bitti=bitti, **sonuc)


@router.post("/oyunlar/{oyun_id}/bitir", response_model=OyunOzeti)
def oyunu_bitir(oyun_id: int, db: Connection = Depends(get_db_yazma)):
    """Oyuncu oyunu yarıda bırakırsa. Bitmiş oyunlar liderlik tablosuna girer."""
    _oyunu_getir(db, oyun_id, kilitle=True)
    db.execute(text("UPDATE oyunlar SET bitis = now() WHERE id = :id"), {"id": oyun_id})
    return oyun_ozeti(oyun_id, db)


# --- Liderlik -------------------------------------------------------------------

@router.get("/liderlik", response_model=list[LiderlikSatiri])
def liderlik(oyun_tipi: OyunTipi | None = None,
             limit: int = Query(10, ge=1, le=100),   # Query(...): sorgu parametresine kural koymak
             db: Connection = Depends(get_db)):
    """En iyi oyunlar.  /liderlik?oyun_tipi=fiyat_tahmin&limit=10"""
    satirlar = db.execute(
        text("""
            SELECT sira, oyun_tipi, kullanici_adi, toplam_puan, tur_sayisi
            FROM liderlik
            WHERE CAST(:tip AS TEXT) IS NULL OR oyun_tipi = :tip
            ORDER BY oyun_tipi, sira
            LIMIT :limit
        """),
        {"tip": oyun_tipi, "limit": limit},
    ).mappings().all()
    return satirlar
