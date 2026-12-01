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


# --- Taslaklar: sen yazdıkça bu testleri gerçek beklentilerle değiştir. ---

def test_markalar_taslak():
    assert client.get("/markalar").status_code == 501


def test_seriler_taslak():
    assert client.get("/markalar/Renault/seriler").status_code == 501


def test_rastgele_ilan_taslak():
    assert client.get("/ilanlar/rastgele").status_code == 501


def test_tahmin_taslak():
    assert client.post("/tahmin", json=ORNEK_TAHMIN).status_code == 501


def test_tahmin_gecersiz_istek_422():
    """Pydantic doğrulaması: yanlış vites değeri → 422 (senin kodun hiç çalışmaz)."""
    hatali = {**ORNEK_TAHMIN, "vites": "Manuel"}
    assert client.post("/tahmin", json=hatali).status_code == 422
