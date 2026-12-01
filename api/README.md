# Araba Fiyat API

FastAPI ile yazılmış arka uç. Şu an sadece **iskelet**: `/saglik` çalışıyor,
diğer endpoint'ler `501 Not Implemented` döndüren taslaklar — onları sen yazacaksın.

## Çalıştırma

Proje **kök klasöründen** (`api/` içinden değil):

```bash
source /Users/azizegemenbasturk/araba-fiyat/.venv/bin/activate
uvicorn api.main:app --reload        # --reload: kodu kaydedince sunucu kendini yeniler
```

- http://127.0.0.1:8000/saglik → `{"durum": "ok", "veritabani": true}`
- http://127.0.0.1:8000/docs → FastAPI'nin otomatik ürettiği etkileşimli dokümantasyon
  (Swagger UI). Tüm endpoint'leri görür, "Try it out" ile tarayıcıdan istek atarsın.

Farklı veritabanı: `DATABASE_URL=postgresql+psycopg://... uvicorn api.main:app --reload`

Testler: `python -m pytest -v`

## Dosyalar

| Dosya | Görevi |
|---|---|
| `main.py` | Uygulamayı (`app`) oluşturur, CORS'u ayarlar, router'ları bağlar. |
| `ayarlar.py` | `DATABASE_URL` gibi ayarları ortam değişkeninden okur. |
| `db.py` | SQLAlchemy `engine` ve her isteğe bağlantı veren `get_db` dependency'si. |
| `semalar.py` | Pydantic modelleri: `TahminIstegi`, `TahminCevabi`. |
| `routers/saglik.py` | `GET /saglik` — çalışan tek endpoint, örnek olarak incele. |
| `routers/ilanlar.py` | **Taslak:** `/markalar`, `/markalar/{marka}/seriler`, `/ilanlar/rastgele` |
| `routers/tahmin.py` | **Taslak:** `POST /tahmin` |
| `../tests/test_saglik.py` | Testler; endpoint yazdıkça 501 testlerini gerçek beklentiyle değiştir. |

Taslaklardaki `# TODO (sen yaz):` yorumları ne yapılacağını, örnek SQL'i ve ipuçlarını anlatıyor.

## Kavramlar (birer cümle)

- **Router (`APIRouter`)**: Birbiriyle ilgili endpoint'leri ayrı dosyada toplayıp `app.include_router(...)` ile ana uygulamaya takmanı sağlar.
- **Dependency (`Depends`)**: Endpoint'in ihtiyaç duyduğu bir şeyi (ör. veritabanı bağlantısı) FastAPI'nin her istekte hazırlayıp parametre olarak vermesi ve iş bitince temizlemesidir.
- **Pydantic modeli**: Gelen/giden JSON'un alanlarını ve tiplerini tanımlayan sınıftır; FastAPI isteği buna göre doğrular ve hatalıysa otomatik 422 döner.
