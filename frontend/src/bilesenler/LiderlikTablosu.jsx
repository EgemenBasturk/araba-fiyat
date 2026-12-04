import { useEffect, useState } from 'react'
import { liderlikGetir } from '../api.js'
import { sayiYaz } from '../bicim.js'
import HataMesaji from './HataMesaji.jsx'
import Yukleniyor from './Yukleniyor.jsx'

// Bir oyun tipinin en iyi 10 oyunu. Oyun bitiş ekranında ve /liderlik sayfasında kullanılır.
// "yenile" değeri değişince (ör. oyun bitince) liste yeniden çekilir.
export default function LiderlikTablosu({ oyunTipi, vurgulanacakAd, yenile = 0 }) {
  const [satirlar, setSatirlar] = useState(null)
  const [hata, setHata] = useState('')

  useEffect(() => {
    let iptal = false
    liderlikGetir(oyunTipi, 10)
      .then((liste) => !iptal && setSatirlar(liste))
      .catch((h) => !iptal && setHata(h.message))
    return () => { iptal = true }
  }, [oyunTipi, yenile])

  if (hata) return <HataMesaji mesaj={hata} />
  if (!satirlar) return <Yukleniyor />
  if (satirlar.length === 0) return <p className="soluk">Henüz bitmiş oyun yok. İlk sen ol!</p>

  return (
    <table className="liderlik">
      <thead>
        <tr><th>#</th><th>Oyuncu</th><th>Puan</th><th>Tur</th></tr>
      </thead>
      <tbody>
        {satirlar.map((s, i) => (
          <tr key={i} className={s.kullanici_adi === vurgulanacakAd ? 'vurgu' : ''}>
            <td>{s.sira}</td>
            <td>{s.kullanici_adi}</td>
            <td>{sayiYaz(s.toplam_puan)}</td>
            <td>{s.tur_sayisi}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
