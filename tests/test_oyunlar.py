"""Oyun API testleri. Gerçek veritabanına YAZAR; her test kendi oyuncusunu oluşturur ve
test bitince siler (ON DELETE CASCADE sayesinde oyunları ve turları da gider)."""
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.db import engine
from api.main import app
from api.model import model_paketi, tahmin_paketi
from api.puanlama import TUR_SAYISI, fiyat_puani

client = TestClient(app)


def _fiyat(ilan_id):
    with engine.connect() as db:
        return db.execute(text("SELECT fiyat FROM ilanlar WHERE ilan_id = :i"), {"i": ilan_id}).scalar_one()


@pytest.fixture
def oyuncu():
    """Test için geçici oyuncu. yield'den sonrası test bitince çalışır (temizlik)."""
    ad = "test_" + uuid.uuid4().hex[:8]
    o = client.post("/oyuncular", json={"kullanici_adi": ad}).json()
    yield o
    with engine.begin() as db:
        db.execute(text("DELETE FROM oyuncular WHERE id = :id"), {"id": o["id"]})


def _baslat(oyuncu, tip):
    cevap = client.post("/oyunlar", json={"oyuncu_id": oyuncu["id"], "oyun_tipi": tip})
    assert cevap.status_code == 201
    return cevap.json()["oyun_id"]


# --- Puanlama (veritabanı gerekmez) ---

def test_fiyat_puani():
    assert fiyat_puani(100, 100) == 100
    assert fiyat_puani(110, 100) == 80
    assert fiyat_puani(75, 100) == 50
    assert fiyat_puani(300, 100) == 0      # negatif puan yok


# --- Oyuncu ---

def test_oyuncu_ayni_ad_ayni_id(oyuncu):
    tekrar = client.post("/oyuncular", json={"kullanici_adi": oyuncu["kullanici_adi"]}).json()
    assert tekrar["id"] == oyuncu["id"]


def test_oyuncu_gecersiz_ad_422():
    assert client.post("/oyuncular", json={"kullanici_adi": "ab"}).status_code == 422
    assert client.post("/oyuncular", json={"kullanici_adi": "boşluk var"}).status_code == 422


def test_olmayan_oyuncu_ile_oyun_404():
    cevap = client.post("/oyunlar", json={"oyuncu_id": 999_999_999, "oyun_tipi": "fiyat_tahmin"})
    assert cevap.status_code == 404


# --- Fiyatı Tahmin Et ---

def test_fiyat_tahmin_tam_oyun(oyuncu):
    oyun_id = _baslat(oyuncu, "fiyat_tahmin")
    gorulen = set()
    toplam = 0
    for sira in range(1, TUR_SAYISI + 1):
        soru = client.get(f"/oyunlar/{oyun_id}/soru").json()
        assert soru["sira"] == sira
        kart = soru["kartlar"][0]
        assert "fiyat" not in kart               # cevaptan önce fiyat sızmamalı!
        assert kart["ilan_id"] not in gorulen    # aynı ilan iki kez sorulmamalı
        gorulen.add(kart["ilan_id"])

        sonuc = client.post(f"/oyunlar/{oyun_id}/turlar",
                            json={"ilan_id": kart["ilan_id"], "tahmin_fiyat": 750_000}).json()
        assert sonuc["puan"] == fiyat_puani(750_000, sonuc["gercek_fiyat"])
        toplam += sonuc["puan"]
        assert sonuc["toplam_puan"] == toplam
        assert sonuc["oyun_bitti"] == (sira == TUR_SAYISI)

    # Bitmiş oyuna soru/cevap → 409
    assert client.get(f"/oyunlar/{oyun_id}/soru").status_code == 409
    ozet = client.get(f"/oyunlar/{oyun_id}").json()
    assert ozet["bitti_mi"] and ozet["tur_sayisi"] == TUR_SAYISI and ozet["toplam_puan"] == toplam

    # Bitmiş oyun liderlik tablosunda görünmeli
    liste = client.get("/liderlik", params={"oyun_tipi": "fiyat_tahmin", "limit": 100}).json()
    assert all(s["oyun_tipi"] == "fiyat_tahmin" for s in liste)


def test_fiyat_tahmin_eksik_alan_422_ve_kayit_yok(oyuncu):
    """tahmin_fiyat yok → 422, ve transaction geri alındığı için tur kaydedilmemeli."""
    oyun_id = _baslat(oyuncu, "fiyat_tahmin")
    kart = client.get(f"/oyunlar/{oyun_id}/soru").json()["kartlar"][0]
    assert client.post(f"/oyunlar/{oyun_id}/turlar", json={"ilan_id": kart["ilan_id"]}).status_code == 422
    assert client.get(f"/oyunlar/{oyun_id}").json()["tur_sayisi"] == 0


# --- Yüksek mi Düşük mü ---

def test_yuksek_dusuk_dogru_sonra_yanlis(oyuncu):
    oyun_id = _baslat(oyuncu, "yuksek_dusuk")

    def oyna(dogru_sec):
        a, b = (k["ilan_id"] for k in client.get(f"/oyunlar/{oyun_id}/soru").json()["kartlar"])
        assert max(_fiyat(a), _fiyat(b)) >= 1.15 * min(_fiyat(a), _fiyat(b)) * 0.999  # yeterince farklı
        pahali, ucuz = (a, b) if _fiyat(a) > _fiyat(b) else (b, a)
        return client.post(f"/oyunlar/{oyun_id}/turlar", json={
            "ilan_id": a, "ilan_id_2": b, "secilen_ilan_id": pahali if dogru_sec else ucuz}).json()

    s1 = oyna(dogru_sec=True)
    assert s1["dogru_mu"] and s1["puan"] == 10 and not s1["oyun_bitti"]
    s2 = oyna(dogru_sec=False)
    assert not s2["dogru_mu"] and s2["puan"] == 0 and s2["oyun_bitti"]
    assert s2["toplam_puan"] == 10


# --- Modele Karşı ---

def test_modele_karsi_model_tahmini_doner(oyuncu):
    oyun_id = _baslat(oyuncu, "modele_karsi")
    kart = client.get(f"/oyunlar/{oyun_id}/soru").json()["kartlar"][0]
    sonuc = client.post(f"/oyunlar/{oyun_id}/turlar",
                        json={"ilan_id": kart["ilan_id"], "tahmin_fiyat": 1_000_000}).json()
    ilan_id = kart["ilan_id"]
    with engine.connect() as db:
        veri_2026 = db.execute(text("SELECT EXISTS (SELECT 1 FROM ilanlar WHERE ilan_id < 0)")).scalar_one()
    assert (ilan_id < 0) == veri_2026
    paket = tahmin_paketi() if veri_2026 else model_paketi()
    assert sonuc["gercek_fiyat"] == _fiyat(ilan_id)
    assert sonuc["model_tahmini"] == paket["oof_tahminler"][abs(ilan_id)]
    assert sonuc["model_puani"] == fiyat_puani(sonuc["model_tahmini"], sonuc["gercek_fiyat"])


def test_liderlik_limit_dogrulama():
    assert client.get("/liderlik", params={"limit": 0}).status_code == 422
