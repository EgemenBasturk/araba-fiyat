import { tlYaz } from '../../../bicim.js'
import { farkYaz, farkYuzde } from './turYardimci.js'

// Gerçek fiyat, oyuncunun tahmini ve modelin tahmini aynı ölçekli yatay eksenlerde.
// Her değer kendi "şeridinde" duruyor: değerler birbirine çok yakın olsa bile etiketler
// üst üste binmesin diye (tek eksende üç etiket çakışırdı, özellikle telefonda).
// Her şeritte ince dikey çizgi = gerçek fiyat; renkli çubuk = tahminin gerçekten sapması.
// Kütüphane yok: konumlar yüzde olarak hesaplanıp CSS "left/width" ile veriliyor.
export default function KarsilastirmaEkseni({ gercek, tahmin, model, puan, modelPuani }) {
  // Ölçek: üç değerin en küçüğü ile en büyüğü arası, iki yana biraz pay bırakarak.
  const enKucuk = Math.min(gercek, tahmin, model)
  const enBuyuk = Math.max(gercek, tahmin, model)
  const pay = Math.max((enBuyuk - enKucuk) * 0.12, gercek * 0.03) // hepsi aynıysa da pay olsun
  const alt = enKucuk - pay
  const ust = enBuyuk + pay
  const konum = (deger) => ((deger - alt) / (ust - alt)) * 100 // 0–100 arası yüzde

  const gercekKonum = konum(gercek)

  const seritler = [
    { anahtar: 'gercek', ad: 'Gerçek fiyat', deger: gercek },
    { anahtar: 'sen', ad: 'Senin tahminin', deger: tahmin, puan },
    { anahtar: 'model', ad: 'Modelin tahmini', deger: model, puan: modelPuani },
  ]

  return (
    <div className="mk-eksen">
      {seritler.map((s) => {
        const k = konum(s.deger)
        return (
          <div key={s.anahtar} className={`mk-serit mk-serit-${s.anahtar}`}>
            <div className="mk-serit-baslik">
              <span className="mk-serit-ad">{s.ad}</span>
              <strong>{tlYaz(s.deger)}</strong>
              {s.puan !== undefined && (
                <span className="mk-serit-detay">
                  {farkYaz(farkYuzde(s.deger, gercek))} · <b>{s.puan} puan</b>
                </span>
              )}
            </div>
            <div className="mk-iz" aria-hidden="true">
              <span className="mk-gercek-cizgi" style={{ left: `${gercekKonum}%` }} />
              {s.anahtar !== 'gercek' && (
                <span
                  className="mk-sapma"
                  style={{ left: `${Math.min(k, gercekKonum)}%`, width: `${Math.abs(k - gercekKonum)}%` }}
                />
              )}
              <span className="mk-nokta" style={{ left: `${k}%` }} />
            </div>
          </div>
        )
      })}
    </div>
  )
}
