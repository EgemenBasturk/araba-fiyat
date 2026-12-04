import { tlYaz } from '../../../bicim.js'
import { farkYaz, farkYuzde, turKazanani } from './turYardimci.js'

const KAZANAN_ETIKETI = { sen: 'Sen', model: 'Model', berabere: 'Berabere' }

// Oyun sonundaki tur tur özet tablosu.
// Telefonda tablo dar ekrana sığmayabilir; dışındaki div yatay kaydırmaya izin veriyor
// (sayfanın tamamı değil, sadece tablo kayar).
export default function TurTablosu({ turlar }) {
  return (
    <div className="mk-tablo-kap">
      <table className="mk-tablo">
        <thead>
          <tr>
            <th>#</th>
            <th>Araç</th>
            <th>Gerçek</th>
            <th>Sen</th>
            <th>Model</th>
            <th>Kazanan</th>
          </tr>
        </thead>
        <tbody>
          {turlar.map((t) => {
            const kazanan = turKazanani(t)
            return (
              <tr key={t.sira} className={`mk-satir-${kazanan}`}>
                <td>{t.sira}</td>
                <td>
                  {t.ilan.marka} {t.ilan.seri}
                  <small> {t.ilan.yil}</small>
                </td>
                <td>{tlYaz(t.gercek_fiyat)}</td>
                <td>
                  <b>{t.puan}</b>
                  <small> {farkYaz(farkYuzde(t.tahmin, t.gercek_fiyat))}</small>
                </td>
                <td>
                  <b>{t.model_puani}</b>
                  <small> {farkYaz(farkYuzde(t.model_tahmini, t.gercek_fiyat))}</small>
                </td>
                <td className="mk-kazanan-hucre">{KAZANAN_ETIKETI[kazanan]}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
