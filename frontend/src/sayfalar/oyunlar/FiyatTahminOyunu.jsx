import OyuncuGerekli from '../../bilesenler/OyuncuGerekli.jsx'
import { OYUN_ADLARI } from '../../bicim.js'

// YER TUTUCU — bu oyunu bir agent yazacak.
export default function FiyatTahminOyunu() {
  return (
    <>
      <h1>{OYUN_ADLARI.fiyat_tahmin}</h1>
      <OyuncuGerekli>
        {(oyuncu) => <p>Yapım aşamasında… (oyuncu: {oyuncu.kullanici_adi})</p>}
      </OyuncuGerekli>
    </>
  )
}
