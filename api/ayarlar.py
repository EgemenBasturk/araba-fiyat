"""Uygulama ayarları.

Ayarları kodun içine gömmek yerine ortam değişkeninden okuyoruz; böylece
başka bir bilgisayarda/sunucuda kodu değiştirmeden farklı veritabanı verebiliriz:

    DATABASE_URL=postgresql+psycopg://kullanici@sunucu/araba_fiyat uvicorn api.main:app
"""
import os

VARSAYILAN_DATABASE_URL = "postgresql+psycopg://localhost/araba_fiyat"

DATABASE_URL: str = os.environ.get("DATABASE_URL", VARSAYILAN_DATABASE_URL)

# React geliştirme sunucusu (Vite) bu adreste çalışacak.
CORS_IZINLI_ADRESLER: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
