"""FastAPI uygulamasının giriş noktası.

Çalıştırma (proje kök klasöründen):
    uvicorn api.main:app --reload
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.ayarlar import CORS_IZINLI_ADRESLER
from api.routers import ilanlar, saglik, tahmin

app = FastAPI(
    title="Araba Fiyat API",
    description="İkinci el araba ilanları ve fiyat tahmini.",
    version="0.1.0",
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
