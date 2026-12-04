import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { oyunBaslat, oyunOzeti, soruGetir, turGonder } from '../../api.js'
import { OYUN_ADLARI, sayiYaz } from '../../bicim.js'
import HataMesaji from '../../bilesenler/HataMesaji.jsx'
import IlanKarti from '../../bilesenler/IlanKarti.jsx'
import LiderlikTablosu from '../../bilesenler/LiderlikTablosu.jsx'
import OyuncuGerekli from '../../bilesenler/OyuncuGerekli.jsx'
import Yukleniyor from '../../bilesenler/Yukleniyor.jsx'
import KarsilastirmaEkseni from './modele-karsi/KarsilastirmaEkseni.jsx'
import TurTablosu from './modele-karsi/TurTablosu.jsx'
import { skorlariHesapla, turKazanani } from './modele-karsi/turYardimci.js'
import './ModeleKarsiOyunu.css'

const OYUN_TIPI = 'modele_karsi'
const TUR_SAYISI = 10

// Sayfa: önce oyuncu adı (OyuncuGerekli), sonra oyunun kendisi.
export default function ModeleKarsiOyunu() {
  return (
    <>
      <h1>{OYUN_ADLARI.modele_karsi}</h1>
      <p className="soluk">Aynı ilana sen de fiyat biç, makine öğrenmesi modeli de. Kim daha yakın?</p>
      <OyuncuGerekli>{(oyuncu) => <Oyun oyuncu={oyuncu} />}</OyuncuGerekli>
    </>
  )
}

// "Model kopya çekiyor mu?" sorusunun cevabı. <details>: tarayıcının kendi aç/kapa kutusu,
// JavaScript ya da state gerekmez.
function AdillikNotu({ acik = false }) {
  return (
    <details className="mk-adillik" open={acik}>
      <summary>Nasıl adil?</summary>
      <p>
        Modelin tahmini, o ilanı eğitimde <strong>hiç görmemiş</strong> bir modelden gelir
        (çapraz doğrulama: veri 5 parçaya bölünür, her parça diğer 4 parçayla eğitilen modelle
        tahmin edilir). Yani model cevabı ezbere bilmiyor, kopya çekmiyor. Modelin tipik hatası
        yaklaşık <strong>%7</strong> — yenmesi kolay değil!
      </p>
    </details>
  )
}

// Üstteki skor tabelası: tur galibiyetleri + toplam puanlar.
function SkorTabelasi({ skor, toplamPuan }) {
  return (
    <div className="mk-tabela" aria-label="Skor">
      <div className="mk-tabela-taraf mk-renk-sen">
        <span>Sen</span>
        <strong>{skor.sen}</strong>
        <small>{sayiYaz(toplamPuan)} puan</small>
      </div>
      <span className="mk-tabela-ayrac">–</span>
      <div className="mk-tabela-taraf mk-renk-model">
        <span>Model</span>
        <strong>{skor.model}</strong>
        <small>{sayiYaz(skor.modelToplam)} puan</small>
      </div>
    </div>
  )
}

// API hatasını Türkçe ve anlaşılır bir cümleye çevirir.
function hataMetni(h) {
  if (h.durum === 0) return h.message // ağ hatası: api.js zaten Türkçe yazdı
  if (h.durum === 404 && h.message.startsWith('Oyuncu')) {
    return "Oyuncu kaydın bulunamadı. Üstteki 'değiştir' ile yeniden giriş yap."
  }
  return `Bir sorun oluştu: ${h.message}`
}

