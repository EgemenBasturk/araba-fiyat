import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { oyunBaslat, oyunOzeti, oyunuBitir, soruGetir, turGonder } from '../../api.js'
import { OYUN_ADLARI, sayiYaz, yuzdeYaz } from '../../bicim.js'
import FiyatGoster from '../../bilesenler/FiyatGoster.jsx'
import HataMesaji from '../../bilesenler/HataMesaji.jsx'
import IlanKarti from '../../bilesenler/IlanKarti.jsx'
import LiderlikTablosu from '../../bilesenler/LiderlikTablosu.jsx'
import OyuncuGerekli from '../../bilesenler/OyuncuGerekli.jsx'
import Yukleniyor from '../../bilesenler/Yukleniyor.jsx'
import './YuksekDusukOyunu.css'

const OYUN_TIPI = 'yuksek_dusuk'
const REKOR_ANAHTARI = 'araba-fiyat-yd-rekor'

// localStorage bazı durumlarda (gizli sekme, engellenmiş site verisi) hata fırlatabilir.
// Rekor sadece bir "kolaylık" olduğu için hata olursa sessizce 0 kabul ediyoruz; oyun bozulmasın.
function rekoruOku() {
  try {
    return Number(localStorage.getItem(REKOR_ANAHTARI)) || 0
  } catch {
    return 0
  }
}
function rekoruYaz(seri) {
  try {
    localStorage.setItem(REKOR_ANAHTARI, String(seri))
  } catch {
    // yazılamazsa önemli değil
  }
}

// Sayfa: önce oyuncu adı (OyuncuGerekli), sonra oyun.
// key={oyuncu.id}: oyuncu "değiştir" ile değişirse React Oyun bileşenini sıfırdan kurar,
// böylece eski oyuncunun yarım kalan oyun durumu yeni oyuncuya taşınmaz.
export default function YuksekDusukOyunu() {
  return (
    <>
      <h1>{OYUN_ADLARI.yuksek_dusuk}</h1>
      <OyuncuGerekli>{(oyuncu) => <Oyun key={oyuncu.id} oyuncu={oyuncu} />}</OyuncuGerekli>
    </>
  )
}

