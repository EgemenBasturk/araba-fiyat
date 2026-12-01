"""Sağlık kontrolü: API ayakta mı, veritabanına ulaşabiliyor mu?"""
from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from api.db import engine

router = APIRouter(tags=["sağlık"])


@router.get("/saglik")
def saglik() -> dict:
    # Burada Depends(get_db) KULLANMIYORUZ: veritabanı kapalıysa dependency
    # hata fırlatır ve 500 döner. Biz ise "veritabani": false demek istiyoruz.
    try:
        with engine.connect() as baglanti:
            baglanti.execute(text("SELECT 1"))
        veritabani = True
    except SQLAlchemyError:
        veritabani = False
    return {"durum": "ok", "veritabani": veritabani}
