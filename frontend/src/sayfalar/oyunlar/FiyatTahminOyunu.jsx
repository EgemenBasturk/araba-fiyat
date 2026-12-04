import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { oyunBaslat, soruGetir, turGonder } from '../../api.js'
import { OYUN_ADLARI, sayiYaz, yuzdeYaz } from '../../bicim.js'
import FiyatGoster from '../../bilesenler/FiyatGoster.jsx'
import HataMesaji from '../../bilesenler/HataMesaji.jsx'
import IlanKarti from '../../bilesenler/IlanKarti.jsx'
import LiderlikTablosu from '../../bilesenler/LiderlikTablosu.jsx'
import OyuncuGerekli from '../../bilesenler/OyuncuGerekli.jsx'
import Yukleniyor from '../../bilesenler/Yukleniyor.jsx'
import './FiyatTahminOyunu.css'

const OYUN_TIPI = 'fiyat_tahmin'

// --- Küçük yardımcılar (bileşen değil, düz fonksiyon) -------------------------

// Girişten sadece rakamları alır: "750.000 TL" → "750000". En fazla 10 hane (~10 milyar),
// çünkü daha uzun bir sayı zaten anlamsız ve JavaScript'te taşma riskine yaklaşır.
const rakamlariAyikla = (metin) => metin.replace(/\D/g, '').replace(/^0+/, '').slice(0, 10)

// Puanın rengi için sınıf adı. Puanı SUNUCU hesaplıyor; biz sadece rengini seçiyoruz.
const puanSinifi = (puan) => (puan >= 70 ? 'ft-iyi' : puan >= 40 ? 'ft-orta' : 'ft-kotu')

// Bir ilanı tabloda tek satırda göstermek için kısa ad.
const aracAdi = (ilan) => `${ilan.yil} ${ilan.marka} ${ilan.seri}`

// Oyun kaç turdan oluşuyor? Sunucu oyunBaslat cevabında söylüyor; gelmezse 10 varsayıyoruz.
const VARSAYILAN_TUR = 10

export default function FiyatTahminOyunu() {
  return (
    <>
      <h1>{OYUN_ADLARI[OYUN_TIPI]}</h1>
      <OyuncuGerekli>{(oyuncu) => <Oyun oyuncu={oyuncu} />}</OyuncuGerekli>
    </>
  )
}

