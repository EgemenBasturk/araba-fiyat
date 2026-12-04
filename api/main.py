"""FastAPI uygulamasının giriş noktası.

Çalıştırma (proje kök klasöründen):
    uvicorn api.main:app --reload
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.ayarlar import CORS_IZINLI_ADRESLER
from api.model import model_paketi
from api.routers import ilanlar, oyunlar, saglik, tahmin


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Uygulama açılırken modeli bir kez yükle: ilk kullanıcı yükleme süresini beklemesin,
    # model dosyası eksikse sunucu daha açılırken hata versin (ilk istekte değil).
    model_paketi()
    yield   # ← uygulama burada çalışır; yield'den sonrası kapanışta çalışırdı


app = FastAPI(
    lifespan=lifespan,
    title="Araba Fiyat API",
    description="İkinci el araba ilanları ve fiyat tahmini.",
    version="0.2.0",
)

# CORS: tarayıcı, farklı adresteki (localhost:5173) React sayfasının bu API'ye
# istek atmasına ancak bu izin varsa göz yumar.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_IZINLI_ADRESLER,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(saglik.router)
app.include_router(ilanlar.router)
app.include_router(tahmin.router)
app.include_router(oyunlar.router)
