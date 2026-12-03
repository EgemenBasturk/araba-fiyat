"""Pydantic modelleri (şemalar).

Pydantic modeli = gelen/giden JSON'un "kalıbı". FastAPI bunları kullanarak:
- gelen isteği otomatik doğrular (yanlış tipte alan → 422 hatası),
- /docs sayfasında örnek JSON gösterir,
- cevabı bu kalıba göre süzer (response_model).

İzin verilen değerler sql/01_sema.sql'deki CHECK kısıtlarıyla aynıdır.
"""
from typing import Literal

from pydantic import BaseModel, Field

Vites = Literal["Düz", "Otomatik", "Yarı Otomatik"]
Yakit = Literal["Benzin", "Dizel", "LPG & Benzin", "Hibrit", "Elektrik"]
HasarDurumu = Literal["bilinmiyor", "yok", "belirtilmemis", "var", "agir_hasar"]


class TahminIstegi(BaseModel):
    """POST /tahmin isteğinin gövdesi."""

    marka: str = Field(examples=["Renault"])
    seri: str = Field(examples=["Clio"])
    yil: int = Field(ge=1950, le=2026, examples=[2018])
    km: int = Field(ge=0, examples=[85000])
    vites: Vites = Field(examples=["Düz"])
    yakit: Yakit = Field(examples=["Dizel"])
    kasa_tipi: str | None = Field(default=None, examples=["Hatchback/5"])
    motor_hacmi: float | None = Field(default=None, gt=0, description="cc", examples=[1461])
    motor_gucu: float | None = Field(default=None, gt=0, description="hp", examples=[90])
    boyali_parca: int = Field(default=0, ge=0, le=13)
    degisen_parca: int = Field(default=0, ge=0, le=13)
    hasar_durumu: HasarDurumu = "bilinmiyor"


class TahminCevabi(BaseModel):
    """POST /tahmin cevabı. Fiyatlar TL."""

    tahmin_fiyat: int
    alt_sinir: int
    ust_sinir: int


class IlanOzeti(BaseModel):
    """GET /ilanlar/rastgele cevabı: oyunda gösterilecek araba kartı.
    ilan_detay görünümünde 30'a yakın sütun var; kartta gerekenleri seçiyoruz.
    response_model olarak verilince FastAPI fazladan sütunları cevaptan otomatik atar."""

    ilan_id: int
    marka: str
    seri: str
    model: str
    il: str
    yil: int
    km: int
    vites: str | None
    yakit: str | None
    kasa_tipi: str | None
    renk: str | None
    motor_hacmi: float | None
    motor_gucu: float | None
    boyali_parca: int
    degisen_parca: int
    hasar_durumu: str
    fiyat: int


class ModelBilgisi(BaseModel):
    """GET /tahmin/model cevabı: çalışan modelin kimliği."""

    model: str
    egitim_tarihi: str
    ilan_sayisi: int
    cv_medyan_hata_yuzde: float
    cv_mape_yuzde: float