// --- Oyunun kendisi ------------------------------------------------------------
//
// DURUM MAKİNESİ: Sayfa her an tam olarak bir "aşama"dadır ve ekranda ne çizileceğini bu belirler:
//
//   'baslangic' --Başla--> 'soru' --Gönder--> 'sonuc' --Sonraki--> 'soru' ... --(10. tur)--> 'bitti'
//                                                                                  |
//                                     'baslangic' <------------- Tekrar oyna ------+
//
// Neden ayrı ayrı "soruGosteriliyorMu", "sonucVarMi" gibi bayraklar yerine tek bir aşama?
// Bayraklar çoğalınca "ikisi birden true" gibi imkânsız durumlar oluşabilir; tek değişkenle olamaz.
// Yükleniyor ve hata ise aşamanın ÜSTÜNE binen geçici durumlar (her aşamada olabilirler).
function Oyun({ oyuncu }) {
  // useState: değeri değişince React bileşeni yeniden çizer. Ekranı etkileyen her şey burada.
  const [asama, setAsama] = useState('baslangic')
  const [oyunId, setOyunId] = useState(null)
  const [turSayisi, setTurSayisi] = useState(VARSAYILAN_TUR)
  const [soru, setSoru] = useState(null) // { sira, kartlar: [ilan] }
  const [girdi, setGirdi] = useState('') // sadece rakamlar ("750000"); ekranda "750.000" görünür
  const [sonuc, setSonuc] = useState(null) // turGonder cevabı
  const [turlar, setTurlar] = useState([]) // bitiş tablosu için: { ilan, tahmin, gercek, puan }
  const [toplamPuan, setToplamPuan] = useState(0)
  const [yukleniyor, setYukleniyor] = useState(false)
  const [hata, setHata] = useState('')
  const [liderlikYenile, setLiderlikYenile] = useState(0)

  // useRef: değişince yeniden çizim YAPMAYAN, hemen güncellenen bir kutu.
  // Çift tıklamayı engellemek için state yeterli değil: setYukleniyor(true) bir sonraki
  // çizimde etkili olur; çok hızlı iki tıklama ikisi de "yukleniyor = false" görebilir.
  // Ref ise anında true olur, ikinci tıklama hemen geri döner.
  const mesgul = useRef(false)

  // Her API çağrısını saran ortak fonksiyon: kilit, yükleniyor göstergesi ve hata yönetimi tek yerde.
  async function calistir(is) {
    if (mesgul.current) return
    mesgul.current = true
    setYukleniyor(true)
    setHata('')
    try {
      await is()
    } catch (h) {
      hatayiIsle(h)
    } finally {
      mesgul.current = false
      setYukleniyor(false)
    }
  }

  function hatayiIsle(h) {
    if (h.durum === 409) {
      // Oyun sunucuda zaten bitmiş (ör. başka sekmede bitti). Elimizdeki turlarla bitiş ekranına geç.
      setHata('Bu oyun zaten bitmiş. Sonuçlar aşağıda; yeni bir oyun başlatabilirsin.')
      setAsama('bitti')
      setLiderlikYenile((n) => n + 1)
    } else if (h.durum === 404 && h.message.startsWith('Oyuncu')) {
      // Tarayıcıda kayıtlı oyuncu veritabanında yoksa (ör. veritabanı sıfırlandı).
      setHata('Oyuncu kaydın bulunamadı. Yukarıdan "değiştir" ile yeniden giriş yap.')
    } else if (h.durum === 0) {
      setHata("Sunucuya ulaşılamadı. Backend (uvicorn) çalışıyor mu? Sonra tekrar dene.")
    } else {
      setHata(h.message)
    }
  }

  async function soruYukle(id) {
    const yeni = await soruGetir(id)
    setSoru(yeni)
    setGirdi('')
    setSonuc(null)
    setAsama('soru')
  }

  function baslat() {
    calistir(async () => {
      const oyun = await oyunBaslat(oyuncu.id, OYUN_TIPI)
      setOyunId(oyun.oyun_id)
      setTurSayisi(oyun.tur_sayisi ?? VARSAYILAN_TUR)
      setTurlar([])
      setToplamPuan(0)
      await soruYukle(oyun.oyun_id)
    })
  }

  function tahminGonder(e) {
    e.preventDefault() // form gönderimi sayfayı yenilemesin; Enter tuşu da bu yoldan gelir
    const tahmin = Number(girdi)
    if (!tahmin) {
      setHata('Önce bir fiyat yaz.')
      return
    }
    const ilan = soru.kartlar[0]
    calistir(async () => {
      const cevap = await turGonder(oyunId, { ilan_id: ilan.ilan_id, tahmin_fiyat: tahmin })
      setSonuc(cevap)
      setToplamPuan(cevap.toplam_puan)
      // Önceki diziyi değiştirmek yerine yenisini oluşturuyoruz ([...eski, yeni]);
      // React değişikliği "dizi referansı değişti mi?" diye anlar.
      setTurlar((eski) => [...eski, { ilan, tahmin, gercek: cevap.gercek_fiyat, puan: cevap.puan }])
      setAsama('sonuc')
    })
  }

  function sonraki() {
    if (sonuc.oyun_bitti) {
      setAsama('bitti')
      setLiderlikYenile((n) => n + 1) // LiderlikTablosu bu değer değişince listeyi yeniden çeker
      return
    }
    calistir(() => soruYukle(oyunId))
  }

  // --- Aşamaya göre çizim ---

  if (asama === 'baslangic') {
    return (
      <section className="ft-panel ft-baslangic">
        <h2>Nasıl oynanır?</h2>
        <ul>
          <li>{turSayisi} soru var. Her soruda gerçek bir ilanın bilgilerini göreceksin (fiyatı hariç).</li>
          <li>Aracın ilan fiyatını tahmin et. Ne kadar yakınsan o kadar puan:</li>
        </ul>
        <div className="ft-kural-izgara">
          <span className="ft-iyi">tam isabet → 100</span>
          <span className="ft-iyi">%10 sapma → 80</span>
          <span className="ft-orta">%25 sapma → 50</span>
          <span className="ft-kotu">%50+ sapma → 0</span>
        </div>
        <p className="soluk">En yüksek puan {sayiYaz(turSayisi * 100)}. Bitince liderlik tablosuna girersin.</p>
        <button type="button" onClick={baslat} disabled={yukleniyor} autoFocus>
          {yukleniyor ? 'Başlatılıyor…' : 'Başla'}
        </button>
        <HataMesaji mesaj={hata} />
      </section>
    )
  }

  if (asama === 'bitti') {
    return (
      <Bitis
        turlar={turlar}
        toplamPuan={toplamPuan}
        turSayisi={turSayisi}
        oyuncu={oyuncu}
        hata={hata}
        liderlikYenile={liderlikYenile}
        yukleniyor={yukleniyor}
        tekrarOyna={baslat}
      />
    )
  }

  // 'soru' ve 'sonuc' aşamaları aynı iskeleti paylaşır: üstte ilerleme, solda kart, sağda giriş/sonuç.
  if (!soru) return <Yukleniyor />
  const ilan = soru.kartlar[0]
  const sira = sonuc?.sira ?? soru.sira

  return (
    <>
      <div className="ft-ust-bilgi">
        <span>
          Soru <strong>{sira}</strong>/{turSayisi}
        </span>
        {/* İlerleme çubuğu: tamamlanan tur sayısı / toplam */}
        <div className="ft-ilerleme" aria-hidden="true">
          <div style={{ width: `${(turlar.length / turSayisi) * 100}%` }} />
        </div>
        <span>
          Puan: <strong>{sayiYaz(toplamPuan)}</strong>
        </span>
      </div>

      <div className="ft-duzen">
        <IlanKarti
          ilan={ilan}
          // Fiyat SADECE cevaptan sonra (sonuc aşamasında) kartın altına eklenir.
          altKisim={
            asama === 'sonuc' && (
              <div className="ft-kart-fiyat">
                <span>İlan fiyatı</span>
                <FiyatGoster tutar={sonuc.gercek_fiyat} />
              </div>
            )
          }
        />

        {asama === 'soru' ? (
          <form className="ft-panel ft-tahmin-formu" onSubmit={tahminGonder}>
            <label htmlFor="ft-tahmin">Bu araç kaç TL?</label>
            <div className="ft-girdi-kutusu">
              <input
                id="ft-tahmin"
                // key: soru değişince input'u sıfırdan oluştur → autoFocus her soruda yeniden çalışır.
                key={soru.sira}
                // type="number" yerine text + inputMode: number alanı "750.000" gibi ayıraçları kabul
                // etmez; inputMode="numeric" ise telefonda yine rakam klavyesini açar.
                type="text"
                inputMode="numeric"
                autoComplete="off"
                placeholder="ör. 750.000"
                // Kontrollü input: gösterilen değer state'ten gelir. Biz state'te sadece rakamları
                // tutuyoruz, ekrana binlik ayıraçla biçimleyip basıyoruz.
                value={girdi ? sayiYaz(Number(girdi)) : ''}
                onChange={(e) => setGirdi(rakamlariAyikla(e.target.value))}
                disabled={yukleniyor}
                autoFocus
              />
              <span className="ft-birim">TL</span>
            </div>
            <button disabled={yukleniyor || !girdi}>{yukleniyor ? 'Gönderiliyor…' : 'Tahmin et'}</button>
            <p className="not">Enter ile de gönderebilirsin.</p>
            <HataMesaji mesaj={hata} />
          </form>
        ) : (
          <TurSonucu
            sonuc={sonuc}
            tahmin={turlar.at(-1).tahmin}
            sonTurMu={sonuc.oyun_bitti}
            yukleniyor={yukleniyor}
            hata={hata}
            devam={sonraki}
          />
        )}
      </div>
    </>
  )
}

