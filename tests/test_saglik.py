"""API testleri. Çalıştırma (kök klasörden):  python -m pytest -v"""
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from api.main import app

client = TestClient(app)

ORNEK_TAHMIN = {
    "marka": "Renault", "seri": "Clio", "yil": 2018, "km": 85000,
    "vites": "Düz", "yakit": "Dizel", "kasa_tipi": "Hatchback/5",
    "motor_hacmi": 1461, "motor_gucu": 90,
    "boyali_parca": 1, "degisen_parca": 0, "hasar_durumu": "yok",
}


def test_saglik_ok():
    cevap = client.get("/saglik")
    assert cevap.status_code == 200
    govde = cevap.json()
    assert govde["durum"] == "ok"
    assert isinstance(govde["veritabani"], bool)


def test_saglik_veritabani_kapaliyken_false(monkeypatch):
    """Veritabanına bağlanılamazsa endpoint çökmemeli, veritabani=false demeli."""
    def bozuk_baglanti():
        raise OperationalError("SELECT 1", {}, Exception("bağlantı yok"))

    monkeypatch.setattr("api.routers.saglik.engine.connect", bozuk_baglanti)
    cevap = client.get("/saglik")
    assert cevap.status_code == 200
    assert cevap.json() == {"durum": "ok", "veritabani": False}


# --- İlanlar ---

def test_markalar_alfabetik_liste():
    cevap = client.get("/markalar")
    assert cevap.status_code == 200
    markalar = cevap.json()
    assert "Renault" in markalar
    # Alfabetik mi? PostgreSQL büyük/küçük harfe bakmadan sıralar ("Bentley" < "BMW"),
    # Python'un sorted()'ı ise büyük harfi öne alır ("BMW" < "Bentley").
    # Bu yüzden Python'da da harfleri küçültüp karşılaştırıyoruz (key=str.lower).
    assert markalar == sorted(markalar, key=str.lower)


def test_seriler_renault():
    cevap = client.get("/markalar/Renault/seriler")
    assert cevap.status_code == 200
    assert "Clio" in cevap.json()


def test_seriler_olmayan_marka_404():
    assert client.get("/markalar/OlmayanMarka/seriler").status_code == 404


def test_seriler_sql_injection_denemesi_zararsiz():
    """Yer tutucu sayesinde bu metin SQL olarak değil, sıradan bir marka adı olarak aranır."""
    cevap = client.get("/markalar/x' OR '1'='1/seriler")
    assert cevap.status_code == 404


def test_rastgele_ilan_kart_alanlari():
    cevap = client.get("/ilanlar/rastgele")
    assert cevap.status_code == 200
    ilan = cevap.json()
    assert {"marka", "seri", "yil", "km", "fiyat"} <= ilan.keys()
    assert "tramer_tutari" not in ilan       # response_model fazladan sütunları attı mı?


def test_rastgele_ilan_marka_filtresi():
    for _ in range(5):
        assert client.get("/ilanlar/rastgele", params={"marka": "BMW"}).json()["marka"] == "BMW"


# --- Tahmin ---

def test_tahmin_mantikli_aralik():
    cevap = client.post("/tahmin", json=ORNEK_TAHMIN)
    assert cevap.status_code == 200
    t = cevap.json()
    assert t["alt_sinir"] <= t["tahmin_fiyat"] <= t["ust_sinir"]
    assert 100_000 < t["tahmin_fiyat"] < 5_000_000   # 2018 Clio için makul bir aralık


def test_tahmin_bilinmeyen_seri_404():
    istek = {**ORNEK_TAHMIN, "seri": "OlmayanSeri"}
    assert client.post("/tahmin", json=istek).status_code == 404


def test_tahmin_gecersiz_istek_422():
    """Pydantic doğrulaması: yanlış vites değeri → 422 (senin kodun hiç çalışmaz)."""
    hatali = {**ORNEK_TAHMIN, "vites": "Manuel"}
    assert client.post("/tahmin", json=hatali).status_code == 422


# --- ML modeli ile tahmin (src/egit.py ile üretilen model gerekli) ---
# Kesin fiyatları test etmiyoruz (model yeniden eğitilince değişir). Bunun yerine
# her makul modelin uyması gereken KURALLARI test ediyoruz: daha yeni araç daha pahalı vb.

def _fiyat(**degisiklik):
    cevap = client.post("/tahmin", json={**ORNEK_TAHMIN, **degisiklik})
    assert cevap.status_code == 200
    return cevap.json()["tahmin_fiyat"]


def test_model_yeni_arac_daha_pahali():
    assert _fiyat(yil=2012) < _fiyat(yil=2018) < _fiyat(yil=2024)


def test_model_cok_km_daha_ucuz():
    assert _fiyat(km=20_000) > _fiyat(km=150_000) > _fiyat(km=250_000)


def test_model_degisen_parca_fiyati_dusurur():
    assert _fiyat(degisen_parca=0) > _fiyat(degisen_parca=5)


def test_model_bos_motor_bilgisiyle_calisir():
    """motor_hacmi/gücü opsiyonel: boş gelince model NaN ile tahmin yapabilmeli."""
    assert _fiyat(motor_hacmi=None, motor_gucu=None, kasa_tipi=None) > 0


def test_tahmin_marka_seri_uyumsuz_404():
    """Seri adı var (Clio) ama o markaya ait değil → tanımadığımız bir araç."""
    istek = {**ORNEK_TAHMIN, "marka": "BMW"}
    assert client.post("/tahmin", json=istek).status_code == 404


def test_model_bilgisi():
    bilgi = client.get("/tahmin/model").json()
    assert bilgi["ilan_sayisi"] > 6000
    assert 0 < bilgi["cv_medyan_hata_yuzde"] < 15


def test_model_monoton_parca_ve_km():
    """Monoton kısıtlar (ozellikler.MONOTON): boyalı/değişen parça ya da km artınca fiyat ASLA artmamalı.
    Kısıtsız modelde ilanların ~%30'unda bu bozuluyordu (03_iyilestirme.ipynb)."""
    for alan, degerler in [("boyali_parca", range(0, 7)), ("degisen_parca", range(0, 7)),
                           ("km", range(10_000, 300_001, 29_000))]:
        fiyatlar = [_fiyat(**{alan: d}) for d in degerler]
        assert fiyatlar == sorted(fiyatlar, reverse=True), f"{alan}: {fiyatlar}"
