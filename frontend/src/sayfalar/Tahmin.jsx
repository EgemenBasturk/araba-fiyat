import { useEffect, useState } from 'react'
import {
  tahminKataloguGetir,
  modelBilgisiGetir,
  tahminAl,
} from '../api.js'
import { sayiYaz, tlYaz, yuzdeYaz } from '../bicim.js'
import FiyatGoster from '../bilesenler/FiyatGoster.jsx'
import HataMesaji from '../bilesenler/HataMesaji.jsx'
import Yukleniyor from '../bilesenler/Yukleniyor.jsx'

// --- Sabit seçenekler -------------------------------------------------------
// value: API'nin beklediği değer, etiket: kullanıcının gördüğü Türkçe metin.
const VITESLER = ['Düz', 'Otomatik', 'Yarı Otomatik']
const YAKITLAR = ['Benzin', 'Dizel', 'LPG & Benzin', 'Hibrit', 'Elektrik']
const KASA_TIPLERI = [
  'Sedan', 'Hatchback/5', 'Hatchback/3', 'Station wagon', 'Coupe',
  'MPV', 'Cabrio', 'Roadster', 'SUV', 'Pick-up',
]
const CEKIS_TIPLERI = ['Önden Çekiş', 'Arkadan İtiş', '4WD (Sürekli)', 'AWD (Elektronik)']
const HASAR_DURUMLARI = [
  { value: 'yok', etiket: 'Hasar kaydı yok' },
  { value: 'var', etiket: 'Hasar kaydı var' },
  { value: 'bilinmiyor', etiket: 'Bilinmiyor' },
]
const PARCA_SAYILARI = Array.from({ length: 14 }, (_, i) => i) // 0..13
const BU_YIL = new Date().getFullYear()

// Formun başlangıç hâli. Tüm değerleri metin (string) tutuyoruz çünkü <input>
// her zaman metin verir; sayıya çevirmeyi gönderirken tek yerde yapıyoruz.
const BOS_FORM = {
  marka: '',
  seri: '',
  model: '',
  yil: '',
  km: '',
  vites: 'Düz',
  yakit: 'Benzin',
  kasa_tipi: '',
  cekis: '',
  motor_hacmi: '',
  motor_gucu: '',
  boyali_parca: '0',
  degisen_parca: '0',
  hasar_durumu: 'yok',
}

// Formdaki metinleri API'nin beklediği JSON'a çevirir.
function istegeCevir(form) {
  return {
    ...form,
    model: form.model || null,
    tramer_var: form.hasar_durumu === 'bilinmiyor' ? null : form.hasar_durumu === 'var',
    yil: Number(form.yil),
    km: Number(form.km),
    // Boş bırakılan opsiyonel alanlar null gider (API "bilinmiyor" kabul eder).
    kasa_tipi: form.kasa_tipi || null,
    cekis: form.cekis || null,
    motor_hacmi: form.motor_hacmi ? Number(form.motor_hacmi) : null,
    motor_gucu: form.motor_gucu ? Number(form.motor_gucu) : null,
    boyali_parca: Number(form.boyali_parca),
    degisen_parca: Number(form.degisen_parca),
  }
}

// API hatasını kullanıcıya gösterilecek Türkçe cümleye çevirir.
function hataMetni(hata) {
  if (hata.durum === 0) return hata.message // ağ hatası: api.js zaten Türkçe yazdı
  if (hata.durum === 404) return `Bu araç için tahmin yapılamıyor: ${hata.message}`
  if (hata.durum === 422) return `Girilen bilgilerden biri geçersiz: ${hata.message}`
  return `Beklenmeyen bir hata oluştu: ${hata.message}`
}

