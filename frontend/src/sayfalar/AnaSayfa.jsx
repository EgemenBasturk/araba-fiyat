import { Link } from 'react-router-dom'

// Kartları veri olarak tutuyoruz: yeni bir oyun hazır olunca sadece
// "yol" ekleyip "yakinda"yı kaldırmak yeterli; JSX'e dokunmaya gerek yok.
const KARTLAR = [
  {
    baslik: 'Fiyat Tahmini',
    aciklama: 'Aracın özelliklerini gir, yapay zekâ modeli piyasa fiyatını tahmin etsin.',
    yol: '/tahmin',
  },
  {
    baslik: 'Fiyatı Tahmin Et',
    aciklama: 'Gerçek bir ilanı gör, fiyatını tahmin et; ne kadar yakınsan o kadar puan.',
    yol: '/oyun/fiyat-tahmin',
  },
  {
    baslik: 'Yüksek mi Düşük mü',
    aciklama: 'Sıradaki araç daha mı pahalı, daha mı ucuz? Seriyi ne kadar uzatabilirsin?',
    yol: '/oyun/yuksek-dusuk',
  },
  {
    baslik: 'Modele Karşı',
    aciklama: 'Aynı ilanı sen ve ML modeli tahmin edin; kim daha yakın?',
    yol: '/oyun/modele-karsi',
  },
]

export default function AnaSayfa() {
  return (
    <>
      <section className="giris">
        <h1>İkinci el araç fiyatları</h1>
        <p>Türkiye'deki 6.671 ilanla eğitilmiş bir modelle fiyat tahmin et ya da oyunlarla kendini dene.</p>
      </section>

      <div className="kartlar">
        {KARTLAR.map((kart) => {
          const icerik = (
            <>
              <h2>
                {kart.baslik}
                {kart.yakinda && <span className="etiket">yakında</span>}
              </h2>
              <p>{kart.aciklama}</p>
            </>
          )
          // Aktif kart <Link> (tıklanınca sayfa yenilenmeden gider), pasif kart düz <div>.
          // key: React'in listedeki öğeleri ayırt etmesi için benzersiz bir değer gerekir.
          return kart.yakinda ? (
            <div key={kart.baslik} className="kart pasif" aria-disabled="true">
              {icerik}
            </div>
          ) : (
            <Link key={kart.baslik} to={kart.yol} className="kart">
              {icerik}
            </Link>
          )
        })}
      </div>
    </>
  )
}