// --- Oyunun kendisi ------------------------------------------------------------
// Sayfa akışını tek bir "aşama" değişkeniyle yönetiyoruz (küçük bir durum makinesi):
//
//   'baslangic' ──Başla──▶ 'soru' ──karta tıkla──▶ 'sonuc' ──Devam (doğruysa)──▶ 'soru' ...
//                                                   └──Sonuçları gör (yanlışsa)──▶ 'bitti' ──Tekrar oyna──▶ 'soru'
//
// Neden? Bir sürü true/false değişkeni (soruVarMi, cevaplandiMi, bittiMi...) yerine tek değişken
// olunca "aynı anda hem soru hem bitti ekranı" gibi imkânsız durumlar oluşamaz.
// "yukleniyor" ve "hata" ise aşamadan bağımsız: her aşamada bir istek bekleyebilir ya da hata çıkabilir.
function Oyun({ oyuncu }) {
  // useState: değişince React'in ekranı yeniden çizmesini istediğimiz veriler.
  const [asama, setAsama] = useState('baslangic')
  const [oyunId, setOyunId] = useState(null)
  const [soru, setSoru] = useState(null) // { sira, kartlar: [kart1, kart2] }
  const [sonuc, setSonuc] = useState(null) // son turGonder cevabı
  const [secilenId, setSecilenId] = useState(null)
  const [seri, setSeri] = useState(0) // üst üste kaç doğru
  const [toplamPuan, setToplamPuan] = useState(0) // SUNUCUNUN söylediği puan (istemcide hesaplamıyoruz)
  const [rekor, setRekor] = useState(rekoruOku) // fonksiyon veriyoruz: localStorage sadece ilk çizimde okunur
  const [rekorKirildi, setRekorKirildi] = useState(false)
  const [yukleniyor, setYukleniyor] = useState(false)
  const [hata, setHata] = useState('')

  // useRef: değişince ekranı YENİDEN ÇİZMEYEN bir kutu. Çift tıklama kilidi için ideal:
  // setYukleniyor(true) bir sonraki çizime kadar görünmez, ama ref anında değişir;
  // böylece çok hızlı iki tıklamada ikinci istek hiç gönderilmez.
  const kilit = useRef(false)

  // Ortak sarmalayıcı: kilidi tut, yükleniyor göster, hatayı yakala.
  // 409 (oyun zaten bitmiş) özel durum: oyunu bitti ekranına geçiriyoruz.
  async function istekYap(is) {
    if (kilit.current) return
    kilit.current = true
    setYukleniyor(true)
    setHata('')
    try {
      await is()
    } catch (h) {
      if (h.durum === 409 && oyunId) {
        await bittiEkraninaGec(oyunId)
      } else {
        setHata(h.message)
      }
    } finally {
      kilit.current = false
      setYukleniyor(false)
    }
  }

  // Sıradaki iki aracı getir.
  async function soruyuYukle(id) {
    try {
      const yeni = await soruGetir(id)
      setSoru(yeni)
      setSonuc(null)
      setSecilenId(null)
      setAsama('soru')
    } catch (h) {
      // 404 "Sorulacak ilan kalmadı": çok uzun seri! Oyunu kendimiz bitirip sonuca geçiyoruz.
      if (h.durum === 404) {
        await oyunuBitir(id)
        await bittiEkraninaGec(id)
      } else {
        throw h
      }
    }
  }

  // Toplam puanı sunucudan teyit edip bitti ekranına geç.
  async function bittiEkraninaGec(id) {
    try {
      const ozet = await oyunOzeti(id)
      setToplamPuan(ozet.toplam_puan)
    } catch {
      // özet gelmezse elimizdeki son toplam_puan ile devam
    }
    setAsama('bitti')
  }

  function baslat() {
    istekYap(async () => {
      const oyun = await oyunBaslat(oyuncu.id, OYUN_TIPI)
      setOyunId(oyun.oyun_id)
      setSeri(0)
      setToplamPuan(0)
      setRekorKirildi(false)
      try {
        await soruyuYukle(oyun.oyun_id)
      } catch (h) {
        // Oyun açıldı ama ilk soru gelmedi: başlangıç ekranına dön, orada "Tekrar dene" görünür.
        setAsama('baslangic')
        throw h
      }
    })
  }

  function sec(ilanId) {
    if (asama !== 'soru') return
    const [kart1, kart2] = soru.kartlar
    setSecilenId(ilanId)
    istekYap(async () => {
      const cevap = await turGonder(oyunId, {
        ilan_id: kart1.ilan_id,
        ilan_id_2: kart2.ilan_id,
        secilen_ilan_id: ilanId,
      })
      setSonuc(cevap)
      setToplamPuan(cevap.toplam_puan)
      const yeniSeri = cevap.dogru_mu ? seri + 1 : seri
      setSeri(yeniSeri)
      // Oyun bittiyse rekoru şimdi kontrol et (bitti ekranına geçmeden, fiyatlar görünürken).
      if (cevap.oyun_bitti && yeniSeri > rekor) {
        rekoruYaz(yeniSeri)
        setRekor(yeniSeri)
        setRekorKirildi(true)
      }
      setAsama('sonuc')
    })
  }

  // Hata kutusu + gerekirse "Tekrar dene" düğmesi.
  // Oyun başlamış ama sıradaki soru yüklenemediyse (ağ hatası) yeniden yüklemeyi dener.
  // 'soru' ekranında gerek yok: kartlara tekrar tıklamak cevabı yeniden gönderir.
  const tekrarDenenebilir = oyunId !== null && (asama === 'baslangic' || asama === 'sonuc')
  const hataKutusu = hata && (
    <div className="yd-hata">
      <HataMesaji mesaj={hata} />
      {tekrarDenenebilir && (
        <button type="button" onClick={() => istekYap(() => soruyuYukle(oyunId))} disabled={yukleniyor}>
          Tekrar dene
        </button>
      )}
    </div>
  )

  // --- Ekranlar ---

  if (asama === 'baslangic') {
    return (
      <section className="yd-baslangic">
        <h2>Hangisi daha pahalı?</h2>
        <ul className="yd-kurallar">
          <li>Her turda iki ilan göreceksin; fiyatları gizli.</li>
          <li>Daha pahalı olduğunu düşündüğün araca tıkla.</li>
          <li>İki aracın fiyatı arasında her zaman en az %15 fark var.</li>
          <li>Her doğru cevap <strong>+10 puan</strong>. İlk yanlışta oyun biter — seriyi ne kadar uzatabilirsin?</li>
        </ul>
        <p className="yd-rekor">
          Senin en iyi serin: <strong>{rekor}</strong>
        </p>
        {/* oyunId varsa oyun başlamış ama ilk soru gelememiş demektir: "Başla" yerine tekrar dene göster */}
        {oyunId === null && (
          <button type="button" className="yd-buyuk-dugme" onClick={baslat} disabled={yukleniyor}>
            {yukleniyor ? 'Başlıyor…' : 'Başla'}
          </button>
        )}
        {hataKutusu}
      </section>
    )
  }

  if (asama === 'bitti') {
    return (
      <section className="yd-bitti">
        <div className="sonuc">
          <p className="soluk">Seri uzunluğu</p>
          <span className="yd-bitti-seri">{seri}</span>
          <p>
            Toplam puan: <strong>{sayiYaz(toplamPuan)}</strong>
          </p>
          <p className={rekorKirildi ? 'yd-rekor-kirildi' : 'soluk'}>
            {rekorKirildi
              ? '🎉 Yeni rekor! Önceki en iyi serini geçtin.'
              : `En iyi serin: ${rekor}${seri === rekor && seri > 0 ? ' (rekoruna eşitledin!)' : ''}`}
          </p>
          <div className="yd-dugmeler">
            <button type="button" onClick={baslat} disabled={yukleniyor}>
              {yukleniyor ? 'Başlıyor…' : 'Tekrar oyna'}
            </button>
            <Link to="/" className="yd-ikincil-dugme">
              Ana sayfa
            </Link>
          </div>
          {hataKutusu}
        </div>

        <h2>Liderlik tablosu</h2>
        {/* yenile={oyunId}: her yeni oyun bitişinde tablo yeniden çekilir, kendi skorumuz görünür */}
        <LiderlikTablosu oyunTipi={OYUN_TIPI} vurgulanacakAd={oyuncu.kullanici_adi} yenile={oyunId} />
      </section>
    )
  }

  // 'soru' ve 'sonuc' aşamaları aynı düzeni kullanıyor: iki kart yan yana.
  // Fark: 'sonuc'ta kartlar tıklanamaz ve altlarında gerçek fiyatlar görünür.
  const [kart1, kart2] = soru.kartlar
  const cevaplandi = asama === 'sonuc'
  // Hangisinin pahalı olduğunu SADECE vurgulamak için karşılaştırıyoruz; doğru/yanlış kararını sunucu verdi.
  const fiyatlar = cevaplandi ? { [kart1.ilan_id]: sonuc.gercek_fiyat, [kart2.ilan_id]: sonuc.gercek_fiyat_2 } : {}
  const pahaliId = cevaplandi ? (sonuc.gercek_fiyat >= sonuc.gercek_fiyat_2 ? kart1.ilan_id : kart2.ilan_id) : null

  function kartCiz(kart) {
    const pahali = kart.ilan_id === pahaliId
    const secildi = kart.ilan_id === secilenId
    const siniflar = [
      'yd-kart',
      cevaplandi && pahali ? 'yd-pahali' : '',
      cevaplandi && secildi && !sonuc.dogru_mu ? 'yd-yanlis' : '',
      yukleniyor && !cevaplandi ? 'yd-kilitli' : '',
    ].join(' ')

    return (
      <IlanKarti
        ilan={kart}
        className={siniflar}
        secili={secildi}
        // Cevaptan sonra onClick vermiyoruz → IlanKarti düz <div> olur, tekrar tıklanamaz.
        onClick={cevaplandi ? undefined : () => sec(kart.ilan_id)}
        altKisim={
          cevaplandi && (
            <div className="yd-kart-alt">
              <FiyatGoster tutar={fiyatlar[kart.ilan_id]} className="yd-fiyat" />
              <div className="yd-etiketler">
                {pahali && <span className="yd-etiket yd-etiket-pahali">Daha pahalı</span>}
                {secildi && <span className="yd-etiket">Senin seçimin</span>}
              </div>
            </div>
          )
        }
      />
    )
  }

  // Fiyat farkını yüzde olarak göster: "pahalı olan, ucuzdan %X daha pahalı".
  let farkYuzde = null
  if (cevaplandi) {
    const buyuk = Math.max(sonuc.gercek_fiyat, sonuc.gercek_fiyat_2)
    const kucuk = Math.min(sonuc.gercek_fiyat, sonuc.gercek_fiyat_2)
    farkYuzde = ((buyuk - kucuk) / kucuk) * 100
  }

  return (
    <section className="yd-oyun">
      <div className="yd-ust">
        <span className="yd-seri">
          Seri: <strong>{seri}</strong>
        </span>
        <span className="soluk">Tur {soru.sira}</span>
        <span className="soluk">Puan: {sayiYaz(toplamPuan)}</span>
        <span className="soluk">Rekor: {rekor}</span>
      </div>

      <h2 className="yd-soru">Hangisi daha pahalı?</h2>

      <div className="yd-ikili">
        {kartCiz(kart1)}
        <div className="yd-vs" aria-hidden="true">
          {cevaplandi ? (sonuc.dogru_mu ? '✓' : '✗') : 'VS'}
        </div>
        {kartCiz(kart2)}
      </div>

      {yukleniyor && !cevaplandi && <Yukleniyor metin="Cevap gönderiliyor…" />}

      {cevaplandi && (
        // aria-live: ekran okuyucu bu mesaj değişince okusun
        <div className={`yd-mesaj ${sonuc.dogru_mu ? 'yd-mesaj-dogru' : 'yd-mesaj-yanlis'}`} aria-live="polite">
          <p>
            {sonuc.dogru_mu
              ? `Doğru! +${sonuc.puan} puan. Seri: ${seri}`
              : `Yanlış! Seri ${seri} doğruda bitti.`}
          </p>
          <p className="yd-fark">Pahalı olan, ucuz olandan %{yuzdeYaz(farkYuzde)} daha pahalı.</p>
          {sonuc.oyun_bitti ? (
            <button type="button" className="yd-buyuk-dugme" onClick={() => setAsama('bitti')}>
              Sonuçları gör
            </button>
          ) : (
            // Otomatik geçmiyoruz: kullanıcı fiyatları rahatça görsün, hazır olunca kendisi geçsin.
            <button
              type="button"
              className="yd-buyuk-dugme"
              onClick={() => istekYap(() => soruyuYukle(oyunId))}
              disabled={yukleniyor}
            >
              {yukleniyor ? 'Yükleniyor…' : 'Devam'}
            </button>
          )}
        </div>
      )}

      {hataKutusu}
    </section>
  )
}