export default function Tahmin() {
  // useState: bileşenin "hafızası". Değer değişince React bileşeni yeniden çizer.
  const [form, setForm] = useState(BOS_FORM)
  const [katalog, setKatalog] = useState({})
  const markalar = Object.keys(katalog)
  const seriler = Object.keys(katalog[form.marka] ?? {})
  const modeller = katalog[form.marka]?.[form.seri] ?? []
  const [modelBilgisi, setModelBilgisi] = useState(null)

  const [yukleniyor, setYukleniyor] = useState(false)
  const [sonuc, setSonuc] = useState(null)
  const [hata, setHata] = useState('')

  // useEffect(..., []): sadece sayfa ilk açıldığında bir kez çalışır.
  // Marka listesi ve model bilgisi değişmeyeceği için bir kez çekmek yeterli.
  useEffect(() => {
    tahminKataloguGetir()
      .then(setKatalog)
      .catch((h) => setHata(hataMetni(h)))
    modelBilgisiGetir()
      .then(setModelBilgisi)
      .catch(() => {}) // alt bilgi; gelmezse sayfa yine çalışsın
  }, [])

  // Tüm alanlar için tek değişiklik işleyicisi: input'un "name"i form'daki anahtarla aynı.
  function degistir(e) {
    const { name, value } = e.target
    setForm((onceki) => {
      const yeni = { ...onceki, [name]: value }
      // Marka değişince eski seri artık geçersiz → sıfırla.
      if (name === 'marka') yeni.seri = ''
      if (name === 'marka' || name === 'seri') yeni.model = ''
      return yeni
    })
  }

  async function gonder(e) {
    // Formun varsayılan davranışı sayfayı yenilemek; bunu engelliyoruz.
    e.preventDefault()
    setYukleniyor(true)
    setHata('')
    setSonuc(null)
    try {
      setSonuc(await tahminAl(istegeCevir(form)))
    } catch (h) {
      setHata(hataMetni(h))
    } finally {
      setYukleniyor(false)
    }
  }

  // Elektrikli araçta motor hacmi (cc) yoktur; bu yüzden o durumda zorunlu değil.
  const elektrikli = form.yakit === 'Elektrik'

  return (
    <>
      <h1>Fiyat Tahmini</h1>
      <p className="soluk">Aracın bilgilerini gir; model benzer ilanlara bakarak bir fiyat tahmin etsin.</p>

      <form className="form" onSubmit={gonder}>
        <label>
          Marka
          {/* "Controlled" input: değeri state'ten gelir, değişiklik state'e yazılır.
              Böylece formun gerçek hâli her zaman tek yerde (form state'inde) olur. */}
          <select name="marka" value={form.marka} onChange={degistir} required>
            <option value="">Seçin…</option>
            {markalar.map((m) => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>
        </label>

        <label>
          Seri
          <select
            name="seri"
            value={form.seri}
            onChange={degistir}
            required
            disabled={!form.marka || seriler.length === 0}
          >
            <option value="">{form.marka ? 'Seçin…' : 'Önce marka seçin'}</option>
            {seriler.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </label>

        <label>
          Model / donanım
          <select name="model" value={form.model} onChange={degistir} disabled={!form.seri}>
            <option value="">{form.seri ? 'Bilmiyorum' : 'Önce seri seçin'}</option>
            {modeller.map((m) => <option key={m}>{m}</option>)}
          </select>
        </label>

        <label>
          Yıl
          <input
            type="number" name="yil" value={form.yil} onChange={degistir}
            min="1950" max={Math.min(BU_YIL, 2026)} placeholder="ör. 2018" required
          />
        </label>

        <label>
          Kilometre
          <input
            type="number" name="km" value={form.km} onChange={degistir}
            min="0" step="1" placeholder="ör. 85000" required
          />
        </label>

        <label>
          Vites
          <select name="vites" value={form.vites} onChange={degistir}>
            {VITESLER.map((v) => <option key={v}>{v}</option>)}
          </select>
        </label>

        <label>
          Yakıt
          <select name="yakit" value={form.yakit} onChange={degistir}>
            {YAKITLAR.map((y) => <option key={y}>{y}</option>)}
          </select>
        </label>

        <label>
          Kasa tipi
          <select name="kasa_tipi" value={form.kasa_tipi} onChange={degistir}>
            <option value="">Bilmiyorum</option>
            {KASA_TIPLERI.map((k) => <option key={k}>{k}</option>)}
          </select>
        </label>

        <label>
          Çekiş tipi
          <select name="cekis" value={form.cekis} onChange={degistir}>
            <option value="">Bilmiyorum</option>
            {CEKIS_TIPLERI.map((tip) => <option key={tip}>{tip}</option>)}
          </select>
        </label>

        <label>
          Hasar durumu
          <select name="hasar_durumu" value={form.hasar_durumu} onChange={degistir}>
            {HASAR_DURUMLARI.map((h) => (
              <option key={h.value} value={h.value}>{h.etiket}</option>
            ))}
          </select>
        </label>

        <label>
          Motor hacmi (cc)
          <input
            type="number" name="motor_hacmi" value={form.motor_hacmi} onChange={degistir}
            min="1" step="1" placeholder={elektrikli ? 'Elektrikli: boş bırakılabilir' : 'ör. 1461'}
            required={!elektrikli}
          />
        </label>

        <label>
          Motor gücü (hp)
          <input
            type="number" name="motor_gucu" value={form.motor_gucu} onChange={degistir}
            min="1" step="1" placeholder="ör. 90" required
          />
        </label>

        <label>
          Boyalı parça sayısı
          <select name="boyali_parca" value={form.boyali_parca} onChange={degistir}>
            {PARCA_SAYILARI.map((n) => <option key={n}>{n}</option>)}
          </select>
        </label>

        <label>
          Değişen parça sayısı
          <select name="degisen_parca" value={form.degisen_parca} onChange={degistir}>
            {PARCA_SAYILARI.map((n) => <option key={n}>{n}</option>)}
          </select>
        </label>

        <p className="not tam-genislik">
          Motor hacmi ve gücü zorunlu: bu alanlar boşken model tahmini olduğundan yüksek veriyor.
          Ruhsatta veya ilanda yazar.
        </p>

        <button type="submit" className="tam-genislik" disabled={yukleniyor}>
          {yukleniyor ? 'Hesaplanıyor…' : 'Fiyatı tahmin et'}
        </button>
      </form>

      {yukleniyor && <Yukleniyor metin="Model hesaplıyor…" />}
      <HataMesaji mesaj={hata} />

      {sonuc && (
        <section className="sonuc" aria-live="polite">
          <div className="soluk">Tahmini fiyat</div>
          <FiyatGoster tutar={sonuc.tahmin_fiyat} className="buyuk" />
          <div>
            %80 ihtimalle {tlYaz(sonuc.alt_sinir)} – {tlYaz(sonuc.ust_sinir)} arası
          </div>
          <p className="not">
            Tahmin, Nisan 2026 ilan fiyatlarını yansıtır.
          </p>
        </section>
      )}

      {modelBilgisi && (
        <footer className="model-bilgisi">
          {/* "LightGBM (7 yaprak, 1000 ağaç)" → sadece "LightGBM" */}
          {modelBilgisi.model.split(' (')[0]} · {sayiYaz(modelBilgisi.ilan_sayisi)} ilan ·
          tipik hata ~%{yuzdeYaz(modelBilgisi.cv_medyan_hata_yuzde)}
        </footer>
      )}
    </>
  )
}
