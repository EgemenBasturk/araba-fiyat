// Tüm backend (FastAPI) çağrıları bu dosyada.
// Neden tek dosya? Adres, hata işleme gibi ortak işler tek yerde olur;
// bileşenler "fetch nasıl yapılır" ile uğraşmaz, sadece tahminAl(...) gibi fonksiyon çağırır.

// Vite, VITE_ ile başlayan ortam değişkenlerini import.meta.env üzerinden verir
// (ör. frontend/.env.local içine VITE_API_URL=http://... yazılabilir).
export const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

// Backend'in HTTP durum kodunu da taşıyan hata sınıfı.
// Böylece sayfa "404 mü, 422 mi, ağ hatası mı" ayrımını yapıp uygun mesajı gösterebilir.
export class ApiHatasi extends Error {
  constructor(mesaj, durum) {
    super(mesaj)
    this.name = 'ApiHatasi'
    this.durum = durum // HTTP kodu; ağ hatasında 0
  }
}

// FastAPI hata gövdesi iki biçimde gelir:
//  - HTTPException: {"detail": "metin"}
//  - Doğrulama (422): {"detail": [{"loc": [...], "msg": "..."}]}
function detayiMetneCevir(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((h) => `${(h.loc ?? []).filter((p) => p !== 'body').join('.')}: ${h.msg}`)
      .join('; ')
  }
  return null
}

// Ortak istek fonksiyonu: tüm çağrılar buradan geçer.
async function istek(yol, secenekler = {}) {
  let yanit
  try {
    yanit = await fetch(`${API_URL}${yol}`, {
      ...secenekler,
      headers: { 'Content-Type': 'application/json', ...secenekler.headers },
    })
  } catch {
    // fetch sadece ağ seviyesinde (sunucu kapalı, CORS) hata fırlatır; 404/500'de fırlatmaz.
    throw new ApiHatasi("API'ye ulaşılamadı, uvicorn çalışıyor mu?", 0)
  }

  // Gövdeyi bir kez okuyoruz; JSON değilse null kalır.
  const govde = await yanit.json().catch(() => null)

  if (!yanit.ok) {
    const mesaj = detayiMetneCevir(govde?.detail) ?? `Sunucu hatası (${yanit.status})`
    throw new ApiHatasi(mesaj, yanit.status)
  }
  return govde
}

// encodeURIComponent: "Mercedes - Benz" gibi boşluklu adlar URL'de bozulmasın diye.
export const markalariGetir = () => istek('/markalar')

export const serileriGetir = (marka) =>
  istek(`/markalar/${encodeURIComponent(marka)}/seriler`)

export const tahminAl = (arac) =>
  istek('/tahmin', { method: 'POST', body: JSON.stringify(arac) })

export const modelBilgisiGetir = () => istek('/tahmin/model')
export const tahminKataloguGetir = () => istek('/tahmin/katalog')

// Oyunlar için: rastgele bir ilan kartı (marka verilirse o markadan).
export const rastgeleIlanGetir = (marka) => {
  const sorgu = marka ? `?marka=${encodeURIComponent(marka)}` : ''
  return istek(`/ilanlar/rastgele${sorgu}`)
}

// --- Oyunlar ---------------------------------------------------------------
// Akış: oyuncuOlustur → oyunBaslat → (soruGetir → turGonder) × N → oyun bitince oyunOzeti/liderlik.
// Fiyat istemciye sadece turGonder'in CEVABINDA gelir; soru kartlarında fiyat yoktur.

const postJson = (yol, govde) => istek(yol, { method: 'POST', body: JSON.stringify(govde) })

// Ad varsa mevcut oyuncuyu, yoksa yenisini döndürür → { id, kullanici_adi }
export const oyuncuOlustur = (kullaniciAdi) => postJson('/oyuncular', { kullanici_adi: kullaniciAdi })

// oyunTipi: 'fiyat_tahmin' | 'yuksek_dusuk' | 'modele_karsi' → { oyun_id, oyun_tipi, tur_sayisi }
export const oyunBaslat = (oyuncuId, oyunTipi) =>
  postJson('/oyunlar', { oyuncu_id: oyuncuId, oyun_tipi: oyunTipi })

// → { sira, kartlar: [IlanKarti] }  (yuksek_dusuk'ta 2 kart). Bitmiş oyunda 409.
export const soruGetir = (oyunId) => istek(`/oyunlar/${oyunId}/soru`)

// cevap: fiyat_tahmin / modele_karsi → { ilan_id, tahmin_fiyat }
//        yuksek_dusuk               → { ilan_id, ilan_id_2, secilen_ilan_id }
// → { sira, puan, gercek_fiyat, gercek_fiyat_2?, dogru_mu?, model_tahmini?, model_puani?, toplam_puan, oyun_bitti }
export const turGonder = (oyunId, cevap) => postJson(`/oyunlar/${oyunId}/turlar`, cevap)

export const oyunuBitir = (oyunId) => postJson(`/oyunlar/${oyunId}/bitir`, {})

// → { oyun_id, kullanici_adi, oyun_tipi, tur_sayisi, toplam_puan, bitti_mi }
export const oyunOzeti = (oyunId) => istek(`/oyunlar/${oyunId}`)

// → [{ sira, oyun_tipi, kullanici_adi, toplam_puan, tur_sayisi }]
export const liderlikGetir = (oyunTipi, limit = 10) => {
  const sorgu = new URLSearchParams({ limit })
  if (oyunTipi) sorgu.set('oyun_tipi', oyunTipi)
  return istek(`/liderlik?${sorgu}`)
}
