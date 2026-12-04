import { OYUN_ADLARI } from '../bicim.js'
import LiderlikTablosu from '../bilesenler/LiderlikTablosu.jsx'
import { kayitliOyuncu } from '../oyuncu.js'

// Her oyun tipi için ayrı tablo. Object.entries → [["fiyat_tahmin", "Fiyatı Tahmin Et"], ...]
export default function Liderlik() {
  const ad = kayitliOyuncu()?.kullanici_adi
  return (
    <>
      <h1>Liderlik tablosu</h1>
      <div className="liderlik-izgara">
        {Object.entries(OYUN_ADLARI).map(([tip, baslik]) => (
          <section key={tip}>
            <h2>{baslik}</h2>
            <LiderlikTablosu oyunTipi={tip} vurgulanacakAd={ad} />
          </section>
        ))}
      </div>
    </>
  )
}