// Bir turun sonucu: gerçek fiyat, tahmin, yüzde fark ve puan.
function TurSonucu({ sonuc, tahmin, sonTurMu, yukleniyor, hata, devam }) {
  const gercek = sonuc.gercek_fiyat
  // Yüzde fark sadece GÖSTERİM için; puanı sunucu hesapladı (sonuc.puan).
  const fark = ((tahmin - gercek) / gercek) * 100
  const yon = Math.abs(fark) < 0.05 ? 'tam isabet' : fark > 0 ? 'yukarı' : 'aşağı'

  return (
    <section className="ft-panel ft-sonuc">
      <div className={`ft-puan ${puanSinifi(sonuc.puan)}`}>
        +{sonuc.puan}
        <small>puan</small>
      </div>
      <dl className="ft-karsilastirma">
        <div>
          <dt>Gerçek fiyat</dt>
          <dd><FiyatGoster tutar={gercek} /></dd>
        </div>
        <div>
          <dt>Senin tahminin</dt>
          <dd><FiyatGoster tutar={tahmin} /></dd>
        </div>
        <div>
          <dt>Fark</dt>
          <dd>
            {yon === 'tam isabet' ? 'Tam isabet!' : `%${yuzdeYaz(Math.abs(fark))} ${yon} `}
            {yon !== 'tam isabet' && <span className="ft-yon">{fark > 0 ? '▲' : '▼'}</span>}
          </dd>
        </div>
      </dl>
      {/* autoFocus: sonuç gelince odak bu düğmeye geçer, Enter'a basmak sonraki soruya götürür. */}
      <button type="button" onClick={devam} disabled={yukleniyor} autoFocus>
        {yukleniyor ? 'Yükleniyor…' : sonTurMu ? 'Sonuçları gör' : 'Sonraki soru'}
      </button>
      <HataMesaji mesaj={hata} />
    </section>
  )
}