// Oyunun kendisi.
//
// DURUM MAKİNESİ: sayfa her an tam olarak bir "aşama"da durur ve hangi ekranın çizileceğine
// bu karar verir. Böylece "soru da açık, sonuç da açık" gibi tutarsız hâller oluşamaz:
//
//   baslangic ──Başla──▶ soru ──Gönder──▶ sonuc ──Sonraki──▶ soru … (10 tur) ──▶ bitti
//                                                                        bitti ──Tekrar oyna──▶ soru
function Oyun({ oyuncu }) {
  // useState: bileşenin hafızası. set… ile değiştirince React ekranı yeniden çizer.
  const [asama, setAsama] = useState('baslangic')
  const [oyunId, setOyunId] = useState(null)
  const [soru, setSoru] = useState(null) // { sira, ilan } — null ise soru yükleniyor
  const [girdi, setGirdi] = useState('') // sadece rakamlar ("1250000"); ekranda noktalı gösterilir
  const [turlar, setTurlar] = useState([]) // her tur: sunucu cevabı + ilan + oyuncunun tahmini
  const [toplamPuan, setToplamPuan] = useState(0) // sunucunun söylediği toplam (biz hesaplamıyoruz)
  const [mesgul, setMesgul] = useState(false)
  const [hata, setHata] = useState('')
  const [bilgi, setBilgi] = useState('')
  const [liderlikYenile, setLiderlikYenile] = useState(0)

  // Çift tıklama kilidi. Neden state değil de useRef? setMesgul(true) ekranı ancak bir sonraki
  // çizimde günceller; çok hızlı iki tıklama ikisi de "mesgul = false" görebilir. useRef'in
  // değeri ise anında değişir ve değişince yeniden çizim tetiklemez — tam bir kilit gibi.
  const kilit = useRef(false)

  // Türetilmiş değer: skorları ayrı bir state'te tutmuyoruz, her çizimde turlardan hesaplıyoruz.
  // (Aynı bilgiyi iki state'te tutmak, birini güncelleyip ötekini unutma riskidir.)
  const skor = skorlariHesapla(turlar)
  const sonTur = turlar.at(-1)

  // Tüm sunucu işlemlerini saran yardımcı: kilit, yükleniyor, hata ve 409'u tek yerde ele alır.
  async function islem(fn) {
    if (kilit.current) return
    kilit.current = true
    setMesgul(true)
    setHata('')
    try {
      await fn()
    } catch (h) {
      if (h.durum === 409) await bitmisOyunuKapat()
      else setHata(hataMetni(h))
    } finally {
      kilit.current = false
      setMesgul(false)
    }
  }

  // 409 = sunucuya göre bu oyun zaten bitmiş (ör. başka sekmede bitirildi). Özeti alıp bitişe geç.
  async function bitmisOyunuKapat() {
    setBilgi('Bu oyun sunucuda zaten bitmiş görünüyor; son durumu gösteriyoruz.')
    try {
      const ozet = await oyunOzeti(oyunId)
      setToplamPuan(ozet.toplam_puan)
    } catch {
      // özet de alınamazsa elimizdeki son toplamla devam
    }
    setAsama('bitti')
    setLiderlikYenile((n) => n + 1)
  }

  async function soruyuGetir(id) {
    setSoru(null)
    setGirdi('')
    const s = await soruGetir(id)
    setSoru({ sira: s.sira, ilan: s.kartlar[0] })
  }

  // Yeni oyun (hem ilk "Başla" hem "Tekrar oyna").
  const basla = () =>
    islem(async () => {
      const oyun = await oyunBaslat(oyuncu.id, OYUN_TIPI)
      setOyunId(oyun.oyun_id)
      setTurlar([])
      setToplamPuan(0)
      setBilgi('')
      setAsama('soru')
      await soruyuGetir(oyun.oyun_id)
    })

  function gonder(e) {
    e.preventDefault() // form gönderilince sayfa yenilenmesin
    const tahmin = Number(girdi)
    if (!tahmin) {
      setHata('Önce bir fiyat tahmini yaz.')
      return
    }
    const ilan = soru.ilan
    islem(async () => {
      const cevap = await turGonder(oyunId, { ilan_id: ilan.ilan_id, tahmin_fiyat: tahmin })
      // Modelin tahmini İLK KEZ burada, oyuncu tahminini gönderdikten sonra geliyor.
      // Fonksiyonlu set (t => ...): önceki listenin en güncel hâlinin üzerine ekle.
      setTurlar((t) => [...t, { ...cevap, ilan, tahmin }])
      setToplamPuan(cevap.toplam_puan)
      setAsama('sonuc')
    })
  }

  function sonraki() {
    if (sonTur.oyun_bitti) {
      setAsama('bitti')
      setLiderlikYenile((n) => n + 1) // LiderlikTablosu bu değer değişince listeyi yeniden çeker
      return
    }
    islem(async () => {
      setAsama('soru')
      await soruyuGetir(oyunId)
    })
  }

  // Fiyat girişi: rakam dışındakileri at, ekranda binlik ayıraçla göster (1.250.000).
  function girdiDegisti(e) {
    const rakamlar = e.target.value.replace(/\D/g, '').replace(/^0+/, '').slice(0, 10)
    setGirdi(rakamlar)
  }

  // --- Aşamalara göre ekranlar ---

  if (asama === 'baslangic') {
    return (
      <section className="mk-kutu">
        <h2>Kurallar</h2>
        <ul className="mk-kurallar">
          <li>{TUR_SAYISI} soru. Her soruda bir ilanın özelliklerini görürsün (fiyat gizli).</li>
          <li>Fiyatı tahmin et. Aynı ilanı LightGBM modeli de tahmin ediyor.</li>
          <li>
            Modelin tahmini <strong>sen gönderdikten sonra</strong> açıklanır.
          </li>
          <li>Puan yüzde hataya göre: %0 hata 100 puan, %10 → 80, %25 → 50, %50 ve üstü 0.</li>
          <li>Kimin puanı yüksekse turu o kazanır. Liderlik tablosuna senin toplam puanın girer.</li>
        </ul>
        <AdillikNotu acik />
        <button className="mk-ana-dugme" onClick={basla} disabled={mesgul}>
          {mesgul ? 'Başlıyor…' : 'Başla'}
        </button>
        <HataMesaji mesaj={hata} />
      </section>
    )
  }

  if (asama === 'bitti') {
    let baslik
    if (skor.sen > skor.model) baslik = `Modeli ${skor.sen}–${skor.model} yendin!`
    else if (skor.sen < skor.model) baslik = `Model kazandı ${skor.model}–${skor.sen}`
    else baslik = `Berabere: ${skor.sen}–${skor.model}`

    return (
      <section className="mk-bitti">
        {bilgi && <p className="mk-bilgi">{bilgi}</p>}
        <h2 className={`mk-bitti-baslik mk-bitti-${skor.sen > skor.model ? 'sen' : skor.sen < skor.model ? 'model' : 'berabere'}`}>
          {baslik}
        </h2>
        {skor.berabere > 0 && <p className="soluk">{skor.berabere} tur berabere bitti.</p>}

        <div className="mk-toplamlar">
          <div className="mk-renk-sen">
            <small>Senin toplamın</small>
            <strong>{sayiYaz(toplamPuan)}</strong>
          </div>
          <div className="mk-renk-model">
            <small>Modelin toplamı</small>
            <strong>{sayiYaz(skor.modelToplam)}</strong>
          </div>
        </div>

        {turlar.length > 0 && <TurTablosu turlar={turlar} />}

        <div className="mk-dugmeler">
          <button onClick={basla} disabled={mesgul}>
            {mesgul ? 'Başlıyor…' : 'Tekrar oyna'}
          </button>
          <Link to="/" className="mk-ikincil-dugme">Ana sayfa</Link>
        </div>
        <HataMesaji mesaj={hata} />

        <h3>Liderlik — {OYUN_ADLARI.modele_karsi}</h3>
        <p className="soluk mk-kucuk">Tabloya sadece oyuncuların puanı girer, modelinki değil.</p>
        <LiderlikTablosu oyunTipi={OYUN_TIPI} vurgulanacakAd={oyuncu.kullanici_adi} yenile={liderlikYenile} />
      </section>
    )
  }

  // 'soru' ve 'sonuc' aşamaları aynı çerçeveyi (tabela + kart) paylaşıyor.
  const sira = asama === 'sonuc' ? sonTur.sira : soru?.sira
  return (
    <section>
      <div className="mk-ust">
        <span className="mk-sira">{sira ? `Soru ${sira}/${TUR_SAYISI}` : 'Soru yükleniyor'}</span>
        <SkorTabelasi skor={skor} toplamPuan={toplamPuan} />
      </div>

      {asama === 'soru' && !soru && (
        // Soru henüz gelmedi: ya yükleniyor ya da yüklenemedi (hata + tekrar dene).
        hata ? (
          <>
            <HataMesaji mesaj={hata} />
            <button className="mk-ana-dugme" onClick={() => islem(() => soruyuGetir(oyunId))} disabled={mesgul}>
              Tekrar dene
            </button>
          </>
        ) : (
          <Yukleniyor metin="Soru geliyor…" />
        )
      )}

      {asama === 'soru' && soru && (
        <>
          <IlanKarti ilan={soru.ilan} />
          <form className="mk-tahmin-formu" onSubmit={gonder}>
            <label htmlFor="mk-tahmin">Bu araç kaç TL?</label>
            <div className="mk-girdi-satiri">
              {/* type="text" + inputMode="numeric": telefonda rakam klavyesi açılır ama
                  "1.250.000" gibi noktalı gösterebiliriz (type="number" noktaya izin vermez). */}
              <input
                id="mk-tahmin"
                // key: her yeni soruda input yeniden oluşur → autoFocus tekrar çalışır
                key={soru.ilan.ilan_id}
                type="text"
                inputMode="numeric"
                autoComplete="off"
                placeholder="ör. 1.250.000"
                value={girdi ? sayiYaz(Number(girdi)) : ''}
                onChange={girdiDegisti}
                autoFocus
              />
              <span className="mk-tl">TL</span>
            </div>
            <button disabled={mesgul || !girdi}>{mesgul ? 'Gönderiliyor…' : 'Tahmini gönder'}</button>
          </form>
          <HataMesaji mesaj={hata} />
          <AdillikNotu />
        </>
      )}

      {asama === 'sonuc' && (
        <SonucEkrani tur={sonTur} mesgul={mesgul} hata={hata} onSonraki={sonraki} />
      )}
    </section>
  )
}

