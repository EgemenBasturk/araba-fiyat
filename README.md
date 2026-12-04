# Araba Fiyat Tahmini + Oyunlar

Türkiye ikinci el araç ilanlarıyla fiyat tahmini (ML) ve tahmin oyunları.
Plan ve durum: [PLAN.md](PLAN.md)

## Kurulum
1. Veri: Kaggle'dan [Car Prices Turkey](https://www.kaggle.com/datasets/omrfrk125/car-prices-turkey) indir,
   `car_prices_tr.csv` dosyasını `data/raw/` içine koy.
2. `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
3. PostgreSQL: `createdb araba_fiyat && psql araba_fiyat -f sql/01_sema.sql`
4. `.venv/bin/python src/temizle.py && .venv/bin/python src/yukle.py`
5. Modeli eğit: `.venv/bin/python src/egit.py` → `models/fiyat_modeli.joblib`
6. API: `.venv/bin/uvicorn api.main:app --reload` → http://127.0.0.1:8000/docs
7. Testler: `.venv/bin/python -m pytest -q`
8. Arayüz: `cd frontend && npm install && npm run dev` → http://localhost:5173 (ayrıntı: [frontend/README.md](frontend/README.md))
9. Oyun temizliği (yarıda bırakılan oyunları kapatır): `psql araba_fiyat -f sql/03_temizlik.sql` (bir kez),
   sonra cron ile 15 dakikada bir: `crontab -e` → `*/15 * * * * /Users/<sen>/araba-fiyat/scripts/temizlik.sh`
   Kayıtlar: `logs/temizlik.log`