// Oyun sonu ekranı: toplam puan, tur özeti, liderlik tablosu.
function Bitis({ turlar, toplamPuan, turSayisi, oyuncu, hata, liderlikYenile, yukleniyor, tekrarOyna }) {
  const enYuksek = turSayisi * 100
  return (
    <>
      <section className="ft-panel ft-bitis">
        <p className="soluk">Oyun bitti! Toplam puanın</p>
        <div className="ft-toplam">
          {sayiYaz(toplamPuan)}
          <small> / {sayiYaz(enYuksek)}</small>
        </div>
        <HataMesaji mesaj={hata} />
        <div className="ft-dugmeler">
          <button type="button" onClick={tekrarOyna} disabled={yukleniyor} autoFocus>
            {yukleniyor ? 'Başlatılıyor…' : 'Tekrar oyna'}
          </button>
          <Link to="/" className="ft-ikincil">Ana sayfa</Link>
        </div>
      </section>

      {turlar.length > 0 && (
        <section className="ft-panel">
          <h2>Turlar</h2>
          {/* Geniş tabloyu telefonda yatay kaydırılabilir bir kutuya koyuyoruz; sayfa taşmasın. */}
          <div className="ft-tablo-kutusu">
            <table className="ft-ozet">
              <thead>
                <tr><th>#</th><th>Araç</th><th>Gerçek</th><th>Tahmin</th><th>Puan</th></tr>
              </thead>
              <tbody>
                {turlar.map((t, i) => (
                  <tr key={i}>
                    <td>{i + 1}</td>
                    <td>{aracAdi(t.ilan)}</td>
                    <td><FiyatGoster tutar={t.gercek} /></td>
                    <td><FiyatGoster tutar={t.tahmin} /></td>
                    <td><span className={`ft-rozet ${puanSinifi(t.puan)}`}>{t.puan}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <section className="ft-panel">
        <h2>Liderlik tablosu</h2>
        <LiderlikTablosu oyunTipi={OYUN_TIPI} vurgulanacakAd={oyuncu.kullanici_adi} yenile={liderlikYenile} />
      </section>
    </>
  )
}
