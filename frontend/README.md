# Araba Fiyat — Arayüz

React + Vite (düz JavaScript). Backend: FastAPI (`api/`).

## Çalıştırma
1. Backend açık olmalı (kök klasörde): `.venv/bin/uvicorn api.main:app --reload` → http://127.0.0.1:8000
2. Bu klasörde:
   ```bash
   npm install      # ilk seferde
   npm run dev      # → http://localhost:5173
   ```
3. Tarayıcıda **http://localhost:5173** aç (API'nin CORS listesinde bu adres var).

Diğer komutlar: `npm run build` (üretim çıktısı `dist/`), `npm run lint` (oxlint).

API adresi farklıysa `frontend/.env.local` dosyasına yaz:
```
VITE_API_URL=http://127.0.0.1:8000
```

## Klasör yapısı
```
src/
  main.jsx          giriş noktası; BrowserRouter burada
  App.jsx           üst menü + sayfa yönlendirmeleri (Route)
  api.js            TÜM backend çağrıları (fetch); hata olursa ApiHatasi fırlatır (.durum = HTTP kodu, 0 = ağ hatası)
  bicim.js          TL / sayı / yüzde biçimlendirme (tr-TR)
  index.css         tüm stiller (düz CSS, renkler :root değişkenlerinde)
  bilesenler/       ortak bileşenler: FiyatGoster, Yukleniyor, HataMesaji
  sayfalar/         her sayfa bir dosya: AnaSayfa, Tahmin
```

## Yeni sayfa / oyun eklemek
1. `src/sayfalar/` altına bileşeni yaz (ör. `FiyatiTahminEt.jsx`).
2. Backend çağrısı gerekiyorsa `api.js`'e fonksiyon ekle (`rastgeleIlanGetir` hazır).
3. `App.jsx`'e `<Route path="/..." element={...} />` ekle.
4. `AnaSayfa.jsx`'teki `KARTLAR` listesinde ilgili karta `yol` ver, `yakinda`'yı kaldır.
