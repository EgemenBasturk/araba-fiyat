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


# TODO (sen yaz): GET /ilanlar/rastgele için bir cevap modeli istersen buraya ekle.
# İpucu: ilan_detay görünümündeki sütunlardan ihtiyacın olanları alan olarak yaz:
#   class IlanOzeti(BaseModel):
#       ilan_id: int
#       marka: str
#       ...
# Sonra endpoint'te response_model=IlanOzeti de.
