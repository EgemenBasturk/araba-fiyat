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
    model: str | None = None
    tramer_var: bool | None = None
    cekis: str | None = None


class TahminCevabi(BaseModel):
    """POST /tahmin cevabı. Fiyatlar TL."""

    tahmin_fiyat: int
    alt_sinir: int
    ust_sinir: int


class IlanKarti(BaseModel):
    """Oyunda gösterilen araba kartı — FİYAT YOK (cevap verilmeden fiyat istemciye gitmemeli).
    ilan_detay görünümünde 30'a yakın sütun var; kartta gerekenleri seçiyoruz.
    response_model olarak verilince FastAPI fazladan sütunları (fiyat dahil!) cevaptan otomatik atar."""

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


class IlanOzeti(IlanKarti):
    """GET /ilanlar/rastgele cevabı: kart + fiyat.
    (IlanKarti) → kalıtım: IlanKarti'nın tüm alanları + fiyat. Alanları iki kez yazmıyoruz."""

    fiyat: int


class ModelBilgisi(BaseModel):
    """GET /tahmin/model cevabı: çalışan modelin kimliği."""

    model: str
    egitim_tarihi: str
    ilan_sayisi: int
    cv_medyan_hata_yuzde: float
    cv_mape_yuzde: float


# --- Oyunlar ---------------------------------------------------------------

OyunTipi = Literal["fiyat_tahmin", "yuksek_dusuk", "modele_karsi"]


class OyuncuIstegi(BaseModel):
    # pattern: sadece harf, rakam ve _ (boşluk, emoji vb. yok). DB'deki CHECK son savunma hattı,
    # burası ilk: hatalı istek veritabanına hiç gitmeden 422 alır.
    kullanici_adi: str = Field(min_length=3, max_length=20, pattern=r"^[A-Za-z0-9_çğıöşüÇĞİÖŞÜ]+$",
                               examples=["egemen"])


class Oyuncu(BaseModel):
    id: int
    kullanici_adi: str


class OyunBaslatIstegi(BaseModel):
    oyuncu_id: int
    oyun_tipi: OyunTipi


class Oyun(BaseModel):
    oyun_id: int
    oyun_tipi: OyunTipi
    tur_sayisi: int | None = Field(description="Kaç soru sorulacak; yuksek_dusuk'ta null (yanlışa kadar sürer)")


class Soru(BaseModel):
    """Sıradaki soru. yuksek_dusuk'ta 2 kart, diğerlerinde 1 kart."""

    sira: int
    kartlar: list[IlanKarti]


class TurIstegi(BaseModel):
    """Bir soruya verilen cevap. Hangi alanların dolu olacağı oyun tipine bağlı
    (bkz. sql/02_oyun.sql'deki tablo); yanlış kombinasyonu veritabanındaki trigger reddeder."""

    ilan_id: int
    ilan_id_2: int | None = None           # sadece yuksek_dusuk
    tahmin_fiyat: int | None = Field(default=None, gt=0)   # fiyat_tahmin, modele_karsi
    secilen_ilan_id: int | None = None     # sadece yuksek_dusuk: "bu daha pahalı" dediği ilan


class TurSonucu(BaseModel):
    sira: int
    puan: int
    gercek_fiyat: int
    gercek_fiyat_2: int | None = None      # yuksek_dusuk
    dogru_mu: bool | None = None           # yuksek_dusuk
    model_tahmini: int | None = None       # modele_karsi
    model_puani: int | None = None         # modele_karsi: model bu soruda kaç puan alırdı
    toplam_puan: int
    oyun_bitti: bool


class OyunOzeti(BaseModel):
    oyun_id: int
    kullanici_adi: str
    oyun_tipi: OyunTipi
    tur_sayisi: int
    toplam_puan: int
    bitti_mi: bool


class LiderlikSatiri(BaseModel):
    sira: int
    oyun_tipi: OyunTipi
    kullanici_adi: str
    toplam_puan: int
    tur_sayisi: int
