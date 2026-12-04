import { useState } from 'react'
import { oyuncuOlustur } from '../api.js'
import { kayitliOyuncu, oyuncuyuKaydet, oyuncuyuSil } from '../oyuncu.js'
import HataMesaji from './HataMesaji.jsx'

// Oyun sayfalarını saran bileşen: oyuncu adı yoksa önce ad sorar, varsa oyunu gösterir.
// Kullanım (her oyun sayfasında):
//
//   <OyuncuGerekli>
//     {(oyuncu) => <Oyun oyuncu={oyuncu} />}
//   </OyuncuGerekli>
//
// children bir FONKSİYON ("render prop"): oyuncu hazır olunca onu oyuna parametre olarak veriyoruz.
export default function OyuncuGerekli({ children }) {
  const [oyuncu, setOyuncu] = useState(kayitliOyuncu)
  const [ad, setAd] = useState('')
  const [hata, setHata] = useState('')
  const [gonderiliyor, setGonderiliyor] = useState(false)

  async function gonder(e) {
    e.preventDefault() // form gönderilince sayfanın yenilenmesini engelle
    setHata('')
    setGonderiliyor(true)
    try {
      const yeni = await oyuncuOlustur(ad.trim())
      oyuncuyuKaydet(yeni)
      setOyuncu(yeni)
    } catch (h) {
      setHata(h.durum === 422 ? 'Ad 3–20 karakter olmalı; sadece harf, rakam ve _ kullanılabilir.' : h.message)
    } finally {
      setGonderiliyor(false)
    }
  }

  if (oyuncu) {
    return (
      <>
        <p className="oyuncu-bilgisi">
          Oyuncu: <strong>{oyuncu.kullanici_adi}</strong>{' '}
          <button type="button" className="baglanti-dugme" onClick={() => { oyuncuyuSil(); setOyuncu(null) }}>
            değiştir
          </button>
        </p>
        {children(oyuncu)}
      </>
    )
  }

  return (
    <form className="oyuncu-formu" onSubmit={gonder}>
      <label>
        Oyuncu adın (liderlik tablosunda görünecek)
        <input value={ad} onChange={(e) => setAd(e.target.value)} minLength={3} maxLength={20} required autoFocus />
      </label>
      <button disabled={gonderiliyor}>Başla</button>
      <HataMesaji mesaj={hata} />
    </form>
  )
}