// Bir turun sonucu: üç değer karşılaştırmalı + turu kim kazandı.
function SonucEkrani({ tur, mesgul, hata, onSonraki }) {
  const kazanan = turKazanani(tur)
  const mesaj = {
    sen: 'Bu turu sen kazandın!',
    model: 'Bu turu model kazandı.',
    berabere: 'Bu tur berabere.',
  }[kazanan]

  return (
    <div className="mk-sonuc">
      <p className={`mk-tur-sonucu mk-tur-${kazanan}`}>{mesaj}</p>
      <p className="mk-arac-adi">
        {tur.ilan.marka} {tur.ilan.seri} <span className="soluk">{tur.ilan.model} · {tur.ilan.yil}</span>
      </p>
      <KarsilastirmaEkseni
        gercek={tur.gercek_fiyat}
        tahmin={tur.tahmin}
        model={tur.model_tahmini}
        puan={tur.puan}
        modelPuani={tur.model_puani}
      />
      {/* autoFocus: sonuç açılınca Enter'a basmak bir sonraki soruya geçirir */}
      <button className="mk-ana-dugme" onClick={onSonraki} disabled={mesgul} autoFocus>
        {tur.oyun_bitti ? 'Sonuçları gör' : mesgul ? 'Yükleniyor…' : 'Sonraki soru'}
      </button>
      <HataMesaji mesaj={hata} />
    </div>
  )
}
