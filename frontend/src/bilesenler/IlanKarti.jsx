import { hasarYaz, sayiYaz } from '../bicim.js'

// Oyunlarda gösterilen araç kartı. "ilan" = API'nin döndürdüğü IlanKarti (fiyat YOK).
// Fiyat göstermek istersen (cevaptan sonra) "altKisim" ile kartın altına istediğini ekle:
//   <IlanKarti ilan={k} altKisim={<FiyatGoster tutar={...} />} />
// onClick verilirse kart tıklanabilir olur (Yüksek mi Düşük mü'de seçim için).
export default function IlanKarti({ ilan, altKisim = null, onClick, secili = false, className = '' }) {
  const satirlar = [
    ['Yıl', ilan.yil],
    ['Kilometre', `${sayiYaz(ilan.km)} km`],
    ['Vites', ilan.vites],
    ['Yakıt', ilan.yakit],
    ['Kasa', ilan.kasa_tipi],
    ['Motor', [ilan.motor_hacmi && `${sayiYaz(ilan.motor_hacmi)} cc`, ilan.motor_gucu && `${sayiYaz(ilan.motor_gucu)} hp`]
      .filter(Boolean).join(' · ')],
    ['Renk', ilan.renk],
    ['Boyalı / değişen', `${ilan.boyali_parca} / ${ilan.degisen_parca} parça`],
    ['Hasar', hasarYaz(ilan.hasar_durumu)],
    ['Şehir', ilan.il],
  ].filter(([, deger]) => deger !== null && deger !== undefined && deger !== '')

  const Etiket = onClick ? 'button' : 'div' // tıklanabilirse gerçek <button>: klavyeyle de seçilebilsin
  return (
    <Etiket
      type={onClick ? 'button' : undefined}
      className={`ilan-karti ${onClick ? 'tiklanabilir' : ''} ${secili ? 'secili' : ''} ${className}`}
      onClick={onClick}
    >
      <h3>
        {ilan.marka} {ilan.seri}
        <small>{ilan.model}</small>
      </h3>
      <dl>
        {satirlar.map(([ad, deger]) => (
          <div key={ad}>
            <dt>{ad}</dt>
            <dd>{deger}</dd>
          </div>
        ))}
      </dl>
      {altKisim}
    </Etiket>
  )
}
